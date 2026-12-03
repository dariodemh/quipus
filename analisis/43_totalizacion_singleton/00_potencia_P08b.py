"""P08b v1.1 §4.2 — Potencia previa sobre datos sintéticos (se ejecuta antes que 01).

Ciego a las igualdades observadas: cada conjunto sintético parte de una réplica M2 del corpus
(valores permutados) y en ella se siembran aciertos artificiales a tasas 5 %, 10 % y 20 % de los
singletons elegibles confirmatorios. Reutiliza el motor de 01_ejecutar_P08b.py (mismas reglas §1–§2).
  - P08b.1: cada singleton sembrado toma la suma de su vecino válido (izquierdo si existe).
  - P08b.3: cada singleton sembrado (v_obs >= 20) toma la suma acumulada k = 2 de un lado.
  - P08b.5: Simes sobre los K = 48 quipus en los conjuntos sintéticos de P08b.1.
Potencia = fracción de conjuntos con p_prim < 0.05 y < 0.01 (umbral Holm de rango 1).
Semilla: SeedSequence(20261204).spawn(9)[8] (extensión declarada del orden R5).
Salidas: potencia_P08b.json, trazas/00_potencia.log
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m01", AQUI / "01_ejecutar_P08b.py")
m = importlib.util.module_from_spec(spec)
sys.modules["m01"] = m
spec.loader.exec_module(m)

TASAS = (0.05, 0.10, 0.20)
R_CORPUS = 200   # conjuntos sintéticos por tasa para P08b.1 y P08b.3
R_QUIPU = 50     # conjuntos sintéticos por tasa para P08b.5
B_POT = 1_000


def main():
    t0 = time.time()
    m.log(f"P08b §4.2 potencia: tasas {TASAS}, R = {R_CORPUS} (P08b.1/.3), {R_QUIPU} (P08b.5), B = {B_POT}")
    m.verificar_hashes()
    mq, cu = m.cargar()
    prim, secs = m.secuencias_maestro(cu)
    D = m.construir(secs)
    ST = m.estratos(D)
    expuestos = []
    _, K_list = m.recuentos_compuerta(prim, D, mq, cu, expuestos)
    kh = np.array(D["kh"])
    conf = ~np.isin(kh[D["e_q"]], m.MOTIVADORES)
    ic = np.where(conf)[0]
    ic20 = np.where(conf & (D["e_ge20"] == 1))[0]
    kh2q = {k: i for i, k in enumerate(D["kh"])}
    ss = np.random.SeedSequence(m.SEMILLA).spawn(9)[8]
    rng = np.random.default_rng(ss.spawn(1)[0])
    ptr, idx = ST["M2"]
    dum = np.zeros(len(D["cv"]), dtype=np.int64)
    buf = np.zeros(len(D["cv"]) + 1, dtype=np.int64)

    def base():
        cv = D["cv"].copy()
        m.barajar(rng, ptr, idx, 0, len(ptr) - 1, D["cv"], cv, dum, dum, buf)
        S = np.zeros(len(D["S"]), dtype=np.int64)
        m.sumas_rachas(cv, D["start"], D["end"], 0, len(S), S)
        return cv, S

    def bloque2(S, r, q):
        r0, r1 = D["q_r_off"][q], D["q_r_off"][q + 1]
        for side in (-1, 1):
            j, tot, k, hv = r + side, 0, 0, False
            while r0 <= j < r1 and D["seg"][j] == D["seg"][r]:
                if S[j] > 0:
                    k += 1
                    tot += S[j]
                    hv |= D["valid"][j] == 1
                    if k == 2:
                        if hv:
                            return tot
                        break
                j += side
        return None

    def sintetico(sel, modo):
        cv, S = base()
        for e in sel:
            r = D["e_run"][e]
            if modo == 1:
                val = S[r - 1] if D["e_L"][e] else S[r + 1]
            else:
                val = bloque2(S, r, D["e_q"][e])
                if val is None:
                    continue
            cv[D["start"][r]] = val
            S[r] = val
        return cv

    def p_corpus(cv, mask, est):
        fl, km, _ = m.observado(D, cv)
        Tobs = est(fl, km)[mask].sum()
        ps = []
        for nom in ("M2", "M_grp"):
            fb, kb, _ = m.correr_nulo(nom, rng, D, ST, B_POT, cv=cv)
            ps.append(m.p_sup(est(fb, kb)[:, mask].sum(axis=1), Tobs))
        return max(ps)

    est1 = lambda fl, km: m.H_de(fl)
    est3 = lambda fl, km: m.H3_de(km)
    res = {}
    for tasa in TASAS:
        n1 = int(round(tasa * len(ic)))
        n3 = int(round(tasa * len(ic20)))
        p1s, p3s, p5s = [], [], []
        for rep in range(R_CORPUS):
            cv = sintetico(rng.choice(ic, n1, replace=False), 1)
            p1s.append(p_corpus(cv, conf, est1))
            if rep < R_QUIPU:
                D2 = dict(D)
                D2["cv"] = cv
                S2 = np.zeros(len(D["S"]), dtype=np.int64)
                m.sumas_rachas(cv, D["start"], D["end"], 0, len(S2), S2)
                D2["S"] = S2
                fl2, _, _ = m.observado(D2)
                pk = [m.p_por_quipu(D2, ST, kh2q[k], s, B_POT, fl_obs=fl2)["p_k"]
                      for k, s in zip(K_list, ss.spawn(len(K_list)))]
                p5s.append(m.simes(pk))
            cv3 = sintetico(rng.choice(ic20, n3, replace=False), 3)
            p3s.append(p_corpus(cv3, conf & (D["e_ge20"] == 1), est3))
        res[str(tasa)] = {
            "sembrados_P08b1": n1, "sembrados_P08b3": n3,
            "P08b.1": {"pot_005": float(np.mean(np.array(p1s) < 0.05)), "pot_001": float(np.mean(np.array(p1s) < 0.01)),
                       "R": len(p1s)},
            "P08b.3": {"pot_005": float(np.mean(np.array(p3s) < 0.05)), "pot_001": float(np.mean(np.array(p3s) < 0.01)),
                       "R": len(p3s)},
            "P08b.5": {"pot_005": float(np.mean(np.array(p5s) < 0.05)), "pot_001": float(np.mean(np.array(p5s) < 0.01)),
                       "R": len(p5s)}}
        m.log(f"tasa {tasa}: {res[str(tasa)]} ({time.time() - t0:.0f} s)")
    out = {"preregistro": "P08b v1.1 §4.2", "B": B_POT, "R_corpus": R_CORPUS, "R_quipu": R_QUIPU,
           "semilla": "SeedSequence(20261204).spawn(9)[8]", "resultados": res,
           "tiempo_s": round(time.time() - t0, 1)}
    (AQUI / "potencia_P08b.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8", newline="\n")
    (AQUI / "trazas").mkdir(exist_ok=True)
    (AQUI / "trazas" / "00_potencia.log").write_text("\n".join(m.LOG) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
