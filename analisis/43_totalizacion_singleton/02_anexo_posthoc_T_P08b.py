#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""02_anexo_posthoc_T_P08b.py — Auditoría forense post-hoc de fugas de cuerdas superiores (T) y marcadoras (M) en P08b.

Motivación:
  Durante la redacción y auditoría post-ejecución de P08b se detectó que en los 7 quipus
  confirmados por P08b.5 (KH0055, KH0079, KH0109, KH0217, AS007, KH0358/UR118, KH0359/UR119)
  y en los 3 motivadores de maestro (AS006, KH0277, KH0482), los singletons etiquetados
  como colgantes primarios (tipo == 'p') coinciden con cuerdas superiores (T) — ya sea
  por union == 'T' en KFG o por duplicación 1-a-1 con filas tipo == 't' rescatadas de OKR
  khipu.db (CORD_CLASSIFICATION == 'T') en 02_construir_maestro.py.

Este anexo es estrictamente POST-HOC (no modifica el veredicto congelado de P08b v1.1 ni
las salidas de 01_ejecutar_P08b.py). Cuantifica:
  1. Tasa exacta de duplicación de las 249 filas tipo == 't' y 500 tipo == 'm' en maestro_cuerdas.csv.
  2. Clasificación física rigurosa de los 365 singletons confirmatorios (y 14 motivadores):
       - TOP_CORD_T_EXPLICITO: union == 'T' o cord_classification == 'T' en maestro, o CORD_CLASSIFICATION == 'T'
         en OKR khipu.db por (OKR_NUM, CORD_ORDINAL).
       - TOP_CORD_T_GEMELO: emparejado 1-a-1 dentro del mismo quipu con una fila tipo == 't' (okr_rescate_T)
         por (grupo, valor) o por (valor, largo exacto).
       - TOP_CORD_T_SOLO_VALOR: solo coincide en valor con un tipo == 't' del mismo quipu (para sensibilidad).
       - MARKER_M: emparejado 1-a-1 con tipo == 'm' (okr_rescate_M) o CORD_CLASSIFICATION == 'M' en OKR.
       - PENDANT_P_PURO: colgante primario genuino sin evidencia de ser T ni M.
  3. Recálculo exacto de P08b.1 (M2, M_grp, S-IDENT, S-EXP), P08b.2, P08b.3 y P08b.5 (Simes + BH)
     sobre: (a) solo TOP_CORD_T, (b) solo PENDANT_P_PURO (con y sin M), manteniendo exactamente
     la misma semilla (20261204) y B = 10 000 que 01_ejecutar_P08b.py.
  4. Reevaluación bidireccional (grupo - 1 y grupo + 1) de cuerdas superiores T en los 689 quipus
     (deduplicando los gemelos p <-> t), para separar señal real de T de artefactos de esquema.
  5. Verificación de KH0696.xlsx p32 = 149 (nota física de campo).

Salida: analisis/43_totalizacion_singleton/anexo_posthoc_T_P08b.json
"""
import hashlib
import importlib.util
import json
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
CM = RAIZ / "36_corpus_maestro"
OKR_DB = RAIZ.parent / "data" / "external" / "open-khipu-repository" / "data" / "khipu.db"
X696 = RAIZ / "41_auditoria_equal_sums" / "insumos" / "KH0696.xlsx"
OUT_JSON = AQUI / "anexo_posthoc_T_P08b.json"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_p08b_module():
    spec = importlib.util.spec_from_file_location("p08b_core", AQUI / "01_ejecutar_P08b.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["p08b_core"] = mod
    spec.loader.exec_module(mod)
    return mod


def bh_qvalues(pvals):
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    q = np.empty(m, dtype=float)
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        val = min(prev, pvals[idx] * m / (rank + 1))
        q[idx] = val
        prev = val
    return q.tolist()


def main():
    t0 = time.time()
    mod = load_p08b_module()
    mq, cu = mod.cargar()
    prim, secs = mod.secuencias_maestro(cu)
    cu_full = pd.read_csv(CM / "maestro_cuerdas.csv", low_memory=False)
    D = mod.construir(secs)
    ST = mod.estratos(D)
    fl_o, km_o, kmid_o = mod.observado(D)

    # 1) Auditoría global de duplicación en maestro_cuerdas.csv (tipo == 't' y tipo == 'm')
    p_prim = cu_full[(cu_full["nivel"] == 0) & (cu_full["tipo"] == "p")].copy()
    p_by_kh = {k: g for k, g in p_prim.groupby("kh_id")}

    def audit_dup(tipo_code):
        rows = cu_full[cu_full["tipo"] == tipo_code]
        n_tot = len(rows)
        m_gv = m_vl = m_gvl = m_v = 0
        kh_set = set()
        for _, r in rows.iterrows():
            kh = r["kh_id"]
            g = p_by_kh.get(kh)
            if g is None:
                continue
            v = r["valor"]
            gr = r["grupo"]
            lg = r["largo"]
            ok_gv = bool(((g["grupo"] == gr) & (g["valor"] == v)).any()) if pd.notna(gr) and pd.notna(v) else False
            ok_vl = bool(((g["valor"] == v) & (g["largo"] == lg)).any()) if pd.notna(lg) and pd.notna(v) else False
            ok_gvl = bool(((g["grupo"] == gr) & (g["valor"] == v) & (g["largo"] == lg)).any()) if (pd.notna(gr) and pd.notna(lg) and pd.notna(v)) else False
            ok_v = bool((g["valor"] == v).any()) if pd.notna(v) else False
            if ok_gv or ok_vl:
                kh_set.add(kh)
            m_gv += int(ok_gv)
            m_vl += int(ok_vl)
            m_gvl += int(ok_gvl)
            m_v += int(ok_v)
        return {
            "total_filas": n_tot,
            "coincide_grupo_y_valor": m_gv,
            "coincide_valor_y_largo": m_vl,
            "coincide_grupo_valor_y_largo": m_gvl,
            "coincide_grupo_valor_o_valor_largo": sum(
                1 for _, r in rows.iterrows()
                if r["kh_id"] in p_by_kh and (
                    (pd.notna(r["grupo"]) and pd.notna(r["valor"]) and ((p_by_kh[r["kh_id"]]["grupo"] == r["grupo"]) & (p_by_kh[r["kh_id"]]["valor"] == r["valor"])).any())
                    or (pd.notna(r["largo"]) and pd.notna(r["valor"]) and ((p_by_kh[r["kh_id"]]["valor"] == r["valor"]) & (p_by_kh[r["kh_id"]]["largo"] == r["largo"])).any())
                )
            ),
            "coincide_solo_valor": m_v,
            "quipus_con_duplicado_estricto": len(kh_set),
        }

    dup_t = audit_dup("t")
    dup_m = audit_dup("m")

    # 2) OKR khipu.db: CORD_CLASSIFICATION y CORD_LEVEL (verificado con valor exacto de nudos)
    okr_cls_ord_val = defaultdict(set)
    okr_t_levels = {}
    if OKR_DB.exists():
        con = sqlite3.connect(f"file:{OKR_DB}?mode=ro", uri=True)
        kc_knots = {}
        for clid, kvt in con.execute("SELECT CLUSTER_ID, knot_value_type FROM knot"):
            if kvt is not None:
                try:
                    kc_knots[clid] = kc_knots.get(clid, 0) + int(round(float(kvt)))
                except Exception:
                    pass
        cord_val = {}
        for cid, clid, tval in con.execute("SELECT CORD_ID, CLUSTER_ID, TOTAL_VALUE FROM knot_cluster"):
            vv = kc_knots.get(clid, 0)
            if vv == 0 and tval is not None:
                try:
                    vv = int(round(float(tval)))
                except Exception:
                    pass
            cord_val[cid] = cord_val.get(cid, 0) + vv
        for cls, lvl, cnt in con.execute(
            "SELECT UPPER(TRIM(COALESCE(CORD_CLASSIFICATION,''))), CORD_LEVEL, COUNT(*) "
            "FROM cord WHERE UPPER(TRIM(COALESCE(CORD_CLASSIFICATION,''))) IN ('T','M') GROUP BY 1,2"
        ):
            okr_t_levels[f"{cls}_level_{lvl}"] = int(cnt)
        for kh, cid, ordn, cls in con.execute(
            "SELECT km.OKR_NUM, c.CORD_ID, c.CORD_ORDINAL, UPPER(TRIM(COALESCE(c.CORD_CLASSIFICATION,''))) "
            "FROM cord c JOIN khipu_main km ON km.KHIPU_ID = c.KHIPU_ID "
            "WHERE c.CORD_LEVEL IN (-1, 0, 1) OR c.CORD_LEVEL IS NULL"
        ):
            if kh and ordn is not None and cls in ("T", "M"):
                okr_cls_ord_val[(kh, int(ordn), cord_val.get(cid, 0))].add(cls)
        con.close()

    # Índices de filas tipo=='t' y tipo=='m' por quipu en maestro_cuerdas.csv
    def build_aux_index(tipo_code):
        sub = cu_full[cu_full["tipo"] == tipo_code]
        by_gv = defaultdict(set)
        by_vl = defaultdict(set)
        by_v = defaultdict(set)
        for _, r in sub.iterrows():
            kh = r["kh_id"]
            if pd.isna(r["valor"]):
                continue
            v = int(round(float(r["valor"])))
            by_v[kh].add(v)
            if pd.notna(r["grupo"]):
                by_gv[kh].add((int(round(float(r["grupo"]))), v))
            if pd.notna(r["largo"]):
                by_vl[kh].add((v, round(float(r["largo"]), 2)))
        return by_gv, by_vl, by_v

    t_gv, t_vl, t_v = build_aux_index("t")
    m_gv, m_vl, m_v = build_aux_index("m")

    # Mapa rápido (kh_id, cuerda) -> atributos en maestro
    attr_map = {}
    for _, r in p_prim.iterrows():
        attr_map[(r["kh_id"], str(r["cuerda"]))] = (
            str(r["union"]).strip().upper() if pd.notna(r["union"]) else "",
            str(r["cord_classification"]).strip().upper() if pd.notna(r["cord_classification"]) else "",
            round(float(r["largo"]), 2) if pd.notna(r["largo"]) else None,
        )

    kh_arr = np.array(D["kh"])
    e_kh = kh_arr[D["e_q"]]
    conf = ~np.isin(e_kh, mod.MOTIVADORES)
    expuestos = pd.read_csv(AQUI / "quipus_expuestos_P08b.csv", dtype=str)["kh_id"].tolist()
    ex = np.isin(e_kh, expuestos)

    cats = []
    strict_T = np.zeros(len(e_kh), dtype=bool)
    loose_T = np.zeros(len(e_kh), dtype=bool)
    is_M = np.zeros(len(e_kh), dtype=bool)
    detalle_singletons = []

    for e in range(len(e_kh)):
        r = int(D["e_run"][e])
        c = int(D["start"][r])
        k = str(e_kh[e])
        cn = str(D["c_cuerda"][c])
        v = int(D["S"][r])
        gr = int(D["g"][r])
        un, ccls, lg = attr_map.get((k, cn), ("", "", None))
        pnum = int(cn[1:]) if cn.startswith("p") and cn[1:].isdigit() else None
        ocls_set = okr_cls_ord_val.get((k, pnum, v), set()) if pnum is not None else set()
        ocls = "T" if "T" in ocls_set else ("M" if "M" in ocls_set else "")

        hit_t_expl = (un == "T") or (ccls == "T") or (ocls == "T")
        hit_t_gem = ((gr, v) in t_gv[k]) or (lg is not None and (v, lg) in t_vl[k])
        hit_t_val = (v in t_v[k])
        hit_m = (ccls == "M") or (ocls == "M") or ((gr, v) in m_gv[k]) or (lg is not None and (v, lg) in m_vl[k])

        if hit_t_expl:
            cat = "TOP_CORD_T_EXPLICITO"
            strict_T[e] = True
            loose_T[e] = True
        elif hit_t_gem:
            cat = "TOP_CORD_T_GEMELO"
            strict_T[e] = True
            loose_T[e] = True
        elif hit_m:
            cat = "MARKER_M"
            is_M[e] = True
        elif hit_t_val:
            cat = "TOP_CORD_T_SOLO_VALOR"
            loose_T[e] = True
        else:
            cat = "PENDANT_P_PURO"
        cats.append(cat)
        detalle_singletons.append({
            "kh_id": k, "cuerda": cn, "grupo": gr, "valor": v, "largo": lg,
            "union": un, "okr_cls_ord": ocls, "cat": cat,
            "confirmatorio": bool(conf[e]),
            "H": bool(fl_o[e] & 3), "H_izq": bool(fl_o[e] & 1), "H_der": bool(fl_o[e] & 2),
            "H_ident": bool(fl_o[e] & 48), "H3": bool((km_o[e] & 0b111110) != 0),
        })

    cats_arr = np.array(cats)

    # 3) Correr M2 y M_grp exactamente con la misma semilla (20261204) y B = 10 000
    ss = np.random.SeedSequence(mod.SEMILLA)
    hijos = dict(zip(mod.HIJOS, ss.spawn(7)))
    fl_M2, km_M2, _ = mod.correr_nulo("M2", np.random.default_rng(hijos["M2"]), D, ST, mod.B)
    fl_Mg, km_Mg, _ = mod.correr_nulo("M_grp", np.random.default_rng(hijos["M_grp"]), D, ST, mod.B)

    def eval_subset(mask, bits=3):
        H_o = int(((fl_o & bits) != 0)[mask].sum())
        bl = 16 if bits == 48 else 1
        bd = 32 if bits == 48 else 2
        H_L = int(((fl_o & bl) != 0)[mask].sum())
        H_D = int(((fl_o & bd) != 0)[mask].sum())
        t_m2 = ((fl_M2 & bits) != 0)[:, mask].sum(axis=1)
        t_mg = ((fl_Mg & bits) != 0)[:, mask].sum(axis=1)
        p_m2 = float((np.sum(t_m2 >= H_o) + 1) / (len(t_m2) + 1))
        p_mg = float((np.sum(t_mg >= H_o) + 1) / (len(t_mg) + 1))
        E_m2 = float(t_m2.mean())
        E_mg = float(t_mg.mean())
        mE = max(E_m2, E_mg)
        dif = H_o - mE
        r1 = (dif >= 3) if mE < 2 else (H_o / mE >= 1.5 and dif >= 3)
        return {
            "N": int(mask.sum()),
            "T_obs": H_o, "H_izq": H_L, "H_der": H_D,
            "E_M2": round(E_m2, 4), "p_M2": round(p_m2, 6),
            "E_M_grp": round(E_mg, 4), "p_M_grp": round(p_mg, 6),
            "p_prim": round(max(p_m2, p_mg), 6),
            "razon_max_E": round(H_o / mE, 4) if mE > 0 else None,
            "dif_max_E": round(dif, 4),
            "cumple_R1": bool(r1),
        }

    def eval_h3(mask):
        H_o = int(((km_o & 0b111110) != 0)[mask].sum())
        t_m2 = ((km_M2 & 0b111110) != 0)[:, mask].sum(axis=1)
        t_mg = ((km_Mg & 0b111110) != 0)[:, mask].sum(axis=1)
        return {
            "N": int(mask.sum()), "T3_obs": H_o,
            "E_M2": round(float(t_m2.mean()), 4), "p_M2": round(float((np.sum(t_m2 >= H_o) + 1) / (len(t_m2) + 1)), 6),
            "E_M_grp": round(float(t_mg.mean()), 4), "p_M_grp": round(float((np.sum(t_mg >= H_o) + 1) / (len(t_mg) + 1)), 6),
        }

    ge20 = D["e_ge20"] == 1
    estratos_P08b1 = {
        "original_todos_conf": eval_subset(conf),
        "solo_TOP_CORD_T_estricto": eval_subset(conf & strict_T),
        "solo_TOP_CORD_T_amplio": eval_subset(conf & loose_T),
        "sin_T_estricto_con_M": eval_subset(conf & ~strict_T),
        "sin_T_estricto_sin_M_PENDANT_P_PURO": eval_subset(conf & ~strict_T & ~is_M),
        "sin_T_amplio_sin_M_PENDANT_P_PURO": eval_subset(conf & ~loose_T & ~is_M),
        "PENDANT_P_PURO_S_IDENT": eval_subset(conf & ~strict_T & ~is_M, bits=48),
        "PENDANT_P_PURO_S_EXP": eval_subset(conf & ~strict_T & ~is_M & ~ex),
    }

    estratos_P08b3 = {
        "original_todos_conf_ge20": eval_h3(conf & ge20),
        "solo_TOP_CORD_T_estricto_ge20": eval_h3(conf & ge20 & strict_T),
        "PENDANT_P_PURO_ge20": eval_h3(conf & ge20 & ~strict_T & ~is_M),
    }

    # Desglose por categoría en muestra confirmatoria y en motivadores
    def tabla_cats(is_conf):
        sub = [x for x in detalle_singletons if x["confirmatorio"] == is_conf]
        out = {}
        for cat in sorted(set(x["cat"] for x in sub)):
            xs = [x for x in sub if x["cat"] == cat]
            out[cat] = {
                "N": len(xs),
                "H": sum(x["H"] for x in xs),
                "H_izq": sum(x["H_izq"] for x in xs),
                "H_der": sum(x["H_der"] for x in xs),
                "H3": sum(x["H3"] for x in xs),
                "tasa_H": round(sum(x["H"] for x in xs) / len(xs), 4),
            }
        return out

    # 4) Recálculo de P08b.5 (por quipu) excluyendo singletons T y M
    pure_mask = conf & ~strict_T & ~is_M
    pure_by_q = defaultdict(list)
    for e in np.where(pure_mask)[0]:
        pure_by_q[int(D["e_q"][e])].append(int(e))

    # J_v por quipu (del CSV oficial de P08b)
    qp_df = pd.read_csv(AQUI / "quipus_P08b.csv")
    jv_map = dict(zip(qp_df["kh_id"], qp_df["J_v"]))

    k_pure_rows = []
    for q, es in sorted(pure_by_q.items()):
        kh = D["kh"][q]
        if len(es) >= 2 and jv_map.get(kh, 0) >= 4:
            e_idx = np.array(es)
            H_o = int(((fl_o & 3) != 0)[e_idx].sum())
            t_m2 = ((fl_M2 & 3) != 0)[:, e_idx].sum(axis=1)
            t_mg = ((fl_Mg & 3) != 0)[:, e_idx].sum(axis=1)
            p_m2 = float((np.sum(t_m2 >= H_o) + 1) / (len(t_m2) + 1))
            p_mg = float((np.sum(t_mg >= H_o) + 1) / (len(t_mg) + 1))
            pk = max(p_m2, p_mg)
            k_pure_rows.append({"kh_id": kh, "N_pure": len(es), "J_v": int(jv_map[kh]), "T1_pure": H_o,
                                "p_M2": round(p_m2, 6), "p_M_grp": round(p_mg, 6), "p_k": round(pk, 6)})
    pks = [r["p_k"] for r in k_pure_rows]
    qs = bh_qvalues(pks)
    for r, qv in zip(k_pure_rows, qs):
        r["q_BH"] = round(qv, 6)
    p_simes_pure = min([len(pks) * p / (i + 1) for i, p in enumerate(sorted(pks))]) if pks else 1.0
    n_bh_pure = sum(1 for r in k_pure_rows if r["q_BH"] < 0.05)

    # 5) Detalle de los 7 quipus confirmados de P08b.5 + 3 motivadores + KH0696 + aciertos P puros
    k7 = ["KH0055", "KH0079", "KH0109", "KH0217", "AS007", "KH0358", "KH0359"]
    desglose_k7 = {}
    for kh in k7:
        xs = [x for x in detalle_singletons if x["kh_id"] == kh]
        desglose_k7[kh] = {
            "total_elig": len(xs),
            "hits_tot": sum(x["H"] for x in xs),
            "hits_T_estricto": sum(x["H"] for x in xs if x["cat"] in ("TOP_CORD_T_EXPLICITO", "TOP_CORD_T_GEMELO")),
            "hits_P_puro": sum(x["H"] for x in xs if x["cat"] == "PENDANT_P_PURO"),
            "elig_P_puro": sum(1 for x in xs if x["cat"] == "PENDANT_P_PURO"),
            "lado_hits": {"izq": sum(x["H_izq"] for x in xs), "der": sum(x["H_der"] for x in xs)},
            "cats_hits": dict(Counter(x["cat"] for x in xs if x["H"])),
        }

    aciertos_no_T_estricto = [x for x in detalle_singletons if x["confirmatorio"] and x["H"] and x["cat"] not in ("TOP_CORD_T_EXPLICITO", "TOP_CORD_T_GEMELO")]
    motivadores_detalle = [x for x in detalle_singletons if not x["confirmatorio"]]

    # 6) KH0696.xlsx p32
    kh696_p32 = None
    if X696.exists():
        wb = openpyxl.load_workbook(X696, data_only=True)
        ws = wb["Cords"]
        headers = [ws.cell(1, j).value for j in range(1, ws.max_column + 1)]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row and str(row[0]).strip().lower() == "p32":
                kh696_p32 = {str(h): (None if v is None else str(v)) for h, v in zip(headers, row) if h is not None}
                break

    # 7) Desglose direccional de TOP_CORD_T (solo confirmatorios)
    t_hits_izq = sum(1 for x in detalle_singletons if x["confirmatorio"] and x["H_izq"] and x["cat"] in ("TOP_CORD_T_EXPLICITO", "TOP_CORD_T_GEMELO"))
    t_hits_der = sum(1 for x in detalle_singletons if x["confirmatorio"] and x["H_der"] and x["cat"] in ("TOP_CORD_T_EXPLICITO", "TOP_CORD_T_GEMELO"))
    t_hits_der_by_kh = dict(Counter(x["kh_id"] for x in detalle_singletons if x["confirmatorio"] and x["H_der"] and x["cat"] in ("TOP_CORD_T_EXPLICITO", "TOP_CORD_T_GEMELO")))

    res = {
        "tipo": "ANEXO_POSTHOC_AUDITORIA_T_M_P08b",
        "advertencia": "Análisis estrictamente post-hoc. No altera el veredicto congelado de P08b v1.1, pero condiciona de forma decisiva su interpretación sustantiva.",
        "insumos_sha256": {
            "maestro_cuerdas.csv": sha256(CM / "maestro_cuerdas.csv"),
            "singletons_P08b.csv": sha256(AQUI / "singletons_P08b.csv"),
            "khipu.db": sha256(OKR_DB) if OKR_DB.exists() else None,
            "KH0696.xlsx": sha256(X696) if X696.exists() else None,
        },
        "duplicacion_maestro": {
            "tipo_t_okr_rescate": dup_t,
            "tipo_m_okr_rescate": dup_m,
            "okr_cord_levels_T_M": okr_t_levels,
        },
        "clasificacion_confirmatorios_365": tabla_cats(True),
        "clasificacion_motivadores_14": tabla_cats(False),
        "P08b1_estratificado": estratos_P08b1,
        "P08b3_estratificado": estratos_P08b3,
        "P08b5_solo_PENDANT_P_PURO": {
            "K_pure": len(k_pure_rows),
            "p_Simes_pure": round(float(p_simes_pure), 6),
            "n_confirmados_BH_lt_005": n_bh_pure,
            "top_5": sorted(k_pure_rows, key=lambda r: r["p_k"])[:5],
        },
        "desglose_7_confirmados_P08b5": desglose_k7,
        "aciertos_conf_no_T_estricto": aciertos_no_T_estricto,
        "motivadores_maestro_14": motivadores_detalle,
        "KH0696_p32_nota_fisica": kh696_p32,
        "direccionalidad_TOP_CORD_T_conf": {
            "hits_izq": t_hits_izq,
            "hits_der": t_hits_der,
            "hits_der_por_quipu": t_hits_der_by_kh,
        },
        "tiempo_s": round(time.time() - t0, 1),
    }

    OUT_JSON.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "duplicacion_t": dup_t,
        "duplicacion_m": dup_m,
        "clasificacion_365": res["clasificacion_confirmatorios_365"],
        "P08b1": estratos_P08b1,
        "P08b3": estratos_P08b3,
        "P08b5_pure": res["P08b5_solo_PENDANT_P_PURO"],
        "dir_T": res["direccionalidad_TOP_CORD_T_conf"],
        "n_aciertos_no_T_estricto": len(aciertos_no_T_estricto),
    }, indent=2, ensure_ascii=False))
    print(f"Escrito: {OUT_JSON} ({res['tiempo_s']} s)")


if __name__ == "__main__":
    main()
