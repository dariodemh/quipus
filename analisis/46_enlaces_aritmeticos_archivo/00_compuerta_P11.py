#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""00_compuerta_P11.py — Compuerta ciega compartida para P11 v1.1 (B1, B8, R3, R5, R6).

Define una única fuente de verdad (`build_p11_universe`) importada por `01_ejecutar_P11.py`,
garantizando 100 % de identidad en los denominadores m1, m2, m3 y exclusiones:
  - Excluye Inkawasi, Puruchuco y explícitamente KH0304 (UR067).
  - Excluye duplicados_excluidos_P07b.csv, copia_valor_conocida==1, TODOS los pares de
    analisis/33_estematica/pares_copia.csv, UR118~UR119 y toda la serie UR053A~E.
  - Usa la deduplicación 1:1 congelada de T y M (`dedup_T_M_P10.csv`).
"""
import hashlib
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
CM = RAIZ / "analisis/36_corpus_maestro"
D42 = RAIZ / "analisis/42_plantillas_intra_archivo"
D45 = RAIZ / "analisis/45_contabilidad_matricial_y_T"
COPIAS_CSV = RAIZ / "analisis/33_estematica/pares_copia.csv"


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


def build_p11_universe():
    mq = pd.read_csv(CM / "maestro_quipus.csv", low_memory=False)
    cu = pd.read_csv(CM / "maestro_cuerdas.csv", low_memory=False)
    arch = pd.read_csv(D42 / "archivos_P07b.csv")
    pares = pd.read_csv(D42 / "pares_P07b.csv")
    dups = pd.read_csv(D42 / "duplicados_excluidos_P07b.csv")
    dedup = pd.read_csv(D45 / "dedup_T_M_P10.csv")

    # Mapa alias -> kh_id para resolver pares_copia.csv y series UR053 / UR118-119
    alias2kh = {}
    for r in mq.itertuples(index=False):
        kh = str(r.kh_id).strip()
        alias2kh[kh] = kh
        for col in ("kfg_id", "ur_id", "as_id"):
            val = getattr(r, col, "")
            if pd.notna(val) and str(val).strip():
                for tok in str(val).replace("/", ",").split(","):
                    t = tok.strip()
                    if t:
                        alias2kh[t] = kh

    # 1) Quipus de control conocidos (Inkawasi + Puruchuco + explícito KH0304/UR067, R3)
    prov = mq.set_index("kh_id")["procedencia"].fillna("").str.lower().to_dict()
    mus = mq.set_index("kh_id")["museo"].fillna("").str.lower().to_dict()
    known_ctrl = {
        kh for kh in mq["kh_id"]
        if ("incahuasi" in prov[kh] or "inkawasi" in prov[kh] or "incahuasi" in mus[kh]
            or "puruchuco" in prov[kh] or "puruchuco" in mus[kh])
    } | {"KH0304"}

    # 2) Pares excluidos a priori (B1): duplicados P07b + copia_valor_conocida + pares_copia.csv + UR118~UR119 + UR053A~E
    excl_pairs = {tuple(sorted((str(r["kh_A"]), str(r["kh_B"])))) for _, r in dups.iterrows()}
    if "copia_valor_conocida" in pares.columns:
        for _, r in pares[pares["copia_valor_conocida"] == 1].iterrows():
            excl_pairs.add(tuple(sorted((str(r["kh_A"]), str(r["kh_B"])))))
    if COPIAS_CSV.exists():
        cp = pd.read_csv(COPIAS_CSV)
        c1, c2 = cp.columns[0], cp.columns[1]
        for _, r in cp.iterrows():
            ka = alias2kh.get(str(r[c1]).strip())
            kb = alias2kh.get(str(r[c2]).strip())
            if ka and kb and ka != kb:
                excl_pairs.add(tuple(sorted((ka, kb))))
    # UR118~UR119
    if "UR118" in alias2kh and "UR119" in alias2kh:
        excl_pairs.add(tuple(sorted((alias2kh["UR118"], alias2kh["UR119"]))))
    # Toda la serie UR053A..E
    ur53 = [alias2kh[k] for k in ("UR053A", "UR053B", "UR053C", "UR053D", "UR053E") if k in alias2kh]
    for a, b in combinations(sorted(set(ur53)), 2):
        excl_pairs.add((a, b))

    # 3) Retirar T y M 1:1 congelados (dedup_T_M_P10.csv) de colgantes primarios p
    tm_keys = set(zip(dedup["kh_id"].astype(str), dedup["orden"].astype(int)))
    p0 = cu[(cu["nivel"] == 0) & (cu["tipo"] == "p")].sort_values(["kh_id", "orden"]).copy()
    keep = [((str(r.kh_id), int(r.orden)) not in tm_keys) for r in p0.itertuples(index=False)]
    p0 = p0[keep].copy()
    p0["v_int"] = pd.to_numeric(p0["valor"], errors="coerce").fillna(0).round().astype(int)
    p0["g_num"] = pd.to_numeric(p0["grupo"], errors="coerce")

    # 4) Cache por quipu + pesos calibrados sobre la UNIÓN de colgantes >= 10 y sumas de grupo >= 10 (R1)
    raw_cache = {}
    union_vals = []
    for kh, df in p0.groupby("kh_id", sort=True):
        vals = df["v_int"].to_numpy(dtype=np.int64)
        garr = df["g_num"].to_numpy()
        cls = np.array([clase_dig(int(v)) for v in vals], dtype=np.int64)
        m2_st = [np.where(cls == c)[0] for c in range(5) if (cls == c).sum() > 1]

        g_idx_strict = []  # >=2 cuerdas y >=2 positivos (para P11.1)
        g_sums_strict = []
        g_idx_all1 = []    # >=1 positivo y suma >= 10 (para P11.3 Vista G, incluye UR273A)
        g_sums_all1 = []
        g_blocks_b = []    # bloques de colgantes por grupo (para M_grp de B en P11.1)
        for g in sorted(set(x for x in garr if not np.isnan(x))):
            idx = np.where(garr == g)[0]
            vv = vals[idx]
            g_blocks_b.append(idx)
            s = int(vv.sum())
            if len(idx) >= 2 and (vv > 0).sum() >= 2:
                g_idx_strict.append(idx)
                if s >= 10:
                    g_sums_strict.append(s)
            if (vv > 0).sum() >= 1 and s >= 10:
                g_idx_all1.append(idx)
                g_sums_all1.append(s)
        v10 = vals[vals >= 10]
        union_vals.extend(v10.tolist())
        union_vals.extend(g_sums_strict)
        raw_cache[kh] = {
            "vals": vals, "m2_st": m2_st, "g_blocks_b": g_blocks_b,
            "g_idx": g_idx_strict, "g_sums": np.array(g_sums_strict, dtype=np.int64),
            "g_sums_all1": np.array(g_sums_all1, dtype=np.int64),
            "v10": v10, "n_pos": int((vals > 0).sum()),
        }

    vcnt = Counter(union_vals)
    N_u = len(union_vals) + 1000.0

    def val_weight(v: int) -> float:
        return float(-math.log2((vcnt.get(int(v), 0) + 1.0) / N_u))

    for kh, e in raw_cache.items():
        e["g_w"] = np.array([val_weight(v) for v in e["g_sums"]], dtype=np.float64)

    # 5) Pares únicos intra-archivo (prefiriendo LOTE sobre PROC) excluyendo known_ctrl y excl_pairs
    u_pairs = {}
    for _, r in pares.iterrows():
        pair = tuple(sorted((str(r["kh_A"]), str(r["kh_B"]))))
        if pair in excl_pairs or pair[0] in known_ctrl or pair[1] in known_ctrl:
            continue
        niv = str(r["nivel"])
        if pair not in u_pairs or (niv == "LOTE" and u_pairs[pair] != "LOTE"):
            u_pairs[pair] = niv

    # Listas exactas confirmatorias (m1, m2, m3)
    pairs_1 = [
        (ka, kb, niv) for (ka, kb), niv in sorted(u_pairs.items())
        if ka in raw_cache and kb in raw_cache and (
            (len(raw_cache[ka]["g_sums"]) >= 5 and len(raw_cache[kb]["v10"]) >= 5)
            or (len(raw_cache[kb]["g_sums"]) >= 5 and len(raw_cache[ka]["v10"]) >= 5)
        )
    ]
    pairs_2 = [
        (ka, kb, niv) for (ka, kb), niv in sorted(u_pairs.items())
        if ka in raw_cache and kb in raw_cache and raw_cache[ka]["n_pos"] >= 10 and raw_cache[kb]["n_pos"] >= 10
    ]

    units = defaultdict(set)
    unit_niv = {}
    for _, r in arch.iterrows():
        u = str(r["unidad_archivo"])
        units[u].add(str(r["kh_id"]))
        unit_niv[u] = str(r["nivel"])

    triples_3 = []
    seen_tri = set()
    units_gt25 = []
    for u, mems in sorted(units.items()):
        if unit_niv[u] not in ("LOTE", "PROC"):
            continue
        elig = sorted(
            k for k in mems
            if k in raw_cache and k not in known_ctrl
            and (len(raw_cache[k]["g_sums_all1"]) >= 4 or raw_cache[k]["n_pos"] >= 6)
        )
        if len(elig) > 25:
            units_gt25.append({"unidad": u, "nivel": unit_niv[u], "n_elig": len(elig)})
            continue
        if len(elig) < 3:
            continue
        for tri in combinations(elig, 3):
            if tri in seen_tri:
                continue
            # Excluir tríos que contengan algún par excluido (copia/duplicado)
            if (tri[0], tri[1]) in excl_pairs or (tri[0], tri[2]) in excl_pairs or (tri[1], tri[2]) in excl_pairs:
                continue
            seen_tri.add(tri)
            triples_3.append((u, unit_niv[u], tri))

    return {
        "mq": mq, "alias2kh": alias2kh, "known_ctrl": known_ctrl, "excl_pairs": excl_pairs,
        "cache": raw_cache, "val_weight": val_weight, "u_pairs": u_pairs,
        "pairs_1": pairs_1, "pairs_2": pairs_2, "triples_3": triples_3, "units_gt25": units_gt25,
    }


def main():
    U = build_p11_universe()
    res = {
        "ciego_a_sumas": True,
        "insumos_sha256": {
            "maestro_quipus.csv": sha256(CM / "maestro_quipus.csv"),
            "maestro_cuerdas.csv": sha256(CM / "maestro_cuerdas.csv"),
            "archivos_P07b.csv": sha256(D42 / "archivos_P07b.csv"),
            "pares_P07b.csv": sha256(D42 / "pares_P07b.csv"),
            "dedup_T_M_P10.csv": sha256(D45 / "dedup_T_M_P10.csv"),
            "pares_copia.csv": sha256(COPIAS_CSV),
        },
        "quipus_control_excluidos": len(U["known_ctrl"]),
        "pares_excluidos_copias_dups_vistos": len(U["excl_pairs"]),
        "pares_unicos_conf_base": len(U["u_pairs"]),
        "P11_1_m1": len(U["pairs_1"]),
        "P11_1_por_nivel": dict(Counter(x[2] for x in U["pairs_1"])),
        "P11_2_m2": len(U["pairs_2"]),
        "P11_2_por_nivel": dict(Counter(x[2] for x in U["pairs_2"])),
        "P11_3_m3": len(U["triples_3"]),
        "P11_3_unidades_excluidas_gt25": U["units_gt25"],
    }
    out_p = AQUI / "compuerta_P11.json"
    out_p.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
