#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""00_compuerta_P09.py — Compuerta estrictamente CIEGA para P09 (Micro-codificación física OKR).

Mide SOLO cobertura, tamaños muestrales, estratos por CREATED_BY / sitio / tipo de nudo,
y estructura de subsidiarias/fibra — SIN calcular ninguna correlación ni contraste entre
dirección de nudos (S/Z), fibra o ATTACH_POS y los valores, colores o sumas.
"""
import hashlib, json, sqlite3
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
OKR_DB = RAIZ / "data/external/open-khipu-repository/data/khipu.db"
CM = RAIZ / "analisis/36_corpus_maestro"
OUT = Path(__file__).resolve().parent / "compuerta_P09.json"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    con = sqlite3.connect(f"file:{OKR_DB}?mode=ro", uri=True)

    # 1. Knot direction coverage by knot TYPE_CODE and CREATED_BY (BLIND: no values/colors/R-V)
    k_by_type = con.execute("""
        SELECT COALESCE(k.TYPE_CODE,''), COALESCE(k.DIRECTION,''), COUNT(*)
        FROM knot k GROUP BY 1,2 ORDER BY 3 DESC
    """).fetchall()

    # Khipus with >=2 S and >=2 Z knots, and single cords with >=1 S and >=1 Z
    q_mixed_dir = con.execute("""
        SELECT km.OKR_NUM, COALESCE(km.CREATED_BY,'SIN_DATO'),
               SUM(CASE WHEN k.DIRECTION='S' THEN 1 ELSE 0 END) as nS,
               SUM(CASE WHEN k.DIRECTION='Z' THEN 1 ELSE 0 END) as nZ
        FROM knot k
        JOIN cord c ON c.CORD_ID = k.CORD_ID
        JOIN khipu_main km ON km.KHIPU_ID = c.KHIPU_ID
        WHERE k.DIRECTION IN ('S','Z') AND km.OKR_NUM IS NOT NULL AND km.OKR_NUM != ''
        GROUP BY km.OKR_NUM
        HAVING nS >= 2 AND nZ >= 2
    """).fetchall()

    # Khipus with >=5 S-knots and >=5 Z-knots AND >=2 S-twist and >=2 Z-twist cords (for P09.1 twist-controlled test)
    q_dir_and_rv = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT c.KHIPU_ID
            FROM cord c
            JOIN knot k ON k.CORD_ID = c.CORD_ID
            WHERE k.DIRECTION IN ('S','Z') AND c.ATTACHMENT_TYPE IN ('R','V') AND c.CORD_LEVEL = 1
            GROUP BY c.KHIPU_ID
            HAVING COUNT(DISTINCT k.DIRECTION) = 2 AND COUNT(DISTINCT c.ATTACHMENT_TYPE) = 2
        )
    """).fetchone()[0]

    # Single cords with >=2 knot clusters where BOTH S and Z occur on the SAME cord (P09.2)
    c_switches = con.execute("""
        SELECT COUNT(*), COUNT(DISTINCT c.KHIPU_ID)
        FROM (
            SELECT k.CORD_ID
            FROM knot k
            WHERE k.DIRECTION IN ('S','Z')
            GROUP BY k.CORD_ID
            HAVING COUNT(DISTINCT k.DIRECTION) = 2
        ) x
        JOIN cord c ON c.CORD_ID = x.CORD_ID
    """).fetchone()

    # Same-type switches (both S and Z within the SAME TYPE_CODE on the same cord, e.g., two S-type knots with opposite S/Z dir!)
    c_same_type_switches = con.execute("""
        SELECT k.TYPE_CODE, COUNT(*) as n_cords, COUNT(DISTINCT c.KHIPU_ID) as n_khipus
        FROM (
            SELECT CORD_ID, TYPE_CODE
            FROM knot
            WHERE DIRECTION IN ('S','Z') AND TYPE_CODE IN ('S','L','E')
            GROUP BY CORD_ID, TYPE_CODE
            HAVING COUNT(DISTINCT DIRECTION) = 2
        ) k
        JOIN cord c ON c.CORD_ID = k.CORD_ID
        GROUP BY k.TYPE_CODE
    """).fetchall()

    # 2. ATTACH_POS coverage for level-2 subsidiaries whose parent ALSO has >=1 knot_cluster START_POS (P09.3)
    sub_geom = con.execute("""
        SELECT COUNT(*) as n_subs, COUNT(DISTINCT s.KHIPU_ID) as n_khipus
        FROM cord s
        JOIN cord p ON p.CORD_ID = s.PENDANT_FROM
        WHERE s.CORD_LEVEL = 2
          AND s.ATTACH_POS IS NOT NULL AND CAST(s.ATTACH_POS AS REAL) > 0
          AND EXISTS (SELECT 1 FROM knot_cluster kc WHERE kc.CORD_ID = p.CORD_ID AND kc.START_POS IS NOT NULL AND kc.START_POS > 0)
    """).fetchone()

    # Khipus with >=10 such subsidiaries (informative for within-khipu height tests)
    q_sub_ge10 = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT s.KHIPU_ID, COUNT(*) as n
            FROM cord s
            JOIN cord p ON p.CORD_ID = s.PENDANT_FROM
            WHERE s.CORD_LEVEL = 2
              AND s.ATTACH_POS IS NOT NULL AND CAST(s.ATTACH_POS AS REAL) > 0
              AND EXISTS (SELECT 1 FROM knot_cluster kc WHERE kc.CORD_ID = p.CORD_ID AND kc.START_POS IS NOT NULL AND kc.START_POS > 0)
            GROUP BY s.KHIPU_ID
            HAVING n >= 10
        )
    """).fetchone()[0]

    # 3. FIBER coverage (cotton vs camelid/hair, P09.4)
    # Cotton = CN, CC; Camelid/Wool/Hair = W, CL, H, V, AH
    q_mixed_fiber = con.execute("""
        SELECT km.OKR_NUM, COALESCE(km.CREATED_BY,'SIN_DATO'), COALESCE(km.PROVENANCE,''),
               SUM(CASE WHEN UPPER(TRIM(c.FIBER)) IN ('CN','CC') THEN 1 ELSE 0 END) as n_cot,
               SUM(CASE WHEN UPPER(TRIM(c.FIBER)) IN ('W','CL','H','V','AH') THEN 1 ELSE 0 END) as n_cam
        FROM cord c JOIN khipu_main km ON km.KHIPU_ID = c.KHIPU_ID
        WHERE c.CORD_LEVEL = 1
        GROUP BY km.OKR_NUM
        HAVING n_cot >= 2 AND n_cam >= 2
    """).fetchall()

    # 4. THICKNESS & TWIST_ANGLE coverage (P09.5)
    geom_cov = con.execute("""
        SELECT COUNT(*) as n_p1,
               SUM(CASE WHEN THICKNESS IS NOT NULL AND CAST(THICKNESS AS REAL) > 0 THEN 1 ELSE 0 END) as has_thick,
               SUM(CASE WHEN TWIST_ANGLE IS NOT NULL AND CAST(TWIST_ANGLE AS REAL) > 0 THEN 1 ELSE 0 END) as has_ang,
               SUM(CASE WHEN TWIST IN ('S','Z') THEN 1 ELSE 0 END) as has_twist
        FROM cord WHERE CORD_LEVEL = 1
    """).fetchone()

    # Check CREATED_BY distribution of mixed S/Z khipus
    cb_dist = {}
    for _, cb, _, _ in q_mixed_dir:
        cb_dist[cb] = cb_dist.get(cb, 0) + 1

    res = {
        "ciego_a_resultados": True,
        "insumos_sha256": {
            "khipu.db": sha256(OKR_DB),
            "maestro_cuerdas.csv": sha256(CM / "maestro_cuerdas.csv"),
        },
        "nudos_por_tipo_y_direccion": [
            {"tipo": t, "dir": d, "n": n} for t, d, n in k_by_type[:20]
        ],
        "quipus_nudos_S_y_Z_ge2": len(q_mixed_dir),
        "quipus_nudos_S_y_Z_por_created_by": dict(sorted(cb_dist.items(), key=lambda x: -x[1])),
        "quipus_mixtos_dir_y_RV": q_dir_and_rv,
        "cuerdas_con_S_y_Z_simultaneos": {"cuerdas": c_switches[0], "quipus": c_switches[1]},
        "cuerdas_cambio_mismo_tipo_nudo": [
            {"tipo_nudo": t, "cuerdas": nc, "quipus": nq} for t, nc, nq in c_same_type_switches
        ],
        "subsidiarias_con_ATTACH_POS_y_padre_anudado": {
            "subsidiarias": sub_geom[0], "quipus": sub_geom[1], "quipus_ge10_subs": q_sub_ge10
        },
        "quipus_fibra_mixta_algodon_camelido_ge2": {
            "n_quipus": len(q_mixed_fiber),
            "lista_ciega": [{"kh": r[0], "created_by": r[1], "prov": r[2], "n_cot": r[3], "n_cam": r[4]} for r in q_mixed_fiber],
        },
        "cobertura_nivel1_grosor_angulo_torsion": {
            "total_nivel1": geom_cov[0], "con_grosor": geom_cov[1],
            "con_angulo": geom_cov[2], "con_torsion_SZ": geom_cov[3],
        },
    }
    OUT.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    con.close()


if __name__ == "__main__":
    main()
