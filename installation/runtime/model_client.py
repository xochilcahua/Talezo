"""Model client backends: llama-server HTTP, local HuggingFace/PEFT (Colab L4/A100), and MockModel."""
from __future__ import annotations

import http.client
import json
import math
import time
import warnings
from typing import Any, Callable, Sequence


class NoResponseError(ConnectionError):
    """Response was lost mid-flight; do not silently duplicate the request."""


class UnavailableError(ConnectionError):
    """Server refused connection or returned a transient unavailability status."""


class LlamaServerClient:
    """HTTP client for llama-server with per-request LoRA adapter hot-swapping and 1-token logprobs."""

    real = True

    def __init__(
        self,
        port: int,
        adapters: Sequence[str],
        slots: int | None = None,
        host: str = "127.0.0.1",
        arbiter_client: Any = None,
        translator_client: Any = None,
    ):
        self.host = host
        self.port = port
        self.adapters = list(adapters)
        self.arbiter_client = arbiter_client
        self.translator_client = translator_client or self
        total_slots = slots if slots is not None else len(self.adapters) + 1
        if total_slots < len(self.adapters) + 1:
            warnings.warn(
                f"LlamaServerClient has {total_slots} slots for {len(self.adapters)} adapters; "
                f"recommend at least {len(self.adapters) + 1} slots to avoid KV cache eviction.",
                RuntimeWarning,
                stacklevel=2,
            )
        self.arbiter_slot = total_slots - 1

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        timeout_s: float = 10.0,
    ) -> Any:
        conn = http.client.HTTPConnection(self.host, self.port, timeout=timeout_s)
        try:
            try:
                conn.connect()
            except OSError as err:
                raise UnavailableError(f"Model server refused connection: {err}") from None
            try:
                payload = json.dumps(body) if body is not None else None
                conn.request(method, path, payload, {"Content-Type": "application/json"})
                resp = conn.getresponse()
                raw = resp.read()
            except (OSError, http.client.HTTPException) as err:
                raise NoResponseError(f"Lost response from model server: {err!r}") from None
        finally:
            conn.close()
        if resp.status in (429, 502, 503, 504):
            raise UnavailableError(f"Model server unavailable: HTTP {resp.status}")
        if resp.status != 200:
            raise RuntimeError(f"Model server returned HTTP {resp.status}: {raw[:300]!r}")
        return json.loads(raw.decode("utf-8"))

    def identity(self) -> dict[str, Any]:
        """Verify loaded LoRA adapters and server model metadata."""
        loaded = [
            item["path"].rsplit("/", 1)[-1].removesuffix(".gguf")
            for item in self._request("GET", "/lora-adapters")
        ]
        if loaded != self.adapters:
            raise RuntimeError(f"Server loaded adapters {loaded}; expected {self.adapters}")
        props = self._request("GET", "/props")
        extras = {
            role: other.identity()["model"]
            for role, other in (("arbiter", self.arbiter_client), ("translator", self.translator_client))
            if other not in (None, self)
        }
        return {
            "type": "llama-server",
            "model": props["model_path"].rsplit("/", 1)[-1],
            "version": props.get("build_info"),
            "adapters": loaded,
            **extras,
        }

    def _apply_template(self, messages: list[dict[str, str]], timeout_s: float) -> str:
        res = self._request(
            "POST",
            "/apply-template",
            {"messages": messages, "chat_template_kwargs": {"enable_thinking": False}},
            timeout_s,
        )
        return res["prompt"]

    def generate(
        self,
        messages: list[dict[str, str]],
        lora: str | None,
        temperature: float,
        seed: int,
        max_tokens: int,
        timeout_s: float,
        lora_strength: float = 1.0,
        sampling: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        idx = self.adapters.index(lora) if lora else None
        *prefix, assistant_start = messages
        prompt = self._apply_template(prefix, timeout_s) + assistant_start["content"]
        resp = self._request(
            "POST",
            "/completion",
            {
                "prompt": prompt,
                "stop": ["\n"],
                **(sampling or {}),
                "temperature": temperature,
                "seed": seed,
                "n_predict": max_tokens,
                "id_slot": idx if idx is not None else -1,
                "cache_prompt": True,
                "lora": [{"id": i, "scale": lora_strength * (i == idx)} for i in range(len(self.adapters))],
            },
            timeout_s,
        )
        return {
            "text": resp["content"].strip(),
            "finish_reason": "length" if resp.get("stop_type") == "limit" else "stop",
            "usage": {
                "prompt_tokens": resp.get("tokens_evaluated", 0),
                "completion_tokens": resp.get("tokens_predicted", 0),
            },
            "timings": resp.get("timings"),
        }

    def who_speaks(
        self,
        prompt_messages: list[dict[str, str]],
        names: Sequence[str],
        timeout_s: float,
    ) -> dict[str, Any]:
        """1-token base-model logit routing with all Personality LoRAs disabled."""
        if self.arbiter_client:
            return self.arbiter_client.who_speaks(prompt_messages, names, timeout_s)
        disabled = [{"id": i, "scale": 0.0} for i in range(len(self.adapters))]
        resp = self._request(
            "POST",
            "/completion",
            {
                "prompt": self._apply_template(prompt_messages, timeout_s),
                "n_predict": 1,
                "n_probs": 200,
                "temperature": 1.0,
                "lora": disabled,
                "cache_prompt": True,
                "id_slot": self.arbiter_slot,
            },
            timeout_s,
        )
        masses = dict.fromkeys(names, 0.0)
        for option in resp["completion_probabilities"][0]["top_logprobs"]:
            tok = option["token"].strip().lower()
            if len(tok) < 2:
                continue
            matches = [n for n in names if n.lower().startswith(tok)]
            for n in matches:
                masses[n] += math.exp(option["logprob"]) / len(matches)
        return {
            "masses": {n: round(m, 5) for n, m in masses.items()},
            "timings": resp.get("timings"),
        }


class HuggingFacePEFTClient:
    """Local transformers + PEFT backend for Colab L4/A100 runs (Talezo-9B-BF16 + 6 Personality LoRAs)."""

    real = True

    def __init__(
        self,
        base_model_id: str,
        adapter_paths: dict[str, str],
        *,
        device_map: str = "auto",
        torch_dtype: str = "bfloat16",
        load_in_4bit: bool = False,
        translator_client: Any = None,
    ):
        import torch  # type: ignore
        from peft import PeftModel  # type: ignore
        from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore

        self.base_model_id = base_model_id
        self.adapter_names = list(adapter_paths.keys())
        self.translator_client = translator_client or self

        self.tokenizer = AutoTokenizer.from_pretrained(base_model_id)
        # Unwrap multimodal processors (e.g. Qwen3.5) so text calls never route as images.
        self.text_tokenizer = getattr(self.tokenizer, "tokenizer", self.tokenizer)
        model_kwargs: dict[str, Any] = {"device_map": device_map}
        if load_in_4bit:
            from transformers import BitsAndBytesConfig  # type: ignore

            model_kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.bfloat16,
            )
        else:
            model_kwargs["torch_dtype"] = getattr(torch, torch_dtype)
        base_model = AutoModelForCausalLM.from_pretrained(base_model_id, **model_kwargs)
        if adapter_paths:
            first_name = self.adapter_names[0]
            model = PeftModel.from_pretrained(base_model, adapter_paths[first_name], adapter_name=first_name)
            for name in self.adapter_names[1:]:
                model.load_adapter(adapter_paths[name], adapter_name=name)
            self.model = model
        else:
            self.model = base_model
        self.model.eval()
        self._torch = torch

    def identity(self) -> dict[str, Any]:
        return {
            "type": "hf-peft",
            "model": self.base_model_id,
            "adapters": list(self.adapter_names),
        }

    def _render_prompt(self, messages: list[dict[str, str]]) -> str:
        *prefix, assistant_start = messages
        try:
            prompt = self.text_tokenizer.apply_chat_template(
                prefix,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
        except TypeError:
            prompt = self.text_tokenizer.apply_chat_template(
                prefix,
                tokenize=False,
                add_generation_prompt=True,
            )
        return prompt + assistant_start["content"]

    def generate(
        self,
        messages: list[dict[str, str]],
        lora: str | None,
        temperature: float,
        seed: int,
        max_tokens: int,
        timeout_s: float,
        lora_strength: float = 1.0,
        sampling: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        torch = self._torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)

        prompt_text = self._render_prompt(messages)
        t0 = time.perf_counter()
        inputs = self.text_tokenizer(prompt_text, return_tensors="pt").to(self.model.device)
        prompt_tokens = int(inputs["input_ids"].shape[1])

        gen_kwargs: dict[str, Any] = {
            "max_new_tokens": max_tokens,
            "pad_token_id": self.text_tokenizer.eos_token_id,
            "do_sample": temperature > 0.0,
        }
        if temperature > 0.0:
            gen_kwargs["temperature"] = temperature
            if sampling:
                if sampling.get("top_p"):
                    gen_kwargs["top_p"] = sampling["top_p"]
                if sampling.get("top_k"):
                    gen_kwargs["top_k"] = sampling["top_k"]
                if sampling.get("min_p"):
                    gen_kwargs["min_p"] = sampling["min_p"]
        if sampling and sampling.get("repeat_penalty") and sampling["repeat_penalty"] > 1.0:
            gen_kwargs["repetition_penalty"] = sampling["repeat_penalty"]

        use_adapter = bool(lora and lora in self.adapter_names and hasattr(self.model, "set_adapter"))
        t_gen_start = time.perf_counter()
        with torch.inference_mode():
            if use_adapter:
                self.model.set_adapter(lora)
                output_ids = self.model.generate(**inputs, **gen_kwargs)
            elif hasattr(self.model, "disable_adapter"):
                with self.model.disable_adapter():
                    output_ids = self.model.generate(**inputs, **gen_kwargs)
            else:
                output_ids = self.model.generate(**inputs, **gen_kwargs)
        t_end = time.perf_counter()

        new_tokens = output_ids[0][prompt_tokens:]
        completion_tokens = int(new_tokens.shape[0])
        decoded = self.text_tokenizer.decode(new_tokens, skip_special_tokens=True).split("\n", 1)[0].strip()
        finish = "length" if completion_tokens >= max_tokens else "stop"
        prompt_ms = (t_gen_start - t0) * 1000.0
        decode_ms = (t_end - t_gen_start) * 1000.0
        return {
            "text": decoded,
            "finish_reason": finish,
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
            "timings": {"prompt_ms": round(prompt_ms, 2), "predicted_ms": round(decode_ms, 2)},
        }

    def who_speaks(
        self,
        prompt_messages: list[dict[str, str]],
        names: Sequence[str],
        timeout_s: float,
    ) -> dict[str, Any]:
        """Single forward pass with base model (adapters disabled) for next-speaker logit routing."""
        torch = self._torch
        t0 = time.perf_counter()
        try:
            prompt_text = self.text_tokenizer.apply_chat_template(
                prompt_messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
        except TypeError:
            prompt_text = self.text_tokenizer.apply_chat_template(
                prompt_messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        inputs = self.text_tokenizer(prompt_text, return_tensors="pt").to(self.model.device)
        with torch.inference_mode():
            if hasattr(self.model, "disable_adapter"):
                with self.model.disable_adapter():
                    logits = self.model(**inputs).logits[:, -1, :]
            else:
                logits = self.model(**inputs).logits[:, -1, :]
        probs = torch.softmax(logits[0].float(), dim=-1)
        top_vals, top_ids = torch.topk(probs, k=min(200, probs.shape[0]))
        masses = dict.fromkeys(names, 0.0)
        for val, tid in zip(top_vals.tolist(), top_ids.tolist()):
            tok = self.text_tokenizer.decode([tid]).strip().lower()
            if len(tok) < 2:
                continue
            matches = [n for n in names if n.lower().startswith(tok)]
            for n in matches:
                masses[n] += val / len(matches)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "masses": {n: round(m, 5) for n, m in masses.items()},
            "timings": {"prompt_ms": elapsed_ms, "predicted_ms": 0.0},
        }


class MockModel:
    """Deterministic test double for unit tests and offline dry runs (no GPU required)."""

    real = False

    def __init__(
        self,
        utterances: Sequence[str] = (),
        responder: Callable[..., str | dict[str, Any]] | None = None,
    ):
        self.utterances = list(utterances)
        self.responder = responder
        self.translator_client = self
        self.calls: list[dict[str, Any]] = []

    def identity(self) -> dict[str, Any]:
        return {"type": "mock", "note": "Synthetic test double; not live model generation"}

    def generate(
        self,
        messages: list[dict[str, str]],
        lora: str | None,
        temperature: float,
        seed: int,
        max_tokens: int,
        timeout_s: float,
        lora_strength: float = 1.0,
        sampling: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        call_info = {
            "messages": messages,
            "lora": lora,
            "temperature": temperature,
            "seed": seed,
            "max_tokens": max_tokens,
            "lora_strength": lora_strength,
            "sampling": sampling,
        }
        self.calls.append(call_info)
        if self.responder is not None:
            res = self.responder(call_info)
            if isinstance(res, dict):
                return res
            text = str(res)
        elif self.utterances:
            text = self.utterances[(len(self.calls) - 1) % len(self.utterances)]
        else:
            text = "nomaki."
        tokens = max(1, len(text.split()) * 4)
        return {
            "text": text,
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 64, "completion_tokens": tokens},
            "timings": {"prompt_ms": 12.0, "predicted_ms": 48.0},
        }

    def who_speaks(
        self,
        prompt_messages: list[dict[str, str]],
        names: Sequence[str],
        timeout_s: float,
    ) -> dict[str, Any]:
        weight = round(1.0 / len(names), 5) if names else 0.0
        return {
            "masses": dict.fromkeys(names, weight),
            "timings": {"prompt_ms": 5.0, "predicted_ms": 0.0},
        }
