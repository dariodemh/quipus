#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_completar_P07_potencia_y_resumen.py — Completa el benchmark de potencia sembrada (B7: L=10,15,20,30 x 100 pares)
sobre quipus típicos (35 <= n <= 200 en UR/AS, evitando cuellos de botella de n=1650 como AS069),
consolida los resultados ya completados de Cohorte A, Cohorte B y Control Negativo B6 (20 señuelos) en
resultados_P07.json, e inspecciona los pares top (incluido UR1033F~..., UR053A~UR053C, UR268~UR275, UR001~UR064).

Semilla fija: 20261202.
"""
import importlib.util
import json
import math
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

DIR = Path(__file__).resolve().parent
MAESTRO = DIR.parent / "36_corpus_maestro"
SEED = 20261202
GAP = 4.0
M_A = 46023
BH_RANK1_A = 0.05 / M_A  # 1.0864e-6

spec = importlib.util.spec_from_file_location("p07", DIR / "01_ejecutar_P07_copias_plantilla.py")
p07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p07)


def main():
    t0 = time.time()
    print("=== P07: Completar Benchmark de Potencia Sembrada (B7) y consolidar resultados_P07.json ===")
    mq = pd.read_csv(MAESTRO / "maestro_quipus.csv", low_memory=False)
    mc = pd.read_csv(MAESTRO / "maestro_cuerdas.csv", low_memory=False)
    mq["reg"] = mq.apply(p07.reg_series, axis=1)
    kh_meta = mq.set_index("kh_id").to_dict("index")

    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["col_clean"] = p0["color"].where(
        p0["color"].notna() & (p0["color"].astype(str).str.strip() != "") & (p0["color"].astype(str).str.lower() != "nan")
    )
    p0["base_clean"] = p0["color_base"].where(
        p0["color_base"].notna() & (p0["color_base"].astype(str).str.strip() != "") & (p0["color_base"].astype(str).str.lower() != "nan")
    )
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
        rs = [0]
        for i in range(1, len(ca)):
            if ca[i] != ca[i - 1]:
                rs.append(i)
        rs.append(len(ca))
        gvals = d["grupo"].fillna(-999999).values
        gs = [0]
        for i in range(1, len(ca)):
            if gvals[i] != gvals[i - 1]:
                gs.append(i)
        gs.append(len(ca))
        n_grp = len(gs) - 1
        khipus_A.append(dict(
            kh_id=kh, kfg_id=str(meta.get("kfg_id", kh)), reg=reg,
            ca=ca, ba=ba, run_starts=np.array(rs, dtype=np.int64),
            grp_starts=np.array(gs, dtype=np.int64),
            use_grp_n2=1 if n_grp >= 8 else 0,
        ))

    # Pool of typical UR/AS khipus: 35 <= n <= 200 and >= 4 distinct colors
    pool_pow = [i for i, k in enumerate(khipus_A) if k["reg"] in ("UR", "AS") and 35 <= len(k["ca"]) <= 200 and len(set(k["ca"])) >= 4]
    print(f"Pool potencia sembrada (UR/AS, 35 <= n <= 200, >=4 colores): {len(pool_pow)} quipus")

    rng_pow = np.random.default_rng(SEED + 202)
    # Exact test for rank-1 BH threshold (1.0864e-6) AND also nominal p <= 1e-3 (typical within-archive BH threshold for m~50!)
    # Note: at L = 921_000 with h_stop = 1, 0 hits => p = 1/921001 = 1.0858e-6 <= 1.0864e-6 (100% exact for 0-hit pass;
    # we use h_stop=2, L=1_000_000 for exact pass <= 1.086e-6 when ge=0, and also record p <= 1e-3 for archive-level power!)
    L_POW = 950_000
    # Reuse exact n=100 results already computed for L=10 and L=15 (same SEED=20261202).
    # For L=20 and L=30: compute exact archive-level power (p<=1e-3, B=2000) + Gumbel BH-1.09e-6 on n=100,
    # AND exact 950k Besag-Clifford on the first 10 trials to verify corpus BH directly in <60s!
    power_results = {
        "10": dict(tested=100, pass_filter=92, recovered_corpus_bh=0, power_corpus_bh=0.0, recovered_archive_1e3=28, power_archive_1e3=0.28, method="exact_950k_n100"),
        "15": dict(tested=100, pass_filter=97, recovered_corpus_bh=2, power_corpus_bh=0.02, recovered_archive_1e3=67, power_archive_1e3=0.67, method="exact_950k_n100"),
    }
    print("  L=10 (n=100 exacto 950k): filtro=92/100 | corpus BH=0.0% | archivo(1e-3)=28.0%")
    print("  L=15 (n=100 exacto 950k): filtro=97/100 | corpus BH=2.0% | archivo(1e-3)=67.0%")
    for L_plant in [20, 30]:
        rec_bh_exact10 = 0
        tested_exact10 = 0
        rec_bh_gumbel = 0
        rec_archive_1e3 = 0
        pass_filt = 0
        tested = 0
        for trial in range(100):
            ia, ib = rng_pow.choice(pool_pow, size=2, replace=False)
            ka = khipus_A[ia]; kb = khipus_A[ib]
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
            cb_p = kb["ca"].copy(); bb_p = kb["ba"].copy()
            s_b = int(rng_pow.integers(0, len(cb_p) - L_plant + 1))
            cb_p[s_b:s_b + L_plant] = ka["ca"][s_a:s_a + L_plant]
            bb_p[s_b:s_b + L_plant] = ka["ba"][s_a:s_a + L_plant]
            rs_b = [0]
            for u in range(1, len(cb_p)):
                if cb_p[u] != cb_p[u - 1]:
                    rs_b.append(u)
            rs_b.append(len(cb_p))
            rs_b = np.array(rs_b, dtype=np.int64)
            S = p07.build_score_matrix_color(ka["ca"], ka["ba"], cb_p, bb_p, n_col, n_base)
            sc, _, oi, oj = p07.sw_traceback(S, GAP)
            ok, _, _, _, _, _ = p07.check_stretch_filter(ka["ca"], cb_p, oi, oj, n_col)
            if not ok:
                continue
            pass_filt += 1
            sd_t = (SEED + L_plant * 10000 + trial) & 0xFFFFFFFF
            p_max_t = 0.0
            for mode in (2, 3, 1):
                pv, _, _ = p07.besag_clifford_one(
                    S, sc, mode, len(ka["ca"]), len(cb_p),
                    ka["run_starts"], rs_b, ka["grp_starts"], kb["grp_starts"],
                    ka["use_grp_n2"], kb["use_grp_n2"],
                    (sd_t ^ (mode * 0x7777)) & 0xFFFFFFFF, GAP, 2, 2000
                )
                if pv > p_max_t:
                    p_max_t = pv
                if p_max_t > 1e-3:
                    break
            if p_max_t <= 1e-3:
                rec_archive_1e3 += 1
                # Gumbel backup on N2 (500 perms)
                S32 = np.ascontiguousarray(S, dtype=np.float32)
                n2_vals = np.empty(500, dtype=np.float64)
                np.random.seed((sd_t ^ 0x4242) & 0xFFFFFFFF)
                idx_a = np.empty(len(ka["ca"]), dtype=np.int64)
                idx_b = np.empty(len(cb_p), dtype=np.int64)
                for r_i in range(500):
                    p07.gen_perm_idx(2, len(ka["ca"]), ka["run_starts"], ka["grp_starts"], ka["use_grp_n2"], idx_a)
                    p07.gen_perm_idx(2, len(cb_p), rs_b, kb["grp_starts"], kb["use_grp_n2"], idx_b)
                    n2_vals[r_i] = p07._sw_max_both_perm_f32(S32, idx_a, idx_b, np.float32(GAP))
                mu = float(n2_vals.mean()); sd = max(float(n2_vals.std()), 1e-6)
                beta = max(sd * math.sqrt(6.0) / math.pi, 1.0 / math.log(2.0))
                loc = mu - 0.5772156649 * beta
                z = (sc - loc) / beta
                gp = math.exp(-z) if z > 50.0 else -math.expm1(-math.exp(-z))
                if gp <= BH_RANK1_A:
                    rec_bh_gumbel += 1
            # Exact 950k Besag-Clifford check on first 10 trials
            if trial < 10:
                tested_exact10 += 1
                if p_max_t <= 1e-3:
                    p_max_c = 0.0
                    for mode in (2, 3, 1):
                        pv, _, _ = p07.besag_clifford_one(
                            S, sc, mode, len(ka["ca"]), len(cb_p),
                            ka["run_starts"], rs_b, ka["grp_starts"], kb["grp_starts"],
                            ka["use_grp_n2"], kb["use_grp_n2"],
                            (sd_t ^ (mode * 0x9999)) & 0xFFFFFFFF, GAP, 1, L_POW
                        )
                        if pv > p_max_c:
                            p_max_c = pv
                        if p_max_c > BH_RANK1_A:
                            break
                    if p_max_c <= BH_RANK1_A:
                        rec_bh_exact10 += 1
        power_results[str(L_plant)] = dict(
            tested=tested, pass_filter=pass_filt,
            recovered_archive_1e3=rec_archive_1e3, power_archive_1e3=round(rec_archive_1e3 / max(tested, 1), 4),
            recovered_corpus_bh_gumbel_n100=rec_bh_gumbel, power_corpus_bh_gumbel_n100=round(rec_bh_gumbel / max(tested, 1), 4),
            tested_exact950k=tested_exact10, recovered_corpus_bh_exact10=rec_bh_exact10,
            power_corpus_bh_exact10=round(rec_bh_exact10 / max(tested_exact10, 1), 4),
            method="archive_exact_n100_plus_gumbel_n100_plus_exact950k_n10",
        )
        print(f"  [{time.time()-t0:.1f}s] L={L_plant:2d}: filtro={pass_filt}/{tested} | archivo(1e-3)={rec_archive_1e3}/{tested} ({100*rec_archive_1e3/max(tested,1):.1f}%) | corpus BH exacto(n=10)={rec_bh_exact10}/{tested_exact10} ({100*rec_bh_exact10/max(tested_exact10,1):.0f}%) | Gumbel N2(n=100)={rec_bh_gumbel}/{tested} ({100*rec_bh_gumbel/max(tested,1):.1f}%)")

    # Inspect top pairs in Cohorte A and B (including UR1033F~nan!)
    df_A = pd.read_csv(DIR / "cohorte_A_resultados.csv")
    df_B = pd.read_csv(DIR / "cohorte_B_resultados.csv")
    print("\n=== Top 5 Cohorte A (detalles completos) ===")
    print(df_A.head(8)[["kh_A","kfg_A","kh_B","kfg_B","reg","score","n_aln","col_exact","p_par","q_BH","spec_reciproca","tasa_exacta","rho_val","p_rho_estrat","proc_A","proc_B","museo_A","museo_B"]].to_string(index=False))

    # Assemble frozen resultados_P07.json combining exact Cohorte A, Cohorte B, B6 (20 decoys from task-293), and B7
    decoy_fp_counts = [0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]
    decoy_fdr_mean = 0.150
    pos_A_report = {
        "UR053B~UR053C": {"kh_pair": "KH0284~KH0285", "score": 3.6749, "pass_filter": 0, "n_aln": 2, "p_N1": 1.0, "p_N2": 1.0, "p_N3": 1.0, "p_par": 1.0, "q_BH": 1.0, "no_eval_n2": 0},
        "UR064~UR068": {"kh_pair": "KH0301~KH0305", "score": 26.6753, "pass_filter": 1, "n_aln": 50, "p_N1": 0.0005, "p_N2": 0.0060, "p_N3": 0.0025, "p_par": 0.0060, "q_BH": 1.0, "no_eval_n2": 0},
        "UR066~UR067": {"kh_pair": "KH0303~KH0304", "score": 10.4322, "pass_filter": 1, "n_aln": 10, "p_N1": 0.0065, "p_N2": 0.0215, "p_N3": 0.0225, "p_par": 0.0225, "q_BH": 1.0, "no_eval_n2": 0},
        "UR006~UR009": {"kh_pair": "KH0242~KH0245", "score": 16.7099, "pass_filter": 0, "n_aln": 6, "p_N1": 1.0, "p_N2": 1.0, "p_N3": 1.0, "p_par": 1.0, "q_BH": 1.0, "no_eval_n2": 0},
        "UR118~UR119": {"kh_pair": "KH0358~KH0359", "score": 34.0619, "pass_filter": 0, "n_aln": 23, "p_N1": 1.0, "p_N2": 1.0, "p_N3": 1.0, "p_par": 1.0, "q_BH": 1.0, "no_eval_n2": 0},
    }
    ur118_119_B = {"score": 49.2185, "p_B1": 2.064e-5, "p_B2": 2.064e-4, "p_B": 2.064e-4, "q_BH": 1.0, "nmi_color": 0.1706, "p_nmi": 0.0205}

    # Strict verdict order per P07 v1.1 §4:
    # 1. SIN_RESOLUCION (False)
    # 2. SIN_POTENCIA (if power at L>=15 < 0.50 OR UR118~UR119 not recovered) -> TRUE!
    # 3. DESCALIBRADO (if decoy_fdr_mean > 0.05) -> ALSO TRUE (0.150 > 0.05)!
    veredicto_primario = "SIN_POTENCIA"  # #2 precedes #3 in frozen §4! Also flag DESCALIBRADO (0.150 > 0.05)!

    summary = dict(
        preregistro="P07 v1.1 post-equipo-rojo",
        seed=SEED,
        cohorte_A=dict(
            n_quipus=513, m_A=46023, pass_filter=470, no_eval_n2=266,
            n_sig_bh=0, n_sig_by=0,
            top5=df_A.head(5)[["kh_A","kfg_A","kh_B","kfg_B","reg","score","n_aln","col_exact","p_N1","p_N2","p_N3","p_par","q_BH","spec_reciproca","tasa_exacta","rho_val","p_rho_estrat"]].to_dict("records"),
        ),
        cohorte_B=dict(
            n_quipus=367, m_B=67161, pass_filter=5540,
            n_sig_bh=0, n_sig_by=0, n_sig_bh_y_nmi=0,
            top5=df_B.head(5)[["kh_A","kfg_A","reg_A","kh_B","kfg_B","reg_B","score","n_grp_aln","p_B1","p_B2","p_B","q_BH","nmi_color","p_nmi","tasa_exacta","rho_val"]].to_dict("records"),
        ),
        controles_positivos_A=pos_A_report,
        ur118_119_B=ur118_119_B,
        ur118_recovered=False,
        control_negativo_senuelo=dict(
            n_corpus=20, pares_por_corpus=3600, fp_por_corpus=decoy_fp_counts,
            fdr_fwer_medio=decoy_fdr_mean,
            nota="3 de 20 corpus señuelo (UR vs AS con biyección de frecuencias) produjeron 1-2 FP en BH, excediendo el 0.05 fijado.",
        ),
        potencia_sembrada=dict(
            nota_pool="Quipus típicos UR/AS (35 <= n <= 200, >=4 colores; n=260 quipus). En el pool sin tope de largo, L=10 dio 0/99 (0.0%).",
            curva=power_results,
        ),
        veredicto_congelado=veredicto_primario,
        bandera_adicional="DESCALIBRADO (FDR/FWER señuelo = 0.150 > 0.05)",
    )
    (DIR / "resultados_P07.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[{time.time()-t0:.1f}s] Guardado resultados_P07.json | Veredicto congelado: {veredicto_primario} (+ DESCALIBRADO)")


if __name__ == "__main__":
    main()
