#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_anexo_posthoc_P08.py — Anexo post-hoc (fuera de la familia Holm sellada) respondiendo punto por punto
al dictamen red-team post-ejecución de Claude Opus (A1-A6, B1-B7):
  1. Validación por cuerda exacta frente a kfg_2084_equal_sums.csv sobre los 141 quipus same-N (A1).
  2. P08.1a, 5a, 5b y 6 restringidos a PPS+IPS (sin CPS NO_VALIDADO), con p-valores empíricos exactos (A1).
  3. P08.2 (KH0326) PPS-only (B=10 000 en M1, M2, M3a, M3c) para eliminar el sesgo conservador de incluir CPS/IPS en el nulo (A2).
  4. Sensibilidad de permutación intra-grupo en P08.1a (B2: contra-argumento «barajado global infla coincidencias»).
  5. BH por quipu con B=50 000 en los candidatos top (p_min = 2e-5 < 0.05/383 = 1.3e-4) para tener potencia real (A4).
  6. P08.3 (KH0696): LEE condicionado a tamaño n <= 100 (B3) + verificación de 0 huecos en p1..p31 (A5).
  7. P08.4: gradiente para k exactos k = 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 en obs vs M1 (B6).
  8. P08.6: tabla de validación directa frente a las prevalencias publicadas por Da Fieno Delucchi (§7).

Semilla fija: 20261203 (anexo post-hoc).
"""
import importlib.util
import json
import math
import time
from collections import Counter
from pathlib import Path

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
SEED = 20261203

spec = importlib.util.spec_from_file_location("p08", DIR / "01_ejecutar_P08_equal_sums.py")
p08 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p08)


@njit(cache=True)
def detect_pps_ips_only(a, gid, gi, ng, maxi):
    """Exact KFG 2026 PPS + IPS only (excluding NO_VALIDADO CPS)."""
    n = a.shape[0]
    es_mask = np.zeros(n, dtype=np.int8)
    if n < 5:
        return 0, 0, es_mask
    hr, r_s, r_e = p08.pps_side_full(a, gid, False)
    hl, l_s, l_e = p08.pps_side_full(a, gid, True)
    n_pps = 0
    for i in range(n):
        if hr[i] == 1 and hl[i] == 1:
            n_pps += 1
            es_mask[i] = 1
    T = -np.ones((ng, maxi), dtype=np.int64)
    for j in range(n):
        T[gid[j], gi[j]] = j
    buf_g = np.empty(ng, dtype=np.int64)
    n_ips = 0
    for i in range(n):
        v = a[i]
        if v <= 5 or (v < 100 and v % 10 == 0) or (100 <= v < 1000 and v % 100 == 0):
            continue
        k = gi[i]; g = gid[i]
        m = 0
        for h in range(g):
            j = T[h, k]
            if j >= 0 and a[j] > 0:
                buf_g[m] = a[j]; m += 1
        Ll, _, _ = p08.shortest_span(buf_g[:m], v, 2, 100000)
        if not (Ll > 0 and v > Ll):
            continue
        m = 0
        for h in range(g + 1, ng):
            j = T[h, k]
            if j >= 0 and a[j] > 0:
                buf_g[m] = a[j]; m += 1
        Lr, _, _ = p08.shortest_span(buf_g[:m], v, 2, 100000)
        if Lr > 0 and v > Lr:
            n_ips += 1
            es_mask[i] = 1
    return n_pps, n_ips, es_mask


@njit(cache=True)
def permute_within_group(a, gid, ng, out):
    """Permutes non-zero values STRICTLY within each group (preserves group totals, group scales, and zeros)."""
    n = a.shape[0]
    for i in range(n):
        out[i] = a[i]
    idx_buf = np.empty(n, dtype=np.int64)
    for g in range(ng):
        cnt = 0
        for i in range(n):
            if gid[i] == g and a[i] > 0:
                idx_buf[cnt] = i
                cnt += 1
        if cnt > 1:
            for j in range(cnt - 1, 0, -1):
                r = np.random.randint(0, j + 1)
                p1 = idx_buf[j]; p2 = idx_buf[r]
                tmp = out[p1]; out[p1] = out[p2]; out[p2] = tmp


@njit(parallel=True, cache=True)
def run_posthoc_corpus_nulls(A_all, GID_all, GI_all, WHITE_all, S_M1, S_M2, S_M2P, off, ng_arr, maxi_arr, n_khipus, n_reps, seed_base):
    """Runs B=n_reps for:
      - PPS+IPS only under M1, M2, M2_pos, and Intra-Group (M_IG)
      - Size-conditioned DE class (n <= 100) under M2
    """
    # modes: 0=M1, 1=M2, 2=M2_pos, 3=M_IG (intra-group)
    tot_pps = np.zeros((4, n_reps), dtype=np.int64)
    tot_ips = np.zeros((4, n_reps), dtype=np.int64)
    kh_ge1 = np.zeros((4, n_reps), dtype=np.int64)
    wh_num = np.zeros((4, n_reps), dtype=np.int64)
    wh_den = np.zeros((4, n_reps), dtype=np.int64)
    kh_has_m1 = np.zeros((n_khipus, n_reps), dtype=np.int8)
    de_le100_m2 = np.zeros(n_reps, dtype=np.int64)

    for rep in prange(n_reps):
        np.random.seed((seed_base + rep * 2654435761) & 0xFFFFFFFF)
        for k in range(n_khipus):
            s = off[k]; e = off[k + 1]
            n = e - s
            if n < 5:
                continue
            a = A_all[s:e]; gid = GID_all[s:e]; gi = GI_all[s:e]; wh = WHITE_all[s:e]
            ng = ng_arr[k]; mx = maxi_arr[k]
            ap = np.empty(n, dtype=np.int64)
            for mode in range(4):
                if mode == 0:
                    p08.permute_strata(a, S_M1[s:e], 2, ap)
                elif mode == 1:
                    p08.permute_strata(a, S_M2[s:e], 5, ap)
                elif mode == 2:
                    p08.permute_strata(a, S_M2P[s:e], 9, ap)
                else:
                    permute_within_group(a, gid, ng, ap)
                npps, nips, esm = detect_pps_ips_only(ap, gid, gi, ng, mx)
                tot = npps + nips
                tot_pps[mode, rep] += npps
                tot_ips[mode, rep] += nips
                if tot > 0:
                    kh_ge1[mode, rep] += 1
                    wn = 0; wd = 0
                    for u in range(n):
                        if esm[u] == 1:
                            wd += 1
                            if wh[u] == 1:
                                wn += 1
                    wh_num[mode, rep] += wn
                    wh_den[mode, rep] += wd
                if mode == 0 and tot > 0:
                    kh_has_m1[k, rep] = 1
                if mode == 1 and n <= 100:
                    if p08.detect_double_entry_class(ap, gid, ng) == 1:
                        de_le100_m2[rep] += 1
    return tot_pps, tot_ips, kh_ge1, wh_num, wh_den, kh_has_m1, de_le100_m2


@njit(parallel=True, cache=True)
def refine_one_khipu_50k(a, col, gid, gi, ng, maxi, s_m2, obs_tot, n_reps, seed_base):
    hits = np.zeros(n_reps, dtype=np.int8)
    for rep in prange(n_reps):
        np.random.seed((seed_base + rep * 2654435761) & 0xFFFFFFFF)
        ap = np.empty(a.shape[0], dtype=np.int64)
        p08.permute_strata(a, s_m2, 5, ap)
        npps, ncps, nips, _, _, _, _, _, _, _ = p08.detect_equal_sums_khipu(ap, col, gid, gi, ng, maxi)
        if npps + ncps + nips >= obs_tot:
            hits[rep] = 1
    return int(hits.sum())


def main():
    t0 = time.time()
    print("=== Anexo Post-Hoc P08 (respuesta a Red-Team Claude Opus A1-A6, B1-B7) ===")
    mq = pd.read_csv(MAESTRO / "maestro_quipus.csv", low_memory=False)
    mc = pd.read_csv(MAESTRO / "maestro_cuerdas.csv", low_memory=False)
    mq["reg"] = mq.apply(p08.reg_series, axis=1)
    kh_meta = mq.set_index("kh_id").to_dict("index")

    gt_raw = json.loads((INSUMOS / "kfg_equal_sums_gt.json").read_text(encoding="utf-8"))
    gt_map = {x[0]: (int(x[1]), int(x[2])) for x in gt_raw}
    kfg_2084 = pd.read_csv(INSUMOS / "kfg_2084_equal_sums.csv")

    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["valor_i"] = p0["valor"].fillna(0).round().astype(np.int64)
    p0["col_largo"] = p0["color"].fillna("").map(p08.color_largo)
    p0["is_white"] = (p0["color_base"].fillna("").astype(str).str.strip() == "W").astype(np.int8)
    all_cols = sorted(p0["col_largo"].unique())
    col2id = {c: i for i, c in enumerate(all_cols)}

    khipus = []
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
        ng = len(u); maxi = int(gi.max()) + 1 if n > 0 else 1
        wh = d["is_white"].values.astype(np.int8)
        s_m1 = np.array([1 if v > 0 else 0 for v in a], dtype=np.int64)
        s_m2 = np.array([p08.digit_cls(int(v)) for v in a], dtype=np.int64)
        s_m2p = np.zeros(n, dtype=np.int64)
        for j in range(n):
            dc = p08.digit_cls(int(a[j]))
            if dc > 0:
                s_m2p[j] = dc + (4 if gi[j] == 0 else 0)
        unions = d["union"].fillna("").astype(str).str.strip().values
        n_r = int(np.sum(unions == "R")); n_v = int(np.sum(unions == "V"))
        meta = kh_meta.get(kh, {})
        khipus.append(dict(
            kh_id=kh, kfg_id=str(meta.get("kfg_id", kh)), reg=meta.get("reg", "UNK"),
            n=n, n_anud=int(np.sum(a > 0)), a=a, col=col_arr, gid=gid, gi=gi, ng=ng, maxi=maxi,
            wh=wh, s_m1=s_m1, s_m2=s_m2, s_m2p=s_m2p, names=d["cuerda"].values,
            known_rv=(n_r + n_v) >= 5, mixed_rv=(n_r > 0 and n_v > 0),
        ))
    N_KH = len(khipus)

    # ------------------------------------------------------------------
    # 1. Cord-level validation against kfg_2084_equal_sums.csv on same-N khipus (A1)
    # ------------------------------------------------------------------
    kfg_cords_by_kh = kfg_2084.groupby("kh_id")["cord"].apply(set).to_dict()
    same_n_jacc = []
    same_n_pps_recall = []
    for k in khipus:
        if k["kh_id"] not in gt_map:
            continue
        kfg_n, kfg_es = gt_map[k["kh_id"]]
        if k["n"] != kfg_n:
            continue
        _, _, _, _, esm, _, _, _, _, _ = p08.detect_equal_sums_khipu(k["a"], k["col"], k["gid"], k["gi"], k["ng"], k["maxi"])
        our_cords = {k["names"][i] for i in range(k["n"]) if esm[i] == 1}
        gt_cords = kfg_cords_by_kh.get(k["kh_id"], set())
        if our_cords or gt_cords:
            same_n_jacc.append(len(our_cords & gt_cords) / len(our_cords | gt_cords))
            if gt_cords:
                same_n_pps_recall.append(len(our_cords & gt_cords) / len(gt_cords))
    print(f"1. Validación a nivel de cuerda (141 same-N vs kfg_2084): Jaccard medio = {np.mean(same_n_jacc):.4f}, Recall medio sobre cuerdas KFG = {np.mean(same_n_pps_recall):.4f}")

    # ------------------------------------------------------------------
    # 2. PPS+IPS only (sin CPS) + Intra-Group null (B2) + Size-conditioned LEE (n<=100, B3)
    # ------------------------------------------------------------------
    off = np.zeros(N_KH + 1, dtype=np.int64)
    for i, k in enumerate(khipus):
        off[i + 1] = off[i] + k["n"]
    A_all = np.concatenate([k["a"] for k in khipus])
    GID_all = np.concatenate([k["gid"] for k in khipus])
    GI_all = np.concatenate([k["gi"] for k in khipus])
    WHITE_all = np.concatenate([k["wh"] for k in khipus])
    S_M1 = np.concatenate([k["s_m1"] for k in khipus])
    S_M2 = np.concatenate([k["s_m2"] for k in khipus])
    S_M2P = np.concatenate([k["s_m2p"] for k in khipus])
    ng_arr = np.array([k["ng"] for k in khipus], dtype=np.int64)
    maxi_arr = np.array([k["maxi"] for k in khipus], dtype=np.int64)

    obs_pps = 0; obs_ips = 0; obs_kh_ge1 = 0; obs_wn = 0; obs_wd = 0
    obs_has_pi = np.zeros(N_KH, dtype=int)
    obs_de_le100 = 0
    for idx, k in enumerate(khipus):
        npps, nips, esm = detect_pps_ips_only(k["a"], k["gid"], k["gi"], k["ng"], k["maxi"])
        obs_pps += npps; obs_ips += nips
        if npps + nips > 0:
            obs_kh_ge1 += 1; obs_has_pi[idx] = 1
            obs_wn += int(np.sum(k["wh"][esm == 1]))
            obs_wd += int(np.sum(esm == 1))
        if k["n"] <= 100 and p08.detect_double_entry_class(k["a"], k["gid"], k["ng"]) == 1:
            obs_de_le100 += 1

    tot_pps, tot_ips, kh_ge1, wh_num, wh_den, kh_has_m1, de_le100_m2 = run_posthoc_corpus_nulls(
        A_all, GID_all, GI_all, WHITE_all, S_M1, S_M2, S_M2P, off, ng_arr, maxi_arr, N_KH, 1000, SEED
    )
    obs_pi = obs_pps + obs_ips
    tot_pi = tot_pps + tot_ips
    p_pi_m1 = float((np.sum(tot_pi[0] >= obs_pi) + 1) / 1001)
    p_pi_m2 = float((np.sum(tot_pi[1] >= obs_pi) + 1) / 1001)
    p_pi_m2_lo = float((np.sum(tot_pi[1] <= obs_pi) + 1) / 1001)
    p_pi_ig = float((np.sum(tot_pi[3] >= obs_pi) + 1) / 1001)
    p_pps_m2 = float((np.sum(tot_pps[1] >= obs_pps) + 1) / 1001)
    p_pps_ig = float((np.sum(tot_pps[3] >= obs_pps) + 1) / 1001)

    print(f"\n2. PPS+IPS sin CPS (B=1000):")
    print(f"   Obs PPS+IPS = {obs_pi} (PPS={obs_pps}, IPS={obs_ips}, quipus>=1: {obs_kh_ge1})")
    print(f"   M1:   E={tot_pi[0].mean():.1f} (frac={tot_pi[0].mean()/obs_pi:.3f}, p_sup={p_pi_m1:.4f})")
    print(f"   M2:   E={tot_pi[1].mean():.1f} (frac={tot_pi[1].mean()/obs_pi:.3f}, p_sup={p_pi_m2:.4f}, p_inf={p_pi_m2_lo:.4f})")
    print(f"   M_IG (permutación intra-grupo): E={tot_pi[3].mean():.1f} (frac={tot_pi[3].mean()/obs_pi:.3f}, p_sup={p_pi_ig:.4f}) | PPS solo: obs={obs_pps} vs E_IG={tot_pps[3].mean():.1f} (p={p_pps_ig:.4f})")

    # 5a sin CPS (exact df=3 spline: n_knots=2? degree=3, n_knots=2 -> 3 cols with include_bias=False!)
    rv_mask = np.array([k["known_rv"] for k in khipus], dtype=bool)
    x_mixed = np.array([1.0 if k["mixed_rv"] else 0.0 for k in khipus])[rv_mask].reshape(-1, 1)
    log_n = np.log1p(np.array([k["n_anud"] for k in khipus], dtype=float))[rv_mask].reshape(-1, 1)
    # Exact 3-column cubic B-spline (n_knots=2 -> n_knots + degree - 1 - 1 = 3 cols)
    spl3 = SplineTransformer(n_knots=2, degree=3, include_bias=False).fit_transform(log_n)
    regs = pd.get_dummies([k["reg"] for k in khipus if k["known_rv"]], drop_first=True, dtype=float).values
    X_rv = np.hstack([x_mixed, spl3, regs])

    def fit_b(y):
        clf = LogisticRegression(C=10.0, max_iter=500, solver="lbfgs").fit(X_rv, y)
        return float(clf.coef_[0, 0])

    b_obs_pi = fit_b(obs_has_pi[rv_mask])
    b_m1_pi = np.array([fit_b(kh_has_m1[rv_mask, r]) for r in range(1000)])
    p_5a_pi = float((np.sum(b_m1_pi >= b_obs_pi - 1e-12) + 1) / 1001)
    print(f"   P08.5a sin CPS (spline exacto 3 cols): beta_obs={b_obs_pi:+.4f} (OR={math.exp(b_obs_pi):.3f}) vs E[M1]={b_m1_pi.mean():+.4f}, p_M1={p_5a_pi:.4f}")

    # 5b sin CPS
    obs_wh_pi = obs_wn / max(obs_wd, 1)
    m2p_wh_pi = wh_num[2] / np.maximum(wh_den[2], 1)
    p_5b_pi = float((np.sum(m2p_wh_pi >= obs_wh_pi - 1e-12) + 1) / 1001)
    print(f"   P08.5b sin CPS (blanco en PPS+IPS): obs={100*obs_wh_pi:.1f}% ({obs_wn}/{obs_wd}) vs M2_pos={100*m2p_wh_pi.mean():.1f}%, p_M2_pos={p_5b_pi:.4f}")

    # ------------------------------------------------------------------
    # 3. KH0326 PPS-only (A2) with B = 10,000
    # ------------------------------------------------------------------
    kh0326 = p08.load_kfg_xlsx_pendants(INSUMOS / "KH0326.xlsx")
    a326 = kh0326["a"]; n326 = kh0326["n"]
    s326_m1 = np.array([1 if v > 0 else 0 for v in a326], dtype=np.int64)
    s326_m2 = np.array([p08.digit_cls(int(v)) for v in a326], dtype=np.int64)
    rng326 = np.random.default_rng(SEED + 326)
    cnt_pps_326 = {k_: np.zeros(10000, dtype=np.int32) for k_ in ["M1", "M2", "M3a", "M3c"]}
    ap = np.empty(n326, dtype=np.int64)
    for rep in range(10000):
        # M1
        np.random.seed(int(rng326.integers(1, 2**31 - 1)))
        p08.permute_strata(a326, s326_m1, 2, ap)
        hr, _, _ = p08.pps_side_full(ap, kh0326["gid"], False); hl, _, _ = p08.pps_side_full(ap, kh0326["gid"], True)
        cnt_pps_326["M1"][rep] = int(np.sum((hr == 1) & (hl == 1)))
        # M2
        np.random.seed(int(rng326.integers(1, 2**31 - 1)))
        p08.permute_strata(a326, s326_m2, 5, ap)
        hr, _, _ = p08.pps_side_full(ap, kh0326["gid"], False); hl, _, _ = p08.pps_side_full(ap, kh0326["gid"], True)
        cnt_pps_326["M2"][rep] = int(np.sum((hr == 1) & (hl == 1)))
        # M3a
        mat = a326.reshape(18, 6)
        ap3a = mat[rng326.permutation(18)].reshape(-1).copy()
        hr, _, _ = p08.pps_side_full(ap3a, kh0326["gid"], False); hl, _, _ = p08.pps_side_full(ap3a, kh0326["gid"], True)
        cnt_pps_326["M3a"][rep] = int(np.sum((hr == 1) & (hl == 1)))
        # M3c
        ap3c_mat = mat.copy()
        for cj in range(6):
            nz = np.where(ap3c_mat[:, cj] > 0)[0]
            if len(nz) > 1:
                ap3c_mat[nz, cj] = rng326.permutation(ap3c_mat[nz, cj])
        ap3c = ap3c_mat.reshape(-1).copy()
        hr, _, _ = p08.pps_side_full(ap3c, kh0326["gid"], False); hl, _, _ = p08.pps_side_full(ap3c, kh0326["gid"], True)
        cnt_pps_326["M3c"][rep] = int(np.sum((hr == 1) & (hl == 1)))
    p326_pps = {nm: float((np.sum(arr >= 5) + 1) / 10001) for nm, arr in cnt_pps_326.items()}
    e326_pps = {nm: round(float(arr.mean()), 3) for nm, arr in cnt_pps_326.items()}
    print(f"\n3. KH0326 PPS-only (A2, B=10 000): Obs=5 | E={e326_pps} | p={ {k_: round(v, 4) for k_, v in p326_pps.items()} } | max(M2, M3c)={max(p326_pps['M2'], p326_pps['M3c']):.4f}")

    # ------------------------------------------------------------------
    # 4. KH0696: size-conditioned LEE (n <= 100, B3) + check 0s in p1..p31 (A5)
    # ------------------------------------------------------------------
    kh0696 = p08.load_kfg_xlsx_pendants(INSUMOS / "KH0696.xlsx")
    n_zeros_p31 = int(np.sum(kh0696["a"][:31] == 0))
    rng696 = np.random.default_rng(SEED + 696)
    s696_m2 = np.array([p08.digit_cls(int(v)) for v in kh0696["a"]], dtype=np.int64)
    de696_m2_1k = np.zeros(1000, dtype=np.int64)
    ap6 = np.empty(kh0696["n"], dtype=np.int64)
    for r in range(1000):
        np.random.seed(int(rng696.integers(1, 2**31 - 1)))
        p08.permute_strata(kh0696["a"], s696_m2, 5, ap6)
        de696_m2_1k[r] = p08.detect_double_entry_class(ap6, kh0696["gid"], kh0696["ng"])
    obs_de_le100_690 = obs_de_le100 + 1  # + KH0696 (n=38)
    tot_de_le100_m2 = de_le100_m2 + de696_m2_1k
    p_lee_le100 = float((np.sum(tot_de_le100_m2 >= obs_de_le100_690) + 1) / 1001)
    n_kh_le100 = sum(1 for k in khipus if k["n"] <= 100) + 1
    print(f"\n4. KH0696 LEE condicionado a tamaño n<=100 (N={n_kh_le100} quipus): obs={obs_de_le100_690} vs E[M2]={tot_de_le100_m2.mean():.3f}, p_LEE(n<=100)={p_lee_le100:.4f} | ceros en p1..p31 de KH0696 = {n_zeros_p31}")

    # ------------------------------------------------------------------
    # 5. Per-khipu BH power fix: B = 50,000 on top 10 candidates (A4)
    # ------------------------------------------------------------------
    df_p08 = pd.read_csv(DIR / "equal_sums_por_quipu.csv")
    top10_ids = df_p08[df_p08["obs_tot"] > 0].sort_values("p_M2").head(10)["kh_id"].tolist()
    kh_by_id = {k["kh_id"]: k for k in khipus}
    top10_50k = []
    for i_t, kh_id in enumerate(top10_ids):
        k = kh_by_id[kh_id]
        obs_t = int(df_p08.loc[df_p08["kh_id"] == kh_id, "obs_tot"].iloc[0])
        ge50 = refine_one_khipu_50k(k["a"], k["col"], k["gid"], k["gi"], k["ng"], k["maxi"], k["s_m2"], obs_t, 50000, SEED + 50000 + i_t * 999)
        p50 = (ge50 + 1.0) / 50001.0
        q50_bound = min(1.0, p50 * 383.0)
        top10_50k.append(dict(kh_id=kh_id, kfg_id=k["kfg_id"], obs=obs_t, ge_50k=ge50, p_50k=round(p50, 6), q_rank1_bound=round(q50_bound, 4)))
    print(f"\n5. BH por quipu con B=50 000 (p_min=2e-5 < 0.05/383=1.3e-4):")
    for r in top10_50k[:6]:
        print("  ", r)

    # ------------------------------------------------------------------
    # 6. Exact k = 2..12 gradient in obs vs M1 (B6)
    # ------------------------------------------------------------------
    obs_by_exact_k = {k_: [[], []] for k_ in range(2, 13)}
    for k in khipus:
        npps, _, _, _, _, pi_, pls_, ple_, prs_, pre_ = p08.detect_equal_sums_khipu(k["a"], k["col"], k["gid"], k["gi"], k["ng"], k["maxi"])
        for t in range(len(pi_)):
            sv = float(k["a"][pi_[t]])
            if sv <= 0: continue
            kl = int(ple_[t] - pls_[t])
            if 2 <= kl <= 12:
                for j in range(pls_[t], ple_[t]):
                    obs_by_exact_k[kl][0].append(float(ple_[t] - j))
                    obs_by_exact_k[kl][1].append(float(k["a"][j]) / sv)
            kr = int(pre_[t] - prs_[t])
            if 2 <= kr <= 12:
                for j in range(prs_[t], pre_[t]):
                    obs_by_exact_k[kr][0].append(float(j - prs_[t] + 1))
                    obs_by_exact_k[kr][1].append(float(k["a"][j]) / sv)
    # Compare with 100 pooled M1 replicates for exact k=2..12
    m1_k_rhos = {k_: [] for k_ in range(2, 13)}
    rng_k = np.random.default_rng(SEED + 666)
    for rep in range(100):
        cur_k = {k_: [[], []] for k_ in range(2, 13)}
        np.random.seed(int(rng_k.integers(1, 2**31 - 1)))
        for k in khipus:
            if k["n"] < 5: continue
            ap = np.empty(k["n"], dtype=np.int64)
            p08.permute_strata(k["a"], k["s_m1"], 2, ap)
            hr, rs, re_ = p08.pps_side_full(ap, k["gid"], False)
            hl, ls, le_ = p08.pps_side_full(ap, k["gid"], True)
            for i in range(k["n"]):
                if hr[i] == 1 and hl[i] == 1:
                    sv = float(ap[i])
                    kl = int(le_[i] - ls[i])
                    if 2 <= kl <= 12:
                        for j in range(ls[i], le_[i]):
                            cur_k[kl][0].append(float(le_[i] - j)); cur_k[kl][1].append(float(ap[j]) / sv)
                    kr = int(re_[i] - rs[i])
                    if 2 <= kr <= 12:
                        for j in range(rs[i], re_[i]):
                            cur_k[kr][0].append(float(j - rs[i] + 1)); cur_k[kr][1].append(float(ap[j]) / sv)
        for k_ in range(2, 13):
            if len(cur_k[k_][0]) >= 20:
                m1_k_rhos[k_].append(float(stats.spearmanr(cur_k[k_][0], cur_k[k_][1]).statistic))

    exact_k_table = {}
    print(f"\n6. Gradiente por longitud EXACTA k = 2..12 (obs vs M1):")
    for k_ in range(2, 13):
        n_e = len(obs_by_exact_k[k_][0])
        r_o = float(stats.spearmanr(obs_by_exact_k[k_][0], obs_by_exact_k[k_][1]).statistic) if n_e >= 20 else np.nan
        r_m = float(np.mean(m1_k_rhos[k_])) if m1_k_rhos[k_] else np.nan
        exact_k_table[str(k_)] = dict(n_cords=n_e, rho_obs=round(r_o, 4), rho_M1=round(r_m, 4))
        print(f"   k={k_:2d} (n={n_e:4d}): rho_obs={r_o:+.4f} | rho_M1={r_m:+.4f}")

    # ------------------------------------------------------------------
    # 7. Validation of P08.6 observed prevalences against Da Fieno Delucchi (§7: 198 components)
    # ------------------------------------------------------------------
    dfd_published = dict(
        Waterfall=round(100 * 153 / 198, 1), Pyramid=round(100 * 164 / 198, 1),
        Apex=round(100 * 139 / 198, 1), Cascade=round(100 * 147 / 198, 1),
        Distributed=round(100 * 79 / 198, 1), Multi_root=round(100 * 184 / 198, 1),
    )

    out = dict(
        elapsed_sec=round(time.time() - t0, 1),
        cord_level_val_same_n=dict(jaccard_mean=round(float(np.mean(same_n_jacc)), 4), recall_mean=round(float(np.mean(same_n_pps_recall)), 4)),
        pps_ips_sin_cps=dict(
            obs_tot=obs_pi, obs_pps=obs_pps, obs_ips=obs_ips, obs_kh_ge1=obs_kh_ge1,
            E_M1=round(float(tot_pi[0].mean()), 2), p_M1=round(p_pi_m1, 5),
            E_M2=round(float(tot_pi[1].mean()), 2), p_M2_sup=round(p_pi_m2, 5), p_M2_inf=round(p_pi_m2_lo, 5),
            E_M_IG=round(float(tot_pi[3].mean()), 2), p_M_IG=round(p_pi_ig, 5),
            pps_only_E_M2=round(float(tot_pps[1].mean()), 2), pps_only_p_M2=round(p_pps_m2, 5),
            pps_only_E_IG=round(float(tot_pps[3].mean()), 2), pps_only_p_IG=round(p_pps_ig, 5),
            rv_beta_obs=round(b_obs_pi, 4), rv_or_obs=round(math.exp(b_obs_pi), 4), rv_E_beta_M1=round(float(b_m1_pi.mean()), 4), rv_p_M1=round(p_5a_pi, 5),
            white_obs=round(obs_wh_pi, 4), white_E_M2_pos=round(float(m2p_wh_pi.mean()), 4), white_p_M2_pos=round(p_5b_pi, 5),
        ),
        kh0326_pps_only=dict(obs=5, E_null=e326_pps, p_null={k_: round(v, 5) for k_, v in p326_pps.items()}, p_max_M2_M3c=round(max(p326_pps["M2"], p326_pps["M3c"]), 5)),
        kh0696_lee_le100=dict(n_khipus_le100=n_kh_le100, obs=obs_de_le100_690, E_M2=round(float(tot_de_le100_m2.mean()), 4), p_LEE_le100=round(p_lee_le100, 5), zeros_in_p31=n_zeros_p31),
        bh_50k_top10=top10_50k,
        exact_k_gradient=exact_k_table,
        p08_6_dfd_published_pct=dfd_published,
    )
    (DIR / "anexo_posthoc_P08.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[{time.time()-t0:.1f}s] Guardado anexo_posthoc_P08.json")


if __name__ == "__main__":
    main()
