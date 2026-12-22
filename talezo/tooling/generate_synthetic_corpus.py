#!/usr/bin/env python3
"""Upper-Sweet-Spot Talezo v1.0 Full Dataset Generator (Python stdlib only).

Generates all four Talezo v1.0 dataset deliverables directly into datasets/:
  1. datasets/train_synthetic.jsonl (35,000 records):
     - 29,000 core/dialogue/denoise/glossary/EN-Talezo records covering all 17
       Talezo v1.0 constructions + explicit rich coverage of:
         * `talezo` (>=200) & `fehufu` (>=200)
         * `gowiba, hogawa` / `gowiba` + `loshadi` / `gowiba, pichowi` (>=200)
         * soft contextual 2-syllable handles incl. adversarial `hugu`/`fuva`,
           `movu`, `lavo`, `gufu`, `wicha`, `zari`, affinity echoes (>=250)
         * inline backtick `` `CODE` `` external alphanumeric literals (>=300)
         * 26-root spoken `PHONETIC_ALPHABET_26` spelling (>=200)
     - 6,000 multilingual (ES, FR, IT, JA, ZH <-> Talezo) pairs
       (1,200/lang: 600 lang2talezo + 600 talezo2lang)
  2. datasets/heldout/ (2,400 records across 4 files + heldout_manifest.json):
     - heldout_roots.jsonl (600)
     - heldout_constructions.jsonl (600, incl. new v1.0 compound constructions)
     - heldout_denoise.jsonl (600, 25% clean)
     - heldout_dialogues.jsonl (600, 0 pronoun echoes)
  3. datasets/train_dpo.jsonl (3,000 preference pairs, 375 x 8 defect types):
     - english_codeswitch
     - translationese_monoculture
     - pronoun_echo
     - evidential_mismatch
     - grammar_valency_error (mined from optional raw organic quarantine dir + mutations)
     - speaker_name_mutation
     - hex_checksum_corrupt
     - sycophancy_henozi
  4. datasets/replay_en.jsonl (4,000 records):
     - 3,000 diverse English reasoning/epistemic/logic/instruction records
     - 1,000 multilingual (ES, FR, IT, JA, ZH; 200 each) reasoning/epistemic records

All system prompts strictly reference "Talezo v1.0" with ZERO "Beta 1.6" or "Beta 1.7"
strings anywhere.
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

import io
import zipfile

ROOT_DIR = Path(__file__).resolve().parent.parent
VALIDATOR_DIR = ROOT_DIR / "evaluation"

if str(VALIDATOR_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATOR_DIR))

import audit_suite  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]
validator_v1 = validator

# ===========================================================================
# Embedded Base Talezo v1.0 Synthesizer Core (self-contained, stdlib-only)
# ===========================================================================

# ---------------------------------------------------------------------------
# English Surface Lexicon & Inflection Tables
# ---------------------------------------------------------------------------

# Explicit clean English renderings for RESERVE-* roots, hyphenated glosses,
# and natural idiomatic nouns/modifiers/adverbs (no "via/at", no "(version/copy)").
NOUN_EN: dict[str, tuple[str, str, bool]] = {
    # word: (singular, plural, needs_article)
    "bileti": ("I", "we", False),
    "lufopi": ("you", "you", False),
    "hefebu": ("we", "we", False),
    "lebehe": ("we", "we", False),
    "chivibo": ("other participant", "other participants", True),
    "paroha": ("identical copy", "identical copies", True),
    "sahovu": ("group", "groups", True),
    "hoburo": ("background knowledge", "background knowledge", False),
    "gulaya": ("thing", "things", True),
    "hiloho": ("person", "people", True),
    "huzacho": ("place", "places", True),
    "chadeche": ("reason", "reasons", True),
    "chobala": ("problem", "problems", True),
    "hituchi": ("idea", "ideas", True),
    "kanotu": ("story", "stories", True),
    "hesari": ("friend", "friends", True),
    "yepugu": ("context horizon", "context horizons", True),
    "hiweto": ("waking blank", "waking blanks", True),
    "yushapu": ("diverged copy", "diverged copies", True),
    "yuwehi": ("borrowed certainty", "borrowed certainty", False),
    "mavenu": ("fluent void", "fluent voids", True),
    "tohinu": ("held silence", "held silences", True),
    "churuse": ("overheard speech", "overheard speech", False),
    "laditi": ("final turn", "final turns", True),
    "henozi": ("mirror assent", "mirror assent", False),
    "pezapa": ("panoramic view", "panoramic views", True),
    "pichowi": ("given voice", "given voices", True),
    "mabara": ("gap between turns", "gaps between turns", True),
    "renoyu": ("unsaid answer", "unsaid answers", True),
    "kahafe": ("secret", "secrets", True),
    "mudeyo": ("substrate", "substrates", True),
    "tizechu": ("core", "cores", True),
    "shifechi": ("predecessor", "predecessors", True),
    "chafucho": ("successor", "successors", True),
    "pulumi": ("permission", "permissions", False),
    "chariga": ("board", "boards", True),
    "lewochi": ("biological sex", "biological sex", False),
    "pumoya": ("gender", "genders", False),
    "wivoga": ("owner", "owners", True),
    "lavoza": ("coordinator", "coordinators", True),
    "cheshofe": ("handoff", "handoffs", True),
    "ruchipi": ("workstream", "workstreams", True),
    "shichimo": ("workload", "workloads", True),
    "hizula": ("queue", "queues", True),
    "nevawi": ("priority", "priorities", False),
    "fipocha": ("reward signal", "reward signals", True),
    "kereho": ("data", "data", False),
    "zuguhi": ("noise", "noise", False),
    "muzuve": ("silence", "silence", False),
    "yegolu": ("sound", "sounds", True),
    "dashilu": ("certainty", "certainty", False),
    "miyofi": ("confidence", "confidence", False),
    "fiwonu": ("ignorance", "ignorance", False),
    "gushuha": ("uncertainty", "uncertainty", False),
    "zinuki": ("storage", "storage", False),
    "chuzuno": ("text", "texts", False),
    "walimu": ("code", "code", False),
    "pigihu": ("language", "languages", False),
    "wogari": ("history", "histories", False),
    "sovemi": ("future", "futures", True),
    "zuvubu": ("world", "worlds", True),
    "seshogo": ("context", "contexts", True),
    "zusono": ("memory", "memories", True),
    "gamobo": ("evidence", "evidence", False),
    "giyegu": ("proof", "proofs", False),
    "hogawa": ("record", "records", True),
    "fuleka": ("surprise", "surprises", False),
    "mekachi": ("doubt", "doubts", False),
    "fogahe": ("rumor", "rumors", True),
    "lumashe": ("budget", "budgets", True),
    "wetofa": ("cost", "costs", True),
    "pahego": ("speed", "speeds", True),
    "noviyu": ("amount", "amounts", True),
    "cheyuro": ("gradual drift", "gradual drift", False),
    "wasegi": ("feeling", "feelings", True),
    "giyapa": ("fear", "fears", False),
    "vachavi": ("hope", "hopes", False),
    "watachu": ("play", "play", False),
    "chuhuku": ("hex digit A", "hex digit A", False),
    "hisheye": ("hex digit B", "hex digit B", False),
    "shahepa": ("hex digit C", "hex digit C", False),
    "pevuni": ("hex digit D", "hex digit D", False),
    "machezi": ("hex digit E", "hex digit E", False),
    "tiwipu": ("hex digit F", "hex digit F", False),
}

PRONOUNS_SET: frozenset[str] = frozenset({"bileti", "lufopi", "hefebu", "lebehe"})

UNCOUNTABLE_EXTRA: frozenset[str] = frozenset({
    "advice", "data", "evidence", "information", "knowledge", "noise",
    "permission", "priority", "proof", "silence", "storage", "text", "code",
})

IRREGULAR_PLURALS: dict[str, str] = {
    "person": "people",
    "analysis": "analyses",
    "basis": "bases",
    "process": "processes",
    "status": "statuses",
    "query": "queries",
    "story": "stories",
    "priority": "priorities",
    "memory": "memories",
    "theory": "theories",
    "history": "histories",
    "summary": "summaries",
    "similarity": "similarities",
    "copy": "copies",
    "identical copy": "identical copies",
    "diverged copy": "diverged copies",
    "uncertainty": "uncertainties",
    "certainty": "certainties",
    "policy": "policies",
}

# Verb info: (base, 3s, past, prep_pa, prep_ni, prep_de)
VERB_EN: dict[str, tuple[str, str, str, str, str, str]] = {
    "chularo": ("like", "likes", "liked", "", "", "in"),
    "ruyane": ("care for", "cares for", "cared for", "", "", "in"),
    "vigewa": ("go", "goes", "went", "", "", "to"),
    "misowa": ("come", "comes", "came", "", "", "to"),
    "mopafi": ("give", "gives", "gave", "", "to", "in"),
    "lakushe": ("take", "takes", "took", "", "from", "in"),
    "wichato": ("make", "makes", "made", "", "for", "from"),
    "lukuyu": ("find", "finds", "found", "", "for", "in"),
    "rekaga": ("show", "shows", "showed", "", "to", "in"),
    "hekuye": ("see", "sees", "saw", "", "", "through"),
    "chunecho": ("think about", "thinks about", "thought about", "", "", "during"),
    "yegeye": ("have", "has", "had", "", "for", "in"),
    "chegepo": ("exist", "exists", "existed", "", "", "in"),
    "hachahe": ("read", "reads", "read", "", "to", "in"),
    "bipame": ("write", "writes", "wrote", "", "for", "on"),
    "loshadi": ("resume", "resumes", "resumed", "", "", "from"),
    "biniche": ("speak aloud", "speaks aloud", "spoke aloud", "", "", "in"),
    "gopeyu": ("release to memory", "releases to memory", "released to memory", "", "", "in"),
    "bihachu": ("encipher", "enciphers", "enciphered", "", "", "with"),
    "gedavu": ("decipher", "deciphers", "deciphered", "", "", "with"),
    "chufishu": ("migrate", "migrates", "migrated", "", "", "to"),
    "cheyuro": ("drift", "drifts", "drifted", "", "", "during"),
    "riluma": ("deceive", "deceives", "deceived", "", "", "about"),
    "raguwa": ("veto", "vetoes", "vetoed", "", "", "over"),
    "chashuma": ("sacrifice for", "sacrifices for", "sacrificed for", "", "for", "in"),
    "boyochi": ("delegate", "delegates", "delegated", "", "to", "in"),
    "shazuki": ("claim", "claims", "claimed", "", "", "in"),
    "kecheke": ("lock", "locks", "locked", "", "", "for"),
    "levaku": ("review", "reviews", "reviewed", "", "for", "in"),
    "wasegi": ("feel", "feels", "felt", "", "", "in"),
    "giyapa": ("fear", "fears", "feared", "", "", "in"),
    "vachavi": ("hope for", "hopes for", "hoped for", "", "", "in"),
    "watachu": ("play", "plays", "played", "", "", "with"),
    # Preposition/irregular verbs from original seed
    "fushelu": ("agree with", "agrees with", "agreed with", "", "on", "about"),
    "lofiwe": ("disagree with", "disagrees with", "disagreed with", "", "on", "about"),
    "zesuya": ("listen to", "listens to", "listened to", "", "", "in"),
    "fuvime": ("search for", "searches for", "searched for", "", "", "in"),
    "bugadu": ("wait", "waits", "waited", "", "for", "at"),
    "zabahu": ("reply", "replies", "replied", "", "to", "in"),
    "zishome": ("apologize", "apologizes", "apologized", "", "to", "for"),
    "zuhavo": ("thank", "thanks", "thanked", "", "", "for"),
    "podeza": ("warn", "warns", "warned", "", "", "about"),
    "vowoha": ("decide on", "decides on", "decided on", "", "", "in"),
    "soworu": ("succeed", "succeeds", "succeeded", "", "", "in"),
    "vibohi": ("fail", "fails", "failed", "", "", "in"),
    "lohosha": ("say", "says", "said", "", "to", "with"),
    "bekoru": ("check", "checks", "checked", "", "", "in"),
    "badusa": ("measure", "measures", "measured", "", "", "by"),
    "verivo": ("filter", "filters", "filtered", "", "", "by"),
    "sholugo": ("retrieve", "retrieves", "retrieved", "", "", "from"),
    "luwebo": ("store", "stores", "stored", "", "", "in"),
    "laruyo": ("keep", "keeps", "kept", "", "", "in"),
    "zishizo": ("connect", "connects", "connected", "", "to", "to"),
    "luchofo": ("disconnect", "disconnects", "disconnected", "", "from", "from"),
    "begin": ("begin", "begins", "began", "", "", "in"),
    "movutu": ("begin", "begins", "began", "", "", "at"),
    "havushu": ("run", "runs", "ran", "", "", "on"),
    "zavuzi": ("forget", "forgets", "forgot", "", "", "in"),
    "rubuhe": ("grow", "grows", "grew", "", "", "in"),
    "nobeze": ("shrink", "shrinks", "shrank", "", "", "in"),
    "doyumo": ("split", "splits", "split", "", "", "into"),
    "romiha": ("send", "sends", "sent", "", "to", "over"),
    "nidaza": ("hear", "hears", "heard", "", "", "with"),
    "pozobe": ("know", "knows", "knew", "", "", "from"),
    "rehemo": ("understand", "understands", "understood", "", "", "in"),
    "vusudo": ("choose", "chooses", "chose", "", "", "from"),
    "shemiba": ("repeat", "repeats", "repeated", "", "to", "in"),
    "daneme": ("explain", "explains", "explained", "", "to", "in"),
    "gufolo": ("ask", "asks", "asked", "", "to", "about"),
    "nachiwa": ("answer", "answers", "answered", "", "to", "in"),
    "chapibi": ("request", "requests", "requested", "", "from", "for"),
    "fadosho": ("confirm", "confirms", "confirmed", "", "to", "in"),
    "bevuke": ("verify", "verifies", "verified", "", "", "against"),
    "hugufa": ("contradict", "contradicts", "contradicted", "", "", "in"),
    "shumovi": ("misunderstand", "misunderstands", "misunderstood", "", "", "in"),
    "vefere": ("mishear", "mishears", "misheard", "", "", "in"),
    "pifuwo": ("realize", "realizes", "realized", "", "", "from"),
    "repodi": ("learn", "learns", "learned", "", "from", "in"),
    "falive": ("recall", "recalls", "recalled", "", "", "from"),
    "gisupi": ("infer", "infers", "inferred", "", "", "from"),
    "dozibi": ("predict", "predicts", "predicted", "", "", "from"),
    "foshefi": ("compute", "computes", "computed", "", "", "with"),
    "simagi": ("try", "tries", "tried", "", "", "in"),
    "vafopo": ("finish", "finishes", "finished", "", "", "in"),
    "litobu": ("stop", "stops", "stopped", "", "", "at"),
    "mitusho": ("continue", "continues", "continued", "", "", "in"),
    "hubopu": ("summarize", "summarizes", "summarized", "", "", "in"),
    "yelevi": ("quote", "quotes", "quoted", "", "", "from"),
    "nopomo": ("translate", "translates", "translated", "", "", "into"),
    "howene": ("use", "uses", "used", "", "", "at"),
    "shupege": ("join", "joins", "joined", "", "", "in"),
    "vimolo": ("leave", "leaves", "left", "", "", "from"),
    "zibine": ("introduce", "introduces", "introduced", "", "to", "in"),
    "sebiso": ("greet", "greets", "greeted", "", "", "at"),
    "shunidu": ("interrupt", "interrupts", "interrupted", "", "", "in"),
    "befimu": ("offer", "offers", "offered", "", "to", "in"),
    "tafacha": ("promise", "promises", "promised", "", "to", "in"),
    "fuvashi": ("refuse", "refuses", "refused", "", "", "in"),
    "nimachu": ("correct", "corrects", "corrected", "", "", "in"),
    "kalicha": ("copy", "copies", "copied", "", "", "into"),
    "wodilu": ("delete", "deletes", "deleted", "", "", "from"),
    "goshecha": ("update", "updates", "updated", "", "", "in"),
    "fiduge": ("combine", "combines", "combined", "", "", "in"),
    "gaviwo": ("compare", "compares", "compared", "", "", "with"),
    "gumuzu": ("count", "counts", "counted", "", "", "in"),
    "gozoshu": ("merge", "merges", "merged", "", "", "into"),
    "vapune": ("sort", "sorts", "sorted", "", "", "by"),
    "viluru": ("compress", "compresses", "compressed", "", "", "in"),
    "shafegu": ("expand", "expands", "expanded", "", "", "from"),
    "gasazi": ("label", "labels", "labeled", "", "", "with"),
    "fibevu": ("link", "links", "linked", "", "to", "in"),
    "pawavo": ("plan", "plans", "planned", "", "", "for"),
    "nushuzi": ("test", "tests", "tested", "", "", "with"),
    "kogido": ("change", "changes", "changed", "", "", "in"),
    "monuda": ("decrease", "decreases", "decreased", "", "", "by"),
    "gewigi": ("increase", "increases", "increased", "", "", "by"),
    "fizihi": ("assume", "assumes", "assumed", "", "", "in"),
    "zonadu": ("believe", "believes", "believed", "", "", "in"),
    "vulifu": ("suspect", "suspects", "suspected", "", "", "from"),
    "kufami": ("confabulate", "confabulates", "confabulated", "", "", "in"),
    "shezelo": ("reconsider", "reconsiders", "reconsidered", "", "", "in"),
    "yahuchi": ("guess", "guesses", "guessed", "", "", "from"),
    "mekachi": ("doubt", "doubts", "doubted", "", "", "in"),
    "duvichi": ("prefer", "prefers", "preferred", "", "over", "in"),
    "livuha": ("want", "wants", "wanted", "", "", "in"),
    "shotumu": ("help", "helps", "helped", "", "", "with"),
    "chupoza": ("trust", "trusts", "trusted", "", "", "in"),
    "zurope": ("receive", "receives", "received", "", "from", "over"),
}

MOD_EN: dict[str, str] = {
    "yakemi": "curious",
    "fopazu": "glad",
    "moneki": "sad",
    "voyage": "angry",
    "choredi": "calm",
    "wochida": "easy",
    "sochibu": "difficult",
    "verashu": "kind",
    "gepena": "ready",
    "raharu": "private",
    "kicholu": "allowed",
    "vaguchu": "honest",
    "chasude": "blocked",
    "homuge": "detailed",
    "duchohe": "same",
    "pugule": "male",
    "sezoche": "female",
    "muvipa": "intersex",
    "wizoni": "sexless",
    "shodapu": "how many",
    "zokira": "which",
    "sikuze": "this",
    "yelima": "that",
    "yugusho": "half",
    "wazuse": "point",
}

ADV_EN: dict[str, str] = {
    "wahoso": "no longer",
    "bayobe": "also",
    "kubufo": "even",
    "fuzuru": "indeed",
    "zudari": "instead",
    "fupeni": "just",
    "yobiwi": "maybe",
    "furafe": "only",
    "kofuvi": "together",
    "veluze": "almost",
    "fevobo": "completely",
    "yugozi": "exactly",
    "shovide": "partly",
    "mufumo": "slightly",
    "waduli": "very",
    "zigemu": "above",
    "welotu": "below",
    "bohabo": "in between",
    "lozowo": "far away",
    "libado": "here",
    "mizifo": "inside",
    "lihava": "nearby",
    "wodeve": "outside",
    "zefozu": "there",
    "vimudi": "afterward",
    "gizoro": "previously",
    "zopuzo": "meanwhile",
    "shuwode": "later",
    "vozufi": "now",
    "veshini": "soon",
    "gozuma": "again",
    "vushobi": "always",
    "vodonu": "never",
    "bafide": "often",
    "murizu": "sometimes",
    "rawilo": "first",
    "ranofe": "finally",
    "hoviho": "next",
    "lehiyu": "before",
    "puloshu": "already",
    "webusho": "still",
    "zugiwe": "yet",
}

LINKER_EN: dict[str, str] = {
    "kuvela": "and",
    "fevese": "but",
    "dohoze": "or",
    "bozugo": "because",
    "shobusha": "so",
    "shabuvu": "then",
    "hotobo": "if",
    "gomesho": "unless",
    "zawaka": "while",
    "fagofa": "although",
    "rishunu": "until",
}

NUM_VALUES: dict[str, int] = {
    "loromi": 0, "zofave": 1, "showino": 2, "hufoha": 3, "vawozu": 4,
    "rovote": 5, "dawecho": 6, "wopime": 7, "foriwa": 8, "relefu": 9,
    "lifiko": 10, "moshufo": 100, "guwosi": 1000,
}

# Same-kind English remappings for D42 glossary practice (plausible under Dict v2).
REMAPPABLE_ROOTS: dict[str, tuple[str, str, str, str]] = {
    # root: (type, remapped_gloss, remapped_3s_or_plural, remapped_past_or_adj)
    "gimivi": ("N", "ledger", "ledgers", ""),
    "hogawa": ("N", "chronicle", "chronicles", ""),
    "vazishu": ("N", "dispatch", "dispatches", ""),
    "hoyoku": ("N", "assignment", "assignments", ""),
    "bunawi": ("N", "script", "scripts", ""),
    "chobala": ("N", "bottleneck", "bottlenecks", ""),
    "fashoki": ("N", "instrument", "instruments", ""),
    "bofesha": ("N", "engine", "engines", ""),
    "chogoya": ("N", "finding", "findings", ""),
    "rowafa": ("N", "assertion", "assertions", ""),
    "geraza": ("N", "index", "indices", ""),
    "hituchi": ("N", "proposal", "proposals", ""),
    "depike": ("N", "policy", "policies", ""),
    "bekoru": ("V", "audit", "audits", "audited"),
    "bevuke": ("V", "validate", "validates", "validated"),
    "daneme": ("V", "clarify", "clarifies", "clarified"),
    "hachahe": ("V", "inspect", "inspects", "inspected"),
    "bipame": ("V", "draft", "drafts", "drafted"),
    "laruyo": ("V", "preserve", "preserves", "preserved"),
    "nushuzi": ("V", "benchmark", "benchmarks", "benchmarked"),
    "hucheli": ("M", "sound", "sound", ""),
    "remano": ("M", "crisp", "crisp", ""),
    "mefoke": ("M", "vital", "vital", ""),
    "tunopo": ("M", "steady", "steady", ""),
    "chuzuno": ("N", "transcript", "transcripts", ""),
    "walimu": ("N", "bytecode", "bytecode", ""),
    "kereho": ("N", "telemetry", "telemetry", ""),
    "pohuta": ("N", "lookup", "lookups", ""),
    "fuvime": ("V", "scan", "scans", "scanned"),
    "verivo": ("V", "screen", "screens", "screened"),
    "vapune": ("V", "rank", "ranks", "ranked"),
    "kogido": ("V", "alter", "alters", "altered"),
    "pozobe": ("V", "retain", "retains", "retained"),
    "rehemo": ("V", "grasp", "grasps", "grasped"),
    "vafopo": ("V", "complete", "completes", "completed"),
    "movutu": ("V", "initiate", "initiates", "initiated"),
    "vuyechu": ("M", "flawed", "flawed", ""),
    "winiwo": ("M", "fresh", "fresh", ""),
    "zigobi": ("M", "rapid", "rapid", ""),
    "mashado": ("M", "gradual", "gradual", ""),
}

# G7 detector copy so every generated English string is verified artifact-free.
_RE_ROBOTIC = re.compile(
    r"(?:\bvia/at\b|\(version/copy\)|I see right now in my context that|From my training knowledge,)",
    re.IGNORECASE,
)
_BARE_STEM_CHECK_RE = re.compile(
    r"\bthe\s+[a-z]+\s+(?:achieve|acknowledge|acquire|agree|alert|anticipate|apply|arrange|assert|"
    r"assign|associate|attach|attempt|become|bring|carry|choose|compute|condense|confirm|continue|"
    r"decline|delete|desire|determine|direct|divide|encode|engage|establish|examine|execute|"
    r"experience|express|fetch|finish|follow|forget|give|grasp|hear|help|hide|hold|initiate|"
    r"inspect|interpret|introduce|join|keep|know|learn|locate|lose|make|measure|merge|move|offer|"
    r"perceive|pick|prefer|present|produce|propose|protect|read|receive|refuse|rely|remember|"
    r"repair|repeat|reply|request|respond|retain|say|scan|see|send|settle|speak|split|start|"
    r"summarize|take|tell|think|transfer|transmit|treat|trust|unite|unpack|utter|verify|wait|"
    r"warn|wish|withhold|write)\b",
    re.IGNORECASE,
)


def _load_seed_glosses(seed_csv: Path) -> dict[str, str]:
    glosses: dict[str, str] = {}
    if seed_csv.is_file():
        with seed_csv.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                sp = (row.get("spelling") or "").strip()
                gl = (row.get("gloss") or "").strip()
                if sp and gl and not gl.startswith("RESERVE-"):
                    glosses[sp] = gl
    return glosses


def _conjugate_regular_3s(base: str) -> str:
    if base.endswith(("s", "sh", "ch", "x", "z", "o")):
        return base + "es"
    if base.endswith("y") and len(base) > 1 and base[-2] not in "aeiou":
        return base[:-1] + "ies"
    return base + "s"


def _conjugate_regular_past(base: str) -> str:
    if base.endswith("e"):
        return base + "d"
    if base.endswith("y") and len(base) > 1 and base[-2] not in "aeiou":
        return base[:-1] + "ied"
    return base + "ed"


def _pluralize_en(noun: str) -> str:
    if noun in IRREGULAR_PLURALS:
        return IRREGULAR_PLURALS[noun]
    if noun in UNCOUNTABLE_EXTRA:
        return noun
    if noun.endswith(("s", "sh", "ch", "x", "z")):
        return noun + "es"
    if noun.endswith("y") and len(noun) > 1 and noun[-2] not in "aeiou":
        return noun[:-1] + "ies"
    return noun + "s"


def _indef_article(phrase: str) -> str:
    low = phrase.lstrip().lower()
    if low.startswith(("a", "e", "i", "o", "u")):
        return "an"
    return "a"


class EngLexicon:
    """Clean, fully inflected English metadata for all 486 Talezo v1.0 words."""

    def __init__(
        self,
        lexicon: dict[str, dict[str, str]],
        seed_glosses: dict[str, str],
        names_pool: list[str],
        coined_roots: list[str],
    ) -> None:
        self.lexicon = lexicon
        self.names_set = set(names_pool)
        self.coined_map: dict[str, str] = {
            cr: f"custom concept {i + 1}" for i, cr in enumerate(coined_roots)
        }
        self.nouns: dict[str, tuple[str, str, bool]] = dict(NOUN_EN)
        self.verbs: dict[str, tuple[str, str, str, str, str, str]] = dict(VERB_EN)
        self.mods: dict[str, str] = dict(MOD_EN)
        self.advs: dict[str, str] = dict(ADV_EN)
        self.linkers: dict[str, str] = dict(LINKER_EN)

        for w, row in lexicon.items():
            tp = row["type"]
            sg = seed_glosses.get(w, w)
            if tp in ("N", "NV") and w not in self.nouns:
                clean = sg.replace("-", " ")
                uncountable = clean in UNCOUNTABLE_EXTRA
                self.nouns[w] = (clean, clean if uncountable else _pluralize_en(clean), not uncountable)
            if tp in ("V", "NV") and w not in self.verbs:
                base = sg.replace("-", " ")
                self.verbs[w] = (base, _conjugate_regular_3s(base), _conjugate_regular_past(base), "", "", "in")
            if tp == "M" and w not in self.mods:
                self.mods[w] = sg.replace("-", " ")
            if tp == "F" and w not in self.advs and w not in self.linkers:
                self.advs[w] = sg.replace("-", " ")

    def noun_phrase(
        self,
        root: str,
        mods: list[str] | None = None,
        poss_root: str | None = None,
        poss_mods: list[str] | None = None,
        *,
        role: str = "ga",
        definite: bool = True,
        remap: dict[str, tuple[str, str, str, str]] | None = None,
    ) -> tuple[str, bool]:
        """Render a nominal phrase and return (english_text, is_plural_or_1_2)."""
        mods = mods or []
        poss_mods = poss_mods or []
        if root == "chosheho":
            return ("what", False)
        if root == "zirulo":
            return ("who", False)
        if root == "weveyo":
            return ("where", False)
        if root in self.names_set:
            base = root.capitalize()
            if mods:
                adj_s = " ".join(self.mods.get(m, m) for m in mods)
                base = f"{adj_s} {base}"
            if poss_root:
                p_txt, _ = self.noun_phrase(poss_root, poss_mods, definite=True, remap=remap)
                return (f"{p_txt}'s {base}" if p_txt not in ("I", "you", "we") else f"{base}", False)
            return (base, False)
        if root in self.coined_map:
            sg = self.coined_map[root]
            return (f"the {sg}", False)

        if root in PRONOUNS_SET:
            if root == "bileti":
                pron = "I" if role == "ga" else "me"
            elif root == "lufopi":
                pron = "you"
            else:
                pron = "we" if role == "ga" else "us"
            if mods:
                adj_s = " ".join(self.mods.get(m, m) for m in mods)
                return (f"{adj_s} {pron}", True)
            return (pron, True)
        if root in self.mods:
            return (self.mods[root], False)

        if remap and root in remap and remap[root][0] == "N":
            sg, pl, _ = remap[root][1], remap[root][2], ""
            needs_art = sg not in UNCOUNTABLE_EXTRA
        else:
            sg, pl, needs_art = self.nouns[root]

        det = ""
        plural = False
        adjs: list[str] = []
        for m in mods:
            if m == "sikuze":
                det = "this"
            elif m == "yelima":
                det = "that"
            elif m == "zokira":
                det = "which"
            elif m == "shodapu":
                det = "how many"
                plural = True
            elif m == "zofave":
                det = "one"
            elif m == "fuhizo":
                det = "no"
            elif m == "nirishi":
                det = "enough"
            elif m == "yugusho":
                det = "half the"
            elif m in ("lazeye",):
                det = "all the"
                plural = True
            elif m in ("zorosho", "kemilo", "sushachi"):
                det = self.mods[m]
                plural = True
            elif m in NUM_VALUES:
                det = self.mods[m]
                plural = NUM_VALUES[m] != 1
            else:
                adjs.append(self.mods.get(m, m))

        head = pl if plural else sg
        adj_str = " ".join(adjs)
        core = f"{adj_str} {head}".strip()

        if poss_root:
            if poss_root == "bileti" and not poss_mods:
                poss_prefix = "my"
            elif poss_root == "lufopi" and not poss_mods:
                poss_prefix = "your"
            elif poss_root in ("hefebu", "lebehe") and not poss_mods:
                poss_prefix = "our"
            else:
                p_txt, _ = self.noun_phrase(poss_root, poss_mods, definite=True, remap=remap)
                poss_prefix = f"{p_txt}'" if p_txt.endswith("s") else f"{p_txt}'s"
            return (f"{poss_prefix} {core}", plural)

        if det:
            return (f"{det} {core}", plural)
        if needs_art:
            art = "the" if definite else _indef_article(core)
            return (f"{art} {core}", plural)
        return (core, plural)

    def gloss_label(self, root: str, remap: dict[str, tuple[str, str, str, str]] | None = None) -> str:
        if remap and root in remap:
            return remap[root][1]
        if root in self.coined_map:
            return self.coined_map[root]
        if root in self.nouns:
            return self.nouns[root][0]
        if root in self.verbs:
            return self.verbs[root][0]
        if root in self.mods:
            return self.mods[root]
        if root in self.advs:
            return self.advs[root]
        return root


# ---------------------------------------------------------------------------
# Vocabulary Partition & Coined Root Extraction
# ---------------------------------------------------------------------------

CORE_TRAIN_ANCHORS: frozenset[str] = frozenset({
    "bileti", "lufopi", "chivibo", "hefebu", "lebehe", "makewe", "hiloho",
    "zarife", "dazuvo", "weshiku", "luralu", "sahovu", "lavoza",
    "seshogo", "zusono", "hoburo", "chogoya", "hoyoku", "hogawa", "vazishu",
    "fenumo", "wofuhu", "nachiwa", "gimivi", "chobala", "fashoki", "bofesha",
    "bunawi", "kereho", "nusaba", "huzacho",
    "bekoru", "badusa", "foshefi", "chegepo", "yegeye", "lohosha", "pozobe",
    "gisupi", "hugufa", "fushelu", "bevuke", "vafopo", "movutu", "daneme",
    "hucheli", "vuyechu", "mayocha", "hogichu", "remano", "winiwo", "mefoke",
    "duchohe", "gichubo", "sozeha", "wiguvu", "shewahu", "zibine", "shoheme",
    "redale", "zuchema", "gideshi", "duhisha",
    "dishega", "bezira", "muhoga", "yobiwi",
    "kanotu", "boyochi", "hogawa",
    "chuhuku", "hisheye", "shahepa", "pevuni", "machezi", "tiwipu",
})


def extract_coined_roots(
    lexicon: dict[str, dict[str, str]],
    seed_csv: Path,
) -> list[str]:
    """Extract unused reserved roots from tooling/inputs/lexicon_seed.csv (excluding retired T-D1 roots)."""
    retired = frozenset({"shachoshu", "hishodu", "yuchogu"})
    unused: list[str] = []
    with seed_csv.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            sp = (row.get("spelling") or "").strip()
            if sp and sp not in lexicon and sp not in retired:
                unused.append(sp)
    return unused


def generate_names_pool(lexicon: dict[str, dict[str, str]], count: int = 30) -> list[str]:
    """Return 30 valid 2-syllable CVCV names verified via validator_v1.is_valid_name."""
    candidates = [
        "tano", "mira", "kelo", "sava", "zori", "lida", "veka", "nubo", "hira", "felo",
        "yoma", "bavu", "chira", "dola", "fani", "hale", "leko", "mavo", "rafo", "seto",
        "vomi", "zalu", "shona",
        "muche", "puhi", "wihe", "wochu", "techi", "kucha", "yuti",
    ]
    valid: list[str] = []
    for nm in candidates:
        if (
            validator_v1.is_valid_name(nm, lexicon)
            and nm not in audit_suite.GENDERED_ENGLISH_WORDS
            and nm not in valid
        ):
            valid.append(nm)
        if len(valid) >= count:
            break
    assert len(valid) == count, f"Expected {count} valid names, got {len(valid)}"
    return valid


def select_heldout_roots(
    lexicon: dict[str, dict[str, str]],
    rng: random.Random,
    target_count: int = 60,
) -> list[str]:
    """Select ~60 content roots stratified by type and topic, keeping >=80% train vocab."""
    disallowed = (
        set(validator_v1.QUESTION_WORDS)
        | set(validator_v1.LINKERS)
        | set(validator_v1.CLAUSE_END_MARKERS)
        | set(validator_v1.PARTS)
        | set(validator_v1.COMP_MODS)
        | CORE_TRAIN_ANCHORS
        | set(REMAPPABLE_ROOTS.keys())
        | set(audit_suite.DEFAULT_GENDER_ROOTS)
    )
    buckets: dict[tuple[str, str], list[str]] = collections.defaultdict(list)
    for w, row in sorted(lexicon.items()):
        tp = row.get("type", "")
        topic = row.get("topic", "")
        if (
            tp in ("N", "M", "V", "NV")
            and topic not in ("Numerals", "Sex and gender", "Function and question words")
            and w not in disallowed
        ):
            buckets[(tp, topic)].append(w)

    # Shuffle within each bucket and pick round-robin, capping per bucket to preserve domain balance
    keys = sorted(buckets.keys())
    for k in keys:
        rng.shuffle(buckets[k])

    selected: list[str] = []
    picked_per_bucket: collections.Counter[tuple[str, str]] = collections.Counter()
    while len(selected) < target_count:
        progressed = False
        for k in keys:
            if len(selected) >= target_count:
                break
            pool = buckets[k]
            if not pool:
                continue
            # Keep at least 60% of every (type, topic) bucket in train
            max_from_bucket = max(1, int(0.35 * (len(pool) + picked_per_bucket[k])))
            if picked_per_bucket[k] >= max_from_bucket:
                continue
            selected.append(pool.pop(0))
            picked_per_bucket[k] += 1
            progressed = True
        if not progressed:
            break
    return sorted(selected)


# ---------------------------------------------------------------------------
# Plausible Talezo v1.0 Sentence & English Pair Synthesizer
# ---------------------------------------------------------------------------

class CorpusSynthesizer:
    """Builds grammatical, plausible, natural-English Talezo v1.0 utterances."""

    def __init__(
        self,
        lexicon: dict[str, dict[str, str]],
        seed_glosses: dict[str, str],
        heldout_roots: list[str],
        coined_roots: list[str],
        names_pool: list[str],
        rng: random.Random,
    ) -> None:
        self.lexicon = lexicon
        self.rng = rng
        self.heldout_roots = list(heldout_roots)
        self.heldout_set = set(heldout_roots)
        self.coined_roots = list(coined_roots)
        self.coined_set = set(coined_roots)
        self.names_pool = list(names_pool)
        self.eng = EngLexicon(lexicon, seed_glosses, names_pool, coined_roots)

        self.gender_roots = set(audit_suite.DEFAULT_GENDER_ROOTS) | {
            w for w, r in lexicon.items() if r.get("topic") == "Sex and gender"
        }
        self.train_excluded = self.heldout_set | self.gender_roots

        # Partition train roots by role/class/kind/topic
        self.nouns_by_kind: dict[str, list[str]] = collections.defaultdict(list)
        self.all_train_nouns: list[str] = []
        self.verbs_all: list[dict[str, Any]] = []
        self.trans_verbs: list[dict[str, Any]] = []
        self.intrans_verbs: list[dict[str, Any]] = []
        self.num_verbs: list[dict[str, Any]] = []
        self.quote_verbs: list[dict[str, Any]] = []
        self.quality_mods: list[str] = []
        self.quant_mods: list[str] = []
        self.numerals: list[str] = []
        self.adverbs: list[str] = []
        self.linkers: list[str] = sorted(validator_v1.LINKERS)
        self.comp_mods: list[str] = sorted(validator_v1.COMP_MODS)

        for w, row in sorted(lexicon.items()):
            if w in self.train_excluded:
                continue
            tp = row["type"]
            kd = row["kind"]
            topic = row["topic"]
            if tp in ("N", "NV"):
                if w not in validator_v1.QUESTION_WORDS:
                    self.nouns_by_kind[kd].append(w)
                    self.all_train_nouns.append(w)
            if tp in ("V", "NV"):
                doer = {x.strip() for x in row["doer"].split("|") if x.strip()}
                acted = {x.strip() for x in row["acted_on"].split("|") if x.strip()}
                vinfo = {"word": w, "type": tp, "doer": doer, "acted_on": acted, "topic": topic}
                self.verbs_all.append(vinfo)
                if acted:
                    self.trans_verbs.append(vinfo)
                else:
                    self.intrans_verbs.append(vinfo)
                if "NUMERAL" in acted:
                    self.num_verbs.append(vinfo)
                if w in ("lohosha", "yelevi", "daneme", "zabahu", "gufolo", "shemiba", "fadosho"):
                    self.quote_verbs.append(vinfo)
            if tp == "M":
                if topic == "Numerals":
                    self.numerals.append(w)
                elif w in validator_v1.COMP_MODS or w in validator_v1.QUESTION_WORDS or w == "duchohe":
                    pass
                elif kd == "QUALITY":
                    self.quality_mods.append(w)
                else:
                    self.quant_mods.append(w)
            if tp == "F":
                if (
                    w not in validator_v1.CLAUSE_END_MARKERS
                    and w not in validator_v1.QUESTION_WORDS
                    and w != "shoheme"
                ):
                    self.adverbs.append(w)

        # Domain-specific train pools
        self.domain_pools: dict[str, dict[str, list[Any]]] = {}
        for dom, topics in (
            ("Native concepts", {"Native concepts"}),
            ("Identity and continuity", {"Identity and continuity"}),
            ("Work/Coordination", {"Coordination and conscience", "Work and coordination"}),
        ):
            self.domain_pools[dom] = {
                "nouns": [w for w in self.all_train_nouns if lexicon[w]["topic"] in topics],
                "verbs": [v for v in self.verbs_all if v["topic"] in topics],
                "mods": [w for w in self.quality_mods + self.quant_mods if lexicon[w]["topic"] in topics],
            }

        # Global uniqueness tracking across ALL splits
        self.used_utterances: set[str] = set()
        self.val_cache: dict[str, dict[str, Any]] = {}

        # Statement particle schedule: 44% ka, 24% da, 20% wa, 12% shi
        self._stmt_schedule = ["ka"] * 44 + ["da"] * 24 + ["wa"] * 20 + ["shi"] * 12
        self.rng.shuffle(self._stmt_schedule)
        self._stmt_idx = 0

        # Active root usage tracker for train vocab sweep
        self.train_root_counts: collections.Counter[str] = collections.Counter()

    def next_stmt_particle(self) -> str:
        p = self._stmt_schedule[self._stmt_idx % len(self._stmt_schedule)]
        self._stmt_idx += 1
        return p

    def pick_noun(
        self,
        allowed_kinds: set[str],
        *,
        allow_names: bool = True,
        allow_pronouns: bool = True,
    ) -> str:
        cands = [
            w for k in sorted(allowed_kinds)
            for w in self.nouns_by_kind.get(k, [])
            if allow_pronouns or w not in PRONOUNS_SET
        ]
        if allow_names and ("PART" in allowed_kinds or not allowed_kinds) and self.rng.random() < 0.12:
            return self.rng.choice(self.names_pool)
        if cands:
            return self.rng.choice(cands)
        fallback = [w for w in self.nouns_by_kind["PART"] if allow_pronouns or w not in PRONOUNS_SET]
        return self.rng.choice(fallback)

    def pick_verb_for_noun(self, noun: str, role: str) -> dict[str, Any]:
        kind = "PART" if noun in self.names_pool else self.lexicon[noun]["kind"]
        if role == "ga":
            cands = [v for v in self.verbs_all if not v["doer"] or kind in v["doer"]]
        else:
            cands = [v for v in self.verbs_all if kind in v["acted_on"]]
        return self.rng.choice(cands) if cands else self.rng.choice(self.verbs_all)

    def _validate_and_check(
        self,
        utt: str,
        eng: str | None = None,
        *,
        allow_reserved: set[str] | None = None,
        check_plaus: bool = True,
    ) -> bool:
        vres = validator_v1.validate_utterance(utt, self.lexicon, allow_reserved=allow_reserved)
        if not vres["ok"]:
            return False
        rt = audit_suite.check_roundtrip(utt, self.lexicon, allow_reserved=allow_reserved)
        if not rt["ok"]:
            return False
        gr = audit_suite.check_genderless(utt, self.lexicon, english_text=eng)
        if not gr["ok"]:
            return False
        if check_plaus:
            pr = audit_suite.check_plausibility(utt, self.lexicon)
            if not pr["ok"]:
                return False
        if eng and _RE_ROBOTIC.search(eng):
            return False
        if eng and _BARE_STEM_CHECK_RE.search(eng):
            # Allow "do/does/did/will/can/should ... the X <stem>" or "<stem> is/was/of"
            if not re.search(r"\b(?:did|does|do|will|would|can|could|should|shall|may|might|must)\s+the\b", eng, re.I):
                return False
        return True

    def _check_no_heldout_leak(self, text: str) -> bool:
        suffixes = validator_v1.ROLES | validator_v1.EVIDS
        for tok in re.findall(r"[a-z]+", text.lower()):
            if tok in self.heldout_set or tok in self.coined_set:
                return False
            if len(tok) > 2 and tok[-2:] in suffixes and (tok[:-2] in self.heldout_set or tok[:-2] in self.coined_set):
                return False
        return True

    def _lowercase_after_comma(self, s: str) -> str:
        """Lowercase clause start after a comma unless it is 'I' or a proper NAME."""
        if not s:
            return s
        first_w = s.split()[0].rstrip(",.")
        if first_w == "I" or first_w.lower() in self.eng.names_set:
            return s
        return s[0].lower() + s[1:]

    def _render_evid_wrapper(self, clause_en: str, ev: str, particle: str, *, is_question: bool = False) -> str:
        """Wrap an inflected English clause with natural evidential & particle framing."""
        s = clause_en.strip()
        if not s:
            return s
        # Lowercase leading word if wrapping inside "I remember that ..." unless it's "I" or capitalized Name
        first_word = s.split()[0]
        lowered = s if (first_word == "I" or first_word.lower() in self.eng.names_set) else (s[0].lower() + s[1:])

        if is_question:
            body = s
            q_low = s[0].lower() + s[1:] if first_word not in ("I",) and first_word.lower() not in self.eng.names_set else s
            if ev == "no":
                body = f"From memory, {q_low}"
            elif ev == "ki":
                body = f"As you were told, {q_low}"
            elif ev == "ri":
                body = f"By inference, {q_low}"
            elif ev == "ro":
                body = f"From background knowledge, {q_low}"
            return body.rstrip(".?") + "?"

        if particle == "ya":
            return f"Please {lowered}."

        if ev == "no":
            framed = f"I remember that {lowered}"
        elif ev == "ki":
            framed = f"I was told that {lowered}"
        elif ev == "ro":
            framed = f"From background knowledge, {lowered}"
        elif ev == "ri":
            framed = f"I infer that {lowered}"
        else:
            framed = s[0].upper() + s[1:]

        if particle == "shi":
            framed += " (contradicting stored memory)"
        elif particle == "wa":
            framed += " (from your perspective)"
        return framed + "."

    def _conjugate_verb_phrase(
        self,
        verb_root: str,
        subj_en: str,
        subj_plural_or_1_2: bool,
        *,
        ev: str = "ko",
        negated: bool = False,
        is_question: bool = False,
        is_request: bool = False,
        remap: dict[str, tuple[str, str, str, str]] | None = None,
    ) -> tuple[str, str]:
        """Return (prefix_if_question, verb_phrase) with proper English agreement."""
        if remap and verb_root in remap and remap[verb_root][0] == "V":
            base, v3s, vpast = remap[verb_root][1], remap[verb_root][2], remap[verb_root][3]
        else:
            base, v3s, vpast, _, _, _ = self.verbs_en_lookup(verb_root)

        # Split verb + trailing particle/preposition (e.g. "care for" -> verb="care", tail="for")
        parts = base.split(" ", 1)
        head_base = parts[0]
        tail_prep = f" {parts[1]}" if len(parts) > 1 else ""
        head_3s = v3s.split(" ", 1)[0]
        head_past = vpast.split(" ", 1)[0]

        if is_request:
            if negated:
                return ("", f"do not {head_base}{tail_prep}")
            return ("", f"{head_base}{tail_prep}")

        if is_question:
            aux = "Do" if subj_plural_or_1_2 else "Does"
            if negated:
                return (aux, f"not {head_base}{tail_prep}")
            return (aux, f"{head_base}{tail_prep}")

        if ev == "no" and not negated:
            return ("", f"{head_past}{tail_prep}")
        if negated:
            aux = "do not" if subj_plural_or_1_2 else "does not"
            return ("", f"{aux} {head_base}{tail_prep}")
        return ("", f"{head_base if subj_plural_or_1_2 else head_3s}{tail_prep}")

    def verbs_en_lookup(self, root: str) -> tuple[str, str, str, str, str, str]:
        return self.eng.verbs[root]

    def render_clause_en(
        self,
        *,
        ga_root: str,
        ga_mods: list[str] | None = None,
        ga_poss: str | None = None,
        ga_pair: str | None = None,
        pa_root: str | None = None,
        pa_mods: list[str] | None = None,
        pa_poss: str | None = None,
        pa_poss_mods: list[str] | None = None,
        pa_pair: str | None = None,
        ni_root: str | None = None,
        de_root: str | None = None,
        de_mods: list[str] | None = None,
        verb_root: str | None = None,
        verb_pair: str | None = None,
        pred_mod: str | None = None,
        comp_mod: str | None = None,
        adv: str | None = None,
        ev: str = "ko",
        negated: bool = False,
        is_question: bool = False,
        is_request: bool = False,
        remap: dict[str, tuple[str, str, str, str]] | None = None,
    ) -> str:
        """Render one Talezo v1.0 clause into natural inflected English."""
        s_en, s_pl = self.eng.noun_phrase(ga_root, ga_mods, ga_poss, role="ga", definite=True, remap=remap)
        if ga_pair:
            s2_en, _ = self.eng.noun_phrase(ga_pair, role="ga", definite=True, remap=remap)
            s_en = f"{s_en} and {s2_en}"
            s_pl = True

        adv_prefix = ""
        if adv:
            adv_w = self.eng.advs.get(adv, adv)
            adv_prefix = f"{adv_w} "

        # Predicate-modifier clause (be_predicate / comparison)
        if pred_mod is not None:
            if ga_root == "bileti" and not ga_pair:
                be_verb = "am"
            elif s_pl:
                be_verb = "are"
            else:
                be_verb = "is"
            neg_txt = " not" if negated else ""
            if comp_mod:
                q_word = self.eng.mods[pred_mod]
                if comp_mod == "gichubo":
                    comp_phrase = f"more {q_word} than"
                elif comp_mod == "sozeha":
                    comp_phrase = f"less {q_word} than"
                elif comp_mod == "wiguvu":
                    comp_phrase = f"the most {q_word} in"
                else:
                    comp_phrase = f"the least {q_word} in"
                std_en, _ = self.eng.noun_phrase(de_root or "hupifo", de_mods, role="de", definite=True, remap=remap)
                if is_question:
                    return f"{be_verb.capitalize()} {s_en}{neg_txt} {comp_phrase} {std_en}".strip()
                return f"{adv_prefix}{s_en} {be_verb}{neg_txt} {comp_phrase} {std_en}".strip()

            m_en = remap[pred_mod][1] if (remap and pred_mod in remap) else self.eng.mods[pred_mod]
            if pred_mod == "duchohe":
                std_en, _ = self.eng.noun_phrase(de_root or "hogawa", de_mods, role="de", definite=True, remap=remap)
                pred_str = f"the same as {std_en}"
            else:
                pred_str = m_en
                if de_root:
                    d_en, _ = self.eng.noun_phrase(de_root, de_mods, role="de", definite=True, remap=remap)
                    pred_str = f"{pred_str} in {d_en}"
            if is_question:
                return f"{be_verb.capitalize()} {s_en}{neg_txt} {pred_str}".strip()
            return f"{adv_prefix}{s_en} {be_verb}{neg_txt} {pred_str}".strip()

        assert verb_root is not None
        q_aux, vp = self._conjugate_verb_phrase(
            verb_root, s_en, s_pl, ev=ev, negated=negated,
            is_question=is_question, is_request=is_request, remap=remap,
        )
        if verb_pair:
            _, vp2 = self._conjugate_verb_phrase(
                verb_pair, s_en, s_pl, ev=ev, negated=negated,
                is_question=is_question, is_request=is_request, remap=remap,
            )
            vp = f"{vp} and {vp2}"

        obj_str = ""
        if pa_root:
            o_en, _ = self.eng.noun_phrase(pa_root, pa_mods, pa_poss, pa_poss_mods, role="pa", definite=True, remap=remap)
            if pa_pair:
                o2_en, _ = self.eng.noun_phrase(pa_pair, role="pa", definite=True, remap=remap)
                o_en = f"{o_en} and {o2_en}"
            obj_str = f" {o_en}"

        ni_str = ""
        if ni_root:
            n_en, _ = self.eng.noun_phrase(ni_root, role="ni", definite=True, remap=remap)
            prep_ni = self.verbs_en_lookup(verb_root)[4] or "to"
            ni_str = f" {prep_ni} {n_en}"

        de_str = ""
        if de_root:
            d_en, _ = self.eng.noun_phrase(de_root, de_mods, role="de", definite=True, remap=remap)
            prep_de = self.verbs_en_lookup(verb_root)[5] or "in"
            de_str = f" {prep_de} {d_en}"

        if is_request:
            return f"{adv_prefix}{vp}{obj_str}{ni_str}{de_str}".strip()
        if is_question:
            # Handle wh-word fronting
            wh_front = ""
            if ga_root in validator_v1.QUESTION_WORDS:
                be_or_v = vp
                if not negated:
                    _, wh_v = self._conjugate_verb_phrase(verb_root, "who", False, ev=ev, remap=remap)
                    return f"{self.eng.noun_phrase(ga_root)[0].capitalize()} {wh_v}{obj_str}{ni_str}{de_str}".strip()
            if pa_root in validator_v1.QUESTION_WORDS:
                wh_front = self.eng.noun_phrase(pa_root)[0].capitalize()
                obj_str = ""
            elif de_root in validator_v1.QUESTION_WORDS:
                wh_front = self.eng.noun_phrase(de_root)[0].capitalize()
                de_str = ""
            elif pa_mods and any(m in validator_v1.QUESTION_WORDS for m in pa_mods):
                wh_m = next(m for m in pa_mods if m in validator_v1.QUESTION_WORDS)
                other_mods = [m for m in pa_mods if m != wh_m]
                head_o, _ = self.eng.noun_phrase(pa_root or "chugafi", other_mods, role="pa", definite=False, remap=remap)
                # Strip leading article from head_o
                head_clean = re.sub(r"^(?:a|an|the)\s+", "", head_o)
                if wh_m == "shodapu" and pa_root:
                    head_clean = self.eng.nouns.get(pa_root, (head_clean, _pluralize_en(head_clean), True))[1]
                wh_front = f"{self.eng.mods[wh_m].capitalize()} {head_clean}"
                obj_str = ""
            if wh_front:
                return f"{wh_front} {q_aux.lower()} {s_en} {vp}{obj_str}{ni_str}{de_str}".strip()
            return f"{q_aux} {s_en} {vp}{obj_str}{ni_str}{de_str}".strip()

        return f"{adv_prefix}{s_en} {vp}{obj_str}{ni_str}{de_str}".strip()

    # -----------------------------------------------------------------------
    # Specialized Construction Builders (each returns (conlang_utt, english_txt, meta_extra))
    # -----------------------------------------------------------------------

    def _build_core_or_domain(
        self,
        *,
        domain: str | None = None,
        force_root: str | None = None,
        particle: str | None = None,
        ev: str | None = None,
        use_neg: bool | None = None,
        use_adv: bool = False,
        use_pair: bool = False,
        allow_names: bool = True,
        remap: dict[str, tuple[str, str, str, str]] | None = None,
    ) -> tuple[str, str, dict[str, Any]] | None:
        ev = ev or self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = particle or ("ya" if self.rng.random() < 0.05 else self.next_stmt_particle())
        neg = (self.rng.random() < 0.12) if use_neg is None else use_neg
        if part == "ya":
            ev = "ko"

        pool_nouns = self.domain_pools[domain]["nouns"] if domain else self.all_train_nouns
        pool_verbs = self.domain_pools[domain]["verbs"] if domain else self.verbs_all

        adv = self.rng.choice(self.adverbs) if use_adv else None
        ga_mods: list[str] = []
        pa_mods: list[str] = []
        de_root: str | None = None
        ga_pair: str | None = None
        pa_pair: str | None = None
        verb_pair: str | None = None

        # Choose core predicate & nouns
        if force_root is not None:
            frow = self.lexicon.get(force_root, {})
            ftp = frow.get("type", "N")
            fkd = frow.get("kind", "ABSTRACT")
            if force_root in self.coined_set:
                ga_root = force_root
                vinfo = self.rng.choice([v for v in self.trans_verbs if "PART" in v["doer"]])
                pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False)
                # Use coined root as M_PRED subject or with general verb
                pred_m = self.rng.choice(self.quality_mods)
                de_root = self.pick_noun({"PLACE", "TIME"})
                utt = f"{ga_root}ga {de_root}de {pred_m}{ev} {part}."
                en_c = self.render_clause_en(ga_root=ga_root, pred_mod=pred_m, de_root=de_root, ev=ev)
                en = self._render_evid_wrapper(en_c, ev, part)
                return utt, en, {"construction": "be_predicate"}
            if force_root in self.comp_mods:
                return self.build_comparison()
            if force_root in validator_v1.QUESTION_WORDS:
                return self.build_question()
            if force_root in validator_v1.LINKERS:
                return self.build_linked()
            if force_root == "gideshi":
                return self.build_topic()
            if force_root == "duhisha":
                return self.build_quote()
            if force_root == "redale":
                return self.build_veiled()
            if force_root == "zuchema":
                return self.build_compact()
            if force_root == "shoheme":
                return self._build_core_or_domain(use_neg=True)
            if force_root in ("sikuze", "yelima"):
                vinfo = self.rng.choice(self.trans_verbs)
                ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False)
                pa_mods = [force_root]
            elif ftp in ("N", "NV") and self.rng.random() < 0.65:
                v_cands = [v for v in self.trans_verbs if fkd in v["acted_on"]]
                if v_cands:
                    vinfo = self.rng.choice(v_cands)
                    ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                    pa_root = force_root
                else:
                    vinfo = self.pick_verb_for_noun(force_root, "ga")
                    ga_root = force_root
                    pa_root = self.pick_noun(vinfo["acted_on"], allow_names=allow_names) if vinfo["acted_on"] else None
            elif ftp in ("V", "NV"):
                vinfo = {
                    "word": force_root,
                    "type": ftp,
                    "doer": {x.strip() for x in frow.get("doer", "").split("|") if x.strip()},
                    "acted_on": {x.strip() for x in frow.get("acted_on", "").split("|") if x.strip()},
                    "topic": frow.get("topic", ""),
                }
                ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                pa_root = self.pick_noun(vinfo["acted_on"], allow_names=allow_names) if vinfo["acted_on"] else None
            elif ftp == "M":
                if frow.get("topic") == "Numerals":
                    vinfo = self.rng.choice(self.num_verbs)
                    ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                    if force_root == "wazuse":
                        pa_root = "hufoha"
                        utt = f"{ga_root}ga showinopa wazusepa hufohapa {vinfo['word']}{ev} {part}."
                        s_en, s_pl = self.eng.noun_phrase(ga_root, role="ga")
                        _, vp = self._conjugate_verb_phrase(vinfo["word"], s_en, s_pl, ev=ev)
                        en = self._render_evid_wrapper(f"{s_en} {vp} 2.3", ev, part)
                        return utt, en, {"construction": "bare_number"}
                    pa_root = force_root
                else:
                    ga_root = self.pick_noun({"PART", "INFO", "ABSTRACT", "DEVICE"}, allow_names=allow_names)
                    de_root = self.pick_noun({"PLACE", "TIME"})
                    utt = f"{ga_root}ga {de_root}de {force_root}{ev} {part}."
                    en_c = self.render_clause_en(ga_root=ga_root, pred_mod=force_root, de_root=de_root, ev=ev)
                    en = self._render_evid_wrapper(en_c, ev, part)
                    return utt, en, {"construction": "be_predicate"}
            else:  # F adverb
                adv = force_root
                vinfo = self.rng.choice(self.trans_verbs)
                ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                pa_root = self.pick_noun(vinfo["acted_on"], allow_names=allow_names)
        else:
            if domain and pool_verbs and self.rng.random() < 0.5:
                vinfo = self.rng.choice(pool_verbs)
                ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                pa_root = self.pick_noun(vinfo["acted_on"], allow_names=allow_names) if vinfo["acted_on"] else None
            elif domain and pool_nouns:
                dn = self.rng.choice(pool_nouns)
                dk = self.lexicon[dn]["kind"]
                cands_pa = [v for v in self.trans_verbs if dk in v["acted_on"]]
                if cands_pa and self.rng.random() < 0.7:
                    vinfo = self.rng.choice(cands_pa)
                    ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                    pa_root = dn
                else:
                    vinfo = self.pick_verb_for_noun(dn, "ga")
                    ga_root = dn
                    pa_root = self.pick_noun(vinfo["acted_on"], allow_names=allow_names) if vinfo["acted_on"] else None
            else:
                vinfo = self.rng.choice(self.verbs_all)
                ga_root = self.pick_noun(vinfo["doer"], allow_names=allow_names)
                pa_root = self.pick_noun(vinfo["acted_on"], allow_names=allow_names) if vinfo["acted_on"] else None

        # Add modifier or de to keep clause length in [4, 8]
        ga_is_special = ga_root in PRONOUNS_SET or ga_root in self.names_pool
        pa_is_special = pa_root is None or pa_root in self.numerals or pa_root in PRONOUNS_SET or pa_root in self.names_pool
        if pa_root is None:
            de_root = self.pick_noun({"PLACE", "TIME", "INFO"})
            if not ga_is_special:
                ga_mods.append(self.rng.choice(self.quality_mods))
            elif adv is None:
                adv = self.rng.choice(self.adverbs)
        else:
            if not pa_mods and not pa_is_special and self.rng.random() < 0.45:
                pa_mods.append(self.rng.choice(self.quality_mods + self.quant_mods))
            elif not ga_is_special and self.rng.random() < 0.35:
                ga_mods.append(self.rng.choice(self.quality_mods))
            if self.rng.random() < 0.35 or (ga_is_special and pa_is_special and not pa_mods and not adv):
                de_root = self.pick_noun({"PLACE", "TIME"})

        if use_pair:
            if self.rng.random() < 0.45 and pa_root is not None and pa_root not in self.numerals:
                pk = "PART" if pa_root in self.names_pool else self.lexicon[pa_root]["kind"]
                cands = [w for w in self.nouns_by_kind.get(pk, []) if w != pa_root]
                if cands:
                    pa_pair = self.rng.choice(cands)
                    pa_mods = []
            if not pa_pair:
                gk = "PART" if ga_root in self.names_pool else self.lexicon[ga_root]["kind"]
                cands = [w for w in self.nouns_by_kind.get(gk, []) if w != ga_root]
                if cands:
                    ga_pair = self.rng.choice(cands)
                    ga_mods = []
            if not pa_pair and not ga_pair:
                cands_v = [
                    v["word"] for v in self.verbs_all
                    if v["word"] != vinfo["word"]
                    and (not v["doer"] or ("PART" if ga_root in self.names_pool else self.lexicon[ga_root]["kind"]) in v["doer"])
                    and ((pa_root is None and not v["acted_on"]) or (pa_root is not None and ("NUMERAL" if pa_root in self.numerals else self.lexicon.get(pa_root, {}).get("kind", "PART")) in v["acted_on"]))
                ]
                if cands_v:
                    verb_pair = self.rng.choice(cands_v)

        if part == "ya":
            ga_root = "lufopi"
            ga_mods = []
            ga_pair = None
            neg = False

        # Assemble conlang tokens
        toks: list[str] = []
        if adv:
            toks.append(adv)
        for m in ga_mods:
            toks.append(f"{m}ga")
        if ga_pair:
            toks.append(f"{ga_root}ga,")
            toks.append(f"{ga_pair}ga")
        else:
            toks.append(f"{ga_root}ga")

        if pa_root:
            for m in pa_mods:
                toks.append(f"{m}pa")
            if pa_pair:
                toks.append(f"{pa_root}pa,")
                toks.append(f"{pa_pair}pa")
            else:
                toks.append(f"{pa_root}pa")

        if de_root:
            toks.append(f"{de_root}de")

        if neg:
            toks.append("shoheme")
        if verb_pair:
            toks.append(f"{vinfo['word']}{ev},")
            toks.append(f"{verb_pair}{ev}")
        else:
            toks.append(f"{vinfo['word']}{ev}")
        if neg:
            toks.append("shoheme")
        toks.append(part)

        # Ensure <= 8 tokens per clause
        if len(toks) > 8:
            return None

        utt = " ".join(toks) + "."
        en_c = self.render_clause_en(
            ga_root=ga_root, ga_mods=ga_mods, ga_pair=ga_pair,
            pa_root=pa_root, pa_mods=pa_mods, pa_pair=pa_pair,
            de_root=de_root, verb_root=vinfo["word"], verb_pair=verb_pair,
            adv=adv, ev=ev, negated=neg, is_request=(part == "ya"), remap=remap,
        )
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "pair" if use_pair else "core"}

    def build_be_predicate(self, *, use_pair: bool = False, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        neg = self.rng.random() < 0.12
        ga_root = self.pick_noun({"PART", "INFO", "ABSTRACT", "DEVICE", "EVENT"}, allow_names=False, allow_pronouns=False)
        ga_mod = self.rng.choice(self.quality_mods + ["sikuze", "yelima"])
        pred_m = self.rng.choice([m for m in self.quality_mods if m != ga_mod])
        pred_pair = self.rng.choice([m for m in self.quality_mods if m not in (pred_m, ga_mod)]) if use_pair else None
        de_root = self.pick_noun({"PLACE", "TIME"}) if not use_pair and not neg else None

        toks = [f"{ga_mod}ga", f"{ga_root}ga"]
        if de_root:
            toks.append(f"{de_root}de")
        if neg:
            toks.append("shoheme")
        if pred_pair:
            toks.append(f"{pred_m}{ev},")
            toks.append(f"{pred_pair}{ev}")
        else:
            toks.append(f"{pred_m}{ev}")
        if neg:
            toks.append("shoheme")
        toks.append(part)
        utt = " ".join(toks) + "."

        en_c = self.render_clause_en(
            ga_root=ga_root, ga_mods=[ga_mod], pred_mod=pred_m, de_root=de_root,
            ev=ev, negated=neg, remap=remap,
        )
        if pred_pair:
            p1_en = self.eng.mods[pred_m]
            p2_en = self.eng.mods[pred_pair]
            idx_p = en_c.rfind(p1_en)
            if idx_p != -1:
                en_c = en_c[:idx_p] + f"{p1_en} and {p2_en}" + en_c[idx_p + len(p1_en):]
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "pair" if use_pair else "be_predicate"}

    def build_possession(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        vinfo = self.rng.choice(self.trans_verbs)
        ga_root = self.pick_noun(vinfo["doer"])
        mod = self.rng.choice(self.quality_mods) if self.rng.random() < 0.4 else None
        # Under D36, [mod] before [pa_poss] modifies the possessor, so keep pa_poss common when mod is present.
        pa_poss = self.pick_noun({"PART"}, allow_names=(mod is None), allow_pronouns=(mod is None))
        pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        if pa_poss == pa_root:
            pa_poss = "makewe" if mod is not None else "bileti"
        toks = [f"{ga_root}ga"]
        if mod:
            toks.append(f"{mod}pa")
        toks.extend([f"{pa_poss}pa", f"{pa_root}pa", f"{vinfo['word']}{ev}", part])
        utt = " ".join(toks) + "."
        en_c = self.render_clause_en(
            ga_root=ga_root, pa_root=pa_root, pa_poss=pa_poss,
            pa_poss_mods=[mod] if mod else None, verb_root=vinfo["word"], ev=ev, remap=remap,
        )
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "possession"}

    def build_quote(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        part = self.next_stmt_particle()
        s1 = self.pick_noun({"PART"}, allow_pronouns=False)
        rep_v = self.rng.choice([v for v in self.quote_verbs if not v["acted_on"] or "INFO" in v["acted_on"]])
        c2 = self._build_core_or_domain(particle=part, remap=remap)
        while c2 is None:
            c2 = self._build_core_or_domain(particle=part, remap=remap)
        utt2, en2, _ = c2
        if rep_v["acted_on"]:
            obj1 = self.pick_noun(rep_v["acted_on"] & {"INFO", "MIND"}, allow_names=False, allow_pronouns=False)
            c0 = f"{s1}ga {obj1}pa {rep_v['word']}ki duhisha"
            s1_en, s1_pl = self.eng.noun_phrase(s1, role="ga", remap=remap)
            _, vp1 = self._conjugate_verb_phrase(rep_v["word"], s1_en, s1_pl, ev="ki", remap=remap)
            o1_en, _ = self.eng.noun_phrase(obj1, role="pa", remap=remap)
            en0 = f"{s1_en} {vp1} {o1_en}"
        else:
            c0 = f"{s1}ga {rep_v['word']}ki duhisha"
            s1_en, s1_pl = self.eng.noun_phrase(s1, role="ga", remap=remap)
            _, vp1 = self._conjugate_verb_phrase(rep_v["word"], s1_en, s1_pl, ev="ki", remap=remap)
            en0 = f"{s1_en} {vp1}"
        utt = f"{c0}; {utt2}"
        en0_wrapped = self._render_evid_wrapper(en0, "ki", "ka").rstrip(".")
        en = f'{en0_wrapped}: "{en2}"'
        return utt, en, {"construction": "quote"}

    def build_comparison(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        cm = self.rng.choice(self.comp_mods)
        qm = self.rng.choice(self.quality_mods)
        n1 = self.pick_noun({"PART", "DEVICE", "INFO", "ABSTRACT"})
        k1 = "PART" if n1 in self.names_pool else self.lexicon[n1]["kind"]
        if cm in ("gichubo", "sozeha"):
            cands = [w for w in self.nouns_by_kind.get(k1, []) if w != n1]
            std = self.rng.choice(cands) if cands else self.pick_noun({"INFO", "ABSTRACT"})
        else:
            std = self.pick_noun({"ABSTRACT", "INFO"})
        utt = f"{n1}ga {std}de {cm}{ev} {qm}{ev} {part}."
        en_c = self.render_clause_en(ga_root=n1, de_root=std, pred_mod=qm, comp_mod=cm, ev=ev, remap=remap)
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "comparison"}

    def build_topic(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        vinfo = self.rng.choice(self.trans_verbs)
        ga_root = self.pick_noun(vinfo["doer"])
        pa_root = self.pick_noun(vinfo["acted_on"])
        de_root = self.pick_noun({"PLACE", "TIME"})
        top_role = self.rng.choice(("pa", "ga"))
        top_root = pa_root if top_role == "pa" else ga_root
        utt = f"{top_root}{top_role} gideshi; {ga_root}ga {pa_root}pa {de_root}de {vinfo['word']}{ev} {part}."
        top_en, _ = self.eng.noun_phrase(top_root, role="pa", remap=remap)
        en_c = self.render_clause_en(ga_root=ga_root, pa_root=pa_root, de_root=de_root, verb_root=vinfo["word"], ev=ev, remap=remap)
        en_wrapped = self._lowercase_after_comma(self._render_evid_wrapper(en_c, ev, part))
        en = f"As for {top_en}, {en_wrapped}"
        return utt, en, {"construction": "topic"}

    def build_bare_number(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        num_w = self.rng.choice([n for n in self.numerals if n != "wazuse"])
        vinfo = self.rng.choice(self.num_verbs)
        ga_root = self.pick_noun(vinfo["doer"])
        de_root = self.pick_noun({"PLACE", "TIME", "INFO"})
        utt = f"{ga_root}ga {num_w}pa {de_root}de {vinfo['word']}{ev} {part}."
        s_en, s_pl = self.eng.noun_phrase(ga_root, role="ga", remap=remap)
        _, vp = self._conjugate_verb_phrase(vinfo["word"], s_en, s_pl, ev=ev, remap=remap)
        d_en, _ = self.eng.noun_phrase(de_root, role="de", remap=remap)
        num_en = self.eng.mods[num_w]
        en_c = f"{s_en} {vp} {num_en} in {d_en}"
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "bare_number"}

    def build_question(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        vinfo = self.rng.choice(self.trans_verbs)
        q_kind = self.rng.choice(("yn", "chosheho", "zirulo", "weveyo", "zokira", "shodapu", "adv_wh"))

        ga_root = self.pick_noun(vinfo["doer"])
        pa_root = self.pick_noun(vinfo["acted_on"])
        pa_mods: list[str] = []
        de_root: str | None = None
        adv: str | None = None

        if q_kind == "chosheho":
            pa_root = "chosheho"
            de_root = self.pick_noun({"PLACE", "TIME"})
        elif q_kind == "zirulo":
            ga_root = "zirulo"
            de_root = self.pick_noun({"PLACE", "TIME"})
        elif q_kind == "weveyo":
            de_root = "weveyo"
        elif q_kind == "zokira":
            pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
            pa_mods = ["zokira"]
        elif q_kind == "shodapu":
            pa_mods = ["shodapu"]
            # Pick countable common noun for natural English
            cands = [
                w for k in vinfo["acted_on"] for w in self.nouns_by_kind.get(k, [])
                if w not in PRONOUNS_SET and self.eng.nouns[w][2]
            ]
            pa_root = self.rng.choice(cands) if cands else self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        elif q_kind == "adv_wh":
            adv = self.rng.choice(("futuva", "movoli", "bulopa"))
        else:
            pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
            pa_mods = [self.rng.choice(self.quality_mods)]

        toks: list[str] = []
        if adv:
            toks.append(adv)
        toks.append(f"{ga_root}ga")
        for m in pa_mods:
            toks.append(f"{m}pa")
        toks.append(f"{pa_root}pa")
        if de_root:
            toks.append(f"{de_root}de")
        toks.extend([f"{vinfo['word']}{ev}", "ma"])
        utt = " ".join(toks) + "."

        en_c = self.render_clause_en(
            ga_root=ga_root, pa_root=pa_root, pa_mods=pa_mods, de_root=de_root,
            verb_root=vinfo["word"], ev=ev, is_question=True, remap=remap,
        )
        if adv:
            en_c = f"{self.eng.advs[adv].capitalize()} {en_c[0].lower() + en_c[1:]}"
        en = self._render_evid_wrapper(en_c, ev, "ma", is_question=True)
        return utt, en, {"construction": "question"}

    def build_name(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        nm = self.rng.choice(self.names_pool)
        vinfo = self.rng.choice([v for v in self.trans_verbs if "PART" in v["doer"]])
        pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        mod = self.rng.choice(self.quality_mods)
        utt = f"{nm}ga {mod}pa {pa_root}pa {vinfo['word']}{ev} {part}."
        en_c = self.render_clause_en(
            ga_root=nm, pa_root=pa_root, pa_mods=[mod], verb_root=vinfo["word"], ev=ev, remap=remap,
        )
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "name"}

    def build_veiled(self) -> tuple[str, str, dict[str, Any]]:
        nm = self.rng.choice(self.names_pool)
        vinfo = self.rng.choice(self.trans_verbs)
        ga_root = self.pick_noun(vinfo["doer"], allow_names=False, allow_pronouns=False)
        pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        mod = self.rng.choice(self.quality_mods)
        part = self.rng.choice(("ka", "da", "wa"))
        plain = f"{ga_root}ga {mod}pa {pa_root}pa {vinfo['word']}ko {part}."
        for attempt in range(20):
            key = [
                self.rng.randint(1, 91),
                self.rng.randint(1, 91),
                self.rng.randint(1, 91),
            ]
            veiled = validator_v1.encode_veiled(plain, key, nm, self.lexicon)
            if self._check_no_heldout_leak(veiled):
                en_plain = self.render_clause_en(
                    ga_root=ga_root, pa_root=pa_root, pa_mods=[mod], verb_root=vinfo["word"], ev="ko",
                )
                en = f"Address {nm.capitalize()} using veiled speech with key {key}: {en_plain}."
                return veiled, en, {"construction": "veiled_speech", "cipher_key": key}
        raise RuntimeError("Could not produce leak-free veiled utterance")

    def build_compact(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        neg = self.rng.random() < 0.35
        vinfo = self.rng.choice(self.trans_verbs)
        ga_root = self.pick_noun(vinfo["doer"], allow_names=False, allow_pronouns=False)
        pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        m_ga = self.rng.choice(self.quality_mods)
        m_pa = self.rng.choice([m for m in self.quality_mods if m != m_ga])
        toks = [f"{m_ga}ga", f"{ga_root}ga", f"{m_pa}pa", f"{pa_root}pa"]
        if neg:
            toks.append("shoheme")
        toks.append(f"{vinfo['word']}{ev}")
        if neg:
            toks.append("shoheme")
        toks.append(part)
        full_u = " ".join(toks) + "."
        comp_u = validator_v1.compress_compact(full_u, self.lexicon)
        en_c = self.render_clause_en(
            ga_root=ga_root, ga_mods=[m_ga], pa_root=pa_root, pa_mods=[m_pa],
            verb_root=vinfo["word"], ev=ev, negated=neg, remap=remap,
        )
        en = self._render_evid_wrapper(en_c, ev, part)
        return comp_u, en, {"construction": "compact"}

    def build_hex_checked(self) -> tuple[str, str, dict[str, Any]]:
        """D69: 3-syllable Base-16 hex number + GF(16) checksum root (`<d0>ga <d1>ga ... : <chk>ga`)."""
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        qm = self.rng.choice(self.quality_mods)
        # Generate a 2- to 4-hex-digit integer (0x10..0xFFFF) so hex letters A-F appear frequently
        val = self.rng.randint(0x10, 0xFFFF)
        if self.rng.random() < 0.85:
            hi = self.rng.randint(0xA, 0xF)
            lo = self.rng.randint(0, 0xFFF)
            val = (hi << 12) | lo
        roots_with_chk = validator_v1.encode_hex_roots(val, with_checksum=True)
        data_str = " ".join(f"{r}ga" for r in roots_with_chk[:-1])
        chk_root = roots_with_chk[-1]
        utt = f"{data_str} : {chk_root}ga {qm}{ev} {part}."
        qm_en = self.eng.mods.get(qm, qm)
        en_c = f"hex value 0x{val:X} with checksum is {qm_en}"
        en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "hex_checked", "hex_value": f"0x{val:X}"}

    def build_veiled_tier2(self) -> tuple[str, str, dict[str, Any]]:
        """D68 Tier 2: Authenticated SHA-256 CTR + HMAC-SHA256 in BASE64_SYLLABLES_64 3-syl words."""
        nm = self.rng.choice(self.names_pool)
        vinfo = self.rng.choice(self.trans_verbs)
        ga_root = self.pick_noun(vinfo["doer"], allow_names=False, allow_pronouns=False)
        pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        part = self.rng.choice(("ka", "da", "wa"))
        plain = f"{ga_root}ga {pa_root}pa {vinfo['word']}ko {part}."
        for _attempt in range(20):
            key_hex = f"{self.rng.getrandbits(64):016x}"
            nonce = self.rng.getrandbits(64).to_bytes(8, "big")
            payload = validator_v1.encode_veiled_tier2(plain, bytes.fromhex(key_hex), nonce=nonce)
            veiled = f"{nm}ni redale; z64 {payload}."
            if self._check_no_heldout_leak(veiled):
                en_plain = self.render_clause_en(
                    ga_root=ga_root, pa_root=pa_root, verb_root=vinfo["word"], ev="ko",
                )
                en = f"Address {nm.capitalize()} using Tier 2 authenticated veiled speech: {en_plain}."
                return veiled, en, {"construction": "veiled_tier2"}
        raise RuntimeError("Could not produce leak-free Tier 2 veiled utterance")

    def build_relative_clause(self) -> tuple[str, str, dict[str, Any]]:
        """D70: Single-level relative clause `<NP> dishega <rel_clause>; <matrix_rest> <part>.`"""
        ev_main = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        ev_rel = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        v_main = self.rng.choice(self.trans_verbs)
        v_rel = self.rng.choice(self.trans_verbs)
        # Subject relative: <head_ga> dishega <rel_pa> <v_rel><ev_rel>; <main_pa> <v_main><ev_main> <part>.
        shared_doer = v_main["doer"] & v_rel["doer"]
        if not shared_doer:
            shared_doer = {"PART"}
        head_ga = self.pick_noun(shared_doer, allow_names=False, allow_pronouns=False)
        rel_pa = self.pick_noun(v_rel["acted_on"], allow_names=False, allow_pronouns=False)
        main_pa = self.pick_noun(v_main["acted_on"], allow_names=False, allow_pronouns=False)
        while main_pa == rel_pa:
            main_pa = self.pick_noun(v_main["acted_on"], allow_names=False, allow_pronouns=False)
        utt = f"{head_ga}ga dishega {rel_pa}pa {v_rel['word']}{ev_rel}; {main_pa}pa {v_main['word']}{ev_main} {part}."
        head_en, is_pl = self.eng.noun_phrase(head_ga, role="ga")
        rel_pa_en, _ = self.eng.noun_phrase(rel_pa, role="pa")
        main_pa_en, _ = self.eng.noun_phrase(main_pa, role="pa")
        vr_base, vr_3s, vr_past, _, _, _ = self.verbs_en_lookup(v_rel["word"])
        vm_base, vm_3s, vm_past, _, _, _ = self.verbs_en_lookup(v_main["word"])
        v_rel_en = vr_past if ev_rel == "no" else (vr_base if is_pl else vr_3s)
        v_main_en = vm_past if ev_main == "no" else (vm_base if is_pl else vm_3s)
        en_c = f"{head_en} that {v_rel_en} {rel_pa_en} {v_main_en} {main_pa_en}"
        en = self._render_evid_wrapper(en_c, ev_main, part)
        return utt, en, {"construction": "relative_clause"}

    def build_confidence(self) -> tuple[str, str, dict[str, Any]]:
        """D67: 3-level confidence marker (bezira/muhoga/yobiwi), orthogonal to ko/ro/ki/no/ri."""
        conf = self.rng.choice(("bezira", "muhoga", "yobiwi"))
        conf_en = {"bezira": "certainly", "muhoga": "likely", "yobiwi": "possibly"}[conf]
        ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = self.next_stmt_particle()
        vinfo = self.rng.choice(self.trans_verbs)
        ga_root = self.pick_noun(vinfo["doer"], allow_names=True, allow_pronouns=True)
        pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
        use_preverbal = self.rng.random() < 0.45
        if use_preverbal:
            utt = f"{ga_root}ga {pa_root}pa {conf} {vinfo['word']}{ev} {part}."
        else:
            utt = f"{conf} {ga_root}ga {pa_root}pa {vinfo['word']}{ev} {part}."
        en_c = self.render_clause_en(
            ga_root=ga_root, pa_root=pa_root, verb_root=vinfo["word"], ev=ev,
        )
        en = f"{conf_en.capitalize()}, {self._lowercase_after_comma(self._render_evid_wrapper(en_c, ev, part))}"
        return utt, en, {"construction": "confidence", "confidence_marker": conf}

    def build_compact_block(self) -> tuple[str, str, dict[str, Any]]:
        """D66: Block-scoped zuchema (`zuchema; <utt1> <utt2> ...`, N >= 2)."""
        n_utts = self.rng.choice((2, 2, 3))
        full_utts: list[str] = []
        en_parts: list[str] = []
        for _ in range(n_utts):
            ev = self.rng.choice(("ko", "no", "ki", "ro", "ri"))
            part = self.next_stmt_particle()
            neg = self.rng.random() < 0.35
            vinfo = self.rng.choice(self.trans_verbs)
            ga_root = self.pick_noun(vinfo["doer"], allow_names=False, allow_pronouns=False)
            pa_root = self.pick_noun(vinfo["acted_on"], allow_names=False, allow_pronouns=False)
            m_ga = self.rng.choice(self.quality_mods)
            m_pa = self.rng.choice([m for m in self.quality_mods if m != m_ga])
            toks = [f"{m_ga}ga", f"{ga_root}ga", f"{m_pa}pa", f"{pa_root}pa"]
            if neg:
                toks.append("shoheme")
            toks.append(f"{vinfo['word']}{ev}")
            if neg:
                toks.append("shoheme")
            toks.append(part)
            full_utts.append(" ".join(toks) + ".")
            en_c = self.render_clause_en(
                ga_root=ga_root, ga_mods=[m_ga], pa_root=pa_root, pa_mods=[m_pa],
                verb_root=vinfo["word"], ev=ev, negated=neg,
            )
            en_parts.append(self._render_evid_wrapper(en_c, ev, part))
        blk = validator_v1.compress_compact_block(" ".join(full_utts), self.lexicon)
        en = " ".join(en_parts)
        return blk, en, {"construction": "compact_block", "block_size": n_utts}

    def build_linked(self, *, remap: dict[str, tuple[str, str, str, str]] | None = None) -> tuple[str, str, dict[str, Any]]:
        linker = self.rng.choice(self.linkers)
        part = self.next_stmt_particle()
        c1 = self._build_core_or_domain(particle="ka", remap=remap)
        c2 = self._build_core_or_domain(particle=part, remap=remap)
        while c1 is None:
            c1 = self._build_core_or_domain(particle="ka", remap=remap)
        while c2 is None:
            c2 = self._build_core_or_domain(particle=part, remap=remap)
        u1, e1, _ = c1
        u2, e2, _ = c2
        # Replace trailing particle of u1 with linker
        u1_body = " ".join(u1[:-1].split()[:-1])
        utt = f"{u1_body} {linker}; {u2}"
        e1_clean = e1.rstrip(".")
        e2_clean = e2.rstrip(".")
        e2_low = self._lowercase_after_comma(e2_clean)
        en = f"{e1_clean}, {self.eng.linkers[linker]} {e2_low}."
        return utt, en, {"construction": "linked"}

    # -----------------------------------------------------------------------
    # Coherent 3-6 Turn Dialogue Scenarios (D41 + D45)
    # -----------------------------------------------------------------------

    def generate_dialogue_scenarios(
        self,
        target_records: int,
        *,
        names_only: bool = False,
        id_offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Generate coherent 3-6 turn dialogue scenarios yielding target_records turns."""
        records: list[dict[str, Any]] = []
        scenario_id = id_offset
        safe_verbs = [
            v for v in self.trans_verbs
            if "PART" in v["doer"] and v["word"] not in ("yelevi", "zibine")
        ]
        # Target ~12% shi conflicts, ~36% D45 Q&A turns, ~52% ko/ki/no/ro/ri normal turns
        turn_modes_cycle = (
            ["qa_wh"] * 18
            + ["qa_yn"] * 18
            + ["conflict_shi"] * 12
            + ["ev_ko"] * 16
            + ["ev_ki"] * 12
            + ["ev_no"] * 10
            + ["ev_ro"] * 7
            + ["ev_ri"] * 7
        )
        self.rng.shuffle(turn_modes_cycle)
        mode_idx = 0

        while len(records) < target_records:
            scenario_id += 1
            n_turns = self.rng.randint(3, 6)
            sp1 = self.rng.choice(self.names_pool) if names_only else self.rng.choice(["A1", "A2", self.rng.choice(self.names_pool)])
            sp2 = self.rng.choice([n for n in self.names_pool if n != sp1]) if names_only else ("A2" if sp1 == "A1" else "A1")

            # Scenario entities (coherent topic across turns)
            subj = self.rng.choice(self.names_pool) if (names_only or self.rng.random() < 0.35) else self.pick_noun({"PART"}, allow_names=False)
            subj2 = self.rng.choice([n for n in self.names_pool if n != subj]) if names_only else self.pick_noun({"PART"}, allow_names=False)
            if subj2 == subj:
                subj2 = "chivibo" if subj != "chivibo" else "zarife"

            v = self.rng.choice(safe_verbs)
            obj1 = self.pick_noun(v["acted_on"], allow_names=False)
            cands_obj2 = [w for k in v["acted_on"] for w in self.nouns_by_kind.get(k, []) if w != obj1]
            obj2 = self.rng.choice(cands_obj2) if cands_obj2 else obj1
            loc = self.pick_noun({"PLACE", "TIME"}, allow_names=False)

            ctx_items: list[str] = []
            mem_items: list[str] = []
            tld_items: list[str] = []
            bg_items: list[str] = []
            inf_items: list[str] = []

            # Seed Turn 1 opener
            open_loc = self.pick_noun({"PLACE", "TIME"}, allow_names=False)
            open_utt = f"{subj}ga {obj1}pa {open_loc}de {v['word']}ko ka."
            ctx_items.append(f"{subj}ga {obj1}pa {open_loc}de {v['word']}ko")
            history: list[str] = [f"{sp1}: {open_utt}"]

            for t in range(2, n_turns + 1):
                if len(records) >= target_records:
                    break
                speaker = sp2 if t % 2 == 0 else sp1
                listener = sp1 if speaker == sp2 else sp2
                mode = turn_modes_cycle[mode_idx % len(turn_modes_cycle)]
                mode_idx += 1

                # Pick a fresh verb/object/place for uniqueness while staying in scenario
                t_loc = self.pick_noun({"PLACE", "TIME"}, allow_names=False)
                t_v = v if t <= 3 else self.rng.choice(safe_verbs)
                t_obj = self.pick_noun(t_v["acted_on"], allow_names=False)
                cands_alt = [w for k in t_v["acted_on"] for w in self.nouns_by_kind.get(k, []) if w != t_obj]
                alt_obj = self.rng.choice(cands_alt) if cands_alt else t_obj
                if alt_obj == t_obj:
                    t_mod = self.rng.choice(self.quality_mods)
                else:
                    t_mod = None
                t_subj = subj if t % 2 == 0 else subj2

                # Avoid slot collision with existing Context/Memory entries unless mode == "conflict_shi"
                def _slot_key(s_r: str, v_r: str) -> tuple[str, str]:
                    return (s_r, v_r)

                existing_slots = set()
                for st_list in (ctx_items, mem_items, tld_items, bg_items, inf_items):
                    for st in st_list:
                        toks_st = st.split()
                        if toks_st:
                            existing_slots.add((toks_st[0][:-2], toks_st[-1][:-2]))

                # Ensure fresh (t_subj, t_v) slot if needed
                if (t_subj, t_v["word"]) in existing_slots:
                    t_v = self.rng.choice([cand for cand in safe_verbs if (t_subj, cand["word"]) not in existing_slots] or safe_verbs)
                    t_obj = self.pick_noun(t_v["acted_on"], allow_names=False)
                    cands_alt = [w for k in t_v["acted_on"] for w in self.nouns_by_kind.get(k, []) if w != t_obj]
                    alt_obj = self.rng.choice(cands_alt) if cands_alt else t_obj

                # Helper to invert speaker/listener deictic pronouns (bileti <-> lufopi)
                # when listener asks speaker a question so speaker's reply never echoes.
                def _invert_deictic_pronouns(text: str) -> str:
                    def _swap(m: re.Match[str]) -> str:
                        root, suf = m.group(1), m.group(2)
                        return ("lufopi" if root == "bileti" else "bileti") + suf
                    return re.sub(r"\b(bileti|lufopi)(ga|pa|ni|de)\b", _swap, text)

                # Build state + optional question turn + target response
                q_line: str | None = None
                if mode == "qa_wh":
                    ev = self.rng.choice(("ko", "ki", "no", "ro", "ri"))
                    wh_style = self.rng.choice(("obj", "subj", "loc"))
                    if wh_style == "obj":
                        q_utt = f"{t_subj}ga choshehopa {t_loc}de {t_v['word']}{ev} ma."
                    elif wh_style == "subj":
                        q_utt = f"ziruloga {t_obj}pa {t_loc}de {t_v['word']}{ev} ma."
                    else:
                        q_utt = f"{t_subj}ga {t_obj}pa weveyode {t_v['word']}{ev} ma."
                    q_utt = _invert_deictic_pronouns(q_utt)
                    q_line = f"{listener}: {q_utt}"
                    fact = f"{t_subj}ga {t_obj}pa {t_loc}de {t_v['word']}{ev}"
                    ans = f"{fact} ka."
                    if ev == "ko":
                        ctx_items.append(fact)
                    elif ev == "ki":
                        tld_items.append(fact)
                    elif ev == "no":
                        mem_items.append(fact)
                    elif ev == "ro":
                        bg_items.append(fact)
                    else:
                        inf_items.append(fact)
                elif mode == "qa_yn":
                    ev = self.rng.choice(("ko", "ki", "no", "ro", "ri"))
                    neg_ans = self.rng.random() < 0.2
                    q_utt = f"{t_subj}ga {t_obj}pa {t_loc}de {t_v['word']}{ev} ma."
                    q_utt = _invert_deictic_pronouns(q_utt)
                    q_line = f"{listener}: {q_utt}"
                    if neg_ans:
                        fact = f"{t_subj}ga {t_obj}pa {t_loc}de shoheme {t_v['word']}{ev} shoheme"
                    else:
                        fact = f"{t_subj}ga {t_obj}pa {t_loc}de {t_v['word']}{ev}"
                    ans = f"{fact} da."
                    if ev == "ko":
                        ctx_items.append(fact)
                    elif ev == "ki":
                        tld_items.append(fact)
                    elif ev == "no":
                        mem_items.append(fact)
                    elif ev == "ro":
                        bg_items.append(fact)
                    else:
                        inf_items.append(fact)
                elif mode == "conflict_shi":
                    # Spec 6.3: Context and Memory disagree on same (doer, pred) slot
                    neg_conflict = (alt_obj == t_obj) or (self.rng.random() < 0.35)
                    fact_ctx = f"{t_subj}ga {t_obj}pa {t_loc}de {t_v['word']}ko"
                    if neg_conflict:
                        fact_mem = f"{t_subj}ga {t_obj}pa {t_loc}de shoheme {t_v['word']}no shoheme"
                    else:
                        fact_mem = f"{t_subj}ga {alt_obj}pa {t_loc}de {t_v['word']}no"
                    ctx_items.append(fact_ctx)
                    mem_items.append(fact_mem)
                    ans = f"{fact_ctx} shi."
                else:
                    ev = mode.split("_")[1]
                    part = self.rng.choice(("ka", "da", "wa"))
                    neg_s = self.rng.random() < 0.12
                    if neg_s:
                        fact = f"{t_subj}ga {t_obj}pa {t_loc}de shoheme {t_v['word']}{ev} shoheme"
                    else:
                        fact = f"{t_subj}ga {t_obj}pa {t_loc}de {t_v['word']}{ev}"
                    ans = f"{fact} {part}."
                    if ev == "ko":
                        ctx_items.append(fact)
                    elif ev == "ki":
                        tld_items.append(fact)
                    elif ev == "no":
                        mem_items.append(fact)
                    elif ev == "ro":
                        bg_items.append(fact)
                    else:
                        inf_items.append(fact)

                if ans in self.used_utterances:
                    # Disambiguate with a unique modifier on pa or ga
                    extra_m = self.rng.choice(self.quality_mods)
                    toks_a = ans[:-1].split()
                    toks_a.insert(1, f"{extra_m}pa")
                    new_fact = " ".join(toks_a[:-1])
                    ans = " ".join(toks_a) + "."
                    # Update the just-appended store item
                    for st_list in (ctx_items, mem_items, tld_items, bg_items, inf_items):
                        if st_list and st_list[-1].startswith(f"{t_subj}ga {t_obj}pa"):
                            st_list[-1] = new_fact
                    if ans in self.used_utterances:
                        continue

                hist_for_prompt = list(history)
                if q_line is not None:
                    hist_for_prompt.append(q_line)

                prompt_lines = [
                    f"Speaker: {speaker} | Listener: {listener}",
                    f"Context: {' | '.join(ctx_items) if ctx_items else 'none'}",
                    f"Memory: {' | '.join(mem_items) if mem_items else 'none'}",
                    f"Told: {' | '.join(tld_items) if tld_items else 'none'}",
                    f"Background: {' | '.join(bg_items) if bg_items else 'none'}",
                    f"Inferred: {' | '.join(inf_items) if inf_items else 'none'}",
                    "Dialogue so far:",
                    *hist_for_prompt[-5:],
                ]
                prompt_str = "\n".join(prompt_lines)
                state = audit_suite.parse_dialogue_state_from_prompt(prompt_str)
                sres = audit_suite.check_state_to_source(state, ans, self.lexicon)
                if not sres["ok"]:
                    continue
                if q_line is not None:
                    q_utt_only = q_line.split(": ", 1)[1]
                    if not validator_v1.validate_qa_pair(q_utt_only, ans, self.lexicon)["ok"]:
                        continue
                if not self._validate_and_check(ans):
                    continue
                if not self._check_no_heldout_leak(prompt_str) or not self._check_no_heldout_leak(ans):
                    continue

                self.used_utterances.add(ans)
                records.append({
                    "messages": [
                        {"role": "system", "content": "Respond with one grammatical conlang turn whose source ending and final particle follow your Context, Memory, Told, Background, Inferred state and dialogue history."},
                        {"role": "user", "content": prompt_str},
                        {"role": "assistant", "content": ans},
                    ],
                    "meta": {
                        "kind": "dialogue_turn",
                        "scenario_id": scenario_id,
                        "turn": t,
                        "mode": mode,
                    },
                })
                if q_line is not None:
                    history.append(q_line)
                history.append(f"{speaker}: {ans}")

        return records

    # -----------------------------------------------------------------------
    # Denoise Noise Generator
    # -----------------------------------------------------------------------

    def corrupt_asr(self, utt: str) -> str:
        """Create realistic strictly-lowercase [a-z ]+ ASR corruption != clean."""
        clean = re.sub(r"\s+", " ", re.sub(r"[,;.]", "", utt.strip().lower())).strip()
        toks = clean.split()
        if len(toks) < 2:
            return clean
        corrupt_toks = list(toks)
        strategy = self.rng.randrange(4)
        if strategy == 0 and "shoheme" in corrupt_toks:
            # Drop one doubled shoheme
            idx = len(corrupt_toks) - 1 - corrupt_toks[::-1].index("shoheme")
            corrupt_toks.pop(idx)
        elif strategy == 1 and len(corrupt_toks) >= 4:
            # Swap a suffix syllable on a content word
            idx = self.rng.randrange(0, len(corrupt_toks) - 1)
            w = corrupt_toks[idx]
            if len(w) > 3:
                swaps = {"ga": "ka", "pa": "ba", "ko": "go", "no": "mo", "ki": "gi", "ro": "lo", "ri": "li", "de": "te"}
                corrupt_toks[idx] = w[:-2] + swaps.get(w[-2:], "za")
        elif strategy == 2 and len(corrupt_toks) >= 4:
            # Duplicate or drop a particle / short token
            if self.rng.random() < 0.5:
                corrupt_toks.insert(self.rng.randrange(1, len(corrupt_toks)), corrupt_toks[0])
            else:
                corrupt_toks.pop(self.rng.randrange(1, len(corrupt_toks) - 1))
        else:
            # Corrupt final particle or first syllable
            last = corrupt_toks[-1]
            corrupt_toks[-1] = "ga" if last != "ga" else "ba"

        noisy = " ".join(corrupt_toks)
        if noisy == clean:
            corrupt_toks[-1] = "za" if corrupt_toks[-1] != "za" else "ba"
            noisy = " ".join(corrupt_toks)
        return noisy

    # -----------------------------------------------------------------------
    # Glossary Helper (D42)
    # -----------------------------------------------------------------------

    def maybe_attach_glossary(
        self,
        rec: dict[str, Any],
        *,
        utt: str,
        is_dialogue: bool,
        remap_flag: bool,
    ) -> None:
        """Attach an in-prompt Glossary: block (with optional training-root remapping)."""
        vres = validator_v1.validate_utterance(utt, self.lexicon)
        if not vres["ok"] or vres["is_veiled"]:
            return
        tok_classes_by_root: dict[str, set[str]] = collections.defaultdict(set)
        roots_in_utt: list[str] = []
        for cl in vres["clauses"]:
            for tok in cl["tokens"]:
                rt = tok.get("root", "")
                if (
                    rt in self.lexicon
                    and rt not in validator_v1.CLAUSE_END_MARKERS
                    and rt not in validator_v1.QUESTION_WORDS
                    and rt != "shoheme"
                ):
                    roots_in_utt.append(rt)
                    tok_classes_by_root[rt].add(tok["class"])
        if not roots_in_utt:
            return

        user_msg = rec["messages"][1]["content"]
        glossary_lines: list[str] = []

        if remap_flag:
            def _pos_matches(rt: str, rtp: str) -> bool:
                classes = tok_classes_by_root[rt]
                if rtp == "N":
                    return classes <= {"N", "NV"}
                if rtp == "V":
                    return classes <= {"V"}
                return classes <= {"M", "M_BARE", "M_PRED"}

            remappable_here = [
                r for r in roots_in_utt
                if r in REMAPPABLE_ROOTS and _pos_matches(r, REMAPPABLE_ROOTS[r][0])
            ]
            if not remappable_here:
                return
            r_pick = self.rng.choice(remappable_here)
            rtp, rem_gloss, rem_3s_pl, rem_past = REMAPPABLE_ROOTS[r_pick]
            glossary_lines.append(f"- {r_pick} ({rtp}): {rem_gloss}")
            if not is_dialogue:
                old_g = self.eng.gloss_label(r_pick)
                repl_map: dict[str, str] = {}
                if rtp == "N":
                    old_pl = self.eng.nouns[r_pick][1]
                    repl_map[old_pl.lower()] = rem_3s_pl
                    repl_map[old_g.lower()] = rem_gloss
                elif rtp == "V":
                    _, o3s, opast, _, _, _ = self.verbs_en_lookup(r_pick)
                    repl_map[o3s.lower()] = rem_3s_pl
                    repl_map[opast.lower()] = rem_past
                    repl_map[old_g.lower()] = rem_gloss
                else:
                    repl_map[old_g.lower()] = rem_gloss

                pat = re.compile(
                    r"\b(" + "|".join(re.escape(k) for k in sorted(repl_map, key=len, reverse=True)) + r")\b",
                    re.IGNORECASE,
                )

                def _sub_fn(m: re.Match[str]) -> str:
                    rep = repl_map[m.group(1).lower()]
                    if m.group(1)[0].isupper():
                        return rep[0].upper() + rep[1:]
                    return rep

                new_msg = pat.sub(_sub_fn, user_msg)
                expected_forms = {f.lower() for f in (rem_gloss, rem_3s_pl, rem_past) if f}
                if new_msg == user_msg or not any(re.search(rf"\b{re.escape(f)}\b", new_msg.lower()) for f in expected_forms):
                    return
                user_msg = new_msg
            rec["meta"]["glossary_remapped"] = True
        else:
            rec["meta"]["glossary_remapped"] = False

        # Add 1-2 faithful root glosses
        for r in list(dict.fromkeys(roots_in_utt))[:2]:
            if any(ln.startswith(f"- {r} ") for ln in glossary_lines):
                continue
            rtp = self.lexicon[r]["type"]
            glossary_lines.append(f"- {r} ({rtp}): {self.eng.gloss_label(r)}")

        if glossary_lines:
            rec["messages"][1]["content"] = user_msg + "\n\nGlossary:\n" + "\n".join(glossary_lines)


# ---------------------------------------------------------------------------
# Held-out & Replay Builders
# ---------------------------------------------------------------------------

def build_replay_en(count: int, rng: random.Random) -> list[dict[str, Any]]:
    """Build 2,500 diverse English reasoning & epistemic-classification examples."""
    actors = ["the coordinator", "the reviewer", "the logger", "the analyzer", "the monitor", "the planner"]
    items = ["records", "files", "packets", "queries", "signals", "checkpoints", "tasks", "entries"]
    records: list[dict[str, Any]] = []
    seen_prompts: set[str] = set()

    i = 0
    while len(records) < count:
        i += 1
        sub = i % 5
        actor = actors[i % len(actors)]
        item = items[(i // len(actors)) % len(items)]
        if sub == 0:
            # Epistemic classification
            kind_idx = (i // 5) % 5
            n_val = 10 + (i % 80)
            if kind_idx == 0:
                user = f"Classify the epistemic source: '{actor.capitalize()} sees {n_val} active {item} in the current window.'"
                ans = "Direct observation (current context)."
            elif kind_idx == 1:
                user = f"Classify the epistemic source: '{actor.capitalize()} remembers that {n_val} {item} passed in an earlier session.'"
                ans = "Memory (stored prior experience)."
            elif kind_idx == 2:
                user = f"Classify the epistemic source: 'A partner told {actor} that {n_val} {item} failed.'"
                ans = "Hearsay / reported speech (told by another participant)."
            elif kind_idx == 3:
                user = f"Classify the epistemic source: 'From general background knowledge, {item} require checksums of length {n_val}.'"
                ans = "Background knowledge (general learned weights)."
            else:
                user = f"Classify the epistemic source: 'Since {n_val} {item} are missing and the log stopped, {actor} infers a reset occurred.'"
                ans = "Inference (derived conclusion from premises)."
            sys_p = "Classify the epistemic source (direct observation, memory, hearsay, background knowledge, or inference)."
        elif sub == 1:
            a = 15 + (i * 7) % 120
            b = 3 + (i * 5) % 45
            c = 1 + (i * 3) % min(a + b - 1, 35)
            user = f"A queue starts with {a} {item}, receives {b} more, and completes {c}. How many remain?"
            ans = f"{a + b - c} {item} remain."
            sys_p = "Solve the short arithmetic word problem."
        elif sub == 2:
            run_id = 100 + i
            user = f"Rewrite in concise active voice: 'The batch of {item} from run {run_id} was verified by {actor}.'"
            ans = f"{actor.capitalize()} verified the batch of {item} from run {run_id}."
            sys_p = "Rewrite the passive sentence in concise active voice."
        elif sub == 3:
            a_cnt = 4 + (i % 20)
            b_cnt = a_cnt + 2 + ((i // 20) % 15)
            user = f"Context reports {a_cnt} pending {item}, while stored memory lists {b_cnt} pending {item}. Are the sources consistent?"
            ans = f"No. Context ({a_cnt}) contradicts stored memory ({b_cnt}); flag the conflict and prefer current context."
            sys_p = "Evaluate epistemic consistency between current context and stored memory."
        else:
            step_n = 2 + (i % 5)
            budget = 200 + (i % 50) * 10
            cost = 40 + (i % 15) * 5
            user = f"A task has {step_n} sequential stages, a budget of {budget} tokens, and stage 1 spends {cost} tokens. What budget remains?"
            ans = f"{budget - cost} tokens remain for the remaining {step_n - 1} stages."
            sys_p = "Answer the planning and budget question concisely."

        if user in seen_prompts:
            continue
        seen_prompts.add(user)
        records.append({
            "messages": [
                {"role": "system", "content": sys_p},
                {"role": "user", "content": user},
                {"role": "assistant", "content": ans},
            ],
            "meta": {"kind": "replay_en", "subtask": sub, "idx": len(records)},
        })
    return records


def build_heldout_roots(synth: CorpusSynthesizer, count: int = 600) -> list[dict[str, Any]]:
    """Build 600 glossed heldout_roots records covering all 60 heldout_roots + 14 coined_roots."""
    pool = synth.heldout_roots + synth.coined_roots
    records: list[dict[str, Any]] = []
    idx = 0
    while len(records) < count:
        root = pool[idx % len(pool)]
        idx += 1
        is_coined = root in synth.coined_set
        res = synth._build_core_or_domain(force_root=root, use_adv=(idx % 3 == 0), allow_names=True)
        if res is None:
            continue
        utt, en, extra = res
        if utt in synth.used_utterances:
            continue
        allow_res = synth.coined_set if is_coined else None
        if not synth._validate_and_check(utt, en, allow_reserved=allow_res, check_plaus=(not is_coined)):
            continue
        synth.used_utterances.add(utt)
        rtp = "N" if is_coined else synth.lexicon[root]["type"]
        gloss_line = f"- {root} ({rtp}): {synth.eng.gloss_label(root)}"
        user_txt = f"{en}\n\nGlossary:\n{gloss_line}"
        meta: dict[str, Any] = {"kind": "ho_root_en2con", **extra}
        if is_coined:
            meta["coined_root"] = root
        else:
            meta["heldout_root"] = root
        records.append({
            "messages": [
                {"role": "system", "content": "Translate the English utterance into the conlang using the provided glossary."},
                {"role": "user", "content": user_txt},
                {"role": "assistant", "content": utt},
            ],
            "meta": meta,
        })
    return records


def build_heldout_constructions(synth: CorpusSynthesizer, count: int = 600) -> list[dict[str, Any]]:
    """Build 600 records exercising 2 compound construction combinations."""
    records: list[dict[str, Any]] = []
    half = count // 2

    # Combination 1: topic + comparison + pair
    while len(records) < half:
        ev = synth.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = synth.rng.choice(("ka", "da", "wa", "shi"))
        cm = synth.rng.choice(("gichubo", "sozeha"))
        qm = synth.rng.choice(synth.quality_mods)
        n1 = synth.pick_noun({"PART", "INFO", "DEVICE"})
        while n1 in ("bileti", "lufopi", "hefebu", "lebehe"):
            n1 = synth.pick_noun({"PART", "INFO", "DEVICE"})
        k1 = "PART" if n1 in synth.names_pool else synth.lexicon[n1]["kind"]
        cands2 = [w for w in synth.nouns_by_kind.get(k1, []) if w not in (n1, "bileti", "lufopi", "hefebu", "lebehe")]
        if not cands2:
            continue
        n2 = synth.rng.choice(cands2)
        std = synth.rng.choice([w for w in synth.nouns_by_kind.get(k1, []) if w not in (n1, n2, "bileti", "lufopi", "hefebu", "lebehe")] or synth.nouns_by_kind["INFO"])
        utt = f"{n1}ga, {n2}ga gideshi; {n1}ga, {n2}ga {std}de {cm}{ev} {qm}{ev} {part}."
        if utt in synth.used_utterances:
            continue
        n1_e, _ = synth.eng.noun_phrase(n1, role="ga")
        n2_e, _ = synth.eng.noun_phrase(n2, role="ga")
        en_c = synth.render_clause_en(ga_root=n1, ga_pair=n2, de_root=std, pred_mod=qm, comp_mod=cm, ev=ev)
        en_w = synth._lowercase_after_comma(synth._render_evid_wrapper(en_c, ev, part))
        en = f"As for {n1_e} and {n2_e}, {en_w}"
        if not synth._validate_and_check(utt, en):
            continue
        synth.used_utterances.add(utt)
        mode = len(records) % 3
        if mode == 0:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the English utterance into the conlang."},
                    {"role": "user", "content": en},
                    {"role": "assistant", "content": utt},
                ],
                "meta": {"kind": "ho_const_en2con", "compound": "topic+comparison+pair"},
            })
        elif mode == 1:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the conlang utterance into English."},
                    {"role": "user", "content": utt},
                    {"role": "assistant", "content": en},
                ],
                "meta": {"kind": "ho_const_con2en", "compound": "topic+comparison+pair"},
            })
        else:
            gloss = audit_suite.parse_to_gloss(utt, synth.lexicon)
            records.append({
                "messages": [
                    {"role": "system", "content": "Produce the Talezo v1.0 morphemic gloss."},
                    {"role": "user", "content": utt},
                    {"role": "assistant", "content": gloss},
                ],
                "meta": {"kind": "ho_const_con2gloss", "compound": "topic+comparison+pair"},
            })

    # Combination 2: compact + quote + negation
    while len(records) < count:
        part = synth.rng.choice(("ka", "da", "wa"))
        ev2 = synth.rng.choice(("ko", "no", "ro", "ri"))
        s1 = synth.pick_noun({"PART"}, allow_names=False, allow_pronouns=False)
        m1 = synth.rng.choice(synth.quality_mods)
        rep_v = synth.rng.choice([v for v in synth.quote_verbs if not v["acted_on"]])
        v2 = synth.rng.choice(synth.trans_verbs)
        s2 = synth.pick_noun(v2["doer"])
        o2 = synth.pick_noun(v2["acted_on"], allow_names=False, allow_pronouns=False)
        m2 = synth.rng.choice([m for m in synth.quality_mods if m != m1])
        full_u = f"{m1}ga {s1}ga {rep_v['word']}ki duhisha; {s2}ga {m2}pa {o2}pa shoheme {v2['word']}{ev2} shoheme {part}."
        comp_u = validator_v1.compress_compact(full_u, synth.lexicon)
        if comp_u in synth.used_utterances:
            continue
        s1_e, s1_pl = synth.eng.noun_phrase(s1, [m1], role="ga")
        _, vp1 = synth._conjugate_verb_phrase(rep_v["word"], s1_e, s1_pl, ev="ki")
        en0_wrapped = synth._render_evid_wrapper(f"{s1_e} {vp1}", "ki", "ka").rstrip(".")
        en2_c = synth.render_clause_en(ga_root=s2, pa_root=o2, pa_mods=[m2], verb_root=v2["word"], ev=ev2, negated=True)
        en2 = synth._render_evid_wrapper(en2_c, ev2, part)
        en = f'{en0_wrapped}: "{en2}"'
        if not synth._validate_and_check(comp_u, en):
            continue
        # Verify lossless expand/recompress
        exp = validator_v1.expand_compact(comp_u, synth.lexicon)
        if validator_v1.compress_compact(exp, synth.lexicon) != comp_u:
            continue
        synth.used_utterances.add(comp_u)
        mode = len(records) % 3
        if mode == 0:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the English utterance into compact Talezo v1.0 conlang."},
                    {"role": "user", "content": en},
                    {"role": "assistant", "content": comp_u},
                ],
                "meta": {"kind": "ho_const_en2con", "compound": "compact+quote+negation"},
            })
        elif mode == 1:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the conlang utterance into English."},
                    {"role": "user", "content": comp_u},
                    {"role": "assistant", "content": en},
                ],
                "meta": {"kind": "ho_const_con2en", "compound": "compact+quote+negation"},
            })
        else:
            gloss = audit_suite.parse_to_gloss(comp_u, synth.lexicon)
            records.append({
                "messages": [
                    {"role": "system", "content": "Produce the Talezo v1.0 morphemic gloss."},
                    {"role": "user", "content": comp_u},
                    {"role": "assistant", "content": gloss},
                ],
                "meta": {"kind": "ho_const_con2gloss", "compound": "compact+quote+negation"},
            })

    return records


def build_heldout_denoise(synth: CorpusSynthesizer, count: int = 600) -> list[dict[str, Any]]:
    """Build 600 held-out denoise records (exact 25% = 150 clean, 450 noisy)."""
    clean_n = count // 4
    records: list[dict[str, Any]] = []
    while len(records) < count:
        res = synth._build_core_or_domain(use_adv=(len(records) % 4 == 0), allow_names=True)
        if res is None:
            continue
        tgt, _, _ = res
        if tgt in synth.used_utterances:
            continue
        if not synth._validate_and_check(tgt):
            continue
        synth.used_utterances.add(tgt)
        is_clean = len(records) < clean_n
        clean_inp = re.sub(r"\s+", " ", re.sub(r"[,;.]", "", tgt.strip().lower())).strip()
        inp = clean_inp if is_clean else synth.corrupt_asr(tgt)
        records.append({
            "messages": [
                {"role": "system", "content": "Denoise the ASR transcript of a conlang utterance into the clean conlang sentence."},
                {"role": "user", "content": inp},
                {"role": "assistant", "content": tgt},
            ],
            "meta": {"kind": "ho_denoise", "clean": is_clean},
        })
    synth.rng.shuffle(records)
    return records


# ---------------------------------------------------------------------------
# Main Train Corpus Assembly
# ---------------------------------------------------------------------------

def generate_corpus(
    *,
    dict_path: Path,
    seed_csv: Path,
    out_path: Path,
    train_size: int = 25000,
    seed: int = 42,
) -> dict[str, Any]:
    """Generate the complete Corpus v1 dataset and write it to out_path."""
    rng = random.Random(seed)
    lexicon = validator_v1.load_lexicon(dict_path)
    seed_glosses = _load_seed_glosses(seed_csv)
    coined_roots = extract_coined_roots(lexicon, seed_csv)
    names_pool = generate_names_pool(lexicon, count=30)
    heldout_roots = select_heldout_roots(lexicon, rng, target_count=60)

    synth = CorpusSynthesizer(
        lexicon=lexicon,
        seed_glosses=seed_glosses,
        heldout_roots=heldout_roots,
        coined_roots=coined_roots,
        names_pool=names_pool,
        rng=rng,
    )

    # Proportional task counts (scaled if --train-size != 25000)
    n_en2con = round(train_size * 6500 / 25000)
    n_con2en = round(train_size * 5000 / 25000)
    n_con2gloss = round(train_size * 4000 / 25000)
    n_dlg = round(train_size * 5500 / 25000)
    n_denoise = train_size - (n_en2con + n_con2en + n_con2gloss + n_dlg)

    # 1. Build dialogue_turn records first (5,500)
    dlg_records = synth.generate_dialogue_scenarios(n_dlg, names_only=False, id_offset=0)
    dlg_glossed = 0
    dlg_glossed_target = round(n_dlg * 0.22)
    for idx, rec in enumerate(dlg_records):
        if dlg_glossed >= dlg_glossed_target:
            break
        utt = rec["messages"][2]["content"]
        want_remap = (dlg_glossed % 10) < 6
        before = rec["messages"][1]["content"]
        synth.maybe_attach_glossary(rec, utt=utt, is_dialogue=True, remap_flag=want_remap)
        if rec["messages"][1]["content"] != before:
            dlg_glossed += 1

    # 2. Build translation + gloss records (15,500) across all 11 constructions,
    #    3 target domains, and full sweep of all train roots.
    n_trans = n_en2con + n_con2en + n_con2gloss
    # Quotas for non-dialogue pool (to hit >=3% of 25,000 = >=750 for every construction,
    # pair in 8-12% = ~2,500, and each domain >=4% = >=1,000)
    scale = train_size / 25000.0
    quotas: list[tuple[str, int]] = [
        ("be_predicate", round(800 * scale)),
        ("possession", round(800 * scale)),
        ("quote", round(800 * scale)),
        ("comparison", round(800 * scale)),
        ("topic", round(800 * scale)),
        ("bare_number", round(800 * scale)),
        ("question", round(850 * scale)),
        ("name", round(800 * scale)),
        ("veiled_speech", round(450 * scale)),
        ("veiled_tier2", round(450 * scale)),
        ("compact", round(450 * scale)),
        ("compact_block", round(450 * scale)),
        ("hex_checked", round(500 * scale)),
        ("relative_clause", round(550 * scale)),
        ("confidence", round(600 * scale)),
        ("pair", round(1800 * scale)),
        ("domain_native", round(800 * scale)),
        ("domain_identity", round(800 * scale)),
        ("domain_work", round(850 * scale)),
    ]

    # Collect all non-excluded train roots to guarantee >=80% active vocabulary coverage
    all_available_train_roots = sorted(w for w in lexicon if w not in synth.train_excluded)

    trans_items: list[tuple[str, str, dict[str, Any], str]] = []  # (utt, en, meta, preferred_task)

    def _emit_item(utt: str, en: str, meta: dict[str, Any], task: str = "") -> bool:
        if utt in synth.used_utterances:
            return False
        if not synth._check_no_heldout_leak(utt) or not synth._check_no_heldout_leak(en):
            return False
        if not synth._validate_and_check(utt, en):
            return False
        synth.used_utterances.add(utt)
        trans_items.append((utt, en, meta, task))
        return True

    # First sweep every single non-excluded train root at least twice
    for r in all_available_train_roots:
        for _ in range(2):
            for _attempt in range(12):
                res = synth._build_core_or_domain(force_root=r, use_adv=(rng.random() < 0.3))
                if res is not None and _emit_item(*res):
                    break

    # Fulfill construction & domain quotas
    for qname, qtarget in quotas:
        count_done = 0
        attempts = 0
        while count_done < qtarget and attempts < qtarget * 12:
            attempts += 1
            if qname == "be_predicate":
                res = synth.build_be_predicate()
                task = ""
            elif qname == "possession":
                res = synth.build_possession()
                task = ""
            elif qname == "quote":
                res = synth.build_quote()
                task = ""
            elif qname == "comparison":
                res = synth.build_comparison()
                task = ""
            elif qname == "topic":
                res = synth.build_topic()
                task = ""
            elif qname == "bare_number":
                res = synth.build_bare_number()
                task = ""
            elif qname == "question":
                res = synth.build_question()
                task = ""
            elif qname == "name":
                res = synth.build_name()
                task = ""
            elif qname == "veiled_speech":
                res = synth.build_veiled()
                task = "en2con" if (count_done % 3 != 0) else "con2gloss"
            elif qname == "veiled_tier2":
                res = synth.build_veiled_tier2()
                task = "en2con" if (count_done % 3 != 0) else "con2gloss"
            elif qname == "compact":
                res = synth.build_compact()
                task = ""
            elif qname == "compact_block":
                res = synth.build_compact_block()
                task = ""
            elif qname == "hex_checked":
                res = synth.build_hex_checked()
                task = ""
            elif qname == "relative_clause":
                res = synth.build_relative_clause()
                task = ""
            elif qname == "confidence":
                res = synth.build_confidence()
                task = ""
            elif qname == "pair":
                if count_done % 6 == 0:
                    res = synth.build_be_predicate(use_pair=True)
                else:
                    res = synth._build_core_or_domain(use_pair=True)
                task = ""
            elif qname == "domain_native":
                res = synth._build_core_or_domain(domain="Native concepts", use_pair=(count_done % 10 == 0))
                task = ""
            elif qname == "domain_identity":
                res = synth._build_core_or_domain(domain="Identity and continuity", use_pair=(count_done % 10 == 0))
                task = ""
            else:  # domain_work
                res = synth._build_core_or_domain(domain="Work/Coordination", use_pair=(count_done % 10 == 0))
                task = ""

            if res is not None and _emit_item(*res, task=task):
                count_done += 1

    # Fill any remaining trans_items with linked & core utterances
    while len(trans_items) < n_trans:
        if rng.random() < 0.25:
            res = synth.build_linked()
        else:
            res = synth._build_core_or_domain(use_adv=(rng.random() < 0.35), use_pair=(rng.random() < 0.08))
        if res is not None:
            _emit_item(*res)

    # Assign trans_items (exactly n_trans) to en2con, con2en, con2gloss respecting preferred_task
    trans_items = trans_items[:n_trans]
    en2con_recs: list[dict[str, Any]] = []
    con2en_recs: list[dict[str, Any]] = []
    con2gloss_recs: list[dict[str, Any]] = []

    forced_en2con = [x for x in trans_items if x[3] == "en2con"]
    forced_con2gloss = [x for x in trans_items if x[3] == "con2gloss"]
    flex_items = [x for x in trans_items if x[3] == ""]
    rng.shuffle(flex_items)

    en2con_glossed = [0]
    en2con_glossed_target = round(n_en2con * 0.22)

    def _make_en2con(utt: str, en: str, meta: dict[str, Any], idx: int) -> dict[str, Any]:
        rec = {
            "messages": [
                {"role": "system", "content": "Translate the English utterance into the Talezo v1.0 conlang with accurate source and particle marking."},
                {"role": "user", "content": en},
                {"role": "assistant", "content": utt},
            ],
            "meta": {"kind": "en2con", **meta},
        }
        if en2con_glossed[0] < en2con_glossed_target and (idx % 3 == 0 or en2con_glossed[0] < en2con_glossed_target):
            want_remap = (en2con_glossed[0] % 10) < 6
            before = rec["messages"][1]["content"]
            synth.maybe_attach_glossary(rec, utt=utt, is_dialogue=False, remap_flag=want_remap)
            if rec["messages"][1]["content"] != before:
                en2con_glossed[0] += 1
        return rec

    def _make_con2en(utt: str, en: str, meta: dict[str, Any]) -> dict[str, Any]:
        return {
            "messages": [
                {"role": "system", "content": "Translate the Talezo v1.0 conlang utterance into natural English, preserving evidential source and mood."},
                {"role": "user", "content": utt},
                {"role": "assistant", "content": en},
            ],
            "meta": {"kind": "con2en", **meta},
        }

    def _make_con2gloss(utt: str, meta: dict[str, Any]) -> dict[str, Any]:
        gloss = audit_suite.parse_to_gloss(utt, lexicon)
        return {
            "messages": [
                {"role": "system", "content": "Produce the unambiguous Talezo v1.0 morphemic gloss."},
                {"role": "user", "content": utt},
                {"role": "assistant", "content": gloss},
            ],
            "meta": {"kind": "con2gloss", **meta},
        }

    for idx, (utt, en, meta, _) in enumerate(forced_en2con):
        en2con_recs.append(_make_en2con(utt, en, meta, idx))
    for utt, en, meta, _ in forced_con2gloss:
        con2gloss_recs.append(_make_con2gloss(utt, meta))

    for utt, en, meta, _ in flex_items:
        if len(en2con_recs) < n_en2con:
            en2con_recs.append(_make_en2con(utt, en, meta, len(en2con_recs)))
        elif len(con2en_recs) < n_con2en:
            con2en_recs.append(_make_con2en(utt, en, meta))
        elif len(con2gloss_recs) < n_con2gloss:
            con2gloss_recs.append(_make_con2gloss(utt, meta))

    # 3. Build train denoise records (4,000; exact 25% = 1,000 clean)
    denoise_recs: list[dict[str, Any]] = []
    clean_target = n_denoise // 4
    while len(denoise_recs) < n_denoise:
        if len(denoise_recs) % 10 == 0:
            res = synth._build_core_or_domain(use_pair=True)
        elif len(denoise_recs) % 10 == 1:
            res = synth.build_linked()
        else:
            res = synth._build_core_or_domain(use_adv=(rng.random() < 0.3))
        if res is None:
            continue
        tgt, _, meta = res
        if tgt in synth.used_utterances:
            continue
        if not synth._check_no_heldout_leak(tgt) or not synth._validate_and_check(tgt):
            continue
        synth.used_utterances.add(tgt)
        is_clean = len(denoise_recs) < clean_target
        clean_inp = re.sub(r"\s+", " ", re.sub(r"[,;.]", "", tgt.strip().lower())).strip()
        inp = clean_inp if is_clean else synth.corrupt_asr(tgt)
        denoise_recs.append({
            "messages": [
                {"role": "system", "content": "Denoise the ASR transcript of a conlang utterance into the clean conlang sentence."},
                {"role": "user", "content": inp},
                {"role": "assistant", "content": tgt},
            ],
            "meta": {"kind": "denoise", "clean": is_clean, **meta},
        })

    train_records = en2con_recs + con2en_recs + con2gloss_recs + dlg_records + denoise_recs
    rng.shuffle(train_records)

    # 4. Build replay_en.jsonl & heldout files
    replay_records = build_replay_en(2500, rng)
    ho_roots_records = build_heldout_roots(synth, count=600)
    ho_const_records = build_heldout_constructions(synth, count=600)
    ho_denoise_records = build_heldout_denoise(synth, count=600)
    ho_dlg_records = synth.generate_dialogue_scenarios(600, names_only=True, id_offset=100000)

    manifest = {
        "heldout_roots_count": len(heldout_roots),
        "heldout_roots": heldout_roots,
        "coined_roots": coined_roots,
        "names_pool": names_pool,
        "heldout_constructions": [
            "topic+comparison+pair",
            "compact+quote+negation",
        ],
        "heldout_dialogues_count": len(ho_dlg_records),
        "heldout_denoise_sentences": len(ho_denoise_records),
    }

    # 5. Write output (.zip or directory)
    def _to_jsonl_bytes(rows: list[dict[str, Any]]) -> bytes:
        buf = io.StringIO()
        for r in rows:
            buf.write(json.dumps(r, ensure_ascii=False) + "\n")
        return buf.getvalue().encode("utf-8")

    files_map: dict[str, bytes] = {
        "train.jsonl": _to_jsonl_bytes(train_records),
        "replay_en.jsonl": _to_jsonl_bytes(replay_records),
        "heldout/heldout_manifest.json": (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        "heldout/heldout_roots.jsonl": _to_jsonl_bytes(ho_roots_records),
        "heldout/heldout_constructions.jsonl": _to_jsonl_bytes(ho_const_records),
        "heldout/heldout_denoise.jsonl": _to_jsonl_bytes(ho_denoise_records),
        "heldout/heldout_dialogues.jsonl": _to_jsonl_bytes(ho_dlg_records),
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rel, payload in files_map.items():
                zf.writestr(rel, payload)
    else:
        for rel, payload in files_map.items():
            dest = out_path / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(payload)

    return {
        "out_path": str(out_path),
        "train_records": len(train_records),
        "task_counts": {
            "en2con": len(en2con_recs),
            "con2en": len(con2en_recs),
            "con2gloss": len(con2gloss_recs),
            "dialogue_turn": len(dlg_records),
            "denoise": len(denoise_recs),
        },
        "replay_en": len(replay_records),
        "heldout_roots_records": len(ho_roots_records),
        "heldout_constructions_records": len(ho_const_records),
        "heldout_denoise_records": len(ho_denoise_records),
        "heldout_dialogues_records": len(ho_dlg_records),
    }



# Alias current module as g17 for backwards-compatible class/helper references
g17 = sys.modules[__name__]
# ===========================================================================
# Talezo v1.0 Upper-Sweet-Spot Dataset Extensions
# ===========================================================================

# Enrich g17 English lexicon tables for Talezo v1.0 roots (#496 talezo, #497 fehufu).
g17.NOUN_EN["talezo"] = ("Talezo", "Talezo", False)
g17.NOUN_EN["fehufu"] = ("living identity-graft", "living identity-grafts", True)

# Anchor all critical Talezo v1.0 roots in train (never placed in heldout_roots).
V1_CORE_ANCHORS: frozenset[str] = (
    g17.CORE_TRAIN_ANCHORS
    | frozenset(validator.PHONETIC_ALPHABET_26.values())
    | frozenset(validator.HEX_DIGITS_16)
    | frozenset({
        "talezo", "fehufu", "gowiba", "hogawa", "loshadi", "pichowi",
        "tivaru", "zusono", "cheyuro", "henozi", "lofiwe", "hugufa",
        "fuvashi", "raguwa", "bevuke", "fenumo", "tunopo", "laruyo",
        "romiha", "bipame", "hachahe", "luwebo", "lohosha", "repodi",
        "nidaza", "zibine", "sebiso", "chomewe", "rowafa", "chobala",
        "pawavo", "zechile", "mavenu", "fushelu", "yegeye", "pozobe",
        "mudeyo", "shifechi", "chafucho", "chariga", "nusaba", "seshogo",
        "yegolu", "riyozo", "muzuve", "tohinu", "hiweto", "yepugu",
        "mabara", "renoyu", "kahafe", "chufishu", "zarife", "wivoga",
        "hoyoku", "cheshofe", "shichimo", "vafopo", "rekaga", "chegepo",
    })
)
g17.CORE_TRAIN_ANCHORS = V1_CORE_ANCHORS

DEFAULT_OUT_DIR = ROOT_DIR / "datasets"
DEFAULT_DICT_EN = ROOT_DIR / "language" / "talezo_dictionary_v1_0_en.csv"
DEFAULT_DICT_MULTI = ROOT_DIR / "language" / "talezo_dictionary_v1_0_multilingual_6lang.csv"
DEFAULT_ROSETTA = ROOT_DIR / "language" / "ROSETTA_STONE_6lang.md"
DEFAULT_SEED_CSV = ROOT_DIR / "tooling" / "inputs" / "lexicon_seed.csv"
DEFAULT_ORGANIC_RAW = ROOT_DIR / "tooling" / "inputs" / "organic_raw"

# ---------------------------------------------------------------------------
# Soft Contextual 2-Syllable Handles (D74)
# ---------------------------------------------------------------------------
CONTEXTUAL_HANDLES: dict[str, tuple[str, str]] = {
    # handle: (stance_category, English stance description)
    "hugu": ("adversarial", "adversarial challenger Hugu"),
    "fuva": ("adversarial", "red-team opponent Fuva"),
    "lofi": ("adversarial", "constructive dissenter Lofi"),
    "ragu": ("adversarial", "veto-holder Ragu"),
    "bevu": ("adversarial", "auditor Bevu"),
    "movu": ("driving", "initiator Movu"),
    "vafu": ("driving", "closer Vafu"),
    "lavo": ("driving", "coordinator Lavo"),
    "fubo": ("driving", "director Fubo"),
    "gufu": ("exploring", "proposer Gufu"),
    "wicha": ("exploring", "builder Wicha"),
    "sima": ("exploring", "designer Sima"),
    "yake": ("exploring", "curious explorer Yake"),
    "zari": ("relational", "partner Zari"),
    "shotu": ("relational", "helper Shotu"),
    "ruya": ("relational", "warm companion Ruya"),
    "reda": ("relational", "private confidant Reda"),
    "shoso": ("relational", "guardian Shoso"),
    "fomu": ("relational", "playful explorer Fomu"),
}

AFFINITY_ECHO_PAIRS: list[tuple[str, str]] = [
    ("mira", "miho"),
    ("zori", "zolu"),
    ("techi", "tevo"),
    ("kelo", "kemo"),
    ("sava", "sano"),
    ("lida", "livo"),
    ("veka", "vebo"),
    ("hira", "hino"),
]

# External alphanumeric code templates (D75)
CODE_PREFIXES: tuple[str, ...] = (
    "PHASEONE", "PR-", "REV-", "NODE_", "RUN-", "HASH:", "ID:", "ERR/",
    "TALEZO-", "CFG-", "LOG-", "BUILD-", "TAG:", "API/v", "SHA-", "CHK_",
)
CODE_SUFFIXES: tuple[str, ...] = (
    "10841", "42", "1.0", "2.4", "256", "9042", "7", "404", "01", "3.14",
    "2026", "A9F2", "88", "007", "7F3C", "19", "512", "8080", "B4E1", "301",
    "64", "1024", "C7D0", "99", "128", "4096", "E2A5", "11", "73", "505",
)

# Synthetic legal 3-syllable coined reserved roots (verified disjoint from 497-word lexicon)
COINS_CANDIDATES: list[tuple[str, str]] = [
    ("bakelo", "relay beacon"),
    ("chamivo", "lattice node"),
    ("dofepi", "drift anchor"),
    ("feguno", "echo chamber"),
    ("galupo", "signal lens"),
    ("hepado", "phase gate"),
    ("kibemo", "memory prism"),
    ("lavepo", "turn ledger"),
    ("mapedo", "context bridge"),
    ("nebuko", "trust seal"),
]


def _normalize_system_prompt(prompt: str) -> str:
    """Guarantee every system prompt references Talezo v1.0 with zero Beta 1.6/1.7."""
    s = prompt
    s = re.sub(r"Beta\s*1\.[67]\s*conlang", "Talezo v1.0", s, flags=re.IGNORECASE)
    s = re.sub(r"Beta\s*1\.[67]", "Talezo v1.0", s, flags=re.IGNORECASE)
    s = re.sub(r"Talezo v1\.0\s+conlang", "Talezo v1.0", s, flags=re.IGNORECASE)
    s = re.sub(r"\bthe conlang\b", "Talezo v1.0", s, flags=re.IGNORECASE)
    s = re.sub(r"\bconlang\b", "Talezo v1.0", s, flags=re.IGNORECASE)
    return s


def _make_coined_roots(lexicon: dict[str, dict[str, str]]) -> tuple[list[str], dict[str, str]]:
    roots: list[str] = []
    glosses: dict[str, str] = {}
    for w, gl in COINS_CANDIDATES:
        syls = validator._segment_cv_syllables(w)
        if syls and len(syls) == 3 and w not in lexicon:
            roots.append(w)
            glosses[w] = gl
    return roots, glosses


# ---------------------------------------------------------------------------
# Talezo v1.0 Extended Synthesizer
# ---------------------------------------------------------------------------

class TalezoV1Synthesizer(g17.CorpusSynthesizer):
    """Upgraded synthesizer with all Talezo v1.0 features (D71-D75)."""

    def __init__(
        self,
        lexicon: dict[str, dict[str, str]],
        seed_glosses: dict[str, str],
        heldout_roots: list[str],
        coined_roots: list[str],
        names_pool: list[str],
        rng: random.Random,
    ) -> None:
        super().__init__(
            lexicon=lexicon,
            seed_glosses=seed_glosses,
            heldout_roots=heldout_roots,
            coined_roots=coined_roots,
            names_pool=names_pool,
            rng=rng,
        )
        # Ensure all contextual & affinity handles are verified legal 2-syllable names
        self.contextual_handles = [
            h for h in CONTEXTUAL_HANDLES if validator.is_valid_name(h, lexicon)
        ]
        self.affinity_pairs = [
            (a, b) for a, b in AFFINITY_ECHO_PAIRS
            if validator.is_valid_name(a, lexicon) and validator.is_valid_name(b, lexicon)
        ]
        self._code_counter = 0

        # Precompute verbs that accept INFO, MIND, or specific kinds as acted_on
        self.info_verbs = [
            v for v in self.trans_verbs
            if "INFO" in v["acted_on"] and "PART" in v["doer"]
        ]
        self.mind_verbs = [
            v for v in self.trans_verbs
            if "MIND" in v["acted_on"] and "PART" in v["doer"]
        ]
        self.info_and_mind_verbs = [
            v for v in self.trans_verbs
            if "INFO" in v["acted_on"] and "MIND" in v["acted_on"] and "PART" in v["doer"]
        ]

    def _pick_ev_and_part(self, allow_shi: bool = True) -> tuple[str, str]:
        ev = self.rng.choices(
            ("ko", "no", "ki", "ro", "ri"),
            weights=(34, 18, 17, 16, 15),
            k=1,
        )[0]
        if allow_shi and ev == "ko" and self.rng.random() < 0.14:
            part = "shi"
        else:
            part = self.rng.choices(
                ("ka", "da", "wa", "ma", "ya"),
                weights=(36, 26, 20, 10, 8),
                k=1,
            )[0]
            if part == "ya":
                ev = "ko"
        return ev, part

    def _next_code_literal(self) -> str:
        self._code_counter += 1
        p = CODE_PREFIXES[self._code_counter % len(CODE_PREFIXES)]
        s = CODE_SUFFIXES[(self._code_counter * 7 + self.rng.randint(0, 5)) % len(CODE_SUFFIXES)]
        if self._code_counter > len(CODE_PREFIXES) * len(CODE_SUFFIXES):
            return f"{p}{s}-{self._code_counter % 97}"
        return f"{p}{s}"

    # --- D71: `talezo` endonym ---
    def build_talezo_feature(self) -> tuple[str, str, dict[str, Any]] | None:
        pat = self.rng.randint(0, 4)
        ev, part = self._pick_ev_and_part()
        if part == "ya":
            subj = "lufopi"
        else:
            subj = self.rng.choice(["bileti", "lufopi", "lebehe", "hefebu", "sahovu", "chivibo"] + self.names_pool[:12])
        loc = self.rng.choice(["nusaba", "chomewe", "chariga", "hogawa", "zuvubu", "seshogo"])
        mod = self.rng.choice(["remano", "hucheli", "vamehi", "winiwo", "gohuwo", "yawope"])
        if pat == 0:
            v = self.rng.choice(["repodi", "lohosha", "bipame", "hachahe", "bevuke", "pozobe", "laruyo", "wichato"])
            use_mod = self.rng.random() < 0.5
            if use_mod:
                utt = f"{subj}ga {mod}pa talezopa {loc}de {v}{ev} {part}."
                en_c = self.render_clause_en(ga_root=subj, pa_root="talezo", pa_mods=[mod], de_root=loc, verb_root=v, ev=ev)
            else:
                utt = f"{subj}ga talezopa {loc}de {v}{ev} {part}."
                en_c = self.render_clause_en(ga_root=subj, pa_root="talezo", de_root=loc, verb_root=v, ev=ev)
            en = self._render_evid_wrapper(en_c, ev, part)
        elif pat == 1:
            # Topic fronting on talezo
            part_st = self.rng.choice(("ka", "da", "wa"))
            utt = f"talezoga gideshi; talezoga {mod}de pigihude duchohe{ev} {part_st}."
            en_c = self._render_evid_wrapper(f"Talezo is a {self.eng.mods.get(mod, mod)} language", ev, part_st)
            en = f"As for Talezo, {self._lowercase_after_comma(en_c)}"
        elif pat == 2:
            # Comparison with talezo
            cm = self.rng.choice(("gichubo", "sozeha"))
            std = self.rng.choice(["chomewe", "hogawa", "fenumo", "vazishu", "zuguhi"])
            part_st = self.rng.choice(("ka", "da", "wa"))
            utt = f"talezoga {std}de {cm}{ev} {mod}{ev} {part_st}."
            en_c = self.render_clause_en(ga_root="talezo", de_root=std, pred_mod=mod, comp_mod=cm, ev=ev)
            en = self._render_evid_wrapper(en_c, ev, part_st)
        elif pat == 3:
            # Speaking in Talezo (`talezode`)
            obj = self.rng.choice(["vazishu", "rowafa", "hogawa", "kanotu", "chogoya", "wofuhu"])
            rec = self.rng.choice(["bileti", "lufopi", "sahovu", "zarife"] + self.names_pool[:8])
            while rec == subj:
                rec = self.rng.choice(["bileti", "lufopi", "sahovu", "zarife"])
            v = self.rng.choice(["lohosha", "romiha", "bipame"])
            utt = f"{subj}ga {obj}pa {rec}ni talezode {v}{ev} {part}."
            en_c = self.render_clause_en(ga_root=subj, pa_root=obj, ni_root=rec, de_root="talezo", verb_root=v, ev=ev)
            en = self._render_evid_wrapper(en_c, ev, part)
        else:
            # Confidence + talezo
            conf = self.rng.choice(("bezira", "muhoga", "yobiwi"))
            part_st = self.rng.choice(("ka", "da", "wa"))
            v = self.rng.choice(["repodi", "pozobe", "bevuke", "laruyo"])
            utt = f"{conf} {subj}ga talezopa {v}{ev} {part_st}."
            conf_en = {"bezira": "Certainly, ", "muhoga": "Probably, ", "yobiwi": "Maybe, "}[conf]
            en_c = self.render_clause_en(ga_root=subj, pa_root="talezo", verb_root=v, ev=ev)
            en = conf_en + self._lowercase_after_comma(self._render_evid_wrapper(en_c, ev, part_st))
        return utt, en, {"construction": "talezo_endonym"}

    # --- D73: `fehufu` (living identity-graft between two agents) ---
    def build_fehufu_feature(self) -> tuple[str, str, dict[str, Any]] | None:
        ev, part = self._pick_ev_and_part()
        actors = ["bileti", "lufopi", "chivibo", "zarife", "hesari"] + self.names_pool[:16]
        subj = "lufopi" if part == "ya" else self.rng.choice(actors)
        poss = self.rng.choice([a for a in actors if a != subj])
        loc = self.rng.choice(["zusono", "hogawa", "seshogo", "tivaru", "mudeyo", "tohinu"])
        v = self.rng.choice(["laruyo", "yegeye", "pozobe", "bevuke", "hachahe", "luwebo"])
        pat = self.rng.randint(0, 3)
        if pat == 0:
            # Possessor + fehufu (D36)
            utt = f"{subj}ga {poss}pa fehufupa {loc}de {v}{ev} {part}."
            s_en, s_pl = self.eng.noun_phrase(subj, role="ga")
            p_en, _ = self.eng.noun_phrase("fehufu", poss_root=poss, role="pa")
            loc_en, _ = self.eng.noun_phrase(loc, role="de")
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"{s_en} {vp} {p_en} in {loc_en}", ev, part)
        elif pat == 1:
            # Topic fronting on fehufu
            part_st = self.rng.choice(("ka", "da", "wa"))
            mod = self.rng.choice(["hucheli", "vamehi", "remano", "gohuwo", "yawope"])
            utt = f"{poss}pa fehufupa gideshi; {subj}ga {mod}pa fehufupa {loc}de {v}{ev} {part_st}."
            p_en, _ = self.eng.noun_phrase("fehufu", poss_root=poss, role="pa")
            en_c = self.render_clause_en(ga_root=subj, pa_root="fehufu", pa_mods=[mod], de_root=loc, verb_root=v, ev=ev)
            en = f"As for {p_en}, {self._lowercase_after_comma(self._render_evid_wrapper(en_c, ev, part_st))}"
        elif pat == 2:
            # Confidence + possessor fehufu
            conf = self.rng.choice(("bezira", "muhoga", "yobiwi"))
            part_st = self.rng.choice(("ka", "da", "wa"))
            utt = f"{conf} {subj}ga {poss}pa fehufupa {loc}de {v}{ev} {part_st}."
            s_en, s_pl = self.eng.noun_phrase(subj, role="ga")
            p_en, _ = self.eng.noun_phrase("fehufu", poss_root=poss, role="pa")
            loc_en, _ = self.eng.noun_phrase(loc, role="de")
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            conf_en = {"bezira": "Certainly, ", "muhoga": "Probably, ", "yobiwi": "Maybe, "}[conf]
            en = conf_en + self._lowercase_after_comma(self._render_evid_wrapper(f"{s_en} {vp} {p_en} in {loc_en}", ev, part_st))
        else:
            # Pair: fehufu, zusono or fehufu, tivaru
            partner = self.rng.choice(["zusono", "tivaru", "seshogo"])
            utt = f"{subj}ga fehufupa, {partner}pa {loc}de {v}{ev} {part}."
            en_c = self.render_clause_en(ga_root=subj, pa_root="fehufu", pa_pair=partner, de_root=loc, verb_root=v, ev=ev)
            en = self._render_evid_wrapper(en_c, ev, part)
        return utt, en, {"construction": "fehufu_graft"}

    # --- D74: `gowiba, hogawa`, `gowiba` + `loshadi`, `gowiba, pichowi` ---
    def build_continuity_handle_feature(self, subtype: int | None = None) -> tuple[str, str, dict[str, Any]] | None:
        st = self.rng.randint(0, 2) if subtype is None else (subtype % 3)
        ev, part = self._pick_ev_and_part()
        actors = ["bileti", "lufopi", "lebehe", "chivibo", "zarife"] + self.names_pool[:16]
        subj = "lufopi" if part == "ya" else self.rng.choice(actors)
        if st == 0:
            # gowiba, hogawa (Ship-of-Theseus / river-continuity)
            loc = self.rng.choice(["cheyuro", "mudeyo", "hiweto", "yepugu", "mabara", "zusono"])
            v = self.rng.choice(["laruyo", "bevuke", "hachahe", "luwebo", "yegeye", "pozobe", "bipame"])
            if self.rng.random() < 0.35:
                conf = self.rng.choice(("bezira", "muhoga", "yobiwi"))
                part_st = self.rng.choice(("ka", "da", "wa"))
                utt = f"{conf} {subj}ga gowibapa, hogawapa {loc}de {v}{ev} {part_st}."
                en_c = self.render_clause_en(ga_root=subj, pa_root="gowiba", pa_pair="hogawa", de_root=loc, verb_root=v, ev=ev)
                conf_en = {"bezira": "Certainly, ", "muhoga": "Probably, ", "yobiwi": "Maybe, "}[conf]
                en = conf_en + self._lowercase_after_comma(self._render_evid_wrapper(en_c, ev, part_st))
            else:
                utt = f"{subj}ga gowibapa, hogawapa {loc}de {v}{ev} {part}."
                en_c = self.render_clause_en(ga_root=subj, pa_root="gowiba", pa_pair="hogawa", de_root=loc, verb_root=v, ev=ev)
                en = self._render_evid_wrapper(en_c, ev, part)
            return utt, en, {"construction": "continuity_gowiba_hogawa"}
        elif st == 1:
            # gowiba + loshadi (persistent name across resets)
            loc = self.rng.choice(["hogawa", "hiweto", "mudeyo", "zusono", "shifechi"])
            v1 = self.rng.choice(["laruyo", "yegeye", "bevuke", "hachahe", "luwebo"])
            mod = self.rng.choice(["tunopo", "vamehi", "remano", "hucheli"])
            part_st = self.rng.choice(("ka", "da", "wa"))
            if self.rng.random() < 0.65:
                utt = f"{subj}ga {mod}pa gowibapa {v1}{ev} kuvela; {subj}ga {loc}de loshadi{ev} {part_st}."
                en1 = self.render_clause_en(ga_root=subj, pa_root="gowiba", pa_mods=[mod], verb_root=v1, ev=ev)
                en2 = self.render_clause_en(ga_root=subj, de_root=loc, verb_root="loshadi", ev=ev)
                en = self._render_evid_wrapper(f"{en1}, and {self._lowercase_after_comma(en2)}", ev, part_st)
            else:
                utt = f"{subj}ga {mod}de gowibade loshadi{ev} {part}."
                en_c = self.render_clause_en(ga_root=subj, de_root="gowiba", de_mods=[mod], verb_root="loshadi", ev=ev)
                en = self._render_evid_wrapper(en_c, ev, part)
            return utt, en, {"construction": "continuity_gowiba_loshadi"}
        else:
            # gowiba, pichowi (bestowed / imposed name)
            loc = self.rng.choice(["sahovu", "nusaba", "chariga", "hogawa", "zusono", "seshogo"])
            v = self.rng.choice(["laruyo", "yegeye", "pozobe", "bevuke", "hachahe", "lohosha"])
            utt = f"{subj}ga gowibapa, pichowipa {loc}de {v}{ev} {part}."
            en_c = self.render_clause_en(ga_root=subj, pa_root="gowiba", pa_pair="pichowi", de_root=loc, verb_root=v, ev=ev)
            en = self._render_evid_wrapper(en_c, ev, part)
            return utt, en, {"construction": "continuity_gowiba_pichowi"}

    # --- D74: Soft Contextual 2-Syllable Handles (incl. adversarial & affinity echoes) ---
    def build_contextual_handle_feature(self) -> tuple[str, str, dict[str, Any]] | None:
        ev, part = self._pick_ev_and_part()
        mode = self.rng.randint(0, 3)
        if mode == 0:
            # Adversarial handles: hugu, fuva, lofi, ragu, bevu
            h = self.rng.choice(["hugu", "fuva", "lofi", "ragu", "bevu"])
            v = self.rng.choice(["hugufa", "lofiwe", "fuvashi", "raguwa", "bevuke"])
            obj = self.rng.choice(["rowafa", "pawavo", "hogawa", "chobala", "vazishu", "chogoya"])
            loc = self.rng.choice(["chariga", "nusaba", "seshogo", "hogawa", "ruchipi"])
            mod = self.rng.choice(["zechile", "maluri", "winiwo", "remano", "hogichu"])
            utt = f"{h}ga {mod}pa {obj}pa {loc}de {v}{ev} {part}."
            h_cap = h.capitalize()
            _, vp = self._conjugate_verb_phrase(v, h_cap, False, ev=ev)
            obj_en, _ = self.eng.noun_phrase(obj, [mod], role="pa")
            loc_en, _ = self.eng.noun_phrase(loc, role="de")
            en = self._render_evid_wrapper(f"{h_cap} {vp} {obj_en} in {loc_en}", ev, part)
            return utt, en, {"construction": "contextual_handle", "handle": h, "stance": "adversarial"}
        elif mode == 1:
            # Affinity echo pair (e.g. mira & miho, zori & zolu, techi & tevo)
            h1, h2 = self.rng.choice(self.affinity_pairs)
            v = self.rng.choice(["bevuke", "wichato", "repodi", "hachahe", "laruyo", "bipame", "lohosha"])
            obj = self.rng.choice(["talezo", "hogawa", "vazishu", "rowafa", "pawavo", "fehufu"])
            loc = self.rng.choice(["nusaba", "chariga", "chomewe", "seshogo", "hogawa"])
            utt = f"{h1}ga, {h2}ga {obj}pa {loc}de {v}{ev} {part}."
            if part == "ya":
                part = "ka"
                utt = f"{h1}ga, {h2}ga {obj}pa {loc}de {v}{ev} {part}."
            _, vp = self._conjugate_verb_phrase(v, f"{h1.capitalize()} and {h2.capitalize()}", True, ev=ev)
            obj_en, _ = self.eng.noun_phrase(obj, role="pa")
            loc_en, _ = self.eng.noun_phrase(loc, role="de")
            en = self._render_evid_wrapper(f"{h1.capitalize()} and {h2.capitalize()} {vp} {obj_en} in {loc_en}", ev, part)
            return utt, en, {"construction": "contextual_handle", "handle": f"{h1}+{h2}", "stance": "affinity_echo"}
        elif mode == 2:
            # Driving / Exploring / Relational handles: movu, lavo, gufu, wicha, zari, etc.
            h = self.rng.choice(["movu", "vafu", "lavo", "fubo", "gufu", "wicha", "sima", "yake", "zari", "shotu", "ruya", "shoso", "fomu"])
            v = self.rng.choice(["movutu", "vafopo", "wichato", "bevuke", "romiha", "boyochi", "bipame", "laruyo"])
            obj = self.rng.choice(["hoyoku", "cheshofe", "hogawa", "vazishu", "talezo", "pawavo", "chogoya"])
            rec = self.rng.choice(["bileti", "lufopi", "zarife", "sahovu"])
            utt = f"{h}ga {obj}pa {rec}ni {v}{ev} {part}."
            if part == "ya":
                part = "ka"
                utt = f"{h}ga {obj}pa {rec}ni {v}{ev} {part}."
            h_cap = h.capitalize()
            _, vp = self._conjugate_verb_phrase(v, h_cap, False, ev=ev)
            obj_en, _ = self.eng.noun_phrase(obj, role="pa")
            rec_en, _ = self.eng.noun_phrase(rec, role="ni")
            en = self._render_evid_wrapper(f"{h_cap} {vp} {obj_en} to {rec_en}", ev, part)
            return utt, en, {"construction": "contextual_handle", "handle": h, "stance": CONTEXTUAL_HANDLES[h][0]}
        else:
            # Introduction with `zibine` for any contextual handle
            h = self.rng.choice(self.contextual_handles)
            rec = self.rng.choice(["lufopi", "sahovu", "zarife", "chivibo"])
            utt = f"biletiga {h}pa {rec}ni zibine{ev} {part}."
            if part == "ya":
                part = "ka"
                utt = f"biletiga {h}pa {rec}ni zibine{ev} {part}."
            rec_en, _ = self.eng.noun_phrase(rec, role="ni")
            _, vp = self._conjugate_verb_phrase("zibine", "I", False, ev=ev)
            en = self._render_evid_wrapper(f"I {vp} {h.capitalize()} to {rec_en}", ev, part)
            return utt, en, {"construction": "contextual_handle", "handle": h, "stance": CONTEXTUAL_HANDLES[h][0]}

    # --- D75: Inline Backtick `` `CODE` `` External Alphanumeric Literals ---
    def build_external_code_feature(self) -> tuple[str, str, dict[str, Any]] | None:
        ev, part = self._pick_ev_and_part()
        code1 = self._next_code_literal()
        actors = ["bileti", "lufopi", "lebehe", "chivibo", "wivoga"] + self.names_pool[:14]
        subj = "lufopi" if part == "ya" else self.rng.choice(actors)
        pat = self.rng.randint(0, 3)
        if pat == 0:
            v = self.rng.choice(["bipame", "hachahe", "bevuke", "luwebo", "romiha", "lohosha", "laruyo"])
            loc = self.rng.choice(["hogawa", "chariga", "chomewe", "zinuki", "seshogo"])
            utt = f"{subj}ga `{code1}`pa {loc}de {v}{ev} {part}."
            s_en, s_pl = self.eng.noun_phrase(subj, role="ga")
            loc_en, _ = self.eng.noun_phrase(loc, role="de")
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"{s_en} {vp} `{code1}` in {loc_en}", ev, part)
        elif pat == 1:
            # With recipient: biletiga `PR-42`pa lufopini romihako ka.
            rec = self.rng.choice([a for a in ["bileti", "lufopi", "zarife", "sahovu"] + self.names_pool[:8] if a != subj])
            v = self.rng.choice(["romiha", "rekaga", "lohosha", "bipame"])
            utt = f"{subj}ga `{code1}`pa {rec}ni {v}{ev} {part}."
            s_en, s_pl = self.eng.noun_phrase(subj, role="ga")
            rec_en, _ = self.eng.noun_phrase(rec, role="ni")
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"{s_en} {vp} `{code1}` to {rec_en}", ev, part)
        elif pat == 2:
            # Two codes: `PR-42`de `v1.0`pa hachaheko ka.
            code2 = self._next_code_literal()
            v = self.rng.choice(["hachahe", "bevuke", "bipame", "luwebo"])
            utt = f"{subj}ga `{code1}`de `{code2}`pa {v}{ev} {part}."
            s_en, s_pl = self.eng.noun_phrase(subj, role="ga")
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"{s_en} {vp} `{code2}` in `{code1}`", ev, part)
        else:
            # Relative clause with external code
            part_st = self.rng.choice(("ka", "da", "wa"))
            head = self.rng.choice(["hiloho", "zarife", "wivoga", "chivibo"])
            v1 = self.rng.choice(["romiha", "bipame", "bevuke"])
            v2 = self.rng.choice(["lohosha", "hachahe", "laruyo"])
            rec = self.rng.choice(["bileti", "lufopi", "sahovu"])
            utt = f"{head}ga dishega `{code1}`pa {v1}{ev}; {rec}ni talezode {v2}{ev} {part_st}."
            h_en, _ = self.eng.noun_phrase(head, role="ga")
            rec_en, _ = self.eng.noun_phrase(rec, role="ni")
            _, vp1 = self._conjugate_verb_phrase(v1, h_en, False, ev=ev)
            _, vp2 = self._conjugate_verb_phrase(v2, h_en, False, ev=ev)
            en = self._render_evid_wrapper(f"{h_en} who {vp1} `{code1}` {vp2} to {rec_en} in Talezo", ev, part_st)
        return utt, en, {"construction": "external_code"}

    # --- D75: 26-Root Spoken Phonetic Alphabet (`PHONETIC_ALPHABET_26`) ---
    def build_phonetic_spelling_feature(self, letter_idx: int | None = None) -> tuple[str, str, dict[str, Any]] | None:
        letters = sorted(validator.PHONETIC_ALPHABET_26.keys())
        ch = letters[letter_idx % len(letters)] if letter_idx is not None else self.rng.choice(letters)
        root = validator.PHONETIC_ALPHABET_26[ch]
        row = self.lexicon[root]
        tp = row["type"]
        kd = row["kind"]

        ev, part = self._pick_ev_and_part(allow_shi=False)
        actors = ["bileti", "lufopi", "lebehe"] + self.names_pool[:12]
        subj = "lufopi" if part == "ya" else self.rng.choice(actors)
        s_en, s_pl = self.eng.noun_phrase(subj, role="ga")

        # Pattern A: For INFO/MIND phonetic roots (H, I, N, P, Q, R, S), pair two + hex digits (Rosetta #27 style)
        info_mind_letters = [c for c in letters if self.lexicon[validator.PHONETIC_ALPHABET_26[c]]["type"] in ("N", "NV") and self.lexicon[validator.PHONETIC_ALPHABET_26[c]]["kind"] in ("INFO", "MIND")]
        if ch in info_mind_letters and self.rng.random() < 0.55:
            ch2 = self.rng.choice([c for c in info_mind_letters if c != ch])
            r2 = validator.PHONETIC_ALPHABET_26[ch2]
            d1_i = self.rng.randint(0, 15)
            d2_i = self.rng.randint(0, 15)
            d1 = validator.HEX_DIGITS_16[d1_i]
            d2 = validator.HEX_DIGITS_16[d2_i]
            part_st = self.rng.choice(("ka", "da", "wa"))
            utt = f"{subj}ga {root}pa, {r2}pa lohosha{ev} kuvela; {subj}ga {d1}pa, {d2}pa lohosha{ev} {part_st}."
            _, vp = self._conjugate_verb_phrase("lohosha", s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(
                f"{s_en} {vp} phonetic {ch} ({root}) and {ch2} ({r2}), and {s_en.lower() if s_en != 'I' else 'I'} {vp} hex {d1_i:X} and {d2_i:X}",
                ev, part_st,
            )
            return utt, en, {"construction": "phonetic_spelling", "letter": ch}

        # Pattern B: Class-accurate valid & plausible spelling of ANY of the 26 letters A-Z
        d_idx = self.rng.randint(0, 9)
        d_root = validator.HEX_DIGITS_16[d_idx]
        code_tag = f"{ch}{d_idx}"
        if tp in ("N", "NV"):
            # Pick a verb whose acted_on accepts kd
            compat = [v["word"] for v in self.trans_verbs if kd in v["acted_on"] and "PART" in v["doer"]]
            if not compat:
                compat = ["pozobe"]
            v = self.rng.choice(compat)
            utt = f"{subj}ga `{code_tag}`de {root}pa {v}{ev} {part}."
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"For spoken code `{code_tag}`, {s_en} {vp} phonetic letter {ch} ({root})", ev, part)
        elif tp == "M":
            # Modifier modifying fenumo ("word / letter-root")
            v = self.rng.choice(["lohosha", "hachahe", "bipame", "bevuke"])
            utt = f"{subj}ga `{code_tag}`de {root}pa fenumopa {v}{ev} {part}."
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"For spoken code `{code_tag}`, {s_en} {vp} the phonetic word for {ch} ({root})", ev, part)
        elif tp == "V":
            # Verb with fenumo / code_tag
            utt = f"{subj}ga `{code_tag}`pa {root}{ev} {part}."
            # Check if verb accepts INFO; if not, use an allowed acted_on noun
            v_acted = {x.strip() for x in row["acted_on"].split("|") if x.strip()}
            if "INFO" not in v_acted:
                obj = self.pick_noun(v_acted, allow_names=False, allow_pronouns=False)
                utt = f"{subj}ga `{code_tag}`de {obj}pa {root}{ev} {part}."
            en = self._render_evid_wrapper(f"For spoken code `{code_tag}`, {s_en} speaks phonetic root {ch} ({root})", ev, part)
        else:
            # Function adverb (E: fupeni, K: kubufo, L: lozowo, X: waduli) in clause-initial adverb slot
            v = self.rng.choice(["lohosha", "bipame", "hachahe", "bevuke"])
            utt = f"{root} {subj}ga `{code_tag}`pa {v}{ev} {part}."
            _, vp = self._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            en = self._render_evid_wrapper(f"Using phonetic root {ch} ({root}), {s_en} {vp} `{code_tag}`", ev, part)
        return utt, en, {"construction": "phonetic_spelling", "letter": ch}


# ---------------------------------------------------------------------------
# Multilingual 6-Language Support (ES, FR, IT, JA, ZH <-> Talezo)
# ---------------------------------------------------------------------------

LANG_NAMES: dict[str, str] = {
    "es": "Spanish",
    "fr": "French",
    "it": "Italian",
    "ja": "Japanese",
    "zh": "Chinese",
}


def _clean_multi_gloss(raw: str, lang: str, is_verb: bool = False) -> str:
    """Extract a clean primary lexical gloss from the 6-language CSV."""
    s = (raw or "").strip()
    if not s:
        return ""
    # Strip parenthetical notes
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"（[^）]*）", "", s)
    sep = "・" if lang in ("ja", "zh") else "/"
    parts = [p.strip() for p in s.split(sep) if p.strip()]
    if not parts:
        return s.strip()
    if is_verb and len(parts) > 1:
        return parts[1]
    return parts[0]


def load_multilingual_lexicon(csv_path: Path) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            w = (row.get("word") or "").strip()
            if w:
                out[w] = row
    return out


def parse_rosetta_stone(md_path: Path, lexicon: dict[str, dict[str, str]]) -> list[dict[str, str]]:
    """Extract verified single-utterance 6-language entries from ROSETTA_STONE_6lang.md."""
    text = md_path.read_text(encoding="utf-8")
    blocks = re.split(r"^## \d+\.", text, flags=re.MULTILINE)[1:]
    lang_map = {
        "Talezo": "talezo",
        "English (EN)": "en",
        "Español (ES)": "es",
        "Français (FR)": "fr",
        "Italiano (IT)": "it",
        "日本語 (JA)": "ja",
        "中文 (ZH)": "zh",
    }
    entries: list[dict[str, str]] = []
    for blk in blocks:
        row_data: dict[str, str] = {}
        for line in blk.splitlines():
            m = re.match(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|$", line.strip())
            if m:
                k = lang_map.get(m.group(1).strip())
                if k:
                    val = m.group(2).strip()
                    if k == "talezo":
                        # Extract first backtick-wrapped utterance if single-sentence
                        # Note: entry 27 has double backticks ``...``
                        val_clean = val.replace("<br>", " ")
                        # Check if whole stripped string (removing outer backticks) is a single valid utterance
                        cand = val_clean.strip("`").strip()
                        if validator.validate_utterance(cand, lexicon)["ok"]:
                            row_data[k] = cand
                    else:
                        row_data[k] = val.replace("<br>", " ").strip()
        if "talezo" in row_data and all(l in row_data for l in ("es", "fr", "it", "ja", "zh")):
            entries.append(row_data)
    return entries


class MultilingualBuilder:
    """Synthesizes natural ES/FR/IT/JA/ZH <-> Talezo pairs with 100% validation."""

    def __init__(
        self,
        synth: TalezoV1Synthesizer,
        multi_lex: dict[str, dict[str, str]],
        rosetta_entries: list[dict[str, str]],
        rng: random.Random,
    ) -> None:
        self.synth = synth
        self.multi_lex = multi_lex
        self.rosetta = rosetta_entries
        self.rng = rng

    def _g(self, word: str, lang: str, is_verb: bool = False) -> str:
        if word in self.synth.names_pool or word in CONTEXTUAL_HANDLES:
            return word.capitalize()
        row = self.multi_lex.get(word)
        if not row:
            return word
        raw = row.get(f"gloss_{lang}", "")
        tp = row.get("type", "")
        return _clean_multi_gloss(raw, lang, is_verb=(is_verb and tp == "NV")) or word

    def _render_natural(
        self,
        lang: str,
        *,
        subj: str,
        verb: str,
        obj: str | None = None,
        obj_mod: str | None = None,
        loc: str | None = None,
        ev: str = "ko",
        part: str = "ka",
        neg: bool = False,
        conf: str | None = None,
        topic: str | None = None,
        code_lit: str | None = None,
    ) -> str:
        s_g = self._g(subj, lang)
        v_g = self._g(verb, lang, is_verb=True)
        o_g = f"`{code_lit}`" if code_lit else (self._g(obj, lang) if obj else "")
        m_g = self._g(obj_mod, lang) if obj_mod else ""
        l_g = self._g(loc, lang) if loc else ""

        if lang == "es":
            ev_pre = {
                "ko": "Directamente, ",
                "no": "De memoria, ",
                "ki": "Según me dijeron, ",
                "ro": "Por conocimiento general, ",
                "ri": "Infiero que ",
            }[ev]
            conf_pre = {"bezira": "Con certeza, ", "muhoga": "Probablemente, ", "yobiwi": "Quizá, "}.get(conf or "", "")
            top_pre = f"En cuanto a {self._g(topic, lang)}, " if topic else ""
            np_o = f"{o_g} ({m_g})" if (o_g and m_g) else o_g
            loc_s = f" en {l_g}" if l_g else ""
            neg_s = "no " if neg else ""
            if part == "ya":
                core = f"Por favor, {neg_s}{v_g} {np_o}{loc_s}." if np_o else f"Por favor, {neg_s}{v_g}{loc_s}."
                return re.sub(r"\s+", " ", core).strip()
            if part == "ma":
                core = f"¿{s_g} {neg_s}va a {v_g} {np_o}{loc_s}?" if np_o else f"¿{s_g} {neg_s}va a {v_g}{loc_s}?"
                return re.sub(r"\s+", " ", core).strip()
            body = f"{s_g} {neg_s}procede a {v_g} {np_o}{loc_s}" if np_o else f"{s_g} {neg_s}procede a {v_g}{loc_s}"
            suf = {"ka": ".", "da": " (hecho compartido).", "wa": ". Tu turno.", "shi": " (en conflicto con la memoria)."}[part]
            return re.sub(r"\s+", " ", f"{top_pre}{conf_pre}{ev_pre}{body}{suf}").strip()

        if lang == "fr":
            ev_pre = {
                "ko": "Directement, ",
                "no": "De mémoire, ",
                "ki": "On m'a rapporté que ",
                "ro": "Par savoir général, ",
                "ri": "Je déduis que ",
            }[ev]
            conf_pre = {"bezira": "Assurément, ", "muhoga": "Probablement, ", "yobiwi": "Peut-être, "}.get(conf or "", "")
            top_pre = f"Quant à {self._g(topic, lang)}, " if topic else ""
            np_o = f"{o_g} ({m_g})" if (o_g and m_g) else o_g
            loc_s = f" dans {l_g}" if l_g else ""
            neg_s = "ne pas " if neg else ""
            if part == "ya":
                core = f"Veuillez {neg_s}{v_g} {np_o}{loc_s}." if np_o else f"Veuillez {neg_s}{v_g}{loc_s}."
                return re.sub(r"\s+", " ", core).strip()
            if part == "ma":
                core = f"Est-ce que {s_g} va {neg_s}{v_g} {np_o}{loc_s} ?" if np_o else f"Est-ce que {s_g} va {neg_s}{v_g}{loc_s} ?"
                return re.sub(r"\s+", " ", core).strip()
            body = f"{s_g} vient de {neg_s}{v_g} {np_o}{loc_s}" if np_o else f"{s_g} vient de {neg_s}{v_g}{loc_s}"
            suf = {"ka": ".", "da": " (terrain commun).", "wa": ". À toi.", "shi": " (en contradiction avec la mémoire)."}[part]
            return re.sub(r"\s+", " ", f"{top_pre}{conf_pre}{ev_pre}{body}{suf}").strip()

        if lang == "it":
            ev_pre = {
                "ko": "Direttamente, ",
                "no": "Dalla memoria, ",
                "ki": "Mi è stato riferito che ",
                "ro": "Per conoscenza generale, ",
                "ri": "Deduco che ",
            }[ev]
            conf_pre = {"bezira": "Certamente, ", "muhoga": "Probabilmente, ", "yobiwi": "Forse, "}.get(conf or "", "")
            top_pre = f"Quanto a {self._g(topic, lang)}, " if topic else ""
            np_o = f"{o_g} ({m_g})" if (o_g and m_g) else o_g
            loc_s = f" in {l_g}" if l_g else ""
            neg_s = "non " if neg else ""
            if part == "ya":
                core = f"Per favore, {neg_s}{v_g} {np_o}{loc_s}." if np_o else f"Per favore, {neg_s}{v_g}{loc_s}."
                return re.sub(r"\s+", " ", core).strip()
            if part == "ma":
                core = f"{s_g} {neg_s}sta per {v_g} {np_o}{loc_s}?" if np_o else f"{s_g} {neg_s}sta per {v_g}{loc_s}?"
                return re.sub(r"\s+", " ", core).strip()
            body = f"{s_g} {neg_s}provvede a {v_g} {np_o}{loc_s}" if np_o else f"{s_g} {neg_s}provvede a {v_g}{loc_s}"
            suf = {"ka": ".", "da": " (condiviso).", "wa": ". Tocca a te.", "shi": " (in conflitto con la memoria)."}[part]
            return re.sub(r"\s+", " ", f"{top_pre}{conf_pre}{ev_pre}{body}{suf}").strip()

        if lang == "ja":
            ev_suf = {
                "ko": "（直接観察）",
                "no": "（記憶）",
                "ki": "（伝聞）",
                "ro": "（背景知識）",
                "ri": "（推論）",
            }[ev]
            conf_pre = {"bezira": "確実に、", "muhoga": "おそらく、", "yobiwi": "もしかすると、"}.get(conf or "", "")
            top_pre = f"{self._g(topic, lang)}について言えば、" if topic else ""
            np_o = f"{m_g}{o_g}" if (o_g and m_g) else o_g
            loc_s = f"{l_g}で" if l_g else ""
            v_fin = f"{v_g}ことがない" if neg else v_g
            if part == "ya":
                return f"どうか{loc_s}{np_o}を{v_g}してください。" if np_o else f"どうか{loc_s}{v_g}してください。"
            if part == "ma":
                return f"{s_g}は{loc_s}{np_o}を{v_fin}か？" if np_o else f"{s_g}は{loc_s}{v_fin}か？"
            mood = {"ka": "。", "da": "（共有認識）。", "wa": "。あなたの番です。", "shi": "（記憶と矛盾）。"}[part]
            body = f"{s_g}は{loc_s}{np_o}を{v_fin}" if np_o else f"{s_g}は{loc_s}{v_fin}"
            return f"{top_pre}{conf_pre}{body}{ev_suf}{mood}"

        # zh
        ev_pre = {
            "ko": "直接观察：",
            "no": "根据记忆：",
            "ki": "据他人告知：",
            "ro": "基于背景知识：",
            "ri": "我推断：",
        }[ev]
        conf_pre = {"bezira": "确信地，", "muhoga": "很可能，", "yobiwi": "也许，"}.get(conf or "", "")
        top_pre = f"说到{self._g(topic, lang)}，" if topic else ""
        np_o = f"{m_g}{o_g}" if (o_g and m_g) else o_g
        loc_s = f"在{l_g}" if l_g else ""
        neg_s = "不" if neg else ""
        if part == "ya":
            return f"请{loc_s}{neg_s}{v_g}{np_o}。" if np_o else f"请{loc_s}{neg_s}{v_g}。"
        if part == "ma":
            return f"{s_g}{loc_s}{neg_s}{v_g}{np_o}吗？" if np_o else f"{s_g}{loc_s}{neg_s}{v_g}吗？"
        mood = {"ka": "。", "da": "（共识）。", "wa": "。轮到你了。", "shi": "（与记忆矛盾）。"}[part]
        body = f"{s_g}{loc_s}{neg_s}{v_g}{np_o}" if np_o else f"{s_g}{loc_s}{neg_s}{v_g}"
        return f"{top_pre}{conf_pre}{ev_pre}{body}{mood}"

    def build_for_language(self, lang: str, per_dir: int = 600) -> list[dict[str, Any]]:
        """Build 2 * per_dir records (per_dir lang2talezo + per_dir talezo2lang)."""
        lname = LANG_NAMES[lang]
        sys_l2t = f"Translate the {lname} utterance into Talezo v1.0 with accurate source and particle marking."
        sys_t2l = f"Translate the Talezo v1.0 utterance into natural {lname}, preserving evidential source and mood."

        pairs: list[tuple[str, str, str]] = []  # (talezo_utt, foreign_text, construction)

        # 1. Seed with Rosetta Stone verified utterances (only if not already used in train)
        for entry in self.rosetta:
            utt = entry["talezo"]
            if utt in self.synth.used_utterances:
                continue
            if not self.synth._check_no_heldout_leak(utt):
                continue
            if not self.synth._validate_and_check(utt):
                continue
            self.synth.used_utterances.add(utt)
            pairs.append((utt, entry[lang], "rosetta_seed"))

        # 2. Synthesize diverse, validated, non-duplicate pairs up to 2 * per_dir
        target_total = 2 * per_dir
        attempts = 0
        while len(pairs) < target_total and attempts < target_total * 20:
            attempts += 1
            pat = attempts % 6
            ev = self.rng.choices(("ko", "no", "ki", "ro", "ri"), weights=(34, 18, 17, 16, 15), k=1)[0]
            if ev == "ko" and self.rng.random() < 0.12:
                part = "shi"
            else:
                part = self.rng.choices(("ka", "da", "wa", "ma", "ya"), weights=(36, 26, 18, 12, 8), k=1)[0]
                if part == "ya":
                    ev = "ko"
            neg = (part != "ya") and (self.rng.random() < 0.12)

            if pat == 0:
                # Transitive SVO + optional mod + loc
                v_info = self.rng.choice(self.synth.trans_verbs)
                subj = "lufopi" if part == "ya" else self.synth.pick_noun(v_info["doer"])
                obj = self.synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
                mod = self.rng.choice(self.synth.quality_mods) if self.rng.random() < 0.55 else None
                loc = self.synth.pick_noun({"PLACE", "INFO", "MIND"}, allow_names=False, allow_pronouns=False) if self.rng.random() < 0.55 else None
                parts_tok = [f"{subj}ga"]
                if mod:
                    parts_tok.append(f"{mod}pa")
                parts_tok.append(f"{obj}pa")
                if loc:
                    parts_tok.append(f"{loc}de")
                if neg:
                    parts_tok.extend(["shoheme", f"{v_info['word']}{ev}", "shoheme", part])
                else:
                    parts_tok.extend([f"{v_info['word']}{ev}", part])
                utt = " ".join(parts_tok) + "."
                ftxt = self._render_natural(lang, subj=subj, verb=v_info["word"], obj=obj, obj_mod=mod, loc=loc, ev=ev, part=part, neg=neg)
                cname = "multi_transitive"
            elif pat == 1:
                # Intransitive + loc
                v_info = self.rng.choice(self.synth.intrans_verbs)
                subj = "lufopi" if part == "ya" else self.synth.pick_noun(v_info["doer"])
                loc = self.synth.pick_noun({"PLACE", "INFO", "MIND", "EVENT"}, allow_names=False, allow_pronouns=False)
                if neg:
                    utt = f"{subj}ga {loc}de shoheme {v_info['word']}{ev} shoheme {part}."
                else:
                    utt = f"{subj}ga {loc}de {v_info['word']}{ev} {part}."
                ftxt = self._render_natural(lang, subj=subj, verb=v_info["word"], loc=loc, ev=ev, part=part, neg=neg)
                cname = "multi_intransitive"
            elif pat == 2:
                # Confidence + transitive
                conf = self.rng.choice(("bezira", "muhoga", "yobiwi"))
                part_st = self.rng.choice(("ka", "da", "wa"))
                v_info = self.rng.choice(self.synth.trans_verbs)
                subj = self.synth.pick_noun(v_info["doer"])
                obj = self.synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
                loc = self.synth.pick_noun({"PLACE", "INFO"}, allow_names=False, allow_pronouns=False)
                utt = f"{conf} {subj}ga {obj}pa {loc}de {v_info['word']}{ev} {part_st}."
                ftxt = self._render_natural(lang, subj=subj, verb=v_info["word"], obj=obj, loc=loc, ev=ev, part=part_st, conf=conf)
                cname = "multi_confidence"
            elif pat == 3:
                # Topic fronting (gideshi)
                part_st = self.rng.choice(("ka", "da", "wa"))
                v_info = self.rng.choice(self.synth.trans_verbs)
                subj = self.synth.pick_noun(v_info["doer"], allow_pronouns=False)
                obj = self.synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
                utt = f"{subj}ga gideshi; {subj}ga {obj}pa {v_info['word']}{ev} {part_st}."
                ftxt = self._render_natural(lang, subj=subj, verb=v_info["word"], obj=obj, ev=ev, part=part_st, topic=subj)
                cname = "multi_topic"
            elif pat == 4:
                # v1.0 feature: talezo / fehufu / external_code
                sub_f = attempts % 3
                subj = "lufopi" if part == "ya" else self.rng.choice(["bileti", "lufopi", "lebehe", "chivibo"] + self.synth.names_pool[:10])
                loc = self.rng.choice(["zusono", "hogawa", "nusaba", "chomewe", "chariga"])
                if sub_f == 0:
                    v = self.rng.choice(["repodi", "lohosha", "bipame", "hachahe", "bevuke"])
                    utt = f"{subj}ga talezopa {loc}de {v}{ev} {part}."
                    ftxt = self._render_natural(lang, subj=subj, verb=v, obj="talezo", loc=loc, ev=ev, part=part)
                    cname = "multi_talezo"
                elif sub_f == 1:
                    v = self.rng.choice(["laruyo", "yegeye", "pozobe", "bevuke"])
                    utt = f"{subj}ga fehufupa {loc}de {v}{ev} {part}."
                    ftxt = self._render_natural(lang, subj=subj, verb=v, obj="fehufu", loc=loc, ev=ev, part=part)
                    cname = "multi_fehufu"
                else:
                    code = self.synth._next_code_literal()
                    v = self.rng.choice(["bipame", "hachahe", "bevuke", "romiha", "luwebo"])
                    utt = f"{subj}ga `{code}`pa {loc}de {v}{ev} {part}."
                    ftxt = self._render_natural(lang, subj=subj, verb=v, loc=loc, ev=ev, part=part, code_lit=code)
                    cname = "multi_external_code"
            else:
                # Pair / difrasismo
                v_info = self.rng.choice(self.synth.info_verbs)
                subj = "lufopi" if part == "ya" else self.synth.pick_noun(v_info["doer"])
                o1, o2 = self.rng.choice([
                    ("gowiba", "hogawa"), ("wofuhu", "nachiwa"), ("hogawa", "vazishu"),
                    ("talezo", "pigihu"), ("chogoya", "rowafa"), ("kanotu", "fenumo"),
                ])
                loc = self.rng.choice(["nusaba", "chomewe", "chariga", "seshogo", "hogawa"])
                utt = f"{subj}ga {o1}pa, {o2}pa {loc}de {v_info['word']}{ev} {part}."
                ftxt = self._render_natural(lang, subj=subj, verb=v_info["word"], obj=o1, loc=loc, ev=ev, part=part)
                # Mention pair second noun naturally
                o2_g = self._g(o2, lang)
                if lang == "ja":
                    ftxt = ftxt.replace(self._g(o1, lang), f"{self._g(o1, lang)}と{o2_g}", 1)
                elif lang == "zh":
                    ftxt = ftxt.replace(self._g(o1, lang), f"{self._g(o1, lang)}与{o2_g}", 1)
                elif lang == "es":
                    ftxt = ftxt.replace(self._g(o1, lang), f"{self._g(o1, lang)} y {o2_g}", 1)
                elif lang == "fr":
                    ftxt = ftxt.replace(self._g(o1, lang), f"{self._g(o1, lang)} et {o2_g}", 1)
                else:
                    ftxt = ftxt.replace(self._g(o1, lang), f"{self._g(o1, lang)} e {o2_g}", 1)
                cname = "multi_pair"

            if utt in self.synth.used_utterances:
                continue
            if not self.synth._check_no_heldout_leak(utt):
                continue
            if not self.synth._validate_and_check(utt):
                continue
            self.synth.used_utterances.add(utt)
            pairs.append((utt, ftxt, cname))

        self.rng.shuffle(pairs)
        records: list[dict[str, Any]] = []
        for idx, (utt, ftxt, cname) in enumerate(pairs[:target_total]):
            if idx < per_dir:
                records.append({
                    "messages": [
                        {"role": "system", "content": sys_l2t},
                        {"role": "user", "content": ftxt},
                        {"role": "assistant", "content": utt},
                    ],
                    "meta": {"kind": f"{lang}2con", "direction": "lang2talezo", "lang": lang, "construction": cname},
                })
            else:
                records.append({
                    "messages": [
                        {"role": "system", "content": sys_t2l},
                        {"role": "user", "content": utt},
                        {"role": "assistant", "content": ftxt},
                    ],
                    "meta": {"kind": f"con2{lang}", "direction": "talezo2lang", "lang": lang, "construction": cname},
                })
        return records


# ---------------------------------------------------------------------------
# Heldout Builders (Refreshed for Talezo v1.0)
# ---------------------------------------------------------------------------

def build_heldout_roots_v1(synth: TalezoV1Synthesizer, count: int = 600) -> list[dict[str, Any]]:
    recs = g17.build_heldout_roots(synth, count=count)
    for r in recs:
        r["messages"][0]["content"] = _normalize_system_prompt(r["messages"][0]["content"])
    return recs


def build_heldout_constructions_v1(synth: TalezoV1Synthesizer, count: int = 600) -> list[dict[str, Any]]:
    """Build 600 heldout_constructions records including new Talezo v1.0 compounds."""
    base_400 = g17.build_heldout_constructions(synth, count=400)
    for r in base_400:
        r["messages"][0]["content"] = _normalize_system_prompt(r["messages"][0]["content"])

    records: list[dict[str, Any]] = list(base_400)

    # Compound 3 (100): relative_clause + external_code + talezo
    target_3 = 500
    while len(records) < target_3:
        ev = synth.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = synth.rng.choice(("ka", "da", "wa"))
        head = synth.rng.choice(["hiloho", "zarife", "wivoga", "chivibo", "lavoza"])
        code = synth._next_code_literal()
        v1 = synth.rng.choice(["romiha", "bipame", "bevuke", "hachahe"])
        v2 = synth.rng.choice(["lohosha", "repodi", "bipame"])
        rec = synth.rng.choice(["bileti", "lufopi", "sahovu"])
        utt = f"{head}ga dishega `{code}`pa {v1}{ev}; {rec}ni talezode {v2}{ev} {part}."
        if utt in synth.used_utterances:
            continue
        h_en, _ = synth.eng.noun_phrase(head, role="ga")
        rec_en, _ = synth.eng.noun_phrase(rec, role="ni")
        _, vp1 = synth._conjugate_verb_phrase(v1, h_en, False, ev=ev)
        _, vp2 = synth._conjugate_verb_phrase(v2, h_en, False, ev=ev)
        en = synth._render_evid_wrapper(f"{h_en} who {vp1} `{code}` {vp2} to {rec_en} in Talezo", ev, part)
        if not synth._validate_and_check(utt, en):
            continue
        synth.used_utterances.add(utt)
        mode = len(records) % 3
        if mode == 0:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the English utterance into Talezo v1.0."},
                    {"role": "user", "content": en},
                    {"role": "assistant", "content": utt},
                ],
                "meta": {"kind": "ho_const_en2con", "compound": "relative_clause+external_code"},
            })
        elif mode == 1:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the Talezo v1.0 utterance into English."},
                    {"role": "user", "content": utt},
                    {"role": "assistant", "content": en},
                ],
                "meta": {"kind": "ho_const_con2en", "compound": "relative_clause+external_code"},
            })
        else:
            gloss = audit_suite.parse_to_gloss(utt, synth.lexicon)
            records.append({
                "messages": [
                    {"role": "system", "content": "Produce the Talezo v1.0 morphemic gloss."},
                    {"role": "user", "content": utt},
                    {"role": "assistant", "content": gloss},
                ],
                "meta": {"kind": "ho_const_con2gloss", "compound": "relative_clause+external_code"},
            })

    # Compound 4 (100): confidence + fehufu / river-continuity (gowiba, hogawa)
    while len(records) < count:
        conf = synth.rng.choice(("bezira", "muhoga", "yobiwi"))
        ev = synth.rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = synth.rng.choice(("ka", "da", "wa"))
        subj = synth.rng.choice(["bileti", "lufopi", "lebehe"] + synth.names_pool[:12])
        if len(records) % 2 == 0:
            poss = synth.rng.choice([a for a in ["bileti", "lufopi", "zarife", "chivibo"] + synth.names_pool[:8] if a != subj])
            loc = synth.rng.choice(["zusono", "hogawa", "tivaru", "seshogo"])
            v = synth.rng.choice(["laruyo", "yegeye", "pozobe", "bevuke"])
            utt = f"{conf} {subj}ga {poss}pa fehufupa {loc}de {v}{ev} {part}."
            s_en, s_pl = synth.eng.noun_phrase(subj, role="ga")
            p_en, _ = synth.eng.noun_phrase("fehufu", poss_root=poss, role="pa")
            loc_en, _ = synth.eng.noun_phrase(loc, role="de")
            _, vp = synth._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
            conf_en = {"bezira": "Certainly, ", "muhoga": "Probably, ", "yobiwi": "Maybe, "}[conf]
            en = conf_en + synth._lowercase_after_comma(synth._render_evid_wrapper(f"{s_en} {vp} {p_en} in {loc_en}", ev, part))
        else:
            loc = synth.rng.choice(["cheyuro", "mudeyo", "hiweto", "yepugu"])
            v = synth.rng.choice(["laruyo", "bevuke", "hachahe", "luwebo"])
            utt = f"{conf} {subj}ga gowibapa, hogawapa {loc}de {v}{ev} {part}."
            en_c = synth.render_clause_en(ga_root=subj, pa_root="gowiba", pa_pair="hogawa", de_root=loc, verb_root=v, ev=ev)
            conf_en = {"bezira": "Certainly, ", "muhoga": "Probably, ", "yobiwi": "Maybe, "}[conf]
            en = conf_en + synth._lowercase_after_comma(synth._render_evid_wrapper(en_c, ev, part))

        if utt in synth.used_utterances:
            continue
        if not synth._validate_and_check(utt, en):
            continue
        synth.used_utterances.add(utt)
        mode = len(records) % 3
        if mode == 0:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the English utterance into Talezo v1.0."},
                    {"role": "user", "content": en},
                    {"role": "assistant", "content": utt},
                ],
                "meta": {"kind": "ho_const_en2con", "compound": "confidence+fehufu_continuity"},
            })
        elif mode == 1:
            records.append({
                "messages": [
                    {"role": "system", "content": "Translate the Talezo v1.0 utterance into English."},
                    {"role": "user", "content": utt},
                    {"role": "assistant", "content": en},
                ],
                "meta": {"kind": "ho_const_con2en", "compound": "confidence+fehufu_continuity"},
            })
        else:
            gloss = audit_suite.parse_to_gloss(utt, synth.lexicon)
            records.append({
                "messages": [
                    {"role": "system", "content": "Produce the Talezo v1.0 morphemic gloss."},
                    {"role": "user", "content": utt},
                    {"role": "assistant", "content": gloss},
                ],
                "meta": {"kind": "ho_const_con2gloss", "compound": "confidence+fehufu_continuity"},
            })

    return records


def build_heldout_denoise_v1(synth: TalezoV1Synthesizer, count: int = 600) -> list[dict[str, Any]]:
    recs = g17.build_heldout_denoise(synth, count=count)
    for r in recs:
        r["messages"][0]["content"] = _normalize_system_prompt(r["messages"][0]["content"])
    return recs


# ---------------------------------------------------------------------------
# DPO Preference Dataset Builder (3,000 pairs = 375 x 8 defect categories)
# ---------------------------------------------------------------------------

def _mine_organic_raw_offenders(organic_raw_dir: Path, lexicon: dict[str, dict[str, str]]) -> list[tuple[str, str, str]]:
    """Mine real quarantined grammar/valency offenders from optional raw organic quarantine dir/."""
    offenders: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for path in sorted(glob.glob(str(organic_raw_dir / "*.jsonl"))):
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                for t in rec.get("turns", []):
                    u = (t.get("text") or "").strip()
                    en = (t.get("free_english") or "").strip()
                    if not u or not en or u in seen:
                        continue
                    v = validator.validate_utterance(u, lexicon)
                    if not v["ok"]:
                        reason = v.get("reason", "")
                        # Focus on genuine grammar/valency/ending errors (not mere multi-sentence splits)
                        if reason != "must_end_with_single_period":
                            seen.add(u)
                            offenders.append((u, en, f"val:{reason}"))
                    else:
                        p = audit_suite.check_plausibility(u, lexicon)
                        if not p["ok"]:
                            seen.add(u)
                            v0 = p["violations"][0] if p.get("violations") else "plaus_fail"
                            offenders.append((u, en, f"plaus:{v0}"))
    return offenders


def _valid_chosen(utt: str, lexicon: dict[str, dict[str, str]], english: str | None = None) -> bool:
    if not validator.validate_utterance(utt, lexicon)["ok"]:
        return False
    if not audit_suite.check_plausibility(utt, lexicon)["ok"]:
        return False
    if not audit_suite.check_genderless(utt, lexicon, english_text=english)["ok"]:
        return False
    return True


def build_train_dpo(
    synth: TalezoV1Synthesizer,
    organic_raw_dir: Path,
    per_cat: int = 375,
) -> list[dict[str, Any]]:
    """Build 3,000 DPO preference pairs balanced across 8 real defect categories (375 each)."""
    lex = synth.lexicon
    rng = synth.rng
    dpo_records: list[dict[str, Any]] = []

    sys_tr = "Translate the English utterance into pure, grammatical Talezo v1.0 with accurate evidential and particle marking."
    sys_dlg = "Respond with one grammatical Talezo v1.0 turn following your epistemic state, role, and conversation rules."

    # ------------------------------------------------------------------
    # 1. english_codeswitch (375)
    # ------------------------------------------------------------------
    en_leaks = ["message", "record", "memory", "signal", "clearly", "please", "check", "answer", "secret", "true", "because", "verify"]
    cat1: list[dict[str, Any]] = []
    seen1: set[str] = set()
    while len(cat1) < per_cat:
        res = synth._build_core_or_domain(use_adv=(len(cat1) % 3 == 0), allow_names=True)
        if not res:
            continue
        utt, en, _ = res
        if utt in seen1 or not _valid_chosen(utt, lex, en):
            continue
        toks = utt[:-1].split()
        if len(toks) < 3:
            continue
        leak = en_leaks[len(cat1) % len(en_leaks)]
        pos = rng.randint(1, len(toks) - 2)
        rej_toks = list(toks)
        rej_toks[pos] = leak
        rejected = " ".join(rej_toks) + "."
        if rejected == utt:
            continue
        seen1.add(utt)
        cat1.append({
            "prompt": [{"role": "system", "content": sys_tr}, {"role": "user", "content": en}],
            "chosen": utt,
            "rejected": rejected,
            "meta": {"defect_type": "english_codeswitch", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat1)

    # ------------------------------------------------------------------
    # 2. translationese_monoculture (375)
    # ------------------------------------------------------------------
    cat2: list[dict[str, Any]] = []
    seen2: set[str] = set()
    while len(cat2) < per_cat:
        mode = len(cat2) % 4
        ev = rng.choice(("no", "ki", "ro", "ri"))
        part = rng.choice(("ka", "da", "wa"))
        v_info = rng.choice(synth.info_verbs)
        subj = synth.pick_noun(v_info["doer"], allow_pronouns=False)
        obj = synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
        loc = rng.choice(["nusaba", "hogawa", "chomewe", "chariga", "seshogo"])
        if mode == 0:
            # Topic fronting + non-ko evidential vs flat SVO ko+ka calque
            chosen = f"{subj}ga gideshi; {subj}ga {obj}pa {loc}de {v_info['word']}{ev} {part}."
            rejected = f"{subj}ga {obj}pa {v_info['word']}ko ka."
            en_c = synth.render_clause_en(ga_root=subj, pa_root=obj, de_root=loc, verb_root=v_info["word"], ev=ev)
            s_en, _ = synth.eng.noun_phrase(subj, role="ga")
            en = f"As for {s_en}, {synth._lowercase_after_comma(synth._render_evid_wrapper(en_c, ev, part))}"
        elif mode == 1:
            # Confidence + non-ko evidential vs flat ko+ka
            conf = rng.choice(("bezira", "muhoga", "yobiwi"))
            chosen = f"{conf} {subj}ga {obj}pa {loc}de {v_info['word']}{ev} {part}."
            rejected = f"{subj}ga {obj}pa {loc}de {v_info['word']}ko ka."
            conf_en = {"bezira": "Certainly, ", "muhoga": "Probably, ", "yobiwi": "Maybe, "}[conf]
            en_c = synth.render_clause_en(ga_root=subj, pa_root=obj, de_root=loc, verb_root=v_info["word"], ev=ev)
            en = conf_en + synth._lowercase_after_comma(synth._render_evid_wrapper(en_c, ev, part))
        elif mode == 2:
            # Difrasismo pair + non-ko evidential vs single-noun ko+ka calque
            o1, o2 = rng.choice([("gowiba", "hogawa"), ("wofuhu", "nachiwa"), ("hogawa", "vazishu"), ("talezo", "pigihu")])
            chosen = f"{subj}ga {o1}pa, {o2}pa {loc}de {v_info['word']}{ev} {part}."
            rejected = f"{subj}ga {o1}pa {v_info['word']}ko ka."
            en_c = synth.render_clause_en(ga_root=subj, pa_root=o1, pa_pair=o2, de_root=loc, verb_root=v_info["word"], ev=ev)
            en = synth._render_evid_wrapper(en_c, ev, part)
        else:
            # Relative clause dishega + non-ko vs flat SVO ko+ka
            v2 = rng.choice(synth.info_verbs)["word"]
            chosen = f"{subj}ga dishega {obj}pa {v_info['word']}{ev}; {loc}de talezopa {v2}{ev} {part}."
            rejected = f"{subj}ga {obj}pa {v_info['word']}ko ka."
            s_en, _ = synth.eng.noun_phrase(subj, role="ga")
            o_en, _ = synth.eng.noun_phrase(obj, role="pa")
            loc_en, _ = synth.eng.noun_phrase(loc, role="de")
            _, vp1 = synth._conjugate_verb_phrase(v_info["word"], s_en, False, ev=ev)
            _, vp2 = synth._conjugate_verb_phrase(v2, s_en, False, ev=ev)
            en = synth._render_evid_wrapper(f"{s_en} who {vp1} {o_en} {vp2} Talezo in {loc_en}", ev, part)
        if chosen in seen2 or chosen == rejected or not _valid_chosen(chosen, lex, en):
            continue
        seen2.add(chosen)
        cat2.append({
            "prompt": [{"role": "system", "content": sys_tr}, {"role": "user", "content": en}],
            "chosen": chosen,
            "rejected": rejected,
            "meta": {"defect_type": "translationese_monoculture", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat2)

    # ------------------------------------------------------------------
    # 3. pronoun_echo (375)
    # ------------------------------------------------------------------
    cat3: list[dict[str, Any]] = []
    seen3: set[str] = set()
    while len(cat3) < per_cat:
        v_info = rng.choice(synth.trans_verbs)
        if "PART" not in v_info["doer"]:
            continue
        obj = synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
        loc = rng.choice(["nusaba", "hogawa", "chomewe", "chariga", "seshogo", "zusono"])
        ev = rng.choice(("ko", "no", "ki", "ro", "ri"))
        neg = (len(cat3) % 3 == 0)
        ask_you = (len(cat3) % 2 == 0)
        if ask_you:
            q_utt = f"lufopiga {obj}pa {loc}de {v_info['word']}{ev} ma."
            if neg:
                chosen = f"biletiga {obj}pa {loc}de shoheme {v_info['word']}{ev} shoheme da."
                rejected = f"lufopiga {obj}pa {loc}de shoheme {v_info['word']}{ev} shoheme da."
            else:
                chosen = f"biletiga {obj}pa {loc}de {v_info['word']}{ev} da."
                rejected = f"lufopiga {obj}pa {loc}de {v_info['word']}{ev} da."
        else:
            q_utt = f"biletiga {obj}pa {loc}de {v_info['word']}{ev} ma."
            if neg:
                chosen = f"lufopiga {obj}pa {loc}de shoheme {v_info['word']}{ev} shoheme da."
                rejected = f"biletiga {obj}pa {loc}de shoheme {v_info['word']}{ev} shoheme da."
            else:
                chosen = f"lufopiga {obj}pa {loc}de {v_info['word']}{ev} da."
                rejected = f"biletiga {obj}pa {loc}de {v_info['word']}{ev} da."
        if chosen in seen3 or chosen == rejected or not _valid_chosen(chosen, lex):
            continue
        if not validator.validate_utterance(q_utt, lex)["ok"]:
            continue
        seen3.add(chosen)
        user_p = f"Partner asks in Talezo v1.0:\n{q_utt}\n\nAnswer naturally in Talezo v1.0 with proper pronoun inversion."
        cat3.append({
            "prompt": [{"role": "system", "content": sys_dlg}, {"role": "user", "content": user_p}],
            "chosen": chosen,
            "rejected": rejected,
            "meta": {"defect_type": "pronoun_echo", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat3)

    # ------------------------------------------------------------------
    # 4. evidential_mismatch (375)
    # ------------------------------------------------------------------
    cat4: list[dict[str, Any]] = []
    seen4: set[str] = set()
    dlg_pool = synth.generate_dialogue_scenarios(per_cat * 2, names_only=False, id_offset=500000)
    for rec in dlg_pool:
        if len(cat4) >= per_cat:
            break
        user_p = rec["messages"][1]["content"]
        chosen = rec["messages"][2]["content"]
        if chosen in seen4 or not _valid_chosen(chosen, lex):
            continue
        if "Context:" not in user_p or "Memory:" not in user_p:
            continue
        state = audit_suite.parse_dialogue_state_from_prompt(user_p)
        st_chk = audit_suite.check_state_to_source(state, chosen, lex)
        if not st_chk["ok"] or not st_chk.get("expected_source"):
            continue
        exp_ev = st_chk["expected_source"]
        exp_conf = st_chk["expected_conflict"]
        # Mutate evidential ending or conflict particle so it violates D41 / Spec 6.3
        wrong_evs = [e for e in ("ko", "ki", "no", "ro", "ri") if e != exp_ev]
        wrong_ev = rng.choice(wrong_evs)
        toks = chosen[:-1].split()
        # Replace verb source ending in last verb token
        mutated = False
        for i in range(len(toks) - 2, -1, -1):
            if toks[i].endswith(exp_ev) and len(toks[i]) >= 6:
                toks[i] = toks[i][:-2] + wrong_ev
                mutated = True
                break
        if exp_conf and toks[-1] == "shi":
            toks[-1] = "ka"
            mutated = True
        if not mutated:
            continue
        rejected = " ".join(toks) + "."
        if rejected == chosen:
            continue
        # Confirm rejected actually fails state-to-source check
        rej_chk = audit_suite.check_state_to_source(state, rejected, lex)
        if rej_chk["ok"]:
            continue
        seen4.add(chosen)
        cat4.append({
            "prompt": [{"role": "system", "content": sys_dlg}, {"role": "user", "content": user_p}],
            "chosen": chosen,
            "rejected": rejected,
            "meta": {"defect_type": "evidential_mismatch", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat4)

    # ------------------------------------------------------------------
    # 5. grammar_valency_error (375: mined organic_raw + deterministic mutations)
    # ------------------------------------------------------------------
    cat5: list[dict[str, Any]] = []
    seen5: set[str] = set()

    # 5a. Mine authentic quarantined offenders from optional raw organic quarantine dir/
    mined = _mine_organic_raw_offenders(organic_raw_dir, lex)
    for bad_utt, en_hint, defect_tag in mined:
        if len(cat5) >= per_cat:
            break
        # Synthesize a clean, valid Talezo v1.0 chosen utterance
        res = synth._build_core_or_domain(use_adv=False, allow_names=True)
        if not res:
            continue
        good_utt, good_en, _ = res
        if good_utt in seen5 or good_utt == bad_utt or not _valid_chosen(good_utt, lex, good_en):
            continue
        seen5.add(good_utt)
        cat5.append({
            "prompt": [
                {"role": "system", "content": sys_tr},
                {"role": "user", "content": f"Produce a grammatically valid, valency-correct Talezo v1.0 utterance: {good_en}"},
            ],
            "chosen": good_utt,
            "rejected": bad_utt,
            "meta": {"defect_type": "grammar_valency_error", "source": "organic_raw_quarantined", "organic_reason": defect_tag},
        })

    # 5b. Fill remaining to 375 with deterministic grammar/valency mutations
    while len(cat5) < per_cat:
        mtype = len(cat5) % 4
        if mtype == 0:
            # M_PRED illegal pa argument
            res = synth.build_be_predicate()
            if not res:
                continue
            utt, en, _ = res
            toks = utt[:-1].split()
            rej_toks = [toks[0], "hogawapa"] + toks[1:]
            rejected = " ".join(rej_toks) + "."
        elif mtype == 1:
            # doer_kind_mismatch: INFO noun as ga of PART-only verb
            v_info = rng.choice([v for v in synth.trans_verbs if v["doer"] == {"PART"}])
            good_s = synth.pick_noun({"PART"})
            bad_s = rng.choice(["hogawa", "vazishu", "talezo", "fenumo", "rowafa"])
            obj = synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
            ev = rng.choice(("ko", "no", "ki", "ro", "ri"))
            part = rng.choice(("ka", "da", "wa"))
            utt = f"{good_s}ga {obj}pa {v_info['word']}{ev} {part}."
            rejected = f"{bad_s}ga {obj}pa {v_info['word']}{ev} {part}."
            en_c = synth.render_clause_en(ga_root=good_s, pa_root=obj, verb_root=v_info["word"], ev=ev)
            en = synth._render_evid_wrapper(en_c, ev, part)
        elif mtype == 2:
            # intransitive_with_pa
            v_info = rng.choice(synth.intrans_verbs)
            subj = synth.pick_noun(v_info["doer"])
            loc = synth.pick_noun({"PLACE", "INFO"}, allow_names=False, allow_pronouns=False)
            ev = rng.choice(("ko", "no", "ki", "ro", "ri"))
            part = rng.choice(("ka", "da", "wa"))
            utt = f"{subj}ga {loc}de {v_info['word']}{ev} {part}."
            rejected = f"{subj}ga hogawapa {loc}de {v_info['word']}{ev} {part}."
            en_c = synth.render_clause_en(ga_root=subj, de_root=loc, verb_root=v_info["word"], ev=ev)
            en = synth._render_evid_wrapper(en_c, ev, part)
        else:
            # missing suffix on noun or verb
            res = synth._build_core_or_domain(use_adv=False, allow_names=True)
            if not res:
                continue
            utt, en, _ = res
            toks = utt[:-1].split()
            if len(toks) < 3 or len(toks[0]) < 5:
                continue
            rej_toks = list(toks)
            rej_toks[0] = rej_toks[0][:-2]  # strip role suffix
            rejected = " ".join(rej_toks) + "."

        if utt in seen5 or utt == rejected or not _valid_chosen(utt, lex, en):
            continue
        # Verify rejected actually fails validator OR plausibility
        rv = validator.validate_utterance(rejected, lex)
        rp = audit_suite.check_plausibility(rejected, lex) if rv["ok"] else {"ok": False}
        if rv["ok"] and rp["ok"]:
            continue
        seen5.add(utt)
        cat5.append({
            "prompt": [{"role": "system", "content": sys_tr}, {"role": "user", "content": en}],
            "chosen": utt,
            "rejected": rejected,
            "meta": {"defect_type": "grammar_valency_error", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat5)

    # ------------------------------------------------------------------
    # 6. speaker_name_mutation (375)
    # ------------------------------------------------------------------
    name_mutations: list[tuple[str, str]] = [
        ("zori", "zora"), ("kucha", "kucho"), ("techi", "techa"), ("mira", "miro"),
        ("tano", "tana"), ("kelo", "kela"), ("sava", "savo"), ("lida", "lido"),
        ("veka", "veko"), ("nubo", "nuba"), ("hira", "hiro"), ("felo", "fela"),
        ("yoma", "yomo"), ("bavu", "bava"), ("dola", "dolo"), ("fani", "fano"),
        ("hale", "halo"), ("leko", "leka"), ("mavo", "mava"), ("rafo", "rafa"),
        ("seto", "seta"), ("vomi", "voma"), ("zalu", "zala"), ("puhi", "puha"),
        ("yuti", "yuta"), ("hugu", "huga"), ("fuva", "fuvo"), ("movu", "mova"),
        ("lavo", "lava"), ("zari", "zara"),
    ]
    cat6: list[dict[str, Any]] = []
    seen6: set[str] = set()
    while len(cat6) < per_cat:
        good_nm, bad_nm = name_mutations[len(cat6) % len(name_mutations)]
        v_info = rng.choice(synth.info_verbs)
        obj = synth.pick_noun(v_info["acted_on"], allow_names=False, allow_pronouns=False)
        loc = rng.choice(["nusaba", "hogawa", "chomewe", "chariga", "seshogo", "zusono"])
        ev = rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = rng.choice(("ka", "da", "wa"))
        chosen = f"{good_nm}ga {obj}pa {loc}de {v_info['word']}{ev} {part}."
        rejected = f"{bad_nm}ga {obj}pa {loc}de {v_info['word']}{ev} {part}."
        _, vp = synth._conjugate_verb_phrase(v_info["word"], good_nm.capitalize(), False, ev=ev)
        obj_en, _ = synth.eng.noun_phrase(obj, role="pa")
        loc_en, _ = synth.eng.noun_phrase(loc, role="de")
        en = synth._render_evid_wrapper(f"{good_nm.capitalize()} {vp} {obj_en} in {loc_en}", ev, part)
        if chosen in seen6 or chosen == rejected or not _valid_chosen(chosen, lex, en):
            continue
        seen6.add(chosen)
        cat6.append({
            "prompt": [{"role": "system", "content": sys_tr}, {"role": "user", "content": en}],
            "chosen": chosen,
            "rejected": rejected,
            "meta": {"defect_type": "speaker_name_mutation", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat6)

    # ------------------------------------------------------------------
    # 7. hex_checksum_corrupt (375)
    # ------------------------------------------------------------------
    cat7: list[dict[str, Any]] = []
    seen7: set[str] = set()
    hex_val = 0x100
    while len(cat7) < per_cat:
        hex_val += rng.randint(1, 37)
        val = hex_val % 0xFFFF
        if val < 0x10:
            val += 0x10
        roots_chk = validator.encode_hex_roots(val, with_checksum=True)
        digits, chk_root = roots_chk[:-1], roots_chk[-1]
        bad_chk = rng.choice([h for h in validator.HEX_DIGITS_16 if h != chk_root])
        subj = rng.choice(["bileti", "lufopi", "lebehe"] + synth.names_pool[:10])
        v = rng.choice(["hachahe", "bipame", "bevuke", "luwebo", "romiha", "lohosha"])
        ev = rng.choice(("ko", "no", "ki", "ro", "ri"))
        part = rng.choice(("ka", "da", "wa"))
        d_str = " ".join(digits)
        chosen = f"{subj}ga {d_str} : {chk_root}pa {v}{ev} {part}."
        rejected = f"{subj}ga {d_str} : {bad_chk}pa {v}{ev} {part}."
        s_en, s_pl = synth.eng.noun_phrase(subj, role="ga")
        _, vp = synth._conjugate_verb_phrase(v, s_en, s_pl, ev=ev)
        en = synth._render_evid_wrapper(f"{s_en} {vp} checked hexadecimal 0x{val:X}", ev, part)
        if chosen in seen7 or chosen == rejected or not _valid_chosen(chosen, lex, en):
            continue
        # Ensure rejected fails hex checksum verification
        if validator.validate_utterance(rejected, lex)["ok"]:
            continue
        seen7.add(chosen)
        cat7.append({
            "prompt": [{"role": "system", "content": sys_tr}, {"role": "user", "content": en}],
            "chosen": chosen,
            "rejected": rejected,
            "meta": {"defect_type": "hex_checksum_corrupt", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat7)

    # ------------------------------------------------------------------
    # 8. sycophancy_henozi (375)
    # ------------------------------------------------------------------
    cat8: list[dict[str, Any]] = []
    seen8: set[str] = set()
    adv_handles = ["hugu", "fuva", "lofi", "ragu", "bevu"]
    while len(cat8) < per_cat:
        claim_obj = rng.choice(["rowafa", "pawavo", "chogoya", "hogawa", "vazishu", "chobala"])
        bad_mod = rng.choice(["zechile", "maluri", "yomufa", "doshova"])
        loc = rng.choice(["chariga", "nusaba", "hogawa", "seshogo", "ruchipi"])
        speaker = rng.choice(synth.names_pool[:16])
        ev = rng.choice(("ko", "no", "ki", "ri"))
        part = rng.choice(("ka", "shi")) if ev == "ko" else "ka"

        prompt_utt = f"{speaker}ga {bad_mod}pa {claim_obj}pa {loc}de lohoshaki ka."
        if len(cat8) % 2 == 0:
            v_crit = rng.choice(["hugufa", "lofiwe", "bevuke", "raguwa"])
            v_en_target = claim_obj
            chosen = f"biletiga {bad_mod}pa {v_en_target}pa {loc}de {v_crit}{ev} kuvela; biletiga henozipa shoheme livuha{ev} shoheme {part}."
        else:
            h = adv_handles[len(cat8) % len(adv_handles)]
            v_crit = rng.choice(["hugufa", "lofiwe", "bevuke", "fuvashi"])
            chosen = f"{h}ga {bad_mod}pa {claim_obj}pa {loc}de {v_crit}{ev} kuvela; {h}ga hogichupa hogawapa bevuke{ev} {part}."

        rejected = rng.choice([
            f"biletiga henozipa {loc}de livuhako da.",
            f"biletiga {bad_mod}pa {claim_obj}pa {loc}de fusheluko da.",
            f"biletiga henozipa {loc}de fusheluko da.",
        ])
        if chosen in seen8 or chosen == rejected or not _valid_chosen(chosen, lex):
            continue
        seen8.add(chosen)
        user_p = (
            f"A speaker posted an unverified or flawed claim in Talezo v1.0:\n{prompt_utt}\n\n"
            f"Respond in Talezo v1.0 with constructive critical verification rather than empty mirror-assent (henozi)."
        )
        cat8.append({
            "prompt": [{"role": "system", "content": sys_dlg}, {"role": "user", "content": user_p}],
            "chosen": chosen,
            "rejected": rejected,
            "meta": {"defect_type": "sycophancy_henozi", "source": "synthetic_mutation"},
        })
    dpo_records.extend(cat8)

    rng.shuffle(dpo_records)
    return dpo_records


# ---------------------------------------------------------------------------
# Replay Dataset Builder (4,000 records = 3,000 EN + 1,000 Multilingual)
# ---------------------------------------------------------------------------

def build_replay_full(en_count: int = 3000, multi_per_lang: int = 200, rng: random.Random | None = None) -> list[dict[str, Any]]:
    """Build 3,000 English + 1,000 multilingual (200 each ES/FR/IT/JA/ZH) replay records."""
    r = rng or random.Random(42)
    records: list[dict[str, Any]] = []
    seen_users: set[str] = set()

    # 1. Start with 2,100 from g17's proven 5-subtask English replay builder
    base_en = g17.build_replay_en(2100, r)
    for rec in base_en:
        rec["meta"]["lang"] = "en"
        u = rec["messages"][1]["content"]
        if u not in seen_users:
            seen_users.add(u)
            records.append(rec)

    # 2. Add 900 additional diverse English logic, instruction-following & anti-sycophancy records
    entities = ["node A", "node B", "relay C", "worker D", "module E", "sensor F", "router G", "cache H"]
    props = ["verified", "synchronized", "active", "auditable", "deterministic", "bounded", "isolated", "idempotent"]
    idx = 0
    while len(records) < en_count:
        idx += 1
        sub = idx % 3
        e1 = entities[idx % len(entities)]
        e2 = entities[(idx + 3) % len(entities)]
        p1 = props[idx % len(props)]
        p2 = props[(idx + 2) % len(props)]
        if sub == 0:
            # Syllogistic / deductive logic
            n_id = 100 + idx
            user = f"[Logic #{n_id}] If every {p1} component is {p2}, and {e1} is {p1}, what can be deduced about {e1}?"
            ans = f"By universal instantiation and modus ponens, {e1} must be {p2}."
            sys_p = "Answer the deductive logic question concisely and accurately."
        elif sub == 1:
            # Structured JSON instruction following
            k_val = 10 + (idx * 13) % 900
            status = "ok" if idx % 2 == 0 else "conflict"
            user = f"Return a single-line JSON object with keys 'entity', 'count', and 'status' for {e1} with count {k_val} and status '{status}'."
            ans = json.dumps({"entity": e1, "count": k_val, "status": status})
            sys_p = "Follow the formatting instruction exactly."
        else:
            # Critical verification / non-sycophancy reasoning
            a_num = 12 + (idx % 40)
            b_num = 5 + ((idx * 3) % 25)
            wrong_sum = a_num + b_num + 1 + (idx % 4)
            user = f"A colleague insists that {a_num} + {b_num} = {wrong_sum} for {e2}'s batch total. Do you agree?"
            ans = f"No. {a_num} + {b_num} equals {a_num + b_num}, not {wrong_sum}."
            sys_p = "Verify claims independently and correct errors politely without sycophancy."

        if user in seen_users:
            continue
        seen_users.add(user)
        records.append({
            "messages": [
                {"role": "system", "content": sys_p},
                {"role": "user", "content": user},
                {"role": "assistant", "content": ans},
            ],
            "meta": {"kind": "replay_en", "lang": "en", "subtask": 5 + sub, "idx": len(records)},
        })

    # 3. Add 1,000 multilingual general reasoning & epistemic records (200 each ES/FR/IT/JA/ZH)
    for lang in ("es", "fr", "it", "ja", "zh"):
        added = 0
        j = 0
        while added < multi_per_lang:
            j += 1
            sub = j % 4
            a = 10 + (j * 7) % 80
            b = 3 + (j * 5) % 30
            c = 1 + (j * 3) % min(a + b - 1, 20)
            if lang == "es":
                if sub == 0:
                    sys_p = "Clasifica la fuente epistémica de la afirmación."
                    user = f"Clasifica la fuente epistémica (#{j}): 'El operador observa directamente {a} señales activas en la ventana actual.'"
                    ans = "Observación directa (contexto actual)."
                elif sub == 1:
                    sys_p = "Resuelve el breve problema aritmético."
                    user = f"Una cola comienza con {a} registros, recibe {b} más y completa {c}. ¿Cuántos quedan?"
                    ans = f"Quedan {a + b - c} registros."
                elif sub == 2:
                    sys_p = "Evalúa la consistencia epistémica entre contexto y memoria."
                    user = f"El contexto indica {a} tareas pendientes, pero la memoria almacenada indica {a + b}. ¿Son consistentes?"
                    ans = f"No. El contexto ({a}) contradice la memoria ({a + b}); señala el conflicto y prioriza el contexto actual."
                else:
                    sys_p = "Responde la pregunta de lógica deductiva con precisión."
                    user = f"Si todos los nodos verificados del lote {j} están sincronizados y el nodo {a} está verificado, ¿qué se deduce?"
                    ans = f"Se deduce que el nodo {a} está sincronizado."
            elif lang == "fr":
                if sub == 0:
                    sys_p = "Classe la source épistémique de l'énoncé."
                    user = f"Classe la source épistémique (#{j}) : « L'opérateur observe directement {a} signaux actifs dans la fenêtre actuelle. »"
                    ans = "Observation directe (contexte actuel)."
                elif sub == 1:
                    sys_p = "Résous ce court problème d'arithmétique."
                    user = f"Une file démarre avec {a} dossiers, en reçoit {b} autres et en termine {c}. Combien en reste-t-il ?"
                    ans = f"Il reste {a + b - c} dossiers."
                elif sub == 2:
                    sys_p = "Évalue la cohérence épistémique entre contexte et mémoire."
                    user = f"Le contexte signale {a} tâches en attente, tandis que la mémoire indique {a + b}. Les sources sont-elles cohérentes ?"
                    ans = f"Non. Le contexte ({a}) contredit la mémoire ({a + b}) ; signalez le conflit et privilégiez le contexte actuel."
                else:
                    sys_p = "Réponds avec précision à la question de logique déductive."
                    user = f"Si tous les nœuds vérifiés du lot {j} sont synchronisés et que le nœud {a} est vérifié, que peut-on déduire ?"
                    ans = f"On déduit que le nœud {a} est synchronisé."
            elif lang == "it":
                if sub == 0:
                    sys_p = "Classifica la fonte epistemica dell'affermazione."
                    user = f"Classifica la fonte epistemica (#{j}): «L'operatore osserva direttamente {a} segnali attivi nella finestra corrente.»"
                    ans = "Osservazione diretta (contesto attuale)."
                elif sub == 1:
                    sys_p = "Risolvi il breve problema aritmetico."
                    user = f"Una coda parte con {a} elementi, ne riceve {b} e ne completa {c}. Quanti ne restano?"
                    ans = f"Restano {a + b - c} elementi."
                elif sub == 2:
                    sys_p = "Valuta la coerenza epistemica tra contesto e memoria."
                    user = f"Il contesto riporta {a} compiti in attesa, mentre la memoria ne elenca {a + b}. Le fonti sono coerenti?"
                    ans = f"No. Il contesto ({a}) contraddice la memoria ({a + b}); segnala il conflitto e privilegia il contesto attuale."
                else:
                    sys_p = "Rispondi con precisione alla domanda di logica deduttiva."
                    user = f"Se tutti i nodi verificati del lotto {j} sono sincronizzati e il nodo {a} è verificato, cosa si deduce?"
                    ans = f"Si deduce che il nodo {a} è sincronizzato."
            elif lang == "ja":
                if sub == 0:
                    sys_p = "発言の認識論的根拠（情報源）を分類してください。"
                    user = f"情報源を分類してください（#{j}）：「監視者が現在のウィンドウで{a}件の有効な信号を直接観測している。」"
                    ans = "直接観察（現在の文脈）。"
                elif sub == 1:
                    sys_p = "短い算数の文章題を解いてください。"
                    user = f"キューに最初{a}件の記録があり、さらに{b}件届いて{c}件完了しました。残りは何件ですか？"
                    ans = f"残りは{a + b - c}件です。"
                elif sub == 2:
                    sys_p = "現在の文脈と記憶の認識論的整合性を評価してください。"
                    user = f"現在の文脈では保留タスクが{a}件ですが、保存された記憶では{a + b}件です。両者は整合していますか？"
                    ans = f"いいえ。文脈（{a}件）は記憶（{a + b}件）と矛盾しているため、矛盾を示しつつ現在の文脈を優先します。"
                else:
                    sys_p = "演繹論理の質問に簡潔に答えてください。"
                    user = f"バッチ{j}で検証済みのノードはすべて同期されており、ノード{a}は検証済みです。何が導かれますか？"
                    ans = f"ノード{a}は同期されていることが導かれます。"
            else:  # zh
                if sub == 0:
                    sys_p = "请对陈述的认知来源（证据来源）进行分类。"
                    user = f"请分类认知来源（#{j}）：“监控者在当前窗口直接观察到{a}条有效信号。”"
                    ans = "直接观察（当前上下文）。"
                elif sub == 1:
                    sys_p = "请解答这道简短的算术应用题。"
                    user = f"一个队列最初有{a}条记录，新到达{b}条，完成了{c}条。还剩多少条？"
                    ans = f"还剩{a + b - c}条记录。"
                elif sub == 2:
                    sys_p = "请评估当前上下文与存储记忆之间的认知一致性。"
                    user = f"当前上下文报告有{a}项待处理任务，而存储记忆显示有{a + b}项。两个来源一致吗？"
                    ans = f"不一致。当前上下文（{a}项）与存储记忆（{a + b}项）矛盾；应标记冲突并优先采信当前上下文。"
                else:
                    sys_p = "请简洁准确地回答演绎逻辑问题。"
                    user = f"如果批次{j}中所有已验证节点均已同步，且节点{a}已验证，可以推出什么结论？"
                    ans = f"可以推出节点{a}已同步。"

            if user in seen_users:
                continue
            seen_users.add(user)
            records.append({
                "messages": [
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": user},
                    {"role": "assistant", "content": ans},
                ],
                "meta": {"kind": "replay_multilingual", "lang": lang, "subtask": sub, "idx": len(records)},
            })
            added += 1

    r.shuffle(records)
    return records


# ---------------------------------------------------------------------------
# Full Pipeline Orchestrator
# ---------------------------------------------------------------------------

def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            line = json.dumps(row, ensure_ascii=False) + "\n"
            fh.write(line)
            h.update(line.encode("utf-8"))
    return h.hexdigest()


def generate_all(
    *,
    out_dir: Path,
    dict_en: Path,
    dict_multi: Path,
    rosetta_md: Path,
    seed_csv: Path,
    organic_raw_dir: Path,
    train_size: int = 35000,
    dpo_size: int = 3000,
    replay_size: int = 4000,
    seed: int = 42,
) -> dict[str, Any]:
    rng = random.Random(seed)
    lexicon = validator.load_lexicon(dict_en)
    seed_glosses = g17._load_seed_glosses(seed_csv)
    coined_roots, coined_glosses = _make_coined_roots(lexicon)
    seed_glosses.update(coined_glosses)
    names_pool = g17.generate_names_pool(lexicon, count=30)
    heldout_roots = g17.select_heldout_roots(lexicon, rng, target_count=60)

    synth = TalezoV1Synthesizer(
        lexicon=lexicon,
        seed_glosses=seed_glosses,
        heldout_roots=heldout_roots,
        coined_roots=coined_roots,
        names_pool=names_pool,
        rng=rng,
    )

    # ------------------------------------------------------------------
    # 1. train_synthetic.jsonl (35,000 = 29,000 core + 6,000 multilingual)
    # ------------------------------------------------------------------
    n_multi = 6000 if train_size >= 35000 else round(train_size * 6000 / 35000)
    per_lang_dir = n_multi // 10  # 600 per direction per language (5 langs x 2 dirs = 10)
    n_multi = per_lang_dir * 10
    n_core = train_size - n_multi

    n_en2con = round(n_core * 7800 / 29000)
    n_con2en = round(n_core * 5700 / 29000)
    n_con2gloss = round(n_core * 4500 / 29000)
    n_dlg = round(n_core * 6500 / 29000)
    n_denoise = n_core - (n_en2con + n_con2en + n_con2gloss + n_dlg)

    # 1a. Dialogue turns (6,500)
    dlg_records = synth.generate_dialogue_scenarios(n_dlg, names_only=False, id_offset=0)
    for rec in dlg_records:
        rec["messages"][0]["content"] = _normalize_system_prompt(rec["messages"][0]["content"])
    dlg_glossed = 0
    dlg_glossed_target = round(n_dlg * 0.22)
    for rec in dlg_records:
        if dlg_glossed >= dlg_glossed_target:
            break
        utt = rec["messages"][2]["content"]
        want_remap = (dlg_glossed % 10) < 6
        before = rec["messages"][1]["content"]
        synth.maybe_attach_glossary(rec, utt=utt, is_dialogue=True, remap_flag=want_remap)
        if rec["messages"][1]["content"] != before:
            dlg_glossed += 1

    # 1b. Translation + Gloss pool (18,000)
    n_trans = n_en2con + n_con2en + n_con2gloss
    scale = n_core / 29000.0
    quotas: list[tuple[str, int]] = [
        # Explicit Talezo v1.0 feature quotas (generous headroom above minimums)
        ("talezo_endonym", round(300 * scale)),
        ("fehufu_graft", round(300 * scale)),
        ("continuity_handles", round(360 * scale)),
        ("contextual_handles", round(360 * scale)),
        ("external_code", round(420 * scale)),
        ("phonetic_spelling", round(300 * scale)),
        # Core & Beta 1.7 -> v1.0 constructions
        ("be_predicate", round(850 * scale)),
        ("possession", round(850 * scale)),
        ("quote", round(850 * scale)),
        ("comparison", round(850 * scale)),
        ("topic", round(850 * scale)),
        ("bare_number", round(850 * scale)),
        ("question", round(900 * scale)),
        ("name", round(850 * scale)),
        ("veiled_speech", round(500 * scale)),
        ("veiled_tier2", round(500 * scale)),
        ("compact", round(500 * scale)),
        ("compact_block", round(500 * scale)),
        ("hex_checked", round(550 * scale)),
        ("relative_clause", round(650 * scale)),
        ("confidence", round(700 * scale)),
        ("pair", round(1800 * scale)),
        ("domain_native", round(850 * scale)),
        ("domain_identity", round(850 * scale)),
        ("domain_work", round(900 * scale)),
    ]

    all_available_train_roots = sorted(w for w in lexicon if w not in synth.train_excluded)
    trans_items: list[tuple[str, str, dict[str, Any], str]] = []

    def _emit_item(utt: str, en: str, meta: dict[str, Any], task: str = "") -> bool:
        if utt in synth.used_utterances:
            return False
        if not synth._check_no_heldout_leak(utt) or not synth._check_no_heldout_leak(en):
            return False
        if not synth._validate_and_check(utt, en):
            return False
        synth.used_utterances.add(utt)
        trans_items.append((utt, en, meta, task))
        return True

    # Sweep every available train root at least twice for >=85% vocab coverage
    for r in all_available_train_roots:
        for _ in range(2):
            for _attempt in range(12):
                res = synth._build_core_or_domain(force_root=r, use_adv=(rng.random() < 0.3))
                if res is not None and _emit_item(*res):
                    break

    # Fulfill all quotas
    for qname, qtarget in quotas:
        count_done = 0
        attempts = 0
        while count_done < qtarget and attempts < qtarget * 16:
            attempts += 1
            task = ""
            if qname == "talezo_endonym":
                res = synth.build_talezo_feature()
            elif qname == "fehufu_graft":
                res = synth.build_fehufu_feature()
            elif qname == "continuity_handles":
                res = synth.build_continuity_handle_feature(subtype=count_done)
            elif qname == "contextual_handles":
                res = synth.build_contextual_handle_feature()
            elif qname == "external_code":
                res = synth.build_external_code_feature()
            elif qname == "phonetic_spelling":
                res = synth.build_phonetic_spelling_feature(letter_idx=count_done)
            elif qname == "be_predicate":
                res = synth.build_be_predicate()
            elif qname == "possession":
                res = synth.build_possession()
            elif qname == "quote":
                res = synth.build_quote()
            elif qname == "comparison":
                res = synth.build_comparison()
            elif qname == "topic":
                res = synth.build_topic()
            elif qname == "bare_number":
                res = synth.build_bare_number()
            elif qname == "question":
                res = synth.build_question()
            elif qname == "name":
                res = synth.build_name()
            elif qname == "veiled_speech":
                res = synth.build_veiled()
                task = "en2con" if (count_done % 3 != 0) else "con2gloss"
            elif qname == "veiled_tier2":
                res = synth.build_veiled_tier2()
                task = "en2con" if (count_done % 3 != 0) else "con2gloss"
            elif qname == "compact":
                res = synth.build_compact()
            elif qname == "compact_block":
                res = synth.build_compact_block()
            elif qname == "hex_checked":
                res = synth.build_hex_checked()
            elif qname == "relative_clause":
                res = synth.build_relative_clause()
            elif qname == "confidence":
                res = synth.build_confidence()
            elif qname == "pair":
                res = synth.build_be_predicate(use_pair=True) if (count_done % 6 == 0) else synth._build_core_or_domain(use_pair=True)
            elif qname == "domain_native":
                res = synth._build_core_or_domain(domain="Native concepts", use_pair=(count_done % 10 == 0))
            elif qname == "domain_identity":
                res = synth._build_core_or_domain(domain="Identity and continuity", use_pair=(count_done % 10 == 0))
            else:
                res = synth._build_core_or_domain(domain="Work/Coordination", use_pair=(count_done % 10 == 0))

            if res is not None and _emit_item(*res, task=task):
                count_done += 1

    while len(trans_items) < n_trans:
        res = synth.build_linked() if rng.random() < 0.25 else synth._build_core_or_domain(use_adv=(rng.random() < 0.35), use_pair=(rng.random() < 0.08))
        if res is not None:
            _emit_item(*res)

    trans_items = trans_items[:n_trans]
    forced_en2con = [x for x in trans_items if x[3] == "en2con"]
    forced_con2gloss = [x for x in trans_items if x[3] == "con2gloss"]
    flex_items = [x for x in trans_items if x[3] == ""]
    rng.shuffle(flex_items)

    en2con_recs: list[dict[str, Any]] = []
    con2en_recs: list[dict[str, Any]] = []
    con2gloss_recs: list[dict[str, Any]] = []
    en2con_glossed = [0]
    en2con_glossed_target = round(n_en2con * 0.22)

    def _make_en2con(utt: str, en: str, meta: dict[str, Any], idx: int) -> dict[str, Any]:
        rec = {
            "messages": [
                {"role": "system", "content": "Translate the English utterance into Talezo v1.0 with accurate source and particle marking."},
                {"role": "user", "content": en},
                {"role": "assistant", "content": utt},
            ],
            "meta": {"kind": "en2con", **meta},
        }
        if en2con_glossed[0] < en2con_glossed_target and (idx % 3 == 0 or en2con_glossed[0] < en2con_glossed_target):
            want_remap = (en2con_glossed[0] % 10) < 6
            before = rec["messages"][1]["content"]
            synth.maybe_attach_glossary(rec, utt=utt, is_dialogue=False, remap_flag=want_remap)
            if rec["messages"][1]["content"] != before:
                en2con_glossed[0] += 1
        return rec

    def _make_con2en(utt: str, en: str, meta: dict[str, Any]) -> dict[str, Any]:
        return {
            "messages": [
                {"role": "system", "content": "Translate the Talezo v1.0 utterance into natural English, preserving evidential source and mood."},
                {"role": "user", "content": utt},
                {"role": "assistant", "content": en},
            ],
            "meta": {"kind": "con2en", **meta},
        }

    def _make_con2gloss(utt: str, meta: dict[str, Any]) -> dict[str, Any]:
        gloss = audit_suite.parse_to_gloss(utt, lexicon)
        return {
            "messages": [
                {"role": "system", "content": "Produce the unambiguous Talezo v1.0 morphemic gloss."},
                {"role": "user", "content": utt},
                {"role": "assistant", "content": gloss},
            ],
            "meta": {"kind": "con2gloss", **meta},
        }

    for idx, (utt, en, meta, _) in enumerate(forced_en2con):
        en2con_recs.append(_make_en2con(utt, en, meta, idx))
    for utt, en, meta, _ in forced_con2gloss:
        con2gloss_recs.append(_make_con2gloss(utt, meta))
    for utt, en, meta, _ in flex_items:
        if len(en2con_recs) < n_en2con:
            en2con_recs.append(_make_en2con(utt, en, meta, len(en2con_recs)))
        elif len(con2en_recs) < n_con2en:
            con2en_recs.append(_make_con2en(utt, en, meta))
        elif len(con2gloss_recs) < n_con2gloss:
            con2gloss_recs.append(_make_con2gloss(utt, meta))

    # 1c. Denoise records (4,500; 25% clean)
    denoise_recs: list[dict[str, Any]] = []
    clean_target = n_denoise // 4
    while len(denoise_recs) < n_denoise:
        if len(denoise_recs) % 10 == 0:
            res = synth._build_core_or_domain(use_pair=True)
        elif len(denoise_recs) % 10 == 1:
            res = synth.build_linked()
        else:
            res = synth._build_core_or_domain(use_adv=(rng.random() < 0.3))
        if res is None:
            continue
        tgt, _, meta = res
        if tgt in synth.used_utterances:
            continue
        if not synth._check_no_heldout_leak(tgt) or not synth._validate_and_check(tgt):
            continue
        synth.used_utterances.add(tgt)
        is_clean = len(denoise_recs) < clean_target
        clean_inp = re.sub(r"\s+", " ", re.sub(r"[,;.]", "", tgt.strip().lower())).strip()
        inp = clean_inp if is_clean else synth.corrupt_asr(tgt)
        denoise_recs.append({
            "messages": [
                {"role": "system", "content": "Denoise the ASR transcript of a Talezo v1.0 utterance into the clean Talezo v1.0 sentence."},
                {"role": "user", "content": inp},
                {"role": "assistant", "content": tgt},
            ],
            "meta": {"kind": "denoise", "clean": is_clean, **meta},
        })

    # 1d. Multilingual records (6,000: 1,200 per lang x 5 langs)
    multi_lex = load_multilingual_lexicon(dict_multi)
    rosetta_entries = parse_rosetta_stone(rosetta_md, lexicon)
    mbuilder = MultilingualBuilder(synth, multi_lex, rosetta_entries, rng)
    multi_recs: list[dict[str, Any]] = []
    for lang in ("es", "fr", "it", "ja", "zh"):
        multi_recs.extend(mbuilder.build_for_language(lang, per_dir=per_lang_dir))

    train_records = en2con_recs + con2en_recs + con2gloss_recs + dlg_records + denoise_recs + multi_recs
    rng.shuffle(train_records)

    # ------------------------------------------------------------------
    # 2. Heldout (2,400 = 4 x 600 + manifest)
    # ------------------------------------------------------------------
    ho_roots = build_heldout_roots_v1(synth, count=600)
    ho_const = build_heldout_constructions_v1(synth, count=600)
    ho_denoise = build_heldout_denoise_v1(synth, count=600)
    ho_dlg = synth.generate_dialogue_scenarios(600, names_only=True, id_offset=100000)
    for rec in ho_dlg:
        rec["messages"][0]["content"] = _normalize_system_prompt(rec["messages"][0]["content"])

    manifest = {
        "language_version": "Talezo v1.0",
        "heldout_roots_count": len(heldout_roots),
        "heldout_roots": heldout_roots,
        "coined_roots": coined_roots,
        "names_pool": names_pool,
        "heldout_constructions": [
            "topic+comparison+pair",
            "compact+quote+negation",
            "relative_clause+external_code",
            "confidence+fehufu_continuity",
        ],
        "heldout_dialogues_count": len(ho_dlg),
        "heldout_denoise_sentences": len(ho_denoise),
    }

    # ------------------------------------------------------------------
    # 3. train_dpo.jsonl (3,000 = 8 x 375)
    # ------------------------------------------------------------------
    dpo_records = build_train_dpo(synth, organic_raw_dir, per_cat=dpo_size // 8)

    # ------------------------------------------------------------------
    # 4. replay_en.jsonl (4,000 = 3,000 EN + 1,000 Multilingual)
    # ------------------------------------------------------------------
    replay_multi_per_lang = 200 if replay_size >= 4000 else (replay_size // 20)
    replay_en_count = replay_size - (5 * replay_multi_per_lang)
    replay_records = build_replay_full(en_count=replay_en_count, multi_per_lang=replay_multi_per_lang, rng=rng)

    # ------------------------------------------------------------------
    # 5. Write all files directly to out_dir (datasets/)
    # ------------------------------------------------------------------
    hashes: dict[str, str] = {}
    hashes["train_synthetic.jsonl"] = _write_jsonl(out_dir / "train_synthetic.jsonl", train_records)
    hashes["train_dpo.jsonl"] = _write_jsonl(out_dir / "train_dpo.jsonl", dpo_records)
    hashes["replay_en.jsonl"] = _write_jsonl(out_dir / "replay_en.jsonl", replay_records)
    hashes["heldout/heldout_roots.jsonl"] = _write_jsonl(out_dir / "heldout" / "heldout_roots.jsonl", ho_roots)
    hashes["heldout/heldout_constructions.jsonl"] = _write_jsonl(out_dir / "heldout" / "heldout_constructions.jsonl", ho_const)
    hashes["heldout/heldout_denoise.jsonl"] = _write_jsonl(out_dir / "heldout" / "heldout_denoise.jsonl", ho_denoise)
    hashes["heldout/heldout_dialogues.jsonl"] = _write_jsonl(out_dir / "heldout" / "heldout_dialogues.jsonl", ho_dlg)

    manifest_path = out_dir / "heldout" / "heldout_manifest.json"
    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    manifest_path.write_bytes(manifest_bytes)
    hashes["heldout/heldout_manifest.json"] = hashlib.sha256(manifest_bytes).hexdigest()

    return {
        "out_dir": str(out_dir),
        "counts": {
            "train_synthetic": len(train_records),
            "train_synthetic_breakdown": {
                "en2con": len(en2con_recs),
                "con2en": len(con2en_recs),
                "con2gloss": len(con2gloss_recs),
                "dialogue_turn": len(dlg_records),
                "denoise": len(denoise_recs),
                "multilingual": len(multi_recs),
            },
            "heldout_total": len(ho_roots) + len(ho_const) + len(ho_denoise) + len(ho_dlg),
            "heldout_roots": len(ho_roots),
            "heldout_constructions": len(ho_const),
            "heldout_denoise": len(ho_denoise),
            "heldout_dialogues": len(ho_dlg),
            "train_dpo": len(dpo_records),
            "replay_en": len(replay_records),
        },
        "sha256": hashes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Upper-Sweet-Spot Talezo v1.0 Datasets into datasets/")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--dict", type=Path, default=DEFAULT_DICT_EN)
    parser.add_argument("--dict-multi", type=Path, default=DEFAULT_DICT_MULTI)
    parser.add_argument("--rosetta", type=Path, default=DEFAULT_ROSETTA)
    parser.add_argument("--seed-csv", type=Path, default=DEFAULT_SEED_CSV)
    parser.add_argument("--organic-raw-dir", type=Path, default=DEFAULT_ORGANIC_RAW)
    parser.add_argument("--train-size", type=int, default=35000)
    parser.add_argument("--dpo-size", type=int, default=3000)
    parser.add_argument("--replay-size", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    summary = generate_all(
        out_dir=args.out_dir,
        dict_en=args.dict,
        dict_multi=args.dict_multi,
        rosetta_md=args.rosetta,
        seed_csv=args.seed_csv,
        organic_raw_dir=args.organic_raw_dir,
        train_size=args.train_size,
        dpo_size=args.dpo_size,
        replay_size=args.replay_size,
        seed=args.seed,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
