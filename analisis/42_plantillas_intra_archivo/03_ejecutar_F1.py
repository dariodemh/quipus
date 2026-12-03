#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_ejecutar_F1.py — E2 de P07b v1.1: Familia 1 (§4) — P07b.F1a, P07b.F1b, secundarios y robustez §4.4.

  0. verify_hashes_p07b(require_e1=True): preregistro, insumos §0.2, salidas E0 y E1 (B6b, B7b) del MANIFEST.
  1. Universo F1 (§4): todos los pares elegibles A (mismo reg) y B (cualquier reg) entre quipus elegibles,
     sin DUPLICADO_DE_CATALOGO (B2, intra e inter), VISTO_EN_P07, CONTROL_POSITIVO, COPIA_DE_VALOR_CONOCIDA
     (listas fijas, reconstruidas literalmente como en E0 para cubrir también pares inter-archivo).
  2. z_pair = min(z_N1, z_N3) (B12.2, sin filtro de tramo, B9): 200 réplicas N1 (F1z|N1) + 200 N3 (F1z|N3);
     mitad 1 (0..99) estandariza variantes, mitad 2 (100..199) estandariza T. Cohorte B: N_B1 (F1z|N1) y N_B2
     (F1z|N3); con una sola variante, la mitad 1 no interviene (T_B es afín a S_B) y z usa la mitad 2.
  3. Valores (§4, B14): tasa_exacta_val, n_anudados, rho_val sobre el tramo de la variante exacta (A) o sobre las
     cuerdas de los grupos alineados emparejadas por posición (B); E_estrat[rho] una sola vez con 1,000
     permutaciones (pos_en_grupo × clase_digitos) con la misma semilla y flujo que F2 (tarea VAL, NULL_VAL_RHO).
  4. F1a (§4.1, B4, B7, R3): T balanceado por unidad, z recortado a [-5, 10]; 10,000 permutaciones de quipus
     dentro de estratos reg × tercil × region × patrón (F1a|perm); bootstrap de unidades (2,000, F1|boot);
     secundarios (i) LOTE, (ii) A y B, (iii) ponderado por par.
  5. F1b (§4.2, B9): tau_b(z, rho~) estratificado por cohorte (pesos n_c), 10,000 réplicas (F1b|perm) con valores
     permutados dentro de quipu × tramo × pos_en_grupo × clase_digitos y filtros de valores reaplicados.
     Comparador inter-archivo y tau_intra - tau_inter con permutación de etiquetas (las 1,000 primeras de F1a).
  6. Robustez §4.4: sin motivadores (UR053 / incahuasi), sin pachacamac, dejar-una-unidad-fuera, EXPUESTO_P07.

Salidas: F1.json, F1_z_pares.csv.gz, trazas/03_F1.log. No modifica el preregistro, E0 ni E1.
"""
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

N_Z = 200              # réplicas por nulo (B12.2): 2 nulos -> 400 réplicas compartidas
N_HALF = 100
Z_CLIP = (-5.0, 10.0)  # R3
TASA_F1 = 0.25
TASA_F1B = 0.15
N_KN_F1B = 8
N_PERM_F1A = 10_000
N_BOOT = 2_000
N_PERM_F1B = 10_000
N_EVAL = M.N_VAL       # 1,000 (B14)
N_PERM_CMP = 1_000     # comparador inter-archivo (descriptivo, sin alfa)
N_PERM_LOO_F1B = 1_000 # dejar-uno-fuera de F1b (declarado: resolución 1e-3)
HOLM = (0.05 / 3, 0.025, 0.05)
Z_CACHE = DIR / "F1_z_pares.csv.gz"


class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        print(msg, flush=True)
        self.f.write(msg + "\n")
        self.f.flush()


log = Tee(TRAZAS / "03_F1.log")


def task_seed(tarea, etiqueta):
    return int(hashlib.sha256(f"{M.SEED}|{tarea}|{etiqueta}".encode("utf-8")).hexdigest()[:8], 16)


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def canon(a, b):
    return (a, b) if a < b else (b, a)


# ============================================================================================ etiquetas (E0 literal)
def label_lists(e0, q):
    """Reconstrucción literal de las listas fijas de E0 (00_definir_archivos.py, listas externas) para todo par."""
    s_ = e0.s_
    id_to_kh = {}
    for _, r in q.iterrows():
        kh = str(r["kh_id"]).strip()
        id_to_kh[kh] = kh
        for col in ("kfg_id", "as_id", "ur_id", "okr_num"):
            v = s_(r[col])
            if v and v not in id_to_kh:
                id_to_kh[v] = kh
    kh_ok = set(q["kh_id"].astype(str))
    known = set()
    df04 = pd.read_csv(ROOT / "analisis/04_concordancias/resultados/pares_significativos.csv",
                       usecols=["A", "B", "kh_A", "kh_B", "clase"])
    for _, r in df04.iterrows():
        ka = str(r["kh_A"]).strip() if pd.notna(r["kh_A"]) else id_to_kh.get(str(r["A"]).strip())
        kb = str(r["kh_B"]).strip() if pd.notna(r["kh_B"]) else id_to_kh.get(str(r["B"]).strip())
        if ka in kh_ok and kb in kh_ok and ka != kb:
            known.add(canon(ka, kb))
    iss2 = json.loads((ROOT / "analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json")
                      .read_text(encoding="utf-8"))
    for row in iss2:
        ka = id_to_kh.get(str(row[1]).strip()) or id_to_kh.get(str(row[3]).strip())
        kb = id_to_kh.get(str(row[2]).strip()) or id_to_kh.get(str(row[4]).strip())
        if ka in kh_ok and kb in kh_ok and ka != kb:
            known.add(canon(ka, kb))
    df14 = pd.read_csv(ROOT / "analisis/14_copias/pares_resumen.csv", usecols=["A", "B", "tipo"])
    for _, r in df14.iterrows():
        ka, kb = id_to_kh.get(str(r["A"]).strip()), id_to_kh.get(str(r["B"]).strip())
        if ka in kh_ok and kb in kh_ok and ka != kb:
            known.add(canon(ka, kb))
    ctrl_raw = [("UR118", "UR119"), ("UR064", "UR068"), ("UR066", "UR067"), ("UR053B", "UR053C"), ("UR006", "UR009")]
    ctrl = {canon(id_to_kh[a], id_to_kh[b]) for a, b in ctrl_raw if a in id_to_kh and b in id_to_kh}
    p7a = pd.read_csv(ROOT / "analisis/40_copias_plantilla/cohorte_A_resultados.csv", usecols=["kh_A", "kh_B", "p_par", "score"])
    p7b = pd.read_csv(ROOT / "analisis/40_copias_plantilla/cohorte_B_resultados.csv", usecols=["kh_A", "kh_B", "p_B", "score"])
    sa = p7a.sort_values(["p_par", "score", "kh_A", "kh_B"], ascending=[True, False, True, True])
    sb = p7b.sort_values(["p_B", "score", "kh_A", "kh_B"], ascending=[True, False, True, True])
    visto = {canon(str(r["kh_A"]), str(r["kh_B"])) for _, r in sa.head(10).iterrows()}
    visto |= {canon(str(r["kh_A"]), str(r["kh_B"])) for _, r in sb.head(10).iterrows()}
    named = [("UR053A", "UR053C"), ("UR053C", "UR053D"), ("UR268", "UR275"), ("UR268", "UR273B"),
             ("UR063", "UR064"), ("UR001", "UR064"), ("UR064", "UR067"), ("UR045", "UR079"),
             ("UR189", "UR217"), ("HP025", "HP026"), ("AS069", "UR118"), ("AS069", "UR119"), ("AS069", "UR149"),
             ("KH0040", "AS033"), ("KH0138", "KH0139")]
    for a, b in named:
        if a in id_to_kh and b in id_to_kh:
            visto.add(canon(id_to_kh[a], id_to_kh[b]))
    expu = set(visto)
    expu |= {canon(str(r["kh_A"]), str(r["kh_B"])) for _, r in p7a[p7a["p_par"] <= 1e-3].iterrows()}
    expu |= {canon(str(r["kh_A"]), str(r["kh_B"])) for _, r in p7b[p7b["p_B"] <= 1e-3].iterrows()}
    return visto, expu, ctrl, known


# ============================================================================================ z_pair + valores
def strata_of(pb, b):
    keys = [(min(int(pb[i]), 4), M.digit_class(int(b[i]))) for i in range(len(b))]
    if all(c <= 1 for c in Counter(keys).values()):
        keys = [M.digit_class(int(b[i])) for i in range(len(b))]
    groups = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    order = sorted(groups)
    idx = np.array([i for k in order for i in groups[k]], dtype=np.int64)
    starts = np.cumsum([0] + [len(groups[k]) for k in order]).astype(np.int64)
    return idx, starts


def vals_record(va, vb, pb, cid):
    """Valores anudados (> 0 en ambos) del tramo; devuelve dict con a, b, pos_b, cord_b, n, tasa, rho."""
    mask = (va > 0) & (vb > 0)
    n = int(mask.sum())
    rec = dict(n=n, tasa=np.nan, rho=np.nan)
    if n == 0:
        return rec
    a, b = va[mask].astype(np.float64), vb[mask].astype(np.float64)
    rec.update(a=a, b=b, pb=pb[mask].astype(np.int64), cid=cid[mask].astype(np.int64),
               tasa=float(np.mean(a == b)),
               rho=float(M._spearman(a, b)) if (a.std() > 0 and b.std() > 0) else 0.0)
    return rec


def z_A(corp, a, b):
    qa, qb = corp["A"][a], corp["A"][b]
    Sex = M.build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    Stol = M.build_S_tol(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    s_ex, _, oi, oj = M.sw_traceback(Sex, M.GAP_EX)
    s_tol, _, _, _ = M.sw_traceback(Stol, M.GAP_TOL)
    S32, T32 = np.ascontiguousarray(Sex, np.float32), np.ascontiguousarray(Stol, np.float32)
    zs = []
    for tarea, nid in (("F1z|N1", M.NULL_N1), ("F1z|N3", M.NULL_N3)):
        _, se, stl = M.reps_A(S32, T32, np.float32(M.GAP_EX), np.float32(M.GAP_TOL), nid,
                              qa["run_starts"], qb["run_starts"], qa["grp_starts"], qb["grp_starts"],
                              qa["use_grp"], qb["use_grp"], np.uint64(M.pair_seed(tarea, a, b)), nid, 0, N_Z,
                              0.0, 1.0, 0.0, 1.0, True)
        me, de = se[:N_HALF].mean(), max(se[:N_HALF].std(ddof=1), 1e-6)
        mt, dt = stl[:N_HALF].mean(), max(stl[:N_HALF].std(ddof=1), 1e-6)
        T = np.maximum((se[N_HALF:] - me) / de, (stl[N_HALF:] - mt) / dt)
        Tobs = max((s_ex - me) / de, (s_tol - mt) / dt)
        zs.append((Tobs - T.mean()) / max(T.std(ddof=1), 1e-6))
    rec = vals_record(qa["va"][oi], qb["va"][oj], qb["pos_in_g"][oj], np.asarray(oj, np.int64))
    return float(zs[0]), float(zs[1]), rec


def z_B(corp, a, b, max_sz):
    qa, qb = corp["B"][a], corp["B"][b]
    S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], max_sz)
    sB, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
    S32 = np.ascontiguousarray(S, np.float32)
    zs = []
    for tarea, nid, mode in (("F1z|N1", M.NULL_B1, 1), ("F1z|N3", M.NULL_B2, 2)):
        s = M.reps_B(S32, np.float32(M.GAP_EX), mode, np.uint64(M.pair_seed(tarea, a, b)), nid, 0, N_Z, 0.0, 1.0)
        s = s[N_HALF:]
        zs.append((sB - s.mean()) / max(s.std(ddof=1), 1e-6))
    goff = np.concatenate([[0], np.cumsum(qb["sz"])])
    va, vb, pb, cid = [], [], [], []
    for t in range(len(oi)):
        xa = qa["grp_val"][oi[t]]
        xb = qb["grp_val"][oj[t]]
        nb = len(xb)
        posb = np.arange(nb)[::-1] if rev == 1 else np.arange(nb)
        L = min(len(xa), nb)
        va.extend(xa[:L])
        vb.extend(xb[posb[:L]])
        pb.extend(posb[:L])
        cid.extend(goff[oj[t]] + posb[:L])
    rec = vals_record(np.asarray(va, np.int64), np.asarray(vb, np.int64), np.asarray(pb, np.int64),
                      np.asarray(cid, np.int64))
    return float(zs[0]), float(zs[1]), rec


# ============================================================================================ kernels
@njit(parallel=True, cache=True)
def e_estrat_kernel(A, B, off, sidx, sst, sst_off, seeds, n_perm):
    """E_estrat[rho] por par: flujo idéntico a M._values_null (rng_init(seed, NULL_VAL_RHO, t))."""
    P = off.shape[0] - 1
    out = np.empty(P)
    for p in prange(P):
        a = A[off[p]:off[p + 1]]
        b = B[off[p]:off[p + 1]]
        idx = sidx[off[p]:off[p + 1]]
        starts = sst[sst_off[p]:sst_off[p + 1]]
        bp = b.copy()
        acc = 0.0
        for t in range(n_perm):
            st = M.rng_init(seeds[p], M.NULL_VAL_RHO, t)
            for s in range(starts.shape[0] - 1):
                lo = starts[s]
                hi = starts[s + 1]
                if hi - lo > 1:
                    vals = np.empty(hi - lo)
                    for u in range(hi - lo):
                        vals[u] = b[idx[lo + u]]
                    M.rng_shuffle(st, vals)
                    for u in range(hi - lo):
                        bp[idx[lo + u]] = vals[u]
            acc += M._spearman(a, bp) if bp.std() > 0 else 0.0
        out[p] = acc / n_perm
    return out


@njit(cache=True, inline="always")
def _key(qseed, rep, cord):
    k = M._mix64(np.uint64(qseed) + M._GOLD)
    k = M._mix64(k ^ (np.uint64(rep) * M._M1 + M._GOLD))
    return M._mix64(k ^ (np.uint64(cord) * M._M2 + M._GOLD))


@njit(parallel=True, cache=True)
def f1b_null_kernel(A, B, CID, off, sidx, sst, sst_off, qseed, E, n_rep, tasa_max):
    """Réplicas F1b: permutación de los valores del quipu b dentro de cada estrato de su tramo, ordenando por una
    clave aleatoria por (quipu, réplica, cuerda) compartida entre todos los pares que contienen ese quipu."""
    P = off.shape[0] - 1
    RHO = np.empty((n_rep, P), dtype=np.float32)
    SEL = np.zeros((n_rep, P), dtype=np.uint8)
    for r in prange(n_rep):
        for p in range(P):
            a = A[off[p]:off[p + 1]]
            b = B[off[p]:off[p + 1]]
            cid = CID[off[p]:off[p + 1]]
            idx = sidx[off[p]:off[p + 1]]
            starts = sst[sst_off[p]:sst_off[p + 1]]
            bp = b.copy()
            for s in range(starts.shape[0] - 1):
                lo = starts[s]
                hi = starts[s + 1]
                if hi - lo > 1:
                    keys = np.empty(hi - lo, dtype=np.uint64)
                    for u in range(hi - lo):
                        keys[u] = _key(qseed[p], r + 1, cid[idx[lo + u]])
                    o = np.argsort(keys)
                    for u in range(hi - lo):
                        bp[idx[lo + u]] = b[idx[lo + o[u]]]
            hits = 0
            for i in range(a.shape[0]):
                if a[i] == bp[i]:
                    hits += 1
            tasa = hits / a.shape[0]
            rho = M._spearman(a, bp) if (a.std() > 0 and bp.std() > 0) else 0.0
            RHO[r, p] = rho - E[p]
            SEL[r, p] = 1 if tasa < tasa_max else 0
    return RHO, SEL


@njit(cache=True)
def _tau_b(x, y):
    n = x.shape[0]
    s = 0.0
    tx = 0.0
    ty = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            dx = x[i] - x[j]
            dy = y[i] - y[j]
            sx = 1.0 if dx > 0 else (-1.0 if dx < 0 else 0.0)
            sy = 1.0 if dy > 0 else (-1.0 if dy < 0 else 0.0)
            if sx == 0.0:
                tx += 1.0
            if sy == 0.0:
                ty += 1.0
            s += sx * sy
    n0 = n * (n - 1) / 2.0
    den = math.sqrt((n0 - tx) * (n0 - ty))
    return s / den if den > 0 else np.nan


@njit(parallel=True, cache=True)
def tau_strat_kernel(Z, RHO, SEL, coh, use):
    """tau_F1b = sum_c n_c tau_c / sum_c n_c por réplica (filas de RHO/SEL); devuelve (tau, tau_A, tau_B, n_A, n_B)."""
    R = RHO.shape[0]
    P = Z.shape[0]
    out = np.full((R, 5), np.nan)
    for r in prange(R):
        num = 0.0
        den = 0.0
        for c in range(2):
            cnt = 0
            for p in range(P):
                if use[p] and coh[p] == c and SEL[r, p]:
                    cnt += 1
            x = np.empty(cnt)
            y = np.empty(cnt)
            k = 0
            for p in range(P):
                if use[p] and coh[p] == c and SEL[r, p]:
                    x[k] = Z[p]
                    y[k] = RHO[r, p]
                    k += 1
            out[r, 3 + c] = cnt
            if cnt >= 3:
                t = _tau_b(x, y)
                out[r, 1 + c] = t
                if t == t:
                    num += cnt * t
                    den += cnt
        out[r, 0] = num / den if den > 0 else np.nan
    return out


@njit(parallel=True, cache=True)
def f1a_kernel(ZA, ZB, u_starts, u_mem, use_u, s_starts, s_mem, seeds, SA_all, NA_all, SB_all, NB_all):
    """Por réplica (0 = identidad) y cohorte: [balanceado por unidad, ponderado por par] (intra - inter).
    Todas las unidades excluyen sus pares del término inter; solo las unidades con use_u = 1 entran en intra."""
    nq = ZA.shape[0]
    nu = u_starts.shape[0] - 1
    R = seeds.shape[0]
    out = np.empty((R, 2, 2))
    for r in prange(R):
        sig = np.arange(nq)
        if r > 0:
            st = M.rng_init(seeds[r], 41, 0)
            for s in range(s_starts.shape[0] - 1):
                lo = s_starts[s]
                hi = s_starts[s + 1]
                if hi - lo > 1:
                    blk = s_mem[lo:hi].copy()
                    M.rng_shuffle(st, blk)
                    for u in range(hi - lo):
                        sig[s_mem[lo + u]] = blk[u]
        stamp = np.zeros((nq, nq), dtype=np.uint8)
        for c in range(2):
            Z = ZA if c == 0 else ZB
            s_all = SA_all if c == 0 else SB_all
            n_all = NA_all if c == 0 else NB_all
            if c == 1:
                stamp[:, :] = 0
            um_sum = 0.0
            um_n = 0
            ss = 0.0
            ns = 0
            su = 0.0
            nsu = 0
            for u in range(nu):
                used = use_u[u] == 1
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
                            sv = stamp[i, j]
                            if sv & 1 == 0:
                                ss += z
                                ns += 1
                                sv |= 1
                            if used:
                                ssum += z
                                scnt += 1
                                if sv & 2 == 0:
                                    su += z
                                    nsu += 1
                                    sv |= 2
                            stamp[i, j] = sv
                if scnt > 0:
                    um_sum += ssum / scnt
                    um_n += 1
            inter = (s_all - ss) / max(n_all - ns, 1)
            out[r, c, 0] = um_sum / max(um_n, 1) - inter
            out[r, c, 1] = su / max(nsu, 1) - inter
    return out


@njit(parallel=True, cache=True)
def intra_masks(u_starts, u_mem, s_starts, s_mem, seeds, pi, pj, nq):
    """Indicador intra (comparten unidad tras la permutación de F1a) para cada par del universo y réplica."""
    R = seeds.shape[0]
    P = pi.shape[0]
    out = np.zeros((R, P), dtype=np.uint8)
    for r in prange(R):
        sig = np.arange(nq)
        if r > 0:
            st = M.rng_init(seeds[r], 41, 0)
            for s in range(s_starts.shape[0] - 1):
                lo = s_starts[s]
                hi = s_starts[s + 1]
                if hi - lo > 1:
                    blk = s_mem[lo:hi].copy()
                    M.rng_shuffle(st, blk)
                    for u in range(hi - lo):
                        sig[s_mem[lo + u]] = blk[u]
        mat = np.zeros((nq, nq), dtype=np.uint8)
        for u in range(u_starts.shape[0] - 1):
            for x in range(u_starts[u], u_starts[u + 1]):
                for y in range(x + 1, u_starts[u + 1]):
                    i = sig[u_mem[x]]
                    j = sig[u_mem[y]]
                    if i > j:
                        i, j = j, i
                    mat[i, j] = 1
        for p in range(P):
            out[r, p] = mat[pi[p], pj[p]]
    return out


# ============================================================================================ utilidades
def pval(null, obs):
    null = np.asarray(null)
    null = null[~np.isnan(null)]
    return float((1 + np.sum(null >= obs - 1e-12)) / (len(null) + 1))


def flatten(recs):
    A, B, CID, SIDX, SST, off, sst_off = [], [], [], [], [], [0], [0]
    for rc in recs:
        idx, starts = strata_of(rc["pb"], rc["b"])
        A.append(rc["a"]); B.append(rc["b"]); CID.append(rc["cid"]); SIDX.append(idx); SST.append(starts)
        off.append(off[-1] + len(rc["a"])); sst_off.append(sst_off[-1] + len(starts))
    cat = lambda L, dt: np.concatenate(L).astype(dt) if L else np.zeros(0, dt)  # noqa: E731
    return (cat(A, np.float64), cat(B, np.float64), cat(CID, np.int64), cat(SIDX, np.int64), cat(SST, np.int64),
            np.array(off, np.int64), np.array(sst_off, np.int64))


def r4(x):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), 6)


# ============================================================================================ main
def main():
    t0 = time.time()
    log(f"=== 03_ejecutar_F1.py — P07b v1.1, Familia 1 ({time.strftime('%Y-%m-%dT%H:%M:%S')}) ===")
    rep = M.verify_hashes_p07b(require_e1=True)
    assert all(rep.values())
    log(f"[HASH] {len(rep)}/{len(rep)} SHA-256 (§0.2 + preregistro + E0 + E1/MANIFEST) coinciden")
    b6b = json.loads((DIR / "B6b.json").read_text(encoding="utf-8"))
    den = json.loads((DIR / "denominadores_P07b.json").read_text(encoding="utf-8"))
    log(f"[CONF] B6b veredicto = {b6b.get('veredicto')}; {M.get_num_threads()} hilos Numba")

    e0 = load_mod(DIR / "00_definir_archivos.py", "e0_mod")
    corp = M.load_corpus_p07b()
    mq = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv", low_memory=False)
    regs = {r["kh_id"]: e0.get_reg(r) for _, r in mq.iterrows()}
    region = {k: (str(v) if pd.notna(v) and str(v).strip() else "∅") for k, v in zip(mq["kh_id"], mq["region"])}
    elA = {k for k, q in corp["A"].items() if len(q["ca"]) >= 10 and q["n_colores"] >= 2 and regs.get(k, "UNK") != "UNK"}
    elB = {k for k, q in corp["B"].items() if len(q["sz"]) >= 5 and len(set(q["sz"].tolist())) >= 2}
    assert len(elA) == den["n_elig_A"] and len(elB) == den["n_elig_B"], (len(elA), len(elB))
    log(f"[ELEG] A = {len(elA)}, B = {len(elB)} (= E0)")
    max_sz = corp["max_sz"] + 2

    # ---------------------------------------------------------------- etiquetas y unidades
    visto, expu, ctrl, known = label_lists(e0, mq)
    dups = pd.read_csv(DIR / "duplicados_excluidos_P07b.csv")
    dup = {canon(a, b) for a, b in zip(dups["kh_A"], dups["kh_B"])}
    pares = pd.read_csv(DIR / "pares_P07b.csv")
    for col, S in (("visto_en_p07", visto), ("expuesto_p07", expu), ("control_positivo", ctrl),
                   ("copia_valor_conocida", known)):
        got = np.array([int(canon(a, b) in S) for a, b in zip(pares["kh_A"], pares["kh_B"])])
        assert (got == pares[col].values).all(), f"reconstrucción de {col} no coincide con E0"
    log(f"[ETIQ] listas reconstruidas = E0 en las {len(pares)} filas intra; totales (todo par): visto {len(visto)}, "
        f"expuesto {len(expu)}, control {len(ctrl)}, copia conocida {len(known)}, duplicados {len(dup)}")
    excl_lab = visto | ctrl | known | dup

    glob = sorted(elA | elB)
    gi = {k: i for i, k in enumerate(glob)}
    nq = len(glob)
    arch = pd.read_csv(DIR / "archivos_P07b.csv")
    ulist = []
    for lab, d in arch.groupby("unidad_archivo", sort=True):
        mem = sorted({gi[k] for k in d["kh_id"] if k in gi})
        kfgs = set(d["kfg_id"].astype(str))
        ulist.append(dict(label=lab, nivel=d["nivel"].iloc[0], mem=mem, kfg=kfgs, n_miembros=int(d["kh_id"].nunique())))
    assert len(ulist) == den["n_unidades_archivo"], len(ulist)
    units = [u for u in ulist if len(u["mem"]) >= 2]
    nu = len(units)
    u_starts = np.cumsum([0] + [len(u["mem"]) for u in units]).astype(np.int64)
    u_mem = np.array([x for u in units for x in u["mem"]], dtype=np.int64)
    pair_units = defaultdict(set)
    for k, u in enumerate(units):
        for x, i in enumerate(u["mem"]):
            for j in u["mem"][x + 1:]:
                pair_units[(i, j)].add(k)
    lote = np.array([u["nivel"] == "LOTE" for u in units], dtype=np.int64)
    motiv = np.array([("UR053" in u["label"]) or ("incahuasi" in u["label"].lower())
                      or (u["nivel"] == "LOTE" and any(f.startswith("UR053") for f in u["kfg"])) for u in units])
    pacha = np.array(["pachacamac" in u["label"].lower() for u in units])
    log(f"[UNIDADES] {len(ulist)} unidades (B4); {nu} con >= 2 quipus elegibles; LOTE {int(lote.sum())}; "
        f"motivadoras {[u['label'] for u, m in zip(units, motiv) if m]}; pachacamac {[u['label'] for u, m in zip(units, pacha) if m]}")

    # ---------------------------------------------------------------- universo de pares
    rows = []
    elA_s, elB_s = sorted(elA), sorted(elB)
    for c, els in (("A", elA_s), ("B", elB_s)):
        for x, a in enumerate(els):
            for b in els[x + 1:]:
                if c == "A" and regs[a] != regs[b]:
                    continue
                rows.append((c, a, b))
    U = pd.DataFrame(rows, columns=["cohorte", "kh_A", "kh_B"])
    U["i"] = U["kh_A"].map(gi)
    U["j"] = U["kh_B"].map(gi)
    U["intra"] = [int((i, j) in pair_units) for i, j in zip(U["i"], U["j"])]
    U["dup"] = [int((a, b) in dup) for a, b in zip(U["kh_A"], U["kh_B"])]
    U["excl_etiqueta"] = [int((a, b) in excl_lab) for a, b in zip(U["kh_A"], U["kh_B"])]
    U["expuesto"] = [int((a, b) in expu) for a, b in zip(U["kh_A"], U["kh_B"])]
    for c in "AB":
        d = U[U["cohorte"] == c]
        log(f"[UNIVERSO {c}] {len(d):,} pares; intra {int(d['intra'].sum()):,} / inter {int((1 - d['intra']).sum()):,}; "
            f"tras duplicados: intra {int(((d['intra'] == 1) & (d['dup'] == 0)).sum()):,}, inter "
            f"{int(((d['intra'] == 0) & (d['dup'] == 0)).sum()):,} (E0 inter: {den['inter_' + c]:,}); "
            f"excluidos por etiqueta (incl. dup): {int(d['excl_etiqueta'].sum())}")
    work = U[U["excl_etiqueta"] == 0].reset_index(drop=True)

    # ---------------------------------------------------------------- z_pair y valores
    key = list(zip(work["cohorte"], work["kh_A"], work["kh_B"]))
    cache = None
    if Z_CACHE.exists():
        cz = pd.read_csv(Z_CACHE)
        if list(zip(cz["cohorte"], cz["kh_A"], cz["kh_B"])) == key:
            cache = cz
    recs = [None] * len(work)
    tz = time.time()
    if cache is not None:
        log(f"[Z] tabla z_pair reutilizada de {Z_CACHE.name} (misma lista de pares; se recalculan los valores)")
        zN1, zN3 = cache["z_N1"].values, cache["z_N3"].values
        for k, (c, a, b) in enumerate(key):
            if c == "A":
                qa, qb = corp["A"][a], corp["A"][b]
                Sex = M.build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
                _, _, oi, oj = M.sw_traceback(Sex, M.GAP_EX)
                recs[k] = vals_record(qa["va"][oi], qb["va"][oj], qb["pos_in_g"][oj], np.asarray(oj, np.int64))
            else:
                qa, qb = corp["B"][a], corp["B"][b]
                S = M.build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], max_sz)
                _, rev, oi, oj = M.sw_traceback(S, M.GAP_EX)
                goff = np.concatenate([[0], np.cumsum(qb["sz"])])
                va, vb, pb, cid = [], [], [], []
                for t in range(len(oi)):
                    xa, xb = qa["grp_val"][oi[t]], qb["grp_val"][oj[t]]
                    nb = len(xb)
                    posb = np.arange(nb)[::-1] if rev == 1 else np.arange(nb)
                    L = min(len(xa), nb)
                    va.extend(xa[:L]); vb.extend(xb[posb[:L]]); pb.extend(posb[:L]); cid.extend(goff[oj[t]] + posb[:L])
                recs[k] = vals_record(np.asarray(va, np.int64), np.asarray(vb, np.int64), np.asarray(pb, np.int64),
                                      np.asarray(cid, np.int64))
    else:
        zN1 = np.empty(len(work))
        zN3 = np.empty(len(work))
        for k, (c, a, b) in enumerate(key):
            z1, z3, rc = z_A(corp, a, b) if c == "A" else z_B(corp, a, b, max_sz)
            zN1[k], zN3[k], recs[k] = z1, z3, rc
            if (k + 1) % 10000 == 0:
                log(f"    [Z] {k + 1:,}/{len(work):,} pares ({time.time() - tz:.0f} s)")
    work["z_N1"] = zN1
    work["z_N3"] = zN3
    work["z_pair"] = np.minimum(zN1, zN3)
    work["z_clip"] = np.clip(work["z_pair"].values, *Z_CLIP)
    work["n_anudados"] = [r["n"] for r in recs]
    work["tasa_exacta_val"] = [r["tasa"] for r in recs]
    work["rho_val"] = [r["rho"] for r in recs]
    log(f"[Z] {len(work):,} pares × {2 * N_Z} réplicas en {time.time() - tz:.0f} s; z_pair medio A "
        f"{work.loc[work.cohorte == 'A', 'z_pair'].mean():.3f}, B {work.loc[work.cohorte == 'B', 'z_pair'].mean():.3f}; "
        f"recortados a [-5, 10]: {int((work['z_pair'] != work['z_clip']).sum())}")

    # E_estrat una sola vez (B14) para todo par con n_anudados >= 8
    te = time.time()
    has8 = np.flatnonzero(work["n_anudados"].values >= N_KN_F1B)
    A_, B_, CID_, SIDX_, SST_, off_, sst_off_ = flatten([recs[k] for k in has8])
    seeds_val = np.array([M.pair_seed("VAL", work.at[k, "kh_A"], work.at[k, "kh_B"]) for k in has8], dtype=np.uint64)
    E8 = e_estrat_kernel(A_, B_, off_, SIDX_, SST_, sst_off_, seeds_val, N_EVAL)
    work["E_estrat_rho"] = np.nan
    work.loc[has8, "E_estrat_rho"] = E8
    work["rho_tilde"] = work["rho_val"] - work["E_estrat_rho"]
    log(f"[E_estrat] {len(has8):,} pares con n_anudados >= 8 × {N_EVAL} permutaciones ({time.time() - te:.0f} s)")
    work["excl_tasa025"] = (work["tasa_exacta_val"] >= TASA_F1).astype(int)
    work.drop(columns=["z_clip"]).to_csv(Z_CACHE, index=False, float_format="%.17g")
    log(f"[SALIDA] {Z_CACHE.name}: {len(work):,} filas (z_N1, z_N3, z_pair, valores, E_estrat)")

    # ================================================================ F1a
    log("\n=== P07b.F1a (§4.1) ===")
    f1a_ok = work[work["excl_tasa025"] == 0]
    log(f"[F1a] pares en F1a: A intra {int(((f1a_ok.cohorte == 'A') & (f1a_ok.intra == 1)).sum()):,} / inter "
        f"{int(((f1a_ok.cohorte == 'A') & (f1a_ok.intra == 0)).sum()):,}; B intra "
        f"{int(((f1a_ok.cohorte == 'B') & (f1a_ok.intra == 1)).sum()):,} / inter "
        f"{int(((f1a_ok.cohorte == 'B') & (f1a_ok.intra == 0)).sum()):,}; excluidos tasa >= 0.25: "
        f"{int(work['excl_tasa025'].sum())}")

    def zmats(df):
        Zs = []
        for c in "AB":
            Z = np.full((nq, nq), np.nan)
            d = df[df.cohorte == c]
            Z[d["i"].values, d["j"].values] = np.clip(d["z_pair"].values, *Z_CLIP)
            Zs.append(Z)
        return Zs

    terc = {}
    for elset, keyf, isA in ((elA, lambda k: len(corp["A"][k]["ca"]), True), (elB, lambda k: len(corp["B"][k]["sz"]), False)):
        byreg = defaultdict(list)
        for k in elset:
            byreg[regs[k]].append(k)
        for r_, ks in byreg.items():
            v = np.array([keyf(k) for k in ks])
            q1, q2 = np.quantile(v, [1 / 3, 2 / 3])
            for k, x in zip(ks, v):
                terc[(k, isA)] = int(x > q1) + int(x > q2)
    strata = defaultdict(list)
    for k in glob:
        pat = "AB" if (k in elA and k in elB) else ("A" if k in elA else "B")
        t = terc[(k, True)] if k in elA else terc[(k, False)]
        strata[(regs[k], t, region.get(k, "∅"), pat)].append(gi[k])
    s_starts = np.cumsum([0] + [len(v) for v in strata.values()]).astype(np.int64)
    s_mem = np.array([x for v in strata.values() for x in v], dtype=np.int64)
    log(f"[F1a|estratos] {len(strata)} estratos (reg × tercil × region × patrón); "
        f"{sum(len(v) == 1 for v in strata.values())} singletons")
    seeds_f1a = np.array([0] + [task_seed("F1a|perm", str(r)) for r in range(1, N_PERM_F1A + 1)], dtype=np.uint64)

    def run_f1a(df, use, seeds=seeds_f1a):
        ZA, ZB = zmats(df)
        SA, NA = float(np.nansum(ZA)), int(np.isfinite(ZA).sum())
        SB, NB = float(np.nansum(ZB)), int(np.isfinite(ZB).sum())
        return f1a_kernel(ZA, ZB, u_starts, u_mem, use.astype(np.int64), s_starts, s_mem, seeds, SA, NA, SB, NB)

    def summ(out, k=0, comp=None):
        T = out[:, :, k].sum(axis=1) if comp is None else out[:, comp, k]
        return dict(T=r4(T[0]), p=r4(pval(T[1:], T[0])), null_media=r4(np.mean(T[1:])), null_sd=r4(np.std(T[1:])))

    tf = time.time()
    all_u = np.ones(nu, np.int64)
    out_all = run_f1a(f1a_ok, all_u)
    out_lote = run_f1a(f1a_ok, lote)
    prim = summ(out_all)
    log(f"[F1a] T_F1a = {prim['T']:.4f} (A {out_all[0, 0, 0]:.4f} + B {out_all[0, 1, 0]:.4f}); "
        f"p = {prim['p']:.5f} (B = {N_PERM_F1A:,}; nulo {prim['null_media']:.4f} ± {prim['null_sd']:.4f}) "
        f"({time.time() - tf:.0f} s)")

    # bootstrap de unidades (B14): término intra remuestreado, término inter fijo
    ZA, ZB = zmats(f1a_ok)
    umeans = np.full((nu, 2), np.nan)
    inter_obs = []
    for c, Z in enumerate((ZA, ZB)):
        stampm = np.zeros((nq, nq), bool)
        for k, u in enumerate(units):
            zz = []
            for x, i in enumerate(u["mem"]):
                for j in u["mem"][x + 1:]:
                    if np.isfinite(Z[i, j]):
                        zz.append(Z[i, j]); stampm[i, j] = True
            if zz:
                umeans[k, c] = np.mean(zz)
        fin = np.isfinite(Z)
        inter_obs.append(float(Z[fin & ~stampm].mean()))
    T_chk = sum(np.nanmean(umeans[:, c]) - inter_obs[c] for c in range(2))
    assert abs(T_chk - out_all[0, :, 0].sum()) < 1e-9, (T_chk, out_all[0, :, 0].sum())
    Tb = np.empty(N_BOOT)
    for b in range(N_BOOT):
        rng = np.random.default_rng(task_seed("F1|boot", str(b)))
        ix = rng.integers(0, nu, nu)
        Tb[b] = sum(np.nanmean(umeans[ix, c]) - inter_obs[c] for c in range(2))
    ci = [float(np.percentile(Tb, 2.5)), float(np.percentile(Tb, 97.5))]
    log(f"[F1a|boot] IC 95 % (percentil, {N_BOOT:,} remuestreos de {nu} unidades; inter fijo) = "
        f"[{ci[0]:.4f}, {ci[1]:.4f}]; media de unidades A {np.nanmean(umeans[:, 0]):.4f} vs inter {inter_obs[0]:.4f}; "
        f"B {np.nanmean(umeans[:, 1]):.4f} vs inter {inter_obs[1]:.4f}")

    sec = dict(i_LOTE=summ(out_lote), ii_A=summ(out_all, comp=0), ii_B=summ(out_all, comp=1),
               iii_ponderado_por_par=summ(out_all, k=1))
    for k, v in sec.items():
        log(f"[F1a|sec {k}] T = {v['T']:.4f}, p = {v['p']:.5f}")

    # ================================================================ F1b
    log("\n=== P07b.F1b (§4.2) ===")
    # una fila por par: A si es elegible en A (escala T_A), si no B
    w2 = work.copy()
    w2["pk"] = list(zip(w2["i"], w2["j"]))
    inA = set(w2.loc[w2.cohorte == "A", "pk"])
    w2 = w2[(w2.cohorte == "A") | ~w2["pk"].isin(inA)].reset_index(drop=True)
    cand = w2[w2["n_anudados"] >= N_KN_F1B].reset_index(drop=True)
    cand_intra = cand[cand.intra == 1].reset_index(drop=True)
    sel_obs = (cand_intra["tasa_exacta_val"] < TASA_F1B).values.astype(np.uint8)
    coh = (cand_intra["cohorte"] == "B").values.astype(np.int64)
    Zc = cand_intra["z_pair"].values.astype(np.float64)
    log(f"[F1b] intra con n_anudados >= 8: {len(cand_intra):,} (A {int((coh == 0).sum())}, B {int((coh == 1).sum())}); "
        f"seleccionados observados (tasa < 0.15): {int(sel_obs.sum())} (A {int(sel_obs[coh == 0].sum())}, "
        f"B {int(sel_obs[coh == 1].sum())})")
    widx = [int(work.index[(work.cohorte == c) & (work.kh_A == a) & (work.kh_B == b)][0])
            for c, a, b in zip(cand_intra.cohorte, cand_intra.kh_A, cand_intra.kh_B)]
    A_, B_, CID_, SIDX_, SST_, off_, sst_off_ = flatten([recs[k] for k in widx])
    qseed = np.array([task_seed("F1b|perm", f"{c}|{b}") for c, b in zip(cand_intra.cohorte, cand_intra.kh_B)],
                     dtype=np.uint64)
    E_c = cand_intra["E_estrat_rho"].values.astype(np.float64)
    RHO_obs = cand_intra["rho_tilde"].values.astype(np.float32)[None, :]
    use_all = np.ones(len(cand_intra), np.uint8)
    obs_tau = tau_strat_kernel(Zc, RHO_obs, sel_obs[None, :], coh, use_all)[0]
    # comprobación con scipy
    for c in range(2):
        m_ = (coh == c) & (sel_obs == 1)
        if m_.sum() >= 3:
            ts = stats.kendalltau(Zc[m_], RHO_obs[0, m_], variant="b").statistic
            assert abs(ts - obs_tau[1 + c]) < 1e-9, (ts, obs_tau[1 + c])
    tb_ = time.time()
    RHO_n, SEL_n = f1b_null_kernel(A_, B_, CID_, off_, SIDX_, SST_, sst_off_, qseed, E_c, N_PERM_F1B, TASA_F1B)
    null_tau = tau_strat_kernel(Zc, RHO_n, SEL_n, coh, use_all)
    p_f1b = pval(null_tau[:, 0], obs_tau[0])
    # invariancia de E_estrat: media de rho bajo el nulo por par ≈ E_estrat (sin selección)
    inv_err = float(np.nanmax(np.abs(RHO_n.mean(axis=0).astype(np.float64)))) if RHO_n.size else np.nan
    log(f"[F1b] tau_F1b = {obs_tau[0]:.4f} (tau_A {obs_tau[1]:.4f}, n_A {int(obs_tau[3])}; tau_B {obs_tau[2]:.4f}, "
        f"n_B {int(obs_tau[4])}); p = {p_f1b:.5f} (B = {N_PERM_F1B:,}; nulo {np.nanmean(null_tau[:, 0]):.4f} ± "
        f"{np.nanstd(null_tau[:, 0]):.4f}; n seleccionados por réplica {np.mean(null_tau[:, 3] + null_tau[:, 4]):.1f}) "
        f"({time.time() - tb_:.0f} s)")
    log(f"[F1b|invariancia] max_p |media nula de rho - E_estrat| = {inv_err:.4f} (Monte Carlo, {N_PERM_F1B:,} réplicas)")
    p_f1b_coh = [pval(null_tau[:, 1 + c], obs_tau[1 + c]) for c in range(2)]

    # comparador inter-archivo (descriptivo)
    def tau_set(df):
        out, ns = [], []
        for c in "AB":
            d = df[(df.cohorte == c) & (df.tasa_exacta_val < TASA_F1B)]
            ns.append(len(d))
            out.append(stats.kendalltau(d["z_pair"], d["rho_tilde"], variant="b").statistic if len(d) >= 3 else np.nan)
        tot = sum(n * t for n, t in zip(ns, out) if np.isfinite(t)) / max(sum(n for n, t in zip(ns, out) if np.isfinite(t)), 1)
        return tot, out, ns
    tc = time.time()
    tau_inter, tau_inter_c, n_inter_c = tau_set(cand[cand.intra == 0])
    tau_intra_chk, _, _ = tau_set(cand_intra)
    assert abs(tau_intra_chk - obs_tau[0]) < 1e-9
    masks = intra_masks(u_starts, u_mem, s_starts, s_mem, seeds_f1a[:N_PERM_CMP + 1],
                        cand["i"].values.astype(np.int64), cand["j"].values.astype(np.int64), nq)
    diffs = np.empty(N_PERM_CMP + 1)
    for r in range(N_PERM_CMP + 1):
        m_ = masks[r].astype(bool)
        diffs[r] = tau_set(cand[m_])[0] - tau_set(cand[~m_])[0]
    p_cmp = pval(diffs[1:], diffs[0])
    log(f"[F1b|inter] tau_inter = {tau_inter:.4f} (A {tau_inter_c[0]:.4f}, n {n_inter_c[0]:,}; B {tau_inter_c[1]:.4f}, "
        f"n {n_inter_c[1]:,}); tau_intra - tau_inter = {diffs[0]:.4f}, p(etiquetas, {N_PERM_CMP:,}) = {p_cmp:.4f} "
        f"({time.time() - tc:.0f} s)")

    # ================================================================ robustez §4.4
    log("\n=== Robustez §4.4 ===")
    pu = [pair_units[(i, j)] for i, j in zip(cand_intra["i"], cand_intra["j"])]

    def f1b_subset(keep_units, drop_pairs=None, R=N_PERM_F1B):
        use = np.array([len(s & keep_units) > 0 for s in pu], np.uint8)
        if drop_pairs is not None:
            use &= (~drop_pairs).astype(np.uint8)
        o = tau_strat_kernel(Zc, RHO_obs, sel_obs[None, :], coh, use)[0]
        nl = tau_strat_kernel(Zc, RHO_n[:R], SEL_n[:R], coh, use)
        return float(o[0]), pval(nl[:, 0], o[0]), int(o[3] + o[4])

    rob = {}
    allk = set(range(nu))
    for name, mask_u in (("1_sin_motivadores", motiv), ("2_sin_pachacamac", pacha)):
        use = (~mask_u).astype(np.int64)
        o = run_f1a(f1a_ok, use)
        s = summ(o)
        tb, pb, nb = f1b_subset(allk - set(np.flatnonzero(mask_u)))
        rob[name] = dict(unidades_excluidas=[units[k]["label"] for k in np.flatnonzero(mask_u)],
                         F1a=s, F1b=dict(tau=r4(tb), p=r4(pb), n=nb))
        log(f"[ROB {name}] F1a T = {s['T']:.4f}, p = {s['p']:.5f}; F1b tau = {tb:.4f}, p = {pb:.5f} (n = {nb})")

    expo_df = f1a_ok[f1a_ok["expuesto"] == 0]
    o = run_f1a(expo_df, all_u)
    s = summ(o)
    dropE = (cand_intra["expuesto"] == 1).values
    tb, pb, nb = f1b_subset(allk, dropE)
    rob["4_sin_EXPUESTO_P07"] = dict(pares_excluidos_F1a=int((f1a_ok["expuesto"] == 1).sum()),
                                     F1a=s, F1b=dict(tau=r4(tb), p=r4(pb), n=nb))
    log(f"[ROB 4_sin_EXPUESTO_P07] F1a T = {s['T']:.4f}, p = {s['p']:.5f}; F1b tau = {tb:.4f}, p = {pb:.5f} (n = {nb})")

    tl = time.time()
    loo = []
    for k in range(nu):
        use = all_u.copy(); use[k] = 0
        o = run_f1a(f1a_ok, use)
        s = summ(o)
        tb, pb, nb = f1b_subset(allk - {k}, R=N_PERM_LOO_F1B)
        loo.append(dict(unidad=units[k]["label"], F1a_T=s["T"], F1a_p=s["p"], F1b_tau=r4(tb), F1b_p=r4(pb), F1b_n=nb))
    ldf = pd.DataFrame(loo)
    p_f1b_1k = pval(null_tau[:N_PERM_LOO_F1B, 0], obs_tau[0])
    ldf["dp_F1a"] = ldf["F1a_p"] - prim["p"]
    ldf["dp_F1b"] = ldf["F1b_p"] - p_f1b_1k
    ia = int(ldf["dp_F1a"].abs().idxmax())
    ib = int(ldf["dp_F1b"].abs().idxmax())
    rob["3_dejar_uno_fuera"] = dict(
        n_unidades=nu, B_F1a=N_PERM_F1A, B_F1b=N_PERM_LOO_F1B, p_F1b_referencia_mismas_replicas=r4(p_f1b_1k),
        F1a_max_cambio_p=r4(ldf.at[ia, "dp_F1a"]), F1a_unidad_mas_influyente=ldf.at[ia, "unidad"],
        F1a_p_rango=[r4(ldf["F1a_p"].min()), r4(ldf["F1a_p"].max())],
        F1b_max_cambio_p=r4(ldf.at[ib, "dp_F1b"]), F1b_unidad_mas_influyente=ldf.at[ib, "unidad"],
        F1b_p_rango=[r4(ldf["F1b_p"].min()), r4(ldf["F1b_p"].max())],
        tabla=[{k: (r4(v) if isinstance(v, float) else v) for k, v in rw.items()} for rw in ldf.to_dict("records")])
    log(f"[ROB 3_dejar_uno_fuera] {nu} unidades ({time.time() - tl:.0f} s): F1a p ∈ [{ldf['F1a_p'].min():.5f}, "
        f"{ldf['F1a_p'].max():.5f}], máx |Δp| = {ldf.at[ia, 'dp_F1a']:+.5f} ({ldf.at[ia, 'unidad']}); "
        f"F1b p ∈ [{ldf['F1b_p'].min():.4f}, {ldf['F1b_p'].max():.4f}], máx |Δp| = {ldf.at[ib, 'dp_F1b']:+.4f} "
        f"({ldf.at[ib, 'unidad']}; referencia p con {N_PERM_LOO_F1B:,} réplicas = {p_f1b_1k:.4f})")

    # banderas (§4.4): solo se evalúan en los umbrales Holm en que la primaria rechazaría
    def flags(p_prim, key):
        out = {}
        for th in HOLM:
            if p_prim <= th:
                out[f"{th:.4f}"] = [fl for fl, rk in (("DEPENDE_DE_ARCHIVO_MOTIVADOR", "1_sin_motivadores"),
                                                      ("DEPENDE_DE_PACHACAMAC", "2_sin_pachacamac"),
                                                      ("SENSIBLE_A_EXPOSICION", "4_sin_EXPUESTO_P07"))
                                    if rob[rk][key]["p"] > th]
        return out
    fl_a, fl_b = flags(prim["p"], "F1a"), flags(p_f1b, "F1b")
    log(f"[BANDERAS] F1a: {fl_a or 'primaria no rechaza en ningún umbral Holm'}; "
        f"F1b: {fl_b or 'primaria no rechaza en ningún umbral Holm'}")

    res = dict(
        version="P07b v1.1 — E2 Familia 1 (03_ejecutar_F1.py)",
        fecha=time.strftime("%Y-%m-%dT%H:%M:%S"),
        hashes_verificados=len(rep), B6b_veredicto=b6b.get("veredicto"),
        universo=dict(
            n_quipus=nq, n_unidades=len(ulist), n_unidades_con_pares=nu,
            pares={c: dict(intra=int(((U.cohorte == c) & (U.intra == 1)).sum()),
                           inter=int(((U.cohorte == c) & (U.intra == 0)).sum()),
                           excl_etiqueta=int(((U.cohorte == c) & (U.excl_etiqueta == 1)).sum()),
                           F1a_intra=int(((f1a_ok.cohorte == c) & (f1a_ok.intra == 1)).sum()),
                           F1a_inter=int(((f1a_ok.cohorte == c) & (f1a_ok.intra == 0)).sum()),
                           excl_tasa025=int(((work.cohorte == c) & (work.excl_tasa025 == 1)).sum()))
                   for c in "AB"},
            nota_etiquetas="VISTO/CONTROL/COPIA/DUPLICADO reconstruidas literalmente desde las listas de E0 y aplicadas "
                           "a todo par (intra e inter); comprobadas contra pares_P07b.csv.",
        ),
        z_pair=dict(replicas=dict(N1_o_NB1=N_Z, N3_o_NB2=N_Z, mitad_variantes=N_HALF, mitad_T=N_HALF),
                    semillas="pair_seed('F1z|N1' | 'F1z|N3', kh_A, kh_B); en B N_B1 usa F1z|N1 y N_B2 usa F1z|N3",
                    recorte_F1a=list(Z_CLIP), tabla=Z_CACHE.name,
                    nota_B="T_B tiene una sola variante: estandarizarla con la mitad 1 es afín y no cambia z; "
                           "z_B usa la mitad 2 (réplicas 100..199)."),
        F1a=dict(primario=prim, componentes=dict(A=r4(out_all[0, 0, 0]), B=r4(out_all[0, 1, 0])),
                 intra_balanceado=dict(A=r4(np.nanmean(umeans[:, 0])), B=r4(np.nanmean(umeans[:, 1]))),
                 inter=dict(A=r4(inter_obs[0]), B=r4(inter_obs[1])),
                 IC95_bootstrap=[r4(ci[0]), r4(ci[1])], n_boot=N_BOOT, B=N_PERM_F1A, n_estratos=len(strata),
                 nota_bootstrap="Remuestreo de unidades fusionadas (B14) para el término intra; el término inter "
                                "(≈44k/65k pares) se mantiene fijo.",
                 secundarios=sec,
                 nota_secundarios="Secuencia fija sin alfa; solo interpretables si se rechaza la primaria (§4.1)."),
        F1b=dict(tau=r4(obs_tau[0]), p=r4(p_f1b), B=N_PERM_F1B,
                 por_cohorte=dict(A=dict(tau=r4(obs_tau[1]), n=int(obs_tau[3]), p=r4(p_f1b_coh[0])),
                                  B=dict(tau=r4(obs_tau[2]), n=int(obs_tau[4]), p=r4(p_f1b_coh[1]))),
                 n_candidatos_intra_n8=len(cand_intra),
                 nulo_media=r4(np.nanmean(null_tau[:, 0])), nulo_sd=r4(np.nanstd(null_tau[:, 0])),
                 n_sel_medio_nulo=r4(np.mean(null_tau[:, 3] + null_tau[:, 4])),
                 invariancia_E_estrat_max_abs=r4(inv_err),
                 comparador_inter=dict(tau_inter=r4(tau_inter), tau_inter_A=r4(tau_inter_c[0]),
                                       tau_inter_B=r4(tau_inter_c[1]), n_inter=dict(A=n_inter_c[0], B=n_inter_c[1]),
                                       diferencia_intra_menos_inter=r4(diffs[0]), p_etiquetas=r4(p_cmp),
                                       B=N_PERM_CMP, nota="Descriptivo, sin alfa; permutaciones = las 1,000 primeras "
                                                          "de F1a|perm aplicadas al grafo de unidades."),
                 nulo_documentacion=(
                     "Cada par se asigna a la escala A si es elegible en A y si no a B. Se permutan los valores del "
                     "segundo quipu del par (kh_B, el que define pos_en_grupo y clase_digitos como en E_estrat) entre "
                     "las cuerdas anudadas de su tramo alineado, dentro de cada estrato (pos_en_grupo × "
                     "clase_digitos, con la misma regla de caída a clase_digitos). La permutación de cada estrato es "
                     "el orden de una clave aleatoria splitmix64 por (quipu, réplica, cuerda), con semilla "
                     "task_seed('F1b|perm', cohorte|kh_B): así un quipu presente en varios tramos (varios pares) "
                     "recibe claves comunes y las permutaciones de pares que comparten quipu están acopladas "
                     "(intersecciones de tramos permutadas de forma coherente), mientras que cada par recibe "
                     "marginalmente una permutación uniforme dentro de quipu × tramo × estrato, exactamente el nulo "
                     "con el que se estimó E_estrat[rho] (invariante, no se recalcula). n_anudados es invariante "
                     "(solo se permutan cuerdas anudadas); tasa_exacta_val se recalcula y se reaplican tasa < 0.25 y "
                     "< 0.15 en cada réplica; z_pair y alineamientos fijos. Limitación declarada: los índices de "
                     "cuerda de A (colgantes con color) y de B (cuerdas de grupos) son espacios distintos, por lo "
                     "que un quipu que aparece como kh_B en un par A y en otro B no comparte claves entre cohortes.")),
        robustez=rob,
        banderas=dict(F1a=fl_a, F1b=fl_b,
                      nota="Banderas evaluadas en cada umbral Holm (0.0167, 0.025, 0.05) en que la primaria rechazaría; "
                           "el umbral efectivo depende del orden Holm con F2 (§5.2)."),
        tiempo_s=round(time.time() - t0, 1),
    )
    (DIR / "F1.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"\n[SALIDA] F1.json; tiempo total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
