#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_B7b_potencia.py — E1 de P07b v1.1 (sellado 3452fd58…fcc8e): B7b, potencia sembrada realista (§6.3, §6.4).

  1. Siembras de Cohorte A (§6.3.2) sobre copias en memoria de pares intra-archivo reales (sin p_forzado_1 ni
     NO_RECHAZABLE_N2): celdas decisivas (n_b7 = 50, ESCALON_2) A ruido L = 15 @ LOTE y A ruido L = 20 @ PROC, ambas
     a alfa_F2 = 0.0167 y 0.05; celdas descriptivas (n = 30) L ∈ {10, 15, 20, 30} × {exacta, ruido} @ LOTE y
     L = 30 ruido @ PROC.
  2. Siembras de Cohorte B (§6.3.3): g ∈ {5, 8, 12, 20} × {exacta, ruido ±1} y bicromática (g = 12, 20; p_NMI < 0.05).
  3. Controles positivos reales (§6.3.7) y adicionales descriptivos.
  4. B7b-F1 (§6.3.6, B10): potencia de F1a y F1b con línea base sintética (z de señuelos UR×AS del banco B6b, nunca
     z de pares reales de E2) y siembras locales al par.
  5. Cohorte C exploratoria (§6.4).

Regla de decisión (§5.3, B12, orientada a la decisión): por nulo y umbral th, detenerse como DETECTADO en la primera
réplica n con (h+1)/(n+1) <= th; como NO DETECTADO si h >= 10 con h/n > th (Besag–Clifford), si h+1 > th·(L+1)
(imposible incluso en el techo) o si (h+1)/51 > 0.06 tras B0 = 50; techo L = 2e6. p_par = max de nulos (A5).
N2 exacto por enumeración si D_a·D_b <= 1e5.

No lee ni evalúa F1/F2 de E2. No modifica el preregistro ni 00_definir_archivos.py.
"""
import ast
import hashlib
import importlib.util
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _motor_P07b as M  # noqa: E402

DIR = M.DIR
ROOT = M.ROOT
TRAZAS = M.TRAZAS
TRAZAS.mkdir(exist_ok=True)

N_STD_E = 200          # ESCALON_2
N_B7 = 50              # ESCALON_2: celdas decisivas
N_DESC = 30            # B12.4: celdas descriptivas
K_NOISE = 0.30
H_BC = M.BC_H
L_BC = M.BC_L
N_F1_SIM = 100
N_F1_PERM = 1000
N_F1B_REP = 1000
F1_PIS = (0.02, 0.05, 0.10)
G_F1_B = 8             # siembra B de B7b-F1 (declarado): g = 8 con ruido ±1
K_POOL = 2             # versiones sembradas por par intra en B7b-F1
N_DECOY_A = 2500
N_DECOY_B = 2000
N_C_NULL = 200

import os  # noqa: E402
if os.environ.get("B7B_SMOKE"):   # prueba de humo: no produce salidas válidas
    N_B7, N_DESC, N_F1_SIM, N_F1_PERM, N_F1B_REP, N_DECOY_A, N_DECOY_B, K_POOL = 3, 2, 2, 50, 50, 100, 100, 1


class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        print(msg, flush=True)
        self.f.write(msg + "\n")
        self.f.flush()


log = Tee(TRAZAS / ("02_B7b_smoke.log" if os.environ.get("B7B_SMOKE") else "02_B7b.log"))


def task_seed(tarea, etiqueta):
    return int(hashlib.sha256(f"{M.SEED}|{tarea}|{etiqueta}".encode("utf-8")).hexdigest()[:8], 16)


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [float("nan"), float("nan")]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def fwil(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]"


# ============================================================================================ decisión
def decide(rf, nulls, T_obs, ths, exact=None, tol=1e-4):
    """Regla secuencial orientada a la decisión para varios umbrales a la vez (ver docstring del módulo)."""
    exact = exact or {}
    det = {th: True for th in ths}
    info = {}
    for nid in nulls:
        live = [th for th in ths if det[th]]
        if not live:
            break
        if nid in exact:
            for th in live:
                det[th] = exact[nid] <= th
            info[nid] = dict(p=float(exact[nid]), n=0, h=-1, exacto=True)
            continue
        dec = {}
        h, n, chunk = 0, 0, M.B0
        while len(dec) < len(live):
            cur = min(chunk, L_BC - n)
            if cur <= 0:
                for th in live:
                    dec.setdefault(th, (h + 1) / (L_BC + 1) <= th)
                break
            hits = rf(nid, n, cur) >= T_obs - tol
            H = h + np.cumsum(hits)
            N = n + np.arange(1, cur + 1)
            for th in live:
                if th in dec:
                    continue
                d_ok = np.flatnonzero((H + 1) <= th * (N + 1))
                d_no = np.flatnonzero(((H >= H_BC) & (H > th * N)) | (H + 1 > th * (L_BC + 1)))
                i_ok = d_ok[0] if len(d_ok) else cur
                i_no = d_no[0] if len(d_no) else cur
                if i_ok < cur or i_no < cur:
                    dec[th] = bool(i_ok < i_no)
            h, n = int(H[-1]), int(N[-1])
            if n == M.B0 and (h + 1) / (M.B0 + 1) > 0.06:
                for th in live:
                    dec.setdefault(th, False)
            if h >= H_BC:
                for th in live:
                    dec.setdefault(th, False)
            chunk = min(chunk * 2, 1 << 18)
        for th in live:
            det[th] = det[th] and dec[th]
        info[nid] = dict(p=(h / n) if h >= H_BC else (h + 1) / (n + 1), n=n, h=h, exacto=False)
    p_par = max(v["p"] for v in info.values()) if info else 1.0
    return det, p_par, info


# ============================================================================================ quipus
def make_qA(ca, ba, va, grp_starts, pos_in_g):
    ca = np.ascontiguousarray(ca, dtype=np.int64)
    gs = np.asarray(grp_starts, dtype=np.int64)
    n_grp = len(gs) - 1
    rs = [0] + [i for i in range(1, len(ca)) if ca[i] != ca[i - 1]] + [len(ca)]
    use = 1 if n_grp >= 8 else 0
    D = M.distinct_block_perms([tuple(ca[gs[t]:gs[t + 1]].tolist()) for t in range(n_grp)]) if use else M.D_CAP
    return dict(ca=ca, ba=np.ascontiguousarray(ba, dtype=np.int64), va=np.asarray(va, dtype=np.int64),
                pos_in_g=pos_in_g, run_starts=np.array(rs, dtype=np.int64), grp_starts=gs, use_grp=use,
                n_grp=n_grp, D_quipu=D, n_colores=len(set(ca.tolist())))


def obs_A(qa, qb, corp, std_seed, n_std=N_STD_E):
    Sex = M.build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    Stol = M.build_S_tol(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    s_ex, rev_e, oi_e, oj_e = M.sw_traceback(Sex, M.GAP_EX)
    s_tol, rev_t, oi_t, oj_t = M.sw_traceback(Stol, M.GAP_TOL)
    Sex32 = np.ascontiguousarray(Sex, dtype=np.float32)
    Stol32 = np.ascontiguousarray(Stol, dtype=np.float32)
    o = dict(qa=qa, qb=qb, Sex32=Sex32, Stol32=Stol32, S_ex=s_ex, S_tol=s_tol,
             ex_tramo=(rev_e, oi_e, oj_e))
    if n_std:
        mu_e, sd_e, mu_t, sd_t = M.std_params_A(Sex32, Stol32, qa, qb, std_seed, n_std)
        z_ex, z_tol = (s_ex - mu_e) / sd_e, (s_tol - mu_t) / sd_t
        var, rev, oi, oj = ("ex", rev_e, oi_e, oj_e) if z_ex >= z_tol else ("tol", rev_t, oi_t, oj_t)
        ok, n_aln, _, _, _, _ = M.stretch_stats(qa["ca"], qb["ca"], oi, oj, corp["n_col"])
        o.update(mu=(mu_e, sd_e, mu_t, sd_t), z_ex=float(z_ex), z_tol=float(z_tol), T_A=float(max(z_ex, z_tol)),
                 variante=var, filtro_ok=bool(ok), n_aln=int(n_aln))
    return o


def eval_A(qa, qb, corp, seed_lbl, ths):
    o = obs_A(qa, qb, corp, task_seed("B7b|std", seed_lbl))
    out = dict(T=o["T_A"], z_ex=o["z_ex"], z_tol=o["z_tol"], variante=o["variante"], n_aln=o["n_aln"],
               filtro=o["filtro_ok"])
    if not o["filtro_ok"]:
        out.update(det={th: False for th in ths}, p=1.0, etapa="FILTRO")
        return out, o
    rf = M.rep_fn_A(o, task_seed("B7b", seed_lbl))
    exact = {}
    pe = M.exact_p_N2_A(o)
    if pe is not None:
        exact[M.NULL_N2] = pe
    nulls = [M.NULL_N2, M.NULL_N3, M.NULL_N1]
    det, p_par, info = decide(rf, nulls, o["T_A"], ths, exact)
    out.update(det=det, p=p_par, etapa="SEQ", N2_exacto=pe is not None,
               n_rep=int(sum(v["n"] for v in info.values())))
    return out, o


def eval_B(qa, qb, corp, seed_lbl, ths, need_nmi, max_sz):
    S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], max_sz)
    sB, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
    ok = M.group_filter_B(qa, qb, oi, oj)
    out = dict(n_aln=len(oi), filtro=bool(ok))
    S32 = np.ascontiguousarray(S, np.float32)
    mu, sd = M.std_params_B(S32, task_seed("B7b|stdB", seed_lbl), N_STD_E)
    T = (sB - mu) / sd
    out["T"] = float(T)
    aln = (oi, oj, rev)
    if not ok:
        out.update(det={th: False for th in ths}, det_B={th: False for th in ths}, p=1.0, p_NMI=np.nan, NMI=np.nan)
        return out, T, aln
    seed = np.uint64(task_seed("B7b|B", seed_lbl))
    g32 = np.float32(M.GAP_EX)

    def rf(null_id, rep0, nrep):
        return M.reps_B(S32, g32, 1 if null_id == M.NULL_B1 else 2, seed, null_id, rep0, nrep, mu, sd)
    det, p_par, _ = decide(rf, [M.NULL_B1, M.NULL_B2], T, ths)
    nmi, pn = (np.nan, np.nan)
    if any(det.values()) or need_nmi:
        nmi, pn = M.nmi_B(qa, qb, oi, oj, rev, corp["n_base"], task_seed("B7b|nmi", seed_lbl))
    det_final = {th: bool(det[th] and (not need_nmi or (pn < 0.05))) for th in ths}
    out.update(det=det_final, det_B=det, p=p_par, p_NMI=pn, NMI=nmi)
    return out, T, aln


# ============================================================================================ Cohorte C
@njit(cache=True)
def _nmi_draws(xa, yb_blocks, yb_starts, n_sym, seed, n_perm):
    nb = yb_starts.shape[0] - 1
    L = xa.shape[0]
    out = np.full(n_perm, np.nan)
    for r in range(n_perm):
        st = M.rng_init(seed, 22, r)
        order = np.arange(nb)
        M.rng_shuffle(st, order)
        y = np.full(L, -1, dtype=np.int64)
        pos = 0
        for t in range(nb):
            b = order[t]
            for u in range(yb_starts[b], yb_starts[b + 1]):
                if pos < L:
                    y[pos] = yb_blocks[u]
                pos += 1
        v, nv = M.nmi_int(xa, y, n_sym)
        if nv >= 8:
            out[r] = v
    return out


def z_nmi(qa, qb, oi, oj, rev, n_base, seed):
    xa, blocks = [], []
    for t in range(len(oi)):
        ba = qa["grp_base"][oi[t]]
        bb = qb["grp_base"][oj[t]]
        if rev == 1:
            bb = bb[::-1]
        L = min(len(ba), len(bb))
        xa.extend(ba[:L])
        blocks.append(np.asarray(bb[:L], dtype=np.int64))
    if not blocks:
        return 0.0
    xa = np.asarray(xa, dtype=np.int64)
    yb = np.concatenate(blocks)
    nmi, nv = M.nmi_int(xa, yb, n_base)
    if nv < 8:
        return 0.0
    st = np.cumsum([0] + [len(b) for b in blocks]).astype(np.int64)
    d = _nmi_draws(xa, yb, st, n_base, np.uint64(seed), N_C_NULL)
    d = d[np.isfinite(d)]
    if len(d) < 20 or d.std(ddof=1) <= 0:
        return 0.0
    return float((nmi - d.mean()) / d.std(ddof=1))


def score_C(qa, qb, corp, seed_lbl, max_sz, T_B=None, aln=None):
    """C = (T_B + z_NMI)/sqrt(2): tamaño de grupo estandarizado + similitud de color de grupo estandarizada."""
    if T_B is None:
        S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], max_sz)
        sB, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
        mu, sd = M.std_params_B(np.ascontiguousarray(S, np.float32), task_seed("B7b|C|std", seed_lbl), N_STD_E)
        T_B, aln = (sB - mu) / sd, (oi, oj, rev)
    oi, oj, rev = aln
    zn = z_nmi(qa, qb, oi, oj, rev, corp["n_base"], task_seed("B7b|C|nmi", seed_lbl))
    return float((T_B + zn) / math.sqrt(2.0))


def qB_from_A(q):
    gs = q["grp_starts"]
    sz = np.diff(gs).astype(np.int64)
    return dict(sz=sz, sub=np.zeros(len(sz), dtype=np.int64),
                grp_base=[q["ba"][gs[t]:gs[t + 1]].tolist() for t in range(len(sz))])


# ============================================================================================ siembras
def round_k(L):
    return int(math.floor(K_NOISE * L + 0.5))


class SeederA:
    def __init__(self, corp, regs, elA):
        self.corp = corp
        self.elA = sorted(elA)
        self.col2base = {}
        for q in corp["A"].values():
            for c, b in zip(q["ca"].tolist(), q["ba"].tolist()):
                self.col2base.setdefault(c, b)
        cnt = defaultdict(Counter)
        for kh in self.elA:
            cnt[regs[kh]].update(corp["A"][kh]["ca"].tolist())
        self.reg_freq = {}
        for r, c in cnt.items():
            codes = np.array(sorted(c), dtype=np.int64)
            pr = np.array([c[k] for k in codes], dtype=float)
            self.reg_freq[r] = (codes, pr / pr.sum())
        self.regs = regs
        self._win = {}

    def windows(self, L):
        if L not in self._win:
            w = {}
            for kh in self.elA:
                ca = self.corp["A"][kh]["ca"]
                ok = [s for s in range(len(ca) - L + 1) if len(set(ca[s:s + L].tolist())) >= 3]
                if ok:
                    w[kh] = ok
            self._win[L] = w
        return self._win[L]

    def seed(self, rng, a, b, L, noise, values=False):
        win = self.windows(L)
        donors = [k for k in win if k not in (a, b)]
        dn = donors[rng.integers(len(donors))]
        s0 = win[dn][rng.integers(len(win[dn]))]
        qd = self.corp["A"][dn]
        wc, wb, wv = qd["ca"][s0:s0 + L].copy(), qd["ba"][s0:s0 + L].copy(), qd["va"][s0:s0 + L].copy()
        out = []
        for idx, kh in enumerate((a, b)):
            q = self.corp["A"][kh]
            ca, ba, va = q["ca"].copy(), q["ba"].copy(), q["va"].copy()
            st = int(rng.integers(0, len(ca) - L + 1))
            c_ins, b_ins = wc.copy(), wb.copy()
            if noise and idx == 1:
                codes, pr = self.reg_freq[self.regs[kh]]
                for pos in rng.choice(L, round_k(L), replace=False):
                    while True:
                        c = int(codes[rng.choice(len(codes), p=pr)])
                        if c != c_ins[pos]:
                            break
                    c_ins[pos] = c
                    b_ins[pos] = self.col2base[c]
            ca[st:st + L] = c_ins
            ba[st:st + L] = b_ins
            if values:
                va[st:st + L] = np.where(wv > 0, np.maximum(1, np.round(wv * np.exp(rng.normal(0, 0.3, L)))), 0)
            out.append(make_qA(ca, ba, va, q["grp_starts"], q["pos_in_g"]))
        return out[0], out[1], dict(donante=dn, inicio_donante=int(s0))


def seed_B(rng, corp, a, b, g, variant, donors_B):
    """variant ∈ {exacta, ruido, bicromatica}. Inserta g grupos consecutivos de un donante en ambos receptores."""
    cand = [k for k in donors_B[g] if k not in (a, b)]
    dn = cand[rng.integers(len(cand))]
    qd = corp["B"][dn]
    s0 = int(rng.integers(0, len(qd["sz"]) - g + 1))
    sz_d, sub_d = qd["sz"][s0:s0 + g].copy(), qd["sub"][s0:s0 + g].copy()
    pat = None
    if variant == "bicromatica":
        flat = [c for gg in qd["grp_base"][s0:s0 + g] for c in gg if c >= 0]
        top = Counter(flat).most_common(1)[0][0] if flat else -1
        pat = [[0 if c == top else 1 for c in gg] for gg in qd["grp_base"][s0:s0 + g]]
        if sum(map(sum, pat)) in (0, sum(map(len, pat))):          # partición degenerada: alterna
            pat = [[(t + u) % 2 for u in range(len(gg))] for t, gg in enumerate(pat)]
    qa0 = corp["B"][a]
    all_b = [c for gg in qa0["grp_base"] for c in gg if c >= 0]
    cc = [c for c, _ in Counter(all_b).most_common(2)]
    while len(cc) < 2:
        cc.append(len(corp["base2id"]) - 1 - len(cc))
    out = []
    for idx, kh in enumerate((a, b)):
        q = corp["B"][kh]
        sz, sub, gb = q["sz"].copy(), q["sub"].copy(), [list(x) for x in q["grp_base"]]
        st = int(rng.integers(0, len(sz) - g + 1))
        s_ins = sz_d.copy()
        if variant == "ruido" and idx == 1:
            elig = np.flatnonzero(s_ins >= 3)
            k = round_k(len(elig))
            for t in rng.choice(elig, k, replace=False) if k else []:
                s_ins[t] += 1 if rng.random() < 0.5 else -1
        pool = [c for gg in q["grp_base"] for c in gg if c >= 0] or [0]
        for t in range(g):
            sz[st + t] = s_ins[t]
            sub[st + t] = sub_d[t]
            if pat is not None:
                gb[st + t] = [cc[x] for x in pat[t]]
            else:
                gb[st + t] = [pool[i] for i in rng.integers(0, len(pool), int(s_ins[t]))]
        out.append(dict(sz=sz, sub=sub, grp_base=gb))
    return out[0], out[1], dict(donante=dn)


# ============================================================================================ B7b-F1
def zpair_A(qa, qb, corp, seed):
    o = obs_A(qa, qb, corp, 0, n_std=0)
    zs = []
    for nid in (M.NULL_N1, M.NULL_N3):
        _, se, stl = M.reps_A(o["Sex32"], o["Stol32"], np.float32(M.GAP_EX), np.float32(M.GAP_TOL), nid,
                              qa["run_starts"], qb["run_starts"], qa["grp_starts"], qb["grp_starts"],
                              qa["use_grp"], qb["use_grp"], np.uint64(seed), nid, 0, 200, 0.0, 1.0, 0.0, 1.0, True)
        me, de = se[:100].mean(), max(se[:100].std(ddof=1), 1e-6)
        mt, dt = stl[:100].mean(), max(stl[:100].std(ddof=1), 1e-6)
        T = np.maximum((se[100:] - me) / de, (stl[100:] - mt) / dt)
        Tobs = max((o["S_ex"] - me) / de, (o["S_tol"] - mt) / dt)
        zs.append((Tobs - T.mean()) / max(T.std(ddof=1), 1e-6))
    return float(min(zs)), o


def zpair_B(qa, qb, max_sz, seed):
    S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], max_sz)
    sB, _, _, _ = M.sw_traceback(S, M.GAP_EX)
    S32 = np.ascontiguousarray(S, np.float32)
    zs = []
    for nid, mode in ((M.NULL_B1, 1), (M.NULL_B2, 2)):
        s = M.reps_B(S32, np.float32(M.GAP_EX), mode, np.uint64(seed), nid, 0, 200, 0.0, 1.0)[100:]
        zs.append((sB - s.mean()) / max(s.std(ddof=1), 1e-6))
    return float(min(zs))


@njit(cache=True)
def _rho_null_draws(a, b, strata_starts, strata_idx, seed, n_perm):
    out = np.empty(n_perm)
    bp = b.copy()
    for t in range(n_perm):
        st = M.rng_init(seed, M.NULL_VAL_RHO, t)
        for s in range(strata_starts.shape[0] - 1):
            lo = strata_starts[s]
            hi = strata_starts[s + 1]
            if hi - lo > 1:
                vals = np.empty(hi - lo)
                for u in range(hi - lo):
                    vals[u] = b[strata_idx[lo + u]]
                M.rng_shuffle(st, vals)
                for u in range(hi - lo):
                    bp[strata_idx[lo + u]] = vals[u]
        out[t] = M._spearman(a, bp) if bp.std() > 0 else 0.0
    return out


def values_F1b(o, seed):
    """(ok, rho_t, draws_t) sobre el tramo de la variante exacta; filtros F1b: n_anudados >= 8, tasa < 0.15."""
    qa, qb = o["qa"], o["qb"]
    rev, oi, oj = o["ex_tramo"]
    va, vb, pb = qa["va"][oi], qb["va"][oj], qb["pos_in_g"][oj]
    mask = (va > 0) & (vb > 0)
    if mask.sum() < 8:
        return False, None, None, np.nan
    a, b, pb = va[mask].astype(float), vb[mask].astype(float), pb[mask]
    tasa = float(np.mean(a == b))
    if tasa >= 0.15:
        return False, None, None, tasa
    rho = float(M._spearman(a, b)) if (a.std() > 0 and b.std() > 0) else 0.0
    keys = [(min(int(pb[i]), 4), M.digit_class(int(b[i]))) for i in range(len(b))]
    if all(c <= 1 for c in Counter(keys).values()):
        keys = [M.digit_class(int(b[i])) for i in range(len(b))]
    groups = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    order = sorted(groups)
    idx = np.array([i for k in order for i in groups[k]], dtype=np.int64)
    starts = np.cumsum([0] + [len(groups[k]) for k in order]).astype(np.int64)
    d = _rho_null_draws(a, b, starts, idx, np.uint64(seed), N_F1B_REP)
    E = d.mean()
    return True, rho - E, (d - E).astype(np.float32), tasa


@njit(parallel=True, cache=True)
def f1a_stats(ZA, ZB, u_starts, u_mem, s_starts, s_mem, seed, n_perm, SA_all, NA_all, SB_all, NB_all):
    """T_F1a para la identidad (índice 0) y n_perm permutaciones de quipus dentro de estratos (B7)."""
    nq = ZA.shape[0]
    nu = u_starts.shape[0] - 1
    out = np.empty(n_perm + 1)
    for r in prange(n_perm + 1):
        sig = np.arange(nq)
        if r > 0:
            st = M.rng_init(seed, 41, r)
            for s in range(s_starts.shape[0] - 1):
                lo = s_starts[s]
                hi = s_starts[s + 1]
                if hi - lo > 1:
                    blk = s_mem[lo:hi].copy()
                    M.rng_shuffle(st, blk)
                    for u in range(hi - lo):
                        sig[s_mem[lo + u]] = blk[u]
        stamp = np.zeros((nq, nq), dtype=np.uint8)
        T = 0.0
        for c in range(2):
            Z = ZA if c == 0 else ZB
            s_all = SA_all if c == 0 else SB_all
            n_all = NA_all if c == 0 else NB_all
            if c == 1:
                stamp[:, :] = 0
            um_sum = 0.0
            um_n = 0
            si = 0.0
            ni = 0
            for u in range(nu):
                ssum = 0.0
                scnt = 0
                for x in range(u_starts[u], u_starts[u + 1]):
                    for y in range(x + 1, u_starts[u + 1]):
                        i = sig[u_mem[x]]
                        j = sig[u_mem[y]]
                        if i > j:
                            i, j = j, i
                        z = Z[i, j]
                        if z == z:
                            ssum += z
                            scnt += 1
                            if stamp[i, j] == 0:
                                stamp[i, j] = 1
                                si += z
                                ni += 1
                if scnt > 0:
                    um_sum += ssum / scnt
                    um_n += 1
            intra = um_sum / max(um_n, 1)
            inter = (s_all - si) / max(n_all - ni, 1)
            T += intra - inter
        out[r] = T
    return out


# ============================================================================================ main
def main():
    t0 = time.time()
    log(f"=== 02_B7b_potencia.py — P07b v1.1 ({time.strftime('%Y-%m-%dT%H:%M:%S')}) ===")
    rep = M.verify_hashes_p07b(require_e1=False)
    log(f"[HASH] {len(rep)} SHA-256 (§0.2 + preregistro + E0) coinciden")
    bench = json.loads((DIR / "benchmark_E1.json").read_text(encoding="utf-8"))
    esc = next(e for e in bench["escalera"] if e["escalon"] == bench["escalon_congelado"])
    assert esc["n_std"] == N_STD_E and (esc["n_b7"] == N_B7 or os.environ.get("B7B_SMOKE")), esc
    b6b = json.loads((DIR / "B6b.json").read_text(encoding="utf-8"))
    log(f"[CONF] {bench['escalon_congelado']}: n_b7 = {N_B7}, n_std = {N_STD_E}; descriptivas n = {N_DESC}; "
        f"B6b veredicto = {b6b.get('veredicto')}")
    den = json.loads((DIR / "denominadores_P07b.json").read_text(encoding="utf-8"))
    thr = den["thresholds"] if isinstance(den["thresholds"], dict) else ast.literal_eval(den["thresholds"])
    TH = {("LOTE", "0.0167"): thr["0.0167"]["LOTE_rank1"], ("LOTE", "0.05"): thr["0.0500"]["LOTE_rank1"],
          ("PROC", "0.0167"): thr["0.0167"]["PROC_rank1"], ("PROC", "0.05"): thr["0.0500"]["PROC_rank1"]}
    log("[UMBRALES] " + ", ".join(f"{k[0]}@{k[1]} = {v:.4g}" for k, v in TH.items()))

    e0 = load_mod(DIR / "00_definir_archivos.py", "e0_mod")
    corp = M.load_corpus_p07b()
    mq = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv", low_memory=False)
    regs = {r["kh_id"]: e0.get_reg(r) for _, r in mq.iterrows()}
    region = {k: (str(v) if pd.notna(v) and str(v).strip() else "∅") for k, v in zip(mq["kh_id"], mq["region"])}
    kfg2kh = {str(f): k for k, f in zip(mq["kh_id"], mq["kfg_id"])}
    elA = {k for k, q in corp["A"].items() if len(q["ca"]) >= 10 and q["n_colores"] >= 2 and regs.get(k, "UNK") != "UNK"}
    elB = {k for k, q in corp["B"].items() if len(q["sz"]) >= 5 and len(set(q["sz"].tolist())) >= 2}
    log(f"[ELEG] A = {len(elA)} (E0: {den['n_elig_A']}), B = {len(elB)} (E0: {den['n_elig_B']})")
    max_sz = corp["max_sz"] + 2

    pares = pd.read_csv(DIR / "pares_P07b.csv")
    nr = pd.read_csv(DIR / "pares_no_rechazables_N2_P07b.csv")
    nr_set = {(a, b, c) for a, b, c in zip(nr["kh_A"], nr["kh_B"], nr["cohorte"])}
    rec = pares[(pares["p_forzado_1"] == 0)
                & ~pd.Series([(a, b, c) in nr_set for a, b, c in zip(pares["kh_A"], pares["kh_B"], pares["cohorte"])],
                             index=pares.index)]
    recv = {(c, n): list(zip(d["kh_A"], d["kh_B"])) for (c, n), d in rec.groupby(["cohorte", "nivel"])}
    log("[RECEPTORES] " + ", ".join(f"{c}/{n}: {len(v)}" for (c, n), v in sorted(recv.items())))

    seeder = SeederA(corp, regs, elA)
    results = dict(A=[], B=[])

    def pick(rng, pool, n, ok):
        cand = [p for p in pool if ok(p)]
        repl = len(cand) < n
        idx = rng.choice(len(cand), n, replace=repl)
        return [cand[i] for i in idx], len(cand), repl

    # ------------------------------------------------------------------------------ Cohorte A
    cellsA = [("A_LOTE_L15_ruido", "LOTE", 15, True, N_B7, True),
              ("A_PROC_L20_ruido", "PROC", 20, True, N_B7, True)]
    for L in (10, 15, 20, 30):
        for noise in (False, True):
            if L == 15 and noise:
                continue
            cellsA.append((f"A_LOTE_L{L}_{'ruido' if noise else 'exacta'}", "LOTE", L, noise, N_DESC, False))
    cellsA.append(("A_PROC_L30_ruido", "PROC", 30, True, N_DESC, False))
    for name, nivel, L, noise, n, decisiva in cellsA:
        tc = time.time()
        rng = np.random.default_rng(task_seed("B7b|siembra", name))
        ths_k = [(nivel, "0.0167"), (nivel, "0.05")]
        if nivel == "PROC" and not decisiva:
            ths_k = [("LOTE", "0.0167"), ("LOTE", "0.05"), ("PROC", "0.0167"), ("PROC", "0.05")]
        ths = sorted({TH[k] for k in ths_k})
        rp, ncand, repl = pick(rng, recv[("A", nivel)], n,
                               lambda p: min(len(corp["A"][p[0]]["ca"]), len(corp["A"][p[1]]["ca"])) >= L)
        det_cnt = Counter()
        c_only = 0
        rows = []
        for i, (a, b) in enumerate(rp):
            qa, qb, meta = seeder.seed(rng, a, b, L, noise)
            r, o = eval_A(qa, qb, corp, f"{name}|{i}", ths)
            for k in ths_k:
                det_cnt[k] += int(r["det"][TH[k]])
            row = dict(celda=name, i=i, kh_A=a, kh_B=b, **meta, T=r["T"], p=r["p"], filtro=r["filtro"],
                       **{f"det_{k[0]}_{k[1]}": bool(r["det"][TH[k]]) for k in ths_k})
            if nivel == "LOTE" and not decisiva or name == "A_LOTE_L15_ruido":
                C = score_C(qB_from_A(qa), qB_from_A(qb), corp, f"{name}|{i}", max(max_sz, len(qa["ca"]) + 2))
                row["C"] = C
                zc = stats.norm.isf(TH[("LOTE", "0.0167")])
                if C >= zc and not r["det"][TH[("LOTE", "0.0167")]]:
                    c_only += 1
            rows.append(row)
        results["A"].extend(rows)
        cell = dict(celda=name, cohorte="A", nivel=nivel, L=L, variante="ruido_30%" if noise else "exacta",
                    n=n, decisiva=decisiva, n_receptores_candidatos=ncand, con_reemplazo=bool(repl),
                    segundos=round(time.time() - tc, 1))
        for k in ths_k:
            cell[f"potencia_{k[0]}_{k[1]}"] = dict(k=det_cnt[k], n=n, p=round(det_cnt[k] / n, 4),
                                                    wilson95=wilson(det_cnt[k], n), umbral=TH[k])
        if "C" in rows[0]:
            cell["C_solo"] = dict(k=c_only, n=n, wilson95=wilson(c_only, n))
        results.setdefault("celdas", []).append(cell)
        log(f"[{name}] " + "; ".join(f"{k[0]}@{k[1]}: {fwil(det_cnt[k], n)}" for k in ths_k)
            + (f"; solo-C {c_only}/{n}" if "C_solo" in cell else "") + f" ({cell['segundos']} s)")

    # ------------------------------------------------------------------------------ Cohorte B
    donors_B = {g: [k for k in elB if len(corp["B"][k]["sz"]) >= g] for g in (5, 8, 12, 20)}
    cellsB = [(g, v) for g in (5, 8, 12, 20) for v in ("exacta", "ruido")] + [(12, "bicromatica"), (20, "bicromatica")]
    zc = stats.norm.isf(TH[("LOTE", "0.0167")])
    for g, var in cellsB:
        name = f"B_LOTE_g{g}_{var}"
        tc = time.time()
        rng = np.random.default_rng(task_seed("B7b|siembra", name))
        ths_k = [("LOTE", "0.0167"), ("LOTE", "0.05")]
        ths = sorted({TH[k] for k in ths_k})
        rp, ncand, repl = pick(rng, recv[("B", "LOTE")], N_DESC,
                               lambda p: min(len(corp["B"][p[0]]["sz"]), len(corp["B"][p[1]]["sz"])) >= g)
        det_cnt, detB_cnt = Counter(), Counter()
        c_only = 0
        need = var == "bicromatica"
        for i, (a, b) in enumerate(rp):
            qa, qb, meta = seed_B(rng, corp, a, b, g, var, donors_B)
            r, T, aln = eval_B(qa, qb, corp, f"{name}|{i}", ths, need, max_sz)
            C = score_C(qa, qb, corp, f"{name}|{i}", max_sz, T_B=T, aln=aln)
            for k in ths_k:
                det_cnt[k] += int(r["det"][TH[k]])
                detB_cnt[k] += int(r["det_B"][TH[k]])
            if C >= zc and not r["det"][TH[("LOTE", "0.0167")]]:
                c_only += 1
            results["B"].append(dict(celda=name, i=i, kh_A=a, kh_B=b, **meta, T=r["T"], p=r["p"], p_NMI=r["p_NMI"],
                                     filtro=r["filtro"], C=C,
                                     **{f"det_{k[0]}_{k[1]}": bool(r["det"][TH[k]]) for k in ths_k}))
        cell = dict(celda=name, cohorte="B", nivel="LOTE", g=g, variante=var, n=N_DESC, decisiva=False,
                    exige_NMI=need, n_receptores_candidatos=ncand, con_reemplazo=bool(repl),
                    segundos=round(time.time() - tc, 1), C_solo=dict(k=c_only, n=N_DESC, wilson95=wilson(c_only, N_DESC)))
        for k in ths_k:
            cell[f"potencia_{k[0]}_{k[1]}"] = dict(k=det_cnt[k], n=N_DESC, p=round(det_cnt[k] / N_DESC, 4),
                                                    wilson95=wilson(det_cnt[k], N_DESC), umbral=TH[k],
                                                    k_sin_NMI=detB_cnt[k])
        results["celdas"].append(cell)
        log(f"[{name}] " + "; ".join(f"{k[0]}@{k[1]}: {fwil(det_cnt[k], N_DESC)} (sin NMI {detB_cnt[k]})"
                                     for k in ths_k) + f"; solo-C {c_only}/{N_DESC}"
            + (f"; receptores distintos {ncand} (con reemplazo)" if repl else "") + f" ({cell['segundos']} s)")

    # ------------------------------------------------------------------------------ controles reales
    log("\n=== Controles positivos reales (§6.3.7) ===")
    ctrl_def = [("UR118~UR119", "A", "LOTE", True), ("UR118~UR119", "B", "LOTE", True),
                ("UR064~UR068", "A", "PROC", True), ("UR066~UR067", "A", "PROC", True),
                ("UR053B~UR053C", "A", "LOTE", False), ("UR006~UR009", "A", "PROC", False),
                ("UR006~UR009", "B", "PROC", False)]
    ctrls = []
    for par, coh, nivel, principal in ctrl_def:
        fa, fb = par.split("~")
        a, b = kfg2kh[fa], kfg2kh[fb]
        ths_k = [(nivel, "0.0167"), (nivel, "0.05")]
        ths = sorted({TH[k] for k in ths_k})
        lbl = f"ctrl|{par}|{coh}"
        if coh == "A":
            r, o = eval_A(corp["A"][a], corp["A"][b], corp, lbl, ths)
            extra = dict(z_ex=r["z_ex"], z_tol=r["z_tol"], variante=r["variante"], n_aln=r["n_aln"])
        else:
            r, _, _ = eval_B(corp["B"][a], corp["B"][b], corp, lbl, ths, True, max_sz)
            extra = dict(p_NMI=r["p_NMI"], NMI=r["NMI"], p_B=r["p"], det_sin_NMI={str(k): bool(v) for k, v in r["det_B"].items()})
        row = dict(par=par, kh=f"{a}~{b}", cohorte=coh, nivel=nivel, principal=principal,
                   fuera_de_dominio=par == "UR064~UR068", T=r["T"], p=r["p"], filtro=r["filtro"],
                   recuperado_005=bool(r["det"][TH[(nivel, "0.05")]]),
                   recuperado_00167=bool(r["det"][TH[(nivel, "0.0167")]]), **extra)
        ctrls.append(row)
        log(f"[CTRL] {par} {coh} @{nivel}: T = {r['T']:.2f}, p ≈ {r['p']:.3g}, filtro {r['filtro']}, "
            f"recuperado@0.05 {row['recuperado_005']}, @0.0167 {row['recuperado_00167']}"
            + (f", p_NMI = {r['p_NMI']:.4g}" if coh == "B" else ""))
    rec_main = {}
    for row in ctrls:
        if row["principal"]:
            rec_main[row["par"]] = rec_main.get(row["par"], False) or row["recuperado_005"]
    n_ctrl_ok = sum(rec_main.values())
    log(f"[CTRL] recuperados (3 principales, alfa_F2 = 0.05): {n_ctrl_ok}/3 -> {rec_main}")

    # ------------------------------------------------------------------------------ B7b-F1
    log("\n=== B7b-F1 (§6.3.6, B10): línea base sintética de señuelos + siembras locales al par ===")
    tf = time.time()
    rng = np.random.default_rng(task_seed("B7b-F1", "pool"))
    bankA = pd.read_csv(DIR / "B6b_banco_A.csv", usecols=["kh_UR", "kh_AS"])
    bankB = pd.read_csv(DIR / "B6b_banco_B.csv", usecols=["kh_UR", "kh_AS"])
    dA = bankA.iloc[rng.choice(len(bankA), N_DECOY_A, replace=False)]
    dB = bankB.iloc[rng.choice(len(bankB), N_DECOY_B, replace=False)]
    zA0, zB0, f1b0 = [], [], []
    for u, a in zip(dA["kh_UR"], dA["kh_AS"]):
        z, o = zpair_A(corp["A"][u], corp["A"][a], corp, task_seed("B7b-F1|z", f"{u}~{a}"))
        zA0.append(z)
        ok, rt, dr, _ = values_F1b(o, task_seed("B7b-F1|val", f"{u}~{a}"))
        if ok:
            f1b0.append((z, rt, dr))
    for u, a in zip(dB["kh_UR"], dB["kh_AS"]):
        zB0.append(zpair_B(corp["B"][u], corp["B"][a], max_sz, task_seed("B7b-F1|zB", f"{u}~{a}")))
    zA0, zB0 = np.clip(np.array(zA0), -5, 10), np.clip(np.array(zB0), -5, 10)
    frac_pass = len(f1b0) / N_DECOY_A
    log(f"[F1|base] señuelos A {N_DECOY_A}: z medio {zA0.mean():.3f} (sd {zA0.std():.3f}); B {N_DECOY_B}: "
        f"{zB0.mean():.3f} ({zB0.std():.3f}); fracción F1b-elegible {frac_pass:.3f} ({time.time() - tf:.0f} s)")

    intraA = recv[("A", "LOTE")] + recv[("A", "PROC")]
    intraB = recv[("B", "LOTE")] + recv[("B", "PROC")]
    poolA, poolB, poolF1b = {}, {}, {}
    for (a, b) in intraA:
        for k in range(K_POOL):
            lbl = f"A|{a}~{b}|{k}"
            r2 = np.random.default_rng(task_seed("B7b-F1|siembra", lbl))
            L = min(20, len(corp["A"][a]["ca"]), len(corp["A"][b]["ca"]))
            qa = qb = None
            for _ in range(5):
                qa, qb, _ = seeder.seed(r2, a, b, L, True, values=True)
                z, o = zpair_A(qa, qb, corp, task_seed("B7b-F1|z", lbl))
                ok, rt, dr, tasa = values_F1b(o, task_seed("B7b-F1|val", lbl))
                if ok or (not np.isnan(tasa) and tasa < 0.15):
                    break
            poolA.setdefault((a, b), []).append(z)
            poolF1b.setdefault((a, b), []).append((z, rt, dr) if ok else None)
    for (a, b) in intraB:
        g = min(G_F1_B, len(corp["B"][a]["sz"]), len(corp["B"][b]["sz"]))
        dB_g = {g: [k for k in elB if len(corp["B"][k]["sz"]) >= g]}
        for k in range(K_POOL):
            lbl = f"B|{a}~{b}|{k}"
            r2 = np.random.default_rng(task_seed("B7b-F1|siembra", lbl))
            qa, qb, _ = seed_B(r2, corp, a, b, g, "ruido", dB_g)
            poolB.setdefault((a, b), []).append(zpair_B(qa, qb, max_sz, task_seed("B7b-F1|zB", lbl)))
    sA = np.array([v for vs in poolA.values() for v in vs])
    sB = np.array([v for vs in poolB.values() for v in vs])
    log(f"[F1|siembras] A {len(poolA)} pares × {K_POOL}: z medio {sA.mean():.2f} (mediana {np.median(sA):.2f}); "
        f"B {len(poolB)} × {K_POOL}: {sB.mean():.2f} (mediana {np.median(sB):.2f}); "
        f"F1b-elegibles {sum(x is not None for v in poolF1b.values() for x in v)}/{K_POOL * len(poolF1b)} "
        f"({time.time() - tf:.0f} s)")

    # universo, unidades y estratos
    glob = sorted(elA | elB)
    gi = {k: i for i, k in enumerate(glob)}
    nq = len(glob)
    dups = pd.read_csv(DIR / "duplicados_excluidos_P07b.csv")
    dup = {tuple(sorted(p)) for p in zip(dups["kh_A"], dups["kh_B"])}
    excl = {tuple(sorted(p)) for p in zip(pares.loc[pares["p_forzado_1"] == 1, "kh_A"],
                                           pares.loc[pares["p_forzado_1"] == 1, "kh_B"])}
    elA_s, elB_s = sorted(elA), sorted(elB)
    univA = [(gi[u], gi[v]) for x, u in enumerate(elA_s) for v in elA_s[x + 1:]
             if regs[u] == regs[v] and (u, v) not in dup and (u, v) not in excl]
    univB = [(gi[u], gi[v]) for x, u in enumerate(elB_s) for v in elB_s[x + 1:] if (u, v) not in dup and (u, v) not in excl]
    univA, univB = np.array(univA), np.array(univB)
    arch = pd.read_csv(DIR / "archivos_P07b.csv")
    units = [sorted({gi[k] for k in d["kh_id"] if k in gi}) for _, d in arch.groupby("unidad_archivo")]
    units = [u for u in units if len(u) >= 2]
    u_starts = np.cumsum([0] + [len(u) for u in units]).astype(np.int64)
    u_mem = np.array([x for u in units for x in u], dtype=np.int64)
    intra_set = {(x, y) for u in units for i, x in enumerate(u) for y in u[i + 1:]}
    nA_inter = sum((i, j) not in intra_set for i, j in map(tuple, univA))
    nB_inter = sum((i, j) not in intra_set for i, j in map(tuple, univB))
    log(f"[F1|universo] quipus {nq}; pares A {len(univA):,} (inter {nA_inter:,}; E0 {den['inter_A']:,}); "
        f"B {len(univB):,} (inter {nB_inter:,}; E0 {den['inter_B']:,}); unidades con >= 2 elegibles {len(units)}")
    terc = {}
    for elset, key in ((elA, lambda k: len(corp["A"][k]["ca"])), (elB, lambda k: len(corp["B"][k]["sz"]))):
        byreg = defaultdict(list)
        for k in elset:
            byreg[regs[k]].append(k)
        for r, ks in byreg.items():
            v = np.array([key(k) for k in ks])
            q1, q2 = np.quantile(v, [1 / 3, 2 / 3])
            for k, x in zip(ks, v):
                terc.setdefault((k, elset is elA), int(x > q1) + int(x > q2))
    strata = defaultdict(list)
    for k in glob:
        pat = ("AB" if k in elA and k in elB else "A" if k in elA else "B")
        t = terc[(k, True)] if k in elA else terc[(k, False)]
        strata[(regs[k], t, region.get(k, "∅"), pat)].append(gi[k])
    s_starts = np.cumsum([0] + [len(v) for v in strata.values()]).astype(np.int64)
    s_mem = np.array([x for v in strata.values() for x in v], dtype=np.int64)
    log(f"[F1|estratos] {len(strata)} estratos (reg × tercil × region × patrón); "
        f"{sum(len(v) == 1 for v in strata.values())} singletons")

    intraA_g = [(gi[a], gi[b]) if gi[a] < gi[b] else (gi[b], gi[a]) for a, b in intraA]
    intraB_g = [(gi[a], gi[b]) if gi[a] < gi[b] else (gi[b], gi[a]) for a, b in intraB]
    f1b_pool_base = f1b0
    f1a_res, f1b_res = {}, {}
    for pi in F1_PIS:
        tp = time.time()
        rej = Counter()
        rej_b = Counter()
        p_list, pb_list = [], []
        nAs, nBs = int(round(pi * len(intraA))), int(round(pi * len(intraB)))
        for s in range(N_F1_SIM):
            r3 = np.random.default_rng(task_seed("B7b-F1|sim", f"{pi}|{s}"))
            ZA = np.full((nq, nq), np.nan)
            ZB = np.full((nq, nq), np.nan)
            ZA[univA[:, 0], univA[:, 1]] = zA0[r3.integers(0, len(zA0), len(univA))]
            ZB[univB[:, 0], univB[:, 1]] = zB0[r3.integers(0, len(zB0), len(univB))]
            selA = r3.choice(len(intraA), nAs, replace=False)
            selB = r3.choice(len(intraB), nBs, replace=False)
            for x in selA:
                i, j = intraA_g[x]
                ZA[i, j] = np.clip(poolA[intraA[x]][r3.integers(K_POOL)], -5, 10)
            for x in selB:
                i, j = intraB_g[x]
                ZB[i, j] = np.clip(poolB[intraB[x]][r3.integers(K_POOL)], -5, 10)
            SA, NA = np.nansum(ZA), int(np.isfinite(ZA).sum())
            SBs, NBs = np.nansum(ZB), int(np.isfinite(ZB).sum())
            Ts = f1a_stats(ZA, ZB, u_starts, u_mem, s_starts, s_mem, np.uint64(task_seed("F1a|perm", f"B7b|{pi}|{s}")),
                           N_F1_PERM, SA, NA, SBs, NBs)
            p = (1 + np.sum(Ts[1:] >= Ts[0] - 1e-12)) / (N_F1_PERM + 1)
            p_list.append(p)
            for a_ in (0.0167, 0.025, 0.05):
                rej[a_] += int(p <= a_ + 1e-12)
            # F1b (cohorte A, declarado): ranuras = pares intra A elegibles en F1b
            seeded = set(selA.tolist())
            ent = []
            for x in seeded:
                e = poolF1b[intraA[x]][r3.integers(K_POOL)]
                if e is not None:
                    ent.append(e)
            n_base = r3.binomial(len(intraA) - len(seeded), frac_pass)
            for x in r3.integers(0, len(f1b_pool_base), n_base):
                ent.append(f1b_pool_base[x])
            z = np.array([e[0] for e in ent])
            rt = np.array([e[1] for e in ent])
            D = np.stack([e[2] for e in ent])
            tau_obs = stats.kendalltau(z, rt).statistic
            ge = 0
            for rr in range(N_F1B_REP):
                if stats.kendalltau(z, D[:, rr]).statistic >= tau_obs - 1e-12:
                    ge += 1
            pb = (1 + ge) / (N_F1B_REP + 1)
            pb_list.append(pb)
            for a_ in (0.0167, 0.025, 0.05):
                rej_b[a_] += int(pb <= a_ + 1e-12)
        f1a_res[str(pi)] = dict(n_sim=N_F1_SIM, n_perm=N_F1_PERM, n_sembrados_A=nAs, n_sembrados_B=nBs,
                                **{f"rechazo_{a_}": dict(k=rej[a_], n=N_F1_SIM, p=rej[a_] / N_F1_SIM,
                                                         wilson95=wilson(rej[a_], N_F1_SIM)) for a_ in rej},
                                p_mediana=float(np.median(p_list)))
        f1b_res[str(pi)] = dict(n_sim=N_F1_SIM, n_rep=N_F1B_REP,
                                **{f"rechazo_{a_}": dict(k=rej_b[a_], n=N_F1_SIM, p=rej_b[a_] / N_F1_SIM,
                                                         wilson95=wilson(rej_b[a_], N_F1_SIM)) for a_ in rej_b},
                                p_mediana=float(np.median(pb_list)))
        log(f"[F1 pi = {pi}] F1a @0.0167: {fwil(rej[0.0167], N_F1_SIM)} (p mediana {np.median(p_list):.4f}); "
            f"F1b @0.0167: {fwil(rej_b[0.0167], N_F1_SIM)} (p mediana {np.median(pb_list):.4f}) "
            f"({time.time() - tp:.0f} s)")

    # ------------------------------------------------------------------------------ veredictos
    cel = {c["celda"]: c for c in results["celdas"]}
    potL = cel["A_LOTE_L15_ruido"]["potencia_LOTE_0.0167"]["p"]
    potP = cel["A_PROC_L20_ruido"]["potencia_PROC_0.0167"]["p"]
    potF1 = f1a_res["0.05"]["rechazo_0.0167"]["p"]
    crit = dict(POTENCIA_F2_LOTE=bool(potL >= 0.50), POTENCIA_F2_ARCHIVO=bool(potP >= 0.50),
                POTENCIA_F1=bool(potF1 >= 0.80), CONTROLES_OK=bool(n_ctrl_ok >= 2))
    c_cells = [c for c in results["celdas"] if "C_solo" in c]
    c_tot = sum(c["C_solo"]["k"] for c in c_cells)
    c_n = sum(c["C_solo"]["n"] for c in c_cells)
    log(f"\n[§6.3.8] {crit} (LOTE {potL:.3f}, PROC {potP:.3f}, F1a@pi=0.05 {potF1:.3f}, controles {n_ctrl_ok}/3)")
    log(f"[§6.4] detectadas solo por C (umbral z = {zc:.3f}, equivalente a LOTE@0.0167): {c_tot}/{c_n}")

    out = dict(
        version="P07b v1.1", fecha=time.strftime("%Y-%m-%dT%H:%M:%S"), escalon=bench["escalon_congelado"],
        n_b7=N_B7, n_std=N_STD_E, n_descriptivo=N_DESC, umbrales={f"{k[0]}@{k[1]}": v for k, v in TH.items()},
        regla_decision=("primer paso (h+1)/(n+1) <= th -> detectado; h >= 10 con h/n > th, h+1 > th(L+1) o "
                        "(h+1)/51 > 0.06 en B0 -> no detectado; L = 2e6; p_par = max(N1, N2, N3) / max(B1, B2); "
                        "N2 exacto si D <= 1e5"),
        celdas=results["celdas"], siembras_A=results["A"], siembras_B=results["B"],
        controles=ctrls, controles_recuperados=rec_main,
        B7b_F1=dict(F1a=f1a_res, F1b=f1b_res, linea_base=dict(
            fuente="señuelos UR×AS del banco B6b (no pares reales de E2)", n_A=N_DECOY_A, n_B=N_DECOY_B,
            z_medio_A=float(zA0.mean()), z_medio_B=float(zB0.mean()), frac_F1b_elegible=frac_pass),
            siembra=dict(A="ruido 30 %, L = 20 (o la longitud mínima del par si < 20), valores donante×exp(N(0,0.3²))",
                         B=f"g = {G_F1_B} con ruido ±1 en 30 % de grupos k >= 3 (declarado)", K_por_par=K_POOL,
                         z_medio_A=float(sA.mean()), z_medio_B=float(sB.mean())),
            universo=dict(n_quipus=nq, pares_A=int(len(univA)), inter_A=int(nA_inter), pares_B=int(len(univB)),
                          inter_B=int(nB_inter), unidades=len(units), estratos=len(strata)),
            aproximaciones=["B10: siembra local al par", "z de pares no sembrados i.i.d. del banco de señuelos",
                            "F1b solo en escala A; filtros de valores fijos bajo el nulo (no reaplicados)",
                            "tasa_exacta_val >= 0.25 no aplicada a la línea base sintética"]),
        cohorte_C=dict(definicion="C = (T_B + z_NMI)/sqrt(2); en A, grupos de la secuencia A con sub = 0",
                       umbral_z=float(zc), solo_C=dict(k=c_tot, n=c_n, wilson95=wilson(c_tot, c_n)),
                       por_celda={c["celda"]: c["C_solo"] for c in c_cells}),
        criterios=crit, segundos=round(time.time() - t0, 1),
    )

    def conv(x):
        if isinstance(x, dict):
            return {str(k): conv(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [conv(v) for v in x]
        if isinstance(x, (np.floating, float)):
            return None if not np.isfinite(x) else float(x)
        if isinstance(x, (np.integer,)):
            return int(x)
        if isinstance(x, np.bool_):
            return bool(x)
        return x
    (DIR / ("B7b_smoke.json" if os.environ.get("B7B_SMOKE") else "B7b.json")).write_text(json.dumps(conv(out), ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[OUT] B7b.json escrito ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
