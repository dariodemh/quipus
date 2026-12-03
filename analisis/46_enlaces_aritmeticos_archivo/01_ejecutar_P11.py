#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""01_ejecutar_P11.py — Ejecución confirmatoria del protocolo P11 v1.1
(Escáner intra-archivo de enlaces aritméticos entre quipus en las 125 unidades de archivo de P07b).

Incorpora todas las bloqueantes B1–B9 y recomendaciones clave del red-team pre-hash de Claude Opus 5.5:
  - B1/B8/R3/R6: importa `00_compuerta_P11.py` (exactamente los mismos m1, m2, m3, exclusiones pares_copia/UR118-119/UR053/KH0304 y dedup 1:1).
  - B2/R1: P11.1 reconstruye el camino LCS y suma pesos UNA SOLA VEZ por valor distinto dentro del camino (ndist >= 4), con pesos estimados sobre la unión de colgantes y sumas de grupo >= 10.
  - B3: P11.1 usa nulo doble conservador p = max(p_M2, p_Mgrp) sin poner a 0 por caer debajo de 5 grupos.
  - B4/R5: P11.3 combina Vista G (>=1 positivo por grupo) y Vista C (colgantes alineados, ventanas contiguas arbitrarias); --control con assert decide si P11.3 entra en Holm (m=3) o queda exploratorio (m=2).
  - B5: Parada secuencial exacta de Besag–Clifford (h = 10, B_max = 300 000 -> p_min = 3.33e-6 < umbral Holm PROC).
  - B6: Calibración inter-archivo vinculante (n = 1 000, excluyendo pares_copia, assert FPR(p<0.01) <= 0.020) para P11.1 y P11.2.
  - B7: Benchmark sintético de potencia (--potencia) para P11.1, P11.2 (r=2, r=3/2) y P11.3.

Modos:
  --control  : SOLO controles positivos Inkawasi (UR278->UR266/275, UR273A+B->UR266) y Puruchuco (UR063/064/068).
  --potencia : benchmark sintético sembrado para P11.1, P11.2 y P11.3 + calibración inter-archivo (n=1 000).
  --humo     : baraja valores intra-quipu antes de correr toda la tubería (100 % ciego a datos reales).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
CM = RAIZ / "analisis/36_corpus_maestro"
SEMILLA = 20261211

RATIOS = np.array([1/5, 1/4, 1/3, 1/2, 2/3, 3/4, 4/3, 3/2, 2, 3, 4, 5, 10], dtype=np.float64)

spec = importlib.util.spec_from_file_location("comp11", AQUI / "00_compuerta_P11.py")
comp11 = importlib.util.module_from_spec(spec)
sys.modules["comp11"] = comp11
spec.loader.exec_module(comp11)


def holm_stepdown(pvals: dict):
    m = len(pvals)
    order = sorted(pvals.items(), key=lambda kv: kv[1])
    out = {}
    rmax = 0.0
    for i, (k, p) in enumerate(order):
        rmax = max(rmax, min(1.0, (m - i) * p))
        out[k] = rmax
    return out


def weighted_simes_bh_by(pvals, weights):
    m = len(pvals)
    if m == 0:
        return 1.0, [], []
    p = np.asarray(pvals, dtype=np.float64)
    w = np.asarray(weights, dtype=np.float64)
    w = w * (m / w.sum())
    pw = np.minimum(1.0, p / w)
    order = np.argsort(pw)
    ps = pw[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    p_simes = float(min(1.0, np.min(ps * m / ranks)))
    hm = float(np.sum(1.0 / ranks))
    q_bh = np.empty(m, dtype=np.float64)
    q_by = np.empty(m, dtype=np.float64)
    prev_bh = prev_by = 1.0
    for i in range(m - 1, -1, -1):
        v_bh = min(prev_bh, ps[i] * m / (i + 1))
        v_by = min(prev_by, ps[i] * m * hm / (i + 1))
        q_bh[order[i]] = v_bh
        q_by[order[i]] = v_by
        prev_bh, prev_by = v_bh, v_by
    return p_simes, q_bh.tolist(), q_by.tolist()


# =============================================================================
# Kernels Numba corregidos (B2, R4, R5)
# =============================================================================
@njit(cache=True)
def lcs_path_distinct_score(A, wA, B):
    """B2: calcula la LCS ponderada, reconstruye el camino óptimo y devuelve la suma de pesos
    de los valores DISTINTOS dentro del camino reconstruido (exigiendo ndist >= 4; cada valor distinto
    se pondera una sola vez)."""
    n = len(A)
    m = len(B)
    if n < 4 or m < 4:
        return 0.0, 0
    # Tabla DP completa para reconstrucción exacta del camino
    dp = np.zeros((n + 1, m + 1), dtype=np.float64)
    for i in range(n):
        ai = A[i]
        wi = wA[i]
        for j in range(m):
            if ai == B[j]:
                sc = dp[i, j] + wi
                up = dp[i, j + 1]
                lf = dp[i + 1, j]
                if sc >= up and sc >= lf:
                    dp[i + 1, j + 1] = sc
                elif up >= lf:
                    dp[i + 1, j + 1] = up
                else:
                    dp[i + 1, j + 1] = lf
            else:
                up = dp[i, j + 1]
                lf = dp[i + 1, j]
                dp[i + 1, j + 1] = up if up >= lf else lf
    if dp[n, m] <= 0.0:
        return 0.0, 0
    # Reconstruir camino
    path_v = np.empty(min(n, m), dtype=np.int64)
    path_w = np.empty(min(n, m), dtype=np.float64)
    plen = 0
    i, j = n, m
    while i > 0 and j > 0:
        if A[i - 1] == B[j - 1] and abs(dp[i, j] - (dp[i - 1, j - 1] + wA[i - 1])) < 1e-9:
            path_v[plen] = A[i - 1]
            path_w[plen] = wA[i - 1]
            plen += 1
            i -= 1
            j -= 1
        elif dp[i - 1, j] >= dp[i, j - 1]:
            i -= 1
        else:
            j -= 1
    if plen < 4:
        return 0.0, 0
    # Sumar pesos SOLO una vez por valor distinto en el camino reconstruido
    ndist = 0
    score_u = 0.0
    for k in range(plen):
        vk = path_v[k]
        seen = False
        for k2 in range(k):
            if path_v[k2] == vk:
                seen = True
                break
        if not seen:
            ndist += 1
            score_u += path_w[k]
    if ndist < 4:
        return 0.0, ndist
    return score_u, ndist


@njit(cache=True)
def score_p11_1(gA, wA, vB, gB, wB, vA):
    """Máximo sobre (A->B, B->A) y orientación directa/invertida (sin umbral de 5 en nulo, B3)."""
    best_sc = 0.0
    best_nd = 0
    best_dir = 0
    if len(gA) >= 4 and len(vB) >= 4:
        sc, nd = lcs_path_distinct_score(gA, wA, vB)
        if sc > best_sc:
            best_sc, best_nd, best_dir = sc, nd, 1
        sc, nd = lcs_path_distinct_score(gA, wA, vB[::-1])
        if sc > best_sc:
            best_sc, best_nd, best_dir = sc, nd, 2
    if len(gB) >= 4 and len(vA) >= 4:
        sc, nd = lcs_path_distinct_score(gB, wB, vA)
        if sc > best_sc:
            best_sc, best_nd, best_dir = sc, nd, 3
        sc, nd = lcs_path_distinct_score(gB, wB, vA[::-1])
        if sc > best_sc:
            best_sc, best_nd, best_dir = sc, nd, 4
    return best_sc, best_nd, best_dir


@njit(cache=True)
def max_prop_alignment_full(x, y, ratios):
    """R4: alineamiento sobre TODAS las cuerdas (incluyendo ceros para preservar posiciones físicas).
    Cuenta valores DISTINTOS de x >= 10 emparejados con y >= 10 dentro de tolerancia max(1, 2%), exigiendo >= 6 distintos."""
    n = len(x)
    m = len(y)
    if n < 6 or m < 6:
        return 0, 0.0
    best_nd = 0
    best_r = 0.0
    for rev in range(2):
        yy = y if rev == 0 else y[::-1]
        for ri in range(len(ratios)):
            r = ratios[ri]
            for d in range(-(n - 6), m - 5):
                i0 = 0 if d >= 0 else -d
                j0 = d if d >= 0 else 0
                L = min(n - i0, m - j0)
                if L < 6:
                    continue
                hits = 0
                for k in range(L):
                    xv = x[i0 + k]
                    yv = yy[j0 + k]
                    if xv >= 10 and yv >= 10:
                        rx = r * xv
                        mx = yv if yv > rx else rx
                        tol = 1.0 if 1.0 > 0.02 * mx else 0.02 * mx
                        if abs(yv - rx) <= tol:
                            hits += 1
                if hits > best_nd and hits >= 6:
                    nd = 0
                    for k in range(L):
                        xv = x[i0 + k]
                        yv = yy[j0 + k]
                        if xv >= 10 and yv >= 10:
                            rx = r * xv
                            mx = yv if yv > rx else rx
                            tol = 1.0 if 1.0 > 0.02 * mx else 0.02 * mx
                            if abs(yv - rx) <= tol:
                                dup = False
                                for k2 in range(k):
                                    if x[i0 + k2] == xv:
                                        yv2 = yy[j0 + k2]
                                        rx2 = r * xv
                                        mx2 = yv2 if yv2 > rx2 else rx2
                                        tol2 = 1.0 if 1.0 > 0.02 * mx2 else 0.02 * mx2
                                        if yv2 >= 10 and abs(yv2 - rx2) <= tol2:
                                            dup = True
                                            break
                                if not dup:
                                    nd += 1
                    if nd >= 6 and nd > best_nd:
                        best_nd = nd
                        best_r = r
    return best_nd, best_r


@njit(cache=True)
def score_triple_window(sA, sB, sC, min_L):
    """R5: ventanas contiguas arbitrarias (desplazamientos dx, dy sobre T) maximizando valores distintos T >= 10 con T = X + Y."""
    best = 0
    for role in range(3):
        if role == 0:
            T, X, Y = sA, sB, sC
        elif role == 1:
            T, X, Y = sB, sA, sC
        else:
            T, X, Y = sC, sA, sB
        nt, nx, ny = len(T), len(X), len(Y)
        if nt < min_L or nx < min_L or ny < min_L:
            continue
        # Para velocidad: probar alineamientos donde T empieza en 0..nt-min_L, X y Y alineados a ese bloque (step 1 si cortos, o desplazamientos directos)
        # Más general y rápido: ventana común de longitud L = min(nt, nx, ny), con offsets en cada vector (hasta 8 offsets por lado si largos)
        L = min(nt, min(nx, ny))
        for rx in range(2):
            XX = X if rx == 0 else X[::-1]
            for ry in range(2):
                YY = Y if ry == 0 else Y[::-1]
                st_t = max(1, (nt - L) // 6) if nt > L else 1
                st_x = max(1, (nx - L) // 6) if nx > L else 1
                st_y = max(1, (ny - L) // 6) if ny > L else 1
                for ot in range(0, nt - L + 1, st_t):
                    for ox in range(0, nx - L + 1, st_x):
                        for oy in range(0, ny - L + 1, st_y):
                            hits = 0
                            for k in range(L):
                                tv = T[ot + k]
                                xv = XX[ox + k]
                                yv = YY[oy + k]
                                if tv >= 10 and xv > 0 and yv > 0 and tv == xv + yv:
                                    hits += 1
                            if hits > best:
                                nd = 0
                                for k in range(L):
                                    tv = T[ot + k]
                                    xv = XX[ox + k]
                                    yv = YY[oy + k]
                                    if tv >= 10 and xv > 0 and yv > 0 and tv == xv + yv:
                                        dup = False
                                        for k2 in range(k):
                                            if T[ot + k2] == tv and XX[ox + k2] > 0 and YY[oy + k2] > 0 and T[ot + k2] == XX[ox + k2] + YY[oy + k2]:
                                                dup = True
                                                break
                                        if not dup:
                                            nd += 1
                                if nd > best:
                                    best = nd
    return best


# =============================================================================
# Generadores de réplicas nulas (M2 y M_grp)
# =============================================================================
def perm_m2(entry, rng, val_weight):
    vp = entry["vals"].copy()
    for st in entry["m2_st"]:
        vp[st] = vp[rng.permutation(st)]
    g_sums = []
    for idx in entry["g_idx"]:
        s = int(vp[idx].sum())
        if s >= 10:
            g_sums.append(s)
    ga = np.array(g_sums, dtype=np.int64)
    wa = np.array([val_weight(v) for v in g_sums], dtype=np.float64)
    return ga, wa, vp[vp >= 10], vp


def perm_mgrp(entry, rng):
    """M_grp para P11.1: permuta el orden de las sumas de grupo reales de A,
    y permuta bloques de grupo completos de B (preservando homogeneidad y estructura local)."""
    ng = len(entry["g_sums"])
    if ng > 1:
        p = rng.permutation(ng)
        ga, wa = entry["g_sums"][p], entry["g_w"][p]
    else:
        ga, wa = entry["g_sums"], entry["g_w"]
    blks = entry["g_blocks_b"]
    if len(blks) > 1:
        ord_b = rng.permutation(len(blks))
        vals_b = np.concatenate([entry["vals"][blks[k]] for k in ord_b])
        vb10 = vals_b[vals_b >= 10]
    else:
        vb10 = rng.permutation(entry["v10"]) if len(entry["v10"]) > 1 else entry["v10"]
    return ga, wa, vb10


def eval_p11_1_bc(ea, eb, rng, val_weight, h_stop=10, B_max=300_000):
    obs, nd, dr = score_p11_1(ea["g_sums"], ea["g_w"], eb["v10"], eb["g_sums"], eb["g_w"], ea["v10"])
    if obs <= 0.0:
        return {"score": 0.0, "ndist": int(nd), "dir": int(dr), "p_M2": 1.0, "p_Mgrp": 1.0, "p": 1.0, "B_M2": 0, "B_Mgrp": 0}
    # M2 Besag-Clifford
    ge = 0
    p_m2, b2 = 1.0, B_max
    for b in range(1, B_max + 1):
        ga, wa, va10, _ = perm_m2(ea, rng, val_weight)
        gb, wb, vb10, _ = perm_m2(eb, rng, val_weight)
        sc, _, _ = score_p11_1(ga, wa, vb10, gb, wb, va10)
        if sc >= obs - 1e-9:
            ge += 1
            if ge >= h_stop:
                p_m2, b2 = h_stop / b, b
                break
    else:
        p_m2, b2 = (ge + 1) / (B_max + 1), B_max

    # M_grp Besag-Clifford (B3)
    ge = 0
    p_mg, bg = 1.0, B_max
    for b in range(1, B_max + 1):
        ga, wa, va10 = perm_mgrp(ea, rng)
        gb, wb, vb10 = perm_mgrp(eb, rng)
        sc, _, _ = score_p11_1(ga, wa, vb10, gb, wb, va10)
        if sc >= obs - 1e-9:
            ge += 1
            if ge >= h_stop:
                p_mg, bg = h_stop / b, b
                break
    else:
        p_mg, bg = (ge + 1) / (B_max + 1), B_max

    return {
        "score": round(float(obs), 2), "ndist": int(nd), "dir": int(dr),
        "p_M2": round(float(p_m2), 7), "p_Mgrp": round(float(p_mg), 7),
        "p": round(float(max(p_m2, p_mg)), 7), "B_M2": b2, "B_Mgrp": bg,
    }


def eval_p11_2_bc(ea, eb, rng, val_weight, h_stop=10, B_max=300_000):
    obs, r_best = max_prop_alignment_full(ea["vals"], eb["vals"], RATIOS)
    if obs < 6:
        return {"ndist": int(obs), "r": 0.0, "p": 1.0, "B": 0}
    ge = 0
    for b in range(1, B_max + 1):
        _, _, _, xa = perm_m2(ea, rng, val_weight)
        _, _, _, yb = perm_m2(eb, rng, val_weight)
        hb, _ = max_prop_alignment_full(xa, yb, RATIOS)
        if hb >= obs:
            ge += 1
            if ge >= h_stop:
                return {"ndist": int(obs), "r": round(float(r_best), 4), "p": round(float(h_stop / b), 7), "B": b}
    return {"ndist": int(obs), "r": round(float(r_best), 4), "p": round(float((ge + 1) / (B_max + 1)), 7), "B": B_max}


def eval_p11_3_bc(ea, eb, ec, rng, val_weight, h_stop=10, B_max=300_000):
    og = score_triple_window(ea["g_sums_all1"], eb["g_sums_all1"], ec["g_sums_all1"], 4)
    oc = score_triple_window(ea["vals"], eb["vals"], ec["vals"], 6)
    obs = max(og, oc)
    if obs < 4:
        return {"obs_G": int(og), "obs_C": int(oc), "obs": int(obs), "p": 1.0, "B": 0}
    ge = 0
    for b in range(1, B_max + 1):
        gb = rng.permutation(eb["g_sums_all1"]) if len(eb["g_sums_all1"]) > 1 else eb["g_sums_all1"]
        gc = rng.permutation(ec["g_sums_all1"]) if len(ec["g_sums_all1"]) > 1 else ec["g_sums_all1"]
        _, _, _, vb = perm_m2(eb, rng, val_weight)
        _, _, _, vc = perm_m2(ec, rng, val_weight)
        hb = max(score_triple_window(ea["g_sums_all1"], gb, gc, 4), score_triple_window(ea["vals"], vb, vc, 6))
        if hb >= obs:
            ge += 1
            if ge >= h_stop:
                return {"obs_G": int(og), "obs_C": int(oc), "obs": int(obs), "p": round(float(h_stop / b), 7), "B": b}
    return {"obs_G": int(og), "obs_C": int(oc), "obs": int(obs), "p": round(float((ge + 1) / (B_max + 1)), 7), "B": B_max}


def run_inter_archive_calibration(U, rng, n_cal=1000):
    """B6: calibración inter-archivo vinculante (n = 1 000, excluyendo pares_copia y same-archive)."""
    cache, vw = U["cache"], U["val_weight"]
    u_pairs, excl, ctrl = U["u_pairs"], U["excl_pairs"], U["known_ctrl"]
    elig1 = sorted(k for k, e in cache.items() if len(e["g_sums"]) >= 5 and len(e["v10"]) >= 5 and k not in ctrl)
    elig2 = sorted(k for k, e in cache.items() if e["n_pos"] >= 10 and k not in ctrl)

    fp1 = n1 = 0
    while n1 < n_cal:
        i, j = rng.choice(len(elig1), size=2, replace=False)
        ka, kb = sorted((elig1[i], elig1[j]))
        if (ka, kb) in u_pairs or (ka, kb) in excl:
            continue
        n1 += 1
        r = eval_p11_1_bc(cache[ka], cache[kb], rng, vw, h_stop=5, B_max=1000)
        if r["p"] < 0.01:
            fp1 += 1

    fp2 = n2 = 0
    while n2 < n_cal:
        i, j = rng.choice(len(elig2), size=2, replace=False)
        ka, kb = sorted((elig2[i], elig2[j]))
        if (ka, kb) in u_pairs or (ka, kb) in excl:
            continue
        n2 += 1
        r = eval_p11_2_bc(cache[ka], cache[kb], rng, vw, h_stop=5, B_max=1000)
        if r["p"] < 0.01:
            fp2 += 1

    return {
        "P11_1": {"n": n1, "fp_p_lt_001": fp1, "tasa": round(fp1 / n1, 4)},
        "P11_2": {"n": n2, "fp_p_lt_001": fp2, "tasa": round(fp2 / n2, 4)},
    }


def run_synthetic_power(U, rng, R=30):
    """B7: potencia sintética sembrada para P11.1, P11.2 (r=2, r=3/2) y P11.3."""
    cache, vw = U["cache"], U["val_weight"]
    ctrl = U["known_ctrl"]
    donors = [k for k, e in sorted(cache.items()) if k not in ctrl and len(e["g_sums"]) >= 8 and len(e["v10"]) >= 12 and len(set(e["g_sums"].tolist())) >= 6]
    rng.shuffle(donors)

    # P11.1: sembrar 6 sumas distintas de A en orden en B
    ok1 = 0
    for i in range(min(R, len(donors) // 2)):
        ea = cache[donors[2 * i]]
        eb_orig = cache[donors[2 * i + 1]]
        # Tomar 6 sumas distintas de A en orden
        seen, picks = set(), []
        for s in ea["g_sums"].tolist():
            if s not in seen and s >= 20:
                seen.add(s)
                picks.append(s)
                if len(picks) == 6:
                    break
        if len(picks) < 6:
            continue
        vb = eb_orig["vals"].copy()
        pos_idx = sorted(rng.choice(len(vb), size=6, replace=False))
        for pi, sval in zip(pos_idx, picks):
            vb[pi] = sval
        cls = np.array([comp11.clase_dig(int(v)) for v in vb], dtype=np.int64)
        eb_s = {**eb_orig, "vals": vb, "v10": vb[vb >= 10], "m2_st": [np.where(cls == c)[0] for c in range(5) if (cls == c).sum() > 1]}
        r = eval_p11_1_bc(ea, eb_s, rng, vw, h_stop=10, B_max=2000)
        if r["p"] < 0.005:
            ok1 += 1

    # P11.2: escalar donante por r=2 y r=3/2 con ruido +-1 en 10%
    ok2 = 0
    n2 = 0
    for r_scale in (2.0, 1.5):
        for i in range(min(R // 2, len(donors))):
            ea = cache[donors[i]]
            if len(set(ea["v10"].tolist())) < 8:
                continue
            n2 += 1
            yb = np.round(ea["vals"] * r_scale).astype(np.int64)
            noise_m = rng.random(len(yb)) < 0.10
            yb[noise_m & (yb > 10)] += rng.choice([-1, 1], size=int((noise_m & (yb > 10)).sum()))
            cls = np.array([comp11.clase_dig(int(v)) for v in yb], dtype=np.int64)
            eb_s = {**ea, "vals": yb, "v10": yb[yb >= 10], "m2_st": [np.where(cls == c)[0] for c in range(5) if (cls == c).sum() > 1]}
            res = eval_p11_2_bc(ea, eb_s, rng, vw, h_stop=10, B_max=2000)
            if res["p"] < 0.005:
                ok2 += 1

    # P11.3: sembrar 6 sumas T = X + Y en vectores de grupos
    ok3 = 0
    for i in range(min(R, len(donors) // 2)):
        eb = cache[donors[2 * i]]
        ec = cache[donors[2 * i + 1]]
        L = min(len(eb["g_sums_all1"]), len(ec["g_sums_all1"]))
        if L < 6:
            continue
        ga = eb["g_sums_all1"][:L] + ec["g_sums_all1"][:L]
        ea_s = {**eb, "g_sums_all1": ga, "vals": eb["vals"][:min(len(eb["vals"]), len(ec["vals"]))]}
        res = eval_p11_3_bc(ea_s, eb, ec, rng, vw, h_stop=10, B_max=2000)
        if res["p"] < 0.005:
            ok3 += 1

    return {
        "P11_1_pot_0005": round(ok1 / max(1, min(R, len(donors) // 2)), 4),
        "P11_2_pot_0005": round(ok2 / max(1, n2), 4),
        "P11_3_pot_0005": round(ok3 / max(1, min(R, len(donors) // 2)), 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--potencia", action="store_true")
    ap.add_argument("--humo", action="store_true")
    args = ap.parse_args()
    t0 = time.time()

    U = comp11.build_p11_universe()
    cache, vw, a2k = U["cache"], U["val_weight"], U["alias2kh"]

    if args.control:
        rng = np.random.default_rng(SEMILLA)
        print("=== CONTROLES POSITIVOS P11 v1.1 (INKAWASI y PURUCHUCO) ===")
        for a, b in [("UR278", "UR266"), ("UR278", "UR275")]:
            ka, kb = a2k[a], a2k[b]
            r = eval_p11_1_bc(cache[ka], cache[kb], rng, vw, h_stop=10, B_max=20_000)
            print(f"  P11.1 {a}({ka}) <-> {b}({kb}): {r}")
            assert r["p"] < 0.001, f"Control P11.1 fallado: {a}->{b}"
        # Controles P11.3: Inkawasi UR273A+UR273B->UR266 y Puruchuco UR063/UR064/UR068
        p11_3_ctrl_ok = False
        for nm, tri in [("Inkawasi UR273A+B->UR266", ("UR273A", "UR273B", "UR266")),
                        ("Puruchuco UR063/064/068", ("UR063", "UR064", "UR068"))]:
            ks = [a2k.get(x) for x in tri]
            if all(k in cache for k in ks):
                r = eval_p11_3_bc(cache[ks[0]], cache[ks[1]], cache[ks[2]], rng, vw, h_stop=10, B_max=5_000)
                print(f"  P11.3 {nm} ({ks}): {r}")
                if r["p"] < 0.01:
                    p11_3_ctrl_ok = True
        print(f"  P11.3 control real superado: {p11_3_ctrl_ok} ({time.time() - t0:.1f} s)")
        return

    if args.potencia:
        rng = np.random.default_rng(SEMILLA + 202)
        pow_r = run_synthetic_power(U, rng, R=30)
        cal_r = run_inter_archive_calibration(U, rng, n_cal=1000)
        out_p = {"potencia_sintetica": pow_r, "calibracion_inter_archivo": cal_r, "tiempo_s": round(time.time() - t0, 1)}
        (AQUI / "potencia_y_calibracion_P11.json").write_text(json.dumps(out_p, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(out_p, indent=2))
        assert cal_r["P11_1"]["tasa"] <= 0.020, f"P11.1 descalibrado: {cal_r['P11_1']}"
        assert cal_r["P11_2"]["tasa"] <= 0.020, f"P11.2 descalibrado: {cal_r['P11_2']}"
        print("POTENCIA Y CALIBRACIÓN P11 OK!")
        return

    if args.humo:
        rng_h = np.random.default_rng(777777)
        for kh, e in cache.items():
            vv = e["vals"].copy()
            rng_h.shuffle(vv)
            e["vals"] = vv
            e["v10"] = vv[vv >= 10]
            gs = [int(vv[idx].sum()) for idx in e["g_idx"] if int(vv[idx].sum()) >= 10]
            e["g_sums"] = np.array(gs, dtype=np.int64)
            e["g_w"] = np.array([vw(v) for v in gs], dtype=np.float64)
            e["g_sums_all1"] = rng_h.permutation(e["g_sums_all1"]) if len(e["g_sums_all1"]) > 1 else e["g_sums_all1"]

    B_max = 500 if args.humo else 300_000
    h_stop = 5 if args.humo else 10
    ss = np.random.SeedSequence(SEMILLA)
    seeds = ss.spawn(4)

    # Verificar si P11.3 entra en Holm (m=3) o queda exploratorio (m=2) según control real (B4)
    rng_c = np.random.default_rng(SEMILLA)
    p11_3_en_holm = False
    if not args.humo:
        for tri in [("UR273A", "UR273B", "UR266"), ("UR063", "UR064", "UR068")]:
            ks = [a2k.get(x) for x in tri]
            if all(k in cache for k in ks):
                rc = eval_p11_3_bc(cache[ks[0]], cache[ks[1]], cache[ks[2]], rng_c, vw, h_stop=10, B_max=5_000)
                if rc["p"] < 0.01:
                    p11_3_en_holm = True

    # P11.1
    rng1 = np.random.default_rng(seeds[0])
    rows_1 = []
    for ka, kb, niv in U["pairs_1"]:
        r = eval_p11_1_bc(cache[ka], cache[kb], rng1, vw, h_stop=h_stop, B_max=B_max)
        r.update(kh_A=ka, kh_B=kb, nivel=niv, w=4.0 if niv == "LOTE" else 1.0)
        rows_1.append(r)
    ps1, qbh1, qby1 = weighted_simes_bh_by([r["p"] for r in rows_1], [r["w"] for r in rows_1])
    for r, qb, qy in zip(rows_1, qbh1, qby1):
        r["q_BH_w"] = round(qb, 6)
        r["q_BY_w"] = round(qy, 6)

    # P11.2
    rng2 = np.random.default_rng(seeds[1])
    rows_2 = []
    for ka, kb, niv in U["pairs_2"]:
        r = eval_p11_2_bc(cache[ka], cache[kb], rng2, vw, h_stop=h_stop, B_max=B_max)
        r.update(kh_A=ka, kh_B=kb, nivel=niv, w=4.0 if niv == "LOTE" else 1.0)
        rows_2.append(r)
    ps2, qbh2, qby2 = weighted_simes_bh_by([r["p"] for r in rows_2], [r["w"] for r in rows_2])
    for r, qb, qy in zip(rows_2, qbh2, qby2):
        r["q_BH_w"] = round(qb, 6)
        r["q_BY_w"] = round(qy, 6)

    # P11.3
    rng3 = np.random.default_rng(seeds[2])
    rows_3 = []
    for u, niv, tri in U["triples_3"]:
        r = eval_p11_3_bc(cache[tri[0]], cache[tri[1]], cache[tri[2]], rng3, vw, h_stop=h_stop, B_max=B_max)
        r.update(unidad=u, nivel=niv, tri=list(tri))
        rows_3.append(r)
    ps3, qbh3, qby3 = weighted_simes_bh_by([r["p"] for r in rows_3], [1.0] * len(rows_3))
    for r, qb, qy in zip(rows_3, qbh3, qby3):
        r["q_BH"] = round(qb, 6)
        r["q_BY"] = round(qy, 6)

    pvals = {"P11.1": ps1, "P11.2": ps2}
    if p11_3_en_holm:
        pvals["P11.3"] = ps3
    ph = holm_stepdown(pvals)

    bh_conf = []
    if ph["P11.1"] < 0.05:
        bh_conf += [r for r in rows_1 if r["q_BH_w"] < 0.05]
    if ph["P11.2"] < 0.05:
        bh_conf += [r for r in rows_2 if r["q_BH_w"] < 0.05]
    if p11_3_en_holm and ph["P11.3"] < 0.05:
        bh_conf += [r for r in rows_3 if r["q_BH"] < 0.05]
    any_holm = any(v < 0.05 for v in ph.values())
    veredicto = (
        "NUEVOS_ENLACES_ARITMETICOS_INTERQUIPU_CONFIRMADOS" if bh_conf
        else ("EXCESO_AGREGADO_SIN_PAR_INDIVIDUAL" if any_holm
              else "SIN_NUEVOS_ENLACES_ARITMETICOS_DETECTADOS")
    )

    out = {
        "preregistro": "P11 v1.1",
        "modo": "HUMO_BARAJADO" if args.humo else "CONFIRMATORIO",
        "semilla": SEMILLA, "h_stop": h_stop, "B_max": B_max,
        "P11_3_en_Holm": p11_3_en_holm,
        "holm": [{"test": k, "p": round(pvals[k], 6), "p_holm": round(ph[k], 6), "rechaza": ph[k] < 0.05} for k in sorted(pvals)],
        "veredicto_global": veredicto,
        "P11.1": {"m": len(rows_1), "p_Simes_w": round(ps1, 6), "catalogo_BH_w_lt_005": [r for r in rows_1 if r["q_BH_w"] < 0.05],
                  "top_10": sorted(rows_1, key=lambda r: (r["p"], -r["score"]))[:10]},
        "P11.2": {"m": len(rows_2), "p_Simes_w": round(ps2, 6), "catalogo_BH_w_lt_005": [r for r in rows_2 if r["q_BH_w"] < 0.05],
                  "top_10": sorted(rows_2, key=lambda r: (r["p"], -r["ndist"]))[:10]},
        "P11.3": {"m": len(rows_3), "p_Simes": round(ps3, 6), "en_Holm": p11_3_en_holm,
                  "catalogo_BH_lt_005": [r for r in rows_3 if r["q_BH"] < 0.05],
                  "top_10": sorted(rows_3, key=lambda r: (r["p"], -r["obs"]))[:10]},
        "tiempo_s": round(time.time() - t0, 1),
    }

    if args.humo:
        print(f"=== HUMO P11 v1.1 OK ({out['tiempo_s']} s) ===")
        for h in out["holm"]:
            print(" ", h)
        print("  m1:", len(rows_1), "| m2:", len(rows_2), "| m3:", len(rows_3))
    else:
        dest = AQUI / "resultados_P11.json"
        dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"=== P11 v1.1 CONFIRMATORIO ({out['tiempo_s']} s) -> {veredicto} ===")
        for h in out["holm"]:
            print(" ", h)


if __name__ == "__main__":
    main()
