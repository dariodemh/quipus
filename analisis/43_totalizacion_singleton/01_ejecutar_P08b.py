"""P08b v1.1 — Ejecución confirmatoria: totalización por singleton y por bloques de grupos.

Script único (§7): recompuerta (§0.1 hashes, §0.3 recuentos), detector (§1), nulos M2 / M_grp /
M_sing / M_sing_corpus (§2), familia Holm m = 5 (§3), secundarios (§3.1), calificadores (§3.2),
reportes fuera de familia (§4.1, §4.3), mapa de tres convenciones (§5) y árbol de veredicto (§6).

Uso:
  python 01_ejecutar_P08b.py            ejecución completa (B = 10 000)
  python 01_ejecutar_P08b.py --prueba   depuración: SOLO quipus motivadores (ya vistos en P08),
                                        sin tocar la muestra confirmatoria; no escribe salidas.
Salidas: resultados_P08b.json, singletons_P08b.csv, quipus_P08b.csv, mapa_convenciones.csv,
         fichas/*.md, trazas/01_P08b.log
"""
import argparse
import hashlib
import json
import math
import platform
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numba
import numpy as np
import pandas as pd
from numba import njit

AQUI = Path(__file__).resolve().parent
AQUI_OUT = AQUI
RAIZ = AQUI.parent
CM = RAIZ / "36_corpus_maestro"
PRE = RAIZ / "35_preregistros"
X696 = RAIZ / "41_auditoria_equal_sums" / "insumos" / "KH0696.xlsx"

SEMILLA = 20261204
B = 10_000
ALFA = 0.05
M_HOLM = 5
KMAX = 6
NORD_EXACTO = 10_000
B_MAPA = 1_000  # §5 descriptivo (sin coste de alfa); desviación declarada en el informe
MOTIVADORES = ["AS006", "KH0277", "KH0482", "KH0696"]
INSUMOS = {
    CM / "maestro_quipus.csv": "39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0",
    CM / "maestro_cuerdas.csv": "52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f",
    X696: "2b051eb4ef2a7c1c918a200c94314ed3b42166ca5d5430fb5166f5ae1dbee81f",
    PRE / "P08b_totalizacion_singleton_y_grupos.md": "19e5ee133f0ec880b7eeee2aeb30aab4424eb871c3a0b8145b54c89ce4e9598d",
    AQUI / "compuerta_P08b.json": "091495cf3fb5efb5b7d1d8edc8f93dc8e345a0b2f6cf2688f44a04256ab9313d",
    AQUI / "quipus_expuestos_P08b.csv": "286f438dd8404738c8812366f908d301ae1a8d44ff1a03aa18a5ffd9886804d2",
}
# Orden fijo de subsemillas (R5); índices 7 y 8 son extensiones declaradas (§5 y potencia §4.2)
HIJOS = ["M2", "M_grp", "M_sing", "M_sing_corpus", "P08b.4", "P08b.2_signo", "P08b.5"]

LOG = []


def log(msg=""):
    print(msg, flush=True)
    LOG.append(str(msg))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def clase_digitos(v):
    if v <= 0:
        return 0
    if v < 10:
        return 1
    if v < 100:
        return 2
    if v < 1000:
        return 3
    return 4


# =============================================================================
# Estructura (§1.1–§1.2)
# =============================================================================
def norm_color(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    s = str(x).strip().upper()
    return s or None


def norm_union(x):
    s = norm_color(x)
    return s if s in ("R", "V") else None


def to_float(x):
    try:
        f = float(x)
        return None if np.isnan(f) else f
    except (TypeError, ValueError):
        return None


def construir(secuencias):
    """secuencias: lista ordenada de (kh_id, DataFrame) con columnas
    orden, cuerda, g (float, NaN = nulo), v (int), v_entero, color, union, largo, held_out.
    Devuelve dict con arrays planos (cuerdas, rachas, singletons elegibles)."""
    C = defaultdict(list)
    R = defaultdict(list)
    q_c_off, q_r_off = [0], [0]
    seg = 0
    r10 = []
    for qi, (kh, d) in enumerate(secuencias):
        gg = d["g"].to_numpy(dtype=float)
        n = len(gg)
        seg += 1
        i = 0
        nr = nsing = 0
        while i < n:
            if np.isnan(gg[i]):
                seg += 1
                i += 1
                continue
            j = i
            while j + 1 < n and not np.isnan(gg[j + 1]) and gg[j + 1] == gg[i]:
                j += 1
            c0 = len(C["v"])
            for t in range(i, j + 1):
                fila = d.iloc[t]
                C["v"].append(int(fila["v"]))
                C["entero"].append(bool(fila["v_entero"]))
                C["orden"].append(int(fila["orden"]))
                C["cuerda"].append(str(fila["cuerda"]))
                C["g"].append(int(gg[t]))
                C["color"].append(norm_color(fila["color"]))
                C["union"].append(norm_union(fila["union"]))
                C["largo"].append(to_float(fila["largo"]))
                C["held_out"].append(str(fila["held_out"]) == "1")
                C["run"].append(len(R["q"]))
            vv = np.array(C["v"][c0:], dtype=np.int64)
            ell = j - i + 1
            a = int((vv > 0).sum())
            valida = ell >= 2 and a >= 2
            kn = vv[vv > 0]
            R["q"].append(qi)
            R["seg"].append(seg)
            R["start"].append(c0)
            R["end"].append(len(C["v"]))
            R["ell"].append(ell)
            R["a"].append(a)
            R["valid"].append(int(valida))
            R["S"].append(int(vv.sum()))
            R["g"].append(int(gg[i]))
            R["ident"].append(int(valida and len(set(kn.tolist())) == 1))
            R["ellcls"].append(-1 if not valida else (0 if ell == 2 else (1 if ell <= 5 else 2)))
            nr += 1
            nsing += ell == 1
            i = j + 1
        q_c_off.append(len(C["v"]))
        q_r_off.append(len(R["q"]))
        r10.append(nr > 0 and nsing / nr >= 0.9)
    D = {k: np.array(v) for k, v in R.items()}
    for k in ("q", "seg", "start", "end", "ell", "a", "valid", "S", "g", "ident", "ellcls"):
        D[k] = D[k].astype(np.int64)
    D["cv"] = np.array(C["v"], dtype=np.int64)
    D["c_run"] = np.array(C["run"], dtype=np.int64)
    for k in ("entero", "orden", "cuerda", "g", "color", "union", "largo", "held_out"):
        D["c_" + k] = np.array(C[k], dtype=object if k in ("cuerda", "color", "union", "largo") else None)
    D["q_c_off"] = np.array(q_c_off, dtype=np.int64)
    D["q_r_off"] = np.array(q_r_off, dtype=np.int64)
    D["kh"] = [kh for kh, _ in secuencias]
    D["R10"] = np.array(r10, dtype=bool)
    nR = len(D["q"])
    # singletons elegibles (§1.2)
    E = defaultdict(list)
    run2e = -np.ones(nR, dtype=np.int64)
    for r in range(nR):
        if D["ell"][r] != 1:
            continue
        v = D["S"][r]
        if v < 10:
            continue
        q = D["q"][r]
        r0, r1 = D["q_r_off"][q], D["q_r_off"][q + 1]
        L = r - 1 >= r0 and D["seg"][r - 1] == D["seg"][r] and D["valid"][r - 1] == 1
        Dd = r + 1 < r1 and D["seg"][r + 1] == D["seg"][r] and D["valid"][r + 1] == 1
        if not (L or Dd):
            continue
        run2e[r] = len(E["run"])
        E["run"].append(r)
        E["q"].append(q)
        E["L"].append(int(L))
        E["D"].append(int(Dd))
        E["ge20"].append(int(v >= 20))
        E["rlo"].append(r0)
        E["rhi"].append(r1)
    for k in ("run", "q", "L", "D", "ge20", "rlo", "rhi"):
        D["e_" + k] = np.array(E[k], dtype=np.int64)
    D["run2e"] = run2e
    ne_off = np.zeros(len(secuencias) + 1, dtype=np.int64)
    for q in D["e_q"]:
        ne_off[q + 1] += 1
    D["q_e_off"] = np.cumsum(ne_off)
    D["Jv"] = np.array([int(D["valid"][D["q_r_off"][q]:D["q_r_off"][q + 1]].sum())
                        for q in range(len(secuencias))], dtype=np.int64)
    return D


def csr(grupos):
    """lista de listas de índices -> (ptr, idx) int64"""
    ptr = [0]
    idx = []
    for g in grupos:
        idx.extend(g)
        ptr.append(len(idx))
    return np.array(ptr, dtype=np.int64), np.array(idx, dtype=np.int64)


def estratos(D):
    """Estratos de permutación por quipu (ordenados por quipu) y sus offsets por quipu."""
    nq = len(D["kh"])
    out = {}
    m2, mg, mgs, ms = [], [], [], []
    off = {k: [0] for k in ("M2", "M_grp", "M_grp_estr", "M_sing")}
    cls_c = np.array([clase_digitos(v) for v in D["cv"]])
    for q in range(nq):
        c0, c1 = D["q_c_off"][q], D["q_c_off"][q + 1]
        r0, r1 = D["q_r_off"][q], D["q_r_off"][q + 1]
        for k in (1, 2, 3, 4):
            g = [c for c in range(c0, c1) if cls_c[c] == k]
            if g:
                m2.append(g)
        val = [r for r in range(r0, r1) if D["valid"][r]]
        if val:
            mg.append(val)
        for k in (0, 1, 2):
            g = [r for r in val if D["ellcls"][r] == k]
            if g:
                mgs.append(g)
        for k in (1, 2, 3, 4):
            g = [r for r in range(r0, r1) if D["ell"][r] == 1 and clase_digitos(D["S"][r]) == k]
            if g:
                ms.append(g)
        off["M2"].append(len(m2))
        off["M_grp"].append(len(mg))
        off["M_grp_estr"].append(len(mgs))
        off["M_sing"].append(len(ms))
    for k, lst in (("M2", m2), ("M_grp", mg), ("M_grp_estr", mgs), ("M_sing", ms)):
        out[k] = csr(lst)
        out[k + "_off"] = np.array(off[k], dtype=np.int64)
    # R8: los estratos M2 son homogéneos en clase; ningún valor puede cambiar de clase
    out["R8_cambios_de_clase"] = int(sum(len({cls_c[c] for c in g}) - 1 for g in m2))
    return out


# =============================================================================
# Núcleo numba
# =============================================================================
@njit(cache=True)
def barajar(rng, ptr, idx, s0, s1, a_src, a_dst, b_src, b_dst, buf):
    for s in range(s0, s1):
        p0 = ptr[s]
        n = ptr[s + 1] - p0
        if n < 2:
            continue
        for i in range(n):
            buf[i] = i
        for i in range(n - 1, 0, -1):
            j = int(rng.random() * (i + 1))
            t = buf[i]
            buf[i] = buf[j]
            buf[j] = t
        for i in range(n):
            a_dst[idx[p0 + i]] = a_src[idx[p0 + buf[i]]]
            b_dst[idx[p0 + i]] = b_src[idx[p0 + buf[i]]]


@njit(cache=True)
def sumas_rachas(cv, r_start, r_end, r0, r1, Sr):
    for r in range(r0, r1):
        s = 0
        for c in range(r_start[r], r_end[r]):
            s += cv[c]
        Sr[r] = s


@njit(cache=True)
def evaluar(Sr, idr, r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20, e_rlo, e_rhi,
            e0, e1, fl, km, kmid):
    """fl bits: 1 izq, 2 der, 4 izq±1, 8 der±1, 16 izq sin idéntico, 32 der sin idéntico.
    km / kmid: bit (k-1) si hay acierto acumulado con k rachas de suma > 0 (kmid: sin grupo idéntico)."""
    for e in range(e0, e1):
        r = e_run[e]
        v = Sr[r]
        f = 0
        if e_L[e] == 1:
            s = Sr[r - 1]
            if v == s:
                f |= 1
                if idr[r - 1] == 0:
                    f |= 16
            if abs(v - s) <= 1:
                f |= 4
        if e_D[e] == 1:
            s = Sr[r + 1]
            if v == s:
                f |= 2
                if idr[r + 1] == 0:
                    f |= 32
            if abs(v - s) <= 1:
                f |= 8
        fl[e] = f
    for e in range(e0, e1):
        km[e] = 0
        kmid[e] = 0
        if e_ge20[e] == 0:
            continue
        r = e_run[e]
        v = Sr[r]
        for side in (-1, 1):
            j = r + side
            k = 0
            acc = 0
            hasv = False
            hasid = False
            while j >= e_rlo[e] and j < e_rhi[e] and r_seg[j] == r_seg[r]:
                ej = run2e[j]
                if ej >= 0 and (fl[ej] & 3) != 0:
                    break
                s = Sr[j]
                if s == 0:
                    j += side
                    continue
                k += 1
                if k > 6:
                    break
                acc += s
                if r_valid[j] == 1:
                    hasv = True
                if idr[j] == 1:
                    hasid = True
                if hasv and acc == v:
                    km[e] |= 1 << (k - 1)
                    if not hasid:
                        kmid[e] |= 1 << (k - 1)
                if acc > v:
                    break
                j += side


@njit(cache=True)
def nulo_cuerdas(rng, nB, cv_obs, ptr, idx, s0, s1, r_start, r_end, r0, r1, id_obs,
                 r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20, e_rlo, e_rhi, e0, e1):
    ne = e1 - e0
    fl = np.zeros((nB, ne), dtype=np.uint8)
    km = np.zeros((nB, ne), dtype=np.uint8)
    kmid = np.zeros((nB, ne), dtype=np.uint8)
    cv = cv_obs.copy()
    dum = np.zeros(len(cv_obs), dtype=np.int64)
    Sr = np.zeros(len(r_start), dtype=np.int64)
    buf = np.zeros(len(cv_obs) + 1, dtype=np.int64)
    f1 = np.zeros(len(e_run), dtype=np.uint8)
    k1 = np.zeros(len(e_run), dtype=np.uint8)
    k2 = np.zeros(len(e_run), dtype=np.uint8)
    for b in range(nB):
        barajar(rng, ptr, idx, s0, s1, cv_obs, cv, dum, dum, buf)
        sumas_rachas(cv, r_start, r_end, r0, r1, Sr)
        evaluar(Sr, id_obs, r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20, e_rlo, e_rhi,
                e0, e1, f1, k1, k2)
        for e in range(ne):
            fl[b, e] = f1[e0 + e]
            km[b, e] = k1[e0 + e]
            kmid[b, e] = k2[e0 + e]
    return fl, km, kmid


@njit(cache=True)
def nulo_rachas(rng, nB, S_obs, id_obs, ptr, idx, s0, s1,
                r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20, e_rlo, e_rhi, e0, e1):
    ne = e1 - e0
    fl = np.zeros((nB, ne), dtype=np.uint8)
    km = np.zeros((nB, ne), dtype=np.uint8)
    kmid = np.zeros((nB, ne), dtype=np.uint8)
    Sr = S_obs.copy()
    idr = id_obs.copy()
    buf = np.zeros(len(S_obs) + 1, dtype=np.int64)
    f1 = np.zeros(len(e_run), dtype=np.uint8)
    k1 = np.zeros(len(e_run), dtype=np.uint8)
    k2 = np.zeros(len(e_run), dtype=np.uint8)
    for b in range(nB):
        barajar(rng, ptr, idx, s0, s1, S_obs, Sr, id_obs, idr, buf)
        evaluar(Sr, idr, r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20, e_rlo, e_rhi,
                e0, e1, f1, k1, k2)
        for e in range(ne):
            fl[b, e] = f1[e0 + e]
            km[b, e] = k1[e0 + e]
            kmid[b, e] = k2[e0 + e]
    return fl, km, kmid


@njit(cache=True)
def enumerar_T1(filas, pos, S_obs, id_obs, r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20,
                e_rlo, e_rhi, e0, e1):
    """M_grp exacto por quipu: cada fila es una ordenación distinta de las sumas de los grupos
    válidos, colocada en las posiciones válidas `pos`. Devuelve T1 por ordenación."""
    Sr = S_obs.copy()
    f1 = np.zeros(len(e_run), dtype=np.uint8)
    k1 = np.zeros(len(e_run), dtype=np.uint8)
    k2 = np.zeros(len(e_run), dtype=np.uint8)
    out = np.zeros(filas.shape[0], dtype=np.int64)
    for i in range(filas.shape[0]):
        for t in range(len(pos)):
            Sr[pos[t]] = filas[i, t]
        evaluar(Sr, id_obs, r_seg, r_valid, run2e, e_run, e_L, e_D, e_ge20, e_rlo, e_rhi,
                e0, e1, f1, k1, k2)
        s = 0
        for e in range(e0, e1):
            if (f1[e] & 3) != 0:
                s += 1
        out[i] = s
    return out


def args_eval(D):
    return (D["seg"], D["valid"], D["run2e"], D["e_run"], D["e_L"], D["e_D"], D["e_ge20"],
            D["e_rlo"], D["e_rhi"])


def observado(D, cv=None):
    Sr = D["S"].copy() if cv is None else np.zeros(len(D["S"]), dtype=np.int64)
    if cv is not None:
        sumas_rachas(cv, D["start"], D["end"], 0, len(Sr), Sr)
    ne = len(D["e_run"])
    fl = np.zeros(ne, dtype=np.uint8)
    km = np.zeros(ne, dtype=np.uint8)
    kmid = np.zeros(ne, dtype=np.uint8)
    evaluar(Sr, D["ident"], *args_eval(D), 0, ne, fl, km, kmid)
    return fl, km, kmid


def correr_nulo(nombre, rng, D, ST, nB, cv=None, q=None):
    """Corre un nulo sobre el corpus (q = None) o sobre un quipu q. Devuelve (fl, km, kmid) B × ne."""
    cv = D["cv"] if cv is None else cv
    nq = len(D["kh"])
    if q is None:
        qa, qb = 0, nq
    else:
        qa, qb = q, q + 1
    r0, r1 = D["q_r_off"][qa], D["q_r_off"][qb]
    e0, e1 = D["q_e_off"][qa], D["q_e_off"][qb]
    if nombre == "M2":
        ptr, idx = ST["M2"]
        off = ST["M2_off"]
        return nulo_cuerdas(rng, nB, cv, ptr, idx, off[qa], off[qb], D["start"], D["end"], r0, r1,
                            D["ident"], *args_eval(D), e0, e1)
    S = np.zeros(len(D["S"]), dtype=np.int64)
    sumas_rachas(cv, D["start"], D["end"], 0, len(S), S)
    if nombre == "M_sing_corpus":
        ptr, idx = ST["M_sing_corpus"]
        s0, s1 = 0, len(ptr) - 1
    else:
        ptr, idx = ST[nombre]
        off = ST[nombre + "_off"]
        s0, s1 = off[qa], off[qb]
    return nulo_rachas(rng, nB, S, D["ident"], ptr, idx, s0, s1, *args_eval(D), e0, e1)


# =============================================================================
# Utilidades estadísticas
# =============================================================================
def p_sup(Tb, Tobs):
    return float((1 + np.sum(Tb >= Tobs)) / (len(Tb) + 1))


def resumen(Tb, Tobs):
    return {"T_obs": int(Tobs), "E": round(float(np.mean(Tb)), 4),
            "q025": float(np.percentile(Tb, 2.5)), "q975": float(np.percentile(Tb, 97.5)),
            "p": p_sup(Tb, Tobs)}


def holm(ps):
    m = len(ps)
    orden = np.argsort(ps, kind="stable")
    adj = np.empty(m)
    run = 0.0
    for i, j in enumerate(orden):
        run = max(run, min(1.0, (m - i) * ps[j]))
        adj[j] = run
    return adj


def bh(ps):
    ps = np.asarray(ps, dtype=float)
    m = len(ps)
    o = np.argsort(ps, kind="stable")
    q = np.empty(m)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        prev = min(prev, ps[o[i]] * m / (i + 1))
        q[o[i]] = prev
    return q


def simes(ps):
    ps = np.sort(np.asarray(ps, dtype=float))
    K = len(ps)
    return float(min(1.0, np.min(K * ps / np.arange(1, K + 1)))) if K else 1.0


def binom_bilateral(k, n):
    """Binomial exacta bilateral (p = 1/2) por duplicación de la cola menor."""
    if n == 0:
        return 1.0
    cdf = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    sf = sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n
    return float(min(1.0, 2 * min(cdf, sf)))


def multiset_perms(vals):
    """Ordenaciones distintas de un multiconjunto (next_permutation lexicográfico)."""
    a = sorted(vals)
    out = [a.copy()]
    n = len(a)
    while True:
        i = n - 2
        while i >= 0 and a[i] >= a[i + 1]:
            i -= 1
        if i < 0:
            return out
        j = n - 1
        while a[j] <= a[i]:
            j -= 1
        a[i], a[j] = a[j], a[i]
        a[i + 1:] = reversed(a[i + 1:])
        out.append(a.copy())


def n_ord(sums):
    c = Counter(sums)
    n = math.factorial(len(sums))
    for m in c.values():
        n //= math.factorial(m)
    return n


def H_de(fl):
    return (fl & 3) != 0


def H3_de(km):
    return (km & 0b111110) != 0


# =============================================================================
# Carga y compuerta
# =============================================================================
def verificar_hashes():
    res = {}
    for p, esperado in INSUMOS.items():
        obs = sha256(p)
        res[str(p.relative_to(RAIZ)).replace("\\", "/")] = {"sha256": obs, "coincide": obs == esperado}
        log(f"  {p.name}: {obs} {'OK' if obs == esperado else 'DISTINTO'}")
    return res


def cargar():
    mq = pd.read_csv(CM / "maestro_quipus.csv", dtype=str)
    cu = pd.read_csv(CM / "maestro_cuerdas.csv",
                     usecols=["kh_id", "orden", "cuerda", "tipo", "nivel", "grupo", "valor",
                              "color_base", "union", "largo", "held_out", "fuente_cuerda"],
                     dtype={"kh_id": str, "tipo": str, "color_base": str, "union": str,
                            "cuerda": str, "fuente_cuerda": str},
                     low_memory=False)
    cu["fila"] = np.arange(len(cu))
    return mq, cu


def secuencias_maestro(cu):
    prim = cu[(cu["nivel"] == 0) & (cu["tipo"] == "p")].copy()
    prim["g"] = pd.to_numeric(prim["grupo"], errors="coerce")
    vn = pd.to_numeric(prim["valor"], errors="coerce")
    ent = vn.notna() & (vn == np.floor(vn))
    prim["v_entero"] = ent
    prim["v"] = np.where(ent, vn.fillna(0), 0).astype(np.int64)
    prim = prim.rename(columns={"color_base": "color"})
    prim = prim.sort_values(["kh_id", "orden", "fila"], kind="stable")
    return prim, [(kh, d.reset_index(drop=True)) for kh, d in prim.groupby("kh_id", sort=True)]


def secuencia_kh0696():
    cg = pd.read_excel(X696, sheet_name="CordGroups")
    c = pd.read_excel(X696, sheet_name="Cords")
    p2g = {}
    gid = 0
    for txt in cg.iloc[:, 0].dropna().astype(str):
        m = re.search(r"\((\d+)\s*-\s*(\d+)\)", txt)
        if m:
            for i in range(int(m.group(1)), int(m.group(2)) + 1):
                p2g[i] = gid
        else:
            m2 = re.search(r"\((\d+)\)", txt)
            if not m2:
                continue
            p2g[int(m2.group(1))] = gid
        gid += 1
    p = c[c["Cord_Name"].astype(str).str.fullmatch(r"p\d+")].reset_index(drop=True)
    num = p["Cord_Name"].str[1:].astype(int)
    d = pd.DataFrame({
        "orden": num, "cuerda": p["Cord_Name"],
        "g": [float(p2g[i]) if i in p2g else np.nan for i in num],
        "v": p["Value"].fillna(0).round().astype(np.int64),
        "v_entero": True,
        "color": p["Color"].fillna("").astype(str).str.split(":").str[0],
        "union": p["Attachment"], "largo": p["Length"], "held_out": "0"})
    return [("KH0696", d.sort_values("orden").reset_index(drop=True))]


def recuentos_compuerta(prim, D, mq, cu, expuestos):
    """Reproduce §0.3 con las mismas reglas de 00_compuerta_P08b.py."""
    out = {}
    g = prim["g"]
    desg = {"solo_0": 0, "solo_ge1": 0, "mezcla_0_y_ge1": 0, "todo_nulo": 0}
    q_con_nulo = 0
    for kh, d in prim.groupby("kh_id"):
        gg = d["g"]
        q_con_nulo += int(gg.isna().any())
        v = gg.dropna()
        if v.empty:
            desg["todo_nulo"] += 1
        elif (v == 0).all():
            desg["solo_0"] += 1
        elif (v >= 1).all():
            desg["solo_ge1"] += 1
        else:
            desg["mezcla_0_y_ge1"] += 1
    out["B7_duplicados_kh_orden_primarios"] = int(prim.duplicated(["kh_id", "orden"]).sum())
    out["B7_grupo"] = {
        "quipus_con_colgantes_primarios": int(prim["kh_id"].nunique()),
        "quipus_sin_colgantes_primarios": int(mq["kh_id"].nunique() - prim["kh_id"].nunique()),
        **desg,
        "quipus_con_algun_grupo_nulo": q_con_nulo,
        "cuerdas_primarias_grupo_nulo": int(g.isna().sum()),
        "cuerdas_primarias_grupo_no_entero": int((g.notna() & (g != np.floor(g))).sum()),
    }
    kh = np.array(D["kh"])
    sing = D["ell"] == 1
    e_kh = kh[D["e_q"]]
    conf = ~np.isin(e_kh, MOTIVADORES)
    Ck = e_kh[conf]
    eJ = D["Jv"][D["e_q"]][conf]
    eL, eD = D["e_L"][conf] == 1, D["e_D"][conf] == 1
    ge20 = D["e_ge20"][conf] == 1
    c_cords = D["e_run"][conf]
    c_color = D["c_color"][D["start"][c_cords]]
    c_ho = D["c_held_out"][D["start"][c_cords]]
    porq = pd.Series(Ck).value_counts()
    jq = {k: D["Jv"][i] for i, k in enumerate(D["kh"])}
    ge2 = porq[porq >= 2]
    K = [k for k in ge2.index if jq[k] >= 4]
    sing_ent = D["c_entero"][D["start"][sing]]
    nconf = int(conf.sum())
    out["recuentos"] = {
        "rachas_singleton_total": int(sing.sum()),
        "quipus_con_rachas_singleton": int(len(set(D["q"][sing].tolist()))),
        "singletons_valor_no_entero_o_nulo_R8": int((~sing_ent.astype(bool)).sum()),
        "elegibles_corpus": int(len(e_kh)),
        "quipus_con_elegibles_corpus": int(len(set(e_kh))),
        "elegibles_motivadores": {m: int((e_kh == m).sum()) for m in MOTIVADORES},
        "N_conf": nconf,
        "Q_conf": int(len(set(Ck))),
        "N_conf_por_J_v_B2c": {"J_v<=1": int((eJ <= 1).sum()), "J_v==2": int((eJ == 2).sum()),
                               "J_v==3": int((eJ == 3).sum()), "J_v>=4": int((eJ >= 4).sum())},
        "fraccion_N_conf_informativa_M_grp_R2": round(int((eJ >= 2).sum()) / nconf, 4),
        "N_conf_informativos_M_grp_J_v_ge2": int((eJ >= 2).sum()),
        "N_conf_solo_izquierda": int((eL & ~eD).sum()),
        "N_conf_solo_derecha": int((~eL & eD).sum()),
        "N_both_P08b2": int((eL & eD).sum()),
        "Q_both_P08b2": int(len(set(Ck[eL & eD]))),
        "N_ge20_P08b3": int(ge20.sum()),
        "Q_ge20_P08b3": int(len(set(Ck[ge20]))),
        "quipus_con_ge2_elegibles": int(len(ge2)),
        "quipus_con_ge2_elegibles_y_J_v_ge4_K_P08b5": int(len(K)),
        "elegibles_en_K_P08b5": int(sum(porq[k] for k in K)),
        "elegibles_sin_color_base": int(sum(c is None for c in c_color)),
        "elegibles_held_out": int(np.sum(c_ho.astype(bool))),
        "quipus_held_out_con_elegibles": int(len(set(Ck[c_ho.astype(bool)]))),
        "KH0696_en_maestro": bool((cu["kh_id"] == "KH0696").any()),
        "quipus_rachas_ge90pct_singleton_R10": int(D["R10"].sum()),
    }
    cob = {c: round(float(prim[c2].notna().mean()), 4)
           for c, c2 in (("color_base", "color"), ("union", "union"), ("largo", "largo"))}
    cob.update({c: round(float(mq[c].notna().mean()), 4) for c in ["region", "museo", "created_by"]})
    out["cobertura_columnas_primarios"] = cob
    ex = set(expuestos)
    out["B9_expuestos"] = {"n_quipus": len(ex),
                           "elegibles_conf_en_expuestos": int(np.isin(Ck, list(ex)).sum()),
                           "quipus_expuestos_con_elegibles": int(len(set(Ck) & ex))}
    return out, sorted(K)


def comparar(obs, ref, ruta=""):
    difs = []
    for k, v in ref.items():
        if isinstance(v, dict):
            difs += comparar(obs.get(k, {}), v, ruta + k + ".")
        elif obs.get(k) != v:
            difs.append(f"{ruta}{k}: congelado {v} / recalculado {obs.get(k)}")
    return difs


# =============================================================================
# P08b.5 y descriptivo por quipu
# =============================================================================
def p_por_quipu(D, ST, q, ss_q, nB, exacto=True, fl_obs=None):
    """p_k = max(p_M2, p_M_grp) para T_{1,k}. ss_q: SeedSequence del quipu (se divide en [M2, M_grp])."""
    e0, e1 = D["q_e_off"][q], D["q_e_off"][q + 1]
    if fl_obs is None:
        fl_obs, _, _ = observado(D)
    T = int(H_de(fl_obs[e0:e1]).sum())
    s_m2, s_mg = ss_q.spawn(2)
    fl, _, _ = correr_nulo("M2", np.random.default_rng(s_m2), D, ST, nB, q=q)
    T2b = H_de(fl).sum(axis=1)
    p_m2 = p_sup(T2b, T)
    r0, r1 = D["q_r_off"][q], D["q_r_off"][q + 1]
    pos = np.array([r for r in range(r0, r1) if D["valid"][r]], dtype=np.int64)
    sums = [int(D["S"][r]) for r in pos]
    no = n_ord(sums) if len(sums) else 1
    info = {"T1": T, "E_M2": round(float(T2b.mean()), 4), "p_M2": p_m2, "J_v": len(sums),
            "n_ord": no, "p_min_M_grp": 1.0 / no}
    if no == 1:
        info.update(p_M_grp=1.0, E_M_grp=float(T), exacto=True)
    elif exacto and no <= NORD_EXACTO:
        filas = np.array(multiset_perms(sums), dtype=np.int64)
        Tg = enumerar_T1(filas, pos, D["S"], D["ident"], *args_eval(D), e0, e1)
        info.update(p_M_grp=float(np.mean(Tg >= T)), E_M_grp=round(float(Tg.mean()), 4), exacto=True)
    else:
        fl, _, _ = correr_nulo("M_grp", np.random.default_rng(s_mg), D, ST, nB, q=q)
        Tg = H_de(fl).sum(axis=1)
        info.update(p_M_grp=p_sup(Tg, T), E_M_grp=round(float(Tg.mean()), 4), exacto=False)
    info["p_k"] = max(info["p_M2"], info["p_M_grp"])
    return info


# =============================================================================
# §5 Mapa de tres convenciones
# =============================================================================
@njit(cache=True)
def nulo_mapa(rng, nB, cv_obs, ptr2, idx2, ptrG, idxG, t_val, t_ptr, t_idx,
              b_first, b_last, b_start, b_end, b_aoth_first, b_aoth_last):
    """Conv. 1 (T de P01.3b) bajo M2 de corpus y conv. 3 (borde) bajo M2 intra-grupo.
    Devuelve frecuencias de acierto por instancia (para E por estrato)."""
    nt = len(t_val)
    nb = len(b_start)
    eT = np.zeros(nt)
    eH = np.zeros(nb)
    eF = np.zeros(nb)
    cv = cv_obs.copy()
    cw = cv_obs.copy()
    dum = np.zeros(len(cv_obs), dtype=np.int64)
    buf = np.zeros(len(cv_obs) + 1, dtype=np.int64)
    for b in range(nB):
        barajar(rng, ptr2, idx2, 0, len(ptr2) - 1, cv_obs, cv, dum, dum, buf)
        for t in range(nt):
            s = 0
            for u in range(t_ptr[t], t_ptr[t + 1]):
                s += cv[t_idx[u]]
            if s == t_val[t]:
                eT[t] += 1
        barajar(rng, ptrG, idxG, 0, len(ptrG) - 1, cv_obs, cw, dum, dum, buf)
        for i in range(nb):
            s = 0
            for c in range(b_start[i], b_end[i]):
                s += cw[c]
            f = cw[b_start[i]]
            l = cw[b_end[i] - 1]
            if b_aoth_first[i] >= 2 and f == s - f:
                eH[i] += 1
            if b_aoth_last[i] >= 2 and l == s - l:
                eF[i] += 1
    return eT / nB, eH / nB, eF / nB


def to_int_p01(x):
    """to_int de 36_corpus_maestro/03_ejecutar_P01.py (sin cambios)."""
    if x is None or x == "" or (isinstance(x, float) and np.isnan(x)):
        return None
    try:
        return int(round(float(x)))
    except Exception:
        return None


def conv_T(cu, D, filtro):
    """Convención 1, regla de P01.3b (eval_top_cords_stratum) importada sin cambios:
    v > 0 y v == suma del grupo (g_cur - 1) si existe; si no, del grupo g_cur; quipus con >= 2 grupos."""
    filas = []
    kh2q = {k: i for i, k in enumerate(D["kh"])}
    prim = cu[(cu["nivel"] == 0) & (cu["tipo"] == "p")]
    for kh, d in cu[filtro(cu)].groupby("kh_id"):
        dp = prim[prim["kh_id"] == kh]
        gs = defaultdict(int)
        for g, v in zip(dp["grupo"], dp["valor"]):
            gi, vi = to_int_p01(g), to_int_p01(v)
            if gi is not None and vi is not None:
                gs[gi] += vi
        if len(gs) < 2:
            continue
        q = kh2q[kh]
        c0, c1 = D["q_c_off"][q], D["q_c_off"][q + 1]
        for _, c in d.iterrows():
            v = to_int_p01(c["valor"])
            if v is None or v <= 0:
                continue
            gc = to_int_p01(c["grupo"])
            if gc is None:
                continue
            tgt = gc - 1 if (gc - 1) in gs else (gc if gc in gs else None)
            if tgt is None:
                continue
            idx = [i for i in range(c0, c1) if D["c_g"][i] == tgt]
            filas.append({"kh_id": kh, "cuerda": c["cuerda"], "valor": v, "grupo_obj": tgt,
                          "S_obj": gs[tgt], "acierto": int(v == gs[tgt]), "idx": idx})
    return filas


def conv_borde(D):
    filas = []
    for r in range(len(D["S"])):
        if D["ell"][r] < 3:
            continue
        a, b = D["start"][r], D["end"][r]
        vv = D["cv"][a:b]
        S = int(vv.sum())
        af = int((vv[1:] > 0).sum())
        al = int((vv[:-1] > 0).sum())
        filas.append({"run": r, "kh_id": D["kh"][D["q"][r]], "start": a, "end": b,
                      "orden_primera": int(D["c_orden"][a]), "orden_ultima": int(D["c_orden"][b - 1]),
                      "v_primera": int(vv[0]), "v_ultima": int(vv[-1]), "S": S,
                      "a_otras_primera": af, "a_otras_ultima": al,
                      "cabecera": int(af >= 2 and vv[0] == S - vv[0]),
                      "pie": int(al >= 2 and vv[-1] == S - vv[-1])})
    return filas


# =============================================================================
# Principal
# =============================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prueba", action="store_true")
    ap.add_argument("--humo", action="store_true")
    args = ap.parse_args()
    global B, B_MAPA, AQUI_OUT
    if args.humo:
        B, B_MAPA, AQUI_OUT = 50, 20, AQUI / "_humo"
        AQUI_OUT.mkdir(exist_ok=True)
    t0 = time.time()
    log(f"P08b v1.1 — 01_ejecutar_P08b.py {'(MODO PRUEBA: solo motivadores)' if args.prueba else ''}")
    log(f"Python {platform.python_version()}, numpy {np.__version__}, pandas {pd.__version__}, "
        f"numba {numba.__version__}; semilla {SEMILLA}; B = {B}")
    salida = {"preregistro": "P08b v1.1", "semilla": SEMILLA, "B": B,
              "entorno": {"python": platform.python_version(), "numpy": np.__version__,
                          "pandas": pd.__version__, "numba": numba.__version__}}

    # ---------------- §0.1 hashes
    log("§0.1 insumos:")
    salida["insumos"] = verificar_hashes()
    if not all(v["coincide"] for v in salida["insumos"].values()):
        salida["estado"] = "INSUMOS_ALTERADOS"
        salida["veredicto_global"] = "NO_EJECUTADO"
        return terminar(salida, args)

    mq, cu = cargar()
    prim, secs = secuencias_maestro(cu)
    if args.humo:
        secs = humo_m2(secs)
    D = construir(secs)
    kh = np.array(D["kh"])
    expuestos = pd.read_csv(AQUI / "quipus_expuestos_P08b.csv", dtype=str)["kh_id"].tolist()

    # ---------------- §0.3 recompuerta
    comp = json.loads((AQUI / "compuerta_P08b.json").read_text(encoding="utf-8"))
    rec, K_list = recuentos_compuerta(prim, D, mq, cu, expuestos)
    ref = {k: comp[k] for k in ("B7_duplicados_kh_orden_primarios", "B7_grupo", "recuentos",
                                "cobertura_columnas_primarios")}
    ref["B9_expuestos"] = {k: comp["B9_expuestos"][k] for k in
                           ("n_quipus", "elegibles_conf_en_expuestos", "quipus_expuestos_con_elegibles")}
    difs = comparar(rec, ref)
    salida["recompuerta"] = {"diferencias": difs, "recuentos": rec}
    log(f"§0.3 recompuerta: {'OK (todos los recuentos coinciden)' if not difs else difs}")
    if difs and not args.humo:
        salida["estado"] = "COMPUERTA_FALLADA"
        salida["veredicto_global"] = "NO_EJECUTADO"
        return terminar(salida, args)

    ST = estratos(D)
    # M_sing_corpus (R7): elegibles confirmatorios, estratos clase × región; estratos de 1 se fusionan
    reg_q = mq.set_index("kh_id")["region"].reindex(D["kh"]).fillna("SIN_REGION").to_numpy()
    e_kh = kh[D["e_q"]]
    conf = ~np.isin(e_kh, MOTIVADORES)
    estr = defaultdict(list)
    for e in np.where(conf)[0]:
        r = D["e_run"][e]
        estr[(clase_digitos(D["S"][r]), reg_q[D["e_q"][e]])].append(int(r))
    grupos, resto = [], defaultdict(list)
    for (c, _), lst in sorted(estr.items(), key=lambda x: (x[0][0], str(x[0][1]))):
        if len(lst) > 1:
            grupos.append(lst)
        else:
            resto[c].extend(lst)
    grupos += [resto[c] for c in sorted(resto)]
    ST["M_sing_corpus"] = csr(grupos)

    ss = np.random.SeedSequence(SEMILLA)
    hijos = dict(zip(HIJOS, ss.spawn(7)))

    fl_o, km_o, kmid_o = observado(D)
    if args.prueba:
        return modo_prueba(D, ST, fl_o, km_o, t0)

    # máscaras de singletons
    ex = np.isin(e_kh, expuestos)
    r10 = D["R10"][D["e_q"]]
    ge20 = D["e_ge20"] == 1
    v_e = D["S"][D["e_run"]]
    Hobs = H_de(fl_o)
    H3obs = H3_de(km_o)

    # ---------------- nulos de corpus (B = 10 000)
    NUL = {}
    for nombre, sem in (("M2", hijos["M2"]), ("M_grp", hijos["M_grp"]), ("M_sing", hijos["M_sing"]),
                        ("M_sing_corpus", hijos["M_sing_corpus"]),
                        ("M_grp_estr", hijos["M_grp"].spawn(1)[0])):
        t1 = time.time()
        NUL[nombre] = correr_nulo(nombre, np.random.default_rng(sem), D, ST, B)
        log(f"  nulo {nombre}: B = {B} en {time.time() - t1:.1f} s")

    def T1(fl, m, bits=3):
        return ((fl & bits) != 0)[..., m].sum(axis=-1)

    def T3(km, m):
        return H3_de(km)[..., m].sum(axis=-1)

    def prueba(estadistico, m, nulos=("M2", "M_grp")):
        Tobs = int(estadistico(fl_o, km_o, kmid_o, m))
        out = {"T_obs": Tobs}
        for n in nulos:
            fl, km, kmid = NUL[n]
            out[n] = resumen(estadistico(fl, km, kmid, m), Tobs)
        if "M2" in out and "M_grp" in out:
            out["p_prim"] = max(out["M2"]["p"], out["M_grp"]["p"])
        return out

    est_T1 = lambda fl, km, kmid, m: T1(fl, m)
    est_T1tol = lambda fl, km, kmid, m: T1(fl, m, 12)
    est_T1id = lambda fl, km, kmid, m: T1(fl, m, 48)
    est_izq = lambda fl, km, kmid, m: T1(fl, m, 1)
    est_der = lambda fl, km, kmid, m: T1(fl, m, 2)
    est_T3 = lambda fl, km, kmid, m: T3(km, m)
    est_T3id = lambda fl, km, kmid, m: T3(kmid, m)
    TODOS = ("M2", "M_grp", "M_sing", "M_sing_corpus", "M_grp_estr")

    def R1(r):
        mE = max(r["M2"]["E"], r["M_grp"]["E"])
        dif = r["T_obs"] - mE
        ok = dif >= 3 if mE < 2 else (r["T_obs"] / mE >= 1.5 and dif >= 3)
        return {"max_E": mE, "razon": round(r["T_obs"] / mE, 4) if mE > 0 else None,
                "diferencia": round(dif, 4), "cumple": bool(ok)}

    # ---------------- P08b.1
    log("P08b.1 ...")
    p1 = prueba(est_T1, conf, TODOS)
    p1["N"] = int(conf.sum())
    p1["R1_tamano"] = R1(p1)
    sec1 = {
        "S_TOL": prueba(est_T1tol, conf),
        "S_IDENT": prueba(est_T1id, conf),
        "muestra_completa_con_motivadores": prueba(est_T1, np.ones_like(conf), TODOS),
        "S_EXP": prueba(est_T1, conf & ~ex, TODOS),
        "sin_R10": prueba(est_T1, conf & ~r10),
        "solo_izquierda": prueba(est_izq, conf),
        "solo_derecha": prueba(est_der, conf),
        "por_valor": {},
    }
    sec1["S_EXP"]["N"] = int((conf & ~ex).sum())
    sec1["sin_R10"]["N"] = int((conf & ~r10).sum())
    for nom, (lo, hi) in {"10-49": (10, 49), "50-99": (50, 99), ">=100": (100, 10 ** 12)}.items():
        m = conf & (v_e >= lo) & (v_e <= hi)
        sec1["por_valor"][nom] = prueba(est_T1, m) | {"N": int(m.sum())}
    p1["secundarios"] = sec1
    # aciertos a la vez izq y der, grupos idénticos
    p1["aciertos_ambos_lados"] = int(((fl_o & 3) == 3)[conf].sum())

    # ---------------- P08b.3
    log("P08b.3 ...")
    m3 = conf & ge20
    p3 = prueba(est_T3, m3, TODOS)
    p3["N"] = int(m3.sum())
    p3["R1_tamano"] = R1(p3)
    k1 = (km_o & 1) != 0
    kge2 = H3obs
    p3["desglose"] = {
        "solo_k1": int((k1 & ~kge2)[m3].sum()),
        "solo_k_ge2": int((~k1 & kge2)[m3].sum()),
        "ambos": int((k1 & kge2)[m3].sum()),
    }
    kmin = np.array([next((k for k in range(1, 7) if (x >> (k - 1)) & 1), 0) for x in km_o])
    kmin2 = np.array([next((k for k in range(2, 7) if (x >> (k - 1)) & 1), 0) for x in km_o])
    p3["desglose_k_min_entre_H3"] = {"2": int(((kmin2 == 2) & kge2 & m3).sum()),
                                     "3": int(((kmin2 == 3) & kge2 & m3).sum()),
                                     "4-6": int(((kmin2 >= 4) & kge2 & m3).sum())}
    p3["secundarios"] = {
        "S_IDENT": prueba(est_T3id, m3),
        "S_EXP": prueba(est_T3, m3 & ~ex, TODOS),
        "muestra_completa_con_motivadores": prueba(est_T3, ge20, TODOS),
    }
    p3["secundarios"]["S_EXP"]["N"] = int((m3 & ~ex).sum())

    # ---------------- P08b.2
    log("P08b.2 ...")
    both = conf & (D["e_L"] == 1) & (D["e_D"] == 1)

    def d_por_quipu(fl):
        izq = ((fl & 1) != 0) & ((fl & 2) == 0)
        der = ((fl & 2) != 0) & ((fl & 1) == 0)
        return izq, der

    izq, der = d_por_quipu(fl_o)
    qs_both = sorted(set(D["e_q"][both].tolist()))
    dq = {}
    for q in qs_both:
        m = both & (D["e_q"] == q)
        dq[q] = (int(izq[m].sum()), int(der[m].sum()))
    d_arr = np.array([a - b for a, b in dq.values()], dtype=np.int64)
    T2 = int(d_arr.sum())

    def signo(dvals, sem):
        dv = dvals[dvals != 0]
        Q2 = len(dv)
        if Q2 == 0:
            return {"Q2": 0, "p": 1.0, "exacto": True}
        Tobs = abs(int(dv.sum()))
        if Q2 <= 14:
            sg = ((np.arange(2 ** Q2)[:, None] >> np.arange(Q2)) & 1) * 2 - 1
            Tb = np.abs(sg @ dv)
            return {"Q2": Q2, "p": float(np.mean(Tb >= Tobs)), "exacto": True}
        rng = np.random.default_rng(sem)
        sg = rng.integers(0, 2, size=(B, Q2)) * 2 - 1
        Tb = np.abs(sg @ dv)
        return {"Q2": Q2, "p": p_sup(Tb, Tobs), "exacto": False}

    p2 = {"N_both": int(both.sum()), "Q_both": len(qs_both), "T2": T2,
          "aciertos_solo_izq": int(izq[both].sum()), "aciertos_solo_der": int(der[both].sum()),
          "aciertos_ambos_lados": int(((fl_o & 3) == 3)[both].sum())}
    p2.update(signo(d_arr, hijos["P08b.2_signo"]))
    p2["d_q"] = {D["kh"][q]: {"n_L": a, "n_D": b, "d": a - b} for q, (a, b) in dq.items() if a or b}
    npos = int((d_arr > 0).sum())
    nz = int((d_arr != 0).sum())
    p2["binomial_bilateral"] = {"n_pos": npos, "n": nz, "p": binom_bilateral(npos, nz)}
    if nz:
        imax = int(np.argmax(np.abs(d_arr)))  # empate: primer kh_id
        d_sin = np.delete(d_arr, imax)
        p2["sin_quipu_max_abs_d"] = {"excluido": D["kh"][qs_both[imax]], "T2": int(d_sin.sum()),
                                     **signo(d_sin, hijos["P08b.2_signo"])}
    # R6: control por escala con M_grp
    fl_g = NUL["M_grp"][0]
    iz_b, de_b = d_por_quipu(fl_g)
    T2b = (iz_b[:, both].sum(axis=1) - de_b[:, both].sum(axis=1)).astype(np.int64)
    if T2 > 0:
        p_r6 = p_sup(T2b, T2)
    elif T2 < 0:
        p_r6 = p_sup(-T2b, -T2)
    else:
        p_r6 = 1.0
    p2["R6_control_escala_M_grp"] = {"E": round(float(T2b.mean()), 4), "p_unilateral": p_r6}
    desg = {}
    for col in ("region", "museo"):
        mp = mq.set_index("kh_id")[col].fillna("SIN_DATO")
        dd = defaultdict(lambda: [0, 0, 0])
        for q, (a, b) in dq.items():
            k = mp.get(D["kh"][q], "SIN_DATO")
            dd[k][0] += a
            dd[k][1] += b
            dd[k][2] += 1
        desg[col] = {k: {"n_L": v[0], "n_D": v[1], "d": v[0] - v[1], "quipus": v[2]}
                     for k, v in sorted(dd.items())}
    p2["desglose"] = desg

    # ---------------- P08b.4
    log("P08b.4 ...")
    p4 = prueba_color(D, conf, fl_o, hijos["P08b.4"])

    # ---------------- P08b.5
    log("P08b.5 ...")
    kh2q = {k: i for i, k in enumerate(D["kh"])}
    nietos = hijos["P08b.5"].spawn(len(K_list))
    porq = {}
    for k, s in zip(K_list, nietos):
        porq[k] = p_por_quipu(D, ST, kh2q[k], s, B, fl_obs=fl_o)
        porq[k]["en_K"] = True
    pk = np.array([porq[k]["p_k"] for k in K_list])
    qk = bh(pk)
    for k, q in zip(K_list, qk):
        porq[k]["q_BH"] = float(q)
    Kex = [k for k in K_list if k not in expuestos]
    p5 = {"K": len(K_list), "p_Simes": simes(pk),
          "catalogo_BH_q_lt_005": [k for k in K_list if porq[k]["q_BH"] < 0.05],
          "p_k_lt_001": [k for k in K_list if porq[k]["p_k"] < 0.01],
          "curva_p_ordenados": sorted(float(x) for x in pk),
          "quipus_n_ord_1": [k for k in K_list if porq[k]["n_ord"] == 1],
          "S_EXP": {"K": len(Kex), "p_Simes": simes([porq[k]["p_k"] for k in Kex])}}
    # descriptivo: resto de quipus con elegibles (incl. motivadores, held_out) y KH0696.xlsx
    resto = [k for k in sorted(set(e_kh.tolist())) if k not in porq]
    extra = hijos["P08b.5"].spawn(len(resto) + 1)
    for k, s in zip(resto, extra):
        porq[k] = p_por_quipu(D, ST, kh2q[k], s, B, fl_obs=fl_o)
        porq[k]["en_K"] = False
    D696 = construir(secuencia_kh0696())
    ST696 = estratos(D696)
    fl696, km696, _ = observado(D696)
    porq["KH0696"] = p_por_quipu(D696, ST696, 0, extra[-1], B, fl_obs=fl696)
    porq["KH0696"].update(en_K=False, fuente="KH0696.xlsx")
    for k in porq:
        porq[k]["motivador"] = k in MOTIVADORES
        porq[k]["expuesto"] = k in expuestos
        if k != "KH0696":
            m = e_kh == k
            porq[k]["N_elegibles"] = int(m.sum())
            porq[k]["H3"] = int(H3obs[m & ge20].sum())
            porq[k]["held_out"] = bool(D["c_held_out"][D["start"][D["e_run"][m]]].any())
    porq["KH0696"]["N_elegibles"] = int(len(D696["e_run"]))
    porq["KH0696"]["H3"] = int(H3_de(km696).sum())
    p5["descriptivo_p_k_lt_005_todos"] = sorted(
        [k for k in porq if porq[k]["p_k"] < 0.05], key=lambda k: porq[k]["p_k"])
    # cruce con unidades P07b
    arch = pd.read_csv(RAIZ / "42_plantillas_intra_archivo" / "archivos_P07b.csv", dtype=str)
    uni = arch.groupby("kh_id")["unidad_archivo"].apply(lambda s: sorted(set(s))).to_dict()
    p5["cruce_P07b_p_k_lt_001"] = {k: uni.get(k, []) for k in sorted(porq) if porq[k]["p_k"] < 0.01}

    # ---------------- Holm m = 5
    ps = [p1["p_prim"], p2["p"], p3["p_prim"], p4["p"], p5["p_Simes"]]
    ph = holm(np.array(ps))
    ids = ["P08b.1", "P08b.2", "P08b.3", "P08b.4", "P08b.5"]
    salida["holm"] = [{"test": i, "p": float(p), "p_holm": float(h), "rechaza": bool(h < ALFA)}
                      for i, p, h in zip(ids, ps, ph)]
    log("Holm m = 5:")
    for r in salida["holm"]:
        log(f"  {r['test']}: p = {r['p']:.6g}  p_Holm = {r['p_holm']:.6g}  {'RECHAZA' if r['rechaza'] else '-'}")

    # ---------------- §6 árbol
    arbol = veredicto(ph, p1, p2, p3, p4, p5)
    salida.update(arbol)
    log(f"VEREDICTO §6: {arbol['veredicto_global']}")
    log(f"  etiquetas: {arbol['etiquetas']}")

    # ---------------- §4.1 held_out, §4.3 motivadores
    ho = [e for e in range(len(e_kh)) if conf[e] and D["c_held_out"][D["start"][D["e_run"][e]]]]
    salida["held_out_4_1"] = [ficha_singleton(D, e, fl_o, km_o) for e in ho]
    salida["motivadores_4_3"] = {k: {**{x: porq[k][x] for x in ("N_elegibles", "T1", "H3", "p_M2",
                                                                 "p_M_grp", "n_ord")},
                                     "singletons": [ficha_singleton(D696 if k == "KH0696" else D, e,
                                                                    fl696 if k == "KH0696" else fl_o,
                                                                    km696 if k == "KH0696" else km_o)
                                                    for e in (range(len(D696["e_run"])) if k == "KH0696"
                                                              else np.where(e_kh == k)[0])]}
                                 for k in MOTIVADORES}

    # ---------------- §5 mapa
    log("§5 mapa de convenciones ...")
    mapa = mapa_convenciones(D, ST, cu, mq, fl_o, km_o, NUL["M2"], expuestos,
                             np.random.default_rng(ss.spawn(9)[7]))
    salida["mapa_5"] = mapa["resumen"]

    salida["P08b.1"], salida["P08b.2"], salida["P08b.3"], salida["P08b.4"], salida["P08b.5"] = p1, p2, p3, p4, p5
    salida["R8"] = {"singletons_no_entero_o_nulo": rec["recuentos"]["singletons_valor_no_entero_o_nulo_R8"],
                    "cuerdas_en_grupos_multi_no_entero_o_nulo":
                        int((~D["c_entero"].astype(bool))[np.isin(D["c_run"], np.where(D["ell"] >= 2)[0])].sum()),
                    "cambios_de_clase_3_a_4": ST["R8_cambios_de_clase"]}
    salida["estado"] = "EJECUTADO"
    salida["tiempo_s"] = round(time.time() - t0, 1)

    # ---------------- salidas tabulares
    sing = tabla_singletons(D, fl_o, km_o, kmid_o, conf, ex, NUL["M2"])
    sing.to_csv(AQUI_OUT / "singletons_P08b.csv", index=False, lineterminator="\n")
    qp = pd.DataFrame([{"kh_id": k, **{x: v for x, v in porq[k].items()}} for k in sorted(porq)])
    qp.to_csv(AQUI_OUT / "quipus_P08b.csv", index=False, lineterminator="\n")
    mapa["tabla"].to_csv(AQUI_OUT / "mapa_convenciones.csv", index=False, lineterminator="\n")
    fichas(D, D696, porq, fl_o, km_o, fl696, km696)
    return terminar(salida, args)


def ficha_singleton(D, e, fl, km):
    r = D["e_run"][e]
    c = D["start"][r]
    return {"kh_id": D["kh"][D["e_q"][e]], "cuerda": D["c_cuerda"][c], "orden": int(D["c_orden"][c]),
            "valor": int(D["S"][r]), "S_izq": int(D["S"][r - 1]) if D["e_L"][e] else None,
            "S_der": int(D["S"][r + 1]) if D["e_D"][e] else None,
            "H_izq": bool(fl[e] & 1), "H_der": bool(fl[e] & 2), "H": bool(fl[e] & 3),
            "H3": bool(H3_de(km[e])), "km": int(km[e])}


def prueba_color(D, conf, fl_o, sem):
    ne = len(D["e_run"])
    filas = []
    sin_color = empates = ref_insuf = 0
    for e in np.where(conf)[0]:
        r = D["e_run"][e]
        c = D["start"][r]
        col = D["c_color"][c]
        if col is None:
            sin_color += 1
            continue
        ref = r - 1 if D["e_L"][e] else r + 1
        H = bool(fl_o[e] & 3)
        ref_a = (r - 1 if fl_o[e] & 1 else r + 1) if H else ref

        def modas(rr, attr):
            vals = [D[attr][i] for i in range(D["start"][rr], D["end"][rr])]
            kn = [x for x in vals if x is not None]
            if not kn or (attr == "c_color" and len(kn) < 0.5 * len(vals)):
                return None
            cnt = Counter(kn)
            mx = max(cnt.values())
            return {k for k, v in cnt.items() if v == mx}

        mo = modas(ref, "c_color")
        if mo is None:
            ref_insuf += 1
            continue
        empates += len(mo) > 1
        mo_a = modas(ref_a, "c_color")
        mu = modas(ref, "c_union")
        un = D["c_union"][c]
        lg = [D["c_largo"][i] for i in range(D["start"][ref], D["end"][ref]) if D["c_largo"][i] is not None]
        lv = D["c_largo"][c]
        filas.append({"e": e, "q": D["e_q"][e], "H": int(H), "X": int(col not in mo),
                      "Xa": int(mo_a is not None and col not in mo_a),
                      "W": int(col == "W"),
                      "U": int(un is not None and mu is not None and un not in mu),
                      "Lg": int(lv is not None and len(lg) > 0 and lv > float(np.median(lg))),
                      "empate": int(len(mo) > 1)})
    F = pd.DataFrame(filas)
    g = F.groupby("q")["H"].agg(["sum", "size"])
    info_q = g[(g["sum"] >= 1) & (g["sum"] < g["size"])].index
    F = F[F["q"].isin(info_q)].sort_values(["q", "e"]).reset_index(drop=True)
    n_sum = int(F["H"].sum())
    uno = g.loc[info_q]
    q1 = uno[uno["sum"] == 1].index
    out = {"sin_color_excluidos": sin_color, "ref_color_insuficiente_excluidos": ref_insuf,
           "quipus_informativos": int(len(info_q)), "sumadores_en_informativos": n_sum,
           "singletons_en_informativos": int(len(F)), "empates_de_moda_en_informativos": int(F["empate"].sum()),
           "empates_de_moda_todos": int(empates), "quipus_con_1_sumador": int(len(q1))}
    if len(info_q) < 5 or n_sum < 10:
        out.update(p=1.0, estado="NO_EVALUABLE")
        return out
    rng = np.random.default_rng(sem)
    qarr = F["q"].to_numpy()
    H = F["H"].to_numpy()
    sin1 = ~np.isin(qarr, q1)
    cols = {"X": F["X"].to_numpy(), "Xa": F["Xa"].to_numpy(), "W": F["W"].to_numpy(),
            "U": F["U"].to_numpy(), "Lg": F["Lg"].to_numpy()}
    obs = {k: int((H * v).sum()) for k, v in cols.items()}
    obs["X_sin_1sumador"] = int((H * cols["X"])[sin1].sum())
    Tb = {k: np.zeros(B, dtype=np.int64) for k in obs}
    for b in range(B):
        o = np.lexsort((rng.random(len(H)), qarr))
        Hb = H[o]
        for k, v in cols.items():
            Tb[k][b] = (Hb * v).sum()
        Tb["X_sin_1sumador"][b] = (Hb * cols["X"])[sin1].sum()
    res = {k: resumen(Tb[k], obs[k]) for k in obs}
    out.update(T4=obs["X"], E=res["X"]["E"], p=res["X"]["p"], estado="EVALUADO",
               tasa_X_sumadores=round(obs["X"] / n_sum, 4),
               tasa_X_no_sumadores=round(int(((1 - H) * cols["X"]).sum()) / max(1, int((1 - H).sum())), 4),
               secundarios={"R3_ref_grupo_acertado": res["Xa"], "R4_sin_quipus_1_sumador": res["X_sin_1sumador"],
                            "blanco_W": res["W"], "union_distinta": res["U"], "largo_mayor_mediana": res["Lg"]})
    return out


def veredicto(ph, p1, p2, p3, p4, p5):
    rej = [h < ALFA for h in ph]
    et = {}

    def calif(p, rechaza, exp_p):
        suf = []
        if rechaza and "M_sing" in p and p["M_sing"]["p"] >= ALFA and p["M_sing_corpus"]["p"] >= ALFA:
            suf.append("_ESCALA_NO_DESCARTADA")
        if rechaza and exp_p >= ALFA:
            suf.append("_DEPENDE_DE_EXPUESTOS")
        return suf

    # P08b.1
    a1 = rej[0] and p1["R1_tamano"]["cumple"]
    id1 = p1["secundarios"]["S_IDENT"]["p_prim"] < ALFA
    suf1 = calif(p1, a1, p1["secundarios"]["S_EXP"]["p_prim"])
    n1 = "2a" if a1 and id1 else ("2b" if a1 else "2c")
    et["P08b.1"] = {"2a": "TOTALIZACION_SINGLETON_REAL", "2b": "TOTALIZACION_SINGLETON_TRIVIAL",
                    "2c": "SIN_EXCESO_SINGLETON"}[n1] + ("".join(suf1) if n1 != "2c" else "")
    # P08b.3
    a3 = rej[2] and p3["R1_tamano"]["cumple"]
    id3 = p3["secundarios"]["S_IDENT"]["p_prim"] < ALFA
    suf3 = calif(p3, a3, p3["secundarios"]["S_EXP"]["p_prim"])
    n3 = "3a" if a3 and id3 else ("3b" if a3 else "3c")
    if n3 != "3c" and p3["desglose"]["solo_k_ge2"] == 0:
        et["P08b.3"] = "MULTIGRUPO_REDUCIBLE_A_K1" + "".join(suf3)
    else:
        et["P08b.3"] = {"3a": "TOTALIZACION_MULTIGRUPO_REAL", "3b": "TOTALIZACION_MULTIGRUPO_TRIVIAL",
                        "3c": "SIN_EXCESO_MULTIGRUPO"}[n3] + ("".join(suf3) if n3 != "3c" else "")
    conv = n1 in ("2a", "2b")
    # P08b.2
    if rej[1]:
        if conv:
            et["P08b.2"] = ("TOTAL_DESPUES_DEL_GRUPO" if p2["T2"] > 0 else "TOTAL_COMO_CABECERA") + \
                (" (explicable_por_escala)" if p2["R6_control_escala_M_grp"]["p_unilateral"] >= ALFA else "")
        else:
            et["P08b.2"] = "ASIMETRIA_SIN_CONVENCION_ESTABLECIDA"
    else:
        et["P08b.2"] = "SIN_DIRECCION_PREFERENTE"
    # P08b.4
    if p4.get("estado") == "NO_EVALUABLE":
        et["P08b.4"] = "NO_EVALUABLE"
    elif rej[3]:
        et["P08b.4"] = "SUMADORES_MARCADOS" if conv else "SUMADORES_MARCADOS_SIN_CONVENCION"
    else:
        et["P08b.4"] = "SIN_MARCAJE_DIFERENCIAL"
    # P08b.5
    suf5 = ["_DEPENDE_DE_EXPUESTOS"] if rej[4] and p5["S_EXP"]["p_Simes"] >= ALFA else []
    et["P08b.5"] = ("QUIPUS_TOTALIZADORES_IDENTIFICADOS" if rej[4] else "SIN_QUIPU_INDIVIDUAL_SIGNIFICATIVO") \
        + "".join(suf5)
    # conclusión global (primera regla que se cumple)
    if n1 == "2a" and not suf1 and rej[4]:
        g, s = "CONVENCION_DE_TOTALIZACION_SINGLETON_CONFIRMADA", suf5
    elif n1 == "2a":
        g, s = "CONVENCION_CONFIRMADA_CON_RESERVAS", suf1 + (suf5 if rej[4] else [])
    elif n1 == "2b":
        g, s = "CONVENCION_TRIVIAL", suf1
    elif n3 in ("3a", "3b"):
        g, s = "TOTALIZACION_SOLO_MULTIGRUPO", suf3
    elif rej[4]:
        g, s = "CONVENCION_LOCAL", suf5
    else:
        g, s = "PATRON_DE_P08_NO_REPLICA_FUERA_DE_MUESTRA", []
    s = list(dict.fromkeys(s))
    return {"etiquetas": et, "nodos": {"P08b.1": n1, "P08b.3": n3},
            "veredicto_global": g + "".join(s)}


def mapa_convenciones(D, ST, cu, mq, fl_o, km_o, nulo_m2, expuestos, rng):
    kh = np.array(D["kh"])
    nq = len(kh)
    tT = conv_T(cu, D, lambda c: c["fuente_cuerda"] == "okr_rescate_T")
    bd = conv_borde(D)
    # estratos M2 intra-grupo para convención 3 (rachas ell >= 3, por clase)
    gl = []
    for b in bd:
        for k in (1, 2, 3, 4):
            g = [c for c in range(b["start"], b["end"]) if clase_digitos(D["cv"][c]) == k]
            if len(g) > 1:
                gl.append(g)
    ptrG, idxG = csr(gl)
    allT = tT
    t_ptr, t_idx = csr([t["idx"] for t in allT])
    eT, eH, eF = nulo_mapa(rng, B_MAPA, D["cv"], *ST["M2"], ptrG, idxG,
                           np.array([t["valor"] for t in allT], dtype=np.int64), t_ptr, t_idx,
                           np.zeros(len(bd), dtype=np.int64), np.zeros(len(bd), dtype=np.int64),
                           np.array([b["start"] for b in bd], dtype=np.int64),
                           np.array([b["end"] for b in bd], dtype=np.int64),
                           np.array([b["a_otras_primera"] for b in bd], dtype=np.int64),
                           np.array([b["a_otras_ultima"] for b in bd], dtype=np.int64))
    for t, e in zip(allT, eT):
        t["E"] = float(e)
    for b, h, f in zip(bd, eH, eF):
        b["E_cab"], b["E_pie"] = float(h), float(f)
    nT = len(tT)
    # por quipu
    flm2 = nulo_m2[0]
    EH = H_de(flm2).mean(axis=0)
    EH3 = H3_de(nulo_m2[1]).mean(axis=0)
    filas = []
    for q in range(nq):
        k = kh[q]
        e0, e1 = D["q_e_off"][q], D["q_e_off"][q + 1]
        tq = [t for t in tT if t["kh_id"] == k]
        bq = [b for b in bd if b["kh_id"] == k]
        filas.append({"kh_id": k,
                      "T_n": len(tq), "T_aciertos": sum(t["acierto"] for t in tq), "T_E": sum(t["E"] for t in tq),
                      "sing_n": int(e1 - e0), "sing_H": int(H_de(fl_o[e0:e1]).sum()),
                      "sing_E": float(EH[e0:e1].sum()),
                      "sing_H3": int((H3_de(km_o[e0:e1]) & (D["e_ge20"][e0:e1] == 1)).sum()),
                      "sing_H3_E": float((EH3[e0:e1] * (D["e_ge20"][e0:e1] == 1)).sum()),
                      "borde_n": len(bq), "borde_cab": sum(b["cabecera"] for b in bq),
                      "borde_pie": sum(b["pie"] for b in bq),
                      "borde_E": sum(b["E_cab"] + b["E_pie"] for b in bq),
                      "R10": bool(D["R10"][q]), "motivador": k in MOTIVADORES, "expuesto": k in expuestos})
    T = pd.DataFrame(filas)
    meta = mq.set_index("kh_id")[["region", "museo", "created_by"]].fillna("SIN_DATO")
    T = T.join(meta, on="kh_id")
    T["borde_aciertos"] = T["borde_cab"] + T["borde_pie"]
    T["c1"] = T["T_aciertos"] > 0
    T["c2"] = T["sing_H"] > 0
    T["c3"] = T["borde_aciertos"] > 0

    def agrega(df):
        r = {"quipus": int(len(df))}
        for c, n, a, E in (("T", "T_n", "T_aciertos", "T_E"),
                           ("singleton", "sing_n", "sing_H", "sing_E"),
                           ("singleton_H3", "sing_n", "sing_H3", "sing_H3_E"),
                           ("borde", "borde_n", "borde_aciertos", "borde_E")):
            obs = int(df[a].sum())
            e = float(df[E].sum())
            r[c] = {"candidatos": int(df[n].sum()), "instancias": obs, "quipus": int((df[a] > 0).sum()),
                    "E_M2": round(e, 3), "razon": round(obs / e, 3) if e > 0 else None}
        r["borde"]["cabecera"] = int(df["borde_cab"].sum())
        r["borde"]["pie"] = int(df["borde_pie"].sum())
        return r

    res = {"global": agrega(T), "sin_R10": agrega(T[~T["R10"]]), "solo_R10": agrega(T[T["R10"]]),
           "sin_motivadores_ni_expuestos": agrega(T[~T["motivador"] & ~T["expuesto"]])}
    for col in ("region", "museo", "created_by"):
        res["por_" + col] = {k: agrega(g) for k, g in T.groupby(col)}
    co = Counter(zip(T["c1"], T["c2"], T["c3"]))
    res["coocurrencia_quipus_T_singleton_borde"] = {
        f"T={int(a)},sing={int(b)},borde={int(c)}": int(n) for (a, b, c), n in sorted(co.items())}
    res["T_instancias_lista"] = [{k: v for k, v in t.items() if k != "idx"} for t in tT if t["acierto"]]
    res["T_n_cuerdas_P01_3b"] = nT
    res["borde_instancias_lista"] = [{k: b[k] for k in ("kh_id", "orden_primera", "orden_ultima", "v_primera",
                                                         "v_ultima", "S", "cabecera", "pie")}
                                     for b in bd if b["cabecera"] or b["pie"]]
    return {"resumen": res, "tabla": T}


def tabla_singletons(D, fl, km, kmid, conf, ex, nulo_m2):
    rows = []
    for e in range(len(D["e_run"])):
        r = D["e_run"][e]
        c = D["start"][r]
        q = D["e_q"][e]
        x = int(km[e])
        rows.append({
            "quipu_id": D["kh"][q], "orden": int(D["c_orden"][c]), "cuerda": D["c_cuerda"][c],
            "grupo": int(D["g"][r]), "segmento": int(D["seg"][r]), "valor": int(D["S"][r]),
            "L": int(D["e_L"][e]), "D": int(D["e_D"][e]),
            "S_izq": int(D["S"][r - 1]) if D["e_L"][e] else None,
            "S_der": int(D["S"][r + 1]) if D["e_D"][e] else None,
            "a_izq": int(D["a"][r - 1]) if D["e_L"][e] else None,
            "a_der": int(D["a"][r + 1]) if D["e_D"][e] else None,
            "H": int(bool(fl[e] & 3)), "H_izq": int(bool(fl[e] & 1)), "H_der": int(bool(fl[e] & 2)),
            "H_tol": int(bool(fl[e] & 12)), "ge20": int(D["e_ge20"][e]),
            "H3": int(bool(D["e_ge20"][e]) and bool(x & 0b111110)),
            "k_min": next((k for k in range(1, 7) if (x >> (k - 1)) & 1), 0) if D["e_ge20"][e] else 0,
            "ident_izq": int(D["ident"][r - 1]) if D["e_L"][e] else None,
            "ident_der": int(D["ident"][r + 1]) if D["e_D"][e] else None,
            "color_norm": D["c_color"][c], "union": D["c_union"][c], "largo": D["c_largo"][c],
            "J_v": int(D["Jv"][q]), "motivador": int(D["kh"][q] in MOTIVADORES),
            "expuesto_P08b": int(bool(ex[e])), "held_out": int(D["c_held_out"][c]),
            "R10": int(D["R10"][q]), "confirmatorio": int(bool(conf[e]))})
    return pd.DataFrame(rows)


def fichas(D, D696, porq, fl_o, km_o, fl696, km696):
    dest = AQUI_OUT / "fichas"
    dest.mkdir(exist_ok=True)
    sel = sorted({k for k, v in porq.items() if v.get("q_BH", 1) < 0.05 or v["p_k"] < 0.01} | set(MOTIVADORES))
    for k in sel:
        DD, fl, km = (D696, fl696, km696) if k == "KH0696" else (D, fl_o, km_o)
        q = 0 if k == "KH0696" else DD["kh"].index(k)
        v = porq[k]
        lin = [f"# Ficha P08b — {k}", "",
               f"- en K: {v['en_K']}; motivador: {v['motivador']}; expuesto: {v['expuesto']}",
               f"- T1 = {v['T1']} de {v['N_elegibles']} elegibles; H3 = {v['H3']}; J_v = {v['J_v']}; "
               f"n_ord = {v['n_ord']}",
               f"- p_M2 = {v['p_M2']:.4g}; p_M_grp = {v['p_M_grp']:.4g} ({'exacto' if v['exacto'] else 'B'}); "
               f"p_k = {v['p_k']:.4g}" + (f"; q_BH = {v['q_BH']:.4g}" if "q_BH" in v else ""), "",
               "| racha | grupo | seg | ℓ | válida | cuerdas (orden:valor/color) | S | singleton elegible |",
               "|---:|---:|---:|---:|:---:|---|---:|---|"]
        for r in range(DD["q_r_off"][q], DD["q_r_off"][q + 1]):
            cs = " ".join(f"{DD['c_orden'][c]}:{DD['cv'][c]}/{DD['c_color'][c] or '?'}"
                          for c in range(DD["start"][r], DD["end"][r]))
            e = DD["run2e"][r]
            tag = ""
            if e >= 0:
                x = int(km[e])
                hs = []
                if fl[e] & 1:
                    hs.append("= izq")
                if fl[e] & 2:
                    hs.append("= der")
                ks = [str(kk) for kk in range(2, 7) if (x >> (kk - 1)) & 1]
                if ks and DD["e_ge20"][e]:
                    hs.append("acumulado k=" + ",".join(ks))
                tag = "**" + "; ".join(hs) + "**" if hs else "elegible, sin acierto"
            lin.append(f"| {r - DD['q_r_off'][q]} | {DD['g'][r]} | {DD['seg'][r]} | {DD['ell'][r]} | "
                       f"{'sí' if DD['valid'][r] else ''} | {cs} | {DD['S'][r]} | {tag} |")
        (dest / f"{k}.md").write_text("\n".join(lin) + "\n", encoding="utf-8", newline="\n")


def modo_prueba(D, ST, fl_o, km_o, t0):
    ss = np.random.SeedSequence([SEMILLA, 999])
    for k in MOTIVADORES[:3]:
        q = D["kh"].index(k)
        e0, e1 = D["q_e_off"][q], D["q_e_off"][q + 1]
        log(f"{k}: elegibles {e1 - e0}, H = {int(H_de(fl_o[e0:e1]).sum())}, "
            f"H3 = {int((H3_de(km_o[e0:e1]) & (D['e_ge20'][e0:e1] == 1)).sum())}")
        for e in range(e0, e1):
            log(f"   {ficha_singleton(D, e, fl_o, km_o)}")
        log(f"   {p_por_quipu(D, ST, q, ss.spawn(1)[0], 500, fl_obs=fl_o)}")
    D6 = construir(secuencia_kh0696())
    f6, k6, _ = observado(D6)
    log(f"KH0696.xlsx: rachas S = {D6['S'].tolist()} ell = {D6['ell'].tolist()}")
    for e in range(len(D6["e_run"])):
        log(f"   {ficha_singleton(D6, e, f6, k6)}")
    t1 = time.time()
    correr_nulo("M2", np.random.default_rng(1), D, ST, 200)
    correr_nulo("M_grp", np.random.default_rng(1), D, ST, 200)
    log(f"tiempo 2 × 200 réplicas de corpus: {time.time() - t1:.1f} s (total {time.time() - t0:.1f} s)")


def humo_m2(secs):
    """--humo: sustituye los valores por una réplica M2 (ciega a las igualdades reales)."""
    rng = np.random.default_rng([SEMILLA, 777])
    out = []
    for kh, d in secs:
        d = d.copy()
        g = d["g"].to_numpy(dtype=float)
        v = d["v"].to_numpy().copy()
        cl = np.array([clase_digitos(x) for x in v])
        for k in (1, 2, 3, 4):
            ix = np.where((cl == k) & ~np.isnan(g))[0]
            v[ix] = v[rng.permutation(ix)]
        d["v"] = v
        out.append((kh, d))
    return out


def terminar(salida, args):
    if args.prueba:
        return
    with open(AQUI_OUT / "resultados_P08b.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
        f.write("\n")
    (AQUI_OUT / "trazas").mkdir(exist_ok=True)
    log(f"Tiempo total: {salida.get('tiempo_s')} s")
    (AQUI_OUT / "trazas" / "01_P08b.log").write_text("\n".join(LOG) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
