"""P08b v1.1 — Compuerta ciega a sumas.

Lee solo metadatos y el esqueleto de grupos (grupo, nivel, tipo, orden y si
valor > 0 / valor >= 10). NO calcula ninguna suma de grupo ni ninguna igualdad.
Salidas: compuerta_P08b.json, quipus_expuestos_P08b.csv, trazas/00_compuerta.log
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
CM = RAIZ / "36_corpus_maestro"
INSUMOS = {
    "maestro_quipus.csv": "39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0",
    "maestro_cuerdas.csv": "52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f",
}
MOTIVADORES = ["AS006", "KH0277", "KH0482", "KH0696"]
EXPUESTOS = (
    [("KH0123", "P08 §5.1: p175 = 200 intra-grupo (UR1109)"),
     ("KH0478", "P08 §5.1: p64 = 170 última cuerda de g1 (UR242); hermano Berlín VA42607"),
     ("KH0323", "P08 §5.1: inspeccionado (UR087)")]
    + [(f"AS00{i}", "P08 §5.1: hermano de archivo Heye de AS006") for i in (1, 2, 3, 4, 5, 7)]
    + [(f"KH027{i}", "P08 §5.1: hermano Larco de KH0277") for i in (5, 6, 8, 9)]
    + [(f"KH04{i}", "P08 §5.1: hermano Berlín VA42607 de KH0482") for i in (79, 80, 81)]
    + [("KH0674", "P03.4: cuerda de borde intra-grupo (misma convención de sumas)")]
)

LOG = []


def log(msg):
    print(msg)
    LOG.append(str(msg))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def abortar(estado, detalle, salida):
    salida["estado"] = estado
    salida["detalle"] = detalle
    escribir(salida)
    sys.exit(1)


def escribir(salida):
    (AQUI / "trazas").mkdir(exist_ok=True)
    with open(AQUI / "compuerta_P08b.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(AQUI / "trazas" / "00_compuerta.log", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(LOG) + "\n")


def main():
    salida = {"preregistro": "P08b v1.1", "ciego_a_sumas": True, "insumos": {}}
    for nombre, esperado in INSUMOS.items():
        obs = sha256(CM / nombre)
        salida["insumos"][nombre] = {"bytes": (CM / nombre).stat().st_size,
                                     "sha256": obs, "coincide": obs == esperado}
        log(f"{nombre}: {obs} {'OK' if obs == esperado else 'DISTINTO'}")
        if obs != esperado:
            abortar("INSUMOS_ALTERADOS", nombre, salida)

    mq = pd.read_csv(CM / "maestro_quipus.csv", dtype=str)
    cu = pd.read_csv(CM / "maestro_cuerdas.csv",
                     usecols=["kh_id", "orden", "tipo", "nivel", "grupo", "valor",
                              "color_base", "union", "largo", "held_out"],
                     dtype={"kh_id": str, "tipo": str, "color_base": str, "union": str},
                     low_memory=False)
    cu["fila"] = np.arange(len(cu))
    n_quipus = int(mq["kh_id"].nunique())
    log(f"quipus en maestro_quipus: {n_quipus}; cuerdas: {len(cu)}")

    # --- B7(iii): solo colgantes primarios
    prim = cu[(cu["nivel"] == 0) & (cu["tipo"] == "p")].copy()
    # --- B7(iv): duplicados de (kh_id, orden)
    dup = int(prim.duplicated(["kh_id", "orden"]).sum())
    salida["B7_duplicados_kh_orden_primarios"] = dup
    log(f"duplicados (kh_id, orden) en primarios: {dup}")
    if dup:
        abortar("COMPUERTA_FALLADA", "duplicados (kh_id, orden)", salida)

    # --- B7(i): desglose de grupo por quipu (sobre colgantes primarios)
    g = pd.to_numeric(prim["grupo"], errors="coerce")
    no_entero = int((g.notna() & (g != np.floor(g))).sum())
    prim["g"] = g
    desg = {"solo_0": 0, "solo_ge1": 0, "mezcla_0_y_ge1": 0, "todo_nulo": 0}
    q_con_nulo = 0
    for kh, d in prim.groupby("kh_id"):
        gg = d["g"]
        if gg.isna().any():
            q_con_nulo += 1
        v = gg.dropna()
        if v.empty:
            desg["todo_nulo"] += 1
        elif (v == 0).all():
            desg["solo_0"] += 1
        elif (v >= 1).all():
            desg["solo_ge1"] += 1
        else:
            desg["mezcla_0_y_ge1"] += 1
    q_sin_prim = n_quipus - prim["kh_id"].nunique()
    salida["B7_grupo"] = {
        "quipus_con_colgantes_primarios": int(prim["kh_id"].nunique()),
        "quipus_sin_colgantes_primarios": int(q_sin_prim),
        **desg,
        "quipus_con_algun_grupo_nulo": q_con_nulo,
        "cuerdas_primarias_grupo_nulo": int(g.isna().sum()),
        "cuerdas_primarias_grupo_no_entero": no_entero,
    }
    log(f"B7 grupo: {salida['B7_grupo']}")

    # --- Rachas (nulos rompen adyacencia; grupo == 0 es un grupo real, g0)
    sing_rows = []
    racha_rows = []
    for kh, d in prim.sort_values(["kh_id", "orden", "fila"]).groupby("kh_id", sort=True):
        gg = d["g"].to_numpy(dtype=float).copy()
        val = pd.to_numeric(d["valor"], errors="coerce").to_numpy(dtype=float)
        # segmentos: secuencias de cuerdas con grupo no nulo separadas por nulos
        rachas = []  # (ini, fin, segmento)
        seg = 0
        i = 0
        n = len(gg)
        while i < n:
            if np.isnan(gg[i]):
                seg += 1
                i += 1
                continue
            j = i
            while j + 1 < n and not np.isnan(gg[j + 1]) and gg[j + 1] == gg[i]:
                j += 1
            rachas.append((i, j, seg))
            i = j + 1
        info = []
        for (a, b, s) in rachas:
            vv = val[a:b + 1]
            ell = b - a + 1
            npos = int(np.nansum(vv > 0))
            info.append({"ell": ell, "npos": npos, "seg": s, "valida": ell >= 2 and npos >= 2,
                         "a": a})
        J_v = sum(r["valida"] for r in info)
        racha_rows.append({"kh_id": kh, "J": len(info), "J_v": J_v,
                           "n_singleton": sum(r["ell"] == 1 for r in info)})
        for k, r in enumerate(info):
            if r["ell"] != 1:
                continue
            x = val[r["a"]]
            L = k > 0 and info[k - 1]["seg"] == r["seg"] and info[k - 1]["valida"]
            D = k + 1 < len(info) and info[k + 1]["seg"] == r["seg"] and info[k + 1]["valida"]
            entero = (not np.isnan(x)) and float(x).is_integer()
            sing_rows.append({"kh_id": kh, "orden": int(d["orden"].iloc[r["a"]]),
                              "valor_entero": entero, "valor_ge10": entero and x >= 10,
                              "valor_ge20": entero and x >= 20, "L": bool(L), "D": bool(D),
                              "J_v": J_v,
                              "color": d["color_base"].iloc[r["a"]],
                              "held_out": d["held_out"].iloc[r["a"]]})
    S = pd.DataFrame(sing_rows)
    R = pd.DataFrame(racha_rows)
    S["elegible"] = S["valor_ge10"] & (S["L"] | S["D"])
    E = S[S["elegible"]]
    C = E[~E["kh_id"].isin(MOTIVADORES)]

    def bins(df):
        return {"J_v<=1": int((df["J_v"] <= 1).sum()), "J_v==2": int((df["J_v"] == 2).sum()),
                "J_v==3": int((df["J_v"] == 3).sum()), "J_v>=4": int((df["J_v"] >= 4).sum())}

    porq = C.groupby("kh_id").agg(n=("orden", "size"), J_v=("J_v", "first"))
    ge2 = porq[porq["n"] >= 2]
    N_conf = len(C)
    info_mgrp = int((C["J_v"] >= 2).sum())
    salida["recuentos"] = {
        "rachas_singleton_total": int(len(S)),
        "quipus_con_rachas_singleton": int(S["kh_id"].nunique()),
        "singletons_valor_no_entero_o_nulo_R8": int((~S["valor_entero"]).sum()),
        "elegibles_corpus": int(len(E)),
        "quipus_con_elegibles_corpus": int(E["kh_id"].nunique()),
        "elegibles_motivadores": {m: int((E["kh_id"] == m).sum()) for m in MOTIVADORES},
        "N_conf": N_conf,
        "Q_conf": int(C["kh_id"].nunique()),
        "N_conf_por_J_v_B2c": bins(C),
        "fraccion_N_conf_informativa_M_grp_R2": round(info_mgrp / N_conf, 4) if N_conf else None,
        "N_conf_informativos_M_grp_J_v_ge2": info_mgrp,
        "N_conf_solo_izquierda": int((C["L"] & ~C["D"]).sum()),
        "N_conf_solo_derecha": int((~C["L"] & C["D"]).sum()),
        "N_both_P08b2": int((C["L"] & C["D"]).sum()),
        "Q_both_P08b2": int(C[C["L"] & C["D"]]["kh_id"].nunique()),
        "N_ge20_P08b3": int(C["valor_ge20"].sum()),
        "Q_ge20_P08b3": int(C[C["valor_ge20"]]["kh_id"].nunique()),
        "quipus_con_ge2_elegibles": int(len(ge2)),
        "quipus_con_ge2_elegibles_y_J_v_ge4_K_P08b5": int((ge2["J_v"] >= 4).sum()),
        "elegibles_en_K_P08b5": int(ge2[ge2["J_v"] >= 4]["n"].sum()),
        "elegibles_sin_color_base": int(C["color"].isna().sum()),
        "elegibles_held_out": int((C["held_out"].astype(str) == "1").sum()),
        "quipus_held_out_con_elegibles": int(C[C["held_out"].astype(str) == "1"]["kh_id"].nunique()),
        "KH0696_en_maestro": bool((cu["kh_id"] == "KH0696").any()),
    }
    # R10: quipus casi todo singletons (>= 90 % de rachas con ell == 1)
    R["frac_sing"] = R["n_singleton"] / R["J"].where(R["J"] > 0)
    salida["recuentos"]["quipus_rachas_ge90pct_singleton_R10"] = int((R["frac_sing"] >= 0.9).sum())
    for k, v in salida["recuentos"].items():
        log(f"{k}: {v}")

    # cobertura de columnas
    cob = {c: round(float(cu.loc[prim.index, c].notna().mean()), 4)
           for c in ["color_base", "union", "largo"]}
    cob.update({c: round(float(mq[c].notna().mean()), 4) for c in ["region", "museo", "created_by"]})
    salida["cobertura_columnas_primarios"] = cob
    log(f"cobertura: {cob}")

    # B9: expuestos
    exp = pd.DataFrame(EXPUESTOS, columns=["kh_id", "motivo"])
    exp["en_maestro"] = exp["kh_id"].isin(mq["kh_id"]).astype(int)
    exp["elegibles_conf"] = exp["kh_id"].map(C.groupby("kh_id").size()).fillna(0).astype(int)
    exp.to_csv(AQUI / "quipus_expuestos_P08b.csv", index=False, lineterminator="\n")
    salida["B9_expuestos"] = {"n_quipus": len(exp),
                              "elegibles_conf_en_expuestos": int(exp["elegibles_conf"].sum()),
                              "quipus_expuestos_con_elegibles": int((exp["elegibles_conf"] > 0).sum()),
                              "sha256_csv": sha256(AQUI / "quipus_expuestos_P08b.csv")}
    log(f"B9: {salida['B9_expuestos']}")
    salida["estado"] = "COMPUERTA_SUPERADA"
    escribir(salida)


if __name__ == "__main__":
    main()
