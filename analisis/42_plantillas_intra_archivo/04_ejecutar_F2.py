#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
04_ejecutar_F2.py — P07b v1.1 (sellado 3452fd58…fcc8e), etapa E2, Familia 2 (§5).

- Evalúa los m_F2 = 4,128 pares de pares_P07b.csv (m_A = 1,891, m_B = 2,237) con ESCALON_2 (n_std = 200):
  Cohorte A: T_A = max(z_ex, z_tol), filtro de tramo, nulos N1/N2/N3 (N2 exacto si D <= 1e5), p_A = max.
  Cohorte B: T_B estandarizado con N_B1, filtro de grupos, nulos N_B1/N_B2, p_B = max; NMI de color_base.
  Besag–Clifford orientado a la decisión (B0 = 50 -> B1 = 2,000 -> secuencial h = 10, L = 2e6, poda A5):
  rango 1 = umbral del nivel a alpha_F2 = 0.0167 (el más estricto); "no rechazable" = CP 99.9 % por encima
  de max(1e-3, umbral BH vigente del nivel a 0.05), con reapertura final (§5.3).
- Los 4 pares NO_RECHAZABLE_N2 se evalúan aparte (descriptivo, fuera de m_F2).
- B6: p real de todos los pares; p_holm_bh = 1 para p_forzado_1 en Simes y BH/BY ponderados.
- Holm {F1a, F1b, F2} (§5.2), BH/BY ponderados, BH sin ponderar, sensibilidad EXPUESTO_P07, SIN_RESOLUCION_F2.
- Especificidad §5.4 (corpus P99 ±30 % e intra-archivo P90) y verificación A4 (§0) sobre candidatos de Etapa 2 (A).

Salidas: F2_pares.csv, F2_resumen.json, trazas/04_F2.log. No modifica insumos sellados.
"""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _motor_P07b as M  # noqa: E402

DIR = M.DIR
ROOT = M.ROOT
TRAZAS = M.TRAZAS

N_STD_E = 200                     # ESCALON_2 (benchmark_E1.json)
HOLM = (0.05 / 3, 0.025, 0.05)
P_EXACTO = 1e-3                   # §9: reporte completo de p <= 1e-3 con resolución exacta
P_VAL = 1e-2                      # métricas de valores
P_NMI_B = 5e-3                    # NMI en B


class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        print(msg, flush=True)
        self.f.write(msg + "\n")
        self.f.flush()


TRAZAS.mkdir(exist_ok=True)
log = Tee(TRAZAS / "04_F2.log")


def load_mod(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gumbel_p(T, t_obs):
    mu, sd = float(np.mean(T)), float(np.std(T, ddof=1))
    if sd <= 0:
        return 1.0
    beta = sd * math.sqrt(6.0) / math.pi
    z = (t_obs - (mu - 0.5772156649 * beta)) / beta
    return math.exp(-z) if z > 50 else -math.expm1(-math.exp(-z))


# ============================================================================================ BH / BY / Simes
def q_weighted(p, w, by=False):
    """q ajustados de BH ponderado (Genovese et al. 2006; m = len(p)); BY multiplica por sum 1/k."""
    m = len(p)
    r = np.asarray(p, float) / np.asarray(w, float)
    o = np.argsort(r, kind="stable")
    k = np.arange(1, m + 1)
    adj = m * r[o] / k
    if by:
        adj *= np.sum(1.0 / k)
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    q = np.empty(m)
    q[o] = np.minimum(adj, 1.0)
    return q


def simes_weighted(p, w):
    m = len(p)
    r = np.sort(np.asarray(p, float) / np.asarray(w, float), kind="stable")
    return float(min(1.0, np.min(m * r / np.arange(1, m + 1))))


def bh_thr_by_level(p, w, alpha, w_lv):
    """Umbral BH vigente del nivel: alpha * w_nivel * max(k_rech, 1) / m."""
    q = q_weighted(p, w)
    k = int((q <= alpha).sum())
    return {lv: alpha * wl * max(k, 1) / len(p) for lv, wl in w_lv.items()}


def holm(ps):
    names = sorted(ps, key=lambda x: ps[x])
    out, alive = {}, True
    for i, n in enumerate(names):
        thr = HOLM[i]
        rej = alive and ps[n] <= thr
        out[n] = dict(p=ps[n], paso=i + 1, umbral=thr, rechazada=bool(rej))
        alive = rej
    return out


# ============================================================================================ evaluación por par
class Ctx:
    def __init__(self, corp, thr_r1, w_lv, m):
        self.corp = corp
        self.thr_r1 = thr_r1          # umbral rango 1 a 0.0167 por nivel
        self.thr_bh = {lv: P_EXACTO for lv in w_lv}   # se actualiza durante la corrida
        self.w_lv = w_lv
        self.m = m


def bh_fn(ctx, nivel, override=None):
    if override is not None:
        return lambda: override
    return lambda: max(P_EXACTO, ctx.thr_bh.get(nivel, P_EXACTO))


def eval_A(ctx, a, b, nivel, thr_bh_override=None, keep=False):
    corp = ctx.corp
    o = M.observe_A(corp, a, b, N_STD_E)
    qa, qb = o["qa"], o["qb"]
    rec = dict(T=float(o["T_A"]), z_ex=float(o["z_ex"]), z_tol=float(o["z_tol"]), variante=o["variante"],
               S_ex=float(o["S_ex"]), S_tol=float(o["S_tol"]), n_aln=o["n_aln"], filtro=o["filtro_ok"],
               H_a=o["H"][0], H_b=o["H"][1], ncol_a=o["uniq_col"][0], ncol_b=o["uniq_col"][1], rev=int(o["rev"]),
               len_a=len(qa["ca"]), len_b=len(qb["ca"]),
               D_par=int(min(qa["D_quipu"] * qb["D_quipu"], M.D_CAP)) if (qa["use_grp"] and qb["use_grp"]) else -1)
    if not o["filtro_ok"]:
        rec.update(p_real=1.0, etapa="FILTRO", estado="", p_N1=np.nan, p_N2=np.nan, p_N3=np.nan, p_gumbel=np.nan,
                   p_N2_exacto=False, n_rep_max=0, ge_lim=np.nan, cota="")
        return (rec, o) if keep else rec
    seed = M.pair_seed("F2A", a, b)
    rf = M.rep_fn_A(o, seed)
    rec["p_gumbel"] = gumbel_p(rf(M.NULL_N2, 0, N_STD_E), o["T_A"])
    exact_ok = bool(qa["use_grp"] and qb["use_grp"] and qa["D_quipu"] * qb["D_quipu"] <= M.D_EXACTO_MAX)
    nulls = [M.NULL_N1, M.NULL_N3] if exact_ok else [M.NULL_N1, M.NULL_N2, M.NULL_N3]
    bc = M.besag_clifford_decision(rf, nulls, o["T_A"], ctx.thr_r1[nivel], bh_fn(ctx, nivel, thr_bh_override))
    p = {k: bc["p"].get(k, np.nan) for k in (M.NULL_N1, M.NULL_N2, M.NULL_N3)}
    p_par = bc["p_par"]
    if exact_ok and p_par <= 0.06:
        p[M.NULL_N2] = M.exact_p_N2_A(o)
        p_par = max(p_par, p[M.NULL_N2])
    lim = max(bc["p"], key=lambda k: bc["p"][k])
    names = {M.NULL_N1: "N1", M.NULL_N2: "N2", M.NULL_N3: "N3"}
    rec.update(p_real=float(p_par), etapa=bc["etapa"], estado=bc["estado"].get(lim, ""),
               p_N1=p[M.NULL_N1], p_N2=p[M.NULL_N2], p_N3=p[M.NULL_N3], p_N2_exacto=exact_ok,
               n_rep_max=max(bc["n_rep"].values()), ge_lim=bc["ge"][lim], n_rep_lim=bc["n_rep"][lim],
               nulo_limitante=names[lim], cota=";".join(names[k] for k, v in bc["cota"].items() if v),
               estados=";".join(f"{names[k]}:{v}" for k, v in bc["estado"].items() if v))
    return (rec, o) if keep else rec


def obs_B(corp, a, b):
    qa, qb = corp["B"][a], corp["B"][b]
    S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], corp["max_sz"])
    sB, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
    return qa, qb, S, float(sB), int(rev), oi, oj


def eval_B(ctx, a, b, nivel, thr_bh_override=None):
    corp = ctx.corp
    qa, qb, S, sB, rev, oi, oj = obs_B(corp, a, b)
    ok = M.group_filter_B(qa, qb, oi, oj)
    S32 = np.ascontiguousarray(S, np.float32)
    mu, sd = M.std_params_B(S32, M.pair_seed("F2B|std", a, b), N_STD_E)
    T = (sB - mu) / sd
    rec = dict(T=float(T), S_B=sB, n_aln=len(oi), filtro=bool(ok), rev=rev, len_a=len(qa["sz"]), len_b=len(qb["sz"]),
               p_gumbel=np.nan)
    if not ok:
        rec.update(p_real=1.0, etapa="FILTRO", estado="", p_B1=np.nan, p_B2=np.nan, n_rep_max=0, cota="")
        return rec
    seed = np.uint64(M.pair_seed("F2B", a, b))
    g32 = np.float32(M.GAP_EX)

    def rf(null_id, rep0, nrep):
        return M.reps_B(S32, g32, 1 if null_id == M.NULL_B1 else 2, seed, null_id, rep0, nrep, mu, sd)
    bc = M.besag_clifford_decision(rf, [M.NULL_B1, M.NULL_B2], T, ctx.thr_r1[nivel], bh_fn(ctx, nivel, thr_bh_override))
    lim = max(bc["p"], key=lambda k: bc["p"][k])
    names = {M.NULL_B1: "B1", M.NULL_B2: "B2"}
    rec.update(p_real=float(bc["p_par"]), etapa=bc["etapa"], estado=bc["estado"].get(lim, ""),
               p_B1=bc["p"][M.NULL_B1], p_B2=bc["p"][M.NULL_B2], n_rep_max=max(bc["n_rep"].values()),
               ge_lim=bc["ge"][lim], n_rep_lim=bc["n_rep"][lim], nulo_limitante=names[lim],
               cota=";".join(names[k] for k, v in bc["cota"].items() if v),
               estados=";".join(f"{names[k]}:{v}" for k, v in bc["estado"].items() if v))
    return rec


def values_A(corp, a, b):
    qa, qb = corp["A"][a], corp["A"][b]
    Sex = M.build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    _, _, oi, oj = M.sw_traceback(Sex, M.GAP_EX)          # tramo de la variante exacta (§4)
    va, vb, pb = qa["va"][oi], qb["va"][oj], qb["pos_in_g"][oj]
    out = M.evaluate_values(va, vb, pb, M.pair_seed("F2|val", a, b))
    out["tasa_tol_val"] = tol_rate(va, vb)
    return out


def values_B(corp, a, b):
    qa, qb, _, _, rev, oi, oj = obs_B(corp, a, b)
    va, vb, pb = [], [], []
    for t in range(len(oi)):
        xa, xb = qa["grp_val"][oi[t]], qb["grp_val"][oj[t]]
        nb = len(xb)
        posb = np.arange(nb)[::-1] if rev == 1 else np.arange(nb)
        L = min(len(xa), nb)
        va.extend(xa[:L])
        vb.extend(xb[posb[:L]])
        pb.extend(posb[:L])
    va, vb, pb = (np.asarray(x, np.int64) for x in (va, vb, pb))
    out = M.evaluate_values(va, vb, pb, M.pair_seed("F2|val", a, b))
    out["tasa_tol_val"] = tol_rate(va, vb)
    return out


def tol_rate(va, vb):
    """P07 §3.2 (R4): tolerancia ±1 en un dígito restringida a min(a, b) >= 10."""
    m = (va > 0) & (vb > 0)
    if m.sum() < 8:
        return np.nan
    a, b = va[m].astype(np.int64), vb[m].astype(np.int64)
    m10 = np.minimum(a, b) >= 10
    if int(m10.sum()) == 0:
        return np.nan
    d10 = np.abs(a[m10] - b[m10])
    return float(np.mean((d10 == 0) | (d10 == 1) | (d10 == 10) | (d10 == 100) | (d10 == 1000)))


# ============================================================================================ especificidad §5.4
def S_A_pair(corp, a, x):
    qa, qx = corp["A"][a], corp["A"][x]
    Sex = M.build_S_ex(qa["ca"], qa["ba"], qx["ca"], qx["ba"], corp["n_col"], corp["n_base"])
    Stol = M.build_S_tol(qa["ca"], qa["ba"], qx["ca"], qx["ba"], corp["n_col"], corp["n_base"])
    return float(M.sw_traceback(Sex, M.GAP_EX)[0]), float(M.sw_traceback(Stol, M.GAP_TOL)[0])


def S_B_pair(corp, a, x):
    return obs_B(corp, a, x)[3]


def comparators(q, elig, regs, cohort, corp, excl):
    if cohort == "A":
        L = len(corp["A"][q]["ca"])
        same = [x for x in elig if regs.get(x) == regs.get(q) and x not in excl]
        X = [x for x in same if abs(len(corp["A"][x]["ca"]) - L) <= 0.30 * L]
        return X if len(X) >= 10 else same
    L = len(corp["B"][q]["sz"])
    return [x for x in elig if x not in excl and abs(len(corp["B"][x]["sz"]) - L) <= 0.30 * L]


def specificity(corp, row, rec, elig, regs, units_of, members, cache):
    a, b, c = row["kh_A"], row["kh_B"], row["cohorte"]
    excl = {a, b}

    def S(u, x):
        k = (c, u, x) if u < x else (c, x, u)
        if k not in cache:
            cache[k] = S_A_pair(corp, u, x) if c == "A" else (S_B_pair(corp, u, x),)
        return cache[k]
    vi = 0 if (c == "B" or rec.get("variante") == "ex") else 1
    s_ab = S(a, b)
    out = {}
    # (1) recíproca frente al corpus (B5)
    ok_v = []
    for v in ([0, 1] if c == "A" else [0]):
        res = True
        p99s = []
        for q in (a, b):
            X = comparators(q, elig[c], regs, c, corp, excl)
            sx = np.array([S(q, x)[v] for x in X])
            p99 = float(np.percentile(sx, 99)) if len(sx) else -np.inf
            p99s.append(p99)
            res &= s_ab[v] > p99
        ok_v.append(bool(res))
        tag = ("ex" if v == 0 else "tol") if c == "A" else "B"
        out[f"spec_corpus_{tag}"] = bool(res)
        out[f"P99_a_{tag}"], out[f"P99_b_{tag}"] = p99s
    out["spec_corpus"] = ok_v[vi] if c == "A" else ok_v[0]
    # (2) intra-archivo (unidades con >= 4 miembros)
    us = units_of.get((a, b), [])
    Xs = sorted({x for u in us if len(members[u]) >= 4 for x in members[u] if x in elig[c]} - excl)
    big = [u for u in us if len(members[u]) >= 4]
    if big and len(Xs) >= 1:
        sx = np.array([S(q, x)[vi] for q in (a, b) for x in Xs])
        p90 = float(np.percentile(sx, 90))
        out.update(P90_archivo=p90, n_X_archivo=len(Xs), spec_archivo=bool(s_ab[vi] > p90))
    else:
        out.update(P90_archivo=np.nan, n_X_archivo=len(Xs), spec_archivo=None)
    if not out["spec_corpus"]:
        out["especificidad"] = "FORMULARIO_GENERICO_DEL_CORPUS"
    elif out["spec_archivo"] is None:
        out["especificidad"] = "SIN_UNIDAD_GE4"
    else:
        out["especificidad"] = "PLANTILLA_DE_PAR" if out["spec_archivo"] else "PLANTILLA_DE_ARCHIVO"
    return out


# ============================================================================================ main
def main():
    t0 = time.time()
    log(f"=== 04_ejecutar_F2.py — P07b v1.1, Familia 2 ({time.strftime('%Y-%m-%dT%H:%M:%S')}) ===")
    rep = M.verify_hashes_p07b(require_e1=True)
    assert all(rep.values())
    log(f"[HASH] {len(rep)}/{len(rep)} SHA-256 (§0.2 + preregistro + E0 + E1/MANIFEST) coinciden")
    b6b = json.loads((DIR / "B6b.json").read_text(encoding="utf-8"))
    den = json.loads((DIR / "denominadores_P07b.json").read_text(encoding="utf-8"))
    bench = json.loads((DIR / "benchmark_E1.json").read_text(encoding="utf-8"))
    f1 = json.loads((DIR / "F1.json").read_text(encoding="utf-8"))
    assert bench["escalon_congelado"] == "ESCALON_2"
    log(f"[CONF] B6b = {b6b.get('veredicto')}; escalón {bench['escalon_congelado']} (n_std = {N_STD_E}); "
        f"{M.get_num_threads()} hilos Numba")

    pares = pd.read_csv(DIR / "pares_P07b.csv")
    nr = pd.read_csv(DIR / "pares_no_rechazables_N2_P07b.csv")
    m = len(pares)
    assert m == den["m_F2"] == 4128 and (pares["cohorte"] == "A").sum() == den["mA"] \
        and (pares["cohorte"] == "B").sum() == den["mB"] and int(pares["p_forzado_1"].sum()) == den["n_p_forzado_1"]
    w_lv = {"LOTE": float(den["w_LOTE"]), "PROC": float(den["w_PROC"])}
    thr = den["thresholds"]
    thr_r1 = {"LOTE": thr["0.0167"]["LOTE_rank1"], "PROC": thr["0.0167"]["PROC_rank1"]}
    w = pares["nivel"].map(w_lv).values
    assert abs(w.mean() - 1.0) < 1e-9
    log(f"[DEN] m_F2 = {m:,} (A {den['mA']:,}, B {den['mB']:,}); w_LOTE = {w_lv['LOTE']}, w_PROC = {w_lv['PROC']:.6f}; "
        f"p_forzado_1 = {int(pares['p_forzado_1'].sum())}; rango 1 (0.0167): LOTE {thr_r1['LOTE']:.4g}, PROC {thr_r1['PROC']:.4g}")

    corp = M.load_corpus_p07b()
    ctx = Ctx(corp, thr_r1, w_lv, m)

    # ---------------------------------------------------------------- evaluación
    recs = [None] * m
    order = list(range(m))
    t1 = time.time()
    for n, i in enumerate(order):
        r = pares.iloc[i]
        rec = eval_A(ctx, r["kh_A"], r["kh_B"], r["nivel"]) if r["cohorte"] == "A" else \
            eval_B(ctx, r["kh_A"], r["kh_B"], r["nivel"])
        recs[i] = rec
        if (n + 1) % 200 == 0:
            done = [k for k in range(m) if recs[k] is not None]
            p_cur = np.ones(m)
            for k in done:
                p_cur[k] = 1.0 if pares["p_forzado_1"].iat[k] else recs[k]["p_real"]
            ctx.thr_bh = bh_thr_by_level(p_cur, w, 0.05, w_lv)
            el = time.time() - t1
            log(f"    [EVAL] {n + 1:,}/{m:,} ({el:.0f} s); umbral BH vigente (0.05) LOTE {ctx.thr_bh['LOTE']:.3g}, "
                f"PROC {ctx.thr_bh['PROC']:.3g}")
    log(f"[EVAL] {m:,} pares en {time.time() - t1:.0f} s")

    def p_vectors():
        p_real = np.array([r["p_real"] for r in recs])
        p_hb = np.where(pares["p_forzado_1"].values == 1, 1.0, p_real)
        return p_real, p_hb

    # reapertura (§5.3): pares parados como no rechazables cuyo CP inferior queda por debajo del umbral BH final
    for it in range(3):
        _, p_hb = p_vectors()
        thr_fin = bh_thr_by_level(p_hb, w, 0.05, w_lv)
        reab = []
        for i, rec in enumerate(recs):
            if rec.get("estado") != "NO_RECHAZABLE" or pares["p_forzado_1"].iat[i]:
                continue
            lo, _ = M.cp_interval(rec["ge_lim"], rec["n_rep_lim"])
            if lo <= thr_fin[pares["nivel"].iat[i]] and thr_fin[pares["nivel"].iat[i]] > P_EXACTO:
                reab.append(i)
        log(f"[REAPERTURA {it + 1}] umbral BH final (0.05): LOTE {thr_fin['LOTE']:.3g}, PROC {thr_fin['PROC']:.3g}; "
            f"reabiertos {len(reab)}")
        if not reab:
            break
        for i in reab:
            r = pares.iloc[i]
            ov = thr_fin[r["nivel"]]
            recs[i] = eval_A(ctx, r["kh_A"], r["kh_B"], r["nivel"], ov) if r["cohorte"] == "A" else \
                eval_B(ctx, r["kh_A"], r["kh_B"], r["nivel"], ov)

    # pares NO_RECHAZABLE_N2 (descriptivo, fuera de m_F2)
    nr_out = []
    for _, r in nr.iterrows():
        rec = eval_A(ctx, r["kh_A"], r["kh_B"], r["nivel"]) if r["cohorte"] == "A" else \
            eval_B(ctx, r["kh_A"], r["kh_B"], r["nivel"])
        nr_out.append(dict(par=f"{r['kfg_A']}~{r['kfg_B']}", kh=f"{r['kh_A']}~{r['kh_B']}", cohorte=r["cohorte"],
                           nivel=r["nivel"], D_quipu=int(r["D_quipu"]), inv_D=float(r["inv_D"]),
                           T=round(rec["T"], 4), p_real=rec["p_real"], etapa=rec["etapa"]))
        log(f"[NR_N2] {r['kfg_A']}~{r['kfg_B']} ({r['cohorte']}, {r['nivel']}, 1/D = {r['inv_D']:.3g}): "
            f"T = {rec['T']:.3f}, p = {rec['p_real']:.4g} ({rec['etapa']})")

    # ---------------------------------------------------------------- métricas de valores, Gumbel y NMI
    df = pd.concat([pares.reset_index(drop=True), pd.DataFrame(recs)], axis=1)
    df["par"] = df["kfg_A"] + "~" + df["kfg_B"]
    df["w"] = w
    tv = time.time()
    vals = {}
    for i, r in df.iterrows():
        if r["p_real"] <= P_VAL or r["p_forzado_1"] == 1:
            vals[i] = values_A(corp, r["kh_A"], r["kh_B"]) if r["cohorte"] == "A" else values_B(corp, r["kh_A"], r["kh_B"])
    V = pd.DataFrame.from_dict(vals, orient="index")
    for c in V.columns:
        df[c] = V[c]
    log(f"[VALORES] {len(vals)} pares (p_real <= {P_VAL} o p_forzado_1) x {M.N_VAL} permutaciones ({time.time() - tv:.0f} s)")
    df["NMI"], df["p_NMI"] = np.nan, np.nan
    tn = time.time()
    k_nmi = 0
    for i, r in df[df["cohorte"] == "B"].iterrows():
        if r["filtro"] and (r["p_real"] <= P_NMI_B or r["visto_en_p07"] == 1 or r["control_positivo"] == 1):
            qa, qb, _, _, rev, oi, oj = obs_B(corp, r["kh_A"], r["kh_B"])
            nmi, pn = M.nmi_B(qa, qb, oi, oj, rev, corp["n_base"], M.pair_seed("F2B|nmi", r["kh_A"], r["kh_B"]))
            df.at[i, "NMI"], df.at[i, "p_NMI"] = nmi, pn
            k_nmi += 1
    log(f"[NMI] {k_nmi} pares B x {M.N_NMI:,} permutaciones de bloques de grupo ({time.time() - tn:.0f} s)")

    # ---------------------------------------------------------------- Holm + BH/BY
    p_real, p_hb = p_vectors()
    df["p_holm_bh"] = p_hb
    p_F2 = simes_weighted(p_hb, w)
    ps = {"F1a": float(f1["F1a"]["primario"]["p"]), "F1b": float(f1["F1b"]["p"]), "F2": p_F2}
    H = holm(ps)
    alpha_F2 = H["F2"]["umbral"] if H["F2"]["rechazada"] else None
    log("")
    log("=== Holm (§5.2) ===")
    for n_ in sorted(H, key=lambda x: H[x]["paso"]):
        h = H[n_]
        log(f"[HOLM] paso {h['paso']}: {n_} p = {h['p']:.6g} vs {h['umbral']:.4f} -> {'RECHAZADA' if h['rechazada'] else 'no rechazada'}")
    a_eff = alpha_F2 if alpha_F2 is not None else 0.05
    df["q_BH_w"] = q_weighted(p_hb, w)
    df["q_BY_w"] = q_weighted(p_hb, w, by=True)
    df["q_BH_unw"] = q_weighted(p_hb, np.ones(m))
    p_exp = np.where(df["expuesto_p07"].values == 1, 1.0, p_hb)
    df["q_BH_w_sin_expuesto"] = q_weighted(p_exp, w)
    p_F2_exp = simes_weighted(p_exp, w)
    # N2 limitado (§2.1): 1/D_quipu > alpha * w / m
    inv_D = np.where((df["cohorte"] == "A") & (df["D_quipu"] > 0), 1.0 / df["D_quipu"].clip(lower=1), 0.0)
    df["RESOLUCION_LIMITADA_N2"] = inv_D > a_eff * w / m
    nmi_ok = (df["cohorte"] == "A") | (df["p_NMI"] < 0.05)
    base_rej = (df["q_BH_w"] <= a_eff) & ~df["RESOLUCION_LIMITADA_N2"]
    df["rechazo_BH_w"] = base_rej & (alpha_F2 is not None)
    df["rechazo_BH_w_hipotetico_005"] = base_rej if alpha_F2 is None else base_rej
    df["pasa_BY_w"] = df["q_BY_w"] <= a_eff
    df["pasa_BH_unw"] = df["q_BH_unw"] <= a_eff
    df["pasa_sin_expuesto"] = df["q_BH_w_sin_expuesto"] <= a_eff
    df["pasa_NMI"] = nmi_ok
    df["SOLO_BH"] = base_rej & ~df["pasa_BY_w"]
    df["umbral_rango1_nivel"] = [thr[f"{a_eff:.4f}" if a_eff != 0.05 / 3 else "0.0167"][f"{lv}_rank1"] for lv in df["nivel"]]

    # SIN_RESOLUCION_F2 (§5.3)
    sinres = []
    techo = df.index[df["estado"] == "TECHO"].tolist()
    for i in techo:
        p_min = 1.0 / (M.BC_L + 1)
        pt = p_hb.copy()
        pt[i] = p_min
        rej_min = q_weighted(pt, w)[i] <= a_eff
        rej_act = df.at[i, "q_BH_w"] <= a_eff
        if rej_min and not rej_act and not df.at[i, "p_forzado_1"]:
            sinres.append(df.at[i, "par"])
    log(f"[SIN_RESOLUCION_F2] pares en techo L: {len(techo)}; sin resolución a alpha {a_eff:.4f}: {len(sinres)} {sinres}")

    log(f"[F2] p_F2 (Simes ponderado, p_forzado_1 := 1) = {p_F2:.6g}; sin EXPUESTO_P07 = {p_F2_exp:.6g}; "
        f"alpha_F2 = {alpha_F2}")
    log(f"[F2] pares filtrados (p = 1): A {int(((df.cohorte == 'A') & ~df.filtro.astype(bool)).sum())}, "
        f"B {int(((df.cohorte == 'B') & ~df.filtro.astype(bool)).sum())}; p_real <= 1e-3: {int((df.p_real <= 1e-3).sum())}; "
        f"p_real <= 1e-2: {int((df.p_real <= 1e-2).sum())}")
    log(f"[BH] nivel {a_eff:.4f}{'' if alpha_F2 else ' (HIPOTÉTICO: H_F2 no rechazada)'}: BH_w {int(base_rej.sum())}, "
        f"BY_w {int((base_rej & df.pasa_BY_w).sum())}, BH_unw {int(df.pasa_BH_unw.sum())}, "
        f"sin EXPUESTO {int(df.pasa_sin_expuesto.sum())}; con NMI (B) {int((base_rej & nmi_ok).sum())}")

    # ---------------------------------------------------------------- especificidad §5.4
    e0 = load_mod(DIR / "00_definir_archivos.py", "e0_mod")
    mq = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv", low_memory=False)
    regs = {r["kh_id"]: e0.get_reg(r) for _, r in mq.iterrows()}
    elig = {"A": sorted(k for k, q in corp["A"].items() if len(q["ca"]) >= 10 and q["n_colores"] >= 2
                        and regs.get(k, "UNK") != "UNK"),
            "B": sorted(k for k, q in corp["B"].items() if len(q["sz"]) >= 5 and len(set(q["sz"].tolist())) >= 2)}
    assert len(elig["A"]) == den["n_elig_A"] and len(elig["B"]) == den["n_elig_B"]
    arch = pd.read_csv(DIR / "archivos_P07b.csv")
    members = {u: set(d["kh_id"]) for u, d in arch.groupby("unidad_archivo")}
    units_of = {}
    for u, mem in members.items():
        for x in mem:
            for y in mem:
                if x < y:
                    units_of.setdefault((x, y), []).append(u)
    units_of = {k: v for k, v in units_of.items()}
    for k in list(units_of):
        units_of[(k[1], k[0])] = units_of[k]
    ts = time.time()
    cand = df.index[(df["q_BH_w"] < a_eff) | (df["p_real"] <= P_EXACTO) | (df["p_forzado_1"] == 1)].tolist()
    cache = {}
    spec = {}
    for i in cand:
        r = df.loc[i]
        spec[i] = specificity(corp, r, r.to_dict(), elig, regs, units_of, members, cache)
    SP = pd.DataFrame.from_dict(spec, orient="index")
    for c in SP.columns:
        df[c] = SP[c]
    log(f"[ESPECIFICIDAD] {len(cand)} pares; {len(cache):,} alineamientos de referencia ({time.time() - ts:.0f} s); "
        + ", ".join(f"{k} {v}" for k, v in SP["especificidad"].value_counts().items()))

    # ---------------------------------------------------------------- A4 (candidatos reales de Etapa 2 de A)
    st2 = df[(df["cohorte"] == "A") & df["etapa"].isin(["B1", "SEQ"])]
    a4_lines = []
    a4_ok, a4_d = M._a4_test(corp, list(zip(st2["kh_A"], st2["kh_B"])), a4_lines)
    for l_ in a4_lines:
        log.f.write(l_ + "\n")
    log(f"[A4] {len(st2)} candidatos de Etapa 2 (A): max|f32 - f64| = {a4_d:.3e} -> {'OK' if a4_ok else 'FALLA'}")

    # ---------------------------------------------------------------- salidas
    df["etiqueta"] = np.select(
        [df["control_positivo"] == 1, df["visto_en_p07"] == 1, df["copia_valor_conocida"] == 1, df["expuesto_p07"] == 1],
        ["CONTROL_POSITIVO", "VISTO_EN_P07", "COPIA_DE_VALOR_CONOCIDA", "EXPUESTO_P07"], "")
    df = df.drop(columns=["umbral_rango1_alpha005", "inv_D"], errors="ignore")
    df.to_csv(DIR / "F2_pares.csv", index=False, float_format="%.6g")

    def row_brief(r):
        d = dict(par=r["par"], kh=f"{r['kh_A']}~{r['kh_B']}", cohorte=r["cohorte"], nivel=r["nivel"],
                 T=round(float(r["T"]), 4), p_real=float(r["p_real"]), estado=r["estado"] or r["etapa"],
                 cota=r["cota"] or "", q_BH_w=float(r["q_BH_w"]), q_BY_w=float(r["q_BY_w"]),
                 q_BH_unw=float(r["q_BH_unw"]), q_sin_expuesto=float(r["q_BH_w_sin_expuesto"]),
                 p_forzado_1=int(r["p_forzado_1"]), etiqueta=r["etiqueta"],
                 umbral_rango1=float(r["umbral_rango1_nivel"]),
                 alcanza_rango1=bool(r["p_real"] <= r["umbral_rango1_nivel"]))
        for c in ("p_NMI", "tasa_exacta_val", "exceso_exacto", "rho_val", "p_rho_estrat", "especificidad"):
            if c in r and pd.notna(r[c]):
                d[c] = r[c] if isinstance(r[c], str) else float(r[c])
        return d
    rej = df[df["rechazo_BH_w_hipotetico_005"]].sort_values("p_real")
    rej_list = []
    for _, r in rej.iterrows():
        d = row_brief(r)
        d.update(pasa_BY_w=bool(r["pasa_BY_w"]), pasa_BH_unw=bool(r["pasa_BH_unw"]),
                 pasa_sin_expuesto=bool(r["pasa_sin_expuesto"]), pasa_NMI=bool(r["pasa_NMI"]), SOLO_BH=bool(r["SOLO_BH"]))
        rej_list.append(d)
    repl = {}
    for lab in ("visto_en_p07", "control_positivo", "copia_valor_conocida"):
        repl[lab] = [row_brief(r) for _, r in df[df[lab] == 1].sort_values("p_real").iterrows()]
    out = dict(
        version="P07b v1.1 — E2 Familia 2 (04_ejecutar_F2.py)", fecha=time.strftime("%Y-%m-%dT%H:%M:%S"),
        hashes_verificados=len(rep), B6b_veredicto=b6b.get("veredicto"), escalon="ESCALON_2", n_std=N_STD_E,
        m_F2=m, m_A=int((df.cohorte == "A").sum()), m_B=int((df.cohorte == "B").sum()), w=w_lv,
        holm=H, p_F2=p_F2, p_F2_sin_expuesto=p_F2_exp, alpha_F2=alpha_F2,
        nivel_BH_reportado=a_eff, BH_hipotetico=alpha_F2 is None,
        n_rechazados_BH_w=int(base_rej.sum()), rechazados=rej_list,
        SIN_RESOLUCION_F2=dict(n_techo=len(techo), pares=sinres, activo=bool(sinres)),
        A4=dict(ok=bool(a4_ok), max_abs_delta=a4_d, n_pares=len(st2)),
        replicacion=repl, no_rechazables_N2=nr_out,
        conteos=dict(filtrados_A=int(((df.cohorte == "A") & ~df.filtro.astype(bool)).sum()),
                     filtrados_B=int(((df.cohorte == "B") & ~df.filtro.astype(bool)).sum()),
                     p_le_1e3=int((df.p_real <= 1e-3).sum()), p_le_1e2=int((df.p_real <= 1e-2).sum()),
                     p_le_1e3_no_forzados=int(((df.p_real <= 1e-3) & (df.p_forzado_1 == 0)).sum()),
                     RESOLUCION_LIMITADA_N2=int(df["RESOLUCION_LIMITADA_N2"].sum())),
        top25=[row_brief(r) for _, r in df.sort_values(["p_real", "T"], ascending=[True, False]).head(25).iterrows()],
        segundos=round(time.time() - t0, 1),
    )
    (DIR / "F2_resumen.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=float), encoding="utf-8")

    log("")
    log("=== Replicación p_forzado_1 (p real vs rango 1 del nivel) ===")
    for lab, lst in repl.items():
        for d in lst:
            log(f"[{lab.upper()}] {d['par']} ({d['cohorte']}, {d['nivel']}): T = {d['T']:.3f}, p = {d['p_real']:.4g} "
                f"[{d['estado']}{' cota ' + d['cota'] if d['cota'] else ''}] vs {d['umbral_rango1']:.3g} -> "
                f"{'ALCANZA' if d['alcanza_rango1'] else 'no'}")
    log("")
    log("=== Top 25 por p_real ===")
    for d in out["top25"]:
        log(f"[TOP] {d['par']} ({d['cohorte']}, {d['nivel']}, {d['etiqueta'] or 'nuevo'}): T = {d['T']:.3f}, "
            f"p = {d['p_real']:.4g} [{d['estado']}], q_BH_w = {d['q_BH_w']:.3g}, q_BY_w = {d['q_BY_w']:.3g}")
    log(f"[SALIDA] F2_pares.csv ({len(df):,} filas), F2_resumen.json; tiempo total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
