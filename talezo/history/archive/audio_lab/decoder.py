"""Levenshtein alignment (S/D/I) and Numba-accelerated lexicon-constrained Viterbi segmentation."""
import numpy as np
from numba import njit


def align_sequences(ref: list[str], hyp: list[str]) -> dict:
    """Exact Levenshtein alignment returning S, D, I, PER, and aligned (ref, hyp) pairs."""
    n, m = len(ref), len(hyp)
    dp = np.zeros((n + 1, m + 1), dtype=np.int32)
    bt = np.zeros((n + 1, m + 1), dtype=np.int8)  # 0=match/sub, 1=del, 2=ins
    for i in range(1, n + 1):
        dp[i, 0] = i
        bt[i, 0] = 1
    for j in range(1, m + 1):
        dp[0, j] = j
        bt[0, j] = 2

    for i in range(1, n + 1):
        ri = ref[i - 1]
        for j in range(1, m + 1):
            cost_sub = dp[i - 1, j - 1] + (0 if ri == hyp[j - 1] else 1)
            cost_del = dp[i - 1, j] + 1
            cost_ins = dp[i, j - 1] + 1
            if cost_sub <= cost_del and cost_sub <= cost_ins:
                dp[i, j] = cost_sub
                bt[i, j] = 0
            elif cost_del <= cost_ins:
                dp[i, j] = cost_del
                bt[i, j] = 1
            else:
                dp[i, j] = cost_ins
                bt[i, j] = 2

    # Backtrace
    i, j = n, m
    subs = dels = ins = matches = 0
    pairs = []
    while i > 0 or j > 0:
        op = bt[i, j]
        if i > 0 and j > 0 and op == 0:
            if ref[i - 1] == hyp[j - 1]:
                matches += 1
            else:
                subs += 1
            pairs.append((ref[i - 1], hyp[j - 1]))
            i -= 1
            j -= 1
        elif i > 0 and (j == 0 or op == 1):
            dels += 1
            pairs.append((ref[i - 1], "<DEL>"))
            i -= 1
        else:
            ins += 1
            pairs.append(("<INS>", hyp[j - 1]))
            j -= 1
    pairs.reverse()
    per = (subs + dels + ins) / max(n, 1)
    return {
        "n_ref": n,
        "n_hyp": m,
        "matches": matches,
        "subs": subs,
        "dels": dels,
        "ins": ins,
        "per": float(per),
        "pairs": pairs,
    }


@njit(cache=True)
def weighted_edit_distance(
    w_arr: np.ndarray,
    w_len: int,
    y_arr: np.ndarray,
    y_start: int,
    y_end: int,
    sub_cost: np.ndarray,
    del_cost: np.ndarray,
    ins_cost: np.ndarray,
) -> float:
    """Weighted Levenshtein distance between lexicon word w_arr[:w_len] and y_arr[y_start:y_end]."""
    m = y_end - y_start
    prev = np.empty(m + 1, dtype=np.float32)
    curr = np.empty(m + 1, dtype=np.float32)
    prev[0] = 0.0
    for j in range(1, m + 1):
        prev[j] = prev[j - 1] + ins_cost[y_arr[y_start + j - 1]]

    for i in range(1, w_len + 1):
        wi = w_arr[i - 1]
        curr[0] = prev[0] + del_cost[wi]
        for j in range(1, m + 1):
            yj = y_arr[y_start + j - 1]
            c_sub = prev[j - 1] + sub_cost[wi, yj]
            c_del = prev[j] + del_cost[wi]
            c_ins = curr[j - 1] + ins_cost[yj]
            best = c_sub
            if c_del < best:
                best = c_del
            if c_ins < best:
                best = c_ins
            curr[j] = best
        for j in range(m + 1):
            prev[j] = curr[j]
    return prev[m]


@njit(cache=True)
def viterbi_segment_stream(
    y_arr: np.ndarray,
    lex_matrix: np.ndarray,
    lex_lens: np.ndarray,
    sub_cost: np.ndarray,
    del_cost: np.ndarray,
    ins_cost: np.ndarray,
    word_penalty: float = 0.25,
    max_len_slack: int = 3,
) -> np.ndarray:
    """Lexicon-constrained Viterbi segmentation of continuous phoneme stream y_arr.

    Returns 1D int32 array of decoded lexicon word indices.
    """
    M = len(y_arr)
    N = len(lex_lens)
    if M == 0 or N == 0:
        return np.empty(0, dtype=np.int32)

    INF = np.float32(1e9)
    dp = np.full(M + 1, INF, dtype=np.float32)
    back_pos = np.full(M + 1, -1, dtype=np.int32)
    back_word = np.full(M + 1, -1, dtype=np.int32)
    dp[0] = 0.0

    min_wlen = int(np.min(lex_lens))
    max_wlen = int(np.max(lex_lens))
    min_seg = max(1, min_wlen - max_len_slack)
    max_seg = max_wlen + max_len_slack

    for end in range(1, M + 1):
        best_cost = INF
        best_start = -1
        best_w = -1
        s_lo = max(0, end - max_seg)
        s_hi = max(0, end - min_seg)
        for start in range(s_lo, s_hi + 1):
            base = dp[start]
            if base >= INF * 0.5:
                continue
            seg_len = end - start
            for w_idx in range(N):
                wl = lex_lens[w_idx]
                if abs(seg_len - wl) > max_len_slack:
                    continue
                d = weighted_edit_distance(
                    lex_matrix[w_idx], wl, y_arr, start, end, sub_cost, del_cost, ins_cost
                )
                cand = base + d + word_penalty
                if cand < best_cost:
                    best_cost = cand
                    best_start = start
                    best_w = w_idx
        dp[end] = best_cost
        back_pos[end] = best_start
        back_word[end] = best_w

    # Backtrack from M
    out = np.empty(M, dtype=np.int32)
    k = 0
    pos = M
    while pos > 0 and back_pos[pos] >= 0:
        out[k] = back_word[pos]
        k += 1
        pos = back_pos[pos]

    # Reverse
    res = np.empty(k, dtype=np.int32)
    for i in range(k):
        res[i] = out[k - 1 - i]
    return res


def build_lexicon_arrays(words_ids: list[list[int]]) -> tuple[np.ndarray, np.ndarray]:
    n = len(words_ids)
    max_len = max((len(w) for w in words_ids), default=1)
    mat = np.zeros((n, max_len), dtype=np.int32)
    lens = np.zeros(n, dtype=np.int32)
    for i, w in enumerate(words_ids):
        lens[i] = len(w)
        mat[i, : len(w)] = w
    return mat, lens


def unit_costs(n_phones: int = 25) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    sub = np.ones((n_phones, n_phones), dtype=np.float32)
    np.fill_diagonal(sub, 0.0)
    d = np.ones(n_phones, dtype=np.float32)
    ins = np.ones(n_phones, dtype=np.float32)
    return sub, d, ins


def word_sequence_accuracy(ref_ids: list[int], hyp_ids: list[int]) -> float:
    """Word identification accuracy via Levenshtein alignment of word ID sequences."""
    if not ref_ids:
        return 0.0
    al = align_sequences([str(x) for x in ref_ids], [str(x) for x in hyp_ids])
    # Accuracy = max(0, 1 - WER) = matches / max(len(ref), len(hyp)) — report both; primary is matches / len(ref) penalized by extra insertions
    wer = (al["subs"] + al["dels"] + al["ins"]) / len(ref_ids)
    return float(max(0.0, 1.0 - wer))
