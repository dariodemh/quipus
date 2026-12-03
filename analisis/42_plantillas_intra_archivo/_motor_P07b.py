#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
_motor_P07b.py — Motor de cálculo compartido de P07b v1.1 (sellado 3452fd58…fcc8e).

Lo importan 01_–05_. Contiene:
  - verify_hashes_p07b(): §0.2 (insumos), preregistro, salidas de E0 y, opcionalmente, MANIFEST de E1.
  - load_corpus_p07b(): secuencias de Cohorte A (color, color_base, grupo, valor, rachas N1, bloques N2, D_quipu)
    y de Cohorte B (tuplas (n_colgantes, n_subsidiarias) por grupo + color_base por cuerda).
  - RNG por contador (B11): splitmix64 puro en @njit con clave (seed_pair, null_id, rep_idx); cada réplica es
    reproducible con independencia del hilo de prange y del orden de iteración. Sin np.random en kernels.
  - Núcleos Smith–Waterman bidireccionales float32+fastmath (producción) y float64 (referencia A4).
  - Cohorte A: S_ex (P07 §2.1, g = 4.0) y S_tol (§2.1, g = 3.0); T_A = max(z_ex, z_tol); nulos N1/N2/N3;
    N2 exacto por enumeración si D <= 1e5; tramo, filtro relajado y evaluación de valores.
  - Cohorte B: SW de grupos (P07 §2.2), nulos N_B1/N_B2, T_B estandarizado, NMI de color_base (10,000 perms).
  - Besag–Clifford orientado a la decisión (§5.3, B12): B0 = 50 -> B1 = 2,000 -> secuencial h = 10, L = 2e6,
    parada por Clopper–Pearson 99.9 % frente al umbral vigente y poda unión-intersección (A5).

Ejecutado como script: autopruebas (hashes, A4, determinismo) y micro-benchmark §9.1.
"""
import hashlib
import json
import math
import platform
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange, get_num_threads
from scipy import stats

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
MAESTRO = ROOT / "analisis/36_corpus_maestro"
TRAZAS = DIR / "trazas"
MANIFEST = ROOT / "analisis/35_preregistros/MANIFEST_SHA256.csv"

SEED = 20261203
GAP_EX = 4.0
GAP_TOL = 3.0
B0 = 50
B1 = 2000
BC_H = 10
BC_L = 2_000_000
N_STD = 500
N_NMI = 10_000
N_VAL = 1000
D_EXACTO_MAX = 10**5
D_CAP = 10**12
CP_CONF = 0.999

# null_id (B11)
NULL_N1, NULL_N2, NULL_N3 = 1, 2, 3
NULL_B1, NULL_B2 = 11, 12
NULL_NMI = 21
NULL_VAL_EX, NULL_VAL_RHO, NULL_VAL_CV = 31, 32, 33

INPUT_HASHES = {
    "analisis/36_corpus_maestro/maestro_quipus.csv": "39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0",
    "analisis/36_corpus_maestro/maestro_cuerdas.csv": "52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f",
    "analisis/04_concordancias/resultados/pares_significativos.csv": "c293329951ba15861a9f53e72ddc578fe0ff04133fae0223905dee42f57fed6d",
    "analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json": "0a711570bea3f05f0da36a5754a1169921e1da286122b3f5e9bf25c84b56a407",
    "analisis/14_copias/pares_resumen.csv": "25c6ccafd3339a72f69c726940e20f786d64a598729445e004a5c7db5d0459e8",
    "analisis/22_formularios/archivos.py": "cf6a6664111de8180d0b8a2789a423f4a06ad0b4abbc1e61e296af62e66f725a",
    "analisis/22_formularios/formularios.csv": "73fcde2f63e8c74bac0e26c4c0e322071bdde2b90e44060d348cda9398cfb6e0",
    "analisis/40_copias_plantilla/cohorte_A_resultados.csv": "132d6ab7b59beff3bc7a67796817549954b2133c92ff2ec1cef6d81d20a6debb",
    "analisis/40_copias_plantilla/cohorte_B_resultados.csv": "f29732ab12237d5d55d9f236e480fe33b4f18a11de692a42d5c7f6d517a8fc9d",
    "analisis/35_preregistros/P07_copias_plantilla.md": "ac13f52d8806e85bcc710839004f5c02a4601b8a5517d1b2eb36de8e9b9fa9a0",
    "data/external/open-khipu-repository/data/khipu.db": "607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db",
}
PREREG_HASH = {
    "analisis/35_preregistros/P07b_plantillas_intra_archivo.md": "3452fd5857968df1220bc4041521ce551e768b49e7baae1ab8c0edb1304fcc8e",
}
E0_HASHES = {
    "analisis/42_plantillas_intra_archivo/00_definir_archivos.py": "819acb370d10d17829c5b7f1f4cc419c75c1274e482c8708270e7161b27f0c57",
    "analisis/42_plantillas_intra_archivo/archivos_P07b.csv": "dff878347a06df755ca028d9feb4576519d8767f2352424b542170275345edc6",
    "analisis/42_plantillas_intra_archivo/pares_P07b.csv": "29d4c10581eb93ccdf6056ff829d60fa4be71213446a3eecb824ba74fc57792d",
    "analisis/42_plantillas_intra_archivo/duplicados_excluidos_P07b.csv": "ded5ea2815a09de9b3ea994ede771cc1370e01bb9c6b3f78443c26d9d75ac8e4",
    "analisis/42_plantillas_intra_archivo/pares_no_rechazables_N2_P07b.csv": "5fc6a03af94b5157319d31e0abfe2854b2ff09d889fa8547680fc331818daf35",
    "analisis/42_plantillas_intra_archivo/denominadores_P07b.json": "72ab5ecf515f57143064b80f6c788be6ca8f3797f302c5106c879710d7232b0f",
}
E1_MANIFEST_IDS = ("P07b_E1_B6b", "P07b_E1_B7b")

# Escalera congelada §9.1 (orden estricto)
ESCALERA = [
    ("ESCALON_0", dict(n_b7=100, n_std=500)),
    ("ESCALON_1", dict(n_b7=50, n_std=500)),
    ("ESCALON_2", dict(n_b7=50, n_std=200)),
]
LIMITE_MIN = 60.0


class ProtocoloInvalido(RuntimeError):
    pass


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_hashes_p07b(require_e1=False):
    """Verifica §0.2 + preregistro + E0 (y MANIFEST de E1 si require_e1). Lanza ProtocoloInvalido si falla."""
    report = {}
    bad = []
    for table in (INPUT_HASHES, PREREG_HASH, E0_HASHES):
        for rel, exp in table.items():
            p = ROOT / rel
            got = sha256_file(p) if p.exists() else "AUSENTE"
            report[rel] = got == exp
            if got != exp:
                bad.append(f"{rel}: esperado {exp}, obtenido {got}")
    if require_e1:
        man = pd.read_csv(MANIFEST, dtype=str)
        for mid in E1_MANIFEST_IDS:
            row = man[man["id"] == mid]
            if row.empty:
                bad.append(f"MANIFEST sin {mid}")
                report[mid] = False
                continue
            arch = row.iloc[0]["archivo"]
            cand = [DIR / arch, ROOT / arch, MANIFEST.parent / arch]
            p = next((c for c in cand if c.exists()), None)
            ok = p is not None and sha256_file(p) == row.iloc[0]["sha256"]
            report[mid] = ok
            if not ok:
                bad.append(f"{mid}: {arch} ausente o hash distinto del MANIFEST")
    if bad:
        raise ProtocoloInvalido("PROTOCOLO_INVALIDO\n" + "\n".join(bad))
    return report


def pair_seed(tarea: str, kh_a: str, kh_b: str) -> int:
    lo, hi = (kh_a, kh_b) if kh_a < kh_b else (kh_b, kh_a)
    return int(hashlib.sha256(f"{SEED}|{tarea}|{lo}|{hi}".encode("utf-8")).hexdigest()[:8], 16)


# ==============================================================================
# RNG por contador (B11): splitmix64
# ==============================================================================
_GOLD = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


@njit(cache=True, inline="always")
def _mix64(z):
    z = (z ^ (z >> np.uint64(30))) * _M1
    z = (z ^ (z >> np.uint64(27))) * _M2
    return z ^ (z >> np.uint64(31))


@njit(cache=True)
def rng_init(seed_pair, null_id, rep_idx):
    """Estado inicial de la réplica (seed_pair, null_id, rep_idx); array de 1 uint64 (estado del contador)."""
    st = np.empty(1, dtype=np.uint64)
    k = _mix64(np.uint64(seed_pair) + _GOLD)
    k = _mix64(k ^ (np.uint64(null_id) * _M1 + _GOLD))
    k = _mix64(k ^ (np.uint64(rep_idx) * _M2 + _GOLD))
    st[0] = k
    return st


@njit(cache=True, inline="always")
def rng_next(st):
    st[0] = st[0] + _GOLD
    return _mix64(st[0])


@njit(cache=True, inline="always")
def rng_below(st, n):
    """Entero uniforme en [0, n) (Lemire por coma flotante de 53 bits; sesgo < 2^-40 para n < 2^13)."""
    u = rng_next(st) >> np.uint64(11)
    return int(float(u) * (1.0 / 9007199254740992.0) * n)


@njit(cache=True)
def rng_shuffle(st, arr):
    for i in range(arr.shape[0] - 1, 0, -1):
        j = rng_below(st, i + 1)
        t = arr[i]
        arr[i] = arr[j]
        arr[j] = t


# ==============================================================================
# Permutadores (N1, N2, N3, N_B1, N_B2)
# ==============================================================================
@njit(cache=True)
def perm_blocks_starts(st, starts, out):
    nb = starts.shape[0] - 1
    order = np.arange(nb)
    rng_shuffle(st, order)
    pos = 0
    for t in range(nb):
        b = order[t]
        for u in range(starts[b], starts[b + 1]):
            out[pos] = u
            pos += 1


@njit(cache=True)
def perm_fixed_block(st, n, block, out):
    """Bloques de longitud `block` con fase aleatoria; block <= 1 o n <= block -> permutación libre."""
    if block <= 1 or n <= block:
        for i in range(n):
            out[i] = i
        rng_shuffle(st, out[:n])
        return
    ph = rng_below(st, block)
    starts = np.empty(n // block + 3, dtype=np.int64)
    starts[0] = 0
    nb = 1
    s = ph if ph > 0 else block
    while s < n:
        starts[nb] = s
        nb += 1
        s += block
    starts[nb] = n
    perm_blocks_starts(st, starts[: nb + 1], out)


@njit(cache=True)
def gen_perm_A(st, mode, n, run_starts, grp_starts, use_grp, out):
    """mode 1 = N1 (rachas), 2 = N2 (grupos si g >= 8, si no L = 5), 3 = N3 (L = 5 fase aleatoria)."""
    if mode == 1:
        perm_blocks_starts(st, run_starts, out)
    elif mode == 2 and use_grp == 1:
        perm_blocks_starts(st, grp_starts, out)
    else:
        perm_fixed_block(st, n, 5, out)


@njit(cache=True)
def gen_perm_B(st, mode, m, out):
    """mode 1 = N_B1 (bloques de 3 grupos si m >= 8), 2 = N_B2 (permutación libre de grupos); como P07."""
    blk = 3 if (mode == 1 and m >= 8) else 1
    perm_fixed_block(st, m, blk, out)


# ==============================================================================
# Matrices de puntaje
# ==============================================================================
@njit(cache=True)
def _pair_freqs(ca, ba, cb, bb, n_col, n_base):
    tot = float(ca.shape[0] + cb.shape[0])
    cnt_c = np.zeros(n_col)
    cnt_b = np.zeros(n_base)
    for i in range(ca.shape[0]):
        cnt_c[ca[i]] += 1.0
        cnt_b[ba[i]] += 1.0
    for j in range(cb.shape[0]):
        cnt_c[cb[j]] += 1.0
        cnt_b[bb[j]] += 1.0
    return (cnt_c + 0.5) / (tot + 1.0), (cnt_b + 0.5) / (tot + 1.0)


@njit(cache=True)
def _fill_color_matrix(ca, ba, cb, bb, s_exact, s_base, s_mis_b):
    m = ca.shape[0]
    n = cb.shape[0]
    S = np.empty((m, n))
    for i in range(m):
        ci = ca[i]
        bi = ba[i]
        for j in range(n):
            if ci == cb[j]:
                S[i, j] = s_exact[ci]
            elif bi == bb[j]:
                S[i, j] = s_base[bi]
            else:
                m1 = s_mis_b[bi]
                m2 = s_mis_b[bb[j]]
                S[i, j] = m1 if m1 < m2 else m2
    return S


@njit(cache=True)
def build_S_ex(ca, ba, cb, bb, n_col, n_base):
    """P07 §2.1 literal: log2(0.80/f), max(0, log2(0.10/f_base)), min(-1, log2(0.10/max(1-f_base,1e-3)))."""
    f, fb = _pair_freqs(ca, ba, cb, bb, n_col, n_base)
    s_exact = np.log2(0.80 / f)
    s_base = np.maximum(0.0, np.log2(0.10 / fb))
    s_mis = np.minimum(-1.0, np.log2(0.10 / np.maximum(1.0 - fb, 1e-3)))
    return _fill_color_matrix(ca, ba, cb, bb, s_exact, s_base, s_mis)


@njit(cache=True)
def build_S_tol(ca, ba, cb, bb, n_col, n_base):
    """P07b §2.1: log2(0.70/f), max(0, log2(0.30/f_base)), min(-0.5, log2(0.15/max(1-f_base,1e-3)))."""
    f, fb = _pair_freqs(ca, ba, cb, bb, n_col, n_base)
    s_exact = np.log2(0.70 / f)
    s_base = np.maximum(0.0, np.log2(0.30 / fb))
    s_mis = np.minimum(-0.5, np.log2(0.15 / np.maximum(1.0 - fb, 1e-3)))
    return _fill_color_matrix(ca, ba, cb, bb, s_exact, s_base, s_mis)


@njit(cache=True)
def build_S_groups(ga_sz, ga_sub, gb_sz, gb_sub, max_sz):
    """P07 §2.2 literal."""
    m = ga_sz.shape[0]
    n = gb_sz.shape[0]
    tot = float(m + n)
    cnt = np.zeros(max_sz + 1)
    has_sub_any = 0
    for i in range(m):
        cnt[ga_sz[i]] += 1.0
        if ga_sub[i] > 0:
            has_sub_any = 1
    for j in range(n):
        cnt[gb_sz[j]] += 1.0
        if gb_sub[j] > 0:
            has_sub_any = 1
    f_arr = (cnt + 0.5) / (tot + 1.0)
    s_ex = np.log2(0.80 / f_arr)
    S = np.empty((m, n))
    for i in range(m):
        ka = ga_sz[i]
        sa = 1 if ga_sub[i] > 0 else 0
        for j in range(n):
            kb = gb_sz[j]
            sb = 1 if gb_sub[j] > 0 else 0
            if ka == kb:
                val = s_ex[ka]
                if has_sub_any == 1 and sa == sb:
                    val += 0.5
                S[i, j] = val
            elif abs(ka - kb) == 1 and (ka if ka < kb else kb) >= 3:
                S[i, j] = 0.5 * min(s_ex[ka], s_ex[kb])
            else:
                denom = max(1.0 - f_arr[ka] - f_arr[kb], 1e-3)
                S[i, j] = min(-1.0, math.log2(0.10 / denom))
    return S


# ==============================================================================
# Smith–Waterman bidireccional sobre índices permutados (float64 referencia / float32 fastmath)
# ==============================================================================
def _sw_perm_src(S, idx_a, idx_b, gap):
    m = idx_a.shape[0]
    n = idx_b.shape[0]
    zero = S[0, 0] * 0
    prev = np.zeros(n + 1, dtype=S.dtype)
    cur = np.zeros(n + 1, dtype=S.dtype)
    best = zero
    for rev in range(2):
        for j in range(n + 1):
            prev[j] = zero
        for i in range(m):
            row = S[idx_a[i]]
            cur[0] = zero
            for j in range(n):
                jj = idx_b[n - 1 - j] if rev == 1 else idx_b[j]
                h = prev[j] + row[jj]
                u = prev[j + 1] - gap
                if u > h:
                    h = u
                l = cur[j] - gap
                if l > h:
                    h = l
                if h < zero:
                    h = zero
                cur[j + 1] = h
                if h > best:
                    best = h
            for j in range(n + 1):
                prev[j] = cur[j]
    return best


sw_perm_f64 = njit(cache=True)(_sw_perm_src)
sw_perm_f32 = njit(cache=True, fastmath=True)(_sw_perm_src)


@njit(cache=True)
def sw_traceback(S, gap):
    """(score, rev, out_i, out_j) del mejor alineamiento local bidireccional (P07 literal, float64)."""
    m, n = S.shape
    best_s = -1.0
    best_rev = 0
    best_bi = 0
    best_bj = 0
    TB_best = np.zeros((m + 1, n + 1), dtype=np.int8)
    for rev in range(2):
        H = np.zeros((m + 1, n + 1))
        TB = np.zeros((m + 1, n + 1), dtype=np.int8)
        loc_best = 0.0
        loc_i = 0
        loc_j = 0
        for i in range(m):
            for j in range(n):
                s = S[i, n - 1 - j] if rev == 1 else S[i, j]
                d = H[i, j] + s
                u = H[i, j + 1] - gap
                l = H[i + 1, j] - gap
                h = 0.0
                tb = 0
                if d > h:
                    h = d
                    tb = 1
                if u > h:
                    h = u
                    tb = 2
                if l > h:
                    h = l
                    tb = 3
                H[i + 1, j + 1] = h
                TB[i + 1, j + 1] = tb
                if h > loc_best:
                    loc_best = h
                    loc_i = i + 1
                    loc_j = j + 1
        if loc_best > best_s:
            best_s = loc_best
            best_rev = rev
            best_bi = loc_i
            best_bj = loc_j
            TB_best = TB
    ai = np.empty(m + n, dtype=np.int64)
    aj = np.empty(m + n, dtype=np.int64)
    k = 0
    i, j = best_bi, best_bj
    while i > 0 and j > 0 and TB_best[i, j] != 0:
        tb = TB_best[i, j]
        if tb == 1:
            ai[k] = i - 1
            aj[k] = (n - j) if best_rev == 1 else (j - 1)
            k += 1
            i -= 1
            j -= 1
        elif tb == 2:
            i -= 1
        else:
            j -= 1
    return best_s, best_rev, ai[:k][::-1].copy(), aj[:k][::-1].copy()


# ==============================================================================
# Cohorte A: tramo, filtro relajado (§2.1) y valores
# ==============================================================================
@njit(cache=True)
def stretch_stats(ca, cb, out_i, out_j, n_col):
    """(ok, n_aln, uniq_a, uniq_b, H_a, H_b); filtro §2.1: >= 10, >= 2 colores y H >= 0.8 bits en ambos."""
    k = out_i.shape[0]
    cnt_a = np.zeros(n_col, dtype=np.int64)
    cnt_b = np.zeros(n_col, dtype=np.int64)
    for t in range(k):
        cnt_a[ca[out_i[t]]] += 1
        cnt_b[cb[out_j[t]]] += 1
    ua = 0
    ub = 0
    ha = 0.0
    hb = 0.0
    fk = float(max(k, 1))
    for c in range(n_col):
        if cnt_a[c] > 0:
            ua += 1
            p = cnt_a[c] / fk
            ha -= p * math.log2(p)
        if cnt_b[c] > 0:
            ub += 1
            p = cnt_b[c] / fk
            hb -= p * math.log2(p)
    ok = k >= 10 and ua >= 2 and ub >= 2 and ha >= 0.8 and hb >= 0.8
    return ok, k, ua, ub, ha, hb


def digit_class(v):
    return 0 if v <= 0 else 1 if v < 10 else 2 if v < 100 else 3 if v < 1000 else 4


@njit(cache=True)
def _rank_avg(x):
    n = x.shape[0]
    o = np.argsort(x, kind="mergesort")
    r = np.empty(n)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and x[o[j + 1]] == x[o[i]]:
            j += 1
        for t in range(i, j + 1):
            r[o[t]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return r


@njit(cache=True)
def _spearman(a, b):
    ra = _rank_avg(a)
    rb = _rank_avg(b)
    ra = ra - ra.mean()
    rb = rb - rb.mean()
    den = math.sqrt((ra * ra).sum() * (rb * rb).sum())
    return 0.0 if den == 0.0 else (ra * rb).sum() / den


@njit(cache=True)
def _values_null(a, b, strata_starts, strata_idx, seed, n_perm, rho_obs, cv_obs):
    """Nulos de valores con RNG por contador: E[tasa exacta], p de rho estratificado, p de cv_ratio."""
    n = a.shape[0]
    ex_sum = 0.0
    ge_rho = 0
    le_cv = 0
    bp = b.copy()
    for t in range(n_perm):
        st = rng_init(seed, NULL_VAL_EX, t)
        bperm = b.copy()
        rng_shuffle(st, bperm)
        hits = 0
        for i in range(n):
            if a[i] == bperm[i]:
                hits += 1
        ex_sum += hits / n
        # cv_ratio
        rp = bperm / a
        mu = rp.mean()
        if mu > 0:
            if rp.std() / mu <= cv_obs + 1e-12:
                le_cv += 1
        # rho estratificado (pos_en_grupo x clase_digitos)
        st2 = rng_init(seed, NULL_VAL_RHO, t)
        for s in range(strata_starts.shape[0] - 1):
            lo = strata_starts[s]
            hi = strata_starts[s + 1]
            if hi - lo > 1:
                vals = np.empty(hi - lo)
                for u in range(hi - lo):
                    vals[u] = b[strata_idx[lo + u]]
                rng_shuffle(st2, vals)
                for u in range(hi - lo):
                    bp[strata_idx[lo + u]] = vals[u]
        r = _spearman(a, bp) if bp.std() > 0 else 0.0
        if r >= rho_obs - 1e-12:
            ge_rho += 1
    return ex_sum / n_perm, (ge_rho + 1.0) / (n_perm + 1.0), (le_cv + 1.0) / (n_perm + 1.0)


def evaluate_values(va, vb, pos_b, seed, n_perm=N_VAL):
    """n_anudados, tasa_exacta_val, exceso, rho_val + p estratificado (pos_en_grupo x clase_digitos), cv_ratio."""
    mask = (va > 0) & (vb > 0)
    n_kn = int(mask.sum())
    out = dict(n_anudados=n_kn, tasa_exacta_val=np.nan, E_nulo_exacta=np.nan, exceso_exacto=np.nan,
               rho_val=np.nan, p_rho_estrat=np.nan, cv_ratio=np.nan, p_cv_ratio=np.nan)
    if n_kn < 8:
        return out
    a = va[mask].astype(np.float64)
    b = vb[mask].astype(np.float64)
    pb = pos_b[mask]
    tasa = float(np.mean(a == b))
    rho = float(_spearman(a, b)) if (a.std() > 0 and b.std() > 0) else 0.0
    ratios = b / a
    cv = float(ratios.std() / ratios.mean())
    keys = [(min(int(pb[i]), 4), digit_class(int(b[i]))) for i in range(n_kn)]
    if all(c <= 1 for c in Counter(keys).values()):
        keys = [digit_class(int(b[i])) for i in range(n_kn)]
    groups = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    order = sorted(groups)
    idx = np.array([i for k in order for i in groups[k]], dtype=np.int64)
    starts = np.cumsum([0] + [len(groups[k]) for k in order]).astype(np.int64)
    e_ex, p_rho, p_cv = _values_null(a, b, starts, idx, np.uint64(seed), n_perm, rho, cv)
    if not (a.std() > 0 and b.std() > 0):
        p_rho = 1.0
    out.update(tasa_exacta_val=tasa, E_nulo_exacta=float(e_ex), exceso_exacto=tasa - float(e_ex),
               rho_val=rho, p_rho_estrat=float(p_rho), cv_ratio=cv, p_cv_ratio=float(p_cv))
    return out


# ==============================================================================
# Cohorte A: réplicas T_A (max-T de variantes y orientaciones) en prange
# ==============================================================================
@njit(cache=True)
def _T_A_rep(Sex, Stol, idx_a, idx_b, g_ex, g_tol, mu_ex, sd_ex, mu_tol, sd_tol, f32):
    if f32:
        se = sw_perm_f32(Sex, idx_a, idx_b, g_ex)
        stl = sw_perm_f32(Stol, idx_a, idx_b, g_tol)
    else:
        se = sw_perm_f64(Sex, idx_a, idx_b, g_ex)
        stl = sw_perm_f64(Stol, idx_a, idx_b, g_tol)
    ze = (float(se) - mu_ex) / sd_ex
    zt = (float(stl) - mu_tol) / sd_tol
    return ze if ze > zt else zt, float(se), float(stl)


@njit(parallel=True, cache=True)
def reps_A(Sex, Stol, g_ex, g_tol, mode, ra, rb, ga, gb, uga, ugb, seed, null_id, rep0, nrep,
           mu_ex, sd_ex, mu_tol, sd_tol, f32):
    """Réplicas rep0..rep0+nrep-1 del nulo `mode`; devuelve (T, S_ex, S_tol) por réplica."""
    n_a = Sex.shape[0]
    n_b = Sex.shape[1]
    T = np.empty(nrep)
    SE = np.empty(nrep)
    ST = np.empty(nrep)
    for r in prange(nrep):
        st = rng_init(seed, null_id, rep0 + r)
        idx_a = np.empty(n_a, dtype=np.int64)
        idx_b = np.empty(n_b, dtype=np.int64)
        gen_perm_A(st, mode, n_a, ra, ga, uga, idx_a)
        gen_perm_A(st, mode, n_b, rb, gb, ugb, idx_b)
        T[r], SE[r], ST[r] = _T_A_rep(Sex, Stol, idx_a, idx_b, g_ex, g_tol, mu_ex, sd_ex, mu_tol, sd_tol, f32)
    return T, SE, ST


@njit(cache=True)
def _next_perm(a):
    """Siguiente permutación lexicográfica in situ (distintas para multiconjuntos); False al final."""
    n = a.shape[0]
    i = n - 2
    while i >= 0 and a[i] >= a[i + 1]:
        i -= 1
    if i < 0:
        return False
    j = n - 1
    while a[j] <= a[i]:
        j -= 1
    a[i], a[j] = a[j], a[i]
    a[i + 1:] = a[i + 1:][::-1].copy()
    return True


@njit(cache=True)
def enumerate_block_perms(types, block_of_type_start, block_of_type, grp_starts, n):
    """Todas las permutaciones distintas de bloques (bloques idénticos son intercambiables) -> matriz D x n."""
    lab = np.sort(types.copy())
    D = 1
    tmp = lab.copy()
    while _next_perm(tmp):
        D += 1
    out = np.empty((D, n), dtype=np.int64)
    nt = block_of_type_start.shape[0] - 1
    used = np.zeros(nt, dtype=np.int64)
    for d in range(D):
        used[:] = 0
        pos = 0
        for t in range(lab.shape[0]):
            ty = lab[t]
            b = block_of_type[block_of_type_start[ty] + used[ty]]
            used[ty] += 1
            for u in range(grp_starts[b], grp_starts[b + 1]):
                out[d, pos] = u
                pos += 1
        _next_perm(lab)
    return out


def block_types(ca, grp_starts):
    """Etiquetas de tipo de bloque (contenido idéntico -> mismo tipo) para la enumeración exacta de N2."""
    tup = [tuple(ca[grp_starts[t]:grp_starts[t + 1]].tolist()) for t in range(len(grp_starts) - 1)]
    uniq = {t: i for i, t in enumerate(sorted(set(tup)))}
    types = np.array([uniq[t] for t in tup], dtype=np.int64)
    by = [[b for b, ty in enumerate(types) if ty == k] for k in range(len(uniq))]
    starts = np.cumsum([0] + [len(x) for x in by]).astype(np.int64)
    flat = np.array([b for x in by for b in x], dtype=np.int64)
    return types, starts, flat


@njit(parallel=True, cache=True)
def exact_N2_A(Sex, Stol, g_ex, g_tol, PA, PB, T_obs, mu_ex, sd_ex, mu_tol, sd_tol, f32):
    """p exacto de N2: fracción de las D_a x D_b permutaciones distintas con T >= T_obs (incluye la identidad)."""
    Da = PA.shape[0]
    Db = PB.shape[0]
    hits = np.zeros(Da * Db, dtype=np.int8)
    for k in prange(Da * Db):
        t, _, _ = _T_A_rep(Sex, Stol, PA[k // Db], PB[k % Db], g_ex, g_tol, mu_ex, sd_ex, mu_tol, sd_tol, f32)
        if t >= T_obs - 1e-4:
            hits[k] = 1
    return hits.sum() / (Da * Db)


def std_params_A(Sex32, Stol32, qa, qb, seed_std, n_std=N_STD):
    """(mu_ex, sd_ex, mu_tol, sd_tol) con n_std réplicas de N3 (tarea F2A|std)."""
    _, se, stl = reps_A(Sex32, Stol32, np.float32(GAP_EX), np.float32(GAP_TOL), 3,
                        qa["run_starts"], qb["run_starts"], qa["grp_starts"], qb["grp_starts"],
                        qa["use_grp"], qb["use_grp"], np.uint64(seed_std), NULL_N3, 0, n_std,
                        0.0, 1.0, 0.0, 1.0, True)
    sd_e = float(se.std(ddof=1)) or 1e-6
    sd_t = float(stl.std(ddof=1)) or 1e-6
    return float(se.mean()), max(sd_e, 1e-6), float(stl.mean()), max(sd_t, 1e-6)


# ==============================================================================
# Cohorte B: réplicas T_B y NMI
# ==============================================================================
@njit(parallel=True, cache=True)
def reps_B(S, gap, mode, seed, null_id, rep0, nrep, mu, sd):
    m = S.shape[0]
    n = S.shape[1]
    T = np.empty(nrep)
    for r in prange(nrep):
        st = rng_init(seed, null_id, rep0 + r)
        ia = np.empty(m, dtype=np.int64)
        ib = np.empty(n, dtype=np.int64)
        gen_perm_B(st, mode, m, ia)
        gen_perm_B(st, mode, n, ib)
        T[r] = (float(sw_perm_f32(S, ia, ib, gap)) - mu) / sd
    return T


def std_params_B(S32, seed_std, n_std=N_STD):
    """(mu, sd) de S_B con n_std réplicas de N_B1 (tarea F2B|std; N_B1 es el análogo por bloques de N3)."""
    s = reps_B(S32, np.float32(GAP_EX), 1, np.uint64(seed_std), NULL_B1, 0, n_std, 0.0, 1.0)
    return float(s.mean()), max(float(s.std(ddof=1)), 1e-6)


@njit(cache=True)
def nmi_int(x, y, n_sym):
    """NMI = 2 I / (H_x + H_y) sobre pares con ambos códigos >= 0."""
    cxy = np.zeros((n_sym, n_sym))
    cx = np.zeros(n_sym)
    cy = np.zeros(n_sym)
    n = 0
    for i in range(x.shape[0]):
        if x[i] >= 0 and y[i] >= 0:
            cxy[x[i], y[i]] += 1
            cx[x[i]] += 1
            cy[y[i]] += 1
            n += 1
    if n < 2:
        return 0.0, n
    hx = 0.0
    hy = 0.0
    for k in range(n_sym):
        if cx[k] > 0:
            hx -= cx[k] / n * math.log2(cx[k] / n)
        if cy[k] > 0:
            hy -= cy[k] / n * math.log2(cy[k] / n)
    if hx <= 1e-12 or hy <= 1e-12:
        return 0.0, n
    mi = 0.0
    for a in range(n_sym):
        for b in range(n_sym):
            v = cxy[a, b]
            if v > 0:
                mi += v / n * math.log2(v * n / (cx[a] * cy[b]))
    return 2.0 * mi / (hx + hy), n


@njit(parallel=True, cache=True)
def _nmi_null(xa, yb_blocks, yb_starts, n_sym, nmi_obs, seed, n_perm):
    nb = yb_starts.shape[0] - 1
    L = xa.shape[0]
    hits = np.zeros(n_perm, dtype=np.int8)
    for r in prange(n_perm):
        st = rng_init(seed, NULL_NMI, r)
        order = np.arange(nb)
        rng_shuffle(st, order)
        y = np.full(L, -1, dtype=np.int64)
        pos = 0
        for t in range(nb):
            b = order[t]
            for u in range(yb_starts[b], yb_starts[b + 1]):
                if pos < L:
                    y[pos] = yb_blocks[u]
                pos += 1
        v, nv = nmi_int(xa, y, n_sym)
        if nv >= 8 and v >= nmi_obs - 1e-12:
            hits[r] = 1
    return hits.sum()


def nmi_B(qa, qb, oi, oj, rev, n_base, seed, n_perm=N_NMI):
    """NMI de color_base en cuerdas de grupos alineados (por posición en el grupo) + p por bloques de grupo."""
    xa, yb, blocks = [], [], []
    for t in range(len(oi)):
        ba = qa["grp_base"][oi[t]]
        bb = qb["grp_base"][oj[t]]
        if rev == 1:
            bb = bb[::-1]
        L = min(len(ba), len(bb))
        xa.extend(ba[:L])
        yb.extend(bb[:L])
        blocks.append(np.asarray(bb[:L], dtype=np.int64))
    xa = np.asarray(xa, dtype=np.int64)
    yb = np.asarray(yb, dtype=np.int64)
    nmi, nv = nmi_int(xa, yb, n_base)
    if nv < 8:
        return np.nan, 1.0
    yb_starts = np.cumsum([0] + [len(b) for b in blocks]).astype(np.int64)
    ge = _nmi_null(xa, np.concatenate(blocks), yb_starts, n_base, nmi, np.uint64(seed), n_perm)
    return float(nmi), (ge + 1.0) / (n_perm + 1.0)


def group_filter_B(qa, qb, oi, oj):
    """P07 §2.2: >= 5 grupos alineados y >= 2 tamaños distintos en ambos."""
    if len(oi) < 5:
        return False
    return len(set(qa["sz"][oi].tolist())) >= 2 and len(set(qb["sz"][oj].tolist())) >= 2


# ==============================================================================
# Besag–Clifford orientado a la decisión (§5.3, B12) con poda A5
# ==============================================================================
def cp_interval(k, n, conf=CP_CONF):
    a = 1.0 - conf
    lo = 0.0 if k == 0 else float(stats.beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def besag_clifford_decision(rep_fn, nulls, T_obs, thr_rank1, thr_bh_fn=None,
                            b0=B0, b1=B1, h=BC_H, L=BC_L, tol=1e-4):
    """
    rep_fn(null_id, rep0, nrep) -> array de T de réplicas (contador: rep_idx absoluto, determinista).
    nulls: lista de null_id; p_par = max_null p (unión-intersección).
    thr_rank1: umbral de rango 1 del nivel; thr_bh_fn(): umbral BH vigente (por defecto = thr_rank1).
    Devuelve dict con p por nulo, cotas (A5), réplicas, excedencias, estado y p_par.
    """
    if thr_bh_fn is None:
        thr_bh_fn = lambda: thr_rank1  # noqa: E731
    st = {nid: dict(n=0, ge=0, done=False, estado="", cota=False) for nid in nulls}

    def run(nid, nrep):
        T = rep_fn(nid, st[nid]["n"], nrep)
        hits = T >= T_obs - tol
        return T, hits

    # Etapa B0 (todos los nulos)
    for nid in nulls:
        _, hits = run(nid, b0)
        st[nid]["n"] = b0
        st[nid]["ge"] = int(hits.sum())
    pv = {nid: (st[nid]["ge"] + 1.0) / (b0 + 1.0) for nid in nulls}
    if max(pv.values()) > 0.06:
        return _bc_out(st, pv, nulls, "B0")
    # Etapa B1
    for nid in nulls:
        _, hits = run(nid, b1 - b0)
        st[nid]["n"] = b1
        st[nid]["ge"] += int(hits.sum())
    pv = {nid: (st[nid]["ge"] + 1.0) / (b1 + 1.0) for nid in nulls}
    if max(pv.values()) > 0.005:
        return _bc_out(st, pv, nulls, "B1")
    # Etapa secuencial: primero el nulo con mayor p (limitante); poda A5 si queda no rechazable.
    order = sorted(nulls, key=lambda x: -pv[x])
    chunk = 4096
    for nid in order:
        s = st[nid]
        while not s["done"]:
            cur = min(chunk, L - s["n"])
            if cur <= 0:
                s["done"] = True
                s["estado"] = "TECHO"
                break
            _, hits = run(nid, cur)
            if s["ge"] + int(hits.sum()) >= h:
                need = h - s["ge"]
                first = int(np.flatnonzero(hits)[need - 1]) + 1
                s["n"] += first
                s["ge"] = h
                s["done"] = True
                s["estado"] = "H"
                break
            s["ge"] += int(hits.sum())
            s["n"] += cur
            lo, hi = cp_interval(s["ge"], s["n"])
            if lo > thr_bh_fn():
                s["done"] = True
                s["estado"] = "NO_RECHAZABLE"
            elif hi < thr_rank1:
                s["done"] = True
                s["estado"] = "RECHAZABLE"
            chunk = min(chunk * 2, 1 << 18)
        pv[nid] = _p_seq(s, L)
        if s["estado"] in ("H", "NO_RECHAZABLE"):
            # A5: el p del par ya está fijado por este nulo; los demás se reportan como cotas <=.
            for o in nulls:
                if o != nid and not st[o]["done"]:
                    st[o]["cota"] = True
            if all(pv[nid] >= pv[o] for o in nulls if st[o]["cota"]):
                break
    return _bc_out(st, pv, nulls, "SEQ")


def _p_seq(s, L):
    if s["estado"] == "H":
        return s["ge"] / s["n"]
    if s["estado"] == "TECHO":
        return (s["ge"] + 1.0) / (L + 1.0)
    return (s["ge"] + 1.0) / (s["n"] + 1.0)


def _bc_out(st, pv, nulls, etapa):
    return dict(
        etapa=etapa, p_par=float(max(pv.values())),
        p={nid: float(pv[nid]) for nid in nulls},
        cota={nid: bool(st[nid]["cota"]) for nid in nulls},
        n_rep={nid: int(st[nid]["n"]) for nid in nulls},
        ge={nid: int(st[nid]["ge"]) for nid in nulls},
        estado={nid: st[nid]["estado"] for nid in nulls},
    )


# ==============================================================================
# Carga del corpus
# ==============================================================================
def distinct_block_perms(blocks):
    """Idéntico a P07/E0: permutaciones distintas de bloques (tope 1e12)."""
    n = len(blocks)
    if n <= 1:
        return 1
    counts = Counter(blocks)
    if n > 20:
        if len(counts) == 1:
            return 1
        log_val = math.lgamma(n + 1) - sum(math.lgamma(c + 1) for c in counts.values())
        if log_val > math.log(1e12):
            return D_CAP
        return min(D_CAP, int(round(math.exp(log_val))))
    num = math.factorial(n)
    den = 1
    for c in counts.values():
        den *= math.factorial(c)
    return min(D_CAP, num // den)


def _clean(s):
    return s.where(s.notna() & (s.astype(str).str.strip() != "") & (s.astype(str).str.lower() != "nan"))


def load_corpus_p07b():
    """
    Devuelve dict(A={kh_id: {...}}, B={kh_id: {...}}, col2id, base2id, n_col, n_base, max_sz).
    A: ca (color), ba (color_base), grupo (IDs contiguos), va (valor), pos_in_g, run_starts (N1),
       grp_starts (N2), use_grp (g >= 8), n_grp, D_quipu (E0; 1e12 si g <= 7), color_str.
    B: sz, sub (tuplas por grupo), grp_base (color_base por cuerda de cada grupo, -1 si nulo), grp_val.
    """
    mc = pd.read_csv(MAESTRO / "maestro_cuerdas.csv", low_memory=False,
                     usecols=["kh_id", "orden", "cuerda", "tipo", "nivel", "grupo", "valor", "color", "color_base"])
    p0 = mc[(mc["nivel"] == 0) & (mc["tipo"] == "p")].copy()
    p0["col_clean"] = _clean(p0["color"])
    p0["base_clean"] = _clean(p0["color_base"])
    p0["valor_i"] = p0["valor"].fillna(0).round().astype(np.int64)
    col2id = {c: i for i, c in enumerate(sorted(p0["col_clean"].dropna().unique()))}
    base2id = {b: i for i, b in enumerate(sorted(p0["base_clean"].dropna().unique()))}

    corpus_A = {}
    for kh, d in p0.sort_values(["kh_id", "orden"]).groupby("kh_id", sort=False):
        d = d[d["col_clean"].notna()]
        if len(d) == 0:
            continue
        cols = d["col_clean"].astype(str).tolist()
        ca = np.array([col2id[c] for c in cols], dtype=np.int64)
        ba = np.array([base2id[b] if pd.notna(b) else 0 for b in d["base_clean"].values], dtype=np.int64)
        gvals = d["grupo"].fillna(-999999).tolist()
        gs = [0] + [i for i in range(1, len(ca)) if gvals[i] != gvals[i - 1]] + [len(ca)]
        n_grp = len(gs) - 1
        gid = np.zeros(len(ca), dtype=np.int64)
        pos = np.zeros(len(ca), dtype=np.int64)
        for t in range(n_grp):
            gid[gs[t]:gs[t + 1]] = t
            pos[gs[t]:gs[t + 1]] = np.arange(gs[t + 1] - gs[t])
        rs = [0] + [i for i in range(1, len(ca)) if ca[i] != ca[i - 1]] + [len(ca)]
        use = 1 if n_grp >= 8 else 0
        D = distinct_block_perms([tuple(cols[gs[t]:gs[t + 1]]) for t in range(n_grp)]) if use else D_CAP
        corpus_A[kh] = dict(
            ca=ca, ba=ba, grupo=gid, va=d["valor_i"].values.astype(np.int64), pos_in_g=pos,
            run_starts=np.array(rs, dtype=np.int64), grp_starts=np.array(gs, dtype=np.int64),
            use_grp=use, n_grp=n_grp, D_quipu=D, n_colores=len(set(cols)),
        )

    s1 = mc[mc["nivel"] >= 1].copy()
    p_grp = p0.set_index(["kh_id", "cuerda"])["grupo"].to_dict()
    s1["p_root"] = s1["cuerda"].astype(str).str.split("s").str[0]
    s1["grp_p"] = [p_grp.get((k, r), np.nan) for k, r in zip(s1["kh_id"], s1["p_root"])]
    sub_counts = s1[s1["grp_p"].notna()].groupby(["kh_id", "grp_p"]).size().to_dict()
    corpus_B = {}
    for kh, d in p0[p0["grupo"].notna()].sort_values(["kh_id", "orden"]).groupby("kh_id", sort=False):
        g_order = list(dict.fromkeys(d["grupo"].tolist()))
        sz, sub, gb, gv = [], [], [], []
        for g in g_order:
            dg = d[d["grupo"] == g]
            sz.append(len(dg))
            sub.append(int(sub_counts.get((kh, g), 0)))
            gb.append([base2id[b] if pd.notna(b) else -1 for b in dg["base_clean"].values])
            gv.append(dg["valor_i"].values.astype(np.int64))
        corpus_B[kh] = dict(sz=np.array(sz, dtype=np.int64), sub=np.array(sub, dtype=np.int64),
                            grp_base=gb, grp_val=gv)
    max_sz = max(int(v["sz"].max()) for v in corpus_B.values())
    return dict(A=corpus_A, B=corpus_B, col2id=col2id, base2id=base2id,
                n_col=len(col2id), n_base=len(base2id), max_sz=max_sz)


# ==============================================================================
# API de alto nivel por par
# ==============================================================================
def prepare_pair_A(corp, a, b):
    qa, qb = corp["A"][a], corp["A"][b]
    Sex = build_S_ex(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    Stol = build_S_tol(qa["ca"], qa["ba"], qb["ca"], qb["ba"], corp["n_col"], corp["n_base"])
    return qa, qb, Sex, Stol


def observe_A(corp, a, b, n_std=N_STD):
    """Puntajes observados, tramo (de la variante con mayor z), estandarización y T_A del par."""
    qa, qb, Sex, Stol = prepare_pair_A(corp, a, b)
    Sex32 = np.ascontiguousarray(Sex, dtype=np.float32)
    Stol32 = np.ascontiguousarray(Stol, dtype=np.float32)
    mu_e, sd_e, mu_t, sd_t = std_params_A(Sex32, Stol32, qa, qb, pair_seed("F2A|std", a, b), n_std)
    s_ex, rev_e, oi_e, oj_e = sw_traceback(Sex, GAP_EX)
    s_tol, rev_t, oi_t, oj_t = sw_traceback(Stol, GAP_TOL)
    z_ex = (s_ex - mu_e) / sd_e
    z_tol = (s_tol - mu_t) / sd_t
    var, rev, oi, oj = ("ex", rev_e, oi_e, oj_e) if z_ex >= z_tol else ("tol", rev_t, oi_t, oj_t)
    ok, n_aln, ua, ub, ha, hb = stretch_stats(qa["ca"], qb["ca"], oi, oj, corp["n_col"])
    return dict(qa=qa, qb=qb, Sex32=Sex32, Stol32=Stol32, mu=(mu_e, sd_e, mu_t, sd_t),
                S_ex=s_ex, S_tol=s_tol, z_ex=z_ex, z_tol=z_tol, T_A=max(z_ex, z_tol), variante=var,
                rev=rev, oi=oi, oj=oj, filtro_ok=bool(ok), n_aln=int(n_aln), uniq_col=(int(ua), int(ub)),
                H=(float(ha), float(hb)))


def rep_fn_A(obs, seed):
    qa, qb = obs["qa"], obs["qb"]
    mu_e, sd_e, mu_t, sd_t = obs["mu"]

    def f(null_id, rep0, nrep):
        T, _, _ = reps_A(obs["Sex32"], obs["Stol32"], np.float32(GAP_EX), np.float32(GAP_TOL), null_id,
                         qa["run_starts"], qb["run_starts"], qa["grp_starts"], qb["grp_starts"],
                         qa["use_grp"], qb["use_grp"], np.uint64(seed), null_id, rep0, nrep,
                         mu_e, sd_e, mu_t, sd_t, True)
        return T
    return f


def exact_p_N2_A(obs):
    """p_N2 exacto si ambos quipus usan grupos y D_a·D_b <= 1e5; si no, None (se usa Monte Carlo)."""
    qa, qb = obs["qa"], obs["qb"]
    if not (qa["use_grp"] and qb["use_grp"]) or qa["D_quipu"] * qb["D_quipu"] > D_EXACTO_MAX:
        return None
    mats = []
    for q in (qa, qb):
        ty, st, fl = block_types(q["ca"], q["grp_starts"])
        mats.append(enumerate_block_perms(ty, st, fl, q["grp_starts"], len(q["ca"])))
    mu_e, sd_e, mu_t, sd_t = obs["mu"]
    return float(exact_N2_A(obs["Sex32"], obs["Stol32"], np.float32(GAP_EX), np.float32(GAP_TOL),
                            mats[0], mats[1], obs["T_A"], mu_e, sd_e, mu_t, sd_t, True))


# ==============================================================================
# Autopruebas y micro-benchmark §9.1
# ==============================================================================
def _log(lines, msg):
    print(msg, flush=True)
    lines.append(msg)


def _a4_test(corp, pairs, lines, n_rep=200):
    max_d = 0.0
    for a, b in pairs:
        qa, qb, Sex, Stol = prepare_pair_A(corp, a, b)
        args = (qa["run_starts"], qb["run_starts"], qa["grp_starts"], qb["grp_starts"], qa["use_grp"], qb["use_grp"])
        seed = np.uint64(pair_seed("A4", a, b))
        for mode in (1, 2, 3):
            _, e64, t64 = reps_A(Sex, Stol, GAP_EX, GAP_TOL, mode, *args, seed, mode, 0, n_rep,
                                 0.0, 1.0, 0.0, 1.0, False)
            _, e32, t32 = reps_A(np.ascontiguousarray(Sex, np.float32), np.ascontiguousarray(Stol, np.float32),
                                 np.float32(GAP_EX), np.float32(GAP_TOL), mode, *args, seed, mode, 0, n_rep,
                                 0.0, 1.0, 0.0, 1.0, True)
            max_d = max(max_d, float(np.abs(e64 - e32).max()), float(np.abs(t64 - t32).max()))
        o64 = sw_perm_f64(Sex, np.arange(Sex.shape[0]), np.arange(Sex.shape[1]), GAP_EX)
        tb, _, _, _ = sw_traceback(Sex, GAP_EX)
        max_d = max(max_d, abs(o64 - tb))
    ok = max_d < 1e-4
    _log(lines, f"[A4] {len(pairs)} pares reales x 3 nulos x {n_rep} réplicas x 2 variantes: "
                f"max|f32-f64| = {max_d:.3e} -> {'OK' if ok else 'FALLA'} (umbral 1e-4); int16 no habilitado")
    return ok, max_d


def _det_test(corp, pairs, lines):
    ok = True
    for a, b in pairs[:3]:
        qa, qb, Sex, Stol = prepare_pair_A(corp, a, b)
        S32 = np.ascontiguousarray(Sex, np.float32)
        T32 = np.ascontiguousarray(Stol, np.float32)
        args = (qa["run_starts"], qb["run_starts"], qa["grp_starts"], qb["grp_starts"], qa["use_grp"], qb["use_grp"])
        seed = np.uint64(pair_seed("DET", a, b))
        for mode in (1, 2, 3):
            r1 = reps_A(S32, T32, np.float32(GAP_EX), np.float32(GAP_TOL), mode, *args, seed, mode, 0, 3000,
                        1.0, 2.0, 0.5, 1.5, True)[0]
            r2 = reps_A(S32, T32, np.float32(GAP_EX), np.float32(GAP_TOL), mode, *args, seed, mode, 0, 3000,
                        1.0, 2.0, 0.5, 1.5, True)[0]
            # además: dos tandas (0..1499, 1500..2999) deben reproducir la tanda única (contador absoluto)
            r3 = np.concatenate([
                reps_A(S32, T32, np.float32(GAP_EX), np.float32(GAP_TOL), mode, *args, seed, mode, 0, 1500,
                       1.0, 2.0, 0.5, 1.5, True)[0],
                reps_A(S32, T32, np.float32(GAP_EX), np.float32(GAP_TOL), mode, *args, seed, mode, 1500, 1500,
                       1.0, 2.0, 0.5, 1.5, True)[0]])
            ok &= r1.tobytes() == r2.tobytes() == r3.tobytes()
    _log(lines, f"[DET] prange 2 corridas + partición en tandas, 3 pares x 3 nulos x 3000 réplicas: "
                f"{'bit a bit idénticas' if ok else 'DIFIEREN'} ({get_num_threads()} hilos)")
    return ok


@njit(parallel=True, cache=True)
def _bench_kernel(S_list_flat, S_off, S_m, S_n, task_pair, gap):
    K = task_pair.shape[0]
    out = np.empty(K, dtype=np.float32)
    for k in prange(K):
        p = task_pair[k]
        m = S_m[p]
        n = S_n[p]
        S = S_list_flat[S_off[p]:S_off[p] + m * n].reshape((m, n))
        st = rng_init(np.uint64(20261203), NULL_N3, k)
        ia = np.empty(m, dtype=np.int64)
        ib = np.empty(n, dtype=np.int64)
        perm_fixed_block(st, m, 5, ia)
        perm_fixed_block(st, n, 5, ib)
        out[k] = sw_perm_f32(S, ia, ib, gap)
    return out


def main():
    TRAZAS.mkdir(exist_ok=True)
    lines = []
    t0 = time.time()
    _log(lines, f"=== _motor_P07b.py autopruebas + micro-benchmark §9.1 ({time.strftime('%Y-%m-%dT%H:%M:%S')}) ===")
    _log(lines, f"Python {platform.python_version()} | numpy {np.__version__} | pandas {pd.__version__} | "
                f"numba {__import__('numba').__version__} | hilos {get_num_threads()}")
    rep = verify_hashes_p07b()
    _log(lines, f"[HASH] {len(rep)} SHA-256 (§0.2 + preregistro + E0) coinciden")

    corp = load_corpus_p07b()
    pares = pd.read_csv(DIR / "pares_P07b.csv")
    den = json.loads((DIR / "denominadores_P07b.json").read_text(encoding="utf-8"))
    pA = pares[pares["cohorte"] == "A"]
    pB = pares[pares["cohorte"] == "B"]
    elA = {k for k, q in corp["A"].items() if len(q["ca"]) >= 10 and q["n_colores"] >= 2}
    elB = {k for k, q in corp["B"].items() if len(q["sz"]) >= 5 and len(set(q["sz"].tolist())) >= 2}
    assert set(pA["kh_A"]) | set(pA["kh_B"]) <= elA and set(pB["kh_A"]) | set(pB["kh_B"]) <= elB
    assert len(elB) == den["n_elig_B"], (len(elB), den["n_elig_B"])
    dq = [min(corp["A"][a]["D_quipu"] * corp["A"][b]["D_quipu"], D_CAP) for a, b in zip(pA["kh_A"], pA["kh_B"])]
    d_ok = bool(np.array_equal(np.array(dq, dtype=np.int64), pA["D_quipu"].values.astype(np.int64)))
    _log(lines, f"[CARGA] A: {len(corp['A'])} quipus con color ({len(elA & set(corp['A']))} con >=10 y >=2 colores); "
                f"B elegibles: {len(elB)} (= n_elig_B {den['n_elig_B']}); m_A = {len(pA)}, m_B = {len(pB)}; "
                f"D_quipu reproduce E0: {d_ok}")
    assert d_ok

    # Pares de prueba reales (intra-archivo A, deterministas)
    test_pairs = list(pA.sort_values(["kh_A", "kh_B"]).iloc[:: max(1, len(pA) // 10)][["kh_A", "kh_B"]]
                      .itertuples(index=False, name=None))[:10]
    a4_ok, a4_d = _a4_test(corp, test_pairs, lines)
    det_ok = _det_test(corp, test_pairs, lines)

    # Prueba funcional breve de cada pieza (sin decisiones; solo que corre)
    a, b = test_pairs[0]
    obs = observe_A(corp, a, b, n_std=200)
    bc = besag_clifford_decision(rep_fn_A(obs, pair_seed("F2A|test", a, b)), [NULL_N1, NULL_N2, NULL_N3],
                                 obs["T_A"], thr_rank1=2.019e-5)
    pn2 = exact_p_N2_A(obs)
    vals = evaluate_values(obs["qa"]["va"][obs["oi"]], obs["qb"]["va"][obs["oj"]],
                           obs["qb"]["pos_in_g"][obs["oj"]], pair_seed("F2A|val", a, b))
    _log(lines, f"[FUNC-A] {a}~{b}: T_A={obs['T_A']:.3f} ({obs['variante']}), n_aln={obs['n_aln']}, "
                f"filtro={obs['filtro_ok']}, BC etapa={bc['etapa']} p_par={bc['p_par']:.4g}, "
                f"p_N2_exacto={pn2}, n_anudados={vals['n_anudados']}")
    rb = pB.sort_values(["kh_A", "kh_B"]).iloc[0]
    qa, qb = corp["B"][rb["kh_A"]], corp["B"][rb["kh_B"]]
    SB = build_S_groups(qa["sz"], qa["sub"], qb["sz"], qb["sub"], corp["max_sz"])
    sB, revB, oiB, ojB = sw_traceback(SB, GAP_EX)
    SB32 = np.ascontiguousarray(SB, np.float32)
    muB, sdB = std_params_B(SB32, pair_seed("F2B|std", rb["kh_A"], rb["kh_B"]), 200)
    nmi, pnmi = nmi_B(qa, qb, oiB, ojB, revB, corp["n_base"], pair_seed("F2B|nmi", rb["kh_A"], rb["kh_B"]))
    _log(lines, f"[FUNC-B] {rb['kh_A']}~{rb['kh_B']}: S_B={sB:.3f}, T_B={(sB - muB) / sdB:.3f}, "
                f"filtro={group_filter_B(qa, qb, oiB, ojB)}, NMI={nmi}, p_NMI={pnmi:.4g}")

    # ---------------------------------------------------------------- micro-benchmark §9.1
    rng = np.random.default_rng(SEED)
    sel = pA.iloc[rng.choice(len(pA), size=min(200, len(pA)), replace=False)]
    mats, ms, ns = [], [], []
    for x, y in zip(sel["kh_A"], sel["kh_B"]):
        _, _, Sex, _ = prepare_pair_A(corp, x, y)
        mats.append(np.ascontiguousarray(Sex, np.float32).ravel())
        ms.append(Sex.shape[0])
        ns.append(Sex.shape[1])
    flat = np.concatenate(mats)
    offs = np.cumsum([0] + [len(m) for m in mats[:-1]]).astype(np.int64)
    ms = np.array(ms, dtype=np.int64)
    ns = np.array(ns, dtype=np.int64)
    N_BENCH = 100_000
    task = np.arange(N_BENCH, dtype=np.int64) % len(ms)
    _bench_kernel(flat, offs, ms, ns, task[:len(ms)], np.float32(GAP_EX))  # calentamiento / compilación
    tb0 = time.perf_counter()
    _bench_kernel(flat, offs, ms, ns, task, np.float32(GAP_EX))
    t_bench = time.perf_counter() - tb0
    cells = float((2 * ms[task] * ns[task]).sum())
    rate = cells / t_bench

    def mean_cells_A(df):
        return float(np.mean([2 * len(corp["A"][x]["ca"]) * len(corp["A"][y]["ca"]) for x, y in zip(df.kh_A, df.kh_B)]))
    c_A = mean_cells_A(pA)
    c_B = float(np.mean([2 * len(corp["B"][x]["sz"]) * len(corp["B"][y]["sz"]) for x, y in zip(pB.kh_A, pB.kh_B)]))
    # Pares inter-archivo (F1): mismas cohortes, longitud media de toda la cohorte
    lenA = np.array([len(corp["A"][k]["ca"]) for k in elA])
    lenB = np.array([len(corp["B"][k]["sz"]) for k in elB])
    c_A_all = 2 * float(lenA.mean()) ** 2
    c_B_all = 2 * float(lenB.mean()) ** 2
    m_A, m_B = len(pA), len(pB)
    mA_all = m_A + den.get("inter_A", 44121)
    mB_all = m_B + den.get("inter_B", 64923)

    def proyeccion(n_b7, n_std):
        """Celdas SW de E1 + E2 (modelo declarado; cada alineamiento = 2 orientaciones)."""
        comp = {}
        # F1 (§4): 400 réplicas compartidas; A con 2 variantes
        comp["F1"] = mA_all * 400 * 2 * c_A_all + mB_all * 400 * c_B_all
        # F2: estandarización + B0 (3 nulos A x 2 variantes; 2 nulos B) + B1 (supuesto 5 %) + secuencial
        # (supuesto: 2 % de pares A y B alcanzan la fase secuencial; bajo H0 con h = 10 paran en ~10/p ≈ 4e3 réplicas)
        comp["F2"] = (m_A * (2 * n_std + 2 * 3 * (B0 + 0.05 * B1 + 0.02 * 4000)) * c_A
                      + m_B * (n_std + 2 * (B0 + 0.05 * B1 + 0.02 * 4000)) * c_B)
        # B6b banco: pares distintos <= 40 x 4128 + 100 x 350; mismo coste por par que F2
        n_bank_A = 40 * m_A + 100 * 233
        n_bank_B = 40 * m_B + 100 * 117
        comp["B6b"] = (n_bank_A * (2 * n_std + 2 * 3 * (B0 + 0.05 * B1 + 0.02 * 4000)) * c_A
                       + n_bank_B * (n_std + 2 * (B0 + 0.05 * B1 + 0.02 * 4000)) * c_B)
        # B7b: celdas decisivas (A ruido L=15 LOTE, A ruido L=20 PROC) con n_b7 receptores; siembras
        # rechazables se certifican hasta CP < umbral: ~ln(1000)/umbral réplicas, techo L = 2e6, 3 nulos x 2 var.
        rep_lote = min(BC_L, math.log(1000) / 2.019e-5)
        rep_proc = min(BC_L, math.log(1000) / 2.541e-6)
        dec = n_b7 * 2 * n_std * 2 + n_b7 * 3 * 2 * (rep_lote + rep_proc)
        # 6 celdas A + 12 celdas B descriptivas con 30 receptores al umbral LOTE
        desc_A = 6 * 30 * (2 * n_std + 3 * 2 * rep_lote)
        desc_B = 12 * 30 * (n_std + 2 * rep_lote)
        comp["B7b"] = (dec + desc_A) * c_A + desc_B * c_B
        tot = sum(comp.values())
        return {k: v / rate / 60.0 for k, v in comp.items()}, tot / rate / 60.0

    escalones = []
    elegido = None
    for nombre, prm in ESCALERA:
        comp, tmin = proyeccion(**prm)
        escalones.append(dict(escalon=nombre, **prm, minutos=round(tmin, 2),
                              por_componente_min={k: round(v, 2) for k, v in comp.items()}))
        _log(lines, f"[9.1] {nombre} n_b7={prm['n_b7']} n_std={prm['n_std']}: proyección E1+E2 = {tmin:.1f} min "
                    f"({', '.join(f'{k} {v:.1f}' for k, v in comp.items())})")
        if elegido is None and tmin <= LIMITE_MIN:
            elegido = nombre
    if elegido is None:
        elegido = "ESCALON_2"
        _log(lines, "[9.1] AVISO: ni el escalón 2 queda bajo 60 min; la escalera no permite más cambios (§9.1)")
    _log(lines, f"[BENCH] {N_BENCH:,} alineamientos SW reales (Cohorte A, nulo N3, float32 fastmath, prange) en "
                f"{t_bench:.2f} s -> {rate:.3e} celdas/s; celdas medias/alineamiento intra-A = {c_A:,.0f}, B = {c_B:,.0f}")
    _log(lines, f"[9.1] Escalón congelado: {elegido}")

    all_ok = a4_ok and det_ok
    res = dict(
        version="P07b v1.1", fecha=time.strftime("%Y-%m-%dT%H:%M:%S"), hilos=get_num_threads(),
        python=platform.python_version(), numba=__import__("numba").__version__, plataforma=platform.platform(),
        n_alineamientos=N_BENCH, segundos=round(t_bench, 4), celdas=cells, celdas_por_s=rate,
        celdas_medias_intra_A=c_A, celdas_medias_intra_B=c_B, celdas_medias_A_corpus=c_A_all,
        celdas_medias_B_corpus=c_B_all, limite_min=LIMITE_MIN, escalera=escalones, escalon_congelado=elegido,
        A4=dict(ok=a4_ok, max_abs_delta=a4_d, pares=[f"{x}~{y}" for x, y in test_pairs]),
        determinismo=dict(ok=det_ok),
        supuestos_modelo=("F1: 400 réplicas por par (A x2 variantes); F2/B6b: n_std + B0 + 5 % a B1 + 2 % a "
                          "secuencial (~4e3 réplicas); banco B6b = 40 x m_F2 + 100 x 350 pares; B7b decisivo: "
                          "certificación a ln(1000)/umbral réplicas (techo 2e6), 3 nulos x 2 variantes"),
    )
    if all_ok:
        (DIR / "benchmark_E1.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    _log(lines, f"=== {'TODAS LAS AUTOPRUEBAS OK' if all_ok else 'AUTOPRUEBAS FALLIDAS'} "
                f"({time.time() - t0:.1f} s) ===")
    (TRAZAS / "00_benchmark_E1.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
