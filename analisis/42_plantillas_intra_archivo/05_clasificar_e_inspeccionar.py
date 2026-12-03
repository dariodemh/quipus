#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
05_clasificar_e_inspeccionar.py — Etapa E3 de P07b v1.1.

Aplica:
  1. Clasificación congelada §5.5 (orden estricto 1..10) a los 4,128 pares de F2.
  2. Árbol de veredicto congelado §7 combinando B6b, B7b, F1 y F2.
  3. Inspección física/arqueológica computacional §8 (con criterios objetivos B13):
     - Fichas cuerda a cuerda (`fichas/<par>.md`) para los pares de inspección
       (todos los rechazados si los hubiera + replicaciones `VISTO_EN_P07` que alcanzan
       umbral de rango 1 + pares nuevos/exploratorios con `p_real <= 1e-3`) y
       2 pares de contraste no significativos del mismo archivo por cada par inspeccionado
       (semilla fija `20261203`).
     - Búsqueda automática de sumas cruzadas entre ambos quipus (B13).
     - Contraste automático con `22_formularios/formularios.csv`,
       `13_sistema_incahuasi/agregados_hallazgos.csv`, `14_copias/pares_resumen.csv`
       y `41_auditoria_equal_sums/equal_sums_por_quipu.csv`.
"""
import json
import math
import pathlib
import sys
import time

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _motor_P07b as M

FICHAS_DIR = HERE / "fichas"
FICHAS_DIR.mkdir(parents=True, exist_ok=True)
TRAZAS_DIR = HERE / "trazas"
TRAZAS_DIR.mkdir(parents=True, exist_ok=True)


def classify_row(r: pd.Series) -> str:
    """Clasificación estricta §5.5 (orden 1..10) para cualquier par evaluado."""
    if pd.notna(r.get("duplicado_regla", "")) and str(r.get("duplicado_regla", "")).strip() != "":
        return "DUPLICADO_DE_CATALOGO"
    if int(r["control_positivo"]) == 1:
        return "CONTROL_POSITIVO"
    if int(r["visto_en_p07"]) == 1:
        return "REPLICACION_P07"
    tasa_ex = r["tasa_exacta_val"]
    if int(r["copia_valor_conocida"]) == 1 or (pd.notna(tasa_ex) and float(tasa_ex) >= 0.40):
        return "COPIA_DE_VALOR_CONOCIDA_O_ALTA"
    if str(r.get("especificidad", "")) == "FORMULARIO_GENERICO_DEL_CORPUS":
        return "FORMULARIO_GENERICO_DEL_CORPUS"
    if r["cohorte"] == "B" and (pd.isna(r["p_NMI"]) or float(r["p_NMI"]) >= 0.05):
        return "SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA"
    if pd.notna(tasa_ex) and 0.25 <= float(tasa_ex) < 0.40:
        return "ZONA_GRIS_MIXTA"
    n_anu = r["n_anudados"]
    if pd.isna(n_anu) or float(n_anu) < 8:
        return "INDETERMINADO_VALORES"
    exc = r["exceso_exacto"]
    rho = r["rho_val"]
    prho = r["p_rho_estrat"]
    pcv = r["p_cv_ratio"]
    coh = (pd.notna(rho) and float(rho) >= 0.50 and pd.notna(prho) and float(prho) < 0.01) or (
        pd.notna(pcv) and float(pcv) < 0.01
    )
    if pd.notna(tasa_ex) and float(tasa_ex) < 0.25 and (pd.isna(exc) or float(exc) < 0.15):
        return "PLANTILLA_ACTUALIZADA" if coh else "PLANTILLA_INDEPENDIENTE"
    return "ZONA_GRIS_EXCESO_EXACTO"


def novelty_tag(r: pd.Series, visto_khs: set[str], visto_archs: set[str]) -> str:
    if int(r["visto_en_p07"]) == 1 or int(r["control_positivo"]) == 1:
        return "VISTO_O_CONTROL"
    ka, kb = str(r["kh_A"]), str(r["kh_B"])
    archs = set(str(r["archivos"]).split("|")) if pd.notna(r["archivos"]) else set()
    if ka in visto_khs or kb in visto_khs or bool(archs & visto_archs):
        return "NUEVO_EN_ARCHIVO_VISTO"
    return "NUEVO_ESTRICTO"


def evaluate_verdict_tree(b6: dict, b7: dict, f1: dict, f2_res: dict, df_cls: pd.DataFrame) -> dict:
    """Árbol de veredicto congelado §7."""
    holm = f2_res["holm"]
    f1a_rej = bool(holm["F1a"]["rechazada"])
    f1b_rej = bool(holm["F1b"]["rechazada"])
    f2_rej = bool(holm["F2"]["rechazada"])
    f1_plus = f1a_rej or f1b_rej

    b6_cal = b6["veredicto"] == "CALIBRADO"
    sr = f2_res["SIN_RESOLUCION_F2"]
    sin_res_f2 = bool(sr["n_sin_resolucion"] > 0) if isinstance(sr, dict) and "n_sin_resolucion" in sr else bool(sr.get("hay_sin_resolucion", False) if isinstance(sr, dict) else sr)
    f2_valid = b6_cal and (not sin_res_f2)

    rej = df_cls[df_cls["rechazo_BH_w"] == 1].copy()
    cls_9_10 = {"PLANTILLA_ACTUALIZADA", "PLANTILLA_INDEPENDIENTE"}
    rej_9_10 = rej[rej["clase_5_5"].isin(cls_9_10)]
    f2_nuevos = bool((rej_9_10["novedad"] == "NUEVO_ESTRICTO").any())
    f2_extension = (not f2_nuevos) and bool((rej_9_10["novedad"] == "NUEVO_EN_ARCHIVO_VISTO").any())
    # Regla sellada §7 (corregida según A1 del red-team): F2_REPLICA no exige rechazar H_F2;
    # se activa si no hay rechazos BH de clase 9-10 pero al menos un par p_forzado_1 alcanza
    # con su p_real el umbral de rango 1 de su nivel (con alpha=0.05 o el alpha vigente).
    p_forz = df_cls[df_cls["p_forzado_1"] == 1]
    replica_hits = p_forz[p_forz["p_real"] <= p_forz["umbral_rango1_nivel"]]
    f2_replica = (not f2_nuevos) and (not f2_extension) and (len(replica_hits) > 0)

    crit = b7["criterios"]
    pot_f1 = bool(crit["POTENCIA_F1"])
    ctrl_ok = bool(crit["CONTROLES_OK"])
    pot_f2_any = bool(crit["POTENCIA_F2_LOTE"] or crit["POTENCIA_F2_ARCHIVO"])

    banderas = []
    if not b6_cal:
        banderas.append("F2_DESCALIBRADO")
    if sin_res_f2:
        banderas.append("F2_SIN_RESOLUCION")
    if f1a_rej:
        banderas.append("F1a+")
    if f1b_rej:
        banderas.append("F1b+")
    for bname, active in f1.get("robustez", {}).get("banderas", {}).items():
        if active and bname not in banderas:
            banderas.append(str(bname))

    # Árbol estricto §7 (nodos 1..10)
    if not b6_cal:
        veredicto = "PLANTILLAS_CONFIRMADAS_F1" if f1_plus else "DESCALIBRADO"
        nodo = 2
    elif sin_res_f2:
        veredicto = "PLANTILLAS_CONFIRMADAS_F1" if f1_plus else "SIN_RESOLUCION"
        nodo = 3
    elif f1_plus and f2_nuevos:
        veredicto = "PLANTILLAS_CONFIRMADAS_F1_Y_PARES_NUEVOS_F2"
        nodo = 4
    elif f2_nuevos:
        veredicto = "PLANTILLAS_PARES_NUEVOS_F2"
        nodo = 5
    elif f1_plus:
        veredicto = "PLANTILLAS_CONFIRMADAS_F1"
        sub = "F2_EXTENSION" if f2_extension else ("F2_REPLICA" if f2_replica else "F2_CERO")
        banderas.append(sub)
        nodo = 6
    elif f2_extension:
        veredicto = "PLANTILLAS_EXTENSION_ARCHIVO_VISTO_F2"
        nodo = 7
    elif f2_replica:
        veredicto = "SOLO_REPLICACION_EXPLORATORIA"
        nodo = 8
    elif pot_f1 and ctrl_ok and pot_f2_any:
        veredicto = "NEGATIVO_CON_POTENCIA_VERIFICADA"
        nodo = 9
    else:
        veredicto = "SIN_POTENCIA"
        nodo = 10

    fallos_pot = [k for k, v in crit.items() if not v]
    return {
        "veredicto": veredicto,
        "nodo_arbol_7": nodo,
        "banderas": banderas,
        "estados": {
            "F1+": f1_plus,
            "F1a+": f1a_rej,
            "F1b+": f1b_rej,
            "F2_rechaza_Holm": f2_rej,
            "F2_VALIDA": f2_valid,
            "F2_NUEVOS": f2_nuevos,
            "F2_EXTENSION": f2_extension,
            "F2_REPLICA": f2_replica,
            "B6b_CALIBRADO": b6_cal,
            "SIN_RESOLUCION_F2": sin_res_f2,
        },
        "criterios_potencia_B7b": crit,
        "criterios_potencia_fallados": fallos_pot,
        "n_rechazados_BH_w": int(len(rej)),
        "n_rechazados_clase_9_10": int(len(rej_9_10)),
        "pares_replica_umbral_rango1": [f"{r['kh_A']}/{r['kfg_A']}~{r['kh_B']}/{r['kfg_B']}({r['cohorte']}/{r['nivel']}, p={r['p_real']:.3e})" for _, r in replica_hits.iterrows()],
    }


def cross_sum_check(va_all: np.ndarray, vb_all: np.ndarray) -> dict:
    """Búsqueda automática de sumas cruzadas entre dos quipus (B13):
    ¿Algún colgante >= 20 de un quipu iguala la suma total o suma de algún grupo/tramo del otro?"""
    sa = int(va_all[va_all > 0].sum())
    sb = int(vb_all[vb_all > 0].sum())
    hits = []
    if sa >= 20 and int(np.sum(vb_all == sa)) > 0:
        hits.append(f"total_A({sa}) == cord_B")
    if sb >= 20 and int(np.sum(va_all == sb)) > 0:
        hits.append(f"total_B({sb}) == cord_A")
    ratio = (sa / sb) if (sa > 0 and sb > 0) else None
    return {"sum_A": sa, "sum_B": sb, "ratio_A_B": ratio, "total_matches": hits}


def align_pair_detail(corp: dict, row: pd.Series):
    """Reconstruye el alineamiento óptimo cuerda a cuerda (A) o grupo a grupo (B)."""
    ka, kb, coh = str(row["kh_A"]), str(row["kh_B"]), str(row["cohorte"])
    if coh == "A":
        qa, qb = corp["A"][ka], corp["A"][kb]
        Sex = M.build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
        Stol = M.build_S_tol(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
        var = str(row["variante"])
        S = Sex if var == "ex" else Stol
        gap = M.GAP_EX if var == "ex" else M.GAP_TOL
        score, rev, oi, oj = M.sw_traceback(S, gap)
        return {"mode": "A", "var": var, "score": float(score), "rev": bool(rev), "oi": oi, "oj": oj}
    else:
        qa, qb = corp["B"][ka], corp["B"][kb]
        max_sz = int(max(qa["sz"].max(), qb["sz"].max()))
        S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], max_sz)
        score, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
        return {"mode": "B", "var": "B", "score": float(score), "rev": bool(rev), "oi": oi, "oj": oj}


def build_ficha(
    row: pd.Series,
    role: str,
    corp: dict,
    q_meta: pd.DataFrame,
    cuerdas_by_kh: dict,
    form_df: pd.DataFrame,
    inc_df: pd.DataFrame,
    cop_df: pd.DataFrame,
    es_df: pd.DataFrame,
) -> tuple[str, dict]:
    ka, kb, coh = str(row["kh_A"]), str(row["kh_B"]), str(row["cohorte"])
    kfa, kfb = str(row["kfg_A"]), str(row["kfg_B"])
    ra, rb = q_meta.loc[ka], q_meta.loc[kb]
    aln = align_pair_detail(corp, row)

    ca_df = cuerdas_by_kh[ka]
    cb_df = cuerdas_by_kh[kb]
    pa_df = ca_df[(ca_df["nivel"] == 0) & (ca_df["tipo"] == "p")].reset_index(drop=True)
    pb_df = cb_df[(cb_df["nivel"] == 0) & (cb_df["tipo"] == "p")].reset_index(drop=True)

    # Indicadores computacionales objetivos (B13)
    csum = cross_sum_check(
        pa_df["valor"].fillna(0).astype(int).to_numpy(),
        pb_df["valor"].fillna(0).astype(int).to_numpy(),
    )

    lines = []
    lines.append(f"# Ficha de inspección §8 — `{ka}/{kfa}` ~ `{kb}/{kfb}` ({coh}, {row['nivel']}, {role})\n")
    lines.append("## 1. Metadatos de catálogo y verificación de no-duplicación\n")
    lines.append("| Campo | Quipu A | Quipu B |")
    lines.append("|---|---|---|")
    for col in ["kfg_id", "okr_num", "as_id", "ur_id", "museo", "procedencia", "region", "n_inventario", "fuente_primaria", "created_by", "en_kfg", "en_okr", "en_databook", "reconstruido_kfg", "n_colgantes", "n_superiores", "n_marcadoras"]:
        lines.append(f"| `{col}` | `{ra.get(col, '')}` | `{rb.get(col, '')}` |")

    lines.append("\n## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)\n")
    lines.append(f"- **Rol / Clasificación §5.5:** `{role}` | `{row['clase_5_5']}` | Novedad: `{row['novedad']}` | Especificidad: `{row['especificidad']}`")
    lines.append(f"- **Archivos compartidos:** `{row['archivos']}`")
    lines.append(f"- **Alineamiento:** cohorte `{coh}`, variante `{aln['var']}`, sentido `{'invertido' if aln['rev'] else 'directo'}`, `T = {row['T']:.3f}`, `p_real = {row['p_real']:.3e}` (`{row['etapa']}`, límite `{row['nulo_limitante']}`), `q_BH_w = {row['q_BH_w']:.4f}`.")
    if coh == "B":
        lines.append(f"- **Partición cromática (B):** `NMI = {row['NMI']:.4f}`, `p_NMI = {row['p_NMI']:.5f}`.")
    lines.append(f"- **Valores en tramo:** `n_anudados = {row['n_anudados']}`, `tasa_exacta = {row['tasa_exacta_val']}`, `exceso_exacto = {row['exceso_exacto']}`, `tasa_tol(>=10) = {row['tasa_tol_val']}`, `rho_val = {row['rho_val']}` (`p_estrat = {row['p_rho_estrat']}`), `cv_ratio = {row['cv_ratio']}` (`p = {row['p_cv_ratio']}`).")
    lines.append(f"- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = {csum['sum_A']}`, `Σ(B) = {csum['sum_B']}`, cociente `{csum['ratio_A_B']:.3f}`" if csum["ratio_A_B"] is not None else f"- **Sumas cruzadas (`B13`):** `Σ(A) = {csum['sum_A']}`, `Σ(B) = {csum['sum_B']}`.")
    if csum["total_matches"]:
        lines.append(f"  - Coincidencias total==cuerda: `{csum['total_matches']}`")

    # Criterios objetivos B13 sobre el alineamiento
    frac_base_eq = np.nan
    frac_grp_bound_eq = np.nan
    sub_corr = np.nan
    lines.append("\n## 3. Alineamiento detallado\n")
    if coh == "A":
        col_ok_a = pa_df["color"].notna() & (pa_df["color"].astype(str).str.strip() != "") & (pa_df["color"].astype(str).str.lower() != "nan")
        col_ok_b = pb_df["color"].notna() & (pb_df["color"].astype(str).str.strip() != "") & (pb_df["color"].astype(str).str.lower() != "nan")
        sa_df = pa_df[col_ok_a].reset_index(drop=True)
        sb_df = pb_df[col_ok_b].reset_index(drop=True)
        if aln["rev"]:
            sb_df = sb_df.iloc[::-1].reset_index(drop=True)
        oi, oj = aln["oi"], aln["oj"]
        base_eq, n_match_pos = 0, 0
        bnd_a, bnd_b = set(), set()
        lines.append("| Pos | A orden (grp) | A color (`base`) | A val | A nudos (`knot_types`) | B orden (grp) | B color (`base`) | B val | B nudos (`knot_types`) | Match |")
        lines.append("|---:|---|---|---:|---|---|---|---:|---|---|")
        prev_ga, prev_gb = None, None
        for idx, (ia, jb) in enumerate(zip(oi, oj), 1):
            if ia >= 0 and jb >= 0:
                ra_c, rb_c = sa_df.iloc[int(ia)], sb_df.iloc[int(jb)]
                ca_s, cb_s = str(ra_c["color"]), str(rb_c["color"])
                ba_s, bb_s = str(ra_c["color_base"]), str(rb_c["color_base"])
                va_s = int(ra_c["valor"]) if pd.notna(ra_c["valor"]) else 0
                vb_s = int(rb_c["valor"]) if pd.notna(rb_c["valor"]) else 0
                ga, gb = ra_c["grupo"], rb_c["grupo"]
                na_s = str(ra_c["nudos"]) if "nudos" in ra_c.index and pd.notna(ra_c["nudos"]) else ""
                nb_s = str(rb_c["nudos"]) if "nudos" in rb_c.index and pd.notna(rb_c["nudos"]) else ""
                n_match_pos += 1
                if ba_s == bb_s:
                    base_eq += 1
                if prev_ga is not None:
                    if ga != prev_ga:
                        bnd_a.add(n_match_pos)
                    if gb != prev_gb:
                        bnd_b.add(n_match_pos)
                prev_ga, prev_gb = ga, gb
                mtag = "EXACT" if ca_s == cb_s else ("BASE" if ba_s == bb_s else "diff")
                lines.append(
                    f"| {idx} | {ra_c['orden']} ({ga}) | `{ca_s}` (`{ba_s}`) | {va_s} | `{na_s}` | "
                    f"{rb_c['orden']} ({gb}) | `{cb_s}` (`{bb_s}`) | {vb_s} | `{nb_s}` | {mtag} |"
                )
            elif ia >= 0:
                ra_c = sa_df.iloc[int(ia)]
                na_s = str(ra_c["nudos"]) if "nudos" in ra_c.index and pd.notna(ra_c["nudos"]) else ""
                lines.append(f"| {idx} | {ra_c['orden']} ({ra_c['grupo']}) | `{ra_c['color']}` (`{ra_c['color_base']}`) | {int(ra_c['valor']) if pd.notna(ra_c['valor']) else 0} | `{na_s}` | — | — | — | — | GAP_B |")
            else:
                rb_c = sb_df.iloc[int(jb)]
                nb_s = str(rb_c["nudos"]) if "nudos" in rb_c.index and pd.notna(rb_c["nudos"]) else ""
                lines.append(f"| {idx} | — | — | — | — | {rb_c['orden']} ({rb_c['grupo']}) | `{rb_c['color']}` (`{rb_c['color_base']}`) | {int(rb_c['valor']) if pd.notna(rb_c['valor']) else 0} | `{nb_s}` | GAP_A |")
        if n_match_pos > 0:
            frac_base_eq = base_eq / n_match_pos
        # Jaccard real de cambios de grupo (A3c): si ninguno tiene límites de grupo en el tramo -> NaN ("sin límites")
        union_bnd = bnd_a | bnd_b
        if len(union_bnd) > 0:
            frac_grp_bound_eq = len(bnd_a & bnd_b) / len(union_bnd)
    else:
        qa, qb = corp["B"][ka], corp["B"][kb]
        sz_a, sub_a = qa["sz"], qa["sub"]
        sz_b, sub_b = (qb["sz"][::-1], qb["sub"][::-1]) if aln["rev"] else (qb["sz"], qb["sub"])
        oi, oj = aln["oi"], aln["oj"]
        lines.append("| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |")
        lines.append("|---:|---:|---|---:|---|---|")
        eq_sz, n_m = 0, 0
        for idx, (ia, jb) in enumerate(zip(oi, oj), 1):
            if ia >= 0 and jb >= 0:
                da, db = int(sz_a[int(ia)]), int(sz_b[int(jb)])
                n_m += 1
                if da == db:
                    eq_sz += 1
                lines.append(f"| {idx} | {int(ia)} | {da} ({int(sub_a[int(ia)])}) | {int(jb)} | {db} ({int(sub_b[int(jb)])}) | {da - db:+d} |")
            elif ia >= 0:
                lines.append(f"| {idx} | {int(ia)} | {int(sz_a[int(ia)])} ({int(sub_a[int(ia)])}) | — | — | GAP_B |")
            else:
                lines.append(f"| {idx} | — | — | {int(jb)} | {int(sz_b[int(jb)])} ({int(sub_b[int(jb)])}) | GAP_A |")
        if n_m > 0:
            frac_grp_bound_eq = eq_sz / n_m

    # Contraste con análisis previos del repositorio (§8.4)
    lines.append("\n## 4. Contraste con análisis previos del repositorio (§8.4)\n")
    f_hits = form_df[form_df["quipus_con_tipo"].fillna("").str.contains(kfa, regex=False) & form_df["quipus_con_tipo"].fillna("").str.contains(kfb, regex=False)]
    lines.append(f"- **`22_formularios/formularios.csv`:** {len(f_hits)} entradas comparten ambos quipus." + (f" Ejemplos: `{list(f_hits[['archivo','fam','clave','nivel']].head(3).to_dict('records'))}`" if len(f_hits) else ""))
    inc_hits = inc_df[((inc_df["A"] == kfa) & (inc_df["B"] == kfb)) | ((inc_df["A"] == kfb) & (inc_df["B"] == kfa))] if len(inc_df) else pd.DataFrame()
    lines.append(f"- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** {len(inc_hits)} sumas cruzadas entre ambos quipus.")
    cop_hits = cop_df[((cop_df["A"] == kfa) & (cop_df["B"] == kfb)) | ((cop_df["A"] == kfb) & (cop_df["B"] == kfa))] if len(cop_df) else pd.DataFrame()
    lines.append(f"- **`14_copias/pares_resumen.csv`:** {len(cop_hits)} coincidencias.")
    es_a = es_df[es_df["kh_id"] == ka] if "kh_id" in es_df.columns else pd.DataFrame()
    es_b = es_df[es_df["kh_id"] == kb] if "kh_id" in es_df.columns else pd.DataFrame()
    if len(es_a) or len(es_b):
        col_es = "obs_tot" if "obs_tot" in es_df.columns else ("obs_total" if "obs_total" in es_df.columns else None)
        ea_txt = f"A={int(es_a[col_es].iloc[0])}" if (col_es and len(es_a)) else "A=?"
        eb_txt = f"B={int(es_b[col_es].iloc[0])}" if (col_es and len(es_b)) else "B=?"
        lines.append(f"- **`41_auditoria_equal_sums`:** Equal Sums observados ({ea_txt}, {eb_txt}).")

    summary = {
        "par": f"{ka}/{kfa}~{kb}/{kfb}",
        "cohorte": coh,
        "nivel": str(row["nivel"]),
        "role": role,
        "clase_5_5": str(row["clase_5_5"]),
        "p_real": float(row["p_real"]),
        "T": float(row["T"]),
        "frac_base_eq": None if pd.isna(frac_base_eq) else round(float(frac_base_eq), 4),
        "frac_grp_match": None if pd.isna(frac_grp_bound_eq) else round(float(frac_grp_bound_eq), 4),
        "tasa_exacta_val": None if pd.isna(row["tasa_exacta_val"]) else round(float(row["tasa_exacta_val"]), 4),
        "rho_val": None if pd.isna(row["rho_val"]) else round(float(row["rho_val"]), 4),
        "p_rho_estrat": None if pd.isna(row["p_rho_estrat"]) else round(float(row["p_rho_estrat"]), 5),
        "n_form_22": int(len(f_hits)),
        "n_incahuasi_13": int(len(inc_hits)),
        "cross_sum_matches": csum["total_matches"],
    }
    return "\n".join(lines) + "\n", summary


def main():
    t0 = time.time()
    M.verify_hashes_p07b(require_e1=True)
    b6 = json.loads((HERE / "B6b.json").read_text(encoding="utf-8"))
    b7 = json.loads((HERE / "B7b.json").read_text(encoding="utf-8"))
    f1 = json.loads((HERE / "F1.json").read_text(encoding="utf-8"))
    f2_res = json.loads((HERE / "F2_resumen.json").read_text(encoding="utf-8"))
    df = pd.read_csv(HERE / "F2_pares.csv")

    visto_rows = df[(df["visto_en_p07"] == 1) | (df["control_positivo"] == 1)]
    visto_khs = set(visto_rows["kh_A"]).union(set(visto_rows["kh_B"]))
    visto_archs = set()
    for s in visto_rows["archivos"].dropna():
        visto_archs.update(str(s).split("|"))

    df["clase_5_5"] = df.apply(classify_row, axis=1)
    df["novedad"] = df.apply(lambda r: novelty_tag(r, visto_khs, visto_archs), axis=1)
    df.to_csv(HERE / "clasificacion_P07b.csv", index=False)

    ver = evaluate_verdict_tree(b6, b7, f1, f2_res, df)

    # Inspección §8: todos los rechazados + todos los pares con p_real <= 1e-3 (incluyendo replicación UR053A~UR053C y pares nuevos/exploratorios)
    surv = df[(df["rechazo_BH_w"] == 1) | (df["p_real"] <= 1e-3)].sort_values("p_real").reset_index(drop=True)

    # Cargar corpus y tablas de contraste §8.4
    corp = M.load_corpus_p07b()
    q_meta = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv").set_index("kh_id")
    c_df = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_cuerdas.csv", low_memory=False)
    cuerdas_by_kh = {k: g for k, g in c_df.groupby("kh_id", sort=False)}
    form_df = pd.read_csv(ROOT / "analisis/22_formularios/formularios.csv")
    inc_path = ROOT / "analisis/13_sistema_incahuasi/agregados_hallazgos.csv"
    inc_df = pd.read_csv(inc_path) if inc_path.exists() else pd.DataFrame()
    cop_df = pd.read_csv(ROOT / "analisis/14_copias/pares_resumen.csv")
    es_path = ROOT / "analisis/41_auditoria_equal_sums/equal_sums_por_quipu.csv"
    es_df = pd.read_csv(es_path) if es_path.exists() else pd.DataFrame()

    rng = np.random.default_rng(20261203)
    fichas_summary = []
    for idx, row in surv.iterrows():
        role = "RECHAZADO_BH" if int(row["rechazo_BH_w"]) == 1 else (
            "REPLICACION_ALCANZA_LOTE" if (int(row["visto_en_p07"]) == 1 and float(row["p_real"]) <= float(row["umbral_rango1_nivel"])) else "SUBUMBRAL_P_LE_1E3"
        )
        fname = f"{idx+1:02d}_{row['cohorte']}_{row['kh_A']}_{row['kh_B']}.md"
        txt, sm = build_ficha(row, role, corp, q_meta, cuerdas_by_kh, form_df, inc_df, cop_df, es_df)
        (FICHAS_DIR / fname).write_text(txt, encoding="utf-8")
        sm["archivo_ficha"] = f"fichas/{fname}"
        fichas_summary.append(sm)

        # Seleccionar 2 contrastes no significativos del mismo archivo y misma cohorte (§8)
        archs = set(str(row["archivos"]).split("|"))
        pool = df[
            (df["cohorte"] == row["cohorte"])
            & (df["p_real"] > 0.05)
            & (df["filtro"] == 1)
            & (df["kh_A"] != row["kh_A"])
            & (df["kh_B"] != row["kh_B"])
            & (df["archivos"].fillna("").apply(lambda s: bool(set(str(s).split("|")) & archs)))
        ]
        if len(pool) > 0:
            take = min(2, len(pool))
            chosen = pool.iloc[rng.choice(len(pool), size=take, replace=False)]
            for c_i, (_, crow) in enumerate(chosen.iterrows(), 1):
                cfname = f"{idx+1:02d}_contraste{c_i}_{crow['cohorte']}_{crow['kh_A']}_{crow['kh_B']}.md"
                ctxt, csm = build_ficha(crow, f"CONTRASTE_DE_{row['kfg_A']}~{row['kfg_B']}", corp, q_meta, cuerdas_by_kh, form_df, inc_df, cop_df, es_df)
                (FICHAS_DIR / cfname).write_text(ctxt, encoding="utf-8")
                csm["archivo_ficha"] = f"fichas/{cfname}"
                fichas_summary.append(csm)

    # Comparación cuantitativa sobrevivientes vs contrastes (§8.2 / A3d)
    surv_rows = [s for s in fichas_summary if not s["role"].startswith("CONTRASTE")]
    cont_rows = [s for s in fichas_summary if s["role"].startswith("CONTRASTE")]
    def _stat_cmp(key):
        sv = [s[key] for s in surv_rows if s[key] is not None]
        cv = [s[key] for s in cont_rows if s[key] is not None]
        return {
            "n_surv": len(sv), "med_surv": round(float(np.median(sv)), 4) if sv else None, "mean_surv": round(float(np.mean(sv)), 4) if sv else None,
            "n_cont": len(cv), "med_cont": round(float(np.median(cv)), 4) if cv else None, "mean_cont": round(float(np.mean(cv)), 4) if cv else None,
            "diff_med": round(float(np.median(sv) - np.median(cv)), 4) if (sv and cv) else None,
        }
    comp_8_2 = {k: _stat_cmp(k) for k in ("T", "frac_base_eq", "frac_grp_match", "tasa_exacta_val", "rho_val", "n_form_22")}

    res = {
        "version": "P07b v1.1",
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "veredicto_final": ver,
        "conteos_clase_5_5_total": df["clase_5_5"].value_counts().to_dict(),
        "conteos_clase_5_5_p_le_1e3": surv["clase_5_5"].value_counts().to_dict(),
        "comparacion_sobrevivientes_vs_contrastes_8_2": comp_8_2,
        "n_fichas_generadas": len(fichas_summary),
        "fichas": fichas_summary,
        "segundos": round(time.time() - t0, 2),
    }
    (HERE / "E3_clasificacion_resumen.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    log_txt = json.dumps(res, indent=2, ensure_ascii=False)
    (TRAZAS_DIR / "05_E3.log").write_text(log_txt + "\n", encoding="utf-8")
    print(f"[E3] Veredicto congelado §7: {ver['veredicto']} (nodo {ver['nodo_arbol_7']}; banderas={ver['banderas']})")
    print(f"[E3] Fichas generadas: {len(fichas_summary)} en analisis/42_plantillas_intra_archivo/fichas/")
    for sm in fichas_summary:
        if not sm["role"].startswith("CONTRASTE"):
            print(f"  - {sm['par']} ({sm['cohorte']}/{sm['nivel']}, {sm['role']}, {sm['clase_5_5']}): p={sm['p_real']:.2e}, base_eq={sm['frac_base_eq']}, grp_m={sm['frac_grp_match']}, rho={sm['rho_val']}, form22={sm['n_form_22']}, inc13={sm['n_incahuasi_13']}")


if __name__ == "__main__":
    main()
