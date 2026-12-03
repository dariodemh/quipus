#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
06_anexo_posthoc_P07b.py — ANEXO EXPLICATIVO POST-HOC de P07b v1.1. NO CONFIRMATORIO: no tiene alfa, no entra en
la familia Holm ni modifica el veredicto congelado (SOLO_REPLICACION_EXPLORATORIA, nodo 8). Responde a C1, C2 y C4
del dictamen red-team post-ejecución.

  C1. Descomposición de F1a con el MISMO kernel (copia literal de f1a_kernel de 03_ejecutar_F1.py), las mismas
      10,000 permutaciones (task_seed('F1a|perm', r)), los mismos estratos y la misma tabla F1_z_pares.csv.gz:
        (a) sin ninguna unidad de Incahuasi (procedencia:incahuasi + 6 unidades LOTE) -> use_u = 0, como la
            robustez §4.4 de 03_; (b) pares con |z_N1| > 100 o |z_N3| > 100 excluidos de F1a; (c) ambas.
      Antes de las variantes se reproduce la primaria (T = 0.4293, p = 0.0360) y la robustez «sin motivadores»
      (p = 0.0342); si no coinciden, el script se detiene.
      Lectura escrita antes de correr (dictamen A6/A7): (a) T_B ≈ 0.054 con p no pequeño; (b) T_A ≈ 0.124 y
      T_B sin cambio; (c) ambas reducciones.
  C2. Unidades no-Incahuasi con mayor z medio (recortado R3) en Cohorte B de F1a, con museo, inventario y held_out;
      nota descriptiva de AS069 ~ {UR118, UR119, UR149} (P07 cohorte B y banco B6b).
  C4. Anatomía de UR053A ~ UR053C sobre las 43 cuerdas alineadas (A orden 0..42 ~ C orden 7..49, ficha 01):
      Spearman dentro de cada color, permutación intracolor (10,000) de la suma de rho, cocientes A/C por color,
      tendencia posicional y correlación parcial descontando el índice de tríada, y sumas cruzadas con UR053B/D/E.

Salidas: anexo_posthoc_P07b.json, trazas/06_anexo_posthoc.log. Solo lee archivos de E0/E1/E2/E3.
"""
import hashlib
import importlib.util
import json
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange
from scipy import stats

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _motor_P07b as M  # noqa: E402

DIR = M.DIR
ROOT = M.ROOT
Z_CLIP = (-5.0, 10.0)
N_PERM_F1A = 10_000
N_PERM_C4 = 10_000
Z_DEG = 100.0
INCAHUASI = {"procedencia:incahuasi", "conjunto:UR267 = museo_consecutivo:KH0503+KH0504",
             "conjunto:UR273 = museo_consecutivo:KH0510+KH0511", "conjunto:UR274 = museo_consecutivo:KH0512+KH0513",
             "museo_consecutivo:KH0491+KH0492+KH0493+KH0494+KH0495+KH0496+KH0497",
             "museo_consecutivo:KH0500+KH0501", "museo_consecutivo:KH0502+KH0506+KH0507"}


class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        print(msg, flush=True)
        self.f.write(msg + "\n")
        self.f.flush()


log = Tee(M.TRAZAS / "06_anexo_posthoc.log")


def task_seed(tarea, etiqueta):
    return int(hashlib.sha256(f"{M.SEED}|{tarea}|{etiqueta}".encode("utf-8")).hexdigest()[:8], 16)


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 6)


def pval(null, obs):
    null = np.asarray(null)
    null = null[~np.isnan(null)]
    return float((1 + np.sum(null >= obs - 1e-12)) / (len(null) + 1))


# ------------------------------------------------------------- copia literal de 03_ejecutar_F1.py::f1a_kernel
@njit(parallel=True, cache=True)
def f1a_kernel(ZA, ZB, u_starts, u_mem, use_u, s_starts, s_mem, seeds, SA_all, NA_all, SB_all, NB_all):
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


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================================ C1
def c1(res):
    log("\n=== C1 · Descomposición post-hoc de F1a (mismo kernel, 10,000 permutaciones) ===")
    e0 = load_mod(DIR / "00_definir_archivos.py", "e0_mod")
    corp = M.load_corpus_p07b()
    mq = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv", low_memory=False)
    regs = {r["kh_id"]: e0.get_reg(r) for _, r in mq.iterrows()}
    region = {k: (str(v) if pd.notna(v) and str(v).strip() else "∅") for k, v in zip(mq["kh_id"], mq["region"])}
    elA = {k for k, q in corp["A"].items() if len(q["ca"]) >= 10 and q["n_colores"] >= 2 and regs.get(k, "UNK") != "UNK"}
    elB = {k for k, q in corp["B"].items() if len(q["sz"]) >= 5 and len(set(q["sz"].tolist())) >= 2}
    glob = sorted(elA | elB)
    gi = {k: i for i, k in enumerate(glob)}
    nq = len(glob)
    arch = pd.read_csv(DIR / "archivos_P07b.csv")
    units = []
    for lab, d in arch.groupby("unidad_archivo", sort=True):
        mem = sorted({gi[k] for k in d["kh_id"] if k in gi})
        if len(mem) >= 2:
            units.append(dict(label=lab, nivel=d["nivel"].iloc[0], mem=mem, kfg=set(d["kfg_id"].astype(str))))
    nu = len(units)
    u_starts = np.cumsum([0] + [len(u["mem"]) for u in units]).astype(np.int64)
    u_mem = np.array([x for u in units for x in u["mem"]], dtype=np.int64)
    motiv = np.array([("UR053" in u["label"]) or ("incahuasi" in u["label"].lower())
                      or (u["nivel"] == "LOTE" and any(f.startswith("UR053") for f in u["kfg"])) for u in units])
    inca = np.array([u["label"] in INCAHUASI for u in units])
    assert inca.sum() == len(INCAHUASI), [u["label"] for u, m in zip(units, inca) if m]

    terc = {}
    for elset, keyf, isA in ((elA, lambda k: len(corp["A"][k]["ca"]), True), (elB, lambda k: len(corp["B"][k]["sz"]), False)):
        byreg = defaultdict(list)
        for k in elset:
            byreg[regs[k]].append(k)
        for _, ks in byreg.items():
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
    seeds = np.array([0] + [task_seed("F1a|perm", str(r)) for r in range(1, N_PERM_F1A + 1)], dtype=np.uint64)

    work = pd.read_csv(DIR / "F1_z_pares.csv.gz")
    assert (work["i"].map(lambda x: glob[x]) == work["kh_A"]).all()
    f1a_ok = work[work["excl_tasa025"] == 0]
    deg = (f1a_ok["z_N1"].abs() > Z_DEG) | (f1a_ok["z_N3"].abs() > Z_DEG)

    def zmats(df):
        Zs = []
        for c in "AB":
            Z = np.full((nq, nq), np.nan)
            d = df[df.cohorte == c]
            Z[d["i"].values, d["j"].values] = np.clip(d["z_pair"].values, *Z_CLIP)
            Zs.append(Z)
        return Zs

    def run(df, use):
        ZA, ZB = zmats(df)
        return f1a_kernel(ZA, ZB, u_starts, u_mem, use.astype(np.int64), s_starts, s_mem, seeds,
                          float(np.nansum(ZA)), int(np.isfinite(ZA).sum()), float(np.nansum(ZB)), int(np.isfinite(ZB).sum()))

    def summ(o):
        T = o[:, :, 0].sum(axis=1)
        d = dict(T=r4(T[0]), p=r4(pval(T[1:], T[0])), null_media=r4(T[1:].mean()), null_sd=r4(T[1:].std()))
        for c, nm in ((0, "A"), (1, "B")):
            t = o[:, c, 0]
            d[f"T_{nm}"] = r4(t[0])
            d[f"p_{nm}"] = r4(pval(t[1:], t[0]))
            d[f"null_{nm}"] = [r4(t[1:].mean()), r4(t[1:].std())]
        return d

    all_u = np.ones(nu, np.int64)
    t0 = time.time()
    ref = summ(run(f1a_ok, all_u))
    mot = summ(run(f1a_ok, (~motiv).astype(np.int64)))
    log(f"[REPRO] primaria T = {ref['T']:.4f} (A {ref['T_A']:.4f}, B {ref['T_B']:.4f}), p = {ref['p']:.4f} "
        f"[p_A {ref['p_A']:.4f}, p_B {ref['p_B']:.4f}]; sin motivadores §4.4 p = {mot['p']:.4f} ({time.time() - t0:.0f} s)")
    assert abs(ref["T"] - 0.4293) < 5e-5 and abs(ref["p"] - 0.0360) < 5e-5 and abs(mot["p"] - 0.0342) < 5e-5, \
        "no se reproduce la corrida sellada de 03_"
    nA = lambda df, c: int(((df.cohorte == c) & (df.intra == 1)).sum())  # noqa: E731
    log(f"[DEG] pares F1a con |z_N1| o |z_N3| > {Z_DEG:g}: A {int((deg & (f1a_ok.cohorte == 'A')).sum()):,} "
        f"(intra {int((deg & (f1a_ok.cohorte == 'A') & (f1a_ok.intra == 1)).sum())}), "
        f"B {int((deg & (f1a_ok.cohorte == 'B')).sum())} (intra {int((deg & (f1a_ok.cohorte == 'B') & (f1a_ok.intra == 1)).sum())})")
    out = dict(referencia_primaria=ref, referencia_sin_motivadores_4_4=mot,
               unidades_incahuasi=sorted(INCAHUASI),
               n_pares_degenerados=dict(A=int((deg & (f1a_ok.cohorte == "A")).sum()),
                                        B=int((deg & (f1a_ok.cohorte == "B")).sum()),
                                        A_intra=int((deg & (f1a_ok.cohorte == "A") & (f1a_ok.intra == 1)).sum()),
                                        B_intra=int((deg & (f1a_ok.cohorte == "B") & (f1a_ok.intra == 1)).sum())))
    use_noinca = (~inca).astype(np.int64)
    for nm, df, use in (("a_sin_incahuasi", f1a_ok, use_noinca), ("b_sin_z_degenerados", f1a_ok[~deg], all_u),
                        ("c_ambas", f1a_ok[~deg], use_noinca)):
        s = summ(run(df, use))
        s["pares_intra_F1a"] = dict(A=nA(df, "A"), B=nA(df, "B"))
        out[nm] = s
        log(f"[C1 {nm}] T = {s['T']:.4f} (p = {s['p']:.4f}); T_A = {s['T_A']:.4f} (p_A = {s['p_A']:.4f}); "
            f"T_B = {s['T_B']:.4f} (p_B = {s['p_B']:.4f})")
    out["nota"] = ("Post-hoc explicativo, sin alfa. (a) usa use_u = 0 en las 7 unidades de Incahuasi (como §4.4 de 03_: "
                   "sus pares salen del término intra y del inter). (b) elimina los pares degenerados de las matrices Z.")
    res["C1"] = out
    return f1a_ok, units, glob, mq, arch, inca


# ============================================================================================ C2
def c2(res, f1a_ok, units, glob, mq, arch, inca):
    log("\n=== C2 · Cohorte B fuera de Incahuasi ===")
    b = f1a_ok[(f1a_ok.cohorte == "B")].copy()
    b["zc"] = np.clip(b["z_pair"].values, *Z_CLIP)
    zmap = {(i, j): z for i, j, z in zip(b["i"], b["j"], b["zc"])}
    held = dict(zip(mq["kh_id"], mq["held_out"]))
    rows = []
    for u, inc in zip(units, inca):
        if inc:
            continue
        zz = [zmap[(i, j)] for x, i in enumerate(u["mem"]) for j in u["mem"][x + 1:] if (i, j) in zmap]
        if not zz:
            continue
        kh = [glob[i] for i in u["mem"]]
        d = arch[(arch.unidad_archivo == u["label"]) & arch.kh_id.isin(kh)]
        rows.append(dict(unidad=u["label"], nivel=u["nivel"], n_pares_B=len(zz), z_medio=r4(np.mean(zz)),
                         z_max=r4(np.max(zz)), n_quipus=len(kh),
                         museos=sorted(set(d["museo"].astype(str))), inventarios=sorted(set(d["n_inventario"].astype(str))),
                         kfg=sorted(set(d["kfg_id"].astype(str))),
                         n_held_out=int(sum(int(held.get(k, 0) == 1) for k in kh))))
    t = pd.DataFrame(rows).sort_values(["z_medio", "n_pares_B"], ascending=[False, False])
    top = t.head(10)
    for _, r in top.iterrows():
        inv = ", ".join(r["inventarios"][:4]) + (" …" if len(r["inventarios"]) > 4 else "")
        log(f"  {r['z_medio']:+.3f} (máx {r['z_max']:+.2f}) n={r['n_pares_B']:>3} held_out={r['n_held_out']}/{r['n_quipus']} "
            f"| {r['unidad'][:70]} | {'; '.join(r['museos'])[:60]} | {inv}")
    log(f"[C2] {len(t)} unidades no-Incahuasi con pares B en F1a; held_out total en ellas: "
        f"{int(t['n_held_out'].sum())}; en el top 10: {int(top['n_held_out'].sum())}")

    # AS069 ~ {UR118, UR119, UR149}: descriptivo (pares VISTO_EN_P07, fuera de F1)
    id2kh = dict(zip(mq["kfg_id"].astype(str), mq["kh_id"]))
    p7 = pd.read_csv(ROOT / "analisis/40_copias_plantilla/cohorte_B_resultados.csv")
    bank = pd.read_csv(DIR / "B6b_banco_B.csv")
    nota = []
    for o in ("UR118", "UR119", "UR149"):
        a, c = id2kh["AS069"], id2kh[o]
        r7 = p7[((p7.kh_A == a) & (p7.kh_B == c)) | ((p7.kh_A == c) & (p7.kh_B == a))]
        rb = bank[((bank.kh_UR == c) & (bank.kh_AS == a)) | ((bank.kh_UR == a) & (bank.kh_AS == c))]
        e = dict(par=f"AS069~{o}", kh=f"{a}~{c}",
                 P07_p_B=r4(r7["p_B"].iloc[0]) if len(r7) else None,
                 P07_p_nmi=r4(r7["p_nmi"].iloc[0]) if len(r7) else None,
                 P07_n_grp_aln=int(r7["n_grp_aln"].iloc[0]) if len(r7) else None,
                 B6b_p=r4(rb["p"].min()) if len(rb) else None,
                 B6b_p_NMI=r4(rb.loc[rb["p"].idxmin(), "p_NMI"]) if len(rb) else None,
                 procedencias=[str(mq.loc[mq.kh_id == a, "procedencia"].iloc[0]),
                               str(mq.loc[mq.kh_id == c, "procedencia"].iloc[0])])
        nota.append(e)
        log(f"  {e['par']}: P07 p_B = {e['P07_p_B']}, p_nmi = {e['P07_p_nmi']}, grupos = {e['P07_n_grp_aln']}; "
            f"banco B6b p = {e['B6b_p']}, p_NMI = {e['B6b_p_NMI']}; {e['procedencias']}")
    res["C2"] = dict(n_unidades_no_incahuasi_con_pares_B=len(t), top10=top.to_dict("records"),
                     held_out_total=int(t["n_held_out"].sum()), AS069=nota,
                     nota="z medio = media de z_pair recortado [-5, 10] de los pares B intra-unidad de F1a; descriptivo.")


# ============================================================================================ C4
def partial(x, y, z):
    rxy, rxz, ryz = (stats.spearmanr(x, y)[0], stats.spearmanr(x, z)[0], stats.spearmanr(y, z)[0])
    return (rxy - rxz * ryz) / np.sqrt((1 - rxz ** 2) * (1 - ryz ** 2))


def run_sums(v):
    """Todas las sumas de tramos contiguos (longitud >= 2) -> {suma: [(ini, fin)]}."""
    out = defaultdict(list)
    cs = np.concatenate([[0], np.cumsum(v)])
    for i in range(len(v)):
        for j in range(i + 2, len(v) + 1):
            out[int(cs[j] - cs[i])].append((i, j - 1))
    return out


def c4(res):
    log("\n=== C4 · Anatomía de UR053A ~ UR053C ===")
    cu = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_cuerdas.csv", low_memory=False,
                     usecols=["kh_id", "kfg_id", "orden", "tipo", "nivel", "valor", "color", "color_base"])
    q = {k: cu[(cu.kh_id == k)].sort_values("orden").reset_index(drop=True)
         for k in ("KH0283", "KH0284", "KH0285", "KH0286", "KH0287")}
    A = q["KH0283"].set_index("orden").loc[list(range(0, 43))]
    C = q["KH0285"].set_index("orden").loc[list(range(7, 50))]
    va, vc = A["valor"].astype(float).values, C["valor"].astype(float).values
    assert (A["nivel"] == 0).all() and (C["nivel"] == 0).all()
    assert va[0] == 1676 and vc[0] == 53 and va[42] == 128 and vc[42] == 21, "alineamiento distinto de la ficha 01"
    col = np.array(["W" if a == "W" else ("RL/RB" if a == "RL" else "AB") for a in A["color"].astype(str)])
    assert set(A["color"]) == {"W", "RL", "AB"} and set(C["color"]) <= {"W", "RL", "RB", "AB"}
    pos = np.arange(43)
    triad = pos // 3
    log(f"[C4] 43 cuerdas: ρ agrupada = {stats.spearmanr(va, vc)[0]:.4f}; ΣA = {va.sum():.0f}, ΣC = {vc.sum():.0f}")
    out = dict(rho_agrupada=r4(stats.spearmanr(va, vc)[0]), por_color={})
    rhos = {}
    for c in ("W", "RL/RB", "AB"):
        m = col == c
        x, y = va[m], vc[m]
        r, p = stats.spearmanr(x, y)
        rhos[c] = r
        tA, pA = stats.spearmanr(triad[m], x)
        tC, pC = stats.spearmanr(triad[m], y)
        pr = partial(x, y, triad[m])
        d = dict(n=int(m.sum()), rho=r4(r), p_spearman=r4(p),
                 rango_A=[int(x.min()), int(x.max())], rango_C=[int(y.min()), int(y.max())],
                 suma_A=int(x.sum()), suma_C=int(y.sum()), cociente_sumas=r4(x.sum() / y.sum()),
                 cociente_mediana_por_cuerda=r4(np.median(x / y)),
                 cociente_rango_iq=[r4(np.quantile(x / y, .25)), r4(np.quantile(x / y, .75))],
                 tendencia_A=dict(rho=r4(tA), p=r4(pA)), tendencia_C=dict(rho=r4(tC), p=r4(pC)),
                 rho_parcial_dado_triada=r4(pr))
        out["por_color"][c] = d
        log(f"  {c:6s} n={d['n']:2d} ρ={r:+.4f} (p={p:.4f}); tendencia A {tA:+.3f} (p={pA:.4f}), C {tC:+.3f} "
            f"(p={pC:.4f}); ρ parcial|tríada = {pr:+.4f}; ΣA/ΣC = {x.sum() / y.sum():.2f}, mediana A/C = "
            f"{np.median(x / y):.2f} [{np.quantile(x / y, .25):.2f}, {np.quantile(x / y, .75):.2f}]")
    obs = sum(rhos.values())
    rng = np.random.default_rng(task_seed("C4|perm", "UR053A~UR053C"))
    null = np.empty(N_PERM_C4)
    null_res = np.empty(N_PERM_C4)
    # residuos de rango tras la tendencia lineal en tríada (versión de permutación de la ρ parcial)
    resid = {}
    for c in rhos:
        m = col == c
        rx, ry, rt = stats.rankdata(va[m]), stats.rankdata(vc[m]), stats.rankdata(triad[m])
        resid[c] = (rx - np.polyval(np.polyfit(rt, rx, 1), rt), ry - np.polyval(np.polyfit(rt, ry, 1), rt))
    obs_res = sum(np.corrcoef(*resid[c])[0, 1] for c in rhos)
    for t in range(N_PERM_C4):
        s = s2 = 0.0
        for c in rhos:
            m = col == c
            perm = rng.permutation(int(m.sum()))
            s += stats.spearmanr(va[m], vc[m][perm])[0]
            s2 += np.corrcoef(resid[c][0], resid[c][1][perm])[0, 1]
        null[t], null_res[t] = s, s2
    out["suma_rho_intracolor"] = dict(obs=r4(obs), p_perm=r4(pval(null, obs)), B=N_PERM_C4,
                                      null_media=r4(null.mean()), null_sd=r4(null.std()))
    out["suma_r_residuos_triada"] = dict(obs=r4(obs_res), p_perm=r4(pval(null_res, obs_res)), B=N_PERM_C4,
                                         nota="Pearson de residuos de rango tras regresión lineal en el índice de "
                                              "tríada, permutando C dentro de cada color (no preserva la tendencia de C).")
    log(f"[C4] Σρ intracolor = {obs:.4f}, p_perm = {pval(null, obs):.4f} (B = {N_PERM_C4:,}); "
        f"Σr residuos|tríada = {obs_res:.4f}, p_perm = {pval(null_res, obs_res):.4f}")

    # sumas cruzadas: valores (>= 10) de UR053B/D/E (cuerdas y totales) frente a sumas de tramos contiguos de A y C
    prim = lambda kh: q[kh].loc[q[kh]["nivel"] == 0, "valor"].dropna().astype(int).values  # noqa: E731
    fuentes = {"UR053A": prim("KH0283"), "UR053C": prim("KH0285")}
    cruz = {}
    for tgt, kh in (("UR053B", "KH0284"), ("UR053D", "KH0286"), ("UR053E", "KH0287")):
        v = q[kh]["valor"].dropna().astype(int).values
        vp = prim(kh)
        objetivos = sorted({int(x) for x in v if x >= 10} | {int(v.sum()), int(vp.sum())})
        d = dict(n_cuerdas_con_valor=int(len(v)), total=int(v.sum()), total_primarias=int(vp.sum()),
                 n_objetivos=len(objetivos))
        for src, sv in fuentes.items():
            rs = run_sums(sv)
            hits = [x for x in objetivos if x in rs]
            # nulo: mismas sumas con el orden de la fuente permutado (1,000 réplicas)
            rng2 = np.random.default_rng(task_seed("C4|cruz", f"{tgt}|{src}"))
            nl, nt = [], 0
            for _ in range(1000):
                rs2 = run_sums(rng2.permutation(sv))
                nl.append(sum(x in rs2 for x in objetivos))
                nt += int(int(v.sum()) in rs2 or int(vp.sum()) in rs2)
            nl = np.array(nl)
            d[src] = dict(n_coincidencias=len(hits), coincidencias=hits[:20],
                          total_es_suma=bool(int(v.sum()) in rs or int(vp.sum()) in rs),
                          tramos_total=rs.get(int(vp.sum()), []) + rs.get(int(v.sum()), []),
                          frac_nula_total_es_suma=r4(nt / 1000), null_media=r4(nl.mean()),
                          p_perm=r4((1 + (nl >= len(hits)).sum()) / 1001))
            log(f"  {tgt} (Σ={v.sum()}, {len(objetivos)} objetivos >= 10) vs tramos contiguos de {src}: "
                f"{len(hits)} coincidencias (nulo {nl.mean():.1f}, p = {d[src]['p_perm']:.3f}); total = suma de tramo: "
                f"{d[src]['total_es_suma']} {d[src]['tramos_total']} (fracción nula {nt / 1000:.3f})")
        cruz[tgt] = d
    tot = {k: int(fuentes[k].sum()) for k in fuentes} | {t: cruz[t]["total_primarias"] for t in cruz}
    pares_tot = [f"{a}+{b}={c}" for (a, va_), (b, vb_) in combinations(tot.items(), 2)
                 for c, vc_ in tot.items() if c not in (a, b) and va_ + vb_ == vc_]
    log(f"  totales {tot}; sumas exactas de totales entre miembros: {pares_tot or 'ninguna'}")
    out["sumas_cruzadas"] = dict(por_miembro=cruz, totales=tot, sumas_de_totales=pares_tot,
                                 nota="Objetivos: valores >= 10 de cada miembro (primarias y subsidiarias) y sus totales "
                                      "(todas / solo primarias); fuente: sumas de tramos contiguos (>= 2 cuerdas) de los "
                                      "colgantes primarios de UR053A y UR053C; nulo: orden de la fuente permutado (1,000). "
                                      "Totales comparados: solo colgantes primarios.")
    res["C4"] = out


def main():
    t0 = time.time()
    log(f"=== 06_anexo_posthoc_P07b.py — ANEXO EXPLICATIVO POST-HOC, NO CONFIRMATORIO ({time.strftime('%Y-%m-%dT%H:%M:%S')}) ===")
    res = dict(version="P07b v1.1 — anexo post-hoc (06_anexo_posthoc_P07b.py)", fecha=time.strftime("%Y-%m-%dT%H:%M:%S"),
               estatus="EXPLICATIVO_POST_HOC_NO_CONFIRMATORIO",
               veredicto_congelado="SOLO_REPLICACION_EXPLORATORIA (nodo 8); este anexo no lo modifica")
    f1a_ok, units, glob, mq, arch, inca = c1(res)
    c2(res, f1a_ok, units, glob, mq, arch, inca)
    c4(res)
    res["segundos"] = round(time.time() - t0, 1)
    (DIR / "anexo_posthoc_P07b.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str),
                                                  encoding="utf-8")
    log(f"\n[SALIDA] anexo_posthoc_P07b.json ({res['segundos']} s)")


if __name__ == "__main__":
    main()
