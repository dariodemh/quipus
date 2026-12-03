#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_anexo_locales_y_cruce_P08.py — Anexo EXPLORATORIO / POST-HOC (C5), fuera de la familia Holm sellada de P08.
No modifica ningún resultado sellado (resultados_P08.json, anexo_posthoc_P08.json).

  1. Inspección cuerda a cuerda de los 3 casos P08.1b (AS006, KH0277/UR047, KH0482/UR246) y búsqueda
     de la misma estructura local en los demás quipus de su lote / museo.
  2. PPS_local: ambos tramos inmediatamente adyacentes a la cuerda suma (salvo ceros), con y SIN el
     post-filtro inter-grupo de KFG 2026, en S >= 20, 50, 100, frente a M2 y M_IG (B = 1000).
  3. Cruce P08 x P07b: unidades de archivo y pares P07b de los quipus con más Equal Sums locales.

Semilla fija: 20261204.
"""
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parents[1]
MAESTRO = DIR.parent / "36_corpus_maestro"
P07B = DIR.parent / "42_plantillas_intra_archivo"
INSUMOS = DIR / "insumos"
TRAZAS = DIR / "trazas"
SEED = 20261204
B = 1000
UMBRALES = np.array([20, 50, 100], dtype=np.int64)
CASOS = ["AS006", "KH0277", "KH0482"]
CRUCE = ["AS006", "KH0277", "KH0482", "KH0696", "KH0326"]


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, DIR / fn)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p08 = _load("p08", "01_ejecutar_P08_equal_sums.py")
p08b = _load("p08b", "02_anexo_posthoc_P08.py")

LOG = []


def log(s=""):
    print(s)
    LOG.append(str(s))


@njit(cache=True)
def _adj_span(a, i, step):
    """Tramo inmediatamente adyacente a i en dirección step (+1 der, -1 izq), saltando ceros iniciales.
    Devuelve (s, e) semiabierto en índices originales si el tramo suma exactamente a[i] con la regla KFG
    (longitud >= 2 contando ceros internos y v > longitud); si no, (-1, -1)."""
    n = a.shape[0]
    v = a[i]
    j = i + step
    while 0 <= j < n and a[j] == 0:
        j += step
    if j < 0 or j >= n:
        return -1, -1
    first = j
    acc = 0
    while 0 <= j < n:
        acc += a[j]
        if acc >= v:
            break
        j += step
    if acc != v or j < 0 or j >= n:
        return -1, -1
    L = abs(j - first) + 1
    if L < 2 or v <= L:
        return -1, -1
    if step > 0:
        return first, j + 1
    return j, first + 1


@njit(cache=True)
def pps_local(a, gid, filt, out_i, out_ls, out_le, out_rs, out_re, out_intra):
    """PPS local (ambos lados adyacentes). filt=1 aplica el post-filtro KFG (excluye tramos contenidos en el
    grupo de la cuerda suma); filt=0 lo quita. out_intra=1 si al menos un tramo está contenido en el grupo."""
    n = a.shape[0]
    m = 0
    if n < 5:
        return m
    for i in range(n):
        if a[i] <= 10:
            continue
        ls, le = _adj_span(a, i, -1)
        if ls < 0:
            continue
        rs, re = _adj_span(a, i, 1)
        if rs < 0:
            continue
        g = gid[i]
        in_l = gid[ls] == g and gid[le - 1] == g
        in_r = gid[rs] == g and gid[re - 1] == g
        if filt == 1 and (in_l or in_r):
            continue
        out_i[m] = i; out_ls[m] = ls; out_le[m] = le; out_rs[m] = rs; out_re[m] = re
        out_intra[m] = 1 if (in_l or in_r) else 0
        m += 1
    return m


@njit(cache=True)
def count_local(a, gid, filt, thr, res, res_intra, buf):
    m = pps_local(a, gid, filt, buf[0], buf[1], buf[2], buf[3], buf[4], buf[5])
    for u in range(m):
        v = a[buf[0][u]]
        for t in range(thr.shape[0]):
            if v >= thr[t]:
                res[t] += 1
                if buf[5][u] == 1:
                    res_intra[t] += 1


@njit(parallel=True, cache=True)
def run_nulls(A_all, GID_all, S_M2, off, ng_arr, n_kh, thr, n_reps, seed_base):
    # modos: 0 = M2, 1 = M_IG ; filtros: 0 = sin post-filtro, 1 = con post-filtro KFG
    nt = thr.shape[0]
    tot = np.zeros((2, 2, nt, n_reps), dtype=np.int64)
    tot_intra = np.zeros((2, nt, n_reps), dtype=np.int64)
    for rep in prange(n_reps):
        np.random.seed((seed_base + rep * 2654435761) & 0xFFFFFFFF)
        for k in range(n_kh):
            s = off[k]; e = off[k + 1]; n = e - s
            if n < 5:
                continue
            a = A_all[s:e]; gid = GID_all[s:e]
            ap = np.empty(n, dtype=np.int64)
            buf = np.empty((6, n), dtype=np.int64)
            for mode in range(2):
                if mode == 0:
                    p08.permute_strata(a, S_M2[s:e], 5, ap)
                else:
                    p08b.permute_within_group(a, gid, ng_arr[k], ap)
                for filt in range(2):
                    res = np.zeros(nt, dtype=np.int64)
                    ri = np.zeros(nt, dtype=np.int64)
                    count_local(ap, gid, filt, thr, res, ri, buf)
                    for t in range(nt):
                        tot[mode, filt, t, rep] += res[t]
                        if filt == 0:
                            tot_intra[mode, t, rep] += ri[t]
    return tot, tot_intra


def locales(k, filt):
    n = k["n"]
    buf = np.empty((6, max(n, 1)), dtype=np.int64)
    m = pps_local(k["a"], k["gid"], filt, buf[0], buf[1], buf[2], buf[3], buf[4], buf[5])
    return [dict(i=int(buf[0][u]), ls=int(buf[1][u]), le=int(buf[2][u]), rs=int(buf[3][u]), re=int(buf[4][u]),
                 intra=int(buf[5][u])) for u in range(m)]


def fila(k, j):
    return f"{k['names'][j]}={int(k['a'][j])}[g{k['graw'][j]},{k['colr'][j]},{k['union'][j]}]"


def tramo_txt(k, s, e):
    return " + ".join(fila(k, j) for j in range(s, e))


def sin_ceros(vals):
    return [int(v) for v in vals if v > 0]


def contiene(seq, sub):
    L = len(sub)
    return L > 0 and any(seq[i:i + L] == sub for i in range(len(seq) - L + 1))


def grupo_firma(k, g):
    idx = np.where(k["gid"] == g)[0]
    return [k["colr"][j] for j in idx]


def main():
    t0 = time.time()
    TRAZAS.mkdir(exist_ok=True)
    log("=== 03 · Anexo exploratorio C5 (post-hoc, fuera de Holm P08): P08.1b, PPS_local intra-grupo y cruce P07b ===")
    log(f"Semilla {SEED}; B = {B}; umbrales S >= {UMBRALES.tolist()}")
    mq = pd.read_csv(MAESTRO / "maestro_quipus.csv", low_memory=False)
    mc = pd.read_csv(MAESTRO / "maestro_cuerdas.csv", low_memory=False)
    meta = mq.set_index("kh_id").to_dict("index")

    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["valor_i"] = p0["valor"].fillna(0).round().astype(np.int64)
    p0["col_largo"] = p0["color"].fillna("").map(p08.color_largo)

    khipus = []
    for kh, grp in p0.groupby("kh_id", sort=False):
        d = grp.sort_values("orden").reset_index(drop=True)
        a = d["valor_i"].values.astype(np.int64)
        n = len(a)
        g = d["grupo"].fillna(-999999).values
        u = {x: idx for idx, x in enumerate(pd.unique(g))}
        gid = np.array([u[x] for x in g], dtype=np.int64)
        khipus.append(dict(
            kh_id=kh, kfg_id=str(meta.get(kh, {}).get("kfg_id", kh)), n=n, a=a, gid=gid, ng=len(u),
            graw=[int(x) if x != -999999 else -1 for x in g], colr=d["col_largo"].values,
            union=d["union"].fillna("").astype(str).str.strip().values, names=d["cuerda"].values,
            s_m2=np.array([p08.digit_cls(int(v)) for v in a], dtype=np.int64),
            museo=str(meta.get(kh, {}).get("museo", "")), inv=str(meta.get(kh, {}).get("n_inventario", "")),
        ))
    by_id = {k["kh_id"]: k for k in khipus}
    N_KH = len(khipus)
    log(f"Corpus Maestro: {N_KH} quipus")

    # ------------------------------------------------------------------
    # 2. PPS_local observado (con y sin post-filtro) + verificación contra P08.1b sellado
    # ------------------------------------------------------------------
    obs = {0: np.zeros(3, dtype=np.int64), 1: np.zeros(3, dtype=np.int64)}
    obs_intra = np.zeros(3, dtype=np.int64)
    por_kh = []
    for k in khipus:
        for filt in (0, 1):
            for c in locales(k, filt):
                v = int(k["a"][c["i"]])
                for t, thr in enumerate(UMBRALES):
                    if v >= thr:
                        obs[filt][t] += 1
                        if filt == 0 and c["intra"]:
                            obs_intra[t] += 1
        loc0 = locales(k, 0)
        if loc0:
            por_kh.append(dict(kh_id=k["kh_id"], kfg_id=k["kfg_id"], n=k["n"],
                               casos=[dict(cuerda=str(k["names"][c["i"]]), S=int(k["a"][c["i"]]), intra=c["intra"])
                                      for c in loc0]))
    sellado = json.loads((DIR / "resultados_P08.json").read_text(encoding="utf-8"))["P08_1"]["obs_local_exp"]
    log(f"\nVerificación: PPS_local con post-filtro KFG, S >= 100 = {obs[1][2]} (sellado P08.1b = {sellado}) "
        f"-> {'OK' if obs[1][2] == sellado else 'DISCREPA'}")

    # Nulos
    A_all = np.concatenate([k["a"] for k in khipus])
    GID_all = np.concatenate([k["gid"] for k in khipus])
    S_M2 = np.concatenate([k["s_m2"] for k in khipus])
    off = np.zeros(N_KH + 1, dtype=np.int64)
    off[1:] = np.cumsum([k["n"] for k in khipus])
    ng_arr = np.array([k["ng"] for k in khipus], dtype=np.int64)
    log(f"[{time.time()-t0:.1f}s] Nulos M2 y M_IG x B={B} ...")
    tot, tot_intra = run_nulls(A_all, GID_all, S_M2, off, ng_arr, N_KH, UMBRALES, B, SEED)
    log(f"[{time.time()-t0:.1f}s] hecho")

    res_local = {}
    log("\n| Detector | S >= | Obs | E[M2] | obs/E M2 | p M2 | E[M_IG] | obs/E M_IG | p M_IG |")
    for filt, nombre in [(0, "PPS_local_sin_filtro (incluye intra-grupo)"), (1, "PPS_local_con_filtro_KFG")]:
        res_local[nombre] = {}
        for t, thr in enumerate(UMBRALES):
            o = int(obs[filt][t])
            r = {"obs": o}
            for mode, mn in [(0, "M2"), (1, "M_IG")]:
                x = tot[mode, filt, t]
                e = float(x.mean())
                r[f"E_{mn}"] = round(e, 3)
                r[f"ratio_{mn}"] = round(o / e, 3) if e > 0 else None
                r[f"p_{mn}"] = round(float((1 + np.sum(x >= o)) / (B + 1)), 4)
            if filt == 0:
                r["obs_intra"] = int(obs_intra[t])
                r["E_M2_intra"] = round(float(tot_intra[0, t].mean()), 3)
                r["E_M_IG_intra"] = round(float(tot_intra[1, t].mean()), 3)
            res_local[nombre][f"S>={thr}"] = r
            log(f"| {nombre} | {thr} | {o} | {r['E_M2']} | {r['ratio_M2']} | {r['p_M2']} | {r['E_M_IG']} | "
                f"{r['ratio_M_IG']} | {r['p_M_IG']} |" + (f" intra obs={r['obs_intra']} E_M2={r['E_M2_intra']} "
                                                          f"E_IG={r['E_M_IG_intra']}" if filt == 0 else ""))

    lista100 = [dict(kh_id=x["kh_id"], kfg_id=x["kfg_id"], casos=[c for c in x["casos"] if c["S"] >= 100])
                for x in por_kh if any(c["S"] >= 100 for c in x["casos"])]
    log("\nQuipus con >= 1 PPS_local (sin filtro) y S >= 100:")
    for x in lista100:
        log(f"  {x['kh_id']}/{x['kfg_id']}: " + ", ".join(f"{c['cuerda']}={c['S']}{' (intra)' if c['intra'] else ''}"
                                                      for c in x["casos"]))
    top_local = sorted(por_kh, key=lambda x: -len(x["casos"]))[:10]
    log("Top-10 quipus por nº de PPS_local (sin filtro, S > 10): " +
        ", ".join(f"{x['kh_id']}({len(x['casos'])})" for x in top_local))

    # ------------------------------------------------------------------
    # 1. Inspección cuerda a cuerda de los 3 casos P08.1b
    # ------------------------------------------------------------------
    arch = pd.read_csv(P07B / "archivos_P07b.csv")
    hermanos = {
        "AS006": [k["kh_id"] for k in khipus if k["museo"] == by_id["AS006"]["museo"] and k["kh_id"] != "AS006"],
        "KH0277": [k["kh_id"] for k in khipus if k["museo"] == "Museo Larco" and k["kh_id"] != "KH0277"],
        "KH0482": [x for x in arch.loc[arch["archivo"].str.startswith("museo_consecutivo:KH0478"), "kh_id"]
                   if x != "KH0482"],
    }
    casos_out = {}
    log("\n=== Inspección de los 3 casos P08.1b (PPS, adyacentes por ambos lados, S >= 100, con post-filtro) ===")
    for kh in CASOS:
        k = by_id[kh]
        cs = [c for c in locales(k, 1) if k["a"][c["i"]] >= 100]
        out = []
        for c in cs:
            i = c["i"]; S = int(k["a"][i])
            lo = max(0, c["ls"] - 2); hi = min(k["n"], c["re"] + 2)
            log(f"\n{kh}/{k['kfg_id']} ({k['museo']}; inv. {k['inv']}; n = {k['n']} colgantes)")
            log(f"  Cuerda suma: {fila(k, i)} (posición {i + 1}/{k['n']})")
            log(f"  Izquierda : {tramo_txt(k, c['ls'], c['le'])} = {int(k['a'][c['ls']:c['le']].sum())}")
            log(f"  Derecha   : {tramo_txt(k, c['rs'], c['re'])} = {int(k['a'][c['rs']:c['re']].sum())}")
            log(f"  Ventana   : {tramo_txt(k, lo, hi)}")
            gs = sorted(set(k["graw"][j] for j in range(c["ls"], c["re"])))
            # ¿Se repite la estructura en hermanos de archivo/museo?
            izq = sin_ceros(k["a"][c["ls"]:c["le"]]); der = sin_ceros(k["a"][c["rs"]:c["re"]])
            ventana = izq + [S] + der
            firma_g = grupo_firma(k, k["gid"][i])
            rep = []
            for h in hermanos[kh]:
                kk = by_id.get(h)
                if kk is None:
                    continue
                seq = sin_ceros(kk["a"])
                loc_h = locales(kk, 0)
                rep.append(dict(
                    kh_id=h, kfg_id=kk["kfg_id"], n=kk["n"],
                    S_presente=bool(np.any(kk["a"] == S)),
                    tramo_izq_presente=contiene(seq, izq), tramo_der_presente=contiene(seq, der),
                    ventana_presente=contiene(seq, ventana),
                    grupo_misma_secuencia_colores=any(grupo_firma(kk, g) == firma_g for g in range(kk["ng"])),
                    n_pps_local_sin_filtro=len(loc_h),
                    pps_local_S_ge_100=[f"{kk['names'][x['i']]}={int(kk['a'][x['i']])}" for x in loc_h
                                        if kk["a"][x["i"]] >= 100],
                ))
            # ¿Tramos = grupos completos? Patrón «cuerda singleton = total del grupo previo» en todo el quipu
            def grupo_completo(s, e):
                g = k["gid"][s]
                return bool(k["gid"][e - 1] == g and np.sum(k["gid"] == g) == e - s)
            tot_g = [int(k["a"][k["gid"] == g].sum()) for g in range(k["ng"])]
            n_g = [int(np.sum(k["gid"] == g)) for g in range(k["ng"])]
            singleton_prev = [(g, tot_g[g], tot_g[g - 1]) for g in range(1, k["ng"]) if n_g[g] == 1 and n_g[g - 1] >= 2]
            n_iguales = sum(1 for _, s_, p_ in singleton_prev if s_ == p_)
            log(f"  Tramo izq = grupo completo: {grupo_completo(c['ls'], c['le'])}; "
                f"tramo der = grupo completo: {grupo_completo(c['rs'], c['re'])}")
            log(f"  Patrón singleton tras grupo (singleton, total previo): {[(s_, p_) for _, s_, p_ in singleton_prev]} "
                f"-> {n_iguales}/{len(singleton_prev)} singletons iguales al total del grupo previo")
            log(f"  Grupos implicados: {gs}; secuencia de colores del grupo de la suma: {firma_g}")
            log(f"  Repetición en hermanos ({len(rep)}): " + "; ".join(
                f"{r['kh_id']}: S={'sí' if r['S_presente'] else 'no'}, izq={'sí' if r['tramo_izq_presente'] else 'no'}, "
                f"der={'sí' if r['tramo_der_presente'] else 'no'}, ventana={'sí' if r['ventana_presente'] else 'no'}, "
                f"grupo-color={'sí' if r['grupo_misma_secuencia_colores'] else 'no'}, "
                f"PPS_local={r['n_pps_local_sin_filtro']} {r['pps_local_S_ge_100']}" for r in rep))
            out.append(dict(
                cuerda=str(k["names"][i]), S=S, pos=i + 1, grupo=k["graw"][i], color=str(k["colr"][i]),
                union=str(k["union"][i]),
                izq=[fila(k, j) for j in range(c["ls"], c["le"])], der=[fila(k, j) for j in range(c["rs"], c["re"])],
                ventana=[fila(k, j) for j in range(lo, hi)], grupos_implicados=gs, hermanos=rep,
                izq_grupo_completo=grupo_completo(c["ls"], c["le"]), der_grupo_completo=grupo_completo(c["rs"], c["re"]),
                singleton_vs_total_grupo_previo=[[s_, p_] for _, s_, p_ in singleton_prev],
                n_singleton_igual_total_previo=f"{n_iguales}/{len(singleton_prev)}",
            ))
        casos_out[kh] = dict(kfg_id=k["kfg_id"], museo=k["museo"], inventario=k["inv"], n=k["n"], casos=out,
                             todos_pps_local_sin_filtro=[f"{k['names'][x['i']]}={int(k['a'][x['i']])}"
                                                         f"{' (intra)' if x['intra'] else ''}" for x in locales(k, 0)])
        log(f"  Todos los PPS_local sin filtro de {kh}: {casos_out[kh]['todos_pps_local_sin_filtro']}")

    # KH0696 (fuera del Corpus Maestro): descriptivo sobre el Excel oficial
    x696 = p08.load_kfg_xlsx_pendants(INSUMOS / "KH0696.xlsx")
    k696 = dict(a=x696["a"], gid=x696["gid"], n=len(x696["a"]), names=x696["names"])
    loc696 = [f"{k696['names'][c['i']]}={int(k696['a'][c['i']])}{' (intra)' if c['intra'] else ''}"
              for c in locales(k696, 0)]
    log(f"\nKH0696.xlsx (fuera del Corpus Maestro y de P07b) — PPS_local sin filtro: {loc696}")

    # ------------------------------------------------------------------
    # 3. Cruce P08 x P07b (C5)
    # ------------------------------------------------------------------
    cls = pd.read_csv(P07B / "clasificacion_P07b.csv", low_memory=False)
    f1 = json.loads((P07B / "F1.json").read_text(encoding="utf-8"))
    loo = {r["unidad"]: r for r in f1["robustez"]["3_dejar_uno_fuera"]["tabla"]}
    n_loc = {x["kh_id"]: len(x["casos"]) for x in por_kh}
    cruce = {}
    log("\n=== Cruce P08 x P07b (C5) ===")
    for kh in CRUCE + [x["kh_id"] for x in top_local if x["kh_id"] not in CRUCE]:
        filas = arch[arch["kh_id"] == kh]
        unidades = sorted(filas["unidad_archivo"].unique().tolist())
        pares = cls[(cls["kh_A"] == kh) | (cls["kh_B"] == kh)]
        pares_ok = pares[pares["p_real"].notna()]
        best = pares_ok.sort_values("p_real").head(1)
        r = dict(
            n_pps_local_sin_filtro=n_loc.get(kh, 0),
            en_P07b=bool(len(filas)), unidades=unidades,
            niveles=sorted(filas["nivel"].unique().tolist()),
            n_pares_P07b=int(len(pares)),
            min_p_real=float(best["p_real"].iloc[0]) if len(best) else None,
            par_min=f"{best['kh_A'].iloc[0]}~{best['kh_B'].iloc[0]}" if len(best) else None,
            clase_par_min=str(best["clase_5_5"].iloc[0]) if len(best) else None,
            q_BH_w_min=float(pares_ok["q_BH_w"].min()) if len(pares_ok) and pares_ok["q_BH_w"].notna().any() else None,
            clases=pares["clase_5_5"].value_counts().to_dict(),
            dp_F1a_dejar_unidad_fuera={u: loo[u]["dp_F1a"] for u in unidades if u in loo},
        )
        if kh == "KH0696":
            r["nota"] = "No está en el Corpus Maestro de 689 ni en el universo P07b (solo Excel oficial KFG)."
        elif kh == "KH0277":
            r["nota"] = "Museo Larco: R2 desactivado por numeración ordinal [E5]; sin procedencia arqueológica limpia."
        elif kh == "AS006":
            r["nota"] = "Heye Foundation, procedencia Unknown: sin lote R1/R2 ni procedencia R3 en P07b."
        cruce[kh] = r
        log(f"  {kh}: PPS_local={r['n_pps_local_sin_filtro']} | P07b unidades={unidades or '—'} | pares={r['n_pares_P07b']} | "
            f"min p_real={r['min_p_real']} ({r['par_min']}, {r['clase_par_min']}) | min q_BH_w={r['q_BH_w_min']} | "
            f"dp_F1a(LOO)={r['dp_F1a_dejar_unidad_fuera']}" + (f" | {r['nota']}" if "nota" in r else ""))

    out = dict(
        etiqueta="Anexo exploratorio / post-hoc C5 — fuera de la familia Holm sellada de P08; sin alfa confirmatorio",
        seed=SEED, B=B, umbrales=UMBRALES.tolist(),
        definicion=("PPS_local: para cada cuerda colgante con v > 10, el tramo izquierdo y el derecho empiezan en la "
                    "primera cuerda anudada contigua (saltando ceros) y suman exactamente v, con longitud >= 2 y "
                    "v > longitud (regla KFG). 'sin filtro' quita el post-filtro KFG que excluye tramos contenidos "
                    "en el grupo de la suma; 'intra' = al menos un tramo contenido en ese grupo."),
        verificacion_P08_1b=dict(con_filtro_S100=int(obs[1][2]), sellado=int(sellado)),
        pps_local=res_local, quipus_S_ge_100_sin_filtro=lista100,
        top10_pps_local=[dict(kh_id=x["kh_id"], n=len(x["casos"])) for x in top_local],
        casos_P08_1b=casos_out, KH0696_xlsx_pps_local=loc696, cruce_P07b=cruce,
        elapsed_sec=round(time.time() - t0, 1),
    )
    (DIR / "anexo_locales_P08.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str),
                                                encoding="utf-8")
    log(f"\n[{time.time()-t0:.1f}s] Guardado anexo_locales_P08.json")
    (TRAZAS / "03_anexo_locales.log").write_text("\n".join(LOG) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
