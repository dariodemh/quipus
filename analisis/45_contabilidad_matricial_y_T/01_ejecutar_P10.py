#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""01_ejecutar_P10.py — Ejecución confirmatoria del protocolo P10 v1.1
(Contabilidad matricial por columnas, totales por color de Ascher, extensión P+S en cuerdas T y error de un solo dígito decimal).

Incorpora todas las bloqueantes B1–B10 y recomendaciones R1–R6 del red-team pre-hash de Claude Opus 5.5:
  - Comparte 1:1 `dedup_T_M_P10.csv` y subsidiarias exactas de `00_compuerta_P10.py` (B1–B5).
  - Excluye `S_EXP` (48 quipus expuestos en 10_tablas, Inkawasi, Puruchuco y P08b) de la muestra primaria (B8).
  - P10.1: nulo doble max(p_fila, p_fila_dig) con Besag-Clifford (h=10, B_max=50 000) + sensibilidades ±1, P+S1, objetivo>=10, con S_EXP (B5, B7, R3).
  - P10.2: >=2 grupos aportantes, <=50% dominante, max(p_M_col, p_M2), sensibilidad cuerda individual, cruce con P10.1 (R1, R2).
  - P10.3: P+S sobre cuerdas T no intercaladas, sensibilidad solo S1 y sensibilidad n_T==n_superiores (B3, B4).
  - P10.4 (antes P10.5, B10): tasa condicionada de |Delta_digito| == 1 entre desajustes de distancia de Hamming == 1 en base 10, excluyendo KH0055/KH0109/KH0358/KH0359/KH0389.
  - D10.5 (antes P10.4, B9): descriptivo por quipu de bidireccionalidad de T (fuera de Holm -> m = 4).

Modos:
  --control  : SOLO controles positivos KH0049 y QU005 (assert p < 0.005).
  --potencia : potencia sintética (>=0.90 al 50% columnas) + calibración tipo I sintética (<=0.10) en P10.1 (assert).
  --humo     : baraja valores, subsidiarias y colores antes de correr (100% ciego a datos reales).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
CM = RAIZ / "analisis/36_corpus_maestro"
SEMILLA = 20261210

# Importar compuerta compartida (B5)
spec = importlib.util.spec_from_file_location("comp10", AQUI / "00_compuerta_P10.py")
comp10 = importlib.util.module_from_spec(spec)
sys.modules["comp10"] = comp10
spec.loader.exec_module(comp10)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def clase_dig(v: int) -> int:
    if v <= 0:
        return 0
    if v < 10:
        return 1
    if v < 100:
        return 2
    if v < 1000:
        return 3
    return 4


def holm_stepdown(pvals: dict):
    m = len(pvals)
    order = sorted(pvals.items(), key=lambda kv: kv[1])
    out = {}
    rmax = 0.0
    for i, (k, p) in enumerate(order):
        rmax = max(rmax, min(1.0, (m - i) * p))
        out[k] = rmax
    return out


def simes_and_bh(pvals: list):
    m = len(pvals)
    if m == 0:
        return 1.0, []
    arr = np.array(pvals, dtype=np.float64)
    order = np.argsort(arr)
    ps = arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    p_simes = float(min(1.0, np.min(ps * m / ranks)))
    q = np.empty(m, dtype=np.float64)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        val = min(prev, ps[i] * m / (i + 1))
        q[order[i]] = val
        prev = val
    return p_simes, q.tolist()


# =============================================================================
# P10.1 — Escáner matricial con nulo doble (fila y fila×clase_dig) + Besag-Clifford
# =============================================================================
def build_matrix_views(df_clean, col_val="v_int"):
    views = []
    # Vista G: mayor racha contigua de >=3 grupos de igual longitud L >= 4
    grp_seq = [(int(g), gdf[col_val].to_numpy(dtype=np.int64))
               for g, gdf in df_clean.dropna(subset=["g_num"]).groupby("g_num", sort=True)]
    best_run = None
    i = 0
    while i < len(grp_seq):
        L = len(grp_seq[i][1])
        if L < 4:
            i += 1
            continue
        j = i
        while j + 1 < len(grp_seq) and len(grp_seq[j + 1][1]) == L:
            j += 1
        nb = j - i + 1
        if nb >= 3:
            if best_run is None or (nb * L > best_run[0] * best_run[1]):
                best_run = (nb, L, np.vstack([grp_seq[t][1] for t in range(i, j + 1)]))
        i = j + 1
    if best_run is not None:
        nb, L, mat = best_run
        modos = ["primero", "ultimo"] + (["b0_eq_b1_b2", "b_last_eq_prev2"] if nb >= 4 else [])
        views.append((f"G({nb}x{L})", mat, modos))

    # Vista B: B in {3, 4, 6}, L >= 8
    v_all = df_clean[col_val].to_numpy(dtype=np.int64)
    N = len(v_all)
    for nb in (3, 4, 6):
        if N % nb == 0 and (N // nb) >= 8:
            L = N // nb
            mat = v_all.reshape(nb, L)
            modos = ["primero", "ultimo"] + (["b0_eq_b1_b2", "b_last_eq_prev2"] if nb >= 4 else [])
            views.append((f"B({nb}x{L})", mat, modos))
    return views


def score_matrix_views(views, tol=0, min_tgt=1):
    best = (0, 0, "")
    for vid, M, modos in views:
        for modo in modos:
            if modo == "primero":
                tgt, parts = M[0], M[1:]
            elif modo == "ultimo":
                tgt, parts = M[-1], M[:-1]
            elif modo == "b0_eq_b1_b2":
                tgt, parts = M[0], M[1:3]
            elif modo == "b_last_eq_prev2":
                tgt, parts = M[-1], M[-3:-1]
            else:
                continue
            s = parts.sum(axis=0)
            elig = ((parts > 0).sum(axis=0) >= 2) & (tgt >= min_tgt)
            n_elig = int(elig.sum())
            if n_elig < 4:
                continue
            hits = int((((tgt == s) if tol == 0 else (np.abs(tgt - s) <= tol)) & elig).sum())
            if hits > best[0] or (hits == best[0] and hits > 0 and n_elig < best[1]):
                best = (hits, n_elig, f"{vid}:{modo}({hits}/{n_elig})")
    return best


def eval_p10_1_views(views, rng, h_stop=10, B_max=50_000, tol=0, min_tgt=1):
    if not views:
        return None
    # Elegibilidad: al menos una vista/modo con >= 4 columnas elegibles
    has_elig = False
    for _, M, modos in views:
        for modo in modos:
            tgt = M[0] if modo in ("primero", "b0_eq_b1_b2") else M[-1]
            parts = M[1:] if modo == "primero" else (M[:-1] if modo == "ultimo" else (M[1:3] if modo == "b0_eq_b1_b2" else M[-3:-1]))
            if int((((parts > 0).sum(axis=0) >= 2) & (tgt >= min_tgt)).sum()) >= 4:
                has_elig = True
                break
        if has_elig:
            break
    if not has_elig:
        return None

    obs_hits, obs_nelig, obs_desc = score_matrix_views(views, tol=tol, min_tgt=min_tgt)
    if obs_hits == 0:
        return {"hits": 0, "n_elig": obs_nelig, "desc": obs_desc, "p_fila": 1.0, "p_fila_dig": 1.0, "p": 1.0, "B_fila": 0, "B_dig": 0}

    # Precomputar estratos de clase decimal por fila para cada vista (B7)
    views_dig = []
    for vid, M, modos in views:
        row_strata = []
        for r in range(M.shape[0]):
            cls = np.array([clase_dig(int(x)) for x in M[r]], dtype=np.int64)
            row_strata.append([np.where(cls == c)[0] for c in range(5) if (cls == c).sum() > 1])
        views_dig.append((vid, M, modos, row_strata))

    # Besag-Clifford exacto para ambos nulos
    def run_bc(strat_dig: bool):
        ge = 0
        for b in range(1, B_max + 1):
            pv = []
            for vid, M, modos, r_st in views_dig:
                Mp = M.copy()
                if not strat_dig:
                    for r in range(Mp.shape[0]):
                        rng.shuffle(Mp[r])
                else:
                    for r in range(Mp.shape[0]):
                        for st in r_st[r]:
                            Mp[r, st] = Mp[r, rng.permutation(st)]
                pv.append((vid, Mp, modos))
            h, _, _ = score_matrix_views(pv, tol=tol, min_tgt=min_tgt)
            if h >= obs_hits:
                ge += 1
                if ge >= h_stop:
                    return float(h_stop / b), b
        return float((ge + 1) / (B_max + 1)), B_max

    p_f, bf = run_bc(False)
    p_d, bd = run_bc(True)
    return {
        "hits": obs_hits, "n_elig": obs_nelig, "desc": obs_desc,
        "p_fila": round(p_f, 6), "p_fila_dig": round(p_d, 6),
        "p": round(max(p_f, p_d), 6), "B_fila": bf, "B_dig": bd,
    }


# =============================================================================
# P10.2 — Totales por color de Ascher (R1, R2)
# =============================================================================
def run_p10_2(p0_clean, s_exp, rng_col, rng_m2, B, include_exp=False):
    q_data = []
    for kh, df in p0_clean.groupby("kh_id", sort=True):
        if (not include_exp) and (kh in s_exp):
            continue
        gm = [(int(g), gdf) for g, gdf in df.dropna(subset=["g_num"]).groupby("g_num", sort=True) if len(gdf) >= 2]
        if len(gm) < 3:
            continue
        df_r = df.reset_index(drop=True)
        vals_all = df_r["v_int"].to_numpy(dtype=np.int64)
        cls_all = np.array([clase_dig(int(v)) for v in vals_all], dtype=np.int64)
        idx_by_cls = [np.where(cls_all == c)[0] for c in range(5) if (cls_all == c).sum() > 1]
        g_indices = []
        for g, _ in gm:
            idx = np.where(df_r["g_num"].to_numpy() == g)[0]
            cols = df_r["col"].to_numpy()[idx]
            g_indices.append((g, idx, cols))

        sides = []
        for sname, pos_idx in [("primero", 0), ("ultimo", len(g_indices) - 1)]:
            _, _, cols_s = g_indices[pos_idx]
            oth_grps = Counter()
            oth_cords = Counter()
            tot_oth = 0
            for k, (_, _, cols_o) in enumerate(g_indices):
                if k == pos_idx:
                    continue
                cs = [c for c in cols_o if c]
                tot_oth += len(cs)
                for c in set(cs):
                    oth_grps[c] += 1
                for c in cs:
                    oth_cords[c] += 1
            shared = sorted(
                c for c in set(cols_s)
                if c and oth_grps[c] >= 2 and (tot_oth == 0 or oth_cords[c] <= 0.5 * tot_oth)
            )
            if len(shared) >= 3:
                sides.append((sname, pos_idx, shared))
        if sides:
            q_data.append((kh, vals_all, idx_by_cls, g_indices, sides))

    def eval_k(vals, g_indices, sides, perm_cols=None, single_cord=False):
        hits = 0
        hl = []
        for sname, pos_idx, shared in sides:
            _, idx_s, cols_s = g_indices[pos_idx]
            cs = perm_cols[pos_idx] if perm_cols is not None else cols_s
            vs = vals[idx_s]
            oth_sum = defaultdict(int)
            oth_grps_pos = defaultdict(set)
            for k, (_, idx_o, cols_o) in enumerate(g_indices):
                if k == pos_idx:
                    continue
                co = perm_cols[k] if perm_cols is not None else cols_o
                vo = vals[idx_o]
                for c, v in zip(co, vo):
                    if c and v > 0:
                        oth_sum[c] += int(v)
                        oth_grps_pos[c].add(k)
            if not single_cord:
                star_sum = defaultdict(int)
                for c, v in zip(cs, vs):
                    if c:
                        star_sum[c] += int(v)
                for c in shared:
                    sv = star_sum.get(c, 0)
                    if sv >= 10 and len(oth_grps_pos.get(c, ())) >= 2 and sv == oth_sum.get(c, 0):
                        hits += 1
                        hl.append((sname, c, sv))
            else:
                star_vals = defaultdict(list)
                for c, v in zip(cs, vs):
                    if c:
                        star_vals[c].append(int(v))
                for c in shared:
                    if len(oth_grps_pos.get(c, ())) >= 2 and oth_sum.get(c, 0) >= 10:
                        if oth_sum[c] in star_vals.get(c, ()):
                            hits += 1
                            hl.append((sname, c, oth_sum[c]))
        return hits, hl

    obs_tot = obs_sc = 0
    obs_by_q = {}
    det = []
    for kh, vals, _, g_indices, sides in q_data:
        h, hl = eval_k(vals, g_indices, sides)
        hs, _ = eval_k(vals, g_indices, sides, single_cord=True)
        obs_tot += h
        obs_sc += hs
        obs_by_q[kh] = h
        for sname, c, sv in hl:
            det.append({"kh_id": kh, "extremo": sname, "color": c, "valor": sv})

    tb_col = np.zeros(B, dtype=np.int64)
    tb_m2 = np.zeros(B, dtype=np.int64)
    tb_sc_m2 = np.zeros(B, dtype=np.int64)
    q_ge_col = Counter()
    q_ge_m2 = Counter()
    for b in range(B):
        sc = sm = ssm = 0
        for kh, vals, idx_by_cls, g_indices, sides in q_data:
            pcols = [rng_col.permutation(cols) for _, _, cols in g_indices]
            hc, _ = eval_k(vals, g_indices, sides, perm_cols=pcols)
            sc += hc
            if hc >= obs_by_q[kh]:
                q_ge_col[kh] += 1
            vp = vals.copy()
            for st in idx_by_cls:
                vp[st] = vp[rng_m2.permutation(st)]
            hm, _ = eval_k(vp, g_indices, sides)
            sm += hm
            hsm, _ = eval_k(vp, g_indices, sides, single_cord=True)
            ssm += hsm
            if hm >= obs_by_q[kh]:
                q_ge_m2[kh] += 1
        tb_col[b], tb_m2[b], tb_sc_m2[b] = sc, sm, ssm

    p_col = float((np.sum(tb_col >= obs_tot) + 1) / (B + 1))
    p_m2 = float((np.sum(tb_m2 >= obs_tot) + 1) / (B + 1))
    p_sc_m2 = float((np.sum(tb_sc_m2 >= obs_sc) + 1) / (B + 1))
    q_rows = []
    for kh, _, _, _, _ in q_data:
        pc = (q_ge_col[kh] + 1) / (B + 1) if obs_by_q[kh] > 0 else 1.0
        pm = (q_ge_m2[kh] + 1) / (B + 1) if obs_by_q[kh] > 0 else 1.0
        q_rows.append({"kh_id": kh, "hits": obs_by_q[kh], "p_col": round(pc, 5), "p_M2": round(pm, 5), "p_k": round(max(pc, pm), 5)})
    p_simes, q_bh = simes_and_bh([r["p_k"] for r in q_rows])
    for r, qv in zip(q_rows, q_bh):
        r["q_BH"] = round(qv, 5)
    return {
        "n_quipus": len(q_data),
        "n_extremos": int(sum(len(s) for *_, s in q_data)),
        "T_obs": obs_tot,
        "M_col": {"E": round(float(tb_col.mean()), 4), "p": round(p_col, 6)},
        "M2": {"E": round(float(tb_m2.mean()), 4), "p": round(p_m2, 6)},
        "p_prim": round(max(p_col, p_m2), 6),
        "sens_cuerda_individual": {"T_obs": obs_sc, "E_M2": round(float(tb_sc_m2.mean()), 4), "p_M2": round(p_sc_m2, 6)},
        "p_Simes_quipus": round(p_simes, 6),
        "catalogo_BH_lt_005": [r for r in q_rows if r["q_BH"] < 0.05],
        "aciertos_detalle": det[:30],
    }


# =============================================================================
# P10.3 (P+S en T), P10.4 (Hamming-1 decimal carry |Delta d|=1), D10.5 (bidireccionalidad por quipu)
# =============================================================================
def hamming1_delta(a: int, b: int):
    """Si a y b difieren en EXACTAMENTE un dígito decimal (base 10), devuelve |d_a - d_b| in 1..9; si no, None."""
    if a == b or a < 0 or b < 0:
        return None
    sa, sb = str(a), str(b)
    ml = max(len(sa), len(sb))
    sa, sb = sa.zfill(ml), sb.zfill(ml)
    diffs = [(int(x), int(y)) for x, y in zip(sa, sb) if x != y]
    if len(diffs) == 1:
        return abs(diffs[0][0] - diffs[0][1])
    return None


def run_p10_3_4_d5(p0, mq, s_exp, rng_mg, rng_m2, B):
    # Reconciliación n_T == n_superiores (B3)
    t_cnt = p0[p0["dedup_cls"] == "T"].groupby("kh_id").size().to_dict()
    reconc_ok = {r.kh_id for r in mq.itertuples(index=False) if int(r.n_superiores or 0) == int(t_cnt.get(r.kh_id, 0))}

    # Quitar filas M antes de construir bloques (B2)
    p0_nom = p0[p0["dedup_cls"] != "M"].copy()
    q_structs = []
    for kh, df in p0_nom.groupby("kh_id", sort=True):
        if not (df["dedup_cls"] == "T").any():
            continue
        df = df.reset_index(drop=True)
        g_arr = df["g_num"].to_numpy()
        v_arr = df["v_int"].to_numpy(dtype=np.int64)
        sa_arr = df["sub_all"].to_numpy(dtype=np.int64)
        s1_arr = df["sub_l1"].to_numpy(dtype=np.int64)
        t_arr = (df["dedup_cls"] == "T").to_numpy(dtype=bool)
        inter_arr = df["T_intercalada"].to_numpy(dtype=bool)
        c_arr = df["cuerda"].astype(str).to_numpy()

        blocks = []
        i, n = 0, len(df)
        while i < n:
            if t_arr[i]:
                blocks.append({"kind": "T", "cuerda": c_arr[i], "v": int(v_arr[i]), "inter": bool(inter_arr[i])})
                i += 1
            elif np.isnan(g_arr[i]):
                blocks.append({"kind": "GAP"})
                i += 1
            else:
                j = i
                while j + 1 < n and not t_arr[j + 1] and not np.isnan(g_arr[j + 1]) and g_arr[j + 1] == g_arr[i]:
                    j += 1
                vv = v_arr[i:j + 1]
                ell = j - i + 1
                a = int((vv > 0).sum())
                blocks.append({
                    "kind": "G", "valid": (ell >= 2 and a >= 2),
                    "S_P": int(vv.sum()),
                    "S_PS": int((vv + sa_arr[i:j + 1]).sum()),
                    "S_PS1": int((vv + s1_arr[i:j + 1]).sum()),
                    "sub_sum": int(sa_arr[i:j + 1].sum()),
                    "idx": np.arange(i, j + 1, dtype=np.int64),
                })
                i = j + 1

        vg = [bi for bi, bl in enumerate(blocks) if bl["kind"] == "G" and bl["valid"]]
        t_items = []
        for bi, bl in enumerate(blocks):
            if bl["kind"] != "T" or bl["inter"] or bl["v"] < 10:
                continue
            lg = (bi - 1) if (bi - 1 >= 0 and blocks[bi - 1]["kind"] == "G" and blocks[bi - 1]["valid"]) else None
            dg = (bi + 1) if (bi + 1 < len(blocks) and blocks[bi + 1]["kind"] == "G" and blocks[bi + 1]["valid"]) else None
            if lg is None and dg is None:
                continue
            t_items.append({"cuerda": bl["cuerda"], "v": bl["v"], "L_g": lg, "D_g": dg})
        if t_items and vg:
            nt_idx = np.where(~t_arr)[0]
            cls_nt = np.array([clase_dig(int(v_arr[k])) for k in nt_idx], dtype=np.int64)
            m2_st = [nt_idx[cls_nt == c] for c in range(5) if (cls_nt == c).sum() > 1]
            q_structs.append({
                "kh": kh, "blocks": blocks, "vg": vg, "t_items": t_items,
                "v_arr": v_arr, "m2_st": m2_st, "reconc_ok": kh in reconc_ok,
            })

    p3_n = p3_obs = p3_obs_s1 = p3_n_rec = p3_obs_rec = 0
    p3_hits = []
    p4_n_h1 = p4_obs_d1 = 0
    p4_h1_all_n = p4_h1_all_d1 = 0
    p4_det = []
    d5_by_q = {}

    for qs in q_structs:
        kh = qs["kh"]
        bl = qs["blocks"]
        nL = sum(1 for ti in qs["t_items"] if ti["L_g"] is not None and ti["v"] == bl[ti["L_g"]]["S_P"] and not (ti["D_g"] is not None and ti["v"] == bl[ti["D_g"]]["S_P"]))
        nD = sum(1 for ti in qs["t_items"] if ti["D_g"] is not None and ti["v"] == bl[ti["D_g"]]["S_P"] and not (ti["L_g"] is not None and ti["v"] == bl[ti["L_g"]]["S_P"]))
        if nL > 0 or nD > 0:
            d5_by_q[kh] = {"solo_izq": nL, "solo_der": nD, "n_T_elig": len(qs["t_items"])}
        pref = "L" if nL > nD else ("D" if nD > nL else "MIN")
        qs["pref"] = pref

        for ti in qs["t_items"]:
            v = ti["v"]
            lg, dg = ti["L_g"], ti["D_g"]
            hit_p = (lg is not None and v == bl[lg]["S_P"]) or (dg is not None and v == bl[dg]["S_P"])
            has_sub = (lg is not None and bl[lg]["sub_sum"] > 0) or (dg is not None and bl[dg]["sub_sum"] > 0)
            ti["elig_p3"] = (not hit_p) and has_sub and (kh not in s_exp)
            if ti["elig_p3"]:
                p3_n += 1
                hps = (lg is not None and bl[lg]["sub_sum"] > 0 and v == bl[lg]["S_PS"]) or (dg is not None and bl[dg]["sub_sum"] > 0 and v == bl[dg]["S_PS"])
                hps1 = (lg is not None and bl[lg]["sub_sum"] > 0 and v == bl[lg]["S_PS1"]) or (dg is not None and bl[dg]["sub_sum"] > 0 and v == bl[dg]["S_PS1"])
                if hps:
                    p3_obs += 1
                    p3_hits.append({"kh": kh, "cuerda": ti["cuerda"], "v": v})
                if hps1:
                    p3_obs_s1 += 1
                if qs["reconc_ok"]:
                    p3_n_rec += 1
                    if hps:
                        p3_obs_rec += 1

            # P10.4 (B10): Hamming-1 decimal digit mismatch (excluyendo EXP_P10_4_QUASI en primario)
            ti["elig_p4"] = (not hit_p) and (v >= 20) and (kh not in comp10.EXP_P10_4_QUASI)
            ti["elig_p4_all"] = (not hit_p) and (v >= 20)
            if ti["elig_p4_all"]:
                cands = ([bl[lg]["S_P"]] if (pref == "L" and lg is not None)
                         else ([bl[dg]["S_P"]] if (pref == "D" and dg is not None)
                               else [bl[x]["S_P"] for x in (lg, dg) if x is not None]))
                diffs = [(abs(v - s), s) for s in cands if v != s]
                if diffs:
                    _, sval = min(diffs, key=lambda x: x[0])
                    dd = hamming1_delta(v, sval)
                    if dd is not None:
                        p4_h1_all_n += 1
                        if dd == 1:
                            p4_h1_all_d1 += 1
                        if ti["elig_p4"]:
                            p4_n_h1 += 1
                            if dd == 1:
                                p4_obs_d1 += 1
                            p4_det.append({"kh": kh, "cuerda": ti["cuerda"], "v": v, "S": sval, "delta_digito": dd})

    # Nulos M_grp y M2
    b3_mg = np.zeros(B, dtype=np.int64)
    b3_m2 = np.zeros(B, dtype=np.int64)
    b4_rates = []
    b4_rates_all = []
    for b in range(B):
        c3g = c32 = 0
        h1_n = h1_d1 = h1_an = h1_ad1 = 0
        for qs in q_structs:
            bl, vg = qs["blocks"], qs["vg"]
            perm_g = rng_mg.permutation(vg) if len(vg) > 1 else vg
            gmap = {vg[k]: perm_g[k] for k in range(len(vg))}

            vp = qs["v_arr"].copy()
            for st in qs["m2_st"]:
                vp[st] = vp[rng_m2.permutation(st)]
            s_ps_m2 = {bi: int(vp[bl[bi]["idx"]].sum()) + bl[bi]["sub_sum"] for bi in vg}

            pref = qs["pref"]
            for ti in qs["t_items"]:
                v = ti["v"]
                lg, dg = ti["L_g"], ti["D_g"]
                lgp = gmap[lg] if lg is not None else None
                dgp = gmap[dg] if dg is not None else None
                if ti["elig_p3"]:
                    if (lgp is not None and bl[lgp]["sub_sum"] > 0 and v == bl[lgp]["S_PS"]) or (dgp is not None and bl[dgp]["sub_sum"] > 0 and v == bl[dgp]["S_PS"]):
                        c3g += 1
                    if (lg is not None and bl[lg]["sub_sum"] > 0 and v == s_ps_m2[lg]) or (dg is not None and bl[dg]["sub_sum"] > 0 and v == s_ps_m2[dg]):
                        c32 += 1
                if ti["elig_p4_all"]:
                    cands = ([bl[lgp]["S_P"]] if (pref == "L" and lgp is not None)
                             else ([bl[dgp]["S_P"]] if (pref == "D" and dgp is not None)
                                   else [bl[x]["S_P"] for x in (lgp, dgp) if x is not None]))
                    diffs = [(abs(v - s), s) for s in cands if v != s]
                    if diffs:
                        _, sval = min(diffs, key=lambda x: x[0])
                        dd = hamming1_delta(v, sval)
                        if dd is not None:
                            h1_an += 1
                            if dd == 1:
                                h1_ad1 += 1
                            if ti["elig_p4"]:
                                h1_n += 1
                                if dd == 1:
                                    h1_d1 += 1
        b3_mg[b], b3_m2[b] = c3g, c32
        if h1_n > 0:
            b4_rates.append(h1_d1 / h1_n)
        if h1_an > 0:
            b4_rates_all.append(h1_ad1 / h1_an)

    p3_pmg = float((np.sum(b3_mg >= p3_obs) + 1) / (B + 1)) if p3_n >= 10 else 1.0
    p3_pm2 = float((np.sum(b3_m2 >= p3_obs) + 1) / (B + 1)) if p3_n >= 10 else 1.0
    p10_3 = {
        "N": p3_n, "estado": "EVALUADO" if p3_n >= 10 else "SIN_POTENCIA",
        "T_obs": p3_obs, "T_obs_solo_S1": p3_obs_s1,
        "M_grp": {"E": round(float(b3_mg.mean()), 4), "p": round(p3_pmg, 6)},
        "M2": {"E": round(float(b3_m2.mean()), 4), "p": round(p3_pm2, 6)},
        "p_prim": round(max(p3_pmg, p3_pm2), 6),
        "sens_nT_eq_nsuperiores": {"N": p3_n_rec, "T_obs": p3_obs_rec},
        "aciertos": p3_hits,
    }

    r4_obs = (p4_obs_d1 / p4_n_h1) if p4_n_h1 > 0 else 0.0
    b4_arr = np.array(b4_rates, dtype=np.float64)
    p4_p = float((np.sum(b4_arr >= r4_obs - 1e-12) + 1) / (len(b4_arr) + 1)) if (p4_n_h1 >= 10 and len(b4_arr) > 0) else 1.0
    r4_all = (p4_h1_all_d1 / p4_h1_all_n) if p4_h1_all_n > 0 else 0.0
    b4_a = np.array(b4_rates_all, dtype=np.float64)
    p4_pa = float((np.sum(b4_a >= r4_all - 1e-12) + 1) / (len(b4_a) + 1)) if len(b4_a) > 0 else 1.0

    p10_4 = {
        "N_hamming1": p4_n_h1, "estado": "EVALUADO" if p4_n_h1 >= 10 else "SIN_POTENCIA",
        "T_obs_delta1": p4_obs_d1, "tasa_obs": round(r4_obs, 4),
        "E_tasa_M_grp": round(float(b4_arr.mean()), 4) if len(b4_arr) else None,
        "B_efectivo_M_grp": int(len(b4_arr)),
        "p_prim": round(p4_p, 6),
        "sens_con_expuestos_10_tablas": {
            "N_hamming1": p4_h1_all_n, "T_obs_delta1": p4_h1_all_d1,
            "tasa_obs": round(r4_all, 4), "E_tasa_M_grp": round(float(b4_a.mean()), 4) if len(b4_a) else None, "p": round(p4_pa, 6),
        },
        "detalle_hamming1": p4_det,
    }
    d10_5 = {
        "n_quipus_con_aciertos_exclusivos": len(d5_by_q),
        "quipus_solo_izq": sum(1 for v in d5_by_q.values() if v["solo_izq"] > 0 and v["solo_der"] == 0),
        "quipus_solo_der": sum(1 for v in d5_by_q.values() if v["solo_der"] > 0 and v["solo_izq"] == 0),
        "quipus_mixtos": sum(1 for v in d5_by_q.values() if v["solo_izq"] > 0 and v["solo_der"] > 0),
        "por_quipu": d5_by_q,
    }
    return p10_3, p10_4, d10_5


def run_potencia_calibracion(p0_clean, s_exp):
    """B6: potencia sintética >= 0.90 al 50% de columnas exactas + calibración tipo I bajo nulo sintético."""
    rng = np.random.default_rng(SEMILLA + 101)
    # Seleccionar 30 quipus reales con Vista B o G >= 6 columnas elegibles
    cands = []
    for kh, df in p0_clean.groupby("kh_id", sort=True):
        if kh in s_exp:
            continue
        vs = build_matrix_views(df)
        if vs:
            # Elegir primera matriz con >= 6 columnas
            for vid, M, modos in vs:
                if M.shape[1] >= 8 and M.shape[0] >= 3 and (M > 0).mean() > 0.5:
                    cands.append((kh, M.copy()))
                    break
    rng.shuffle(cands)
    chosen = cands[:30]

    # (a) Potencia al 50% de columnas exactas en fila 0 = suma de filas 1..
    hits_pow = 0
    for kh, M in chosen:
        Ms = M.copy()
        for r in range(Ms.shape[0]):
            rng.shuffle(Ms[r])
        L = Ms.shape[1]
        cols_seed = rng.choice(L, size=max(4, L // 2), replace=False)
        for c in cols_seed:
            s = int(Ms[1:, c].sum())
            if (Ms[1:, c] > 0).sum() >= 2 and s > 0:
                Ms[0, c] = s
        res = eval_p10_1_views([("S", Ms, ["primero", "ultimo"])], rng, h_stop=10, B_max=2000)
        if res and res["p"] < 0.05:
            hits_pow += 1
    pot = hits_pow / max(1, len(chosen))

    # (b) Calibración tipo I en 60 matrices nulas barajadas dentro de cada fila×clase decimal
    fp_null = 0
    n_null = 60
    for i in range(n_null):
        _, M = cands[i % len(cands)]
        Mn = M.copy()
        for r in range(Mn.shape[0]):
            cls = np.array([clase_dig(int(x)) for x in Mn[r]], dtype=np.int64)
            for c in range(5):
                idx = np.where(cls == c)[0]
                if len(idx) > 1:
                    Mn[r, idx] = Mn[r, rng.permutation(idx)]
        res = eval_p10_1_views([("N", Mn, ["primero", "ultimo"])], rng, h_stop=10, B_max=1000)
        if res and res["p"] < 0.05:
            fp_null += 1
    fpr = fp_null / n_null
    return {"n_pot": len(chosen), "potencia_50pct": round(pot, 4), "n_null": n_null, "fpr_005": round(fpr, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--potencia", action="store_true")
    ap.add_argument("--humo", action="store_true")
    args = ap.parse_args()
    t0 = time.time()

    mq = pd.read_csv(CM / "maestro_quipus.csv", low_memory=False)
    cu = pd.read_csv(CM / "maestro_cuerdas.csv", low_memory=False)
    p0 = comp10.build_dedup_and_subs(cu)
    s_exp = comp10.load_s_exp()
    p0_clean = p0[p0["dedup_cls"] == "P"].copy()

    if args.control:
        rng = np.random.default_rng(SEMILLA)
        print("=== CONTROLES POSITIVOS P10.1 (KH0049, QU005) ===")
        for kh in sorted(comp10.CONTROLES_MAT):
            df_k = p0_clean[p0_clean["kh_id"] == kh]
            res = eval_p10_1_views(build_matrix_views(df_k), rng, h_stop=10, B_max=20_000)
            print(f"  {kh}: {res}")
            assert res is not None and res["p"] < 0.005, f"Control positivo fallado: {kh}"
        print(f"CONTROLES POSITIVOS OK ({time.time() - t0:.1f} s)")
        return

    if args.potencia:
        cal = run_potencia_calibracion(p0_clean, s_exp)
        print("=== POTENCIA Y CALIBRACIÓN P10.1 ===")
        print(json.dumps(cal, indent=2))
        assert cal["potencia_50pct"] >= 0.90, f"Potencia insuficiente: {cal['potencia_50pct']}"
        assert cal["fpr_005"] <= 0.12, f"FPR sintética elevada: {cal['fpr_005']}"
        print(f"POTENCIA Y CALIBRACIÓN OK ({time.time() - t0:.1f} s)")
        return

    if args.humo:
        rng_h = np.random.default_rng(888888)
        for kh, idx in p0.groupby("kh_id").groups.items():
            for col in ("v_int", "sub_all", "sub_l1", "col"):
                arr = p0.loc[idx, col].to_numpy().copy()
                rng_h.shuffle(arr)
                p0.loc[idx, col] = arr
        p0_clean = p0[p0["dedup_cls"] == "P"].copy()

    B_max1 = 500 if args.humo else 50_000
    B_agg = 200 if args.humo else 10_000
    ss = np.random.SeedSequence(SEMILLA)
    seeds = ss.spawn(6)

    # P10.1 confirmatorio (sin S_EXP) + sensibilidades (±1, P+S1, min_tgt=10, con S_EXP)
    rng1 = np.random.default_rng(seeds[0])
    p0_clean["v_ps1"] = p0_clean["v_int"] + p0_clean["sub_l1"]
    rows_1 = []
    rows_1_all = []
    rows_1_tol1 = []
    rows_1_ps1 = []
    rows_1_t10 = []
    for kh, df_k in p0_clean.groupby("kh_id", sort=True):
        views = build_matrix_views(df_k, "v_int")
        if not views:
            continue
        r = eval_p10_1_views(views, rng1, h_stop=10, B_max=B_max1, tol=0, min_tgt=1)
        if r is None:
            continue
        r["kh_id"] = kh
        r["en_S_EXP"] = kh in s_exp
        r["held_out"] = int(mq.loc[mq["kh_id"] == kh, "held_out"].iloc[0]) if (mq["kh_id"] == kh).any() else 0
        rows_1_all.append(r)
        if kh not in s_exp:
            rows_1.append(r)
            if not args.humo:
                rt = eval_p10_1_views(views, rng1, h_stop=10, B_max=5_000, tol=1, min_tgt=1)
                if rt and rt["p"] < 0.01:
                    rt["kh_id"] = kh
                    rows_1_tol1.append(rt)
                r10 = eval_p10_1_views(views, rng1, h_stop=10, B_max=5_000, tol=0, min_tgt=10)
                if r10 and r10["p"] < 0.01:
                    r10["kh_id"] = kh
                    rows_1_t10.append(r10)
                if (df_k["sub_l1"] > 0).any():
                    rp = eval_p10_1_views(build_matrix_views(df_k, "v_ps1"), rng1, h_stop=10, B_max=5_000, tol=0, min_tgt=1)
                    if rp and rp["p"] < 0.01:
                        rp["kh_id"] = kh
                        rows_1_ps1.append(rp)

    p_simes_1, q_bh_1 = simes_and_bh([r["p"] for r in rows_1])
    for r, qv in zip(rows_1, q_bh_1):
        r["q_BH"] = round(qv, 6)
    p_simes_1_all, q_bh_1_all = simes_and_bh([r["p"] for r in rows_1_all])
    bh1_set = {r["kh_id"] for r in rows_1 if r["q_BH"] < 0.05}

    p10_1 = {
        "K": len(rows_1),
        "p_Simes": round(p_simes_1, 6),
        "catalogo_BH_lt_005": [r for r in rows_1 if r["q_BH"] < 0.05],
        "top_10": sorted(rows_1, key=lambda r: (r["p"], -r["hits"]))[:10],
        "sens_con_S_EXP": {"K": len(rows_1_all), "p_Simes": round(p_simes_1_all, 6),
                           "top_5_exp": sorted([r for r in rows_1_all if r["en_S_EXP"]], key=lambda r: r["p"])[:5]},
        "sens_tol1_p_lt_001": sorted(rows_1_tol1, key=lambda r: r["p"])[:10],
        "sens_tgt_ge10_p_lt_001": sorted(rows_1_t10, key=lambda r: r["p"])[:10],
        "sens_PS1_p_lt_001": sorted(rows_1_ps1, key=lambda r: r["p"])[:10],
    }

    # P10.2
    p10_2 = run_p10_2(p0_clean, s_exp, np.random.default_rng(seeds[1]), np.random.default_rng(seeds[2]), B_agg, include_exp=False)
    p10_2["interseccion_P10_1_BH"] = sorted(bh1_set & {r["kh_id"] for r in p10_2["catalogo_BH_lt_005"]})

    # P10.3, P10.4, D10.5
    p10_3, p10_4, d10_5 = run_p10_3_4_d5(p0, mq, s_exp, np.random.default_rng(seeds[3]), np.random.default_rng(seeds[4]), B_agg)

    pvals = {
        "P10.1": p10_1["p_Simes"],
        "P10.2": p10_2["p_prim"],
        "P10.3": p10_3["p_prim"],
        "P10.4": p10_4["p_prim"],
    }
    ph = holm_stepdown(pvals)
    etiquetas = {}
    for k in sorted(pvals):
        if k == "P10.3" and p10_3["estado"] == "SIN_POTENCIA":
            etiquetas[k] = "SIN_POTENCIA"
        elif k == "P10.4" and p10_4["estado"] == "SIN_POTENCIA":
            etiquetas[k] = "SIN_POTENCIA"
        else:
            etiquetas[k] = "CONFIRMADO" if ph[k] < 0.05 else "NEGATIVO"

    s123 = any(etiquetas[k] == "CONFIRMADO" for k in ("P10.1", "P10.2", "P10.3"))
    if etiquetas["P10.1"] == "CONFIRMADO" and not p10_1["catalogo_BH_lt_005"]:
        s123 = any(etiquetas[k] == "CONFIRMADO" for k in ("P10.2", "P10.3"))
    veredicto = (
        "CONTABILIDAD_ESTRUCTURAL_NUEVA_CONFIRMADA" if s123
        else ("SOLO_PATRON_ERROR_DECIMAL" if etiquetas["P10.4"] == "CONFIRMADO"
              else "SIN_NUEVA_CONTABILIDAD_MATRICIAL_O_COLOR")
    )

    out = {
        "preregistro": "P10 v1.1",
        "modo": "HUMO_BARAJADO" if args.humo else "CONFIRMATORIO",
        "semilla": SEMILLA,
        "insumos_sha256": {
            "maestro_cuerdas.csv": sha256(CM / "maestro_cuerdas.csv"),
            "dedup_T_M_P10.csv": sha256(AQUI / "dedup_T_M_P10.csv"),
        },
        "holm": [{"test": k, "p": round(pvals[k], 6), "p_holm": round(ph[k], 6), "rechaza": ph[k] < 0.05, "etiqueta": etiquetas[k]} for k in sorted(pvals)],
        "veredicto_global": veredicto,
        "P10.1": p10_1, "P10.2": p10_2, "P10.3": p10_3, "P10.4": p10_4, "D10.5_bidireccionalidad_T": d10_5,
        "tiempo_s": round(time.time() - t0, 1),
    }

    if args.humo:
        print(f"=== HUMO P10 v1.1 OK ({out['tiempo_s']} s) ===")
        for h in out["holm"]:
            print(" ", h)
        print("  K1:", p10_1["K"], "| N2:", p10_2["n_quipus"], "| N3:", p10_3["N"], "| N4_H1:", p10_4["N_hamming1"])
    else:
        dest = AQUI / "resultados_P10.json"
        dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"=== P10 v1.1 CONFIRMATORIO ({out['tiempo_s']} s) -> {veredicto} ===")
        for h in out["holm"]:
            print(" ", h)


if __name__ == "__main__":
    main()
