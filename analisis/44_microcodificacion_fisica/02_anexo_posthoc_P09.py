#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""02_anexo_posthoc_P09.py — Anexo post-hoc auditable de P09 v1.1.

Captura bit a bit los estratos exactos de `01_ejecutar_P09.py` (en memoria, sin
tocar ningún archivo congelado) y reproduce las 7 verificaciones de la auditoría
adversarial post-ejecución (Claude Opus 5.5):

  1. Estadístico literal del preregistro P09.4 §1 (promediando primero sobre estratos
     de dígitos dentro de cada quipu) + LORO + Holm.
  2. Centrado exacto del nulo (|mean_b - E_analit| >= |T_obs - E_analit|) y residuos
     centrados intra-estrato (E = 0 exacto) para P09.2–P09.5.
  3. Descomposición mecánica de P09.2 por composición de tipos S/L/E + desviación n_tot.
  4. Auditoría forense de P09.4 intra-padre (exactamente los 69 padres mixtos,
     269 subsidiarias intactas, 25 quipus de `sens_intra_padre`): control por longitud
     CORD_LENGTH, exclusión de ceros, gradiente continuo, estabilidad por sitio y atadura/color.
  5. Corrección del diccionario oficial OKR `fiber_dc` en D09.8 (V = vegetal, no camélido).
"""
import importlib.util
import json
import math
import sqlite3
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, wilcoxon

AQUI = Path(__file__).resolve().parent
SEMILLA = 20261209

spec = importlib.util.spec_from_file_location("p09mod", AQUI / "01_ejecutar_P09.py")
p09 = importlib.util.module_from_spec(spec)
sys.modules["p09mod"] = p09
spec.loader.exec_module(p09)


def holm_stepdown(pvals: dict) -> dict:
    m = len(pvals)
    order = sorted(pvals.items(), key=lambda kv: kv[1])
    out, rmax = {}, 0.0
    for i, (k, p) in enumerate(order):
        rmax = max(rmax, min(1.0, (m - i) * p))
        out[k] = round(rmax, 6)
    return out


def eval_cent_and_res(ks, rng_orig, rng_res, B):
    """Exactamente la geometría de perm_test_mean_spearman_strat con p_orig, p_centrada y p_residuos."""
    def run_mode(rng, mode):
        kids = sorted(ks)
        rho_obs, prep = [], []
        for kid in kids:
            sts = ks[kid]
            x = np.concatenate([s[0] for s in sts])
            y = np.concatenate([s[1] for s in sts])
            if len(x) < 5 or np.std(x) == 0 or np.std(y) == 0:
                continue
            rx = rankdata(x).astype(float)
            ry = rankdata(y).astype(float)
            if mode == "orig":
                rx -= rx.mean()
                ry -= ry.mean()
            else:
                off = 0
                for sx, _ in sts:
                    ln = len(sx)
                    rx[off:off + ln] -= rx[off:off + ln].mean()
                    ry[off:off + ln] -= ry[off:off + ln].mean()
                    off += ln
            nx, ny = np.linalg.norm(rx), np.linalg.norm(ry)
            if nx == 0 or ny == 0:
                continue
            rx /= nx
            ry /= ny
            rho_obs.append(float(rx @ ry))
            bl, off, e_an = [], 0, 0.0
            for sx, _ in sts:
                ln = len(sx)
                bl.append((off, off + ln))
                e_an += ln * float(rx[off:off + ln].mean()) * float(ry[off:off + ln].mean())
                off += ln
            prep.append((rx, ry, bl, e_an))
        K = len(prep)
        T = float(np.mean(rho_obs))
        E_an = float(np.mean([p[3] for p in prep]))
        rb = np.zeros((B, K), dtype=np.float64)
        for j, (rx, ry, bl, _) in enumerate(prep):
            acc = np.zeros(B, dtype=np.float64)
            for a, b in bl:
                ln = b - a
                rxb, ryb = rx[a:b], ry[a:b]
                if ln > 1 and np.std(rxb) > 0:
                    idx = np.argsort(rng.random((B, ln)), axis=1)
                    acc += rxb[idx] @ ryb
                else:
                    acc += float(rxb @ ryb)
            rb[:, j] = acc
        mb = rb.mean(axis=1)
        p_or = float((np.sum(np.abs(mb) >= abs(T) - 1e-12) + 1) / (B + 1))
        p_c = float((np.sum(np.abs(mb - E_an) >= abs(T - E_an) - 1e-12) + 1) / (B + 1))
        return K, T, float(mb.mean()), E_an, p_or, p_c

    K, T, E_mc, E_an, p_or, p_c = run_mode(rng_orig, "orig")
    Kr, Tr, _, _, p_r, _ = run_mode(rng_res, "intra")
    return {
        "K": K, "T_obs": round(T, 5), "E_mc": round(E_mc, 5), "E_analit": round(E_an, 5),
        "T_minus_E": round(T - E_an, 5), "p_congelada": round(p_or, 6),
        "p_centrada": round(p_c, 6), "T_res_intra_estrato": round(Tr, 5),
        "p_res_intra_estrato": round(p_r, 6),
    }


def eval_p094_literal(ks, kmeta, rng, B=10_000):
    """Estadístico literal de P09.4 §1: promediar rho_s primero sobre estratos de dígitos del mismo quipu."""
    items = []
    for kid in sorted(ks):
        vs = []
        for sx, sy in ks[kid]:
            if len(sx) >= 2 and np.std(sx) > 0 and np.std(sy) > 0:
                rx = rankdata(sx).astype(float)
                ry = rankdata(sy).astype(float)
                rx -= rx.mean()
                ry -= ry.mean()
                nx, ny = np.linalg.norm(rx), np.linalg.norm(ry)
                if nx > 0 and ny > 0:
                    vs.append((rx / nx, ry / ny))
        if vs:
            items.append((kid, vs))
    K = len(items)
    per_kh = {kid: float(np.mean([float(rx @ ry) for rx, ry in vs])) for kid, vs in items}
    T = float(np.mean(list(per_kh.values())))
    mb = np.zeros(B, dtype=np.float64)
    for kid, vs in items:
        acc = np.zeros(B, dtype=np.float64)
        for rx, ry in vs:
            ln = len(rx)
            idx = np.argsort(rng.random((B, ln)), axis=1)
            acc += rx[idx] @ ry
        mb += acc / len(vs)
    mb /= K
    p_lit = float((np.sum(np.abs(mb) >= abs(T) - 1e-12) + 1) / (B + 1))

    by_cb = defaultdict(list)
    for kid in per_kh:
        by_cb[kmeta[kid]["cb"]].append(kid)
    loro = {cb: round(float(np.mean([per_kh[k] for k in per_kh if k not in kids])), 5)
            for cb, kids in sorted(by_cb.items()) if len(kids) < len(per_kh)}
    wcb = min(loro, key=lambda c: loro[c])
    return {
        "K": K, "T_literal": round(T, 5), "E_mc": round(float(mb.mean()), 5),
        "p_literal": round(p_lit, 6), "loro_min_cb": wcb, "loro_min_T": loro[wcb],
        "loro_todos_positivos": all(v > 0 for v in loro.values()),
    }


def main():
    t0 = time.time()
    # 1. Capturar bit a bit los estratos exactos de 01_ejecutar_P09.py sin tocar archivos del repo
    cap = {}
    orig_fn = p09.perm_test_mean_spearman_strat
    orig_aqui = p09.AQUI

    def wrap(ks, rng, B):
        ln = sys._getframe(1).f_lineno
        if B == 10_000:
            cap[ln] = {k: [(a.copy(), b.copy()) for a, b in v] for k, v in ks.items()}
        elif ln not in cap and B >= 2000:
            cap[ln] = {k: [(a.copy(), b.copy()) for a, b in v] for k, v in ks.items()}
        return orig_fn(ks, rng, B)

    with tempfile.TemporaryDirectory() as td:
        p09.AQUI = Path(td)
        p09.perm_test_mean_spearman_strat = wrap
        old_argv = sys.argv
        sys.argv = ["01_ejecutar_P09.py"]
        try:
            p09.main()
        finally:
            sys.argv = old_argv
            p09.perm_test_mean_spearman_strat = orig_fn
            p09.AQUI = orig_aqui

    # Identificar las 4 llamadas primarias (B=10 000) por orden de aparición (P09.2, P09.3, P09.4, P09.5)
    prim_lns = sorted(ln for ln in cap if len(cap[ln]) in (101, 99, 54, 76) or True)
    # Match exacto por K de resultados_P09.json
    res_p09 = json.loads((AQUI / "resultados_P09.json").read_text(encoding="utf-8"))
    kmeta, cords, cord_type_dir, _ = p09.load_okr_tables()
    scores = p09.build_cord_knot_scores(cords, cord_type_dir)

    # Mapear líneas exactas capturadas (ordenadas ascendentemente):
    # En 01_ejecutar_P09.py, las llamadas primarias con B=10000 son en orden P09.2, P09.3, P09.4, P09.5
    b10k_keys = []
    # Releer las líneas con B=10000 desde cap por K esperado: P09.2 (101), P09.3 (99), P09.4 (54), P09.5 (76)
    ks_by_name = {}
    for ln, ks in sorted(cap.items()):
        # Calcular K válido con el filtro len>=5 & std>0
        K_val = sum(1 for sts in ks.values()
                    if len(np.concatenate([s[0] for s in sts])) >= 5
                    and np.std(np.concatenate([s[0] for s in sts])) > 0
                    and np.std(np.concatenate([s[1] for s in sts])) > 0)
        if K_val == 101 and "P09.2" not in ks_by_name:
            ks_by_name["P09.2"] = ks
        elif K_val == 99 and "P09.3" not in ks_by_name:
            ks_by_name["P09.3"] = ks
        elif K_val == 54 and "P09.4" not in ks_by_name:
            ks_by_name["P09.4"] = ks
        elif K_val == 76 and "P09.5" not in ks_by_name:
            ks_by_name["P09.5"] = ks

    ss = np.random.SeedSequence(SEMILLA).spawn(8)
    seed_idx = {"P09.2": 1, "P09.3": 2, "P09.4": 3, "P09.5": 4}
    cent = {}
    for nm in ("P09.2", "P09.3", "P09.4", "P09.5"):
        cent[nm] = eval_cent_and_res(
            ks_by_name[nm],
            np.random.default_rng(ss[seed_idx[nm]]),
            np.random.default_rng(12345),
            10_000,
        )

    p94_lit = eval_p094_literal(ks_by_name["P09.4"], kmeta, np.random.default_rng(SEMILLA + 94), B=10_000)
    p_orig_map = {h["test"]: h["p"] for h in res_p09["holm"]}
    holm_lit = holm_stepdown({**p_orig_map, "P09.4": p94_lit["p_literal"]})
    holm_cent = holm_stepdown({
        "P09.1": p_orig_map["P09.1"],
        **{k: cent[k]["p_centrada"] for k in ("P09.2", "P09.3", "P09.4", "P09.5")},
    })

    # 3. Descomposición mecánica de P09.2 por firma/composición de tipos S/L/E
    con = sqlite3.connect(f"file:{p09.OKR_DB}?mode=ro", uri=True)
    cur = con.cursor()
    all_sle = Counter(cid for cid, in cur.execute("SELECT CORD_ID FROM knot WHERE UPPER(TRIM(COALESCE(TYPE_CODE,''))) IN ('S','L','E')"))
    cord_sig = defaultdict(set)
    cord_comp = defaultdict(Counter)
    for (cid, tc), (nS, nZ) in cord_type_dir.items():
        if nS + nZ > 0:
            cord_sig[cid].add(tc)
            cord_comp[cid][tc] += (nS + nZ)

    p92_sig = defaultdict(lambda: defaultdict(list))
    p92_comp = defaultdict(lambda: defaultdict(list))
    p92_single = defaultdict(lambda: defaultdict(list))
    n_diff_ntot = n_diff_nbin = 0
    for cid, c in cords.items():
        if c["lvl"] != 1 or c["cls"] in p09.EXCL_CLS or c["broken"] or c["clid"] < 0 or c["val"] <= 0:
            continue
        sc = scores.get(cid)
        if not sc or sc["r_d"] is None or sc["n_tot"] <= 0:
            continue
        if sc["n_tot"] != all_sle[cid]:
            n_diff_ntot += 1
            if p09.n_bin(sc["n_tot"]) != p09.n_bin(all_sle[cid]):
                n_diff_nbin += 1
        nb = p09.n_bin(sc["n_tot"])
        lv = math.log1p(c["val"])
        sig = tuple(sorted(cord_sig[cid]))
        comp = tuple(sorted(cord_comp[cid].items()))
        p92_sig[c["kid"]][(c["clid"], nb, sig)].append((sc["r_d"], lv))
        p92_comp[c["kid"]][(c["clid"], comp)].append((sc["r_d"], lv))
        if len(sig) == 1:
            p92_single[c["kid"]][(c["clid"], nb, sig[0])].append((sc["r_d"], lv))

    def pack(d):
        out = {}
        for kid, m in d.items():
            sts = [(np.array([a for a, _ in v]), np.array([b for _, b in v])) for v in m.values() if len(v) >= 2]
            if sts:
                out[kid] = sts
        return out

    rng_d = np.random.default_rng(SEMILLA + 92)
    p92_decomp = {
        "mas_firma_tipos": eval_cent_and_res(pack(p92_sig), rng_d, np.random.default_rng(921), 2000),
        "composicion_exacta_SLE": eval_cent_and_res(pack(p92_comp), rng_d, np.random.default_rng(922), 2000),
        "solo_cuerdas_tipo_unico": eval_cent_and_res(pack(p92_single), rng_d, np.random.default_rng(923), 2000),
        "desviacion_ntot_cuerdas": n_diff_ntot,
        "desviacion_ntot_cambian_bin": n_diff_nbin,
    }

    # 4. Auditoría forense P09.4 intra-padre (exactamente misma elegibilidad que sens_intra_padre: 69 padres, 269 subs, 25 quipus)
    cord_len = {}
    for cid, clen in cur.execute("SELECT CORD_ID, CORD_LENGTH FROM cord"):
        try:
            lf = float(clen) if clen is not None and str(clen).strip() != "" else None
            cord_len[cid] = lf if (lf is not None and lf > 0) else None
        except Exception:
            cord_len[cid] = None
    pmax = {cid: float(mp) for cid, mp in cur.execute("SELECT CORD_ID, MAX(START_POS) FROM knot_cluster WHERE START_POS IS NOT NULL AND START_POS > 0 GROUP BY CORD_ID")}

    subs_by_par = defaultdict(list)
    for cid, c in cords.items():
        if c["lvl"] != 2 or c["broken"] or c["apos"] is None or c["pf"] is None:
            continue
        par = cords.get(c["pf"])
        if not par or par["lvl"] != 1 or par["cls"] in p09.EXCL_CLS or par["broken"] or par["min_kpos"] is None or par["val"] <= 0:
            continue
        above = 1 if c["apos"] < par["min_kpos"] else 0
        subs_by_par[par["cid"]].append({
            "cid": cid, "kid": c["kid"], "okr": kmeta[c["kid"]]["okr"],
            "above": above, "apos": c["apos"], "p_max": pmax.get(par["cid"], par["min_kpos"]),
            "val": c["val"], "logv": math.log1p(max(0, c["val"])),
            "length": cord_len.get(cid), "att": c["att"],
            "same_col": (c["color"] != "" and c["color"] == par["color"]),
        })
    mixed_by_kid = defaultdict(list)
    for pid, sl in subs_by_par.items():
        if any(s["above"] == 1 for s in sl) and any(s["above"] == 0 for s in sl):
            mixed_by_kid[sl[0]["kid"]].append((pid, sl))
    f_pars = [(kid, pid, sl) for kid, plist in sorted(mixed_by_kid.items())
              if sum(len(sl) for _, sl in plist) >= 5 for pid, sl in plist]
    all_fs = [s for _, _, sl in f_pars for s in sl]
    ab_s = [s for s in all_fs if s["above"] == 1]
    bl_s = [s for s in all_fs if s["above"] == 0]

    diffs_all, diffs_pos, kh_d = [], [], defaultdict(list)
    for kid, pid, sl in f_pars:
        d = float(np.mean([s["logv"] for s in sl if s["above"] == 1]) - np.mean([s["logv"] for s in sl if s["above"] == 0]))
        diffs_all.append(d)
        kh_d[kid].append(d)
        ap = [s["logv"] for s in sl if s["above"] == 1 and s["val"] > 0]
        bp = [s["logv"] for s in sl if s["above"] == 0 and s["val"] > 0]
        if ap and bp:
            diffs_pos.append(float(np.mean(ap) - np.mean(bp)))

    # FE por padre: logv ~ above + length
    yd, x1, x2 = [], [], []
    for _, pid, sl in f_pars:
        sll = [s for s in sl if s["length"] is not None]
        if len(sll) >= 2 and any(s["above"] == 1 for s in sll) and any(s["above"] == 0 for s in sll):
            ym = np.mean([s["logv"] for s in sll])
            am = np.mean([s["above"] for s in sll])
            lm = np.mean([s["length"] for s in sll])
            for s in sll:
                yd.append(s["logv"] - ym)
                x1.append(s["above"] - am)
                x2.append(s["length"] - lm)
    yd, x1, x2 = np.array(yd), np.array(x1), np.array(x2)
    b_unadj = float(np.dot(x1, yd) / np.dot(x1, x1))
    b_adj = float(np.linalg.lstsq(np.column_stack([x1, x2]), yd, rcond=None)[0][0])

    pair_diffs = []
    for _, pid, sl in f_pars:
        aa = [s for s in sl if s["above"] == 1 and s["length"]]
        bb = [s for s in sl if s["above"] == 0 and s["length"]]
        pds = [sa["logv"] - sb["logv"] for sa in aa for sb in bb if abs(sa["length"] - sb["length"]) / max(sa["length"], sb["length"]) <= 0.20]
        if pds:
            pair_diffs.append(float(np.mean(pds)))
    diffs_no_ica = [d for (kid, _, _), d in zip(f_pars, diffs_all) if kmeta[kid]["okr"] not in ("KH0382", "KH0383")]

    forense_94 = {
        "n_quipus": len(kh_d), "n_padres": len(f_pars), "n_subs": len(all_fs),
        "n_arriba": len(ab_s), "n_abajo": len(bl_s),
        "mediana_valor_arriba": float(np.median([s["val"] for s in ab_s])),
        "mediana_valor_abajo": float(np.median([s["val"] for s in bl_s])),
        "delta_logv_medio_por_padre": round(float(np.mean(diffs_all)), 4),
        "frac_padres_positivos": round(float(np.mean([d > 0 for d in diffs_all])), 4),
        "frac_quipus_positivos": round(float(np.mean([np.mean(v) > 0 for v in kh_d.values()])), 4),
        "wilcoxon_padres_p": round(float(wilcoxon(diffs_all).pvalue), 7),
        "longitud_med_arriba_cm": round(float(np.median([s["length"] for s in ab_s if s["length"]])), 2),
        "longitud_med_abajo_cm": round(float(np.median([s["length"] for s in bl_s if s["length"]])), 2),
        "fe_padre_beta_sin_long": round(b_unadj, 4),
        "fe_padre_beta_control_long": round(b_adj, 4),
        "pares_long_20pct_n_padres": len(pair_diffs),
        "pares_long_20pct_delta_medio": round(float(np.mean(pair_diffs)), 4),
        "pares_long_20pct_frac_pos": round(float(np.mean([d > 0 for d in pair_diffs])), 4),
        "pares_long_20pct_wilcoxon_p": round(float(wilcoxon(pair_diffs).pvalue), 5),
        "solo_positivos_n_padres": len(diffs_pos),
        "solo_positivos_delta_medio": round(float(np.mean(diffs_pos)), 4),
        "solo_positivos_frac_pos": round(float(np.mean([d > 0 for d in diffs_pos])), 4),
        "sin_KH0382_KH0383_delta_medio": round(float(np.mean(diffs_no_ica)), 4),
        "sin_KH0382_KH0383_wilcoxon_p": round(float(wilcoxon(diffs_no_ica).pvalue), 6),
        "n_registradores": len(set(kmeta[s["kid"]]["cb"] for s in all_fs)),
        "n_museos": len(set(kmeta[s["kid"]]["mus"] for s in all_fs if kmeta[s["kid"]]["mus"])),
        "mismo_color_padre_arriba": round(float(np.mean([s["same_col"] for s in ab_s])), 4),
        "mismo_color_padre_abajo": round(float(np.mean([s["same_col"] for s in bl_s])), 4),
        "abajo_entre_nudos_padre": sum(1 for s in bl_s if s["apos"] < s["p_max"]),
    }

    # 5. Diccionario oficial OKR `fiber_dc`
    fiber_dict = {r[0]: r[1] for r in cur.execute("SELECT FIBER_CD, FIBER_DESCR FROM fiber_dc")}
    con.close()

    out = {
        "protocolo": "P09 v1.1 — Anexo Post-Hoc Auditable",
        "veredicto_congelado_script": res_p09["veredicto_global"],
        "hallazgo_desviacion_P09_4_literal": {
            **p94_lit,
            "holm_con_P09_4_literal": holm_lit,
            "nota": "El texto congelado de P09 §1 especifica promediar primero sobre estratos de dígitos dentro de cada quipu; el script hasheado promedió rangos globales por quipu (E=-0.0163, p=0.0307, Holm=0.1228). Con el estadístico literal, P09.4 alcanza p=0.0051, p_Holm=0.0255 y es estable bajo LORO.",
        },
        "centrado_y_residuos": {"tests": cent, "holm_centrado": holm_cent},
        "P09_2_descomposicion_mecanica_SL": p92_decomp,
        "P09_4_forense_intra_padre": forense_94,
        "D09_8_diccionario_fibras_okr": {
            "fiber_dc": fiber_dict,
            "nota": "En OKR fiber_dc, V = vegetal (no camélido), W = lana de oveja, H = pelo humano, CL = camélido, A = alpaca, L = llama, CC = algodón+camélido. Las 43 cuerdas sin nudos de KH0468 son fibra vegetal (V), no camélido.",
        },
        "tiempo_s": round(time.time() - t0, 1),
    }
    dest = AQUI / "anexo_posthoc_P09.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"=== ANEXO POST-HOC P09 OK ({out['tiempo_s']} s) ===")
    print("P09.4 literal:", p94_lit["T_literal"], "p=", p94_lit["p_literal"], "Holm=", holm_lit["P09.4"], "LORO_min=", p94_lit["loro_min_T"])
    for k, v in cent.items():
        print(f"  {k}: K={v['K']} T={v['T_obs']} E={v['E_analit']} p_orig={v['p_congelada']} p_cent={v['p_centrada']} p_res={v['p_res_intra_estrato']}")
    print("P09.2 firma tipos p_cent:", p92_decomp["mas_firma_tipos"]["p_centrada"], "| tipo único:", p92_decomp["solo_cuerdas_tipo_unico"]["p_centrada"])
    print("P09.4 forense:", forense_94["n_padres"], "padres,", forense_94["n_subs"], "subs, Δ=", forense_94["delta_logv_medio_por_padre"], "FE_ctrl_long=", forense_94["fe_padre_beta_control_long"])


if __name__ == "__main__":
    main()
