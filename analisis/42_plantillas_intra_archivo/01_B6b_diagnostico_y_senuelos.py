#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_B6b_diagnostico_y_senuelos.py — P07b v1.1 (sellado 3452fd58…fcc8e), etapas `B6b-D` (§6.1) y `B6b` (§6.2).

B6b-D: reejecuta literalmente el B6 de P07 (semilla 20261202, 20 corpus 60 UR x 60 AS, bandas de 4, L = 2e5)
       con las funciones de 40_copias_plantilla/01_ejecutar_P07_copias_plantilla.py y vuelca cada FP con su
       diagnóstico y causa {a, b, c, d} -> B6b_diagnostico_P07.csv.
B6b:   banco único de señuelos UR x AS (Cohorte A con biyección estricta de colores por rango + códigos X;
       Cohorte B sin archivo/museo/procedencia/región compartidos); cada par se evalúa una sola vez con el
       pipeline de F2 (ESCALON_2: n_std = 200; B0 = 50 -> B1 = 2,000 -> BC orientado a la decisión, L = 2e6;
       p_NMI si p_B es relevante) + p_Gumbel descriptivo sobre N2. Remuestreo de 40 corpus ARCHIVO y 100 LOTE,
       criterios §6.2.4 -> B6b.json, B6b_falsos_positivos.csv, trazas/01_B6b.log.

No lee ni evalúa pares reales de E2. No modifica el preregistro ni 00_definir_archivos.py (solo importa
funciones de normalización; su hash se verifica antes).
"""
import importlib.util
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _motor_P07b as M  # noqa: E402

DIR = M.DIR
ROOT = M.ROOT
TRAZAS = M.TRAZAS
TRAZAS.mkdir(exist_ok=True)

SEED_B6 = 20261202          # B6 de P07 (B6b-D)
SEED_RESAMPLE = 20261203    # remuestreo de corpus del banco
N_STD_E = 200               # ESCALON_2 congelado (benchmark_E1.json)
ALPHA = 0.05
M_A, M_B = 1891, 2237
M_A_LOTE, M_B_LOTE = 233, 117
M_LOTE = M_A_LOTE + M_B_LOTE
M_F2 = M_A + M_B
W_LOTE = 5.0
W_PROC = (M_F2 - W_LOTE * M_LOTE) / (M_F2 - M_LOTE)
THR_R1_MIN = 2.541e-6                   # rango 1 más estricto (PROC, alfa 0.0167): parada «rechazable»
THR_BH_MAX = 10 * ALPHA / M_LOTE        # 1.43e-3: BH vigente más liberal posible con <= 10 rechazos (LOTE)
TAIL_T = [6.056e-5, 7.624e-6, 2.541e-6]
MAX_BANK = 35_000
BANK_SAMPLE = 30_000


# ---------------------------------------------------------------------------------------------- traza
class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        print(msg, flush=True)
        self.f.write(msg + "\n")
        self.f.flush()


log = Tee(TRAZAS / "01_B6b.log")


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def s_(x):
    return str(x).strip() if pd.notna(x) else ""


def low_complexity(codes_a, codes_b):
    """(c): <= 3 colores efectivos (2^H) o racha máxima >= 50 % del tramo en alguno de los dos lados."""
    out = []
    for c in (codes_a, codes_b):
        c = list(c)
        n = len(c)
        if n == 0:
            out.append((0.0, 0.0))
            continue
        cnt = np.array(list(Counter(c).values()), dtype=float) / n
        H = float(-(cnt * np.log2(cnt)).sum())
        mr, r = 1, 1
        for i in range(1, n):
            r = r + 1 if c[i] == c[i - 1] else 1
            mr = max(mr, r)
        out.append((2 ** H, mr / n))
    neff = min(o[0] for o in out)
    run = max(o[1] for o in out)
    return (neff <= 3.0 or run >= 0.5), neff, run


# ============================================================================================== B6b-D
def b6_diagnostico(p7, e0):
    t0 = time.time()
    log("\n=== B6b-D (§6.1): reejecución literal del B6 de P07 ===")
    MAE = ROOT / "analisis/36_corpus_maestro"
    mq = pd.read_csv(MAE / "maestro_quipus.csv", low_memory=False)
    mc = pd.read_csv(MAE / "maestro_cuerdas.csv", low_memory=False)
    mq["reg"] = mq.apply(p7.reg_series, axis=1)
    kh_meta = mq.set_index("kh_id").to_dict("index")
    # --- copia literal de P07 main(): pares conocidos
    kfg_to_kh = {}
    for _, r in mq.iterrows():
        for col in ["kh_id", "kfg_id", "ur_id", "as_id"]:
            v = str(r[col]) if pd.notna(r[col]) else ""
            if v:
                kfg_to_kh[v] = r["kh_id"]
    known_pairs = set()
    p04 = pd.read_csv(ROOT / "analisis/04_concordancias/resultados/pares_significativos.csv")
    for _, r in p04.iterrows():
        a = kfg_to_kh.get(str(r["kh_A"]), kfg_to_kh.get(str(r["A"]), str(r["A"])))
        b = kfg_to_kh.get(str(r["kh_B"]), kfg_to_kh.get(str(r["B"]), str(r["B"])))
        known_pairs.add(tuple(sorted((a, b))))
    issue2 = json.loads((ROOT / "analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json")
                        .read_text(encoding="utf-8"))
    for row in issue2:
        a = kfg_to_kh.get(row[1], kfg_to_kh.get(row[3], row[1]))
        b = kfg_to_kh.get(row[2], kfg_to_kh.get(row[4], row[2]))
        known_pairs.add(tuple(sorted((a, b))))
    # --- copia literal de P07 main(): Cohorte A
    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["col_clean"] = p0["color"].where(
        p0["color"].notna() & (p0["color"].astype(str).str.strip() != "") & (p0["color"].astype(str).str.lower() != "nan"))
    p0["base_clean"] = p0["color_base"].where(
        p0["color_base"].notna() & (p0["color_base"].astype(str).str.strip() != "")
        & (p0["color_base"].astype(str).str.lower() != "nan"))
    all_cols = sorted(p0["col_clean"].dropna().unique())
    all_bases = sorted(p0["base_clean"].dropna().unique())
    col2id = {c: i for i, c in enumerate(all_cols)}
    base2id = {b: i for i, b in enumerate(all_bases)}
    n_col, n_base = len(all_cols), len(all_bases)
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
        rs = [0] + [i for i in range(1, len(ca)) if ca[i] != ca[i - 1]] + [len(ca)]
        gvals = d["grupo"].fillna(-999999).values
        gs = [0] + [i for i in range(1, len(ca)) if gvals[i] != gvals[i - 1]] + [len(ca)]
        n_grp = len(gs) - 1
        khipus_A.append(dict(kh_id=kh, kfg_id=meta.get("kfg_id", kh), reg=reg, ca=ca, ba=ba,
                             run_starts=np.array(rs, dtype=np.int64), grp_starts=np.array(gs, dtype=np.int64),
                             use_grp_n2=1 if n_grp >= 8 else 0))
    log(f"[B6b-D] Cohorte A de P07: {len(khipus_A)} quipus; pares conocidos {len(known_pairs)}")
    # --- copia literal del bloque B6 de P07 (con volcado de FP)
    ur_idxs = [i for i, k in enumerate(khipus_A) if k["reg"] == "UR"]
    as_idxs = [i for i, k in enumerate(khipus_A) if k["reg"] == "AS"]
    ur_col_freq = Counter(int(c) for i in ur_idxs for c in khipus_A[i]["ca"])
    as_col_freq = Counter(int(c) for i in as_idxs for c in khipus_A[i]["ca"])
    ur_sorted = [c for c, _ in ur_col_freq.most_common()]
    as_sorted = [c for c, _ in as_col_freq.most_common()]
    col_to_base_map = np.zeros(n_col, dtype=np.int64)
    for k in khipus_A:
        for c, b in zip(k["ca"], k["ba"]):
            col_to_base_map[c] = b
    log(f"[B6b-D] colores UR = {len(ur_sorted)}, colores AS = {len(as_sorted)} -> mapeo P07 "
        f"{'NO biyectivo (rank % len(UR))' if len(as_sorted) > len(ur_sorted) else 'inyectivo'}")
    rng_dec = np.random.default_rng(SEED_B6 + 101)
    GAP = p7.GAP
    fp_counts, rows = [], []
    for rep in range(20):
        ur_pool = ur_sorted.copy()
        for start in range(0, len(ur_pool), 4):
            sub = ur_pool[start:start + 4]
            rng_dec.shuffle(sub)
            ur_pool[start:start + 4] = sub
        bij = np.arange(n_col, dtype=np.int64)
        for rank, c_as in enumerate(as_sorted):
            bij[c_as] = ur_pool[rank % len(ur_pool)]
        preimg = Counter(int(bij[c]) for c in as_sorted)
        u_sel = rng_dec.choice(ur_idxs, size=60, replace=False)
        a_sel = rng_dec.choice(as_idxs, size=60, replace=False)
        dec_items = []
        for idx in u_sel:
            k = khipus_A[idx]
            dec_items.append((k["kh_id"], k["ca"], k["ba"], k["run_starts"], k["grp_starts"], k["use_grp_n2"], k["ca"]))
        for idx in a_sel:
            k = khipus_A[idx]
            ca_m = bij[k["ca"]]
            ba_m = col_to_base_map[ca_m]
            dec_items.append((k["kh_id"], ca_m, ba_m, k["run_starts"], k["grp_starts"], k["use_grp_n2"], k["ca"]))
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
                dsd.append((SEED_B6 + rep * 100000 + i * 1000 + j) & 0xFFFFFFFF)
        dpi = np.array(dpi, dtype=np.int64); dpj = np.array(dpj, dtype=np.int64); dsd = np.array(dsd, dtype=np.uint32)
        d_obs, d_pass, d_naln, _, dp1, dp2, dp3 = p7.screen_cohort_A(
            Cd, Bd, off_d, Rd, ro_d, Gd, go_d, Ud, dpi, dpj, dsd, n_col, n_base, GAP, p7.B0)
        dpmax = np.maximum(np.maximum(dp1, dp2), dp3)
        dcand = np.where((d_pass == 1) & (dpmax <= 0.06))[0]
        if len(dcand) > 0:
            drp1, drp2, drp3, _, _, _ = p7.refine_b1_cohort_A(
                Cd, Bd, off_d, Rd, ro_d, Gd, go_d, Ud, dpi[dcand], dpj[dcand], d_obs[dcand], dsd[dcand],
                n_col, n_base, GAP, p7.B1)
            dp1[dcand] = drp1; dp2[dcand] = drp2; dp3[dcand] = drp3
        dpmax = np.maximum(np.maximum(dp1, dp2), dp3)
        dbc = np.where((d_pass == 1) & (dpmax <= 0.005))[0]
        for k in dbc:
            ia = int(dpi[k]); ib = int(dpj[k])
            S = p7.build_score_matrix_color(dec_items[ia][1], dec_items[ia][2], dec_items[ib][1], dec_items[ib][2],
                                            n_col, n_base)
            sc = float(d_obs[k]); sd0 = int(dsd[k])
            for mode, parr in [(1, dp1), (2, dp2), (3, dp3)]:
                if parr[k] <= 0.005:
                    pv, _, _ = p7.besag_clifford_one(
                        S, sc, mode, len(dec_items[ia][1]), len(dec_items[ib][1]),
                        dec_items[ia][3], dec_items[ib][3], dec_items[ia][4], dec_items[ib][4],
                        dec_items[ia][5], dec_items[ib][5], (sd0 ^ (mode * 0x55555)) & 0xFFFFFFFF, GAP, p7.BC_H, 200_000)
                    parr[k] = pv
        dpmax = np.maximum(np.maximum(dp1, dp2), dp3)
        dq = p7.bh_adjust(dpmax)
        fp = np.where(dq < 0.05)[0]
        fp_counts.append(int(len(fp)))
        # --- volcado diagnóstico
        for k in fp:
            ia = int(dpi[k]); ib = int(dpj[k])
            iu, ias = dec_items[ia], dec_items[ib]
            S = p7.build_score_matrix_color(iu[1], iu[2], ias[1], ias[2], n_col, n_base)
            sc, rev, oi, oj = p7.sw_traceback(S, GAP)
            mu_, ma_ = kh_meta[iu[0]], kh_meta[ias[0]]
            cu = [all_cols[c] for c in iu[1][oi]]
            cm = [all_cols[c] for c in ias[1][oj]]
            co = [all_cols[c] for c in ias[6][oj]]
            mapeo = sorted({f"{all_cols[o]}->{all_cols[bij[o]]}" + ("(auto)" if bij[o] == o else "")
                            + (f"(x{preimg[int(bij[o])]})" if preimg[int(bij[o])] > 1 else "")
                            for o in set(ias[6][oj].tolist())})
            match = [t for t in range(len(oi)) if iu[1][oi[t]] == ias[1][oj[t]]]
            art = [t for t in match if bij[ias[6][oj[t]]] == ias[6][oj[t]] or preimg[int(bij[ias[6][oj[t]]])] > 1]
            mus_u, mus_a = e0.canon_museo(mu_.get("museo")), e0.canon_museo(ma_.get("museo"))
            inv_u, inv_a = e0.fold(s_(mu_.get("n_inventario"))), e0.fold(s_(ma_.get("n_inventario")))
            ur_a = s_(ma_.get("ur_id")) + "|" + s_(ma_.get("kfg_id"))
            causa_a = (s_(mu_.get("as_id")) != "" or "UR1" in ur_a
                       or (mus_u and mus_u == mus_a and mus_u not in e0.MUSEO_VACIO and inv_u and inv_u == inv_a))
            lc, neff, run = low_complexity(iu[1][oi].tolist(), ias[1][oj].tolist())
            causa = "a" if causa_a else "b" if (len(match) and len(art) / len(match) >= 0.5) else "c" if lc else "d"
            rows.append(dict(
                corpus=rep, kh_UR=iu[0], kfg_UR=mu_.get("kfg_id"), kh_AS=ias[0], kfg_AS=ma_.get("kfg_id"),
                as_id_UR=s_(mu_.get("as_id")), as_id_AS=s_(ma_.get("as_id")), ur_id_AS=s_(ma_.get("ur_id")),
                museo_UR=s_(mu_.get("museo")), museo_AS=s_(ma_.get("museo")),
                n_inventario_UR=s_(mu_.get("n_inventario")), n_inventario_AS=s_(ma_.get("n_inventario")),
                procedencia_UR=s_(mu_.get("procedencia")), procedencia_AS=s_(ma_.get("procedencia")),
                len_UR=len(iu[1]), len_AS=len(ias[1]), score=round(sc, 4), rev=int(rev), n_aln=len(oi),
                tramo_UR=f"{int(oi[0])}-{int(oi[-1])}", tramo_AS=f"{int(oj[0])}-{int(oj[-1])}",
                colores_UR=" ".join(cu), colores_AS_orig=" ".join(co), colores_AS_mapeados=" ".join(cm),
                mapeo_aplicado="; ".join(mapeo), n_coinc_exactas=len(match), n_coinc_por_auto_o_colision=len(art),
                n_eff_min=round(neff, 3), racha_max_frac=round(run, 3),
                p_N1=float(dp1[k]), p_N2=float(dp2[k]), p_N3=float(dp3[k]), p_par=float(dpmax[k]), q_BH=float(dq[k]),
                m_corpus=len(dpi), causa=causa))
        log(f"[B6b-D] corpus {rep:2d}: {len(dpi)} pares, pasan filtro {int(d_pass.sum())}, BC {len(dbc)}, FP {len(fp)}")
    ref = [0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]
    reproduce = fp_counts == ref
    df = pd.DataFrame(rows)
    df.to_csv(DIR / "B6b_diagnostico_P07.csv", index=False)
    log(f"[B6b-D] FP por corpus = {fp_counts}")
    log(f"[B6b-D] Referencia P07   = {ref} -> {'REPRODUCIDO' if reproduce else 'DISCREPANCIA'}")
    for r in rows:
        log(f"[B6b-D]   FP corpus {r['corpus']}: {r['kfg_UR']} ({r['kh_UR']}) ~ {r['kfg_AS']} ({r['kh_AS']}) | "
            f"museos '{r['museo_UR']}' / '{r['museo_AS']}' | inv '{r['n_inventario_UR']}' / '{r['n_inventario_AS']}' | "
            f"len {r['len_UR']}/{r['len_AS']} n_aln {r['n_aln']} | p = ({r['p_N1']:.3g}, {r['p_N2']:.3g}, "
            f"{r['p_N3']:.3g}) q = {r['q_BH']:.3g} | coinc {r['n_coinc_exactas']} (auto/colisión "
            f"{r['n_coinc_por_auto_o_colision']}) | n_eff {r['n_eff_min']} racha {r['racha_max_frac']} -> causa ({r['causa']})")
        log(f"[B6b-D]      UR : {r['colores_UR']}")
        log(f"[B6b-D]      AS→: {r['colores_AS_mapeados']}   (orig: {r['colores_AS_orig']})")
        log(f"[B6b-D]      mapeo: {r['mapeo_aplicado']}")
    causas = Counter(df["causa"]) if len(df) else Counter()
    log(f"[B6b-D] causas: {dict(causas)} ({time.time() - t0:.1f} s)")
    return dict(fp_por_corpus=fp_counts, referencia=ref, reproduce=reproduce, n_fp=len(rows),
                causas=dict(causas), n_colores_UR=len(ur_sorted), n_colores_AS=len(as_sorted),
                mapeo_no_biyectivo=len(as_sorted) > len(ur_sorted), segundos=round(time.time() - t0, 1))


# ============================================================================================== B6b
def build_meta(e0):
    mq = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv", low_memory=False)
    mq["reg"] = mq.apply(e0.get_reg, axis=1)
    meta = {}
    for _, r in mq.iterrows():
        ok, _, clave = e0.classify_procedencia_v11(r["procedencia"])
        reg_f = e0.fold(s_(r["region"])).replace(" peru", "").strip()
        mus = e0.canon_museo(r["museo"])
        meta[r["kh_id"]] = dict(
            kfg_id=s_(r["kfg_id"]), as_id=s_(r["as_id"]), ur_id=s_(r["ur_id"]), reg=r["reg"],
            museo=s_(r["museo"]), museo_canon="" if mus in e0.MUSEO_VACIO else mus,
            n_inventario=s_(r["n_inventario"]), inv=e0.parse_inv_e2(r["n_inventario"]),
            procedencia=s_(r["procedencia"]), proc_key=clave if ok else "",
            region=s_(r["region"]), region_key="" if reg_f in {"", "unknown", "nan"} else reg_f)
    return meta


def excl_reason(u, a, meta, arch_of, dup_pairs, known_pairs):
    mu, ma = meta[u], meta[a]
    pr = (u, a) if u < a else (a, u)
    if pr in dup_pairs:
        return "DUPLICADO_DE_CATALOGO"
    if pr in known_pairs:
        return "COPIA_CONOCIDA"
    if arch_of.get(u, set()) & arch_of.get(a, set()):
        return "ARCHIVO"
    if mu["museo_canon"] and mu["museo_canon"] == ma["museo_canon"]:
        return "MUSEO"
    if mu["inv"] is not None and mu["inv"] == ma["inv"]:
        return "INVENTARIO"
    if mu["proc_key"] and set(mu["proc_key"].split(" | ")) & set(ma["proc_key"].split(" | ")):
        return "PROCEDENCIA"
    if mu["region_key"] and mu["region_key"] == ma["region_key"]:
        return "REGION"
    return ""


def observe_A_dec(dc, u, a, n_std):
    """observe_A del motor con tarea de semilla `B6b|bank|std` y estandarización solo si pasa el filtro."""
    qa, qb = dc["A"][u], dc["A"][a]
    Sex = M.build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], dc["n_col"], dc["n_base"])
    Stol = M.build_S_tol(qa["ca"], qa["ba"], qb["ca"], qb["ba"], dc["n_col"], dc["n_base"])
    s_ex, rev_e, oi_e, oj_e = M.sw_traceback(Sex, M.GAP_EX)
    s_tol, rev_t, oi_t, oj_t = M.sw_traceback(Stol, M.GAP_TOL)
    Sex32 = np.ascontiguousarray(Sex, dtype=np.float32)
    Stol32 = np.ascontiguousarray(Stol, dtype=np.float32)
    mu_e, sd_e, mu_t, sd_t = M.std_params_A(Sex32, Stol32, qa, qb, M.pair_seed("B6b|bank|std", u, a), n_std)
    z_ex = (s_ex - mu_e) / sd_e
    z_tol = (s_tol - mu_t) / sd_t
    var, rev, oi, oj = ("ex", rev_e, oi_e, oj_e) if z_ex >= z_tol else ("tol", rev_t, oi_t, oj_t)
    ok, n_aln, ua, ub, ha, hb = M.stretch_stats(qa["ca"], qb["ca"], oi, oj, dc["n_col"])
    return dict(qa=qa, qb=qb, Sex32=Sex32, Stol32=Stol32, mu=(mu_e, sd_e, mu_t, sd_t), T_A=max(z_ex, z_tol),
                variante=var, rev=rev, oi=oi, oj=oj, filtro_ok=bool(ok), n_aln=int(n_aln))


def gumbel_p(T, t_obs):
    mu, sd = float(np.mean(T)), float(np.std(T, ddof=1))
    if sd <= 0:
        return 1.0
    beta = sd * math.sqrt(6.0) / math.pi
    z = (t_obs - (mu - 0.5772156649 * beta)) / beta
    return math.exp(-z) if z > 50 else -math.expm1(-math.exp(-z))


def eval_bank_A(dc, pairs):
    out = []
    t0 = time.time()
    for n, (u, a) in enumerate(pairs):
        qa, qb = dc["A"][u], dc["A"][a]
        if n and n % 1000 == 0:
            el = time.time() - t0
            log(f"[B6b|A] {n:,}/{len(pairs):,} pares ({el:.0f} s, ETA {el / n * (len(pairs) - n):.0f} s)")
        rec = dict(cohorte="A", kh_UR=u, kh_AS=a, len_UR=len(qa["ca"]), len_AS=len(qb["ca"]))
        obs = observe_A_dec(dc, u, a, N_STD_E)
        rec.update(T=float(obs["T_A"]), variante=obs["variante"], n_aln=obs["n_aln"], filtro=obs["filtro_ok"],
                   tramo_UR=f"{int(obs['oi'][0])}-{int(obs['oi'][-1])}" if obs["n_aln"] else "",
                   tramo_AS=f"{int(obs['oj'][0])}-{int(obs['oj'][-1])}" if obs["n_aln"] else "", rev=int(obs["rev"]))
        if not obs["filtro_ok"]:
            rec.update(p=1.0, p_N1=np.nan, p_N2=np.nan, p_N3=np.nan, etapa="FILTRO", p_gumbel=np.nan, p_N2_exacto=False)
            out.append(rec)
            continue
        seed = M.pair_seed("B6b|bank", u, a)
        rf = M.rep_fn_A(obs, seed)
        T2 = rf(M.NULL_N2, 0, N_STD_E)
        rec["p_gumbel"] = gumbel_p(T2, obs["T_A"])
        exact_ok = bool(qa["use_grp"] and qb["use_grp"] and qa["D_quipu"] * qb["D_quipu"] <= M.D_EXACTO_MAX)
        nulls = [M.NULL_N1, M.NULL_N3] if exact_ok else [M.NULL_N1, M.NULL_N2, M.NULL_N3]
        bc = M.besag_clifford_decision(rf, nulls, obs["T_A"], THR_R1_MIN, lambda: THR_BH_MAX)
        p = {k: bc["p"].get(k, np.nan) for k in (M.NULL_N1, M.NULL_N2, M.NULL_N3)}
        p_par = bc["p_par"]
        if exact_ok:
            if p_par <= 0.06:      # si no, p_par > 0.06 ya fija la decisión (p_par = max)
                p[M.NULL_N2] = M.exact_p_N2_A(obs)
                p_par = max(p_par, p[M.NULL_N2])
        rec.update(p=float(p_par), p_N1=p[M.NULL_N1], p_N2=p[M.NULL_N2], p_N3=p[M.NULL_N3], etapa=bc["etapa"],
                   p_N2_exacto=exact_ok, n_rep_max=max(bc["n_rep"].values()))
        out.append(rec)
    log(f"[B6b|A] {len(pairs):,} pares en {time.time() - t0:.0f} s")
    return out


def eval_bank_B(corp, pairs):
    out = []
    t0 = time.time()
    g32 = np.float32(M.GAP_EX)
    for n, (u, a) in enumerate(pairs):
        qa, qb = corp["B"][u], corp["B"][a]
        S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], corp["max_sz"])
        sB, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
        ok = M.group_filter_B(qa, qb, oi, oj)
        if n and n % 2000 == 0:
            el = time.time() - t0
            log(f"[B6b|B] {n:,}/{len(pairs):,} pares ({el:.0f} s, ETA {el / n * (len(pairs) - n):.0f} s)")
        rec = dict(cohorte="B", kh_UR=u, kh_AS=a, len_UR=len(qa["sz"]), len_AS=len(qb["sz"]), n_aln=len(oi),
                   filtro=bool(ok), rev=int(rev), tramo_UR=f"{int(oi[0])}-{int(oi[-1])}" if len(oi) else "",
                   tramo_AS=f"{int(oj[0])}-{int(oj[-1])}" if len(oj) else "")
        if not ok:
            rec.update(p=1.0, T=np.nan, etapa="FILTRO", p_NMI=np.nan, NMI=np.nan)
            out.append(rec)
            continue
        S32 = np.ascontiguousarray(S, np.float32)
        mu, sd = M.std_params_B(S32, M.pair_seed("B6b|bank|stdB", u, a), N_STD_E)
        T = (sB - mu) / sd
        seed = np.uint64(M.pair_seed("B6b|bankB", u, a))

        def rf(null_id, rep0, nrep, S32=S32, mu=mu, sd=sd, seed=seed):
            return M.reps_B(S32, g32, 1 if null_id == M.NULL_B1 else 2, seed, null_id, rep0, nrep, mu, sd)
        bc = M.besag_clifford_decision(rf, [M.NULL_B1, M.NULL_B2], T, THR_R1_MIN, lambda: THR_BH_MAX)
        rec.update(T=float(T), p=float(bc["p_par"]), p_B1=bc["p"][M.NULL_B1], p_B2=bc["p"][M.NULL_B2],
                   etapa=bc["etapa"], n_rep_max=max(bc["n_rep"].values()))
        if bc["p_par"] <= THR_BH_MAX:
            nmi, pn = M.nmi_B(qa, qb, oi, oj, rev, corp["n_base"], M.pair_seed("B6b|bank|nmi", u, a))
            rec.update(NMI=nmi, p_NMI=pn)
        else:
            rec.update(NMI=np.nan, p_NMI=np.nan)
        out.append(rec)
    log(f"[B6b|B] {len(pairs):,} pares en {time.time() - t0:.0f} s")
    return out


def bh_weighted(p, w, alpha):
    """Simes ponderado (p_F2) y rechazos BH ponderado (Genovese et al. 2006), m = len(p)."""
    m = len(p)
    r = p / w
    o = np.argsort(r, kind="stable")
    rs = r[o]
    k = np.arange(1, m + 1)
    simes = float(np.min(m * rs / k))
    ok = np.where(rs <= k * alpha / m)[0]
    rej = np.zeros(m, dtype=bool)
    if len(ok):
        rej[o[: ok[-1] + 1]] = True
    return simes, rej


def classify_fp(rec, dc, corp, meta, inv_map):
    mu, ma = meta[rec["kh_UR"]], meta[rec["kh_AS"]]
    a_flag = (mu["as_id"] != "" or "UR1" in (ma["ur_id"] + ma["kfg_id"])
              or (mu["museo_canon"] and mu["museo_canon"] == ma["museo_canon"])
              or (mu["inv"] is not None and mu["inv"] == ma["inv"]))
    if a_flag:
        return "a", {}
    if rec["cohorte"] == "A":
        obs = observe_A_dec(dc, rec["kh_UR"], rec["kh_AS"], 2)
        ca, cb = dc["A"][rec["kh_UR"]]["ca"][obs["oi"]], dc["A"][rec["kh_AS"]]["ca"][obs["oj"]]
        orig = dc["orig"][rec["kh_AS"]][obs["oj"]]
        match = [t for t in range(len(ca)) if ca[t] == cb[t]]
        auto = [t for t in match if orig[t] == cb[t]]
        lc, neff, run = low_complexity(ca.tolist(), cb.tolist())
        info = dict(colores_UR=" ".join(dc["id2col"][c] for c in ca),
                    colores_AS_mapeados=" ".join(dc["id2col"][c] for c in cb),
                    colores_AS_orig=" ".join(dc["id2col"][c] for c in orig),
                    mapeo_aplicado="; ".join(sorted({f"{dc['id2col'][o]}->{dc['id2col'][inv_map[o]]}" for o in set(orig.tolist())})),
                    n_coinc_exactas=len(match), n_coinc_auto=len(auto), n_eff_min=round(neff, 3), racha_max_frac=round(run, 3))
        if match and len(auto) / len(match) >= 0.5:
            return "b", info
        return ("c" if lc else "d"), info
    qa, qb = corp["B"][rec["kh_UR"]], corp["B"][rec["kh_AS"]]
    S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], corp["max_sz"])
    _, _, oi, oj = M.sw_traceback(S, M.GAP_EX)
    sa, sb = qa["sz"][oi].tolist(), qb["sz"][oj].tolist()
    lc, neff, run = low_complexity(sa, sb)
    info = dict(tamanos_UR=" ".join(map(str, sa)), tamanos_AS=" ".join(map(str, sb)),
                n_eff_min=round(neff, 3), racha_max_frac=round(run, 3))
    return ("c" if lc else "d"), info


def main():
    t0 = time.time()
    log(f"=== 01_B6b_diagnostico_y_senuelos.py — P07b v1.1 ({time.strftime('%Y-%m-%dT%H:%M:%S')}) ===")
    rep = M.verify_hashes_p07b(require_e1=False)
    log(f"[HASH] {len(rep)} SHA-256 (§0.2 + preregistro + E0) coinciden")
    bench = json.loads((DIR / "benchmark_E1.json").read_text(encoding="utf-8"))
    esc = next(e for e in bench["escalera"] if e["escalon"] == bench["escalon_congelado"])
    assert esc["n_std"] == N_STD_E, esc
    den = json.loads((DIR / "denominadores_P07b.json").read_text(encoding="utf-8"))
    log(f"[CONF] escalón {bench['escalon_congelado']} (n_std = {N_STD_E}, n_b7 = {esc['n_b7']}); "
        f"m_A = {M_A} ({M_A_LOTE} LOTE), m_B = {M_B} ({M_B_LOTE} LOTE), w_LOTE = {W_LOTE}, w_PROC = {W_PROC:.6f}; "
        f"BC: B0 = {M.B0}, B1 = {M.B1}, h = {M.BC_H}, L = {M.BC_L:,}; parada rechazable < {THR_R1_MIN:g}, "
        f"no rechazable > {THR_BH_MAX:.4g}")

    p7 = load_mod(ROOT / "analisis/40_copias_plantilla/01_ejecutar_P07_copias_plantilla.py", "p07_mod")
    e0 = load_mod(DIR / "00_definir_archivos.py", "e0_mod")

    # ---------------------------------------------------------------------------------- B6b-D
    diag = b6_diagnostico(p7, e0)

    # ---------------------------------------------------------------------------------- banco
    log("\n=== B6b (§6.2): banco único de señuelos ===")
    corp = M.load_corpus_p07b()
    meta = build_meta(e0)
    arch = pd.read_csv(DIR / "archivos_P07b.csv")
    arch_of = defaultdict(set)
    for kh, ar in zip(arch["kh_id"], arch["archivo"]):
        arch_of[kh].add(ar)
    dups = pd.read_csv(DIR / "duplicados_excluidos_P07b.csv")
    dup_pairs = {(a, b) if a < b else (b, a) for a, b in zip(dups["kh_A"], dups["kh_B"])}
    # pares de valor conocidos (04 + Issue #2), por kh_id
    kfg_to_kh = {}
    for kh, m in meta.items():
        for v in (kh, m["kfg_id"], m["ur_id"], m["as_id"]):
            if v:
                kfg_to_kh[v] = kh
    known = set()
    p04 = pd.read_csv(ROOT / "analisis/04_concordancias/resultados/pares_significativos.csv")
    for _, r in p04.iterrows():
        a = kfg_to_kh.get(str(r["kh_A"]), kfg_to_kh.get(str(r["A"]), str(r["A"])))
        b = kfg_to_kh.get(str(r["kh_B"]), kfg_to_kh.get(str(r["B"]), str(r["B"])))
        known.add((a, b) if a < b else (b, a))

    def is_ur(kh):
        m = meta[kh]
        return m["reg"] == "UR" and m["as_id"] == ""

    def is_as(kh):
        m = meta[kh]
        return m["reg"] == "AS" and not m["ur_id"].startswith("UR1") and not m["kfg_id"].startswith("UR1")

    elA = {k for k, q in corp["A"].items() if len(q["ca"]) >= 10 and q["n_colores"] >= 2}
    elB = {k for k, q in corp["B"].items() if len(q["sz"]) >= 5 and len(set(q["sz"].tolist())) >= 2}
    banks, excl_stats = {}, {}
    for coh, el in (("A", elA), ("B", elB)):
        urs = sorted(k for k in el if k in meta and is_ur(k))
        ass = sorted(k for k in el if k in meta and is_as(k))
        reasons = Counter()
        bank = []
        for u in urs:
            for a in ass:
                r = excl_reason(u, a, meta, arch_of, dup_pairs, known)
                reasons[r or "ELEGIBLE"] += 1
                if not r:
                    bank.append((u, a))
        excl_stats[coh] = dict(n_UR=len(urs), n_AS=len(ass), motivos=dict(reasons))
        log(f"[BANCO {coh}] UR {len(urs)} x AS nativos {len(ass)} = {len(urs) * len(ass):,}; exclusiones "
            f"(primer motivo): {dict(reasons)}")
        muestreo = False
        if len(bank) > MAX_BANK:
            rs = np.random.default_rng(SEED_RESAMPLE)
            bank = [bank[i] for i in sorted(rs.choice(len(bank), BANK_SAMPLE, replace=False))]
            muestreo = True
        excl_stats[coh]["muestreado"] = muestreo
        log(f"[BANCO {coh}] pares únicos a evaluar: {len(bank):,} "
            f"({'muestreo determinista de 30,000 con semilla 20261203' if muestreo else 'banco completo, sin muestreo'})")
        banks[coh] = bank

    # --- biyección estricta AS -> UR por rango de frecuencia (§6.2.1)
    urA = {u for u, _ in banks["A"]}
    asA = {a for _, a in banks["A"]}
    f_ur = Counter(int(c) for k in urA for c in corp["A"][k]["ca"])
    f_as = Counter(int(c) for k in asA for c in corp["A"][k]["ca"])
    ur_rank = [c for c, _ in sorted(f_ur.items(), key=lambda x: (-x[1], x[0]))]
    as_rank = [c for c, _ in sorted(f_as.items(), key=lambda x: (-x[1], x[0]))]
    id2col = {v: k for k, v in corp["col2id"].items()}
    c2b = {}
    for k in urA:
        for c, b in zip(corp["A"][k]["ca"], corp["A"][k]["ba"]):
            c2b[int(c)] = int(b)
    n_col, n_base = corp["n_col"], corp["n_base"]
    cmap = np.full(n_col, -1, dtype=np.int64)
    new_base = {}
    nX = 0
    for r, c in enumerate(as_rank):
        if r < len(ur_rank):
            cmap[c] = ur_rank[r]
        else:
            nX += 1
            cmap[c] = n_col + nX - 1
            id2col[n_col + nX - 1] = f"X{nX}"
            new_base[n_col + nX - 1] = n_base + nX - 1
    n_auto = int(sum(cmap[c] == c for c in as_rank))
    log(f"[MAPEO A] colores UR = {len(ur_rank)}, AS = {len(as_rank)}; biyección por rango 1-a-1; "
        f"códigos sintéticos X = {nX}; auto-asignaciones (coincidencia exacta de rango) = {n_auto}")
    dcA = {u: corp["A"][u] for u in urA}
    orig = {}
    for a in asA:
        q = dict(corp["A"][a])
        ca_m = cmap[q["ca"]]
        q["ca"] = ca_m
        q["ba"] = np.array([c2b[c] if c < n_col else new_base[c] for c in ca_m.tolist()], dtype=np.int64)
        dcA[a] = q
        orig[a] = corp["A"][a]["ca"]
    dc = dict(A=dcA, n_col=n_col + nX, n_base=n_base + nX, orig=orig, id2col=id2col)
    inv_map = {int(c): int(cmap[c]) for c in as_rank}

    # --- evaluación del banco (cada par una vez)
    tA = time.time()
    resA = eval_bank_A(dc, banks["A"])
    tA = time.time() - tA
    tB = time.time()
    resB = eval_bank_B(corp, banks["B"])
    tB = time.time() - tB
    dfA = pd.DataFrame(resA)
    dfB = pd.DataFrame(resB)
    pA = dfA["p"].values.astype(float)
    pB = dfB["p"].values.astype(float)
    nmi_ok = (dfB["p_NMI"].fillna(1.0).values < 0.05)
    log(f"[BANCO] evaluados: A {len(dfA):,} ({tA:.0f} s; filtro OK {int(dfA['filtro'].sum()):,}), "
        f"B {len(dfB):,} ({tB:.0f} s; filtro OK {int(dfB['filtro'].sum()):,})")
    for coh, d in (("A", dfA), ("B", dfB)):
        log(f"[BANCO {coh}] etapas: {dict(Counter(d['etapa']))}; min p = {d['p'].min():.3g}; "
            f"#p<=1e-3 = {int((d['p'] <= 1e-3).sum())}, #p<=1e-4 = {int((d['p'] <= 1e-4).sum())}")
    dfA.to_csv(DIR / "B6b_banco_A.csv", index=False)
    dfB.to_csv(DIR / "B6b_banco_B.csv", index=False)

    # --- Gumbel descriptivo (N2)
    g = dfA["p_gumbel"].dropna().values
    gum = dict(n_filtro_ok=int(len(g)), n_banco_A=int(len(dfA)),
               frac_lt_1e3_filtro=float(np.mean(g < 1e-3)) if len(g) else None,
               frac_lt_1e4_filtro=float(np.mean(g < 1e-4)) if len(g) else None,
               frac_lt_1e3_banco=float((g < 1e-3).sum() / len(dfA)), frac_lt_1e4_banco=float((g < 1e-4).sum() / len(dfA)),
               n_lt_1e3=int((g < 1e-3).sum()), n_lt_1e4=int((g < 1e-4).sum()))
    log(f"[GUMBEL] p_Gumbel(N2) < 1e-3: {gum['n_lt_1e3']} / {gum['n_filtro_ok']} con filtro "
        f"({gum['frac_lt_1e3_filtro']:.4g}); < 1e-4: {gum['n_lt_1e4']} ({gum['frac_lt_1e4_filtro']:.4g}) "
        f"[esperado bajo calibración: 1e-3, 1e-4]")

    # --- remuestreo de corpus
    rng = np.random.default_rng(SEED_RESAMPLE)
    nA, nB = len(dfA), len(dfB)
    fp_rows = []
    memA, memB = [], []
    X40_fp, simes_rej = [], 0
    for c in range(40):
        iA = rng.choice(nA, M_A, replace=nA < M_A)
        iB = rng.choice(nB, M_B, replace=nB < M_B)
        memA.append(iA); memB.append(iB)
        p = np.concatenate([pA[iA], pB[iB]])
        lote = np.zeros(M_F2, dtype=bool)
        lote[:M_A_LOTE] = True
        lote[M_A:M_A + M_B_LOTE] = True
        w = np.where(lote, W_LOTE, W_PROC)
        simes, rej = bh_weighted(p, w, ALPHA)
        simes_rej += simes <= ALPHA
        isB = np.arange(M_F2) >= M_A
        nmi_req = np.ones(M_F2, dtype=bool)
        nmi_req[M_A:] = nmi_ok[iB]
        fp = np.where(rej & nmi_req)[0]
        X40_fp.append(len(fp))
        for k in fp:
            src = dfA.iloc[iA[k]] if not isB[k] else dfB.iloc[iB[k - M_A]]
            fp_rows.append(dict(escala="ARCHIVO", corpus=c, nivel="LOTE" if lote[k] else "PROC", p_simes=simes, **src.to_dict()))
    X100_fp = []
    memL = []
    for c in range(100):
        iA = rng.choice(nA, M_A_LOTE, replace=False)
        iB = rng.choice(nB, M_B_LOTE, replace=False)
        memL.append((iA, iB))
        p = np.concatenate([pA[iA], pB[iB]])
        simes, rej = bh_weighted(p, np.ones(M_LOTE), ALPHA)
        nmi_req = np.concatenate([np.ones(M_A_LOTE, dtype=bool), nmi_ok[iB]])
        fp = np.where(rej & nmi_req)[0]
        X100_fp.append(len(fp))
        for k in fp:
            src = dfA.iloc[iA[k]] if k < M_A_LOTE else dfB.iloc[iB[k - M_A_LOTE]]
            fp_rows.append(dict(escala="LOTE", corpus=c, nivel="LOTE", p_simes=simes, **src.to_dict()))
    X40 = int(sum(x > 0 for x in X40_fp))
    X100 = int(sum(x > 0 for x in X100_fp))

    def shared(mems, n):
        Mx = np.zeros((len(mems), n), dtype=np.float32)
        for i, m in enumerate(mems):
            Mx[i, np.unique(m)] = 1
        O = Mx @ Mx.T
        k = len(mems)
        return float((O.sum() - np.trace(O)) / (k * (k - 1)) / Mx.sum(1).mean())
    compart = dict(ARCHIVO_A=shared(memA, nA), ARCHIVO_B=shared(memB, nB),
                   LOTE_A=shared([m[0] for m in memL], nA), LOTE_B=shared([m[1] for m in memL], nB))

    # --- causas de los FP
    for r in fp_rows:
        causa, info = classify_fp(r, dc, corp, meta, inv_map)
        r["causa"] = causa
        r.update(info)
        m_u, m_a = meta[r["kh_UR"]], meta[r["kh_AS"]]
        r.update(kfg_UR=m_u["kfg_id"], kfg_AS=m_a["kfg_id"], as_id_AS=m_a["as_id"], museo_UR=m_u["museo"],
                 museo_AS=m_a["museo"], n_inventario_UR=m_u["n_inventario"], n_inventario_AS=m_a["n_inventario"],
                 procedencia_UR=m_u["procedencia"], procedencia_AS=m_a["procedencia"],
                 region_UR=m_u["region"], region_AS=m_a["region"])
    df_fp = pd.DataFrame(fp_rows)
    df_fp.to_csv(DIR / "B6b_falsos_positivos.csv", index=False)
    causas_fp = dict(Counter(df_fp["causa"])) if len(df_fp) else {}
    fp_unicos = df_fp.drop_duplicates(["cohorte", "kh_UR", "kh_AS"]) if len(df_fp) else df_fp

    # --- criterios §6.2.4
    p_all = np.concatenate([pA, pB])
    n_all = len(p_all)
    cola = []
    cola_ok = True
    for t in TAIL_T:
        Nt = int((p_all <= t).sum())
        lam = n_all * t
        ratio = Nt / lam
        pp = float(stats.poisson.sf(Nt - 1, lam)) if Nt > 0 else 1.0
        falla = ratio > 2 and pp < 0.01
        cola_ok &= not falla
        cola.append(dict(t=t, N_t=Nt, n_t=lam, ratio=ratio, P_poisson=pp, falla=bool(falla)))
    crit = dict(X40=X40, X40_ok=X40 <= 4, X100=X100, X100_ok=X100 <= 9, cola_ok=bool(cola_ok))
    pasa = crit["X40_ok"] and crit["X100_ok"] and crit["cola_ok"]
    log(f"\n[ARCHIVO] FP por corpus (40) = {X40_fp}; Simes rechaza en {simes_rej}/40 -> X_40 = {X40} "
        f"({'OK' if crit['X40_ok'] else 'FALLA'}, umbral <= 4)")
    log(f"[LOTE] FP por corpus (100) = {X100_fp} -> X_100 = {X100} ({'OK' if crit['X100_ok'] else 'FALLA'}, umbral <= 9)")
    for c in cola:
        log(f"[COLA] t = {c['t']:.4g}: N_t = {c['N_t']}, n t = {c['n_t']:.4g}, N_t/(n t) = {c['ratio']:.3g}, "
            f"P_Poisson = {c['P_poisson']:.3g} -> {'FALLA' if c['falla'] else 'OK'}")
    log(f"[DEPENDENCIA] banco A {nA:,} / B {nB:,} pares distintos; fracción media compartida entre corpus: "
        + ", ".join(f"{k} {v:.4f}" for k, v in compart.items()))
    log(f"[FP] filas {len(df_fp)} ({len(fp_unicos)} pares únicos); causas {causas_fp}")
    for _, r in fp_unicos.iterrows():
        log(f"[FP]   {r['cohorte']} {r['kfg_UR']} ({r['kh_UR']}) ~ {r['kfg_AS']} ({r['kh_AS']}): p = {r['p']:.3g}, "
            f"etapa {r['etapa']}, n_aln {r['n_aln']}, causa ({r['causa']})")

    remed = False
    veredicto = "CALIBRADO" if pasa else None
    if not pasa:
        cs = set(causas_fp)
        if cs and cs <= {"a", "b"}:
            veredicto = "FALLA_CONSTRUCCION_SENUELO_(a/b)_REQUIERE_CORRECCION_Y_REPETICION"
        else:
            veredicto = "FALLA_(c/d)_REQUIERE_CICLO_REMEDIACION_6.2.5"
    log(f"\n[VEREDICTO B6b] {veredicto}; remediacion_aplicada = {remed}")

    res = dict(
        version="P07b v1.1", fecha=time.strftime("%Y-%m-%dT%H:%M:%S"), escalon=bench["escalon_congelado"],
        n_std=N_STD_E, B6b_D=diag,
        banco=dict(n_A=nA, n_B=nB, exclusiones=excl_stats, n_colores_UR=len(ur_rank), n_colores_AS=len(as_rank),
                   n_codigos_X=nX, n_auto_asignaciones=n_auto, segundos_A=round(tA, 1), segundos_B=round(tB, 1),
                   etapas_A=dict(Counter(dfA["etapa"])), etapas_B=dict(Counter(dfB["etapa"])),
                   umbral_parada_rechazable=THR_R1_MIN, umbral_parada_no_rechazable=THR_BH_MAX,
                   fraccion_compartida=compart,
                   exclusion_nota=("Mismo conjunto de exclusiones para A y B (unión de §6.2.1 y §6.2.2 + petición "
                                   "operativa): duplicado de catálogo, copia conocida, archivo, museo canónico, "
                                   "inventario normalizado [E2], procedencia concreta (componente compartido), región "
                                   "concreta. UR = reg UR sin as_id; AS = reg AS sin espejo UR1xxx.")),
        gumbel=gum,
        ARCHIVO=dict(n_corpus=40, fp_por_corpus=X40_fp, X40=X40, simes_rechaza=int(simes_rej)),
        LOTE=dict(n_corpus=100, fp_por_corpus=X100_fp, X100=X100),
        cola=cola, criterios=crit, causas_fp=causas_fp, n_fp_filas=len(df_fp), n_fp_unicos=len(fp_unicos),
        pasa=bool(pasa), veredicto=veredicto, remediacion_aplicada=remed,
        segundos_total=round(time.time() - t0, 1),
    )
    (DIR / "B6b.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
    log(f"=== FIN ({time.time() - t0:.1f} s) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
