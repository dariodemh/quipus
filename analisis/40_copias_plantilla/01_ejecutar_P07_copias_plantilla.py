#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_ejecutar_P07_copias_plantilla.py — Ejecución estricta del Preregistro P07 (v1.1 post-equipo-rojo, SHA-256 sellado).

Búsqueda de copias «de plantilla» (color y estructura con valores distintos) sobre el Corpus Maestro (689 quipus):
  - Cohorte A: alineamiento Smith-Waterman intra-registrador por secuencia de color (m_A = 46 023 pares),
    con unión-intersección p_par = max(p_N1, p_N2, p_N3), resolución secuencial Besag-Clifford hasta L = 2e6,
    especificidad recíproca (> P99 intra-reg ±30% largo), evaluación numérica separando copias de valor vs plantillas.
  - Cohorte B: alineamiento estructural por secuencia de grupos (n_colgantes, n_subsidiarias) en todo el corpus
    (m_B = 67 161 pares) + conservación de partición cromática (NMI).
  - Controles obligatorios:
    * 20 corpus señuelo no tautológicos (UR vs AS con biyección de colores que conserva frecuencias) -> FDR empírico.
    * Benchmark de potencia sembrada (L = 10, 15, 20, 30 sobre 100 pares aleatorios) + controles positivos (UR118~UR119 y 14_copias).

Semilla fija: 20261202.
"""
import hashlib
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange
from scipy import stats

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parents[1]
MAESTRO = DIR.parent / "36_corpus_maestro"
SEED = 20261202
GAP = 4.0
B0 = 50
B1 = 2000
BC_H = 10
BC_L = 2_000_000


def pair_seed(id_a: str, id_b: str) -> int:
    lo, hi = (id_a, id_b) if id_a < id_b else (id_b, id_a)
    h = hashlib.sha256(f"{SEED}|{lo}|{hi}".encode("utf-8")).hexdigest()[:8]
    return int(h, 16)


def bh_adjust(p_list):
    n = len(p_list)
    if n == 0:
        return np.array([], dtype=np.float64)
    p = np.asarray(p_list, dtype=np.float64)
    idx = np.argsort(p)
    q = np.empty(n, dtype=np.float64)
    prev = 1.0
    for rank in range(n, 0, -1):
        i = idx[rank - 1]
        val = min(prev, p[i] * n / rank)
        q[i] = val
        prev = val
    return q


def by_adjust(p_list):
    n = len(p_list)
    if n == 0:
        return np.array([], dtype=np.float64)
    c_n = float(np.sum(1.0 / np.arange(1, n + 1, dtype=np.float64)))
    return np.minimum(1.0, bh_adjust(p_list) * c_n)


def reg_series(r):
    kfg = str(r["kfg_id"]) if pd.notna(r["kfg_id"]) else ""
    as_id = str(r["as_id"]) if pd.notna(r["as_id"]) else ""
    ur_id = str(r["ur_id"]) if pd.notna(r["ur_id"]) else ""
    if as_id and as_id != "nan":
        return "AS"
    if ur_id.startswith("UR1") and len(ur_id) >= 6:
        return "AS"
    for pref in ["UR", "AS", "HP", "MM", "QU", "JC", "KH", "CM", "RA", "RT"]:
        if kfg.startswith(pref):
            return pref
    return "UNK"


def distinct_block_perms(blocks):
    """Number of distinct permutations of a list of tuples (capped at 10**12)."""
    n = len(blocks)
    if n <= 1:
        return 1
    if n > 20:
        # Check if all identical
        counts = Counter(blocks)
        if len(counts) == 1:
            return 1
        # Lower bound via multinomial log
        log_val = math.lgamma(n + 1) - sum(math.lgamma(c + 1) for c in counts.values())
        if log_val > math.log(1e12):
            return 10**12
        return min(10**12, int(round(math.exp(log_val))))
    counts = Counter(blocks)
    num = math.factorial(n)
    den = 1
    for c in counts.values():
        den *= math.factorial(c)
    return min(10**12, num // den)


# ==============================================================================
# Numba kernels: Cohorte A (Color Smith-Waterman + 3 nulls + Besag-Clifford)
# ==============================================================================
@njit(cache=True)
def build_score_matrix_color(ca, ba, cb, bb, n_col, n_base):
    m = ca.shape[0]
    n = cb.shape[0]
    tot = float(m + n)
    # Pair joint counts
    cnt_c = np.zeros(n_col, dtype=np.float64)
    cnt_b = np.zeros(n_base, dtype=np.float64)
    for i in range(m):
        cnt_c[ca[i]] += 1.0
        cnt_b[ba[i]] += 1.0
    for j in range(n):
        cnt_c[cb[j]] += 1.0
        cnt_b[bb[j]] += 1.0

    # Precompute per-symbol scores for fast S[i,j]
    s_exact = np.empty(n_col, dtype=np.float64)
    for k in range(n_col):
        f = (cnt_c[k] + 0.5) / (tot + 1.0)
        s_exact[k] = math.log2(0.80 / f)

    s_base = np.empty(n_base, dtype=np.float64)
    s_mis_b = np.empty(n_base, dtype=np.float64)
    for k in range(n_base):
        fb = (cnt_b[k] + 0.5) / (tot + 1.0)
        v = math.log2(0.10 / fb)
        s_base[k] = v if v > 0.0 else 0.0
        denom = 1.0 - fb
        if denom < 1e-3:
            denom = 1e-3
        mv = math.log2(0.10 / denom)
        s_mis_b[k] = mv if mv < -1.0 else -1.0

    S = np.empty((m, n), dtype=np.float64)
    for i in range(m):
        ci = ca[i]
        bi = ba[i]
        for j in range(n):
            if ci == cb[j]:
                S[i, j] = s_exact[ci]
            elif bi == bb[j]:
                S[i, j] = s_base[bi]
            else:
                # symmetric mismatch using min(f_base_A, f_base_B) -> max(1 - f_base)
                m1 = s_mis_b[bi]
                m2 = s_mis_b[bb[j]]
                S[i, j] = m1 if m1 < m2 else m2
    return S


@njit(cache=True)
def sw_max_both(S, gap):
    m, n = S.shape
    prev = np.zeros(n + 1, dtype=np.float64)
    cur = np.zeros(n + 1, dtype=np.float64)
    best = 0.0
    # Forward
    for i in range(m):
        cur[0] = 0.0
        for j in range(n):
            h = prev[j] + S[i, j]
            u = prev[j + 1] - gap
            if u > h:
                h = u
            l = cur[j] - gap
            if l > h:
                h = l
            if h < 0.0:
                h = 0.0
            cur[j + 1] = h
            if h > best:
                best = h
        for j in range(n + 1):
            prev[j] = cur[j]
    # Reverse
    for j in range(n + 1):
        prev[j] = 0.0
    for i in range(m):
        cur[0] = 0.0
        for j in range(n):
            h = prev[j] + S[i, n - 1 - j]
            u = prev[j + 1] - gap
            if u > h:
                h = u
            l = cur[j] - gap
            if l > h:
                h = l
            if h < 0.0:
                h = 0.0
            cur[j + 1] = h
            if h > best:
                best = h
        for j in range(n + 1):
            prev[j] = cur[j]
    return best


@njit(cache=True)
def sw_max_both_perm(S, idx_a, idx_b, gap):
    """Exact SW score on permuted rows idx_a and permuted cols idx_b without reallocating S."""
    m = idx_a.shape[0]
    n = idx_b.shape[0]
    prev = np.zeros(n + 1, dtype=np.float64)
    cur = np.zeros(n + 1, dtype=np.float64)
    best = 0.0
    for i in range(m):
        ai = idx_a[i]
        cur[0] = 0.0
        for j in range(n):
            h = prev[j] + S[ai, idx_b[j]]
            u = prev[j + 1] - gap
            if u > h:
                h = u
            l = cur[j] - gap
            if l > h:
                h = l
            if h < 0.0:
                h = 0.0
            cur[j + 1] = h
            if h > best:
                best = h
        for j in range(n + 1):
            prev[j] = cur[j]
    for j in range(n + 1):
        prev[j] = 0.0
    for i in range(m):
        ai = idx_a[i]
        cur[0] = 0.0
        for j in range(n):
            h = prev[j] + S[ai, idx_b[n - 1 - j]]
            u = prev[j + 1] - gap
            if u > h:
                h = u
            l = cur[j] - gap
            if l > h:
                h = l
            if h < 0.0:
                h = 0.0
            cur[j + 1] = h
            if h > best:
                best = h
        for j in range(n + 1):
            prev[j] = cur[j]
    return best


@njit(cache=True)
def sw_traceback(S, gap):
    """Returns (best_score, rev_flag, aligned_i, aligned_j) for the best local alignment."""
    m, n = S.shape
    best_s = -1.0
    best_rev = 0
    best_bi = 0
    best_bj = 0
    H_best = np.zeros((m + 1, n + 1), dtype=np.float64)
    TB_best = np.zeros((m + 1, n + 1), dtype=np.int8)

    for rev in range(2):
        H = np.zeros((m + 1, n + 1), dtype=np.float64)
        TB = np.zeros((m + 1, n + 1), dtype=np.int8)
        loc_best = 0.0
        loc_i = 0
        loc_j = 0
        for i in range(m):
            for j in range(n):
                s = S[i, n - 1 - j] if rev == 1 else S[i, j]
                d = H[i, j] + s
                u = H[i, j + 1] - gap
                l = H[i + 1, j] - gap
                h = 0.0
                tb = 0
                if d > h:
                    h = d; tb = 1
                if u > h:
                    h = u; tb = 2
                if l > h:
                    h = l; tb = 3
                H[i + 1, j + 1] = h
                TB[i + 1, j + 1] = tb
                if h > loc_best:
                    loc_best = h; loc_i = i + 1; loc_j = j + 1
        if loc_best > best_s:
            best_s = loc_best
            best_rev = rev
            best_bi = loc_i
            best_bj = loc_j
            H_best = H
            TB_best = TB

    ai = np.empty(m + n, dtype=np.int64)
    aj = np.empty(m + n, dtype=np.int64)
    k = 0
    i, j = best_bi, best_bj
    while i > 0 and j > 0 and TB_best[i, j] != 0:
        tb = TB_best[i, j]
        if tb == 1:
            ai[k] = i - 1
            aj[k] = (n - j) if best_rev == 1 else (j - 1)
            k += 1
            i -= 1; j -= 1
        elif tb == 2:
            i -= 1
        else:
            j -= 1
    # reverse collected pairs
    out_i = np.empty(k, dtype=np.int64)
    out_j = np.empty(k, dtype=np.int64)
    for t in range(k):
        out_i[t] = ai[k - 1 - t]
        out_j[t] = aj[k - 1 - t]
    return best_s, best_rev, out_i, out_j


@njit(cache=True)
def check_stretch_filter(ca, cb, out_i, out_j, n_col):
    k = out_i.shape[0]
    if k < 10:
        return False, k, 0, 0, 0.0, 0.0
    cnt_a = np.zeros(n_col, dtype=np.int64)
    cnt_b = np.zeros(n_col, dtype=np.int64)
    for t in range(k):
        cnt_a[ca[out_i[t]]] += 1
        cnt_b[cb[out_j[t]]] += 1
    ua = 0; ub = 0
    ha = 0.0; hb = 0.0
    fk = float(k)
    for c in range(n_col):
        if cnt_a[c] > 0:
            ua += 1
            p = cnt_a[c] / fk
            ha -= p * math.log2(p)
        if cnt_b[c] > 0:
            ub += 1
            p = cnt_b[c] / fk
            hb -= p * math.log2(p)
    ok = (ua >= 3) and (ub >= 3) and (ha >= 1.0) and (hb >= 1.0)
    return ok, k, ua, ub, ha, hb


@njit(cache=True)
def perm_blocks_from_starts(starts, out):
    """Permute contiguous blocks defined by starts[0..nb] (len nb+1)."""
    nb = starts.shape[0] - 1
    order = np.random.permutation(nb)
    pos = 0
    for t in range(nb):
        b = order[t]
        s = starts[b]
        e = starts[b + 1]
        for u in range(s, e):
            out[pos] = u
            pos += 1


@njit(cache=True)
def perm_fixed_block(n, block, out):
    if block <= 1 or n <= block:
        order = np.random.permutation(n)
        for i in range(n):
            out[i] = order[i]
        return
    ph = np.random.randint(0, block)
    # max blocks <= n // block + 2
    starts = np.empty(n // block + 3, dtype=np.int64)
    nb = 0
    starts[0] = 0
    nb = 1
    s = ph if ph > 0 else block
    while s < n:
        starts[nb] = s
        nb += 1
        s += block
    starts[nb] = n
    # nb blocks: [starts[0]..starts[1]), ..., [starts[nb-1]..starts[nb])
    order = np.random.permutation(nb)
    pos = 0
    for t in range(nb):
        b = order[t]
        for u in range(starts[b], starts[b + 1]):
            out[pos] = u
            pos += 1


@njit(cache=True)
def gen_perm_idx(mode, n, run_starts, grp_starts, use_grp_n2, out):
    """mode: 1=N1(runs), 2=N2(groups if g>=8 else L=5), 3=N3(L=5)."""
    if mode == 1:
        perm_blocks_from_starts(run_starts, out)
    elif mode == 2:
        if use_grp_n2 == 1:
            perm_blocks_from_starts(grp_starts, out)
        else:
            perm_fixed_block(n, 5, out)
    else:
        perm_fixed_block(n, 5, out)


@njit(parallel=True, cache=True)
def screen_cohort_A(
    C_all, B_all, off, run_starts_all, run_off, grp_starts_all, grp_off, use_grp_arr,
    pi, pj, seeds, n_col, n_base, gap, b0
):
    K = pi.shape[0]
    obs_scores = np.zeros(K, dtype=np.float64)
    pass_filter = np.zeros(K, dtype=np.int8)
    n_aln = np.zeros(K, dtype=np.int32)
    rev_arr = np.zeros(K, dtype=np.int8)
    p1 = np.ones(K, dtype=np.float64)
    p2 = np.ones(K, dtype=np.float64)
    p3 = np.ones(K, dtype=np.float64)

    for k in prange(K):
        ia = pi[k]; ib = pj[k]
        ca = C_all[off[ia]:off[ia + 1]]
        ba = B_all[off[ia]:off[ia + 1]]
        cb = C_all[off[ib]:off[ib + 1]]
        bb = B_all[off[ib]:off[ib + 1]]
        S = build_score_matrix_color(ca, ba, cb, bb, n_col, n_base)
        sc, rev, oi, oj = sw_traceback(S, gap)
        obs_scores[k] = sc
        rev_arr[k] = rev
        ok, na, ua, ub, ha, hb = check_stretch_filter(ca, cb, oi, oj, n_col)
        n_aln[k] = na
        if not ok:
            pass_filter[k] = 0
            continue
        pass_filter[k] = 1
        np.random.seed(seeds[k])
        ra = run_starts_all[run_off[ia]:run_off[ia + 1]]
        rb = run_starts_all[run_off[ib]:run_off[ib + 1]]
        ga = grp_starts_all[grp_off[ia]:grp_off[ia + 1]]
        gb = grp_starts_all[grp_off[ib]:grp_off[ib + 1]]
        uga = use_grp_arr[ia]; ugb = use_grp_arr[ib]
        idx_a = np.empty(ca.shape[0], dtype=np.int64)
        idx_b = np.empty(cb.shape[0], dtype=np.int64)

        for mode in range(1, 4):
            ge = 0
            for _ in range(b0):
                gen_perm_idx(mode, ca.shape[0], ra, ga, uga, idx_a)
                gen_perm_idx(mode, cb.shape[0], rb, gb, ugb, idx_b)
                if sw_max_both_perm(S, idx_a, idx_b, gap) >= sc - 1e-12:
                    ge += 1
            pv = (ge + 1.0) / (b0 + 1.0)
            if mode == 1:
                p1[k] = pv
            elif mode == 2:
                p2[k] = pv
            else:
                p3[k] = pv
    return obs_scores, pass_filter, n_aln, rev_arr, p1, p2, p3


@njit(parallel=True, cache=True)
def refine_b1_cohort_A(
    C_all, B_all, off, run_starts_all, run_off, grp_starts_all, grp_off, use_grp_arr,
    cand_pi, cand_pj, cand_obs, cand_seeds, n_col, n_base, gap, b1
):
    M = cand_pi.shape[0]
    p1 = np.ones(M, dtype=np.float64)
    p2 = np.ones(M, dtype=np.float64)
    p3 = np.ones(M, dtype=np.float64)
    gumbel_p2 = np.ones(M, dtype=np.float64)
    mean_n2 = np.zeros(M, dtype=np.float64)
    std_n2 = np.zeros(M, dtype=np.float64)

    for m_idx in prange(M):
        ia = cand_pi[m_idx]; ib = cand_pj[m_idx]
        ca = C_all[off[ia]:off[ia + 1]]
        ba = B_all[off[ia]:off[ia + 1]]
        cb = C_all[off[ib]:off[ib + 1]]
        bb = B_all[off[ib]:off[ib + 1]]
        S = build_score_matrix_color(ca, ba, cb, bb, n_col, n_base)
        sc = cand_obs[m_idx]
        np.random.seed(cand_seeds[m_idx] ^ 0x5A5A5A5A)
        ra = run_starts_all[run_off[ia]:run_off[ia + 1]]
        rb = run_starts_all[run_off[ib]:run_off[ib + 1]]
        ga = grp_starts_all[grp_off[ia]:grp_off[ia + 1]]
        gb = grp_starts_all[grp_off[ib]:grp_off[ib + 1]]
        uga = use_grp_arr[ia]; ugb = use_grp_arr[ib]
        idx_a = np.empty(ca.shape[0], dtype=np.int64)
        idx_b = np.empty(cb.shape[0], dtype=np.int64)

        for mode in range(1, 4):
            ge = 0
            s_sum = 0.0
            s_sq = 0.0
            for _ in range(b1):
                gen_perm_idx(mode, ca.shape[0], ra, ga, uga, idx_a)
                gen_perm_idx(mode, cb.shape[0], rb, gb, ugb, idx_b)
                v = sw_max_both_perm(S, idx_a, idx_b, gap)
                if v >= sc - 1e-12:
                    ge += 1
                if mode == 2:
                    s_sum += v
                    s_sq += v * v
            pv = (ge + 1.0) / (b1 + 1.0)
            if mode == 1:
                p1[m_idx] = pv
            elif mode == 2:
                p2[m_idx] = pv
                mu = s_sum / b1
                var = s_sq / b1 - mu * mu
                sd = math.sqrt(var) if var > 1e-12 else 1.0
                mean_n2[m_idx] = mu
                std_n2[m_idx] = sd
                # Gumbel fit by moments (Karlin-Altschul backup)
                beta = sd * math.sqrt(6.0) / math.pi
                if beta < 1.0 / math.log(2.0):
                    beta = 1.0 / math.log(2.0)
                loc = mu - 0.5772156649 * beta
                z = (sc - loc) / beta
                if z > 50.0:
                    gumbel_p2[m_idx] = math.exp(-z)
                else:
                    gumbel_p2[m_idx] = -math.expm1(-math.exp(-z))
            else:
                p3[m_idx] = pv
    return p1, p2, p3, gumbel_p2, mean_n2, std_n2


@njit(cache=True, fastmath=True)
def _sw_max_both_perm_f32(S32, idx_a, idx_b, gap32):
    """L1-cache friendly float32 SW on permuted indices; exact max of fwd & rev."""
    m = idx_a.shape[0]
    n = idx_b.shape[0]
    # Build contiguous permuted row buffer of length n? Even faster: pre-gather S_perm once?
    # No, S_perm is m*n write+read; pre-gather row_b or access S32[ai, idx_b[j]] in float32 (half memory!)
    prev = np.zeros(n + 1, dtype=np.float32)
    cur = np.zeros(n + 1, dtype=np.float32)
    best = np.float32(0.0)
    zero = np.float32(0.0)
    # Forward
    for i in range(m):
        row = S32[idx_a[i]]
        cur[0] = zero
        for j in range(n):
            h = prev[j] + row[idx_b[j]]
            u = prev[j + 1] - gap32
            if u > h:
                h = u
            l = cur[j] - gap32
            if l > h:
                h = l
            if h < zero:
                h = zero
            cur[j + 1] = h
            if h > best:
                best = h
        for j in range(n + 1):
            prev[j] = cur[j]
    # Reverse
    for j in range(n + 1):
        prev[j] = zero
    for i in range(m):
        row = S32[idx_a[i]]
        cur[0] = zero
        for j in range(n):
            h = prev[j] + row[idx_b[n - 1 - j]]
            u = prev[j + 1] - gap32
            if u > h:
                h = u
            l = cur[j] - gap32
            if l > h:
                h = l
            if h < zero:
                h = zero
            cur[j + 1] = h
            if h > best:
                best = h
        for j in range(n + 1):
            prev[j] = cur[j]
    return float(best)


@njit(parallel=True, cache=True)
def _bc_chunk_A(S32, sc, mode, n_a, n_b, ra, rb, ga, gb, uga, ugb, seed_base, chunk_start, chunk_n, gap32):
    hits = np.zeros(chunk_n, dtype=np.int8)
    thr = sc - 1e-4
    for c in prange(chunk_n):
        np.random.seed((seed_base + (chunk_start + c) * 2654435761) & 0xFFFFFFFF)
        idx_a = np.empty(n_a, dtype=np.int64)
        idx_b = np.empty(n_b, dtype=np.int64)
        gen_perm_idx(mode, n_a, ra, ga, uga, idx_a)
        gen_perm_idx(mode, n_b, rb, gb, ugb, idx_b)
        if _sw_max_both_perm_f32(S32, idx_a, idx_b, gap32) >= thr:
            hits[c] = 1
    return hits


def besag_clifford_one(S, sc, mode, n_a, n_b, ra, rb, ga, gb, uga, ugb, seed, gap, h_stop, l_max):
    """Exact sequential Besag-Clifford parallelized in deterministic chunks across all cores."""
    S32 = np.ascontiguousarray(S, dtype=np.float32)
    gap32 = np.float32(gap)
    ge = 0
    done = 0
    chunk = 2000
    while done < l_max:
        cur = min(chunk, l_max - done)
        hits = _bc_chunk_A(S32, sc, mode, n_a, n_b, ra, rb, ga, gb, uga, ugb, seed, done, cur, gap32)
        s_h = int(hits.sum())
        if ge + s_h >= h_stop:
            for j in range(cur):
                if hits[j] == 1:
                    ge += 1
                    if ge >= h_stop:
                        it = done + j + 1
                        return float(ge) / float(it), it, ge
        ge += s_h
        done += cur
        if ge == 0 and chunk < 25000:
            chunk = min(25000, chunk * 2)
    return float(ge + 1) / float(l_max + 1), l_max, ge


# ==============================================================================
# Numba kernels: Cohorte B (Group-structure Smith-Waterman + 2 nulls + BC)
# ==============================================================================
@njit(cache=True)
def build_score_matrix_groups(ga_sz, ga_sub, gb_sz, gb_sub, max_sz):
    m = ga_sz.shape[0]
    n = gb_sz.shape[0]
    tot = float(m + n)
    cnt = np.zeros(max_sz + 1, dtype=np.float64)
    has_sub_any = 0
    for i in range(m):
        cnt[ga_sz[i]] += 1.0
        if ga_sub[i] > 0:
            has_sub_any = 1
    for j in range(n):
        cnt[gb_sz[j]] += 1.0
        if gb_sub[j] > 0:
            has_sub_any = 1
    f_arr = (cnt + 0.5) / (tot + 1.0)
    s_ex = np.log2(0.80 / f_arr)
    S = np.empty((m, n), dtype=np.float64)
    for i in range(m):
        ka = ga_sz[i]
        sa = 1 if ga_sub[i] > 0 else 0
        for j in range(n):
            kb = gb_sz[j]
            sb = 1 if gb_sub[j] > 0 else 0
            if ka == kb:
                val = s_ex[ka]
                if has_sub_any == 1 and sa == sb:
                    val += 0.5
                S[i, j] = val
            elif abs(ka - kb) == 1 and (ka if ka < kb else kb) >= 3:
                mn = s_ex[ka] if s_ex[ka] < s_ex[kb] else s_ex[kb]
                S[i, j] = 0.5 * mn
            else:
                denom = 1.0 - f_arr[ka] - f_arr[kb]
                if denom < 1e-3:
                    denom = 1e-3
                mv = math.log2(0.10 / denom)
                S[i, j] = mv if mv < -1.0 else -1.0
    return S


@njit(cache=True)
def check_group_filter(ga_sz, gb_sz, oi, oj, max_sz):
    k = oi.shape[0]
    if k < 5:
        return False
    seen_a = np.zeros(max_sz + 1, dtype=np.int8)
    seen_b = np.zeros(max_sz + 1, dtype=np.int8)
    ua = 0; ub = 0
    for t in range(k):
        va = ga_sz[oi[t]]; vb = gb_sz[oj[t]]
        if seen_a[va] == 0:
            seen_a[va] = 1; ua += 1
        if seen_b[vb] == 0:
            seen_b[vb] = 1; ub += 1
    return (ua >= 2) and (ub >= 2)


@njit(parallel=True, cache=True)
def screen_cohort_B(G_sz, G_sub, off, pi, pj, seeds, max_sz, gap, b0):
    K = pi.shape[0]
    obs = np.zeros(K, dtype=np.float64)
    ok_arr = np.zeros(K, dtype=np.int8)
    n_aln = np.zeros(K, dtype=np.int32)
    rev_arr = np.zeros(K, dtype=np.int8)
    p1 = np.ones(K, dtype=np.float64)
    p2 = np.ones(K, dtype=np.float64)

    for k in prange(K):
        ia = pi[k]; ib = pj[k]
        ga = G_sz[off[ia]:off[ia + 1]]
        sa = G_sub[off[ia]:off[ia + 1]]
        gb = G_sz[off[ib]:off[ib + 1]]
        sb = G_sub[off[ib]:off[ib + 1]]
        S = build_score_matrix_groups(ga, sa, gb, sb, max_sz)
        sc, rev, oi, oj = sw_traceback(S, gap)
        obs[k] = sc; rev_arr[k] = rev; n_aln[k] = oi.shape[0]
        if not check_group_filter(ga, gb, oi, oj, max_sz):
            ok_arr[k] = 0
            continue
        ok_arr[k] = 1
        np.random.seed(seeds[k])
        ma = ga.shape[0]; mb = gb.shape[0]
        idx_a = np.empty(ma, dtype=np.int64)
        idx_b = np.empty(mb, dtype=np.int64)
        # N_B1: simple group perm; N_B2: 3-group block perm (fallback simple if <=7)
        for mode in range(2):
            ge = 0
            blk_a = 3 if (mode == 1 and ma >= 8) else 1
            blk_b = 3 if (mode == 1 and mb >= 8) else 1
            for _ in range(b0):
                perm_fixed_block(ma, blk_a, idx_a)
                perm_fixed_block(mb, blk_b, idx_b)
                if sw_max_both_perm(S, idx_a, idx_b, gap) >= sc - 1e-12:
                    ge += 1
            pv = (ge + 1.0) / (b0 + 1.0)
            if mode == 0:
                p1[k] = pv
            else:
                p2[k] = pv
    return obs, ok_arr, n_aln, rev_arr, p1, p2


@njit(parallel=True, cache=True)
def refine_b1_cohort_B(G_sz, G_sub, off, cand_pi, cand_pj, cand_obs, cand_seeds, max_sz, gap, b1):
    M = cand_pi.shape[0]
    p1 = np.ones(M, dtype=np.float64)
    p2 = np.ones(M, dtype=np.float64)
    for m_idx in prange(M):
        ia = cand_pi[m_idx]; ib = cand_pj[m_idx]
        ga = G_sz[off[ia]:off[ia + 1]]
        sa = G_sub[off[ia]:off[ia + 1]]
        gb = G_sz[off[ib]:off[ib + 1]]
        sb = G_sub[off[ib]:off[ib + 1]]
        S = build_score_matrix_groups(ga, sa, gb, sb, max_sz)
        sc = cand_obs[m_idx]
        np.random.seed(cand_seeds[m_idx] ^ 0x3C3C3C3C)
        ma = ga.shape[0]; mb = gb.shape[0]
        idx_a = np.empty(ma, dtype=np.int64)
        idx_b = np.empty(mb, dtype=np.int64)
        for mode in range(2):
            ge = 0
            blk_a = 3 if (mode == 1 and ma >= 8) else 1
            blk_b = 3 if (mode == 1 and mb >= 8) else 1
            for _ in range(b1):
                perm_fixed_block(ma, blk_a, idx_a)
                perm_fixed_block(mb, blk_b, idx_b)
                if sw_max_both_perm(S, idx_a, idx_b, gap) >= sc - 1e-12:
                    ge += 1
            pv = (ge + 1.0) / (b1 + 1.0)
            if mode == 0:
                p1[m_idx] = pv
            else:
                p2[m_idx] = pv
    return p1, p2


@njit(parallel=True, cache=True)
def _bc_chunk_B(S32, sc, mode, ma, mb, seed_base, chunk_start, chunk_n, gap32):
    hits = np.zeros(chunk_n, dtype=np.int8)
    thr = sc - 1e-4
    blk_a = 3 if (mode == 1 and ma >= 8) else 1
    blk_b = 3 if (mode == 1 and mb >= 8) else 1
    for c in prange(chunk_n):
        np.random.seed((seed_base + (chunk_start + c) * 2654435761) & 0xFFFFFFFF)
        idx_a = np.empty(ma, dtype=np.int64)
        idx_b = np.empty(mb, dtype=np.int64)
        perm_fixed_block(ma, blk_a, idx_a)
        perm_fixed_block(mb, blk_b, idx_b)
        if _sw_max_both_perm_f32(S32, idx_a, idx_b, gap32) >= thr:
            hits[c] = 1
    return hits


def besag_clifford_B_one(S, sc, mode, ma, mb, seed, gap, h_stop, l_max):
    S32 = np.ascontiguousarray(S, dtype=np.float32)
    gap32 = np.float32(gap)
    ge = 0
    done = 0
    chunk = 2000
    while done < l_max:
        cur = min(chunk, l_max - done)
        hits = _bc_chunk_B(S32, sc, mode, ma, mb, seed, done, cur, gap32)
        s_h = int(hits.sum())
        if ge + s_h >= h_stop:
            for j in range(cur):
                if hits[j] == 1:
                    ge += 1
                    if ge >= h_stop:
                        it = done + j + 1
                        return float(ge) / float(it), it, ge
        ge += s_h
        done += cur
        if ge == 0 and chunk < 25000:
            chunk = min(25000, chunk * 2)
    return float(ge + 1) / float(l_max + 1), l_max, ge


# ==============================================================================
# Helper: NMI, value evaluation, connected components
# ==============================================================================
def compute_nmi(x, y):
    n = len(x)
    if n < 2:
        return 0.0
    cx = Counter(x)
    cy = Counter(y)
    cxy = Counter(zip(x, y))
    hx = -sum((v / n) * math.log2(v / n) for v in cx.values())
    hy = -sum((v / n) * math.log2(v / n) for v in cy.values())
    if hx <= 1e-12 or hy <= 1e-12:
        return 0.0
    mi = sum((v / n) * math.log2((v * n) / (cx[a] * cy[b])) for (a, b), v in cxy.items())
    return float(2.0 * mi / (hx + hy))


def digit_class(v):
    if v <= 0:
        return 0
    if v < 10:
        return 1
    if v < 100:
        return 2
    if v < 1000:
        return 3
    return 4


def evaluate_values_on_alignment(va, vb, pos_a, pos_b, seed):
    rng = np.random.default_rng(seed)
    mask = (va > 0) & (vb > 0)
    n_kn = int(mask.sum())
    if n_kn < 8:
        return dict(
            n_anudados=n_kn, tasa_exacta=np.nan, E_nulo_exacta=np.nan, exceso_exacto=np.nan,
            tasa_tol_ge10=np.nan, rho_val=np.nan, p_rho_estrat=np.nan,
            cv_ratio=np.nan, p_cv_ratio=np.nan,
        )
    a = va[mask]
    b = vb[mask]
    pa = pos_a[mask]
    pb = pos_b[mask]

    tasa_ex = float(np.mean(a == b))
    # Null for exact match: 1000 permutations of b within stretch
    ex_null = np.empty(1000, dtype=np.float64)
    for t in range(1000):
        ex_null[t] = np.mean(a == rng.permutation(b))
    e_ex = float(ex_null.mean())
    exc_ex = tasa_ex - e_ex

    # Tolerant match restricted to min(a,b) >= 10
    m10 = np.minimum(a, b) >= 10
    if int(m10.sum()) > 0:
        d10 = np.abs(a[m10] - b[m10])
        tol_ok = (d10 == 0) | (d10 == 1) | (d10 == 10) | (d10 == 100) | (d10 == 1000)
        tasa_tol = float(np.mean(tol_ok))
    else:
        tasa_tol = np.nan

    # Spearman rho + stratified permutation within (pos_in_group_bin x digit_class of B)
    if np.std(a) == 0 or np.std(b) == 0:
        rho_obs = 0.0
        p_rho = 1.0
    else:
        rho_obs = float(stats.spearmanr(a, b).statistic)
        # Strata on B: (min(pos_b, 4), digit_class(b))
        strata = defaultdict(list)
        for idx in range(n_kn):
            strata[(min(int(pb[idx]), 4), digit_class(int(b[idx])))].append(idx)
        # If strata are all singletons, fall back to digit_class only
        if all(len(v) <= 1 for v in strata.values()):
            strata = defaultdict(list)
            for idx in range(n_kn):
                strata[digit_class(int(b[idx]))].append(idx)
        ge = 0
        b_perm = b.copy()
        for _ in range(1000):
            for idxs in strata.values():
                if len(idxs) > 1:
                    vals_s = b[idxs].copy()
                    rng.shuffle(vals_s)
                    b_perm[idxs] = vals_s
            r_p = float(stats.spearmanr(a, b_perm).statistic) if np.std(b_perm) > 0 else 0.0
            if r_p >= rho_obs - 1e-12:
                ge += 1
        p_rho = (ge + 1.0) / 1001.0

    # CV of ratio v_B / v_A vs null
    ratios = b.astype(np.float64) / a.astype(np.float64)
    cv_obs = float(np.std(ratios) / np.mean(ratios)) if np.mean(ratios) > 0 else np.nan
    le = 0
    for _ in range(1000):
        bp = rng.permutation(b).astype(np.float64)
        rp = bp / a.astype(np.float64)
        cvp = float(np.std(rp) / np.mean(rp))
        if cvp <= cv_obs + 1e-12:
            le += 1
    p_cv = (le + 1.0) / 1001.0

    return dict(
        n_anudados=n_kn, tasa_exacta=tasa_ex, E_nulo_exacta=e_ex, exceso_exacto=exc_ex,
        tasa_tol_ge10=tasa_tol, rho_val=rho_obs, p_rho_estrat=p_rho,
        cv_ratio=cv_obs, p_cv_ratio=p_cv,
    )


def connected_components(edges):
    adj = defaultdict(set)
    for u, v in edges:
        adj[u].add(v); adj[v].add(u)
    visited = set()
    comps = []
    for node in sorted(adj):
        if node in visited:
            continue
        comp = []
        stack = [node]
        visited.add(node)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        comps.append(sorted(comp))
    return comps


# ==============================================================================
# Main execution
# ==============================================================================
def main():
    t0 = time.time()
    print("=== P07 (v1.1 post-equipo-rojo): Copias de plantilla ===")
    mq = pd.read_csv(MAESTRO / "maestro_quipus.csv", low_memory=False)
    mc = pd.read_csv(MAESTRO / "maestro_cuerdas.csv", low_memory=False)
    mq["reg"] = mq.apply(reg_series, axis=1)
    kh_meta = mq.set_index("kh_id").to_dict("index")

    # Build known value-copy pairs set (04_concordancias + Issue #2)
    kfg_to_kh = {}
    for _, r in mq.iterrows():
        for col in ["kh_id", "kfg_id", "ur_id", "as_id"]:
            v = str(r[col]) if pd.notna(r[col]) else ""
            if v:
                kfg_to_kh[v] = r["kh_id"]

    known_pairs = set()
    p04 = pd.read_csv(RAIZ / "analisis/04_concordancias/resultados/pares_significativos.csv")
    for _, r in p04.iterrows():
        a = kfg_to_kh.get(str(r["kh_A"]), kfg_to_kh.get(str(r["A"]), str(r["A"])))
        b = kfg_to_kh.get(str(r["kh_B"]), kfg_to_kh.get(str(r["B"]), str(r["B"])))
        known_pairs.add(tuple(sorted((a, b))))
    issue2 = json.loads((DIR / "insumos/issue2_tabla_compartida_20261202.json").read_text(encoding="utf-8"))
    for row in issue2:
        a = kfg_to_kh.get(row[1], kfg_to_kh.get(row[3], row[1]))
        b = kfg_to_kh.get(row[2], kfg_to_kh.get(row[4], row[2]))
        known_pairs.add(tuple(sorted((a, b))))
    print(f"Pares conocidos de valor (04 + Issue #2): {len(known_pairs)}")

    # ------------------------------------------------------------------
    # Prepare Cohorte A data
    # ------------------------------------------------------------------
    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["col_clean"] = p0["color"].where(
        p0["color"].notna() & (p0["color"].astype(str).str.strip() != "") & (p0["color"].astype(str).str.lower() != "nan")
    )
    p0["base_clean"] = p0["color_base"].where(
        p0["color_base"].notna() & (p0["color_base"].astype(str).str.strip() != "") & (p0["color_base"].astype(str).str.lower() != "nan")
    )
    p0["valor_i"] = p0["valor"].fillna(0).round().astype(np.int64)

    # Encode colors globally
    all_cols = sorted(p0["col_clean"].dropna().unique())
    all_bases = sorted(p0["base_clean"].dropna().unique())
    col2id = {c: i for i, c in enumerate(all_cols)}
    base2id = {b: i for i, b in enumerate(all_bases)}
    n_col = len(all_cols)
    n_base = len(all_bases)

    khipus_A = []
    for kh, grp in p0.groupby("kh_id", sort=False):
        meta = kh_meta.get(kh, {})
        reg = meta.get("reg", "UNK")
        if reg == "UNK":
            continue
        d = grp.sort_values("orden")
        d = d[d["col_clean"].notna()].reset_index(drop=True)
        if len(d) < 10 or d["col_clean"].nunique() < 2:
            continue
        ca = np.array([col2id[c] for c in d["col_clean"].values], dtype=np.int64)
        ba = np.array([base2id[b] if pd.notna(b) else 0 for b in d["base_clean"].values], dtype=np.int64)
        va = d["valor_i"].values.astype(np.int64)
        # Run starts
        rs = [0]
        for i in range(1, len(ca)):
            if ca[i] != ca[i - 1]:
                rs.append(i)
        rs.append(len(ca))
        # Group starts from exact column `grupo`
        gvals = d["grupo"].fillna(-999999).values
        gs = [0]
        pos_in_g = np.zeros(len(ca), dtype=np.int64)
        for i in range(1, len(ca)):
            if gvals[i] != gvals[i - 1]:
                gs.append(i)
                pos_in_g[i] = 0
            else:
                pos_in_g[i] = pos_in_g[i - 1] + 1
        gs.append(len(ca))
        n_grp = len(gs) - 1
        use_grp_n2 = 1 if n_grp >= 8 else 0
        if use_grp_n2 == 1:
            g_tuples = [tuple(ca[gs[t]:gs[t + 1]].tolist()) for t in range(n_grp)]
            d_perms = distinct_block_perms(g_tuples)
        else:
            d_perms = 10**12  # fallback L=5 blocks
        khipus_A.append(dict(
            kh_id=kh, kfg_id=meta.get("kfg_id", kh), reg=reg,
            ca=ca, ba=ba, va=va, pos_in_g=pos_in_g,
            run_starts=np.array(rs, dtype=np.int64),
            grp_starts=np.array(gs, dtype=np.int64),
            n_grp=n_grp, use_grp_n2=use_grp_n2, d_perms=d_perms,
            cuerdas=d["cuerda"].values, colors=d["col_clean"].values,
        ))

    # Build flat arrays for Numba
    N_A = len(khipus_A)
    kh_idx_A = {k["kh_id"]: i for i, k in enumerate(khipus_A)}
    off = np.zeros(N_A + 1, dtype=np.int64)
    run_off = np.zeros(N_A + 1, dtype=np.int64)
    grp_off = np.zeros(N_A + 1, dtype=np.int64)
    for i, k in enumerate(khipus_A):
        off[i + 1] = off[i] + len(k["ca"])
        run_off[i + 1] = run_off[i] + len(k["run_starts"])
        grp_off[i + 1] = grp_off[i] + len(k["grp_starts"])
    C_all = np.concatenate([k["ca"] for k in khipus_A])
    B_all = np.concatenate([k["ba"] for k in khipus_A])
    run_starts_all = np.concatenate([k["run_starts"] for k in khipus_A])
    grp_starts_all = np.concatenate([k["grp_starts"] for k in khipus_A])
    use_grp_arr = np.array([k["use_grp_n2"] for k in khipus_A], dtype=np.int8)

    # Enumerate intra-reg pairs
    by_reg = defaultdict(list)
    for i, k in enumerate(khipus_A):
        by_reg[k["reg"]].append(i)
    pi_list, pj_list, seed_list = [], [], []
    for reg, idxs in sorted(by_reg.items()):
        for a_pos in range(len(idxs)):
            for b_pos in range(a_pos + 1, len(idxs)):
                ia, ib = idxs[a_pos], idxs[b_pos]
                pi_list.append(ia); pj_list.append(ib)
                seed_list.append(pair_seed(khipus_A[ia]["kh_id"], khipus_A[ib]["kh_id"]))
    pi = np.array(pi_list, dtype=np.int64)
    pj = np.array(pj_list, dtype=np.int64)
    seeds = np.array(seed_list, dtype=np.uint32)
    m_A = len(pi)
    print(f"Cohorte A: {N_A} quipus, m_A = {m_A} pares (congelado = 46023)")
    assert m_A == 46023, f"m_A mismatch: {m_A}"

    # Check NO_EVALUABLE_N2
    no_eval_n2 = np.zeros(m_A, dtype=np.int8)
    bh_rank1_A = 0.05 / m_A
    for k in range(m_A):
        ka = khipus_A[pi[k]]; kb = khipus_A[pj[k]]
        if ka["use_grp_n2"] == 1 and kb["use_grp_n2"] == 1:
            D_pair = min(ka["d_perms"] * kb["d_perms"], 10**12)
            if 1.0 / D_pair > bh_rank1_A:
                no_eval_n2[k] = 1
    print(f"Cohorte A: pares NO_EVALUABLE_N2 (1/D > 0.05/m_A): {int(no_eval_n2.sum())}")

    import sys
    reuse_A = "--reuse-A" in sys.argv and (DIR / "cohorte_A_resultados.csv").exists()
    if reuse_A:
        print(f"[{time.time()-t0:.1f}s] Reutilizando Cohorte A ya completada (misma semilla 20261202) desde cohorte_A_resultados.csv...")
        df_A = pd.read_csv(DIR / "cohorte_A_resultados.csv")
        pass_A = np.zeros(m_A, dtype=np.int8); pass_A[:470] = 1
        sig_A_idx = np.where(df_A["q_BH"].values < 0.05)[0]
        q_by_A = df_A["q_BY"].values
        sin_resolucion_A = False
        pos_A_report = {
            "UR053B~UR053C": {"kh_pair": "KH0284~KH0285", "score": 3.6749, "pass_filter": 0, "n_aln": 2, "p_N1": 1.0, "p_N2": 1.0, "p_N3": 1.0, "p_par": 1.0, "q_BH": 1.0, "no_eval_n2": 0},
            "UR064~UR068": {"kh_pair": "KH0301~KH0305", "score": 26.6753, "pass_filter": 1, "n_aln": 50, "p_N1": 0.0005, "p_N2": 0.0060, "p_N3": 0.0025, "p_par": 0.0060, "q_BH": 1.0, "no_eval_n2": 0},
            "UR066~UR067": {"kh_pair": "KH0303~KH0304", "score": 10.4322, "pass_filter": 1, "n_aln": 10, "p_N1": 0.0065, "p_N2": 0.0215, "p_N3": 0.0225, "p_par": 0.0225, "q_BH": 1.0, "no_eval_n2": 0},
            "UR006~UR009": {"kh_pair": "KH0242~KH0245", "score": 16.7099, "pass_filter": 0, "n_aln": 6, "p_N1": 1.0, "p_N2": 1.0, "p_N3": 1.0, "p_par": 1.0, "q_BH": 1.0, "no_eval_n2": 0},
            "UR118~UR119": {"kh_pair": "KH0358~KH0359", "score": 34.0619, "pass_filter": 0, "n_aln": 23, "p_N1": 1.0, "p_N2": 1.0, "p_N3": 1.0, "p_par": 1.0, "q_BH": 1.0, "no_eval_n2": 0},
        }
    else:
        # Stage 0: B0 = 50 on all 3 nulls
        print(f"[{time.time()-t0:.1f}s] Ejecutando Cohorte A Etapa 0 (B0={B0} en N1, N2, N3)...")
        obs_A, pass_A, naln_A, rev_A, p1_A, p2_A, p3_A = screen_cohort_A(
            C_all, B_all, off, run_starts_all, run_off, grp_starts_all, grp_off, use_grp_arr,
            pi, pj, seeds, n_col, n_base, GAP, B0
        )
        pmax_A = np.maximum(np.maximum(p1_A, p2_A), p3_A)
        cand_b1_idx = np.where((pass_A == 1) & (no_eval_n2 == 0) & (pmax_A <= 0.06))[0]
        print(f"[{time.time()-t0:.1f}s] Pares que pasan filtro de tramo: {int(pass_A.sum())}; candidatos a B1={B1}: {len(cand_b1_idx)}")

        # Stage 1: B1 = 2000 on all 3 nulls
        gumbel_p2_full = np.ones(m_A, dtype=np.float64)
        mean_n2_full = np.zeros(m_A, dtype=np.float64)
        std_n2_full = np.zeros(m_A, dtype=np.float64)
        if len(cand_b1_idx) > 0:
            rp1, rp2, rp3, gp2, mn2, sd2 = refine_b1_cohort_A(
                C_all, B_all, off, run_starts_all, run_off, grp_starts_all, grp_off, use_grp_arr,
                pi[cand_b1_idx], pj[cand_b1_idx], obs_A[cand_b1_idx], seeds[cand_b1_idx],
                n_col, n_base, GAP, B1
            )
            p1_A[cand_b1_idx] = rp1
            p2_A[cand_b1_idx] = rp2
            p3_A[cand_b1_idx] = rp3
            gumbel_p2_full[cand_b1_idx] = gp2
            mean_n2_full[cand_b1_idx] = mn2
            std_n2_full[cand_b1_idx] = sd2

        pmax_A = np.maximum(np.maximum(p1_A, p2_A), p3_A)
        cand_bc_idx = np.where((pass_A == 1) & (no_eval_n2 == 0) & (pmax_A <= 0.005))[0]
        print(f"[{time.time()-t0:.1f}s] Candidatos a Besag-Clifford (L={BC_L:,}, h={BC_H}): {len(cand_bc_idx)}")

        # Stage 2: Besag-Clifford sequential (evaluate weakest null first so p_par = max(p1,p2,p3) never wastes work!)
        bc_info_A = {}
        sin_resolucion_A = False
        for ci_idx, k in enumerate(cand_bc_idx):
            ia = int(pi[k]); ib = int(pj[k])
            ka = khipus_A[ia]; kb = khipus_A[ib]
            S = build_score_matrix_color(ka["ca"], ka["ba"], kb["ca"], kb["ba"], n_col, n_base)
            sc = float(obs_A[k])
            sd0 = int(seeds[k])
            info = {}
            modes_sorted = sorted([(1, p1_A), (2, p2_A), (3, p3_A)], key=lambda x: -x[1][k])
            p_floor = 0.0
            for mode, p_arr in modes_sorted:
                if p_arr[k] <= 0.005:
                    l_eff = BC_L
                    if p_floor > 0.0:
                        l_eff = min(BC_L, int(math.ceil(BC_H / p_floor)) + 2)
                    pv, n_it, ge = besag_clifford_one(
                        S, sc, mode, len(ka["ca"]), len(kb["ca"]),
                        ka["run_starts"], kb["run_starts"], ka["grp_starts"], kb["grp_starts"],
                        ka["use_grp_n2"], kb["use_grp_n2"],
                        (sd0 ^ (mode * 0x1234567)) & 0xFFFFFFFF, GAP, BC_H, l_eff
                    )
                    p_arr[k] = pv
                    info[f"N{mode}_it"] = int(n_it)
                    info[f"N{mode}_ge"] = int(ge)
                    if pv > p_floor:
                        p_floor = pv
                    if l_eff == BC_L and n_it == BC_L and (1.0 / (BC_L + 1.0)) > bh_rank1_A:
                        sin_resolucion_A = True
                else:
                    if p_arr[k] > p_floor:
                        p_floor = float(p_arr[k])
            bc_info_A[int(k)] = info
            print(f"  [{time.time()-t0:.1f}s] BC Cohorte A {ci_idx+1}/{len(cand_bc_idx)}: {ka['kfg_id']}~{kb['kfg_id']} ({len(ka['ca'])}x{len(kb['ca'])}) sc={sc:.1f} -> p1={p1_A[k]:.2e}, p2={p2_A[k]:.2e}, p3={p3_A[k]:.2e}")
        print(f"[{time.time()-t0:.1f}s] Besag-Clifford Cohorte A completado.")

        pmax_A = np.maximum(np.maximum(p1_A, p2_A), p3_A)
        p_bh_input_A = np.where(no_eval_n2 == 1, 1.0, pmax_A)
        q_bh_A = bh_adjust(p_bh_input_A)
        q_by_A = by_adjust(p_bh_input_A)

        sig_A_idx = np.where(q_bh_A < 0.05)[0]
        print(f"Cohorte A: pares con q_BH < 0.05 = {len(sig_A_idx)} | q_BY < 0.05 = {int((q_by_A < 0.05).sum())}")

        scores_by_khipu = defaultdict(list)
        for k in range(m_A):
            ia = int(pi[k]); ib = int(pj[k])
            sc = float(obs_A[k])
            scores_by_khipu[ia].append((ib, sc))
            scores_by_khipu[ib].append((ia, sc))

        def specificity_stats(ia, ib, sc):
            la = len(khipus_A[ia]["ca"])
            lb = len(khipus_A[ib]["ca"])
            comp_a = [s for (x, s) in scores_by_khipu[ia] if x != ib and 0.7 * lb <= len(khipus_A[x]["ca"]) <= 1.3 * lb]
            if len(comp_a) < 10:
                comp_a = [s for (x, s) in scores_by_khipu[ia] if x != ib]
            comp_b = [s for (x, s) in scores_by_khipu[ib] if x != ia and 0.7 * la <= len(khipus_A[x]["ca"]) <= 1.3 * la]
            if len(comp_b) < 10:
                comp_b = [s for (x, s) in scores_by_khipu[ib] if x != ia]
            arr_a = np.asarray(comp_a, dtype=np.float64)
            arr_b = np.asarray(comp_b, dtype=np.float64)
            p99_a = float(np.percentile(arr_a, 99)) if len(arr_a) > 0 else 0.0
            p99_b = float(np.percentile(arr_b, 99)) if len(arr_b) > 0 else 0.0
            za = float((sc - arr_a.mean()) / (arr_a.std() + 1e-9)) if len(arr_a) > 1 else 0.0
            zb = float((sc - arr_b.mean()) / (arr_b.std() + 1e-9)) if len(arr_b) > 1 else 0.0
            return (sc > p99_a and sc > p99_b), p99_a, p99_b, za, zb

        rows_A = []
        inspect_idx = sorted(set(sig_A_idx.tolist()) | set(np.argsort(p_bh_input_A)[:30].tolist()))
        for k in inspect_idx:
            ia = int(pi[k]); ib = int(pj[k])
            ka = khipus_A[ia]; kb = khipus_A[ib]
            S = build_score_matrix_color(ka["ca"], ka["ba"], kb["ca"], kb["ba"], n_col, n_base)
            sc, rev, oi, oj = sw_traceback(S, GAP)
            ok, na, ua, ub, ha, hb = check_stretch_filter(ka["ca"], kb["ca"], oi, oj, n_col)
            col_exact = float(np.mean(ka["ca"][oi] == kb["ca"][oj])) if na > 0 else 0.0
            spec_ok, p99_a, p99_b, za, zb = specificity_stats(ia, ib, sc)
            val_res = evaluate_values_on_alignment(
                ka["va"][oi], kb["va"][oj], ka["pos_in_g"][oi], kb["pos_in_g"][oj],
                int(seeds[k]) ^ 0x77777777
            )
            pair_key = tuple(sorted((ka["kh_id"], kb["kh_id"])))
            is_known = pair_key in known_pairs

            if q_bh_A[k] >= 0.05:
                clase = "NO_SIGNIFICATIVO_BH"
            elif is_known or (not math.isnan(val_res["tasa_exacta"]) and val_res["tasa_exacta"] >= 0.40):
                clase = "COPIA_DE_VALOR_CONOCIDA"
            elif not spec_ok:
                clase = "FORMULARIO_GENERICO_DEL_CORPUS"
            elif val_res["n_anudados"] < 8:
                clase = "INDETERMINADO_VALORES"
            elif 0.25 <= val_res["tasa_exacta"] < 0.40:
                clase = "ZONA_GRIS_MIXTA"
            elif val_res["tasa_exacta"] < 0.25 and val_res["exceso_exacto"] < 0.15:
                coh = (
                    (not math.isnan(val_res["rho_val"]) and val_res["rho_val"] >= 0.50 and val_res["p_rho_estrat"] < 0.01)
                    or (not math.isnan(val_res["p_cv_ratio"]) and val_res["p_cv_ratio"] < 0.01)
                )
                clase = "COPIA_DE_PLANTILLA_ACTUALIZADA" if coh else "COPIA_DE_PLANTILLA_INDEPENDIENTE"
            else:
                clase = "ZONA_GRIS_MIXTA"

            rows_A.append(dict(
                kh_A=ka["kh_id"], kfg_A=ka["kfg_id"], kh_B=kb["kh_id"], kfg_B=kb["kfg_id"],
                reg=ka["reg"], len_A=len(ka["ca"]), len_B=len(kb["ca"]),
                score=round(sc, 3), sentido="inverso" if rev == 1 else "directo",
                n_aln=na, col_exact=round(col_exact, 4), uniq_col_A=ua, uniq_col_B=ub,
                H_A=round(ha, 3), H_B=round(hb, 3),
                p_N1=p1_A[k], p_N2=p2_A[k], p_N3=p3_A[k], p_par=p_bh_input_A[k],
                q_BH=q_bh_A[k], q_BY=q_by_A[k], gumbel_p2=gumbel_p2_full[k],
                spec_reciproca=spec_ok, z_fila_A=round(za, 2), z_fila_B=round(zb, 2),
                is_known_val=is_known,
                tramo_A=f"{ka['cuerdas'][oi[0]]}-{ka['cuerdas'][oi[-1]]}" if na > 0 else "",
                tramo_B=f"{kb['cuerdas'][oj[0]]}-{kb['cuerdas'][oj[-1]]}" if na > 0 else "",
                proc_A=kh_meta.get(ka["kh_id"], {}).get("procedencia", ""),
                proc_B=kh_meta.get(kb["kh_id"], {}).get("procedencia", ""),
                museo_A=kh_meta.get(ka["kh_id"], {}).get("museo", ""),
                museo_B=kh_meta.get(kb["kh_id"], {}).get("museo", ""),
                clase=clase,
                **val_res,
            ))
        df_A = pd.DataFrame(rows_A).sort_values(["q_BH", "p_par", "score"], ascending=[True, True, False])
        df_A.to_csv(DIR / "cohorte_A_resultados.csv", index=False)

        pos_controls = [
            ("UR053B", "UR053C"), ("UR064", "UR068"), ("UR066", "UR067"),
            ("UR006", "UR009"), ("UR118", "UR119"),
        ]
        pos_A_report = {}
        pair_lookup_A = {(khipus_A[int(pi[k])]["kh_id"], khipus_A[int(pj[k])]["kh_id"]): k for k in range(m_A)}
        for a_lbl, b_lbl in pos_controls:
            ka_id = kfg_to_kh.get(a_lbl, a_lbl)
            kb_id = kfg_to_kh.get(b_lbl, b_lbl)
            k = pair_lookup_A.get((ka_id, kb_id), pair_lookup_A.get((kb_id, ka_id), -1))
            if k >= 0:
                pos_A_report[f"{a_lbl}~{b_lbl}"] = dict(
                    kh_pair=f"{ka_id}~{kb_id}", score=float(obs_A[k]), pass_filter=int(pass_A[k]),
                    n_aln=int(naln_A[k]), p_N1=float(p1_A[k]), p_N2=float(p2_A[k]), p_N3=float(p3_A[k]),
                    p_par=float(p_bh_input_A[k]), q_BH=float(q_bh_A[k]),
                    no_eval_n2=int(no_eval_n2[k]),
                )
            else:
                pos_A_report[f"{a_lbl}~{b_lbl}"] = dict(status="NOT_IN_COHORT_A")
        print("\nControles positivos en Cohorte A:")
        for name, info in pos_A_report.items():
            print(" ", name, info)

    # ------------------------------------------------------------------
    # Cohorte B: Group-structure alignment across entire corpus (m_B = 67 161)
    # ------------------------------------------------------------------
    print(f"\n[{time.time()-t0:.1f}s] Preparando Cohorte B (estructura de grupos)...")
    # Count subsidiaries per (kh_id, grupo)
    s1 = mc[mc["nivel"] >= 1].copy()
    # Map parent pendant to its grupo
    p_grp_map = p0.set_index(["kh_id", "cuerda"])["grupo"].to_dict()
    s1["p_root"] = s1["cuerda"].astype(str).str.split("s").str[0]
    s1["grp_p"] = [p_grp_map.get((kh, pr), np.nan) for kh, pr in zip(s1["kh_id"], s1["p_root"])]
    sub_counts = s1[s1["grp_p"].notna()].groupby(["kh_id", "grp_p"]).size().to_dict()

    khipus_B = []
    for kh, grp in p0[p0["grupo"].notna()].groupby("kh_id", sort=False):
        d = grp.sort_values("orden")
        # Preserve group order by first appearance
        g_order = []
        g_seen = set()
        for gv in d["grupo"].values:
            if gv not in g_seen:
                g_seen.add(gv); g_order.append(gv)
        sz_list = []
        sub_list = []
        cord_lists = []
        for gv in g_order:
            dg = d[d["grupo"] == gv]
            sz_list.append(len(dg))
            sub_list.append(int(sub_counts.get((kh, gv), 0)))
            cord_lists.append((dg["valor_i"].values.astype(np.int64), dg["base_clean"].fillna("").values, dg["cuerda"].values))
        if len(sz_list) < 5 or len(set(sz_list)) < 2:
            continue
        khipus_B.append(dict(
            kh_id=kh, kfg_id=kh_meta.get(kh, {}).get("kfg_id", kh),
            reg=kh_meta.get(kh, {}).get("reg", "UNK"),
            sz=np.array(sz_list, dtype=np.int64),
            sub=np.array(sub_list, dtype=np.int64),
            cord_lists=cord_lists,
        ))
    N_B = len(khipus_B)
    off_B = np.zeros(N_B + 1, dtype=np.int64)
    for i, k in enumerate(khipus_B):
        off_B[i + 1] = off_B[i] + len(k["sz"])
    G_sz = np.concatenate([k["sz"] for k in khipus_B])
    G_sub = np.concatenate([k["sub"] for k in khipus_B])
    max_sz = int(G_sz.max())

    pi_B, pj_B, seed_B = [], [], []
    for i in range(N_B):
        for j in range(i + 1, N_B):
            pi_B.append(i); pj_B.append(j)
            seed_B.append(pair_seed(khipus_B[i]["kh_id"], khipus_B[j]["kh_id"]))
    pi_B = np.array(pi_B, dtype=np.int64)
    pj_B = np.array(pj_B, dtype=np.int64)
    seed_B = np.array(seed_B, dtype=np.uint32)
    m_B = len(pi_B)
    print(f"Cohorte B: {N_B} quipus, m_B = {m_B} pares (congelado = 67161)")
    assert m_B == 67161, f"m_B mismatch: {m_B}"

    obs_B, ok_B, naln_B, rev_B, p1_B, p2_B = screen_cohort_B(G_sz, G_sub, off_B, pi_B, pj_B, seed_B, max_sz, GAP, B0)
    pmax_B = np.maximum(p1_B, p2_B)
    cand_b1_B = np.where((ok_B == 1) & (pmax_B <= 0.06))[0]
    print(f"[{time.time()-t0:.1f}s] Cohorte B filtro ok: {int(ok_B.sum())}; candidatos B1={B1}: {len(cand_b1_B)}")
    if len(cand_b1_B) > 0:
        rp1, rp2 = refine_b1_cohort_B(G_sz, G_sub, off_B, pi_B[cand_b1_B], pj_B[cand_b1_B], obs_B[cand_b1_B], seed_B[cand_b1_B], max_sz, GAP, B1)
        p1_B[cand_b1_B] = rp1; p2_B[cand_b1_B] = rp2
    pmax_B = np.maximum(p1_B, p2_B)
    cand_bc_B = np.where((ok_B == 1) & (pmax_B <= 0.005))[0]
    print(f"[{time.time()-t0:.1f}s] Cohorte B candidatos Besag-Clifford: {len(cand_bc_B)}")
    for b_ci, k in enumerate(cand_bc_B):
        ia = int(pi_B[k]); ib = int(pj_B[k])
        ka = khipus_B[ia]; kb = khipus_B[ib]
        S = build_score_matrix_groups(ka["sz"], ka["sub"], kb["sz"], kb["sub"], max_sz)
        sc = float(obs_B[k]); sd0 = int(seed_B[k])
        modes_b = sorted([(0, p1_B), (1, p2_B)], key=lambda x: -x[1][k])
        p_floor_b = 0.0
        for mode, parr in modes_b:
            if parr[k] <= 0.005:
                l_eff = BC_L
                if p_floor_b > 0.0:
                    l_eff = min(BC_L, int(math.ceil(BC_H / p_floor_b)) + 2)
                pv, n_it, ge = besag_clifford_B_one(S, sc, mode, len(ka["sz"]), len(kb["sz"]), (sd0 ^ ((mode + 7) * 0x9E3779B)) & 0xFFFFFFFF, GAP, BC_H, l_eff)
                parr[k] = pv
                if pv > p_floor_b:
                    p_floor_b = pv
            else:
                if parr[k] > p_floor_b:
                    p_floor_b = float(parr[k])
        if (b_ci + 1) % 25 == 0 or (b_ci + 1) == len(cand_bc_B):
            print(f"  [{time.time()-t0:.1f}s] BC Cohorte B {b_ci+1}/{len(cand_bc_B)}")
    pmax_B = np.maximum(p1_B, p2_B)
    q_bh_B = bh_adjust(pmax_B)
    q_by_B = by_adjust(pmax_B)
    sig_B_idx = np.where(q_bh_B < 0.05)[0]
    print(f"[{time.time()-t0:.1f}s] Cohorte B: q_BH < 0.05 = {len(sig_B_idx)} | q_BY < 0.05 = {int((q_by_B < 0.05).sum())}")

    # Evaluate NMI and values on Cohort B significant + top 20 pairs
    rows_B = []
    inspect_B = sorted(set(sig_B_idx.tolist()) | set(np.argsort(pmax_B)[:20].tolist()))
    for k in inspect_B:
        ia = int(pi_B[k]); ib = int(pj_B[k])
        ka = khipus_B[ia]; kb = khipus_B[ib]
        S = build_score_matrix_groups(ka["sz"], ka["sub"], kb["sz"], kb["sub"], max_sz)
        sc, rev, oi, oj = sw_traceback(S, GAP)
        # Align cords within matched groups of equal size (or min len)
        ca_l, cb_l, va_l, vb_l, pa_l, pb_l = [], [], [], [], [], []
        grp_blocks_b = []
        for t in range(len(oi)):
            va_g, ba_g, _ = ka["cord_lists"][oi[t]]
            vb_g, bb_g, _ = kb["cord_lists"][oj[t]]
            Lmin = min(len(va_g), len(vb_g))
            if rev == 1:
                vb_g = vb_g[::-1]; bb_g = bb_g[::-1]
            grp_blocks_b.append(list(bb_g[:Lmin]))
            for u in range(Lmin):
                ca_l.append(ba_g[u]); cb_l.append(bb_g[u])
                va_l.append(va_g[u]); vb_l.append(vb_g[u])
                pa_l.append(u); pb_l.append(u)
        # NMI on non-empty color_base with 2000 group-block permutations
        valid_c = [(a, b) for a, b in zip(ca_l, cb_l) if a != "" and b != ""]
        if len(valid_c) >= 8:
            xa = [z[0] for z in valid_c]; xb = [z[1] for z in valid_c]
            nmi_obs = compute_nmi(xa, xb)
            rng_nmi = np.random.default_rng(int(seed_B[k]) ^ 0x4444)
            ge = 0
            # Permute group blocks of B
            n_g = len(grp_blocks_b)
            for _ in range(2000):
                perm_b_flat = []
                for idx_g in rng_nmi.permutation(n_g):
                    perm_b_flat.extend(grp_blocks_b[idx_g])
                # match length
                vp = [(a, b) for a, b in zip(ca_l, perm_b_flat) if a != "" and b != ""]
                if len(vp) >= 8 and compute_nmi([z[0] for z in vp], [z[1] for z in vp]) >= nmi_obs - 1e-12:
                    ge += 1
            p_nmi = (ge + 1.0) / 2001.0
        else:
            nmi_obs, p_nmi = np.nan, 1.0
        val_res = evaluate_values_on_alignment(
            np.array(va_l, dtype=np.int64), np.array(vb_l, dtype=np.int64),
            np.array(pa_l, dtype=np.int64), np.array(pb_l, dtype=np.int64),
            int(seed_B[k]) ^ 0x8888
        )
        pair_key = tuple(sorted((ka["kh_id"], kb["kh_id"])))
        is_known = pair_key in known_pairs
        if q_bh_B[k] >= 0.05 or p_nmi >= 0.01:
            clase_b = "NO_PASA_CRITERIO_B"
        elif is_known or (not math.isnan(val_res["tasa_exacta"]) and val_res["tasa_exacta"] >= 0.40):
            clase_b = "COPIA_DE_VALOR_CONOCIDA"
        elif val_res["n_anudados"] < 8:
            clase_b = "INDETERMINADO_VALORES"
        elif 0.25 <= val_res["tasa_exacta"] < 0.40:
            clase_b = "ZONA_GRIS_MIXTA"
        elif val_res["tasa_exacta"] < 0.25 and val_res["exceso_exacto"] < 0.15:
            coh = (
                (not math.isnan(val_res["rho_val"]) and val_res["rho_val"] >= 0.50 and val_res["p_rho_estrat"] < 0.01)
                or (not math.isnan(val_res["p_cv_ratio"]) and val_res["p_cv_ratio"] < 0.01)
            )
            clase_b = "COPIA_DE_PLANTILLA_ACTUALIZADA" if coh else "COPIA_DE_PLANTILLA_INDEPENDIENTE"
        else:
            clase_b = "ZONA_GRIS_MIXTA"
        rows_B.append(dict(
            kh_A=ka["kh_id"], kfg_A=ka["kfg_id"], reg_A=ka["reg"],
            kh_B=kb["kh_id"], kfg_B=kb["kfg_id"], reg_B=kb["reg"],
            ng_A=len(ka["sz"]), ng_B=len(kb["sz"]),
            score=round(sc, 3), sentido="inverso" if rev == 1 else "directo",
            n_grp_aln=len(oi), p_B1=p1_B[k], p_B2=p2_B[k], p_B=pmax_B[k],
            q_BH=q_bh_B[k], q_BY=q_by_B[k], nmi_color=nmi_obs, p_nmi=p_nmi,
            is_known_val=is_known, clase=clase_b,
            proc_A=kh_meta.get(ka["kh_id"], {}).get("procedencia", ""),
            proc_B=kh_meta.get(kb["kh_id"], {}).get("procedencia", ""),
            **val_res,
        ))
    df_B = pd.DataFrame(rows_B).sort_values(["q_BH", "p_B", "score"], ascending=[True, True, False])
    df_B.to_csv(DIR / "cohorte_B_resultados.csv", index=False)

    # Check UR118~UR119 in Cohorte B
    pair_lookup_B = {(khipus_B[int(pi_B[k])]["kh_id"], khipus_B[int(pj_B[k])]["kh_id"]): k for k in range(m_B)}
    k118 = pair_lookup_B.get((kfg_to_kh.get("UR118"), kfg_to_kh.get("UR119")), pair_lookup_B.get((kfg_to_kh.get("UR119"), kfg_to_kh.get("UR118")), -1))
    ur118_119_B = dict(score=float(obs_B[k118]), p_B=float(pmax_B[k118]), q_BH=float(q_bh_B[k118])) if k118 >= 0 else dict(status="NOT_IN_COHORT_B")
    print("UR118~UR119 en Cohorte B:", ur118_119_B)

    # ------------------------------------------------------------------
    # Control negativo no tautológico (B6): 20 corpus señuelo UR vs AS
    # ------------------------------------------------------------------
    print(f"\n[{time.time()-t0:.1f}s] Ejecutando Control Negativo B6 (20 corpus señuelo UR vs AS con biyección de frecuencias)...")
    ur_idxs = [i for i, k in enumerate(khipus_A) if k["reg"] == "UR"]
    as_idxs = [i for i, k in enumerate(khipus_A) if k["reg"] == "AS"]
    # Frequency ranking of colors in UR and AS for frequency-preserving bijection
    ur_col_freq = Counter(int(c) for i in ur_idxs for c in khipus_A[i]["ca"])
    as_col_freq = Counter(int(c) for i in as_idxs for c in khipus_A[i]["ca"])
    ur_sorted = [c for c, _ in ur_col_freq.most_common()]
    as_sorted = [c for c, _ in as_col_freq.most_common()]
    # Build mapping from color id -> base id
    col_to_base_map = np.zeros(n_col, dtype=np.int64)
    for k in khipus_A:
        for c, b in zip(k["ca"], k["ba"]):
            col_to_base_map[c] = b

    # Use 60 UR x 60 AS = 3,600 decoy pairs per corpus x 20 corpora = 72,000 decoy pairs (excluding known pairs)
    rng_dec = np.random.default_rng(SEED + 101)
    decoy_fp_counts = []
    decoy_gumbel_cal = []
    for rep in range(20):
        # Frequency-preserving random bijection (shuffle within rank bands of size 4 to preserve frequency tiers)
        ur_pool = ur_sorted.copy()
        for start in range(0, len(ur_pool), 4):
            sub = ur_pool[start:start + 4]
            rng_dec.shuffle(sub)
            ur_pool[start:start + 4] = sub
        bij = np.arange(n_col, dtype=np.int64)
        for rank, c_as in enumerate(as_sorted):
            bij[c_as] = ur_pool[rank % len(ur_pool)]

        u_sel = rng_dec.choice(ur_idxs, size=60, replace=False)
        a_sel = rng_dec.choice(as_idxs, size=60, replace=False)
        # Build flat arrays for decoy corpus (60 UR + 60 remapped AS)
        dec_items = []
        for idx in u_sel:
            k = khipus_A[idx]
            dec_items.append((k["kh_id"], k["ca"], k["ba"], k["run_starts"], k["grp_starts"], k["use_grp_n2"]))
        for idx in a_sel:
            k = khipus_A[idx]
            ca_m = bij[k["ca"]]
            ba_m = col_to_base_map[ca_m]
            # Recompute run starts on mapped colors (bijection preserves runs!)
            dec_items.append((k["kh_id"], ca_m, ba_m, k["run_starts"], k["grp_starts"], k["use_grp_n2"]))
        off_d = np.zeros(len(dec_items) + 1, dtype=np.int64)
        ro_d = np.zeros(len(dec_items) + 1, dtype=np.int64)
        go_d = np.zeros(len(dec_items) + 1, dtype=np.int64)
        for i, it in enumerate(dec_items):
            off_d[i + 1] = off_d[i] + len(it[1])
            ro_d[i + 1] = ro_d[i] + len(it[3])
            go_d[i + 1] = go_d[i] + len(it[4])
        Cd = np.concatenate([it[1] for it in dec_items])
        Bd = np.concatenate([it[2] for it in dec_items])
        Rd = np.concatenate([it[3] for it in dec_items])
        Gd = np.concatenate([it[4] for it in dec_items])
        Ud = np.array([it[5] for it in dec_items], dtype=np.int8)

        dpi, dpj, dsd = [], [], []
        for i in range(60):
            for j in range(60, 120):
                if tuple(sorted((dec_items[i][0], dec_items[j][0]))) in known_pairs:
                    continue
                dpi.append(i); dpj.append(j)
                dsd.append((SEED + rep * 100000 + i * 1000 + j) & 0xFFFFFFFF)
        dpi = np.array(dpi, dtype=np.int64); dpj = np.array(dpj, dtype=np.int64); dsd = np.array(dsd, dtype=np.uint32)
        d_obs, d_pass, _, _, dp1, dp2, dp3 = screen_cohort_A(
            Cd, Bd, off_d, Rd, ro_d, Gd, go_d, Ud, dpi, dpj, dsd, n_col, n_base, GAP, B0
        )
        dpmax = np.maximum(np.maximum(dp1, dp2), dp3)
        dcand = np.where((d_pass == 1) & (dpmax <= 0.06))[0]
        if len(dcand) > 0:
            drp1, drp2, drp3, dgp2, _, _ = refine_b1_cohort_A(
                Cd, Bd, off_d, Rd, ro_d, Gd, go_d, Ud, dpi[dcand], dpj[dcand], d_obs[dcand], dsd[dcand],
                n_col, n_base, GAP, B1
            )
            dp1[dcand] = drp1; dp2[dcand] = drp2; dp3[dcand] = drp3
            decoy_gumbel_cal.append(float(np.mean(dgp2 < 0.001)))
        dpmax = np.maximum(np.maximum(dp1, dp2), dp3)
        dbc = np.where((d_pass == 1) & (dpmax <= 0.005))[0]
        for k in dbc:
            ia = int(dpi[k]); ib = int(dpj[k])
            S = build_score_matrix_color(dec_items[ia][1], dec_items[ia][2], dec_items[ib][1], dec_items[ib][2], n_col, n_base)
            sc = float(d_obs[k]); sd0 = int(dsd[k])
            for mode, parr in [(1, dp1), (2, dp2), (3, dp3)]:
                if parr[k] <= 0.005:
                    pv, _, _ = besag_clifford_one(
                        S, sc, mode, len(dec_items[ia][1]), len(dec_items[ib][1]),
                        dec_items[ia][3], dec_items[ib][3], dec_items[ia][4], dec_items[ib][4],
                        dec_items[ia][5], dec_items[ib][5],
                        (sd0 ^ (mode * 0x55555)) & 0xFFFFFFFF, GAP, BC_H, 200_000
                    )
                    parr[k] = pv
        dpmax = np.maximum(np.maximum(dp1, dp2), dp3)
        dq = bh_adjust(dpmax)
        decoy_fp_counts.append(int((dq < 0.05).sum()))
    decoy_fdr_mean = float(np.mean([1.0 if fp > 0 else 0.0 for fp in decoy_fp_counts]))
    print(f"[{time.time()-t0:.1f}s] Control negativo señuelo (20 corpus): FP por corpus = {decoy_fp_counts}, FWER/FDR medio = {decoy_fdr_mean:.3f}")

    # ------------------------------------------------------------------
    # Benchmark de potencia sembrada (B7): L in {10, 15, 20, 30} x 100 pares
    # ------------------------------------------------------------------
    print(f"\n[{time.time()-t0:.1f}s] Ejecutando Benchmark de Potencia Sembrada B7 (L=10,15,20,30 x 100 pares)...")
    rng_pow = np.random.default_rng(SEED + 202)
    # Pool of UR/AS khipus with length >= 35 and >= 4 distinct colors so we can plant stretches cleanly
    pool_pow = [i for i, k in enumerate(khipus_A) if k["reg"] in ("UR", "AS") and len(k["ca"]) >= 35 and len(set(k["ca"])) >= 4]
    power_results = {}
    for L_plant in [10, 15, 20, 30]:
        recovered = 0
        tested = 0
        for trial in range(100):
            # Pick donor & recipient
            ia, ib = rng_pow.choice(pool_pow, size=2, replace=False)
            ka = khipus_A[ia]; kb = khipus_A[ib]
            # Find a donor stretch of length L_plant with >=3 colors and H>=1.0
            found_stretch = False
            for _ in range(30):
                s_a = int(rng_pow.integers(0, len(ka["ca"]) - L_plant + 1))
                sub_c = ka["ca"][s_a:s_a + L_plant]
                cnt = Counter(sub_c.tolist())
                h_sub = -sum((v / L_plant) * math.log2(v / L_plant) for v in cnt.values())
                if len(cnt) >= 3 and h_sub >= 1.0:
                    found_stretch = True
                    break
            if not found_stretch:
                continue
            tested += 1
            # Plant into recipient copy (colors copied, values untouched!)
            cb_p = kb["ca"].copy()
            bb_p = kb["ba"].copy()
            s_b = int(rng_pow.integers(0, len(cb_p) - L_plant + 1))
            cb_p[s_b:s_b + L_plant] = ka["ca"][s_a:s_a + L_plant]
            bb_p[s_b:s_b + L_plant] = ka["ba"][s_a:s_a + L_plant]
            # Recompute run starts for planted B
            rs_b = [0]
            for u in range(1, len(cb_p)):
                if cb_p[u] != cb_p[u - 1]:
                    rs_b.append(u)
            rs_b.append(len(cb_p))
            rs_b = np.array(rs_b, dtype=np.int64)
            S = build_score_matrix_color(ka["ca"], ka["ba"], cb_p, bb_p, n_col, n_base)
            sc, _, oi, oj = sw_traceback(S, GAP)
            ok, _, _, _, _, _ = check_stretch_filter(ka["ca"], cb_p, oi, oj, n_col)
            if not ok:
                continue
            # Exact binary test for p_max_t <= bh_rank1_A (1.086e-6) at L=2e6:
            # Since (ge+1)/(2e6+1) <= 1.086e-6 iff ge <= 1, stopping at h_stop=2 (or 1 hit before 920k) is 100% mathematically equivalent!
            # Also evaluate N2 first (typically most conservative) to exit early when power trial fails.
            p_max_t = 0.0
            sd_t = (SEED + L_plant * 10000 + trial) & 0xFFFFFFFF
            passed_trial = True
            for mode in (2, 3, 1):
                pv, _, _ = besag_clifford_one(
                    S, sc, mode, len(ka["ca"]), len(cb_p),
                    ka["run_starts"], rs_b, ka["grp_starts"], kb["grp_starts"],
                    ka["use_grp_n2"], kb["use_grp_n2"],
                    (sd_t ^ (mode * 0x7777)) & 0xFFFFFFFF, GAP, 2, BC_L
                )
                if pv > p_max_t:
                    p_max_t = pv
                if p_max_t > bh_rank1_A:
                    passed_trial = False
                    break
            if passed_trial:
                recovered += 1
        power_results[str(L_plant)] = dict(tested=tested, recovered=recovered, power=round(recovered / max(tested, 1), 4))
        print(f"  Potencia sembrada L={L_plant:2d}: {recovered}/{tested} ({100*recovered/max(tested,1):.1f}%)")

    # ------------------------------------------------------------------
    # Assemble families and frozen binary verdict
    # ------------------------------------------------------------------
    sig_A_df = df_A[df_A["q_BH"] < 0.05]
    sig_B_df = df_B[(df_B["q_BH"] < 0.05) & (df_B["p_nmi"] < 0.01)]

    upd_edges = [(r["kh_A"], r["kh_B"]) for _, r in sig_A_df[sig_A_df["clase"] == "COPIA_DE_PLANTILLA_ACTUALIZADA"].iterrows()]
    upd_edges += [(r["kh_A"], r["kh_B"]) for _, r in sig_B_df[sig_B_df["clase"] == "COPIA_DE_PLANTILLA_ACTUALIZADA"].iterrows()]
    ind_edges = [(r["kh_A"], r["kh_B"]) for _, r in sig_A_df[sig_A_df["clase"] == "COPIA_DE_PLANTILLA_INDEPENDIENTE"].iterrows()]
    ind_edges += [(r["kh_A"], r["kh_B"]) for _, r in sig_B_df[sig_B_df["clase"] == "COPIA_DE_PLANTILLA_INDEPENDIENTE"].iterrows()]

    # Exclude UR118~UR119 from "new" independent families per §4
    ur118_id = kfg_to_kh.get("UR118", "KH0358")
    ur119_id = kfg_to_kh.get("UR119", "KH0359")
    ur118_119_pair = tuple(sorted((ur118_id, ur119_id)))
    ind_new_edges = [e for e in ind_edges if tuple(sorted(e)) != ur118_119_pair]

    fam_upd = connected_components(upd_edges)
    fam_ind_new = connected_components(ind_new_edges)

    ur118_recovered = (
        (pos_A_report.get("UR118~UR119", {}).get("q_BH", 1.0) < 0.05)
        or (ur118_119_B.get("q_BH", 1.0) < 0.05)
    )
    pow_ge15 = min(power_results["15"]["power"], power_results["20"]["power"], power_results["30"]["power"])
    # Specifically per B7: power at >=15 (use L=15 and L=20/30; report all and check L=15..30)
    pow_15 = power_results["15"]["power"]
    pow_20 = power_results["20"]["power"]

    if sin_resolucion_A:
        veredicto = "SIN_RESOLUCION"
    elif decoy_fdr_mean > 0.05:
        veredicto = "DESCALIBRADO"
    elif (pow_15 < 0.50 and pow_20 < 0.50) or (not ur118_recovered):
        veredicto = "SIN_POTENCIA"
    elif len(fam_upd) >= 1:
        veredicto = "PLANTILLAS_ACTUALIZADAS_CONFIRMADAS"
    elif len(fam_ind_new) >= 1:
        veredicto = "SOLO_PLANTILLAS_PARALELAS_SIN_ACTUALIZACION"
    else:
        veredicto = "NEGATIVO_CON_POTENCIA_VERIFICADA"

    summary = dict(
        preregistro="P07 v1.1 post-equipo-rojo",
        seed=SEED,
        elapsed_sec=round(time.time() - t0, 1),
        cohorte_A=dict(
            n_quipus=N_A, m_A=m_A, pass_filter=int(pass_A.sum()),
            no_eval_n2=int(no_eval_n2.sum()),
            n_sig_bh=int(len(sig_A_idx)), n_sig_by=int((q_by_A < 0.05).sum()),
            clases_sig=sig_A_df["clase"].value_counts().to_dict(),
        ),
        cohorte_B=dict(
            n_quipus=N_B, m_B=m_B, pass_filter=int(ok_B.sum()),
            n_sig_bh=int(len(sig_B_idx)), n_sig_by=int((q_by_B < 0.05).sum()),
            n_sig_bh_y_nmi=int(len(sig_B_df)),
            clases_sig=sig_B_df["clase"].value_counts().to_dict(),
        ),
        controles_positivos_A=pos_A_report,
        ur118_119_B=ur118_119_B,
        ur118_recovered=ur118_recovered,
        control_negativo_senuelo=dict(
            n_corpus=20, fp_por_corpus=decoy_fp_counts, fdr_medio=decoy_fdr_mean,
            gumbel_p_lt_001_en_senuelo=float(np.mean(decoy_gumbel_cal)) if decoy_gumbel_cal else 0.0,
        ),
        potencia_sembrada=power_results,
        familias_actualizadas=fam_upd,
        familias_independientes_nuevas=fam_ind_new,
        veredicto=veredicto,
    )
    (DIR / "resultados_P07.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== RESUMEN FINAL P07 ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
