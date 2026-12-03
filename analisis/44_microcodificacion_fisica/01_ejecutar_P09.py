#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""01_ejecutar_P09.py — Ejecución confirmatoria del protocolo P09 v1.1 (Micro-codificación física OKR).

Incorpora todas las correcciones bloqueantes B1–B8 del red-team pre-hash de Claude Opus 5.5:
  - B1: Puntaje único por cuerda primaria residualizado por tipo de nudo (nulo conjunto por cuerda).
  - B2: Permutaciones primarias dentro de grupos físicos (KHIPU_ID, CLUSTER_ID).
  - B3: Dirección dominante binaria + estratificación por n_nudos_bin in {1,2,3,4+} y minoría >= 2.
  - B4: P09.4 estratificado por (KHIPU_ID, floor(log10 v_padre)) + sensibilidad intra-padre.
  - B5: Media de Spearman por quipu (no mediana degenerada) + diferencia Mantel-Haenszel en P09.1; umbral >= 0.05.
  - B6: Exclusión de cuerdas rotas (TERMINATION='B') en el primario de P09.2, P09.4 y P09.5 (+ sensibilidad con rotas).
  - B7: LORO normalizado (minúsculas) por estabilidad de signo y >= 50 % del efecto (+ LORO por prefijo AS/UR).
  - B8: Paridad total con P09 v1.1 (incluye D09.6, D09.7 y D09.8; colores desde OKR khipu.db; spawn(8)).

Modos:
  --humo : permutación ciega de variables objetivo por bloques de grupo + verificación de calibración (sin tocar datos confirmatorios).
"""
import argparse
import hashlib
import json
import math
import re
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
OKR_DB = RAIZ / "data/external/open-khipu-repository/data/khipu.db"
SEMILLA = 20261209
EXCL_CLS = {"T", "M", "TPA", "PA", "X"}
DUP_EXCL_OKR = {"KH0469"}  # posible duplicado físico de KH0155 (R5)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def holm_stepdown(pvals: dict):
    m = len(pvals)
    order = sorted(pvals.items(), key=lambda kv: kv[1])
    out = {}
    rmax = 0.0
    for i, (k, p) in enumerate(order):
        rmax = max(rmax, min(1.0, (m - i) * p))
        out[k] = rmax
    return out


def n_bin(n: int) -> int:
    return n if n <= 3 else 4


def inv_prefix(inv_num: str) -> str:
    m = re.match(r"^([A-Za-z]{2,3})", str(inv_num or "").strip())
    return m.group(1).upper() if m else "OTRO"


def load_okr_tables():
    con = sqlite3.connect(f"file:{OKR_DB}?mode=ro", uri=True)

    def rgb_to_L(r, g, b):
        def lin(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        y = 0.2126729 * lin(r) + 0.7151522 * lin(g) + 0.0721750 * lin(b)
        fy = y ** (1.0 / 3.0) if y > 0.008856 else (7.787 * y + 16.0 / 116.0)
        return round(116.0 * fy - 16.0, 3)

    cmap = {}
    for code, r, g, b in con.execute(
        "SELECT AS_COLOR_CD, R_DEC, G_DEC, B_DEC FROM ascher_color_dc WHERE R_DEC IS NOT NULL"
    ):
        cu = str(code).upper().strip()
        cmap[cu] = rgb_to_L(float(r), float(g), float(b))
        if cu.startswith("0"):
            cmap["O" + cu[1:]] = cmap[cu]

    cord_color = {}
    for cid, c1 in con.execute("SELECT CORD_ID, COLOR_CD_1 FROM ascher_cord_color ORDER BY color_id"):
        if cid not in cord_color and c1:
            tok = str(c1).upper().strip()
            if tok:
                cord_color[cid] = tok

    kmeta = {}
    for kid, okr, inv, cb, prov, mus in con.execute(
        "SELECT KHIPU_ID, COALESCE(OKR_NUM,''), COALESCE(INVESTIGATOR_NUM,''), COALESCE(CREATED_BY,'sin_dato'), "
        "COALESCE(PROVENANCE,''), COALESCE(MUSEUM_NAME,'') FROM khipu_main"
    ):
        cb_n = (cb or "sin_dato").strip().lower() or "sin_dato"
        kmeta[kid] = {"okr": okr, "pref": inv_prefix(inv), "cb": cb_n, "prov": prov, "mus": mus}

    kc_pos = defaultdict(list)
    kc_val = {}
    kc_ord = {}
    kc_to_cord = {}
    for clid, cid, ordn, spos, tval in con.execute(
        "SELECT CLUSTER_ID, CORD_ID, ORDINAL, START_POS, TOTAL_VALUE FROM knot_cluster"
    ):
        kc_to_cord[clid] = cid
        kc_ord[clid] = ordn
        if spos is not None:
            try:
                sp = float(spos)
                if sp > 0:
                    kc_pos[cid].append(sp)
            except Exception:
                pass
        kc_val[clid] = tval

    cord_val = defaultdict(int)
    cl_val_sum = defaultdict(int)
    cord_type_dir = defaultdict(lambda: [0, 0])  # (cid, tc) -> [nS, nZ]
    cord_type_ords = defaultdict(list)  # (cid, tc) -> list of (ord, dir)
    for cid, clid, tcode, direc, kvt in con.execute(
        "SELECT CORD_ID, CLUSTER_ID, UPPER(TRIM(COALESCE(TYPE_CODE,''))), UPPER(TRIM(COALESCE(DIRECTION,''))), knot_value_type FROM knot"
    ):
        if kvt is not None:
            try:
                cl_val_sum[clid] += int(round(float(kvt)))
            except Exception:
                pass
        if tcode in ("S", "L", "E") and direc in ("S", "Z"):
            cord_type_dir[(cid, tcode)][0 if direc == "S" else 1] += 1
            cord_type_ords[(cid, tcode)].append((kc_ord.get(clid), direc))

    for clid, cid in kc_to_cord.items():
        v = cl_val_sum.get(clid, 0)
        if v == 0 and kc_val.get(clid) is not None:
            try:
                v = int(round(float(kc_val[clid])))
            except Exception:
                pass
        cord_val[cid] += v

    cords = {}
    for cid, kid, lvl, cls, att, tw, th, fib, term, pf, apos, clid in con.execute("""
        SELECT CORD_ID, KHIPU_ID, CORD_LEVEL, UPPER(TRIM(COALESCE(CORD_CLASSIFICATION,''))),
               UPPER(TRIM(COALESCE(ATTACHMENT_TYPE,''))), UPPER(TRIM(COALESCE(TWIST,''))),
               THICKNESS, UPPER(TRIM(COALESCE(FIBER,''))), UPPER(TRIM(COALESCE(TERMINATION,''))),
               PENDANT_FROM, ATTACH_POS, CLUSTER_ID
        FROM cord
    """):
        if kmeta.get(kid, {}).get("okr", "") in DUP_EXCL_OKR:
            continue
        cb_col = cord_color.get(cid, "")
        L_val = cmap.get(cb_col, None)
        try:
            th_f = float(th) if th is not None and str(th).strip() != "" else None
            if th_f is not None and th_f <= 0:
                th_f = None
        except Exception:
            th_f = None
        try:
            ap_f = float(apos) if apos is not None and str(apos).strip() != "" else None
            if ap_f is not None and ap_f <= 0:
                ap_f = None
        except Exception:
            ap_f = None
        cords[cid] = {
            "cid": cid, "kid": kid, "lvl": lvl, "cls": cls, "att": att, "tw": tw,
            "thick": th_f, "fiber": fib, "broken": (term == "B"), "pf": pf, "apos": ap_f,
            "clid": clid if clid is not None else -1,
            "val": int(cord_val.get(cid, 0)), "color": cb_col, "L": L_val,
            "min_kpos": min(kc_pos[cid]) if cid in kc_pos else None,
        }

    con.close()
    return kmeta, cords, cord_type_dir, cord_type_ords


def build_cord_knot_scores(cords, cord_type_dir):
    """B1 + B3: calcula para cada cuerda primaria (no EXCL_CLS) su puntaje residualizado único
    tanto en fracción z_frac (para P09.1) como en dirección dominante binaria dir_dom (para P09.2/P09.3),
    plus el total de nudos S/L/E (n_tot) para estratificación n_nudos_bin."""
    # Medias por (kid, tc)
    kt_z = defaultdict(list)
    kt_d = defaultdict(list)
    c_types_z = defaultdict(list)
    c_types_d = defaultdict(list)
    c_ntot = defaultdict(int)

    for (cid, tc), (nS, nZ) in cord_type_dir.items():
        c = cords.get(cid)
        if not c or c["lvl"] != 1 or c["cls"] in EXCL_CLS:
            continue
        tot = nS + nZ
        if tot == 0:
            continue
        zf = nZ / tot
        kt_z[(c["kid"], tc)].append(zf)
        c_types_z[cid].append((tc, zf, nS, nZ))
        c_ntot[cid] += tot
        if nZ != nS:
            dm = 1.0 if nZ > nS else 0.0
            kt_d[(c["kid"], tc)].append(dm)
            c_types_d[cid].append((tc, dm))

    mean_z = {k: float(np.mean(v)) for k, v in kt_z.items()}
    mean_d = {k: float(np.mean(v)) for k, v in kt_d.items()}

    scores = {}
    for cid, items in c_types_z.items():
        kid = cords[cid]["kid"]
        r_z = float(np.mean([zf - mean_z[(kid, tc)] for tc, zf, _, _ in items]))
        d_items = c_types_d.get(cid, [])
        r_d = float(np.mean([dm - mean_d[(kid, tc)] for tc, dm in d_items])) if d_items else None
        # Dirección dominante global tras residualizar: si todos los tipos son puros, signo de r_d
        scores[cid] = {
            "r_z": r_z,
            "r_d": r_d,
            "n_bin": n_bin(c_ntot[cid]),
            "n_tot": c_ntot[cid],
            "by_tc": {tc: (zf, 1.0 if nZ > nS else (0.0 if nS > nZ else None)) for tc, zf, nS, nZ in items},
        }
    return scores


def perm_test_mh_diff(strata, rng, B):
    """Mantel-Haenszel diferencia media ponderada Delta = sum(dot(x-xbar, y)) / sum(n*p*(1-p)).
    strata: lista de (x_bin, y_float, kid, cb, pref)."""
    if not strata:
        return {"n_estratos": 0, "n_cuerdas": 0, "n_quipus": 0, "T_obs": 0.0, "E": 0.0, "p": 1.0}
    xs = [s[0] for s in strata]
    ys = [s[1] for s in strata]
    yc = [y - y.mean() for y in ys]
    denom = float(sum(len(x) * x.mean() * (1.0 - x.mean()) for x in xs))
    if denom <= 0:
        return {"n_estratos": len(strata), "n_cuerdas": int(sum(len(x) for x in xs)),
                "n_quipus": len({s[2] for s in strata}), "T_obs": 0.0, "E": 0.0, "p": 1.0}
    num_obs = float(sum(float(np.dot(x, y)) for x, y in zip(xs, yc)))
    T_obs = num_obs / denom
    Tb = np.zeros(B, dtype=np.float64)
    for x, y in zip(xs, yc):
        n = len(x)
        idx = np.argsort(rng.random((B, n)), axis=1)
        Tb += x[idx] @ y
    Tb /= denom
    p = float((np.sum(np.abs(Tb) >= abs(T_obs) - 1e-12) + 1) / (B + 1))
    return {
        "n_estratos": len(strata),
        "n_cuerdas": int(sum(len(x) for x in xs)),
        "n_quipus": len({s[2] for s in strata}),
        "T_obs": round(T_obs, 5), "E": round(float(Tb.mean()), 5),
        "sd": round(float(Tb.std()), 5), "p": round(p, 6),
    }


def perm_test_mean_spearman_strat(khipu_strata, rng, B):
    """khipu_strata: dict kid -> lista de estratos (x_arr, y_arr) dentro de los cuales se permuta x.
    En cada quipu se calcula Spearman sobre la unión de cuerdas de sus estratos informativos,
    permutando x INDEPENDIENTEMENTE dentro de cada estrato (preserva bloques de grupo y n_nudos_bin!).
    Estadístico primario (B5): MEDIA entre quipus de rho_k."""
    kids = sorted(khipu_strata.keys())
    K = len(kids)
    if K == 0:
        return {"n_quipus": 0, "n_estratos": 0, "n_cuerdas": 0, "T_obs": 0.0, "E": 0.0, "p": 1.0}

    prep = []
    rho_obs = np.zeros(K, dtype=np.float64)
    tot_st = 0
    tot_c = 0
    for ki, kid in enumerate(kids):
        sts = khipu_strata[kid]
        x_all = np.concatenate([s[0] for s in sts])
        y_all = np.concatenate([s[1] for s in sts])
        if len(x_all) < 5 or np.std(x_all) == 0 or np.std(y_all) == 0:
            prep.append(None)
            continue
        ry = rankdata(y_all).astype(np.float64)
        ry -= ry.mean()
        ny = np.linalg.norm(ry)
        if ny == 0:
            prep.append(None)
            continue
        ry /= ny
        rx_o = rankdata(x_all).astype(np.float64)
        rx_o -= rx_o.mean()
        nx = np.linalg.norm(rx_o)
        if nx == 0:
            prep.append(None)
            continue
        rx_o /= nx
        rho_obs[ki] = float(np.dot(rx_o, ry))
        # Rangos de x en el quipu entero, partidos por los mismos bloques de estrato (preserva los rangos exactos al permutar dentro de cada estrato!)
        blocks = []
        off = 0
        for sx, _ in sts:
            ln = len(sx)
            blocks.append((off, off + ln, rx_o[off:off + ln].copy()))
            off += ln
        prep.append((blocks, ry))
        tot_st += len(sts)
        tot_c += len(x_all)

    valid_idx = [i for i, pr in enumerate(prep) if pr is not None]
    K_eff = len(valid_idx)
    if K_eff == 0:
        return {"n_quipus": 0, "n_estratos": 0, "n_cuerdas": 0, "T_obs": 0.0, "E": 0.0, "p": 1.0}

    rho_v = rho_obs[valid_idx]
    T_obs = float(np.mean(rho_v))
    med_obs = float(np.median(rho_v))

    rho_b = np.zeros((B, K_eff), dtype=np.float64)
    for col_i, ki in enumerate(valid_idx):
        blocks, ry = prep[ki]
        acc = np.zeros(B, dtype=np.float64)
        for a, b, rx_blk in blocks:
            ln = b - a
            ry_blk = ry[a:b]
            if ln > 1 and np.std(rx_blk) > 0:
                idx = np.argsort(rng.random((B, ln)), axis=1)
                acc += rx_blk[idx] @ ry_blk
            else:
                acc += float(np.dot(rx_blk, ry_blk))
        rho_b[:, col_i] = acc

    mean_b = np.mean(rho_b, axis=1)
    p = float((np.sum(np.abs(mean_b) >= abs(T_obs) - 1e-12) + 1) / (B + 1))
    return {
        "n_quipus": K_eff, "n_estratos": tot_st, "n_cuerdas": tot_c,
        "T_obs": round(T_obs, 5), "mediana_obs": round(med_obs, 5),
        "E": round(float(mean_b.mean()), 5), "sd": round(float(mean_b.std()), 5),
        "p": round(p, 6), "frac_positivos": round(float((rho_v > 0).mean()), 4),
    }


def loro_stability(eval_excl_fn, groups, T_obs):
    """B7: LORO por signo y retención >= 50 % del efecto (sin penalizar por tamaño muestral)."""
    det = {}
    fragil = False
    for g in sorted(groups):
        tg, n_rem = eval_excl_fn(g)
        if n_rem == 0:
            det[g] = {"T_excl": None, "n_rem": 0, "ok": True}
            continue
        same_sign = (T_obs == 0) or ((tg > 0) == (T_obs > 0))
        ret_50 = (abs(T_obs) < 1e-9) or (abs(tg) >= 0.5 * abs(T_obs))
        ok = same_sign and ret_50
        if not ok:
            fragil = True
        det[g] = {"T_excl": round(float(tg), 5), "n_rem": int(n_rem), "mismo_signo": same_sign, "retiene_50pct": ret_50}
    return {"fragil_LORO": fragil, "detalle": det}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--humo", action="store_true", help="Permuta variables objetivo por bloques (100 % ciego a datos reales)")
    args = ap.parse_args()
    B = 400 if args.humo else 10_000
    B_sens = 200 if args.humo else 2_000
    t0 = time.time()

    kmeta, cords, cord_type_dir, cord_type_ords = load_okr_tables()
    scores = build_cord_knot_scores(cords, cord_type_dir)

    if args.humo:
        # Barajar dentro de cada grupo físico (KHIPU_ID, CLUSTER_ID) para simular nulo estructurado
        rng_h = np.random.default_rng(999999)
        by_grp = defaultdict(list)
        for cid, c in cords.items():
            by_grp[(c["kid"], c["clid"])].append(cid)
        for _, cids in by_grp.items():
            for fld in ("att", "val", "L", "thick"):
                arr = [cords[i][fld] for i in cids]
                rng_h.shuffle(arr)
                for i, v in zip(cids, arr):
                    cords[i][fld] = v

    ss = np.random.SeedSequence(SEMILLA)
    seeds = ss.spawn(8)

    # ---------------- D09.6: Mecánica (TWIST x knot.DIRECTION intra-grupo y L vs S)
    tw_strata = []
    by_kg_tw = defaultdict(list)
    for cid, sc in scores.items():
        c = cords[cid]
        if c["tw"] in ("S", "Z"):
            by_kg_tw[(c["kid"], c["clid"])].append((1.0 if c["tw"] == "Z" else 0.0, sc["r_z"], c["kid"], kmeta[c["kid"]]["cb"], kmeta[c["kid"]]["pref"]))
    for _, items in sorted(by_kg_tw.items()):
        if len(items) < 4:
            continue
        xa = np.array([x[0] for x in items], dtype=np.float64)
        ya = np.array([x[1] for x in items], dtype=np.float64)
        if xa.sum() >= 2 and (len(xa) - xa.sum()) >= 2 and np.std(ya) > 0:
            tw_strata.append((xa, ya, items[0][2], items[0][3], items[0][4]))
    d96_tw = perm_test_mh_diff(tw_strata, np.random.default_rng(seeds[5]), B_sens)

    ls_diffs = []
    by_k_tc = defaultdict(list)
    for cid, sc in scores.items():
        for tc, (zf, _) in sc["by_tc"].items():
            by_k_tc[(cords[cid]["kid"], tc)].append(zf)
    for kid in kmeta:
        sv = by_k_tc.get((kid, "S"), [])
        lv = by_k_tc.get((kid, "L"), [])
        if len(sv) >= 3 and len(lv) >= 3:
            ls_diffs.append(float(np.mean(sv) - np.mean(lv)))
    r2_twist_coprim = (d96_tw["p"] < 0.001 and abs(d96_tw["T_obs"]) >= 0.10)

    # ---------------- P09.1: knot.DIRECTION (r_z) x ATTACHMENT_TYPE (R/V) intra-grupo
    by_kg_1 = defaultdict(list)
    by_kg_1_tw = defaultdict(list)
    by_k_1_free = defaultdict(list)
    by_tc_1 = defaultdict(lambda: defaultdict(list))
    for cid, sc in scores.items():
        c = cords[cid]
        if c["att"] not in ("R", "V"):
            continue
        xb = 1.0 if c["att"] == "R" else 0.0
        rec = (xb, sc["r_z"], c["kid"], kmeta[c["kid"]]["cb"], kmeta[c["kid"]]["pref"])
        by_kg_1[(c["kid"], c["clid"])].append(rec)
        by_k_1_free[c["kid"]].append(rec)
        if c["tw"] in ("S", "Z"):
            by_kg_1_tw[(c["kid"], c["clid"], c["tw"])].append(rec)
        for tc, (zf, _) in sc["by_tc"].items():
            by_tc_1[tc][(c["kid"], c["clid"])].append((xb, zf, c["kid"], kmeta[c["kid"]]["cb"], kmeta[c["kid"]]["pref"]))

    def to_mh_strata(dct):
        out = []
        for _, items in sorted(dct.items()):
            if len(items) < 4:
                continue
            xa = np.array([x[0] for x in items], dtype=np.float64)
            ya = np.array([x[1] for x in items], dtype=np.float64)
            if xa.sum() >= 2 and (len(xa) - xa.sum()) >= 2 and np.std(ya) > 0:
                out.append((xa, ya, items[0][2], items[0][3], items[0][4]))
        return out

    st1 = to_mh_strata(by_kg_1)
    st1_tw = to_mh_strata(by_kg_1_tw)
    st1_free = to_mh_strata(by_k_1_free)
    p91 = perm_test_mh_diff(st1, np.random.default_rng(seeds[0]), B)
    p91["control_TWIST"] = perm_test_mh_diff(st1_tw, np.random.default_rng(seeds[0].spawn(1)[0]), B_sens)
    p91["sens_libre_intra_quipu"] = perm_test_mh_diff(st1_free, np.random.default_rng(seeds[0].spawn(1)[0]), B_sens)
    p91["por_tipo_nudo"] = {
        tc: perm_test_mh_diff(to_mh_strata(d), np.random.default_rng(seeds[0].spawn(1)[0]), B_sens)
        for tc, d in sorted(by_tc_1.items())
    }
    p91["R2_twist_coprimario_activado"] = r2_twist_coprim
    p91["LORO_cb"] = loro_stability(
        lambda cb: (perm_test_mh_diff([s for s in st1 if s[3] != cb], np.random.default_rng(1), 1)["T_obs"], sum(1 for s in st1 if s[3] != cb)),
        {s[3] for s in st1}, p91["T_obs"]
    )
    p91["LORO_pref"] = loro_stability(
        lambda pr: (perm_test_mh_diff([s for s in st1 if s[4] != pr], np.random.default_rng(1), 1)["T_obs"], sum(1 for s in st1 if s[4] != pr)),
        {s[4] for s in st1}, p91["T_obs"]
    )

    # ---------------- P09.2: knot.DIRECTION (r_d) x log(1+v) dentro de (quipu, grupo, n_nudos_bin) excl. rotas
    def build_khipu_strata_p23(mode, excl_broken=True, ctrl_twist=False):
        buckets = defaultdict(list)
        for cid, sc in scores.items():
            c = cords[cid]
            if sc["r_d"] is None:
                continue
            if excl_broken and c["broken"]:
                continue
            if mode == "val":
                if c["val"] <= 0:
                    continue
                y = math.log1p(c["val"])
            elif mode == "paridad":
                if c["val"] <= 0:
                    continue
                y = float(c["val"] % 2)
            elif mode == "L":
                if c["L"] is None:
                    continue
                y = float(c["L"])
            elif mode == "L_noW":
                if c["L"] is None or c["color"] == "W":
                    continue
                y = float(c["L"])
            elif mode == "W_bin":
                if not c["color"]:
                    continue
                y = 1.0 if c["color"] == "W" else 0.0
            else:
                continue
            if ctrl_twist:
                if c["tw"] not in ("S", "Z"):
                    continue
                key = (c["kid"], c["clid"], sc["n_bin"], c["tw"])
            else:
                key = (c["kid"], c["clid"], sc["n_bin"])
            buckets[key].append((sc["r_d"], y))
        by_k = defaultdict(list)
        for key, items in sorted(buckets.items()):
            if len(items) < 2:
                continue
            xa = np.array([x[0] for x in items], dtype=np.float64)
            ya = np.array([x[1] for x in items], dtype=np.float64)
            if np.std(xa) > 0:
                by_k[key[0]].append((xa, ya))
        # B3: exigir >= 5 cuerdas en estratos informativos y minoría >= 2 en x dentro del quipu
        clean = {}
        for kid, sts in by_k.items():
            xa = np.concatenate([s[0] for s in sts])
            ya = np.concatenate([s[1] for s in sts])
            if len(xa) < 5 or np.std(ya) == 0:
                continue
            # Minoría >= 2: al menos 2 cuerdas por encima y 2 por debajo de la media de xa
            n_hi = int((xa > xa.mean() + 1e-12).sum())
            n_lo = int((xa < xa.mean() - 1e-12).sum())
            if min(n_hi, n_lo) >= 2:
                clean[kid] = sts
        return clean

    ks2 = build_khipu_strata_p23("val", excl_broken=True)
    p92 = perm_test_mean_spearman_strat(ks2, np.random.default_rng(seeds[1]), B)
    p92["sens_con_rotas"] = perm_test_mean_spearman_strat(build_khipu_strata_p23("val", excl_broken=False), np.random.default_rng(seeds[1].spawn(1)[0]), B_sens)
    p92["sens_paridad"] = perm_test_mean_spearman_strat(build_khipu_strata_p23("paridad", excl_broken=True), np.random.default_rng(seeds[1].spawn(1)[0]), B_sens)
    p92["sens_control_TWIST"] = perm_test_mean_spearman_strat(build_khipu_strata_p23("val", excl_broken=True, ctrl_twist=True), np.random.default_rng(seeds[1].spawn(1)[0]), B_sens)
    p92["LORO_cb"] = loro_stability(
        lambda cb: (perm_test_mean_spearman_strat({k: v for k, v in ks2.items() if kmeta[k]["cb"] != cb}, np.random.default_rng(1), 1)["T_obs"], sum(1 for k in ks2 if kmeta[k]["cb"] != cb)),
        {kmeta[k]["cb"] for k in ks2}, p92["T_obs"]
    )

    # ---------------- P09.3: knot.DIRECTION (r_d) x CIE L* dentro de (quipu, grupo, n_nudos_bin)
    ks3 = build_khipu_strata_p23("L", excl_broken=False)
    p93 = perm_test_mean_spearman_strat(ks3, np.random.default_rng(seeds[2]), B)
    p93["sens_sin_blanco_W"] = perm_test_mean_spearman_strat(build_khipu_strata_p23("L_noW", excl_broken=False), np.random.default_rng(seeds[2].spawn(1)[0]), B_sens)
    p93["sens_binario_W"] = perm_test_mean_spearman_strat(build_khipu_strata_p23("W_bin", excl_broken=False), np.random.default_rng(seeds[2].spawn(1)[0]), B_sens)
    p93["sens_control_TWIST"] = perm_test_mean_spearman_strat(build_khipu_strata_p23("L", excl_broken=False, ctrl_twist=True), np.random.default_rng(seeds[2].spawn(1)[0]), B_sens)
    p93["LORO_cb"] = loro_stability(
        lambda cb: (perm_test_mean_spearman_strat({k: v for k, v in ks3.items() if kmeta[k]["cb"] != cb}, np.random.default_rng(1), 1)["T_obs"], sum(1 for k in ks3 if kmeta[k]["cb"] != cb)),
        {kmeta[k]["cb"] for k in ks3}, p93["T_obs"]
    )

    # ---------------- P09.4: ATTACH_POS de subsidiarias estratificado por (quipu, floor(log10 v_padre)) (B4 + B6)
    def build_p94(mode="val", strat="dig_padre", excl_broken=True):
        buckets = defaultdict(list)
        for cid, s in cords.items():
            if s["lvl"] != 2 or s["apos"] is None or s["pf"] is None:
                continue
            p = cords.get(s["pf"])
            if not p or p["lvl"] != 1 or p["min_kpos"] is None or p["val"] <= 0:
                continue
            if excl_broken and (s["broken"] or p["broken"]):
                continue
            arr = 1.0 if s["apos"] < p["min_kpos"] else 0.0
            if mode == "val":
                y = math.log1p(s["val"])
            elif mode == "zero":
                y = 1.0 if s["val"] == 0 else 0.0
            elif mode == "same_col":
                if not s["color"] or not p["color"]:
                    continue
                y = 1.0 if s["color"] == p["color"] else 0.0
            else:
                continue
            if strat == "dig_padre":
                key = (s["kid"], int(math.floor(math.log10(p["val"]))))
            elif strat == "padre":
                key = (s["kid"], s["pf"])
            else:
                key = (s["kid"], 0)
            buckets[key].append((arr, y))
        by_k = defaultdict(list)
        for key, items in sorted(buckets.items()):
            xa = np.array([x[0] for x in items], dtype=np.float64)
            ya = np.array([x[1] for x in items], dtype=np.float64)
            min_need = 1 if strat == "padre" else 2
            if xa.sum() >= min_need and (len(xa) - xa.sum()) >= min_need and np.std(ya) > 0:
                by_k[key[0]].append((xa, ya))
        return {k: sts for k, sts in by_k.items() if sum(len(s[0]) for s in sts) >= (2 if strat == "padre" else 5)}

    ks4 = build_p94("val", "dig_padre", excl_broken=True)
    p94 = perm_test_mean_spearman_strat(ks4, np.random.default_rng(seeds[3]), B)
    p94["sens_intra_padre"] = perm_test_mean_spearman_strat(build_p94("val", "padre", excl_broken=True), np.random.default_rng(seeds[3].spawn(1)[0]), B_sens)
    p94["sens_sin_estrat_digitos_confusor"] = perm_test_mean_spearman_strat(build_p94("val", "ninguno", excl_broken=True), np.random.default_rng(seeds[3].spawn(1)[0]), B_sens)
    p94["sens_cero_en_sub"] = perm_test_mean_spearman_strat(build_p94("zero", "dig_padre", excl_broken=True), np.random.default_rng(seeds[3].spawn(1)[0]), B_sens)
    p94["sens_mismo_color"] = perm_test_mean_spearman_strat(build_p94("same_col", "dig_padre", excl_broken=True), np.random.default_rng(seeds[3].spawn(1)[0]), B_sens)
    p94["sens_con_rotas"] = perm_test_mean_spearman_strat(build_p94("val", "dig_padre", excl_broken=False), np.random.default_rng(seeds[3].spawn(1)[0]), B_sens)
    p94["LORO_cb"] = loro_stability(
        lambda cb: (perm_test_mean_spearman_strat({k: v for k, v in ks4.items() if kmeta[k]["cb"] != cb}, np.random.default_rng(1), 1)["T_obs"], sum(1 for k in ks4 if kmeta[k]["cb"] != cb)),
        {kmeta[k]["cb"] for k in ks4}, p94["T_obs"]
    )

    # ---------------- P09.5: THICKNESS x log(1+v) intra-grupo excl. rotas (B2 + B6)
    def build_p95(excl_broken=True, only_pos=False, strat="grupo"):
        by_k_tot = defaultdict(list)
        for cid, c in cords.items():
            if c["lvl"] != 1 or c["cls"] in EXCL_CLS or c["thick"] is None:
                continue
            if excl_broken and c["broken"]:
                continue
            if only_pos and c["val"] <= 0:
                continue
            by_k_tot[c["kid"]].append(c)
        out = {}
        n_single_thick = 0
        for kid, clist in sorted(by_k_tot.items()):
            if len(clist) < 10:
                continue
            if len({c["thick"] for c in clist}) < 2:
                n_single_thick += 1
                continue
            buckets = defaultdict(list)
            for c in clist:
                if strat == "grupo":
                    bk = c["clid"]
                elif strat == "color":
                    if not c["color"]:
                        continue
                    bk = c["color"]
                else:
                    bk = 0
                buckets[bk].append((c["thick"], math.log1p(c["val"])))
            min_sz = 4 if strat == "color" else 2
            sts = []
            for bk, items in sorted(buckets.items()):
                if len(items) < min_sz:
                    continue
                xa = np.array([x[0] for x in items], dtype=np.float64)
                ya = np.array([x[1] for x in items], dtype=np.float64)
                if np.std(xa) > 0:
                    sts.append((xa, ya))
            if sts and sum(len(s[0]) for s in sts) >= 5:
                out[kid] = sts
        return out, n_single_thick

    ks5, n_st5 = build_p95(excl_broken=True, only_pos=False, strat="grupo")
    p95 = perm_test_mean_spearman_strat(ks5, np.random.default_rng(seeds[4]), B)
    p95["quipus_un_solo_grosor_excluidos"] = n_st5
    p95["sens_libre_intra_quipu"] = perm_test_mean_spearman_strat(build_p95(True, False, "ninguno")[0], np.random.default_rng(seeds[4].spawn(1)[0]), B_sens)
    p95["sens_solo_positivos"] = perm_test_mean_spearman_strat(build_p95(True, True, "grupo")[0], np.random.default_rng(seeds[4].spawn(1)[0]), B_sens)
    p95["sens_control_color"] = perm_test_mean_spearman_strat(build_p95(True, False, "color")[0], np.random.default_rng(seeds[4].spawn(1)[0]), B_sens)
    p95["sens_con_rotas"] = perm_test_mean_spearman_strat(build_p95(False, False, "grupo")[0], np.random.default_rng(seeds[4].spawn(1)[0]), B_sens)
    p95["LORO_cb"] = loro_stability(
        lambda cb: (perm_test_mean_spearman_strat({k: v for k, v in ks5.items() if kmeta[k]["cb"] != cb}, np.random.default_rng(1), 1)["T_obs"], sum(1 for k in ks5 if kmeta[k]["cb"] != cb)),
        {kmeta[k]["cb"] for k in ks5}, p95["T_obs"]
    )
    p95["LORO_pref"] = loro_stability(
        lambda pr: (perm_test_mean_spearman_strat({k: v for k, v in ks5.items() if kmeta[k]["pref"] != pr}, np.random.default_rng(1), 1)["T_obs"], sum(1 for k in ks5 if kmeta[k]["pref"] != pr)),
        {kmeta[k]["pref"] for k in ks5}, p95["T_obs"]
    )

    # ---------------- D09.7: Cambios intra-cuerda del mismo TYPE_CODE (B8)
    sw_by_tc = Counter()
    sw_by_cb = Counter()
    sw_ords = Counter()
    for (cid, tc), items in cord_type_ords.items():
        if cid not in cords:
            continue
        dirs = {d for _, d in items}
        if len(dirs) == 2:
            sw_by_tc[tc] += 1
            sw_by_cb[kmeta[cords[cid]["kid"]]["cb"]] += 1
            ords = sorted({o for o, _ in items if o is not None})
            sw_ords["mismo_ordinal" if len(ords) <= 1 else "distinto_ordinal"] += 1
    d97 = {"por_tipo": dict(sw_by_tc), "por_created_by": dict(sw_by_cb.most_common()), "ubicacion": dict(sw_ords)}

    # ---------------- D09.8: 4 quipus fibra mixta
    d98 = {}
    for cid, c in cords.items():
        if c["lvl"] != 1:
            continue
        okr = kmeta[c["kid"]]["okr"]
        if okr in ("KH0240", "KH0249", "KH0281", "KH0468"):
            grp = "algodon" if c["fiber"] in ("CN", "CC") else ("camelido" if c["fiber"] in ("W", "CL", "H", "V", "AH") else "otro")
            d98.setdefault(okr, defaultdict(list))[grp].append(c["val"])
    d98_sum = {
        kh: {g: {"n": len(vs), "mediana": float(np.median(vs)), "media": round(float(np.mean(vs)), 2), "pct_pos": round(float(np.mean([v > 0 for v in vs])), 3)}
             for g, vs in gs.items()}
        for kh, gs in sorted(d98.items())
    }

    # ---------------- Holm y veredicto
    pvals = {"P09.1": p91["p"], "P09.2": p92["p"], "P09.3": p93["p"], "P09.4": p94["p"], "P09.5": p95["p"]}
    ph = holm_stepdown(pvals)
    tests_map = {"P09.1": p91, "P09.2": p92, "P09.3": p93, "P09.4": p94, "P09.5": p95}
    etiquetas = {}
    any_solid = any_frag = False
    for tid, obj in tests_map.items():
        if ph[tid] >= 0.05:
            etiquetas[tid] = "NEGATIVO"
            continue
        suf = []
        if abs(obj["T_obs"]) < 0.05:
            suf.append("_EFECTO_TRIVIAL")
        if obj["LORO_cb"]["fragil_LORO"]:
            suf.append("_FRAGIL_LORO")
        if suf:
            etiquetas[tid] = "CONFIRMADO" + "".join(suf)
            any_frag = True
        else:
            etiquetas[tid] = "CONFIRMADO"
            any_solid = True

    veredicto = (
        "MICROCODIFICACION_FISICA_CONFIRMADA" if any_solid
        else ("SENAL_FRAGIL_O_TRIVIAL" if any_frag
              else "SIN_EVIDENCIA_MICROCODIFICACION_ADICIONAL")
    )

    out = {
        "preregistro": "P09 v1.1",
        "modo": "HUMO_BARAJADO" if args.humo else "CONFIRMATORIO",
        "semilla": SEMILLA, "B": B,
        "insumos_sha256": {"khipu.db": sha256(OKR_DB)},
        "holm": [{"test": k, "T_obs": tests_map[k]["T_obs"], "p": round(pvals[k], 6), "p_holm": round(ph[k], 6), "rechaza": ph[k] < 0.05, "etiqueta": etiquetas[k]} for k in sorted(pvals)],
        "veredicto_global": veredicto,
        "P09.1": p91, "P09.2": p92, "P09.3": p93, "P09.4": p94, "P09.5": p95,
        "D09.6_mecanica": {
            "TWIST_x_knot_DIR": d96_tw,
            "dif_frac_Z_S_menos_L": {
                "n_quipus": len(ls_diffs),
                "mediana": round(float(np.median(ls_diffs)), 4) if ls_diffs else None,
                "media": round(float(np.mean(ls_diffs)), 4) if ls_diffs else None,
                "frac_S_mas_Z_que_L": round(float(np.mean([d > 0 for d in ls_diffs])), 4) if ls_diffs else None,
            },
        },
        "D09.7_cambios_mismo_tipo": d97,
        "D09.8_fibra_mixta": d98_sum,
        "tiempo_s": round(time.time() - t0, 1),
    }

    if args.humo:
        print(f"=== HUMO P09 v1.1 OK ({out['tiempo_s']} s) ===")
        for h in out["holm"]:
            print(" ", h)
        print("  K:", [tests_map[k]["n_quipus"] for k in sorted(tests_map)])
    else:
        dest = AQUI / "resultados_P09.json"
        dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"=== P09 v1.1 CONFIRMATORIO ({out['tiempo_s']} s) -> {veredicto} ===")
        for h in out["holm"]:
            print(" ", h)


if __name__ == "__main__":
    main()
