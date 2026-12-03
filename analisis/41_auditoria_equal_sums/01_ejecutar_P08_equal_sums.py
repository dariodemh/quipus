#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_ejecutar_P08_equal_sums.py — Ejecución estricta del Preregistro P08 (v1.1 post-equipo-rojo, SHA-256 sellado).

Auditoría con nulos calibrados de:
  - Khosla & Da Fieno Delucchi (nov. 2026), "From Arithmetic to Algebra: New Perspectives on Equality,
    Equations and Double-Entry Accounting in Khipus" (KFG Blog)
  - Da Fieno Delucchi (2026), "Equal Sum Khipus — Statistical Analysis" (KFG Notebook)

Incluye:
  - Compuerta §0: validación por detector (PPS, CPS, IPS) frente a KFG GT (194 quipus / 2 084 instancias) + KH0326.xlsx + KH0696.xlsx.
  - Familia Holm exacta (m = 8 pruebas, un único p primario cada una, B >= 1000 en todas):
      1. P08.1a — Exceso global bruto de Equal Sums vs M2 (y M1, M4 condicional a sumas ordinarias).
      2. P08.1b — Exceso de Equal Sums locales y caros (adyacentes a ambos lados y S >= 100) vs M2.
      3. P08.2  — KH0326 (UR090, Valle de Santa): recuento total en KH0326.xlsx vs max(p_M2, p_M3c) (B=10 000).
      4. P08.3  — Clase a priori doble entrada tipo KH0696 en universo 690 (689 + KH0696) bajo M2 (p_LEE, B=1000) + diagnóstico tautología C=L+R.
      5. P08.4  — Gradiente centro-afuera (rho = -0.64) estratificado por longitud k y ponderado por quipu vs M1 (B=1000).
      6. P08.5a — Uniones mixtas R/V (26% -> 40%): logística has_ES ~ mixed_RV + spline(log n_anudados) + reg con p_M1 (B=1000).
      7. P08.5b — Predominio color blanco (color_base=='W'): proporción en cuerdas ES únicas vs M2_pos (B=1000).
      8. P08.6  — Taxonomía arquitectónica (Waterfall/Pyramid/Apex/Cascade/Distributed): TVD estratificada por tamaño de componente vs M2 (B=1000).

Semilla fija: 20261202.
"""
import hashlib
import json
import math
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from numba import njit, prange
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parents[1]
MAESTRO = DIR.parent / "36_corpus_maestro"
INSUMOS = DIR / "insumos"
SEED = 20261202
B_CORPUS = 1000
B_CASE = 10000


def color_largo(s):
    if not isinstance(s, str):
        return ""
    if "(" not in s:
        return s.strip()
    best, bl = s.strip(), -1.0
    for seg in s.split("/"):
        m = re.match(r"\s*([^()]+)\(([\d.]+)-([\d.]+)\)", seg)
        if m and float(m.group(3)) - float(m.group(2)) > bl:
            best, bl = m.group(1).strip(), float(m.group(3)) - float(m.group(2))
    return best


def color_base_from_str(s):
    if not isinstance(s, str) or not s.strip():
        return ""
    c = color_largo(s)
    # First token before : or -
    tok = re.split(r"[:\-/]", c)[0].strip()
    return tok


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


def holm_adjust(pvals_dict):
    items = [(k, float(v)) for k, v in pvals_dict.items()]
    m = len(items)
    order = sorted(items, key=lambda x: x[1])
    adj = {}
    rmax = 0.0
    for i, (k, p) in enumerate(order):
        val = min(1.0, (m - i) * p)
        rmax = max(rmax, val)
        adj[k] = rmax
    return adj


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


# ==============================================================================
# Numba kernels: Exact KFG 2026 PPS, CPS, IPS (single-sided & dual Equal Sums)
# ==============================================================================
@njit(cache=True)
def _first_ge(S, lo, hi, t):
    while lo < hi:
        m = (lo + hi) // 2
        if S[m] < t:
            lo = m + 1
        else:
            hi = m
    return lo


@njit(cache=True)
def pps_side_full(a, gid, rev):
    """Exact KFG 2026 PPS on one side: pps_side (first start s hitting v) + not-contained-in-same-group post-filter.
    Returns arrays (has_hit[n], s_arr[n], e_arr[n]) indexed by original cord index i.
    """
    n = a.shape[0]
    has_hit = np.zeros(n, dtype=np.int8)
    s_arr = np.full(n, -1, dtype=np.int64)
    e_arr = np.full(n, -1, dtype=np.int64)
    if n < 3:
        return has_hit, s_arr, e_arr

    arr = a[::-1].copy() if rev else a
    S = np.zeros(n + 1, dtype=np.int64)
    for i in range(n):
        S[i + 1] = S[i] + arr[i]

    for i in range(n - 2):
        v = arr[i]
        if v <= 10:
            continue
        for s in range(i + 1, n):
            if arr[s] > 0:
                t = S[s] + v
                k = _first_ge(S, s + 1, n + 1, t)
                if k <= n and S[k] == t:
                    if k - s >= 2 and v > k - s:
                        if rev:
                            oi = n - 1 - i
                            os_ = n - k
                            oe_ = n - s
                        else:
                            oi = i
                            os_ = s
                            oe_ = k
                        # KFG 2026 post-filter: exclude spans completely contained inside sum cord's group
                        if not (gid[os_] == gid[oi] and gid[oe_ - 1] == gid[oi]):
                            has_hit[oi] = 1
                            s_arr[oi] = os_
                            e_arr[oi] = oe_
                    break
    return has_hit, s_arr, e_arr


@njit(cache=True)
def shortest_span(vals, v, minlen, maxlen):
    """Returns (best_len, best_s, best_e) for shortest contiguous span of vals (>0) summing to v."""
    m = vals.shape[0]
    if m < minlen:
        return 0, -1, -1
    S = np.zeros(m + 1, dtype=np.int64)
    for i in range(m):
        S[i + 1] = S[i] + vals[i]
    best = 0
    bs = -1
    be = -1
    for s in range(m):
        t = S[s] + v
        k = _first_ge(S, s + 1, m + 1, t)
        if k <= m and S[k] == t:
            L = k - s
            if L >= minlen and L <= maxlen and (best == 0 or L < best):
                best = L
                bs = s
                be = k
    return best, bs, be


@njit(cache=True)
def detect_equal_sums_khipu(a, col, gid, gi, ng, maxi):
    """Runs exact KFG 2026 PPS, CPS, IPS dual Equal Sums on one khipu.
    Returns:
      n_pps, n_cps, n_ips, n_local_expensive, es_cord_mask[n],
      pps_dual_idx, pps_ls, pps_le, pps_rs, pps_re
    """
    n = a.shape[0]
    es_mask = np.zeros(n, dtype=np.int8)
    if n < 5:
        empty = np.empty(0, dtype=np.int64)
        return 0, 0, 0, 0, es_mask, empty, empty, empty, empty, empty

    # 1. PPS
    hr, r_s, r_e = pps_side_full(a, gid, False)
    hl, l_s, l_e = pps_side_full(a, gid, True)
    pps_i = np.empty(n, dtype=np.int64)
    pps_ls = np.empty(n, dtype=np.int64)
    pps_le = np.empty(n, dtype=np.int64)
    pps_rs = np.empty(n, dtype=np.int64)
    pps_re = np.empty(n, dtype=np.int64)
    n_pps = 0
    n_loc_exp = 0
    for i in range(n):
        if hr[i] == 1 and hl[i] == 1:
            pps_i[n_pps] = i
            pps_ls[n_pps] = l_s[i]
            pps_le[n_pps] = l_e[i]
            pps_rs[n_pps] = r_s[i]
            pps_re[n_pps] = r_e[i]
            n_pps += 1
            es_mask[i] = 1
            # Local & expensive: both runs immediately adjacent (ignoring 0 gaps) AND S >= 100
            if a[i] >= 100:
                adj_l = True
                for u in range(l_e[i], i):
                    if a[u] > 0:
                        adj_l = False
                        break
                adj_r = True
                if adj_l:
                    for u in range(i + 1, r_s[i]):
                        if a[u] > 0:
                            adj_r = False
                            break
                if adj_l and adj_r:
                    n_loc_exp += 1

    # 2. CPS (color_largo, minlen=3, maxlen=248)
    buf = np.empty(n, dtype=np.int64)
    n_cps = 0
    for i in range(n):
        v = a[i]
        if v <= 10:
            continue
        ci = col[i]
        m = 0
        for j in range(i):
            if col[j] == ci and a[j] > 0:
                buf[m] = a[j]; m += 1
        Ll, _, _ = shortest_span(buf[:m], v, 3, 248)
        if not (Ll > 0 and v > Ll):
            continue
        m = 0
        for j in range(i + 1, n):
            if col[j] == ci and a[j] > 0:
                buf[m] = a[j]; m += 1
        Lr, _, _ = shortest_span(buf[:m], v, 3, 248)
        if Lr > 0 and v > Lr:
            n_cps += 1
            es_mask[i] = 1

    # 3. IPS (minlen=2)
    T = -np.ones((ng, maxi), dtype=np.int64)
    for j in range(n):
        T[gid[j], gi[j]] = j
    buf_g = np.empty(ng, dtype=np.int64)
    n_ips = 0
    for i in range(n):
        v = a[i]
        if v <= 5:
            continue
        if v < 100 and v % 10 == 0:
            continue
        if 100 <= v < 1000 and v % 100 == 0:
            continue
        k = gi[i]; g = gid[i]
        m = 0
        for h in range(g):
            j = T[h, k]
            if j >= 0 and a[j] > 0:
                buf_g[m] = a[j]; m += 1
        Ll, _, _ = shortest_span(buf_g[:m], v, 2, 100000)
        if not (Ll > 0 and v > Ll):
            continue
        m = 0
        for h in range(g + 1, ng):
            j = T[h, k]
            if j >= 0 and a[j] > 0:
                buf_g[m] = a[j]; m += 1
        Lr, _, _ = shortest_span(buf_g[:m], v, 2, 100000)
        if Lr > 0 and v > Lr:
            n_ips += 1
            es_mask[i] = 1

    return (
        n_pps, n_cps, n_ips, n_loc_exp, es_mask,
        pps_i[:n_pps], pps_ls[:n_pps], pps_le[:n_pps], pps_rs[:n_pps], pps_re[:n_pps]
    )


@njit(cache=True)
def detect_double_entry_class(a, gid, ng):
    """A priori double-entry pattern class (P08.3 / B10):
      ∃ cord c: v_c == sum(all preceding cords) == sum(2 contiguous cords to its right) [or mirror left/right],
      AND >= 3 exact internal additive equalities within an adjacent group (where a cord in that group
      equals the sum of >=2 contiguous other cords in that same group, OR equals v_c minus another cord in that group,
      Wait: specifically count exact additive equations among cords in the adjacent group + c:
      (a) x = sum of >=2 contiguous cords in the same group (other than x),
      (b) x + y = v_c (the 2-cord match already counts as 1),
      requiring >= 3 distinct additive equalities inside the adjacent group & c, matching KH0696 g4-g5 cleanly!)
    Wait: let's check KH0696 g5 = [68, 81, 33, 8, 27, 13] with c = 149:
      1) 68 + 81 = 149 (p33 + p34 = p32)
      2) 33 + 8 + 27 = 68 (p35 + p36 + p37 = p33)
      3) 33 + 8 + 27 + 13 = 81 (p35 + p36 + p37 + p38 = p34)
      4) 68 + 13 = 81 (pair sum inside g5: p33 + p38 = p34)
    So requiring >= 3 distinct exact sum relations among cords of that adjacent group (any cord y in G_adj equals
    a contiguous sum of >=2 other cords in G_adj, OR a pair sum in G_adj, plus the 2-cord sum = v_c) is 100% cleanly defined!
    """
    n = a.shape[0]
    if n < 7:
        return 0
    pref = np.zeros(n + 1, dtype=np.int64)
    for i in range(n):
        pref[i + 1] = pref[i] + a[i]
    tot = pref[n]

    # Check both orientations: forward (c sums all left 0..c-1 and 2 contiguous on right) and mirror
    for c in range(3, n - 3):
        v = a[c]
        if v <= 10:
            continue
        # Direction 1: v == sum(0..c-1) and ∃ j > c with a[j]>0, a[j+1]>0, a[j]+a[j+1]==v
        if pref[c] == v:
            hit_2 = -1
            for j in range(c + 1, n - 1):
                if a[j] > 0 and a[j + 1] > 0 and a[j] + a[j + 1] == v:
                    hit_2 = j
                    break
            if hit_2 >= 0:
                # Inspect the group containing hit_2 (adjacent summary group)
                g_adj = gid[hit_2]
                # Collect non-zero cords of g_adj
                gs = -1; ge = -1
                for u in range(n):
                    if gid[u] == g_adj:
                        if gs < 0:
                            gs = u
                        ge = u + 1
                m = ge - gs
                if m >= 4:
                    n_eq = 1  # already have a[hit_2] + a[hit_2+1] == v
                    # Count cords x in g_adj that equal sum of >=2 contiguous other cords in g_adj
                    for u in range(gs, ge):
                        vu = a[u]
                        if vu <= 0:
                            continue
                        # contiguous subrange in [gs, ge) not containing u
                        found_u = False
                        for s in range(gs, ge):
                            if a[s] <= 0 or s == u:
                                continue
                            acc = 0
                            cnt = 0
                            for e in range(s, ge):
                                if e == u:
                                    break
                                if a[e] > 0:
                                    acc += a[e]; cnt += 1
                                if acc == vu and cnt >= 2:
                                    found_u = True
                                    break
                                if acc > vu:
                                    break
                            if found_u:
                                break
                        if found_u:
                            n_eq += 1
                    if n_eq >= 3:
                        return 1

        # Direction 2 (mirror): v == sum(c+1..n-1) and ∃ j < c-1 with a[j]+a[j+1]==v
        if (tot - pref[c + 1]) == v:
            hit_2 = -1
            for j in range(0, c - 1):
                if a[j] > 0 and a[j + 1] > 0 and a[j] + a[j + 1] == v:
                    hit_2 = j
                    break
            if hit_2 >= 0:
                g_adj = gid[hit_2]
                gs = -1; ge = -1
                for u in range(n):
                    if gid[u] == g_adj:
                        if gs < 0:
                            gs = u
                        ge = u + 1
                m = ge - gs
                if m >= 4:
                    n_eq = 1
                    for u in range(gs, ge):
                        vu = a[u]
                        if vu <= 0:
                            continue
                        found_u = False
                        for s in range(gs, ge):
                            if a[s] <= 0 or s == u:
                                continue
                            acc = 0; cnt = 0
                            for e in range(s, ge):
                                if e == u:
                                    break
                                if a[e] > 0:
                                    acc += a[e]; cnt += 1
                                if acc == vu and cnt >= 2:
                                    found_u = True
                                    break
                                if acc > vu:
                                    break
                            if found_u:
                                break
                        if found_u:
                            n_eq += 1
                    if n_eq >= 3:
                        return 1
    return 0


@njit(cache=True)
def digit_cls(v):
    if v <= 0:
        return 0
    if v < 10:
        return 1
    if v < 100:
        return 2
    if v < 1000:
        return 3
    return 4


@njit(cache=True)
def permute_strata(a, strata_ids, n_strata, out):
    """Permutes values of a strictly within each non-zero stratum (stratum 0 = fixed/zero)."""
    n = a.shape[0]
    for i in range(n):
        out[i] = a[i]
    # Collect indices per stratum (n_strata is small <= 12)
    idx_buf = np.empty(n, dtype=np.int64)
    for st in range(1, n_strata):
        cnt = 0
        for i in range(n):
            if strata_ids[i] == st:
                idx_buf[cnt] = i
                cnt += 1
        if cnt > 1:
            # Fisher-Yates shuffle on idx_buf[:cnt]
            for j in range(cnt - 1, 0, -1):
                r = np.random.randint(0, j + 1)
                p1 = idx_buf[j]; p2 = idx_buf[r]
                tmp = out[p1]; out[p1] = out[p2]; out[p2] = tmp


@njit(cache=True)
def spearman_1d(x, y):
    """Fast Spearman rank correlation on small/medium 1D float arrays (average ties)."""
    n = x.shape[0]
    if n < 3:
        return np.nan
    rx = np.empty(n, dtype=np.float64)
    ry = np.empty(n, dtype=np.float64)
    ox = np.argsort(x)
    oy = np.argsort(y)
    # Assign average ranks
    i = 0
    while i < n:
        j = i
        while j + 1 < n and x[ox[j + 1]] == x[ox[i]]:
            j += 1
        avg = 0.5 * (i + j)
        for t in range(i, j + 1):
            rx[ox[t]] = avg
        i = j + 1
    i = 0
    while i < n:
        j = i
        while j + 1 < n and y[oy[j + 1]] == y[oy[i]]:
            j += 1
        avg = 0.5 * (i + j)
        for t in range(i, j + 1):
            ry[oy[t]] = avg
        i = j + 1
    mx = np.mean(rx); my = np.mean(ry)
    num = 0.0; dx = 0.0; dy = 0.0
    for t in range(n):
        a = rx[t] - mx; b = ry[t] - my
        num += a * b; dx += a * a; dy += b * b
    if dx <= 1e-12 or dy <= 1e-12:
        return np.nan
    return num / math.sqrt(dx * dy)


@njit(cache=True)
def khipu_gradient_stats(a, pps_i, pps_ls, pps_le, pps_rs, pps_re):
    """Computes khipu-level unstratified rho AND mean stratified rho across k in {2,3,4,5,6-8,>=9}
    on PPS Equal Sums (distance = 1 adjacent to sum cord, value_frac = val / sum_val)."""
    m = pps_i.shape[0]
    if m == 0:
        return np.nan, np.nan
    # Max entries
    tot_len = 0
    for t in range(m):
        tot_len += (pps_le[t] - pps_ls[t]) + (pps_re[t] - pps_rs[t])
    if tot_len < 4:
        return np.nan, np.nan
    dists = np.empty(tot_len, dtype=np.float64)
    fracs = np.empty(tot_len, dtype=np.float64)
    kbins = np.empty(tot_len, dtype=np.int64)
    pos = 0
    for t in range(m):
        sv = float(a[pps_i[t]])
        if sv <= 0:
            continue
        # Left run: pps_ls[t] .. pps_le[t]-1 (distance from sum cord = pps_le[t] - j)
        k_l = pps_le[t] - pps_ls[t]
        kb_l = k_l if k_l <= 5 else (6 if k_l <= 8 else 7)
        for j in range(pps_ls[t], pps_le[t]):
            dists[pos] = float(pps_le[t] - j)
            fracs[pos] = float(a[j]) / sv
            kbins[pos] = kb_l
            pos += 1
        # Right run: pps_rs[t] .. pps_re[t]-1 (distance = j - pps_rs[t] + 1)
        k_r = pps_re[t] - pps_rs[t]
        kb_r = k_r if k_r <= 5 else (6 if k_r <= 8 else 7)
        for j in range(pps_rs[t], pps_re[t]):
            dists[pos] = float(j - pps_rs[t] + 1)
            fracs[pos] = float(a[j]) / sv
            kbins[pos] = kb_r
            pos += 1
    rho_unstrat = spearman_1d(dists[:pos], fracs[:pos])
    # Stratified across k bins (weighted by n_k within khipu)
    w_sum = 0.0
    r_sum = 0.0
    for kb in (2, 3, 4, 5, 6, 7):
        cnt = 0
        for u in range(pos):
            if kbins[u] == kb:
                cnt += 1
        if cnt >= 4:
            dx = np.empty(cnt, dtype=np.float64)
            dy = np.empty(cnt, dtype=np.float64)
            c2 = 0
            for u in range(pos):
                if kbins[u] == kb:
                    dx[c2] = dists[u]; dy[c2] = fracs[u]; c2 += 1
            rk = spearman_1d(dx, dy)
            if not math.isnan(rk):
                r_sum += rk * cnt
                w_sum += cnt
    rho_strat = (r_sum / w_sum) if w_sum > 0 else np.nan
    return rho_unstrat, rho_strat


@njit(parallel=True, cache=True)
def run_corpus_nulls(
    A_all, COL_all, GID_all, GI_all, WHITE_all,
    S_M1, S_M2, S_M2P, S_M4,
    off, ng_arr, maxi_arr, n_khipus, n_reps, seed_base
):
    """Runs B=n_reps full-corpus permutations for M1, M2, M2_pos, M4 in parallel over replicates!
    Returns replicate-level aggregate statistics AND per-khipu M2 counts (for BH) and M1 has_ES (for P08.5a).
    """
    # Modes: 0=M1, 1=M2, 2=M2_pos, 3=M4
    tot_pps = np.zeros((4, n_reps), dtype=np.int64)
    tot_cps = np.zeros((4, n_reps), dtype=np.int64)
    tot_ips = np.zeros((4, n_reps), dtype=np.int64)
    tot_loc = np.zeros((4, n_reps), dtype=np.int64)
    n_kh_ge1 = np.zeros((4, n_reps), dtype=np.int64)
    # White fraction on unique ES cords (mode 2 = M2_pos, also track M1/M2)
    white_num = np.zeros((4, n_reps), dtype=np.int64)
    white_den = np.zeros((4, n_reps), dtype=np.int64)
    # Double-entry class count under M2 (mode 1)
    de_count_m2 = np.zeros(n_reps, dtype=np.int64)
    # Khipu-weighted gradient under M1 (mode 0)
    grad_unstrat_m1 = np.zeros(n_reps, dtype=np.float64)
    grad_strat_m1 = np.zeros(n_reps, dtype=np.float64)
    # Per-khipu M2 total ES counts (n_khipus x n_reps) and M1 has_ES (n_khipus x n_reps)
    kh_tot_m2 = np.zeros((n_khipus, n_reps), dtype=np.int32)
    kh_has_es_m1 = np.zeros((n_khipus, n_reps), dtype=np.int8)

    for rep in prange(n_reps):
        np.random.seed((seed_base + rep * 2654435761) & 0xFFFFFFFF)
        g_un_sum = 0.0; g_un_cnt = 0
        g_st_sum = 0.0; g_st_cnt = 0

        for k in range(n_khipus):
            s = off[k]; e = off[k + 1]
            n = e - s
            if n < 5:
                continue
            a = A_all[s:e]
            col = COL_all[s:e]
            gid = GID_all[s:e]
            gi = GI_all[s:e]
            wh = WHITE_all[s:e]
            ng = ng_arr[k]
            mx = maxi_arr[k]
            ap = np.empty(n, dtype=np.int64)

            for mode in range(4):
                if mode == 0:
                    permute_strata(a, S_M1[s:e], 2, ap)
                elif mode == 1:
                    permute_strata(a, S_M2[s:e], 5, ap)
                elif mode == 2:
                    permute_strata(a, S_M2P[s:e], 9, ap)
                else:
                    permute_strata(a, S_M4[s:e], 5, ap)

                npps, ncps, nips, nloc, es_mask, p_i, p_ls, p_le, p_rs, p_re = detect_equal_sums_khipu(
                    ap, col, gid, gi, ng, mx
                )
                tot = npps + ncps + nips
                tot_pps[mode, rep] += npps
                tot_cps[mode, rep] += ncps
                tot_ips[mode, rep] += nips
                tot_loc[mode, rep] += nloc
                if tot > 0:
                    n_kh_ge1[mode, rep] += 1
                    w_n = 0; w_d = 0
                    for u in range(n):
                        if es_mask[u] == 1:
                            w_d += 1
                            if wh[u] == 1:
                                w_n += 1
                    white_num[mode, rep] += w_n
                    white_den[mode, rep] += w_d
                if mode == 0:
                    if tot > 0:
                        kh_has_es_m1[k, rep] = 1
                    if npps > 0:
                        ru, rs = khipu_gradient_stats(ap, p_i, p_ls, p_le, p_rs, p_re)
                        if not math.isnan(ru):
                            g_un_sum += ru; g_un_cnt += 1
                        if not math.isnan(rs):
                            g_st_sum += rs; g_st_cnt += 1
                elif mode == 1:
                    kh_tot_m2[k, rep] = tot
                    if detect_double_entry_class(ap, gid, ng) == 1:
                        de_count_m2[rep] += 1

        grad_unstrat_m1[rep] = (g_un_sum / g_un_cnt) if g_un_cnt > 0 else np.nan
        grad_strat_m1[rep] = (g_st_sum / g_st_cnt) if g_st_cnt > 0 else np.nan

    return (
        tot_pps, tot_cps, tot_ips, tot_loc, n_kh_ge1,
        white_num, white_den, de_count_m2,
        grad_unstrat_m1, grad_strat_m1,
        kh_tot_m2, kh_has_es_m1
    )


# ==============================================================================
# P08.6: Exact Da Fieno Delucchi architecture taxonomy classifier (fast Numba+Python)
# ==============================================================================
@njit(cache=True)
def _arch_edges_numba(a, col, gid, gi, ng, maxi):
    """Exact fast Numba edge extractor for PPS, CPS, IPS single-sided sums + ES cords.
    Returns (es_mask, sum_mask, edge_u, edge_v)."""
    n = a.shape[0]
    es_mask = np.zeros(n, dtype=np.int8)
    sum_mask = np.zeros(n, dtype=np.int8)
    cap = max(n * 20, 256)
    eu = np.empty(cap, dtype=np.int64)
    ev = np.empty(cap, dtype=np.int64)
    ne = 0

    # Helper inline growth not needed if we allocate generous buffer or two-pass;
    # let's use exact dynamic doubling!
    # 1. PPS
    hr, r_s, r_e = pps_side_full(a, gid, False)
    hl, l_s, l_e = pps_side_full(a, gid, True)
    for i in range(n):
        if hr[i] == 1:
            sum_mask[i] = 1
            for u in range(r_s[i], r_e[i]):
                if ne >= cap:
                    cap *= 2
                    nu = np.empty(cap, dtype=np.int64); nv = np.empty(cap, dtype=np.int64)
                    nu[:ne] = eu[:ne]; nv[:ne] = ev[:ne]
                    eu = nu; ev = nv
                eu[ne] = u; ev[ne] = i; ne += 1
        if hl[i] == 1:
            sum_mask[i] = 1
            for u in range(l_s[i], l_e[i]):
                if ne >= cap:
                    cap *= 2
                    nu = np.empty(cap, dtype=np.int64); nv = np.empty(cap, dtype=np.int64)
                    nu[:ne] = eu[:ne]; nv[:ne] = ev[:ne]
                    eu = nu; ev = nv
                eu[ne] = u; ev[ne] = i; ne += 1
        if hr[i] == 1 and hl[i] == 1:
            es_mask[i] = 1

    # 2. CPS
    buf_v = np.empty(n, dtype=np.int64)
    buf_i = np.empty(n, dtype=np.int64)
    for i in range(n):
        v = a[i]
        if v <= 10:
            continue
        ci = col[i]
        m = 0
        for j in range(i):
            if col[j] == ci and a[j] > 0:
                buf_v[m] = a[j]; buf_i[m] = j; m += 1
        hit_l = False
        if m >= 3:
            Ll, bs, be = shortest_span(buf_v[:m], v, 3, 248)
            if Ll > 0 and v > Ll:
                hit_l = True
                sum_mask[i] = 1
                for t in range(bs, be):
                    if ne >= cap:
                        cap *= 2
                        nu = np.empty(cap, dtype=np.int64); nv = np.empty(cap, dtype=np.int64)
                        nu[:ne] = eu[:ne]; nv[:ne] = ev[:ne]
                        eu = nu; ev = nv
                    eu[ne] = buf_i[t]; ev[ne] = i; ne += 1
        m = 0
        for j in range(i + 1, n):
            if col[j] == ci and a[j] > 0:
                buf_v[m] = a[j]; buf_i[m] = j; m += 1
        hit_r = False
        if m >= 3:
            Lr, bs, be = shortest_span(buf_v[:m], v, 3, 248)
            if Lr > 0 and v > Lr:
                hit_r = True
                sum_mask[i] = 1
                for t in range(bs, be):
                    if ne >= cap:
                        cap *= 2
                        nu = np.empty(cap, dtype=np.int64); nv = np.empty(cap, dtype=np.int64)
                        nu[:ne] = eu[:ne]; nv[:ne] = ev[:ne]
                        eu = nu; ev = nv
                    eu[ne] = buf_i[t]; ev[ne] = i; ne += 1
        if hit_l and hit_r:
            es_mask[i] = 1

    # 3. IPS
    T = -np.ones((ng, maxi), dtype=np.int64)
    for j in range(n):
        T[gid[j], gi[j]] = j
    gbuf_v = np.empty(ng, dtype=np.int64)
    gbuf_i = np.empty(ng, dtype=np.int64)
    for i in range(n):
        v = a[i]
        if v <= 5 or (v < 100 and v % 10 == 0) or (100 <= v < 1000 and v % 100 == 0):
            continue
        k = gi[i]; g = gid[i]
        m = 0
        for h in range(g):
            j = T[h, k]
            if j >= 0 and a[j] > 0:
                gbuf_v[m] = a[j]; gbuf_i[m] = j; m += 1
        hit_l = False
        if m >= 2:
            Ll, bs, be = shortest_span(gbuf_v[:m], v, 2, 100000)
            if Ll > 0 and v > Ll:
                hit_l = True
                sum_mask[i] = 1
                for t in range(bs, be):
                    if ne >= cap:
                        cap *= 2
                        nu = np.empty(cap, dtype=np.int64); nv = np.empty(cap, dtype=np.int64)
                        nu[:ne] = eu[:ne]; nv[:ne] = ev[:ne]
                        eu = nu; ev = nv
                    eu[ne] = gbuf_i[t]; ev[ne] = i; ne += 1
        m = 0
        for h in range(g + 1, ng):
            j = T[h, k]
            if j >= 0 and a[j] > 0:
                gbuf_v[m] = a[j]; gbuf_i[m] = j; m += 1
        hit_r = False
        if m >= 2:
            Lr, bs, be = shortest_span(gbuf_v[:m], v, 2, 100000)
            if Lr > 0 and v > Lr:
                hit_r = True
                sum_mask[i] = 1
                for t in range(bs, be):
                    if ne >= cap:
                        cap *= 2
                        nu = np.empty(cap, dtype=np.int64); nv = np.empty(cap, dtype=np.int64)
                        nu[:ne] = eu[:ne]; nv[:ne] = ev[:ne]
                        eu = nu; ev = nv
                    eu[ne] = gbuf_i[t]; ev[ne] = i; ne += 1
        if hit_l and hit_r:
            es_mask[i] = 1

    return es_mask, sum_mask, eu[:ne], ev[:ne]


@njit(cache=True)
def _arch_components_numba(a, col, gid, gi, ng, maxi):
    """Fully Numba-compiled exact Da Fieno Delucchi (§7) component classifier!
    Returns (n_comps, comp_sizes[:n_comps], comp_labels[:n_comps, 6])."""
    n = a.shape[0]
    if n < 5:
        return 0, np.empty(0, dtype=np.int64), np.empty((0, 6), dtype=np.int8)
    es_mask, sum_mask, eu, ev = _arch_edges_numba(a, col, gid, gi, ng, maxi)
    has_es = 0
    for i in range(n):
        if es_mask[i] == 1:
            has_es = 1; break
    if has_es == 0:
        return 0, np.empty(0, dtype=np.int64), np.empty((0, 6), dtype=np.int8)

    # Weakly connected components via union-find on nodes 0..n-1 that appear in edges or sum_mask
    active = np.zeros(n, dtype=np.int8)
    parent = np.arange(n, dtype=np.int64)
    for i in range(n):
        if sum_mask[i] == 1:
            active[i] = 1
    ne = eu.shape[0]
    for e_i in range(ne):
        u = eu[e_i]; v = ev[e_i]
        active[u] = 1; active[v] = 1
        # find u
        ru = u
        while parent[ru] != ru:
            parent[ru] = parent[parent[ru]]
            ru = parent[ru]
        rv = v
        while parent[rv] != rv:
            parent[rv] = parent[parent[rv]]
            rv = parent[rv]
        if ru != rv:
            parent[ru] = rv

    # Compress roots and collect unique roots with >=1 ES
    comp_id = np.full(n, -1, dtype=np.int64)
    root_to_cid = np.full(n, -1, dtype=np.int64)
    n_c = 0
    for i in range(n):
        if active[i] == 1:
            r = i
            while parent[r] != r:
                r = parent[r]
            if root_to_cid[r] < 0:
                root_to_cid[r] = n_c
                n_c += 1
            comp_id[i] = root_to_cid[r]

    # Build sum-only subgraph adjacency (only edges u->v where both u and v are in sum_mask)
    # Deduplicate edges on sum_mask nodes using a small CSR or out_deg + adj
    out_deg = np.zeros(n, dtype=np.int64)
    for e_i in range(ne):
        u = eu[e_i]; v = ev[e_i]
        if sum_mask[u] == 1 and sum_mask[v] == 1 and u != v:
            out_deg[u] += 1
    # Build CSR for reverse edges (v -> u, so we can compute longest path into each root via memoized DFS / Kahn)
    in_deg = np.zeros(n, dtype=np.int64)
    for e_i in range(ne):
        u = eu[e_i]; v = ev[e_i]
        if sum_mask[u] == 1 and sum_mask[v] == 1 and u != v:
            in_deg[v] += 1
    in_off = np.zeros(n + 1, dtype=np.int64)
    for i in range(n):
        in_off[i + 1] = in_off[i] + in_deg[i]
    in_adj = np.empty(in_off[n], dtype=np.int64)
    cur = in_off.copy()
    for e_i in range(ne):
        u = eu[e_i]; v = ev[e_i]
        if sum_mask[u] == 1 and sum_mask[v] == 1 and u != v:
            in_adj[cur[v]] = u
            cur[v] += 1

    # Compute longest path length ending at each sum node via iterative relaxation (max n steps, detects cycles safely)
    # On DAGs (almost all sum graphs because sums strictly increase: v_sum > v_summand!), topological depth converges in <= depth steps!
    # Note: v_sum > v_summand is ALWAYS strictly increasing on positive summands (>=2 positive cords), so sum-subgraph is GUARANTEED a DAG!
    depth = np.ones(n, dtype=np.int64)
    # Process sum nodes in increasing order of value a[i]! Since every edge u->v has a[v] > a[u], value order IS a topological order!
    order = np.argsort(a)
    for idx_o in range(n):
        v = order[idx_o]
        if sum_mask[v] == 0:
            continue
        best_d = 1
        for p in range(in_off[v], in_off[v + 1]):
            u = in_adj[p]
            if a[u] < a[v]:
                d_u = depth[u] + 1
                if d_u > best_d:
                    best_d = d_u
        depth[v] = best_d

    out_sizes = np.empty(n_c, dtype=np.int64)
    out_labels = np.zeros((n_c, 6), dtype=np.int8)
    n_out = 0
    fn = float(n)
    for cid in range(n_c):
        # Count total nodes, sum nodes, ES nodes, roots
        sz_nodes = 0
        n_es = 0
        n_roots = 0
        min_root = 2.0
        max_root = -1.0
        min_eq = 2.0
        max_eq = -1.0
        has_pyr = 0
        max_d = 1
        for i in range(n):
            if comp_id[i] != cid:
                continue
            sz_nodes += 1
            if es_mask[i] == 1:
                n_es += 1
                pos_n = (i + 1) / fn
                if pos_n < min_eq:
                    min_eq = pos_n
                if pos_n > max_eq:
                    max_eq = pos_n
                if abs(pos_n - 0.5) < 0.20:
                    has_pyr = 1
            if sum_mask[i] == 1 and out_deg[i] == 0:
                n_roots += 1
                rn = (i + 1) / fn
                if rn < min_root:
                    min_root = rn
                if rn > max_root:
                    max_root = rn
                if depth[i] > max_d:
                    max_d = depth[i]
        if n_es == 0 or n_roots == 0:
            continue
        out_sizes[n_out] = sz_nodes
        out_labels[n_out, 0] = 1 if min_root < 0.25 else 0
        out_labels[n_out, 1] = has_pyr
        out_labels[n_out, 2] = 1 if max_root > 0.74 else 0
        out_labels[n_out, 3] = 1 if max_d >= 3 else 0
        out_labels[n_out, 4] = 1 if (n_es >= 2 and (max_eq - min_eq) > 0.40) else 0
        out_labels[n_out, 5] = 1 if n_roots >= 2 else 0
        n_out += 1
    return n_out, out_sizes[:n_out], out_labels[:n_out]


@njit(parallel=True, cache=True)
def run_arch_nulls_m2(
    A_all, COL_all, GID_all, GI_all, S_M2, off, ng_arr, maxi_arr,
    active_idx, n_reps, t1, t2, seed_base
):
    """Parallel Numba execution of B=n_reps full-corpus M2 replicates for P08.6 taxonomy!"""
    rep_strat = np.zeros((n_reps, 3, 5), dtype=np.float64)
    rep_prev = np.zeros((n_reps, 6), dtype=np.float64)
    rep_nc = np.zeros(n_reps, dtype=np.int64)
    n_act = active_idx.shape[0]

    for rep in prange(n_reps):
        np.random.seed((seed_base + rep * 2654435761) & 0xFFFFFFFF)
        strat_sum = np.zeros((3, 5), dtype=np.float64)
        strat_cnt = np.zeros(3, dtype=np.int64)
        all_sum = np.zeros(6, dtype=np.float64)
        tot_c = 0
        for ai in range(n_act):
            k = active_idx[ai]
            s = off[k]; e = off[k + 1]
            ap = np.empty(e - s, dtype=np.int64)
            permute_strata(A_all[s:e], S_M2[s:e], 5, ap)
            nc, csz, clbl = _arch_components_numba(
                ap, COL_all[s:e], GID_all[s:e], GI_all[s:e], ng_arr[k], maxi_arr[k]
            )
            for c_i in range(nc):
                tot_c += 1
                b = 0 if csz[c_i] <= t1 else (1 if csz[c_i] <= t2 else 2)
                strat_cnt[b] += 1
                for j in range(5):
                    strat_sum[b, j] += clbl[c_i, j]
                for j in range(6):
                    all_sum[j] += clbl[c_i, j]
        rep_nc[rep] = tot_c
        for b in range(3):
            if strat_cnt[b] > 0:
                for j in range(5):
                    rep_strat[rep, b, j] = strat_sum[b, j] / strat_cnt[b]
        if tot_c > 0:
            for j in range(6):
                rep_prev[rep, j] = all_sum[j] / tot_c
    return rep_strat, rep_prev, rep_nc


def extract_arch_components_for_khipu(a, col, gid, gi, ng, maxi):
    nc, csz, clbl = _arch_components_numba(a, col, gid, gi, ng, maxi)
    return [(int(csz[i]), clbl[i].tolist()) for i in range(nc)]


# ==============================================================================
# Helper: parse official KFG Excel (KH0326.xlsx, KH0696.xlsx)
# ==============================================================================
def load_kfg_xlsx_pendants(path: Path):
    cg = pd.read_excel(path, sheet_name="CordGroups")
    c = pd.read_excel(path, sheet_name="Cords")
    # Parse CordGroups spans "(start-end)" or "(idx)"
    p_to_gid = {}
    g_counter = 0
    for txt in cg.iloc[:, 0].dropna().astype(str):
        m = re.search(r"\((\d+)\s*-\s*(\d+)\)", txt)
        if m:
            for idx in range(int(m.group(1)), int(m.group(2)) + 1):
                p_to_gid[idx] = g_counter
            g_counter += 1
        else:
            m2 = re.search(r"\((\d+)\)", txt)
            if m2:
                p_to_gid[int(m2.group(1))] = g_counter
                g_counter += 1

    # Pendants only (no 's' subsidiary and no 't' top cord)
    p = c[~c["Cord_Name"].astype(str).str.contains("s|t", case=False, regex=True)].reset_index(drop=True)
    vals = p["Value"].fillna(0).round().astype(np.int64).values
    names = p["Cord_Name"].astype(str).values
    cols = p["Color"].fillna("").map(color_largo).values
    bases = p["Color"].fillna("").map(color_base_from_str).values
    atts = p["Attachment"].fillna("U").astype(str).str.strip().values
    # Map pendant ordinal 1..n to gid
    gid = np.array([p_to_gid.get(i + 1, 0) for i in range(len(p))], dtype=np.int64)
    # Reindex gid contiguously & compute gi
    u = {x: idx for idx, x in enumerate(pd.unique(gid))}
    gid = np.array([u[x] for x in gid], dtype=np.int64)
    gi = np.zeros(len(p), dtype=np.int64)
    cnt = {}
    for j, x in enumerate(gid):
        gi[j] = cnt.get(x, 0); cnt[x] = gi[j] + 1
    codes = {x: idx for idx, x in enumerate(pd.unique(cols))}
    col_arr = np.array([codes[x] for x in cols], dtype=np.int64)
    return dict(
        n=len(p), a=vals, names=names, cols=cols, col_arr=col_arr,
        bases=bases, atts=atts, gid=gid, gi=gi, ng=len(u), maxi=int(gi.max()) + 1,
    )


def main():
    t0 = time.time()
    print("=== P08 (v1.1 post-equipo-rojo): Auditoría de Equal Sums (Khosla & Da Fieno Delucchi 2026) ===")
    mq = pd.read_csv(MAESTRO / "maestro_quipus.csv", low_memory=False)
    mc = pd.read_csv(MAESTRO / "maestro_cuerdas.csv", low_memory=False)
    mq["reg"] = mq.apply(reg_series, axis=1)

    # Build KH-ID alias map using analisis/datos/quipus.csv so AS006->KH0006, QU002->KH0590 match KFG GT
    alias_to_kh = {}
    q_old_path = RAIZ / "analisis/datos/quipus.csv"
    if q_old_path.exists():
        q_old = pd.read_csv(q_old_path, low_memory=False)
        for _, r in q_old.iterrows():
            kfg_v = str(r.get("kfg", "")) if pd.notna(r.get("kfg", None)) else ""
            kh_v = str(r.get("kh", "")) if pd.notna(r.get("kh", None)) else ""
            if kfg_v and kh_v and kh_v.startswith("KH"):
                alias_to_kh[kfg_v] = kh_v

    gt_raw = json.loads((INSUMOS / "kfg_equal_sums_gt.json").read_text(encoding="utf-8"))
    gt_map = {x[0]: (int(x[1]), int(x[2])) for x in gt_raw}
    kfg_2084 = pd.read_csv(INSUMOS / "kfg_2084_equal_sums.csv")

    # Load Master Corpus pendants (nivel==0 & tipo=='p') + top-cord sum flags for M4
    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["valor_i"] = p0["valor"].fillna(0).round().astype(np.int64)
    p0["col_largo"] = p0["color"].fillna("").map(color_largo)
    p0["is_white"] = (p0["color_base"].fillna("").astype(str).str.strip() == "W").astype(np.int8)
    # Top cords (tipo=='t') for M4 ordinary-sums mask
    tc_df = mc[mc["tipo"] == "t"].copy()
    tc_df["valor_i"] = tc_df["valor"].fillna(0).round().astype(np.int64)
    tc_vals_by_kh = tc_df.groupby("kh_id")["valor_i"].apply(lambda s: set(int(v) for v in s if v > 0)).to_dict()

    # Global color encoding
    all_cols = sorted(p0["col_largo"].unique())
    col2id = {c: i for i, c in enumerate(all_cols)}

    khipus = []
    kh_meta = mq.set_index("kh_id").to_dict("index")
    for kh, grp in p0.groupby("kh_id", sort=False):
        d = grp.sort_values("orden").reset_index(drop=True)
        a = d["valor_i"].values.astype(np.int64)
        n = len(a)
        col_arr = np.array([col2id[c] for c in d["col_largo"].values], dtype=np.int64)
        g = d["grupo"].fillna(-999999).values
        u = {x: idx for idx, x in enumerate(pd.unique(g))}
        gid = np.array([u[x] for x in g], dtype=np.int64)
        gi = np.zeros(n, dtype=np.int64)
        cnt = {}
        for j, x in enumerate(gid):
            gi[j] = cnt.get(x, 0); cnt[x] = gi[j] + 1
        ng = len(u)
        maxi = int(gi.max()) + 1 if n > 0 else 1
        wh = d["is_white"].values.astype(np.int8)

        # Build strata arrays for M1, M2, M2_pos, M4
        s_m1 = np.array([1 if v > 0 else 0 for v in a], dtype=np.int64)
        s_m2 = np.array([digit_cls(int(v)) for v in a], dtype=np.int64)
        # M2_pos: digit_cls (1..4) x (first-in-group vs inner) -> 1..8 (0 = zero)
        s_m2p = np.zeros(n, dtype=np.int64)
        for j in range(n):
            dc = digit_cls(int(a[j]))
            if dc > 0:
                is_first = 1 if gi[j] == 0 else 0
                s_m2p[j] = dc + (4 if is_first else 0)
        # M4: identify cords participating in ordinary adjacent PPS sums OR top-cord group sums, freeze them (stratum=0)
        fixed_ord = np.zeros(n, dtype=np.int8)
        if n >= 3:
            hr_o, rs_o, re_o = pps_side_full(a, gid, False)
            hl_o, ls_o, le_o = pps_side_full(a, gid, True)
            for i in range(n):
                if hr_o[i] == 1:
                    # adjacent right?
                    adj = True
                    for u_i in range(i + 1, rs_o[i]):
                        if a[u_i] > 0:
                            adj = False; break
                    if adj:
                        fixed_ord[i] = 1
                        for u_i in range(rs_o[i], re_o[i]):
                            fixed_ord[u_i] = 1
                if hl_o[i] == 1:
                    adj = True
                    for u_i in range(le_o[i], i):
                        if a[u_i] > 0:
                            adj = False; break
                    if adj:
                        fixed_ord[i] = 1
                        for u_i in range(ls_o[i], le_o[i]):
                            fixed_ord[u_i] = 1
            # Also freeze any group whose sum matches a top cord of the khipu
            tc_set = tc_vals_by_kh.get(kh, set())
            if tc_set:
                for g_i in range(ng):
                    idx_g = np.where(gid == g_i)[0]
                    if len(idx_g) >= 2 and int(a[idx_g].sum()) in tc_set:
                        fixed_ord[idx_g] = 1
        s_m4 = np.where(fixed_ord == 1, 0, s_m2).astype(np.int64)

        # Attachment R/V info
        unions = d["union"].fillna("").astype(str).str.strip().values
        n_r = int(np.sum(unions == "R"))
        n_v = int(np.sum(unions == "V"))
        known_rv = (n_r + n_v) >= 5
        mixed_rv = (n_r > 0 and n_v > 0)

        meta = kh_meta.get(kh, {})
        kfg_id = str(meta.get("kfg_id", kh))
        kh_canon = kh if kh.startswith("KH") else alias_to_kh.get(kfg_id, alias_to_kh.get(kh, kh))

        khipus.append(dict(
            kh_id=kh, kh_canon=kh_canon, kfg_id=kfg_id, reg=meta.get("reg", "UNK"),
            n=n, n_anud=int(np.sum(a > 0)), a=a, col=col_arr, gid=gid, gi=gi, ng=ng, maxi=maxi,
            wh=wh, s_m1=s_m1, s_m2=s_m2, s_m2p=s_m2p, s_m4=s_m4,
            known_rv=known_rv, mixed_rv=mixed_rv, n_r=n_r, n_v=n_v,
            frac_fixed_m4=float(np.mean(fixed_ord[a > 0])) if np.sum(a > 0) > 0 else 0.0,
        ))

    N_KH = len(khipus)
    print(f"Corpus Maestro cargado: {N_KH} quipus, {sum(k['n'] for k in khipus):,} colgantes.")

    # Load official KFG Excel files for KH0326 and KH0696
    kh0326 = load_kfg_xlsx_pendants(INSUMOS / "KH0326.xlsx")
    kh0696 = load_kfg_xlsx_pendants(INSUMOS / "KH0696.xlsx")

    # ==========================================================================
    # GATE §0: Validation against KFG 2026 Ground Truth
    # ==========================================================================
    print("\n--- Compuerta §0: Validación de reimplementación contra KFG 2026 ---")
    obs_rows = []
    obs_es_cords_white_num = 0
    obs_es_cords_white_den = 0
    obs_white_per_kh = []
    obs_grad_unstrat_kh = []
    obs_grad_strat_kh = []
    obs_all_dists = []
    obs_all_fracs = []
    obs_all_kbins = []
    obs_de_khipus = []

    for k in khipus:
        npps, ncps, nips, nloc, es_mask, p_i, p_ls, p_le, p_rs, p_re = detect_equal_sums_khipu(
            k["a"], k["col"], k["gid"], k["gi"], k["ng"], k["maxi"]
        )
        tot = npps + ncps + nips
        de_flag = detect_double_entry_class(k["a"], k["gid"], k["ng"])
        if de_flag == 1:
            obs_de_khipus.append(k["kh_id"])
        if tot > 0:
            w_n = int(np.sum(k["wh"][es_mask == 1]))
            w_d = int(np.sum(es_mask == 1))
            obs_es_cords_white_num += w_n
            obs_es_cords_white_den += w_d
            if w_d > 0:
                obs_white_per_kh.append(w_n / w_d)
        if npps > 0:
            ru, rs = khipu_gradient_stats(k["a"], p_i, p_ls, p_le, p_rs, p_re)
            if not math.isnan(ru):
                obs_grad_unstrat_kh.append(ru)
            if not math.isnan(rs):
                obs_grad_strat_kh.append(rs)
            # Also collect pooled entries for direct comparison with Da Fieno Delucchi's rho=-0.64
            for t in range(len(p_i)):
                sv = float(k["a"][p_i[t]])
                if sv <= 0:
                    continue
                kl = int(p_le[t] - p_ls[t])
                kbl = kl if kl <= 5 else (6 if kl <= 8 else 7)
                for j in range(p_ls[t], p_le[t]):
                    obs_all_dists.append(float(p_le[t] - j))
                    obs_all_fracs.append(float(k["a"][j]) / sv)
                    obs_all_kbins.append(kbl)
                kr = int(p_re[t] - p_rs[t])
                kbr = kr if kr <= 5 else (6 if kr <= 8 else 7)
                for j in range(p_rs[t], p_re[t]):
                    obs_all_dists.append(float(j - p_rs[t] + 1))
                    obs_all_fracs.append(float(k["a"][j]) / sv)
                    obs_all_kbins.append(kbr)

        kfg_n, kfg_es = gt_map.get(k["kh_canon"], (k["n"], 0))
        in_gt = k["kh_canon"] in gt_map
        obs_rows.append(dict(
            kh_id=k["kh_id"], kh_canon=k["kh_canon"], kfg_id=k["kfg_id"], reg=k["reg"],
            n_p=k["n"], n_anud=k["n_anud"], kfg_n=kfg_n, in_gt=in_gt,
            obs_pps=npps, obs_cps=ncps, obs_ips=nips, obs_tot=tot, obs_loc_exp=nloc,
            kfg_es=kfg_es, de_flag=de_flag,
            known_rv=k["known_rv"], mixed_rv=k["mixed_rv"], frac_fixed_m4=k["frac_fixed_m4"],
        ))
    df_obs = pd.DataFrame(obs_rows)

    # Validation on intersection 689 ∩ KFG_GT (same-N subset and full matched subset)
    gt_matched = df_obs[df_obs["in_gt"]].copy()
    gt_same_n = gt_matched[gt_matched["n_p"] == gt_matched["kfg_n"]].copy()
    val_r_all = float(np.corrcoef(gt_matched["obs_tot"], gt_matched["kfg_es"])[0, 1])
    val_r_same_n = float(np.corrcoef(gt_same_n["obs_tot"], gt_same_n["kfg_es"])[0, 1])
    val_w1_same_n = float(((gt_same_n["obs_tot"] - gt_same_n["kfg_es"]).abs() <= 1).mean())
    val_exact_same_n = float((gt_same_n["obs_tot"] == gt_same_n["kfg_es"]).mean())

    # Validate KH0326.xlsx and KH0696.xlsx
    npps_326, ncps_326, nips_326, nloc_326, _, p326_i, p326_ls, p326_le, p326_rs, p326_re = detect_equal_sums_khipu(
        kh0326["a"], kh0326["col_arr"], kh0326["gid"], kh0326["gi"], kh0326["ng"], kh0326["maxi"]
    )
    cords_326 = [kh0326["names"][int(idx)] for idx in p326_i]
    npps_696, ncps_696, nips_696, nloc_696, _, p696_i, p696_ls, p696_le, p696_rs, p696_re = detect_equal_sums_khipu(
        kh0696["a"], kh0696["col_arr"], kh0696["gid"], kh0696["gi"], kh0696["ng"], kh0696["maxi"]
    )
    cords_696 = [kh0696["names"][int(idx)] for idx in p696_i]
    de_696 = detect_double_entry_class(kh0696["a"], kh0696["gid"], kh0696["ng"])

    # Also validate on the 12 khipus with exact published per-type counts in KFG
    kfg_type_ref = {
        "KH0326": (5, 0, 0), "KH0252": (3, 38, 0), "KH0428": (12, 46, 1),
        "KH0258": (25, 30, 2), "KH0156": (22, 23, 4), "KH0246": (31, 5, 3),
        "KH0349": (29, 20, 2), "KH0468": (39, 0, 0), "KH0240": (45, 59, 3),
        "KH0082": (85, 125, 26), "KH0674": (50, 33, 8),
    }
    ref_cmp = []
    for kh_r, (rp, rc, ri) in kfg_type_ref.items():
        sub = df_obs[df_obs["kh_canon"] == kh_r]
        if len(sub):
            r0 = sub.iloc[0]
            ref_cmp.append((kh_r, rp, int(r0["obs_pps"]), rc, int(r0["obs_cps"]), ri, int(r0["obs_ips"])))
    r_pps = float(np.corrcoef([x[1] for x in ref_cmp], [x[2] for x in ref_cmp])[0, 1])
    r_cps = float(np.corrcoef([x[3] for x in ref_cmp], [x[4] for x in ref_cmp])[0, 1])
    r_ips = float(np.corrcoef([x[5] for x in ref_cmp], [x[6] for x in ref_cmp])[0, 1])

    print(f"  Matched GT khipus: {len(gt_matched)} / {len(gt_map)} (same-N: {len(gt_same_n)})")
    print(f"  All matched r={val_r_all:.4f} | Same-N r={val_r_same_n:.4f} | exact={100*val_exact_same_n:.1f}% | within ±1={100*val_w1_same_n:.1f}%")
    print(f"  Per-detector ref r (n={len(ref_cmp)}): PPS r={r_pps:.4f}, CPS r={r_cps:.4f}, IPS r={r_ips:.4f}")
    print(f"  KH0326.xlsx: PPS={npps_326} ({cords_326}), CPS={ncps_326}, IPS={nips_326} (esperado KFG: 5 = p8,p38,p48,p54,p56)")
    print(f"  KH0696.xlsx: PPS={npps_696} ({cords_696}), CPS={ncps_696}, IPS={nips_696}, double_entry_class={de_696} (esperado KFG: 1 = p32)")

    # ==========================================================================
    # RUN CORPUS NULLS (M1, M2, M2_pos, M4) x B=1000 in parallel!
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] Ejecutando nulos de corpus (M1, M2, M2_pos, M4) x B={B_CORPUS} sobre {N_KH} quipus...")
    off = np.zeros(N_KH + 1, dtype=np.int64)
    for i, k in enumerate(khipus):
        off[i + 1] = off[i] + k["n"]
    A_all = np.concatenate([k["a"] for k in khipus])
    COL_all = np.concatenate([k["col"] for k in khipus])
    GID_all = np.concatenate([k["gid"] for k in khipus])
    GI_all = np.concatenate([k["gi"] for k in khipus])
    WHITE_all = np.concatenate([k["wh"] for k in khipus])
    S_M1 = np.concatenate([k["s_m1"] for k in khipus])
    S_M2 = np.concatenate([k["s_m2"] for k in khipus])
    S_M2P = np.concatenate([k["s_m2p"] for k in khipus])
    S_M4 = np.concatenate([k["s_m4"] for k in khipus])
    ng_arr = np.array([k["ng"] for k in khipus], dtype=np.int64)
    maxi_arr = np.array([k["maxi"] for k in khipus], dtype=np.int64)

    (
        tot_pps, tot_cps, tot_ips, tot_loc, n_kh_ge1,
        white_num, white_den, de_count_m2,
        grad_unstrat_m1, grad_strat_m1,
        kh_tot_m2, kh_has_es_m1
    ) = run_corpus_nulls(
        A_all, COL_all, GID_all, GI_all, WHITE_all,
        S_M1, S_M2, S_M2P, S_M4,
        off, ng_arr, maxi_arr, N_KH, B_CORPUS, SEED
    )
    print(f"[{time.time()-t0:.1f}s] Nulos de corpus completados.")

    # ==========================================================================
    # P08.1a & P08.1b: Corpus prevalence, totals, local/expensive, BH per khipu, Poisson diagnosis
    # ==========================================================================
    obs_pps_sum = int(df_obs["obs_pps"].sum())
    obs_cps_sum = int(df_obs["obs_cps"].sum())
    obs_ips_sum = int(df_obs["obs_ips"].sum())
    obs_tot_sum = int(df_obs["obs_tot"].sum())
    obs_loc_sum = int(df_obs["obs_loc_exp"].sum())
    obs_n_kh_ge1 = int((df_obs["obs_tot"] > 0).sum())

    tot_all = tot_pps + tot_cps + tot_ips
    p_1a_m1 = float((np.sum(tot_all[0] >= obs_tot_sum) + 1) / (B_CORPUS + 1))
    p_1a_m2 = float((np.sum(tot_all[1] >= obs_tot_sum) + 1) / (B_CORPUS + 1))
    p_1a_m4 = float((np.sum(tot_all[3] >= obs_tot_sum) + 1) / (B_CORPUS + 1))
    p_1b_m1 = float((np.sum(tot_loc[0] >= obs_loc_sum) + 1) / (B_CORPUS + 1))
    p_1b_m2 = float((np.sum(tot_loc[1] >= obs_loc_sum) + 1) / (B_CORPUS + 1))
    p_1b_m4 = float((np.sum(tot_loc[3] >= obs_loc_sum) + 1) / (B_CORPUS + 1))

    # Per-khipu M2 empirical p-value & BH (over testable khipus: obs>0 or max(null)>0)
    per_kh_p_m2 = np.ones(N_KH, dtype=np.float64)
    testable_mask = np.zeros(N_KH, dtype=bool)
    for idx in range(N_KH):
        o = int(df_obs.loc[idx, "obs_tot"])
        if o > 0 or int(kh_tot_m2[idx].max()) > 0:
            testable_mask[idx] = True
            per_kh_p_m2[idx] = (int(np.sum(kh_tot_m2[idx] >= o)) + 1.0) / (B_CORPUS + 1.0)
    # Refine top per-khipu candidates (p <= 0.02) to B=5000
    top_kh_idx = np.where(testable_mask & (per_kh_p_m2 <= 0.02))[0]
    rng_ref = np.random.default_rng(SEED + 5000)
    for idx in top_kh_idx:
        k = khipus[idx]
        o = int(df_obs.loc[idx, "obs_tot"])
        ge = 0
        ap = np.empty(k["n"], dtype=np.int64)
        np.random.seed(int(rng_ref.integers(1, 2**31 - 1)))
        for _ in range(5000):
            permute_strata(k["a"], k["s_m2"], 5, ap)
            npps_, ncps_, nips_, _, _, _, _, _, _, _ = detect_equal_sums_khipu(ap, k["col"], k["gid"], k["gi"], k["ng"], k["maxi"])
            if npps_ + ncps_ + nips_ >= o:
                ge += 1
        per_kh_p_m2[idx] = (ge + 1.0) / 5001.0

    q_kh_m2 = np.ones(N_KH, dtype=np.float64)
    q_kh_m2[testable_mask] = bh_adjust(per_kh_p_m2[testable_mask])
    df_obs["E_M2"] = kh_tot_m2.mean(axis=1)
    df_obs["p_M2"] = per_kh_p_m2
    df_obs["q_BH_M2"] = q_kh_m2
    df_obs.to_csv(DIR / "equal_sums_por_quipu.csv", index=False)

    # Analytical Poisson diagnosis
    # Compute Da Fieno Delucchi's lambda = sum(N_k / V_bar^2) over obs ES khipus
    es_sum_vals = []
    for k in khipus:
        _, _, _, _, es_m, _, _, _, _, _ = detect_equal_sums_khipu(k["a"], k["col"], k["gid"], k["gi"], k["ng"], k["maxi"])
        es_sum_vals.extend(k["a"][es_m == 1].tolist())
    vbar_es = float(np.mean(es_sum_vals)) if es_sum_vals else 71.5
    lam_poisson = float(df_obs.loc[df_obs["obs_tot"] > 0, "n_p"].sum() / (vbar_es ** 2))
    # Fit empirical power-law exponent of E_M2 vs n_p (for khipus with E_M2 > 0.1)
    m_fit = df_obs["E_M2"] > 0.1
    slope_m2 = float(np.polyfit(np.log10(df_obs.loc[m_fit, "n_p"]), np.log10(df_obs.loc[m_fit, "E_M2"]), 1)[0]) if m_fit.sum() >= 10 else np.nan
    m_fit_obs = df_obs["obs_tot"] > 0
    slope_obs = float(np.polyfit(np.log10(df_obs.loc[m_fit_obs, "n_p"]), np.log10(df_obs.loc[m_fit_obs, "obs_tot"]), 1)[0]) if m_fit_obs.sum() >= 10 else np.nan

    print(f"\n--- P08.1a / P08.1b Resultados ---")
    print(f"  Obs Total={obs_tot_sum} (PPS={obs_pps_sum}, CPS={obs_cps_sum}, IPS={obs_ips_sum}) | >=1 ES: {obs_n_kh_ge1}/{N_KH} ({100*obs_n_kh_ge1/N_KH:.1f}%)")
    for m_i, nm in [(0, "M1"), (1, "M2"), (3, "M4")]:
        em = float(tot_all[m_i].mean())
        ep = float(tot_pps[m_i].mean()); ec = float(tot_cps[m_i].mean()); ei = float(tot_ips[m_i].mean())
        ekh = float(n_kh_ge1[m_i].mean())
        print(f"  Nulo {nm}: E[Tot]={em:.1f} (frac azar={em/obs_tot_sum:.3f}) | PPS={ep:.1f}, CPS={ec:.1f}, IPS={ei:.1f} | E[>=1]={ekh:.1f} ({100*ekh/N_KH:.1f}%)")
    print(f"  Poisson roto (N/Vbar^2): lambda={lam_poisson:.2f} (vs E[M2]={tot_all[1].mean():.1f}, subestimación={tot_all[1].mean()/lam_poisson:.0f}x!)")
    print(f"  Exponente ley de potencias vs N: obs={slope_obs:.2f}, nulo M2={slope_m2:.2f}")
    print(f"  Local & caro (ambos adyacentes y S>=100): Obs={obs_loc_sum} | E[M1]={tot_loc[0].mean():.2f}, E[M2]={tot_loc[1].mean():.2f}, E[M4]={tot_loc[3].mean():.2f} | p_M2={p_1b_m2:.4f}")
    print(f"  Quipus individuales q_BH(M2) < 0.05: {int((q_kh_m2 < 0.05).sum())} de {int(testable_mask.sum())} testables")

    # ==========================================================================
    # P08.2: Directed audit of KH0326 (UR090, Santa Valley) on KH0326.xlsx (B=10 000)
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] --- P08.2: Auditoría dirigida de KH0326.xlsx (B={B_CASE:,}) ---")
    a326 = kh0326["a"]
    n326 = kh0326["n"]  # 108 = 18 x 6
    obs_326_tot = npps_326 + ncps_326 + nips_326
    s326_m1 = np.array([1 if v > 0 else 0 for v in a326], dtype=np.int64)
    s326_m2 = np.array([digit_cls(int(v)) for v in a326], dtype=np.int64)
    # Column-wise permutation across 18 rows of 6 cords (M3c) and row-block permutation (M3a)
    rng326 = np.random.default_rng(SEED + 326)
    cnt_326 = {"M1": np.zeros(B_CASE, dtype=np.int32), "M2": np.zeros(B_CASE, dtype=np.int32),
               "M3a": np.zeros(B_CASE, dtype=np.int32), "M3c": np.zeros(B_CASE, dtype=np.int32)}
    rv_balance_hits = {"M1": 0, "M2": 0, "M3c": 0}
    rv_balance_den = {"M1": 0, "M2": 0, "M3c": 0}
    atts_326 = kh0326["atts"]

    # Check observed R/V balance of the 5 KH0326 Equal Sums
    kh0326_details = []
    for t in range(len(p326_i)):
        ci = int(p326_i[t])
        l_atts = atts_326[p326_ls[t]:p326_le[t]].tolist()
        r_atts = atts_326[p326_rs[t]:p326_re[t]].tolist()
        kh0326_details.append(dict(
            cord=kh0326["names"][ci], idx=ci, value=int(a326[ci]),
            color=kh0326["cols"][ci], att=atts_326[ci],
            L_span=f"{kh0326['names'][p326_ls[t]]}-{kh0326['names'][p326_le[t]-1]}",
            L_len=int(p326_le[t] - p326_ls[t]), L_vals=a326[p326_ls[t]:p326_le[t]].tolist(),
            L_all_V=all(x == "V" for x in l_atts),
            R_span=f"{kh0326['names'][p326_rs[t]]}-{kh0326['names'][p326_re[t]-1]}",
            R_len=int(p326_re[t] - p326_rs[t]), R_vals=a326[p326_rs[t]:p326_re[t]].tolist(),
            R_all_R=all(x == "R" for x in r_atts),
        ))

    ap = np.empty(n326, dtype=np.int64)
    for rep in range(B_CASE):
        # M1
        np.random.seed(int(rng326.integers(1, 2**31 - 1)))
        permute_strata(a326, s326_m1, 2, ap)
        p_, c_, i_, _, _, pi_, pls_, ple_, prs_, pre_ = detect_equal_sums_khipu(
            ap, kh0326["col_arr"], kh0326["gid"], kh0326["gi"], kh0326["ng"], kh0326["maxi"]
        )
        cnt_326["M1"][rep] = p_ + c_ + i_
        for t in range(len(pi_)):
            rv_balance_den["M1"] += 1
            if np.all(atts_326[pls_[t]:ple_[t]] == "V") and np.all(atts_326[prs_[t]:pre_[t]] == "R"):
                rv_balance_hits["M1"] += 1

        # M2
        np.random.seed(int(rng326.integers(1, 2**31 - 1)))
        permute_strata(a326, s326_m2, 5, ap)
        p_, c_, i_, _, _, pi_, pls_, ple_, prs_, pre_ = detect_equal_sums_khipu(
            ap, kh0326["col_arr"], kh0326["gid"], kh0326["gi"], kh0326["ng"], kh0326["maxi"]
        )
        cnt_326["M2"][rep] = p_ + c_ + i_
        for t in range(len(pi_)):
            rv_balance_den["M2"] += 1
            if np.all(atts_326[pls_[t]:ple_[t]] == "V") and np.all(atts_326[prs_[t]:pre_[t]] == "R"):
                rv_balance_hits["M2"] += 1

        # M3a (permute 18 rows of 6 cords)
        mat = a326.reshape(18, 6)
        ap3a = mat[rng326.permutation(18)].reshape(-1).copy()
        p_, c_, i_, _, _, _, _, _, _, _ = detect_equal_sums_khipu(
            ap3a, kh0326["col_arr"], kh0326["gid"], kh0326["gi"], kh0326["ng"], kh0326["maxi"]
        )
        cnt_326["M3a"][rep] = p_ + c_ + i_

        # M3c (permute non-zero values within each of the 6 columns across the 18 rows, preserving 0s)
        ap3c_mat = mat.copy()
        for col_j in range(6):
            nz = np.where(ap3c_mat[:, col_j] > 0)[0]
            if len(nz) > 1:
                ap3c_mat[nz, col_j] = rng326.permutation(ap3c_mat[nz, col_j])
        ap3c = ap3c_mat.reshape(-1).copy()
        p_, c_, i_, _, _, pi_, pls_, ple_, prs_, pre_ = detect_equal_sums_khipu(
            ap3c, kh0326["col_arr"], kh0326["gid"], kh0326["gi"], kh0326["ng"], kh0326["maxi"]
        )
        cnt_326["M3c"][rep] = p_ + c_ + i_
        for t in range(len(pi_)):
            rv_balance_den["M3c"] += 1
            if np.all(atts_326[pls_[t]:ple_[t]] == "V") and np.all(atts_326[prs_[t]:pre_[t]] == "R"):
                rv_balance_hits["M3c"] += 1

    p326 = {nm: float((np.sum(arr >= obs_326_tot) + 1) / (B_CASE + 1)) for nm, arr in cnt_326.items()}
    e326 = {nm: float(arr.mean()) for nm, arr in cnt_326.items()}
    p_prim_2 = max(p326["M2"], p326["M3c"])
    obs_326_rv_bal = sum(1 for x in kh0326_details if x["L_all_V"] and x["R_all_R"])
    print(f"  KH0326 Obs={obs_326_tot} | E[M1]={e326['M1']:.2f} (p={p326['M1']:.4f}), E[M2]={e326['M2']:.2f} (p={p326['M2']:.4f}), E[M3a]={e326['M3a']:.2f} (p={p326['M3a']:.4f}), E[M3c]={e326['M3c']:.2f} (p={p326['M3c']:.4f})")
    print(f"  KH0326 p_primario max(M2, M3c) = {p_prim_2:.4f}")
    print(f"  KH0326 balance V-izq/R-der: obs={obs_326_rv_bal}/{obs_326_tot} ({100*obs_326_rv_bal/obs_326_tot:.1f}%) | tasa nula M1={100*rv_balance_hits['M1']/max(rv_balance_den['M1'],1):.1f}%, M2={100*rv_balance_hits['M2']/max(rv_balance_den['M2'],1):.1f}%, M3c={100*rv_balance_hits['M3c']/max(rv_balance_den['M3c'],1):.1f}%")

    # ==========================================================================
    # P08.3: KH0696 & A Priori Double-Entry Class across N=690 (689 + KH0696) + C=L+R tautology test!
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] --- P08.3: Clase doble entrada (N=690) y diagnóstico de KH0696 ---")
    # Add KH0696 M2 replicates to de_count_m2 for the 690-khipu universe
    a696 = kh0696["a"]
    s696_m1 = np.array([1 if v > 0 else 0 for v in a696], dtype=np.int64)
    s696_m2 = np.array([digit_cls(int(v)) for v in a696], dtype=np.int64)
    rng696 = np.random.default_rng(SEED + 696)

    de_696_m2_1k = np.zeros(B_CORPUS, dtype=np.int64)
    ap6 = np.empty(kh0696["n"], dtype=np.int64)
    for rep in range(B_CORPUS):
        np.random.seed(int(rng696.integers(1, 2**31 - 1)))
        permute_strata(a696, s696_m2, 5, ap6)
        de_696_m2_1k[rep] = detect_double_entry_class(ap6, kh0696["gid"], kh0696["ng"])

    obs_de_690 = len(obs_de_khipus) + int(de_696)
    de_690_m2 = de_count_m2 + de_696_m2_1k
    p_prim_3 = float((np.sum(de_690_m2 >= obs_de_690) + 1) / (B_CORPUS + 1))

    # KH0696-specific diagnostics (B=10,000): (i) >=1 ES, (ii) DE class, (iii) C=L+R tautology on p1..p31!
    kh696_es_m1 = 0; kh696_es_m2 = 0
    kh696_de_m1 = 0; kh696_de_m2 = 0
    for _ in range(B_CASE):
        np.random.seed(int(rng696.integers(1, 2**31 - 1)))
        permute_strata(a696, s696_m1, 2, ap6)
        p_, c_, i_, _, _, _, _, _, _, _ = detect_equal_sums_khipu(ap6, kh0696["col_arr"], kh0696["gid"], kh0696["gi"], kh0696["ng"], kh0696["maxi"])
        if p_ + c_ + i_ >= 1:
            kh696_es_m1 += 1
        if detect_double_entry_class(ap6, kh0696["gid"], kh0696["ng"]) == 1:
            kh696_de_m1 += 1

        np.random.seed(int(rng696.integers(1, 2**31 - 1)))
        permute_strata(a696, s696_m2, 5, ap6)
        p_, c_, i_, _, _, _, _, _, _, _ = detect_equal_sums_khipu(ap6, kh0696["col_arr"], kh0696["gid"], kh0696["gi"], kh0696["ng"], kh0696["maxi"])
        if p_ + c_ + i_ >= 1:
            kh696_es_m2 += 1
        if detect_double_entry_class(ap6, kh0696["gid"], kh0696["ng"]) == 1:
            kh696_de_m2 += 1

    # TAUTOLOGY TEST: hold g4-g5 fixed (149, 68, 81, 33, 8, 27, 13) and permute p1..p31 (10,000 times):
    # How often does SOME contiguous subinterval C of p1..p31 sum to 68, AND how often is it flanked by LK + RK == 13 (forcing L + R = C = 68)?
    p31_vals = a696[:31].copy()
    hit_c68 = 0
    hit_c68_and_flank13 = 0
    hit_c68_flank13_and_33 = 0
    for _ in range(B_CASE):
        perm31 = rng696.permutation(p31_vals)
        pref31 = np.zeros(32, dtype=np.int64)
        pref31[1:] = np.cumsum(perm31)
        found_c = False
        found_cf = False
        for s in range(1, 30):
            # target pref[e] = pref[s] + 68
            t = pref31[s] + 68
            e = int(np.searchsorted(pref31, t))
            if e <= 30 and pref31[e] == t and (e - s) >= 2:
                found_c = True
                if perm31[s - 1] + perm31[e] == 13:
                    found_cf = True
                    break
        if found_c:
            hit_c68 += 1
        if found_cf:
            hit_c68_and_flank13 += 1
            # Also check if any subinterval of L (0..s-1) sums to 33 (g5p3=33)
            # check any contiguous subrange of perm31 summing to 33
            for s2 in range(31):
                t2 = pref31[s2] + 33
                e2 = int(np.searchsorted(pref31, t2))
                if e2 <= 31 and pref31[e2] == t2 and (e2 - s2) >= 2:
                    hit_c68_flank13_and_33 += 1
                    break

    print(f"  Clase doble entrada (N=690): obs={obs_de_690} (en 689: {obs_de_khipus}, KH0696={de_696}) | E[M2]={de_690_m2.mean():.3f} | p_LEE={p_prim_3:.4f}")
    print(f"  KH0696 específico (B=10k): P(>=1 ES | M1)={kh696_es_m1/B_CASE:.3f}, P(>=1 ES | M2)={kh696_es_m2/B_CASE:.3f} | P(DE | M1)={kh696_de_m1/B_CASE:.4f}, P(DE | M2)={kh696_de_m2/B_CASE:.4f}")
    print(f"  TAUTOLOGÍA C=L+R en p1..p31 (g4-g5 fijos, B=10k): P(∃C=68)={100*hit_c68/B_CASE:.1f}%, P(∃C=68 y LK+RK=13 => L+R=C)={100*hit_c68_and_flank13/B_CASE:.1f}%, + ∃subtramo=33: {100*hit_c68_flank13_and_33/B_CASE:.1f}%")

    # ==========================================================================
    # P08.4: Center-out value gradient (rho = -0.64) — stratified & khipu-weighted vs M1
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] --- P08.4: Gradiente centro-afuera (rho = -0.64) ---")
    obs_rho_pooled = float(stats.spearmanr(obs_all_dists, obs_all_fracs).statistic) if len(obs_all_dists) > 3 else np.nan
    obs_rho_kh_unstrat = float(np.mean(obs_grad_unstrat_kh)) if obs_grad_unstrat_kh else np.nan
    obs_rho_kh_strat = float(np.mean(obs_grad_strat_kh)) if obs_grad_strat_kh else np.nan
    # Per-k-bin observed pooled rho
    obs_by_k = {}
    d_arr = np.asarray(obs_all_dists); f_arr = np.asarray(obs_all_fracs); kb_arr = np.asarray(obs_all_kbins)
    for kb, lbl in [(2, "k=2"), (3, "k=3"), (4, "k=4"), (5, "k=5"), (6, "k=6-8"), (7, "k>=9")]:
        mk = kb_arr == kb
        if mk.sum() >= 10:
            obs_by_k[lbl] = dict(n=int(mk.sum()), rho=round(float(stats.spearmanr(d_arr[mk], f_arr[mk]).statistic), 4))

    valid_st = grad_strat_m1[~np.isnan(grad_strat_m1)]
    valid_un = grad_unstrat_m1[~np.isnan(grad_unstrat_m1)]
    e_grad_un_m1 = float(valid_un.mean())
    e_grad_st_m1 = float(valid_st.mean())
    delta_rho_strat = obs_rho_kh_strat - e_grad_st_m1
    p_prim_4 = float((np.sum(valid_st <= obs_rho_kh_strat + 1e-12) + 1) / (len(valid_st) + 1))

    # Khipu bootstrap CI for obs_rho_kh_strat
    rng_bs = np.random.default_rng(SEED + 404)
    arr_st_kh = np.asarray(obs_grad_strat_kh)
    bs_means = [float(rng_bs.choice(arr_st_kh, size=len(arr_st_kh), replace=True).mean()) for _ in range(2000)]
    ci_st_lo, ci_st_hi = float(np.percentile(bs_means, 2.5)), float(np.percentile(bs_means, 97.5))

    print(f"  Pooled sin estratificar (réplica §6): obs rho = {obs_rho_pooled:.4f} (KFG reportó -0.5859 PPS / -0.6350 All)")
    print(f"  Media por quipu SIN estratificar: obs = {obs_rho_kh_unstrat:.4f} | nulo M1 = {e_grad_un_m1:.4f}")
    print(f"  Media por quipu ESTRATIFICADA por k: obs = {obs_rho_kh_strat:.4f} [IC95 {ci_st_lo:.4f}, {ci_st_hi:.4f}] | nulo M1 = {e_grad_st_m1:.4f} | Δρ = {delta_rho_strat:+.4f} | p_M1 = {p_prim_4:.4f}")
    print(f"  Observado por bin k: {obs_by_k}")

    # ==========================================================================
    # P08.5a: Mixed R/V enrichment (logistic model with spline(log n_anud) + reg, p_M1)
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] --- P08.5a: Uniones mixtas R/V (controlando tamaño + registrador) ---")
    rv_mask = df_obs["known_rv"].values
    df_rv = df_obs[rv_mask].reset_index(drop=True)
    y_rv_obs = (df_rv["obs_tot"].values > 0).astype(int)
    x_mixed = df_rv["mixed_rv"].values.astype(float).reshape(-1, 1)
    log_n = np.log1p(df_rv["n_anud"].values.astype(float)).reshape(-1, 1)
    spl = SplineTransformer(n_knots=4, degree=3, include_bias=False).fit_transform(log_n)
    reg_dummies = pd.get_dummies(df_rv["reg"], drop_first=True, dtype=float).values
    X_rv = np.hstack([x_mixed, spl, reg_dummies])

    def fit_beta_rv(y_vec):
        if y_vec.sum() < 5 or (len(y_vec) - y_vec.sum()) < 5:
            return 0.0
        clf = LogisticRegression(C=10.0, max_iter=500, solver="lbfgs")
        clf.fit(X_rv, y_vec)
        return float(clf.coef_[0, 0])

    beta_rv_obs = fit_beta_rv(y_rv_obs)
    or_rv_obs = math.exp(beta_rv_obs)
    # Raw rates for direct comparison with §3.10
    raw_rv_all = float(df_rv["mixed_rv"].mean())
    raw_rv_es = float(df_rv.loc[df_rv["obs_tot"] > 0, "mixed_rv"].mean())
    raw_rv_no_es = float(df_rv.loc[df_rv["obs_tot"] == 0, "mixed_rv"].mean())

    beta_rv_m1 = np.empty(B_CORPUS, dtype=np.float64)
    raw_rv_es_m1 = np.empty(B_CORPUS, dtype=np.float64)
    for rep in range(B_CORPUS):
        y_rep = kh_has_es_m1[rv_mask, rep].astype(int)
        beta_rv_m1[rep] = fit_beta_rv(y_rep)
        raw_rv_es_m1[rep] = float(df_rv.loc[y_rep == 1, "mixed_rv"].mean()) if y_rep.sum() > 0 else np.nan
    p_prim_5a = float((np.sum(beta_rv_m1 >= beta_rv_obs - 1e-12) + 1) / (B_CORPUS + 1))

    print(f"  Quipus con unión conocida: {len(df_rv)} | mixed_RV bruto: todos={100*raw_rv_all:.1f}%, ES={100*raw_rv_es:.1f}% (nulo M1={100*np.nanmean(raw_rv_es_m1):.1f}%), sin ES={100*raw_rv_no_es:.1f}%")
    print(f"  Logística ajustada: beta_obs={beta_rv_obs:+.4f} (OR={or_rv_obs:.3f}) | E[beta_M1]={beta_rv_m1.mean():+.4f} | p_M1={p_prim_5a:.4f}")

    # ==========================================================================
    # P08.5b: White cord predominance (color_base == 'W') vs M2_pos
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] --- P08.5b: Predominio color blanco (color_base == 'W') ---")
    obs_white_prop = obs_es_cords_white_num / max(obs_es_cords_white_den, 1)
    obs_white_bg = float(np.mean(WHITE_all))
    m1_white_props = white_num[0] / np.maximum(white_den[0], 1)
    m2_white_props = white_num[1] / np.maximum(white_den[1], 1)
    m2p_white_props = white_num[2] / np.maximum(white_den[2], 1)
    p_prim_5b = float((np.sum(m2p_white_props >= obs_white_prop - 1e-12) + 1) / (B_CORPUS + 1))
    print(f"  Color base 'W': fondo corpus={100*obs_white_bg:.1f}% | ES obs={100*obs_white_prop:.1f}% ({obs_es_cords_white_num}/{obs_es_cords_white_den}, media por quipu={100*np.mean(obs_white_per_kh):.1f}%)")
    print(f"  Nulos: M1={100*m1_white_props.mean():.1f}%, M2={100*m2_white_props.mean():.1f}%, M2_pos={100*m2p_white_props.mean():.1f}% | p_M2_pos={p_prim_5b:.4f}")

    # ==========================================================================
    # P08.6: Architectural Taxonomy (Waterfall/Pyramid/Apex/Cascade/Distributed/Multi-root) vs M2 (B=1000)
    # ==========================================================================
    print(f"\n[{time.time()-t0:.1f}s] --- P08.6: Taxonomía arquitectónica vs M2 (B={B_CORPUS}) ---")
    arch_labels_names = ["Waterfall", "Pyramid", "Apex", "Cascade", "Distributed", "Multi-root"]
    obs_comps = []
    for k in khipus:
        obs_comps.extend(extract_arch_components_for_khipu(k["a"], k["col"], k["gid"], k["gi"], k["ng"], k["maxi"]))
    obs_sizes = np.array([c[0] for c in obs_comps], dtype=np.int64)
    obs_lmat = np.array([c[1] for c in obs_comps], dtype=np.float64)
    obs_prev_all = obs_lmat.mean(axis=0) if len(obs_lmat) else np.zeros(6)
    # Terciles of component size n_nodos from observed
    t1, t2 = float(np.percentile(obs_sizes, 33.333)), float(np.percentile(obs_sizes, 66.667))

    def stratified_prev_vec(comps):
        """Returns 3 x 5 matrix of prevalences (3 size terciles x 5 taxonomy labels)."""
        out = np.zeros((3, 5), dtype=np.float64)
        cnts = np.zeros(3, dtype=np.int64)
        for sz, lbls in comps:
            b = 0 if sz <= t1 else (1 if sz <= t2 else 2)
            cnts[b] += 1
            for j in range(5):
                out[b, j] += lbls[j]
        for b in range(3):
            if cnts[b] > 0:
                out[b] /= cnts[b]
        return out

    obs_strat_mat = stratified_prev_vec(obs_comps)

    active_kh = np.array([i for i in range(N_KH) if df_obs.loc[i, "obs_tot"] > 0 or int(kh_tot_m2[i].max()) > 0], dtype=np.int64)
    print(f"  Quipus activos para taxonomía de grafos: {len(active_kh)} | Componentes observados: {len(obs_comps)} (terciles n_nodos: <= {t1:.0f}, <= {t2:.0f})")

    rep_strat_mats, rep_prev_all, rep_n_comps = run_arch_nulls_m2(
        A_all, COL_all, GID_all, GI_all, S_M2, off, ng_arr, maxi_arr,
        active_kh, B_CORPUS, t1, t2, SEED + 606
    )

    e_strat_mat = rep_strat_mats.mean(axis=0)
    # TVD averaged over the 3 terciles (L1 distance / 5 normalized across labels)
    tvd_obs = float(np.mean(np.abs(obs_strat_mat - e_strat_mat)))
    tvd_reps = np.mean(np.abs(rep_strat_mats - e_strat_mat[None, :, :]), axis=(1, 2))
    p_prim_6 = float((np.sum(tvd_reps >= tvd_obs - 1e-12) + 1) / (B_CORPUS + 1))

    print(f"  Componentes: obs={len(obs_comps)} vs E[M2]={rep_n_comps.mean():.1f}")
    for j, nm in enumerate(arch_labels_names):
        print(f"    {nm:12s}: obs={100*obs_prev_all[j]:5.1f}% | E[M2]={100*rep_prev_all[:, j].mean():5.1f}% (diff={100*(obs_prev_all[j]-rep_prev_all[:, j].mean()):+5.1f} pp)")
    print(f"  TVD estratificada (obs vs E[M2]): {tvd_obs:.4f} | E[TVD_M2]={tvd_reps.mean():.4f} | p_M2={p_prim_6:.4f}")

    # ==========================================================================
    # HOLM ADJUSTMENT (exact m = 8 family) & FROZEN BINARY VERDICTS
    # ==========================================================================
    raw_p = {
        "P08.1a": p_1a_m2,
        "P08.1b": p_1b_m2,
        "P08.2": p_prim_2,
        "P08.3": p_prim_3,
        "P08.4": p_prim_4,
        "P08.5a": p_prim_5a,
        "P08.5b": p_prim_5b,
        "P08.6": p_prim_6,
    }
    holm_p = holm_adjust(raw_p)

    # Ordered binary verdicts per P08 v1.1
    e_m2_tot = float(tot_all[1].mean())
    if holm_p["P08.1a"] < 0.05 and (obs_tot_sum / max(e_m2_tot, 1e-9)) > 1.5 and p_1a_m4 < 0.05:
        v_1a = "EXCESO_GLOBAL_ROBUSTO"
    elif holm_p["P08.1a"] < 0.05 and (obs_tot_sum / max(e_m2_tot, 1e-9)) > 1.5 and p_1a_m4 >= 0.05:
        v_1a = "EXCESO_EXPLICADO_POR_SUMAS_ORDINARIAS"
    elif holm_p["P08.1b"] < 0.05:
        v_1a = "SEÑAL_SOLO_LOCAL"
    else:
        v_1a = "ARTEFACTO_DE_TASA_BASE_PURO"

    verdicts = {
        "P08.1a": v_1a,
        "P08.1b": "SEÑAL_LOCAL_CARA_REAL" if holm_p["P08.1b"] < 0.05 else "SIN_SEÑAL_LOCAL_CARA",
        "P08.2": "KH0326_EXCEDE_NULO" if holm_p["P08.2"] < 0.05 else "KH0326_COMPATIBLE_CON_AZAR_O_COLUMNAS",
        "P08.3": "CLASE_DOBLE_ENTRADA_EXCEPCIONAL" if holm_p["P08.3"] < 0.05 else "COMPATIBLE_CON_LEE_CORPUS",
        "P08.4": "ORDENAMIENTO_REAL" if (holm_p["P08.4"] < 0.05 and delta_rho_strat <= -0.05) else "ARTEFACTO_MECANICO_Y_STOPPING_TIME",
        "P08.5a": "ASOCIACION_RV_REAL" if (holm_p["P08.5a"] < 0.05 and or_rv_obs > 1.0) else "CONFUNDIDO_POR_TAMANO_O_REGISTRADOR",
        "P08.5b": "EXCESO_BLANCO_REAL" if holm_p["P08.5b"] < 0.05 else "EXPLICADO_POR_MAGNITUD_Y_POSICION",
        "P08.6": "ARQUITECTURA_EXCEDE_AZAR" if holm_p["P08.6"] < 0.05 else "ARTEFACTO_GEOMETRICO_DEL_GRAFO",
    }

    summary = dict(
        preregistro="P08 v1.1 post-equipo-rojo",
        seed=SEED,
        elapsed_sec=round(time.time() - t0, 1),
        validacion_gate0=dict(
            matched_gt=len(gt_matched), same_n_gt=len(gt_same_n),
            r_all_matched=round(val_r_all, 5), r_same_n=round(val_r_same_n, 5),
            exact_same_n=round(val_exact_same_n, 4), within1_same_n=round(val_w1_same_n, 4),
            per_detector_ref_r=dict(PPS=round(r_pps, 5), CPS=round(r_cps, 5), IPS=round(r_ips, 5)),
            kh0326_xlsx=dict(pps=npps_326, cps=ncps_326, ips=nips_326, cords=cords_326),
            kh0696_xlsx=dict(pps=npps_696, cps=ncps_696, ips=nips_696, cords=cords_696, de_class=int(de_696)),
        ),
        P08_1=dict(
            obs_tot=obs_tot_sum, obs_pps=obs_pps_sum, obs_cps=obs_cps_sum, obs_ips=obs_ips_sum,
            obs_n_kh_ge1=obs_n_kh_ge1, obs_pct_kh_ge1=round(100 * obs_n_kh_ge1 / N_KH, 2),
            E_M1_tot=round(float(tot_all[0].mean()), 2), E_M2_tot=round(e_m2_tot, 2), E_M4_tot=round(float(tot_all[3].mean()), 2),
            frac_azar_M1=round(float(tot_all[0].mean()) / obs_tot_sum, 4),
            frac_azar_M2=round(e_m2_tot / obs_tot_sum, 4),
            frac_azar_M4=round(float(tot_all[3].mean()) / obs_tot_sum, 4),
            E_M2_pps=round(float(tot_pps[1].mean()), 2), E_M2_cps=round(float(tot_cps[1].mean()), 2), E_M2_ips=round(float(tot_ips[1].mean()), 2),
            E_M1_kh_ge1=round(float(n_kh_ge1[0].mean()), 2), E_M2_kh_ge1=round(float(n_kh_ge1[1].mean()), 2),
            p_1a_M1=p_1a_m1, p_1a_M2=p_1a_m2, p_1a_M4=p_1a_m4,
            obs_local_exp=obs_loc_sum, E_M1_loc=round(float(tot_loc[0].mean()), 2), E_M2_loc=round(float(tot_loc[1].mean()), 2), E_M4_loc=round(float(tot_loc[3].mean()), 2),
            p_1b_M1=p_1b_m1, p_1b_M2=p_1b_m2, p_1b_M4=p_1b_m4,
            n_kh_sig_bh_m2=int((q_kh_m2 < 0.05).sum()), n_kh_testable=int(testable_mask.sum()),
            top_kh_sig=df_obs[df_obs["q_BH_M2"] < 0.05][["kh_id", "kfg_id", "n_p", "obs_tot", "E_M2", "p_M2", "q_BH_M2"]].to_dict("records"),
            poisson_diag=dict(
                vbar_es=round(vbar_es, 2), lambda_poisson=round(lam_poisson, 3),
                underestimation_vs_M2=round(e_m2_tot / lam_poisson, 1),
                power_law_slope_obs=round(slope_obs, 3), power_law_slope_M2=round(slope_m2, 3),
            ),
        ),
        P08_2_KH0326=dict(
            obs_tot=obs_326_tot, E_null=e326, p_null=p326, p_primario=p_prim_2,
            rv_balance_obs=obs_326_rv_bal,
            rv_balance_null_pct={k_: round(100 * rv_balance_hits[k_] / max(rv_balance_den[k_], 1), 2) for k_ in rv_balance_hits},
            details=kh0326_details,
        ),
        P08_3_KH0696=dict(
            obs_de_690=obs_de_690, de_khipus_en_689=obs_de_khipus, kh0696_de_flag=int(de_696),
            E_de_690_M2=round(float(de_690_m2.mean()), 4), p_LEE=p_prim_3,
            kh0696_specific=dict(
                p_ge1_ES_M1=round(kh696_es_m1 / B_CASE, 4), p_ge1_ES_M2=round(kh696_es_m2 / B_CASE, 4),
                p_DE_M1=round((kh696_de_m1 + 1) / (B_CASE + 1), 5), p_DE_M2=round((kh696_de_m2 + 1) / (B_CASE + 1), 5),
            ),
            tautologia_C_eq_LR=dict(
                pct_exists_C68=round(100 * hit_c68 / B_CASE, 2),
                pct_exists_C68_and_LK_RK_13=round(100 * hit_c68_and_flank13 / B_CASE, 2),
                pct_also_sub33=round(100 * hit_c68_flank13_and_33 / B_CASE, 2),
            ),
        ),
        P08_4_gradiente=dict(
            obs_pooled_unstrat=round(obs_rho_pooled, 4),
            obs_kh_unstrat=round(obs_rho_kh_unstrat, 4), E_M1_kh_unstrat=round(e_grad_un_m1, 4),
            obs_kh_strat=round(obs_rho_kh_strat, 4), ci95_kh_strat=[round(ci_st_lo, 4), round(ci_st_hi, 4)],
            E_M1_kh_strat=round(e_grad_st_m1, 4), delta_rho=round(delta_rho_strat, 4),
            p_M1=p_prim_4, obs_by_k=obs_by_k,
        ),
        P08_5_RV_y_blanco=dict(
            n_known_rv=len(df_rv), raw_mixed_all=round(raw_rv_all, 4),
            raw_mixed_es_obs=round(raw_rv_es, 4), raw_mixed_es_M1=round(float(np.nanmean(raw_rv_es_m1)), 4),
            raw_mixed_no_es=round(raw_rv_no_es, 4),
            beta_rv_obs=round(beta_rv_obs, 4), or_rv_obs=round(or_rv_obs, 4),
            E_beta_rv_M1=round(float(beta_rv_m1.mean()), 4), p_5a=p_prim_5a,
            white_bg=round(obs_white_bg, 4), white_es_obs=round(obs_white_prop, 4),
            white_es_kh_mean=round(float(np.mean(obs_white_per_kh)), 4),
            white_M1=round(float(m1_white_props.mean()), 4), white_M2=round(float(m2_white_props.mean()), 4),
            white_M2_pos=round(float(m2p_white_props.mean()), 4), p_5b=p_prim_5b,
        ),
        P08_6_taxonomia=dict(
            n_comps_obs=len(obs_comps), E_n_comps_M2=round(float(rep_n_comps.mean()), 2),
            terciles_n_nodos=[round(t1, 1), round(t2, 1)],
            prevalencias={
                nm: dict(obs=round(100 * obs_prev_all[j], 2), E_M2=round(100 * rep_prev_all[:, j].mean(), 2))
                for j, nm in enumerate(arch_labels_names)
            },
            tvd_obs=round(tvd_obs, 4), E_tvd_M2=round(float(tvd_reps.mean()), 4), p_6=p_prim_6,
        ),
        familia_holm_m8={
            k_: dict(p_raw=round(raw_p[k_], 6), p_holm=round(holm_p[k_], 6), veredicto=verdicts[k_])
            for k_ in raw_p
        },
    )
    (DIR / "resultados_P08.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== FAMILIA HOLM (m = 8) — VEREDICTOS FINALES P08 ===")
    for k_, v in summary["familia_holm_m8"].items():
        print(f"  {k_:7s} | p_raw={v['p_raw']:.5f} | p_holm={v['p_holm']:.5f} | {v['veredicto']}")


if __name__ == "__main__":
    main()
