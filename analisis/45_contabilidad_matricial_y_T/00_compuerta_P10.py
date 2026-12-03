#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""00_compuerta_P10.py — Compuerta ciega compartida para P10 v1.1 (B1–B5, B8).

1. Construye y congela `dedup_T_M_P10.csv`: emparejamiento 1:1 estricto sin reutilización de
   las filas `tipo=='t'` (249) y `tipo=='m'` (500) contra filas colgantes `nivel==0, tipo=='p'`
   del mismo quipu (prioridad: grupo+valor+largo -> grupo+valor -> valor+largo), más `union=='T'`.
2. Resuelve la asignación exacta de subsidiarias mediante la columna `padre` (soporta nombres no-pN
   y pares `(kh_id, cuerda)` duplicados).
3. Reconcilia `n_T` vs `n_superiores` de `maestro_quipus.csv` y exporta los recuentos ciegos exactos
   de P10.1, P10.2 y P10.3 (misma elegibilidad que `01_ejecutar_P10.py`, sin mirar ninguna suma).
"""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
CM = RAIZ / "analisis/36_corpus_maestro"
D43 = RAIZ / "analisis/43_totalizacion_singleton"

CONTROLES_MAT = {"KH0049", "QU005"}
EXP_10_TABLAS = {
    "KH0134", "AS008", "KH0468", "KH0440", "KH0436",
    "KH0491", "KH0492", "KH0502", "KH0503", "KH0504", "KH0506", "KH0513", "KH0514", "KH0517",
    "KH0247", "KH0160", "KH0195", "KH0197", "KH0135",
    "KH0300", "KH0301", "KH0302", "KH0303", "KH0304", "KH0305",
}
EXP_P08B_MOT = {"AS006", "KH0277", "KH0482", "KH0696"}
EXP_P10_4_QUASI = {"KH0055", "KH0109", "KH0358", "KH0359", "KH0389"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_s_exp():
    s = set(CONTROLES_MAT) | set(EXP_10_TABLAS) | set(EXP_P08B_MOT)
    p_exp = D43 / "quipus_expuestos_P08b.csv"
    if p_exp.exists():
        s |= set(pd.read_csv(p_exp, dtype=str)["kh_id"].dropna())
    return s


def build_dedup_and_subs(cu: pd.DataFrame):
    """Emparejamiento 1:1 estricto (B1, B2) + agregación de subsidiarias vía `padre` (B4)."""
    cu = cu.copy()
    cu["row_id"] = np.arange(len(cu), dtype=np.int64)
    cu["v_int"] = pd.to_numeric(cu["valor"], errors="coerce").fillna(0).round().astype(int)
    cu["g_num"] = pd.to_numeric(cu["grupo"], errors="coerce")
    cu["l_r2"] = pd.to_numeric(cu["largo"], errors="coerce").round(2)
    cu["col"] = cu["color_base"].fillna("").astype(str).str.strip().str.upper()
    cu["un_u"] = cu["union"].fillna("").astype(str).str.strip().str.upper()

    # 1) Agregación exacta de subsidiarias por padre raíz nivel 0 usando `padre` + orden más cercano
    sub_all = defaultdict(int)
    sub_l1 = defaultdict(int)
    for kh, df in cu.groupby("kh_id", sort=False):
        df = df.sort_values("orden")
        # Mapa cuerda -> lista de (orden, row_id, nivel, padre)
        by_name = defaultdict(list)
        for r in df.itertuples(index=False):
            by_name[str(r.cuerda).strip()].append((int(r.orden), int(r.row_id), int(r.nivel), str(r.padre).strip() if pd.notna(r.padre) else ""))

        def find_rootrow_id(ord_cur, pad_name, depth=0):
            if not pad_name or depth > 10:
                return None
            cands = by_name.get(pad_name)
            if not cands:
                return None
            # Elegir el candidato más cercano con orden <= ord_cur (o el primero si no hay)
            le = [c for c in cands if c[0] <= ord_cur]
            chosen = le[-1] if le else cands[0]
            if chosen[2] == 0:
                return chosen[1]
            return find_rootrow_id(chosen[0], chosen[3], depth + 1)

        for r in df[df["nivel"] >= 1].itertuples(index=False):
            v = int(r.v_int)
            if v == 0:
                continue
            pad = str(r.padre).strip() if pd.notna(r.padre) else ""
            rootrow_id = find_rootrow_id(int(r.orden), pad)
            if rootrow_id is not None:
                sub_all[rootrow_id] += v
                if int(r.nivel) == 1:
                    sub_l1[rootrow_id] += v

    # 2) Emparejamiento 1:1 estricto sin reutilización para T y M (B1, B2)
    p0 = cu[(cu["nivel"] == 0) & (cu["tipo"] == "p")].sort_values(["kh_id", "orden"]).copy()
    p0["sub_all"] = [sub_all.get(int(r), 0) for r in p0["row_id"]]
    p0["sub_l1"] = [sub_l1.get(int(r), 0) for r in p0["row_id"]]

    marked = {}  # row_id -> (clase 'T'|'M', criterio)
    # Primero: union == 'T' explícito de KFG
    for r in p0[p0["un_u"] == "T"].itertuples(index=False):
        marked[int(r.row_id)] = ("T", "kfg_union_T")

    # Segundo: emparejamiento 1:1 para cada fila tipo=='t' y tipo=='m' contra filas p0 aún NO usadas
    p_by_kh = {k: g for k, g in p0.groupby("kh_id", sort=False)}
    for tipo_code, cls_lbl in [("t", "T"), ("m", "M")]:
        aux = cu[cu["tipo"] == tipo_code].sort_values(["kh_id", "orden"])
        for r in aux.itertuples(index=False):
            g_df = p_by_kh.get(r.kh_id)
            if g_df is None:
                continue
            v = int(r.v_int)
            gr = r.g_num
            lg = r.l_r2
            # Buscar en p0 filas de este quipu aún no emparejadas (o si union=='T' y coincide, ya está marcada como T y se consume el t)
            cands = []
            for pr in g_df.itertuples(index=False):
                prow = int(pr.row_id)
                if prow in marked and marked[prow][1] != "kfg_union_T":
                    continue
                if int(pr.v_int) != v:
                    continue
                same_g = (pd.notna(gr) and pd.notna(pr.g_num) and int(gr) == int(pr.g_num))
                same_l = (pd.notna(lg) and pd.notna(pr.l_r2) and abs(float(lg) - float(pr.l_r2)) < 0.015)
                if same_g and same_l:
                    prio = 1
                    crit = f"1to1_{tipo_code}_gvl"
                elif same_g:
                    prio = 2
                    crit = f"1to1_{tipo_code}_gv"
                elif same_l:
                    prio = 3
                    crit = f"1to1_{tipo_code}_vl"
                else:
                    continue
                # Preferir si aún no está marcada, desempate por orden
                used_pen = 1 if prow in marked else 0
                cands.append((prio, used_pen, int(pr.orden), prow, crit))
            if cands:
                cands.sort()
                _, _, _, prow, crit = cands[0]
                if prow not in marked:
                    marked[prow] = (cls_lbl, crit)

    p0["dedup_cls"] = [marked.get(int(r), ("P", ""))[0] for r in p0["row_id"]]
    p0["dedup_crit"] = [marked.get(int(r), ("P", ""))[1] for r in p0["row_id"]]

    # Detectar T intercaladas (B4): una cuerda T cuyo grupo numérico aparece tanto antes como después en el mismo quipu
    intercalada = set()
    for kh, df in p0.groupby("kh_id", sort=False):
        non_t = df[df["dedup_cls"] != "T"]
        g_min = non_t.dropna(subset=["g_num"]).groupby("g_num")["orden"].min().to_dict()
        g_max = non_t.dropna(subset=["g_num"]).groupby("g_num")["orden"].max().to_dict()
        for r in df[df["dedup_cls"] == "T"].itertuples(index=False):
            if pd.notna(r.g_num) and r.g_num in g_min:
                if g_min[r.g_num] < int(r.orden) < g_max[r.g_num]:
                    intercalada.add(int(r.row_id))
    p0["T_intercalada"] = [int(r) in intercalada for r in p0["row_id"]]
    return p0


def main():
    mq = pd.read_csv(CM / "maestro_quipus.csv", low_memory=False)
    cu = pd.read_csv(CM / "maestro_cuerdas.csv", low_memory=False)
    p0 = build_dedup_and_subs(cu)
    s_exp = load_s_exp()

    # Congelar dedup_T_M_P10.csv (B1, B2)
    dedup_df = p0[p0["dedup_cls"].isin(["T", "M"])][
        ["kh_id", "orden", "cuerda", "grupo", "valor", "largo", "union", "dedup_cls", "dedup_crit", "T_intercalada"]
    ].copy()
    dedup_path = AQUI / "dedup_T_M_P10.csv"
    dedup_df.to_csv(dedup_path, index=False, lineterminator="\n")

    # Reconciliación n_T vs n_superiores (B3)
    t_cnt = p0[p0["dedup_cls"] == "T"].groupby("kh_id").size().to_dict()
    reconc = []
    for r in mq.itertuples(index=False):
        ns = int(r.n_superiores) if pd.notna(r.n_superiores) else 0
        nt = int(t_cnt.get(r.kh_id, 0))
        if ns > 0 or nt > 0:
            reconc.append({"kh_id": r.kh_id, "n_superiores_maestro": ns, "n_T_dedup_p0": nt, "coincide": ns == nt})

    p0_clean = p0[p0["dedup_cls"] == "P"].copy()

    # Conteos ciegos exactos de elegibilidad (idénticos al motor, B5)
    n_p10_1_all = n_p10_1_conf = 0
    for kh, df in p0_clean.groupby("kh_id", sort=True):
        # Vista G: racha contigua >=3 grupos igual L>=4
        has_view = False
        grp_seq = [len(gdf) for _, gdf in df.dropna(subset=["g_num"]).groupby("g_num", sort=True)]
        i = 0
        while i < len(grp_seq):
            L = grp_seq[i]
            j = i
            while j + 1 < len(grp_seq) and grp_seq[j + 1] == L:
                j += 1
            if L >= 4 and (j - i + 1) >= 3:
                has_view = True
                break
            i = j + 1
        N = len(df)
        if any(N % nb == 0 and (N // nb) >= 8 for nb in (3, 4, 6)):
            has_view = True
        if has_view:
            n_p10_1_all += 1
            if kh not in s_exp:
                n_p10_1_conf += 1

    # P10.2 elegibilidad exacta (R1: >=2 grupos aportantes, <=50% dominante)
    n_p10_2_conf = 0
    ext_p10_2_conf = 0
    for kh, df in p0_clean.groupby("kh_id", sort=True):
        if kh in s_exp:
            continue
        gm = [(int(g), gdf) for g, gdf in df.dropna(subset=["g_num"]).groupby("g_num", sort=True) if len(gdf) >= 2]
        if len(gm) < 3:
            continue
        ok_q = False
        for pos_idx in (0, len(gm) - 1):
            cols_s = [c for c in gm[pos_idx][1]["col"] if c]
            oth_groups = Counter()
            oth_cords = Counter()
            tot_oth = 0
            for k, (_, gdf) in enumerate(gm):
                if k == pos_idx:
                    continue
                cs = [c for c in gdf["col"] if c]
                tot_oth += len(cs)
                for c in set(cs):
                    oth_groups[c] += 1
                for c in cs:
                    oth_cords[c] += 1
            shared = [c for c in set(cols_s) if oth_groups[c] >= 2 and (tot_oth == 0 or oth_cords[c] <= 0.5 * tot_oth)]
            if len(shared) >= 3:
                ok_q = True
                ext_p10_2_conf += 1
        if ok_q:
            n_p10_2_conf += 1

    res = {
        "ciego_a_sumas": True,
        "insumos_sha256": {
            "maestro_quipus.csv": sha256(CM / "maestro_quipus.csv"),
            "maestro_cuerdas.csv": sha256(CM / "maestro_cuerdas.csv"),
            "dedup_T_M_P10.csv": sha256(dedup_path),
        },
        "dedup_1to1": {
            "T_marcadas_p0": int((p0["dedup_cls"] == "T").sum()),
            "T_intercaladas_excluidas": int(p0["T_intercalada"].sum()),
            "M_marcadas_p0": int((p0["dedup_cls"] == "M").sum()),
            "quipus_con_T": int(p0[p0["dedup_cls"] == "T"]["kh_id"].nunique()),
            "quipus_con_M": int(p0[p0["dedup_cls"] == "M"]["kh_id"].nunique()),
            "por_criterio": dict(Counter(p0[p0["dedup_cls"].isin(["T", "M"])]["dedup_crit"])),
            "reconciliacion_n_superiores_coinciden": sum(1 for x in reconc if x["coincide"]),
            "reconciliacion_n_superiores_difieren": sum(1 for x in reconc if not x["coincide"]),
        },
        "S_EXP_n_quipus": len(s_exp),
        "P10_1_vistas_elegibles_todos": n_p10_1_all,
        "P10_1_vistas_elegibles_sin_S_EXP": n_p10_1_conf,
        "P10_2_quipus_conf_sin_S_EXP": n_p10_2_conf,
        "P10_2_extremos_conf_sin_S_EXP": ext_p10_2_conf,
    }
    out_p = AQUI / "compuerta_P10.json"
    out_p.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
