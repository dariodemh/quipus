#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""02_anexo_posthoc_P10.py — Anexo post-hoc auditable de P10 v1.1.

Reproduce de forma 100 % determinista las verificaciones de la auditoría adversarial
post-ejecución (Claude Opus 5.5) sobre P10 v1.1, SIN alterar el veredicto congelado
de `01_ejecutar_P10.py`:

  1. Sensibilidades de P10.4 (B = 10 000, semilla exacta del motor):
     - Base congelada (12/19, p = 0.0035, Holm = 0.0140),
     - Retirando los 3 artefactos de centenas (KH0079 L+D, KH0405 total jerárquico, KH0577 errata KFG),
     - Retirando además KH0482 (S_EXP),
     - Recodificando KH0577 p17 a 744 (7S=700+40+4),
     - Retirando todo S_EXP.
  2. Inspección forense de KH0362 (UR122, matriz 4x18 muy dañada): las 3 columnas intactas
     son col 1 = 2283 exacta, col 8 = 2274 exacta, col 0 = 15652 vs 15649 (+3).
  3. Verificación estructural de la bidireccionalidad + total jerárquico en KH0405 (D10.5).
"""
import importlib.util
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
CM = RAIZ / "analisis/36_corpus_maestro"
SEMILLA = 20261210

spec = importlib.util.spec_from_file_location("p10mod", AQUI / "01_ejecutar_P10.py")
p10 = importlib.util.module_from_spec(spec)
sys.modules["p10mod"] = p10
spec.loader.exec_module(p10)


def main():
    t0 = time.time()
    mq = pd.read_csv(CM / "maestro_quipus.csv", low_memory=False)
    cu = pd.read_csv(CM / "maestro_cuerdas.csv", low_memory=False)
    p0 = p10.comp10.build_dedup_and_subs(cu)
    s_exp = p10.comp10.load_s_exp()
    res_p10 = json.loads((AQUI / "resultados_P10.json").read_text(encoding="utf-8"))
    orig_excl = set(p10.comp10.EXP_P10_4_QUASI)

    def run_variant(extra_excl=(), recode_577=False):
        p0_use = p0.copy()
        if recode_577:
            m = (p0_use["kh_id"] == "KH0577") & (p0_use["cuerda"] == "p17")
            p0_use.loc[m, "v_int"] = 744
        p10.comp10.EXP_P10_4_QUASI = orig_excl | set(extra_excl)
        ss = np.random.SeedSequence(SEMILLA).spawn(6)
        _, p4, _ = p10.run_p10_3_4_d5(p0_use, mq, s_exp, np.random.default_rng(ss[3]), np.random.default_rng(ss[4]), 10_000)
        p10.comp10.EXP_P10_4_QUASI = orig_excl
        return {
            "N_hamming1": p4["N_hamming1"],
            "T_obs_delta1": p4["T_obs_delta1"],
            "tasa_obs": p4["tasa_obs"],
            "E_tasa_M_grp": p4["E_tasa_M_grp"],
            "p": p4["p_prim"],
            "p_x4_Holm_aprox": round(min(1.0, 4.0 * p4["p_prim"]), 6),
        }

    variantes_p104 = {
        "base_congelada": run_variant(),
        "sin_3_artefactos_centenas": run_variant(extra_excl={"KH0079", "KH0405", "KH0577"}),
        "sin_3_artefactos_y_sin_KH0482": run_variant(extra_excl={"KH0079", "KH0405", "KH0577", "KH0482"}),
        "KH0577_recodificado_744_sin_KH0079_KH0405": run_variant(extra_excl={"KH0079", "KH0405"}, recode_577=True),
        "sin_todo_S_EXP": run_variant(extra_excl=s_exp),
    }

    pos_counts = Counter()
    for d in res_p10["P10.4"]["detalle_hamming1"]:
        if d["delta_digito"] == 1:
            diff = abs(int(d["v"]) - int(d["S"]))
            key = {1: "unidades_pm1", 10: "decenas_pm10", 100: "centenas_pm100"}.get(diff, f"otro_{diff}")
            pos_counts[key] += 1

    # 2. Auditoría forense de KH0362 (UR122, matriz 4x18)
    p0_clean = p0[p0["dedup_cls"] == "P"]
    sub362 = p0_clean[p0_clean["kh_id"] == "KH0362"].sort_values("orden")
    term_col = "terminacion" if "terminacion" in cu.columns else None
    raw362 = cu[(cu["kh_id"] == "KH0362") & (cu["nivel"] == 0) & (cu["tipo"] == "p")]
    term_map = dict(zip(raw362["cuerda"], raw362[term_col].fillna(""))) if term_col else {}
    grps = [(int(g), gdf) for g, gdf in sub362.dropna(subset=["g_num"]).groupby("g_num", sort=True)]
    mat_grps = [(g, gdf) for g, gdf in grps if len(gdf) == 18]
    kh362_cols = []
    if len(mat_grps) >= 4:
        rows_v = [gdf["v_int"].to_numpy(dtype=int) for _, gdf in mat_grps[:4]]
        rows_b = [[str(term_map.get(cid, "")).upper() == "B" for cid in gdf["cuerda"]] for _, gdf in mat_grps[:4]]
        for j in range(18):
            r0, r1, r2, r3 = [int(rows_v[r][j]) for r in range(4)]
            kh362_cols.append({
                "col": j, "fila0_objetivo": r0, "sumandos": [r1, r2, r3],
                "suma_123": r1 + r2 + r3, "diff": r0 - (r1 + r2 + r3),
                "alguna_rota_B": any(rows_b[r][j] for r in range(4)),
            })

    # 3. KH0405 bidireccionalidad y total jerárquico p21 = p11 + p20
    t405 = p0[(p0["kh_id"] == "KH0405") & (p0["dedup_cls"] == "T")][["cuerda", "v_int", "g_num", "orden"]].to_dict("records")
    g405 = {int(g): int(gdf["v_int"].sum()) for g, gdf in p0_clean[p0_clean["kh_id"] == "KH0405"].dropna(subset=["g_num"]).groupby("g_num")}
    r577 = cu[(cu["kh_id"] == "KH0577") & (cu["cuerda"] == "p17")][
        [c for c in ("kh_id", "cuerda", "valor", "nudos_raw") if c in cu.columns]
    ].to_dict("records")

    out = {
        "protocolo": "P10 v1.1 — Anexo Post-Hoc Auditable",
        "veredicto_congelado_script": res_p10["veredicto_global"],
        "P10_4_desglose_posicional_delta1": dict(pos_counts),
        "P10_4_sensibilidades_posthoc": variantes_p104,
        "P10_4_artefactos_centenas": {
            "KH0079_p104": "T=200 = 100 (grupo izq) + 100 (grupo der): cuerda superior centrada entre dos subgrupos (mismo patrón que p68=51+51 y p95=25+25).",
            "KH0405_p21": "T=1417 = p11(612) + p20(805): total jerárquico exacto sobre dos T vecinas; el motor lo emparejó por error con g9=1517.",
            "KH0577_p17": f"Errata de fuente KFG (HP047.xlsx): '7S(8.0,S),798;4S...,40;4L...,4' suma 842 pero 7 nudos S valen 700 (T real = 744 -> Delta_digito = 2). Maestro: {r577}",
        },
        "P10_4_conclusiones_acotadas": "El exceso |Delta_digito|==1 resiste la retirada de los 3 artefactos (p=0.0051) y de todo S_EXP (p=0.0085), pero hay 0 acarreos olvidados genuinos; el patrón limpio es un pico en +-1 unidad (7 casos vs 3 en +-2) y algunos +10, compatible con un nudo de más o de menos, sin demostrar especificidad de acarreo decimal.",
        "KH0362_matriz_danada_4x18": {
            "n_grupos_len18": len(mat_grps),
            "columnas_intactas": [c for c in kh362_cols if not c["alguna_rota_B"]],
            "todas_las_columnas": kh362_cols,
        },
        "KH0405_arquitectura_T_bidireccional_y_jerarquica": {
            "cuerdas_T": t405,
            "sumas_grupos": g405,
            "nota": "p5=658 suma g0 (izq); p11=612 suma g5 (der); p20=805 suma g6 (izq); p26=17 suma g11 (der); p21=1417=p11+p20 (jerarquía de segundo nivel).",
        },
        "tiempo_s": round(time.time() - t0, 1),
    }
    dest = AQUI / "anexo_posthoc_P10.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"=== ANEXO POST-HOC P10 OK ({out['tiempo_s']} s) ===")
    for k, v in variantes_p104.items():
        print(f"  {k}: {v['T_obs_delta1']}/{v['N_hamming1']} (E={v['E_tasa_M_grp']}) p={v['p']} x4={v['p_x4_Holm_aprox']}")
    print("KH0362 intact cols:", out["KH0362_matriz_danada_4x18"]["columnas_intactas"])


if __name__ == "__main__":
    main()
