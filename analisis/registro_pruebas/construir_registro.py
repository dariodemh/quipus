#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
construir_registro.py — Construye el Registro Unificado de Pruebas (test_register.json, .csv y .html)
fusionando:
  1. Los 62 hallazgos históricos de `analisis/paquete_revision/tabla_hallazgos.csv` (I01–I22, C01–C29, K01–K11).
  2. Todas las pruebas prerregistradas (selladas con SHA-256 en `analisis/35_preregistros/MANIFEST_SHA256.csv`),
     post hoc y descriptivas de los Bloques A–E (`P01`–`P08`, `D01.6`, `D02.5`, `D02.6`, `E03.6`, `D03.9`, `D04.5`, `D08.7`).

Incluye TODOS los resultados negativos, refutados y sin potencia con igual prominencia que los positivos.
"""
import csv
import json
from collections import Counter
from pathlib import Path

DIR = Path(__file__).resolve().parent
AN = DIR.parent
RAIZ = AN.parent


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load_manifest():
    m = {}
    with open(AN / "35_preregistros/MANIFEST_SHA256.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m[r["archivo"]] = r["sha256"]
    return m


def normalize_legacy_verdict(nivel):
    s = nivel.lower()
    if "refutado" in s:
        return "REFUTADO"
    if "retirado" in s or "no bien apoyado" in s:
        return "RETIRADO / NEGATIVO"
    if "negativo" in s or "(negativo)" in s:
        return "NEGATIVO"
    if "bien apoyado" in s:
        return "CONFIRMADO"
    if "apoyado" in s:
        return "APOYADO"
    if "propuesto" in s:
        return "PROPUESTO"
    return "DESCRIPTIVO"


def classify_legacy_domain(hid):
    if hid.startswith("I"):
        return "Inkawasi (Sistema contable)"
    if hid.startswith("C"):
        return "Corpus general y métodos"
    return "Estemática y frontera (Rondas 17–19)"


def build_new_entries(manifest):
    p1 = load_json(AN / "36_corpus_maestro/resultados_P01.json")
    p2 = load_json(AN / "37_bloque_B/resultados_P02.json")
    p3 = load_json(AN / "37_bloque_B/resultados_P03.json")
    p4 = load_json(AN / "38_bloque_C/resultados_P04.json")
    p5 = load_json(AN / "38_bloque_C/resultados_P05.json")
    p6 = load_json(AN / "39_bloque_D/resultados_P06.json")

    by = lambda doc, tid: next(x for x in doc["familia_holm"] if x["test_id"] == tid)

    entries = []

    def add(tid, bloque, dominio, tipo_prueba, pregunta, estadistico, p_raw, p_corr, veredicto,
            prereg_file, fuente, novedad="nuevo"):
        entries.append({
            "id": tid,
            "bloque": bloque,
            "dominio": dominio,
            "tipo": tipo_prueba,
            "pregunta": pregunta,
            "estadistico": estadistico,
            "p_raw": "" if p_raw is None else str(p_raw),
            "p_corr": "" if p_corr is None else str(p_corr),
            "veredicto": veredicto,
            "preregistro": prereg_file or "",
            "sha256": manifest.get(prereg_file, "") if prereg_file else "",
            "fuente": fuente,
            "novedad": novedad,
        })

    # --- P01 (Holm estricto sobre m = 6 según P01 §2, manteniendo los 3 SIN_POTENCIA en el denominador) ---
    p1_eval = [by(p1, tid) for tid in ("P01.1", "P01.3b", "P01.4")]
    p1_eval_sorted = sorted(p1_eval, key=lambda z: z["p"])
    p1_holm_m6 = {}
    rmax_p1 = 0.0
    for idx_m, item in enumerate(p1_eval_sorted):
        val = min(1.0, (6 - idx_m) * item["p"])
        rmax_p1 = max(rmax_p1, val)
        p1_holm_m6[item["test_id"]] = round(rmax_p1, 6)

    x = by(p1, "P01.1")
    add("P01.1", "Bloque A (Corpus Maestro)", "Held-out puro (39 quipus)", "Protocolo congelado SHA-256 (Holm m=6)",
        "¿La cuerda de mayor valor abre el grupo en los 39 quipus held-out puros?",
        f"{x['obs_aciertos']}/{x['n_grupos']} grupos ({x['obs_tasa']:.1%}) vs {x['exp_tasa']:.1%} esperado",
        f"p={x['p']}", f"p_Holm(m=6)={p1_holm_m6['P01.1']}",
        "CONFIRMADO" if p1_holm_m6["P01.1"] < 0.05 else "NEGATIVO",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/resultados_P01.json",
        "confirmación fuera de muestra de K08 (Holm m=6 exacto según protocolo)")

    x = by(p1, "P01.2")
    add("P01.2", "Bloque A (Corpus Maestro)", "Held-out puro (39 quipus)", "Protocolo congelado SHA-256 (Holm m=6)",
        "¿El hueco del cero posicional mide una banda decimal (~1.0) en los quipus held-out?",
        f"n={x['n_cuerdas']} cuerdas elegibles con alturas OKR y cero interno en held-out",
        "N/A", "N/A", "SIN POTENCIA",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/resultados_P01.json",
        "prueba fuera de muestra de C09 (sin cobertura OKR en held-out)")

    x = by(p1, "P01.3a")
    add("P01.3a", "Bloque A (Corpus Maestro)", "Held-out puro (39 quipus)", "Protocolo congelado SHA-256 (Holm m=6)",
        "¿Las cuerdas superiores (T) suman exactamente el grupo contiguo anterior en held-out?",
        f"n={x['n_superiores']} cuerdas superiores (T) en los 39 quipus held-out",
        "N/A", "N/A", "SIN POTENCIA",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/resultados_P01.json",
        "prueba fuera de muestra de C03")

    x = by(p1, "P01.3b")
    add("P01.3b", "Bloque A (Corpus Maestro)", "Rescate OKR (Corpus Maestro)", "Protocolo congelado SHA-256 (Holm m=6)",
        "¿Las cuerdas superiores (T) rescatadas desde OKR suman exactamente el grupo contiguo anterior?",
        f"{x['obs_aciertos']}/{x['n_superiores']} exactas ({x['obs_aciertos']/x['n_superiores']:.1%}) vs {x['exp_aciertos']} esperadas",
        f"p={x['p']}", f"p_Holm(m=6)={p1_holm_m6['P01.3b']}",
        "CONFIRMADO" if p1_holm_m6["P01.3b"] < 0.05 else "NEGATIVO",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/resultados_P01.json",
        "réplica ampliada de C03 sobre cuerdas T rescatadas de OKR (Holm m=6; P08b §6.2 detectó ≥19 auto-igualaciones t=p, conteo limpio bidireccional 60/190)")

    x = by(p1, "P01.4")
    cands = ", ".join(c["kh_id"] for c in x.get("candidatos", []))
    add("P01.4", "Bloque A (Corpus Maestro)", "Held-out puro (39 quipus)", "Protocolo congelado SHA-256 (Holm m=6)",
        "¿La alternancia de dos colores A/B/A/B (desfase 2) supera el 1 % en held-out?",
        f"{x['n_sig_p001']}/{x['n_quipus']} quipus con p<0.01 vs {x['exp_p001']} esperados ({cands})",
        f"p={x['p']:.2e}", f"p_Holm(m=6)={p1_holm_m6['P01.4']:.2e}",
        "CONFIRMADO" if p1_holm_m6["P01.4"] < 0.05 else "NEGATIVO",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/resultados_P01.json",
        "confirmación fuera de muestra de K02 (Holm m=6)")

    x = by(p1, "P01.5")
    add("P01.5", "Bloque A (Corpus Maestro)", "Held-out puro (39 quipus)", "Protocolo congelado SHA-256 (Holm m=6)",
        "¿Las nuevas copias held-out × corpus se concentran en mismo sitio/museo (OR > 1)?",
        f"{x['n_confirmadas']} copias confirmadas con q_BH<0.05 sobre {x['pares_evaluados']} pares (desviación declarada: B=2000 en lugar de 9999; top bruto KH0139~KH0138 SW=33.82)",
        "N/A", "N/A", "SIN POTENCIA (DESVIACIÓN B=2000)",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/resultados_P01.json",
        "búsqueda fuera de muestra de copias (requiere B>=20000 para superar q_BH sobre 17,766 pares)")

    d16 = p1["descriptivo"]
    add("D01.6", "Bloque A (Corpus Maestro)", "Integridad Karen Thompson (2025) y OKR", "Descriptiva",
        "Sensibilidad a los 222 parches de Karen Thompson (2025) y restauración OKR de Inkawasi (19/19 verificar.py OK)",
        f"0 parches deterministas tocan quipus clave; 19/19 verificar.py intactos; 111 cuerdas Inkawasi restauradas en OKR (UR274B pasa a {d16['ur274b_cuerdas_okr']} cuerdas totales, {d16['ur274b_cuotas_17_okr']} cuotas de 17)",
        "—", "—", "ROBUSTO",
        "P01_corpus_maestro_y_heldout.md", "analisis/36_corpus_maestro/thompson_2025_correcciones.csv",
        "primera integración sistemática de Karen Thompson (2025)")

    # --- P02 ---
    x = by(p2, "P02.1")
    add("P02.1", "Bloque B (RT-16905)", "RT-16905 (15 quipus atados)", "Prerregistrada (Holm)",
        "¿Los quipus unidos en nodos físicos (Hubs A–G / H) contienen sumas jerárquicas >=10 del otro?",
        f"diff_Z adyacentes vs no-adyacentes = +{x['obs_diff_Z_adj_vs_non']:.4f} (10,000 perm QAP)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P02_rt16905_enlazados.md", "analisis/37_bloque_B/resultados_P02.json",
        "primera prueba cuantitativa del conjunto atado RT-16905 (Chirinos/Ghezzi/Álvarez 2023)")

    x = by(p2, "P02.2")
    add("P02.2", "Bloque B (RT-16905)", "RT-16905 (15 quipus atados)", "Prerregistrada (Holm)",
        "¿Los pares físicamente cercanos en RT-16905 tienen mayor similitud numérica SW (estandarizada por tamaño)?",
        f"rho_Mantel = +{x['rho_mantel']:.4f} (top pares adyacentes: K01–K04 z=2.39, K10–K11 z=1.67)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P02_rt16905_enlazados.md", "analisis/37_bloque_B/resultados_P02.json",
        "nuevo negativo: el atado físico no equivale a copias numéricas")

    x = by(p2, "P02.3")
    add("P02.3", "Bloque B (RT-16905)", "RT-16905 (15 quipus atados)", "Prerregistrada (Holm)",
        "¿La cercanía física en RT-16905 correlaciona con coherencia textil (color/torsión sin tamaño)?",
        f"rho_Mantel_textil = +{x['rho_mantel_textil']:.4f}",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P02_rt16905_enlazados.md", "analisis/37_bloque_B/resultados_P02.json", "nuevo")

    x = by(p2, "P02.4")
    add("P02.4", "Bloque B (RT-16905)", "RT-16905 (15 quipus atados)", "Prerregistrada (Holm)",
        "¿Los 19 hilos enrollados de K15 (KH0652) replican la paleta posicional de su huésped K01?",
        f"alineación posicional = {x['align_k15_k01']:.4f}",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P02_rt16905_enlazados.md", "analisis/37_bloque_B/resultados_P02.json", "nuevo")

    n_gsum = sum(1 for r in p2["descriptivo_D02_5"] if r["g_sum_hits"] > 0)
    add("D02.5", "Bloque B (RT-16905)", "RT-16905 (15 quipus atados)", "Descriptiva",
        "Sumas internas dentro de los 14 quipus con colgantes de RT-16905",
        f"0/14 con suma global R1; solo {n_gsum}/14 (K10, 1 de 3 grupos) con suma de grupo",
        "—", "—", "DESCRIPTIVO",
        "P02_rt16905_enlazados.md", "analisis/37_bloque_B/resultados_P02.json", "nuevo")

    # --- P03 ---
    x = by(p3, "P03.1")
    d31 = x["detalle"]
    add("P03.1", "Bloque B (Casos abiertos)", "Huacones-Vilcahuasi (Pred. #13)", "Prerregistrada (Holm)",
        "¿Los quipus de 8–9 colgantes de Huacones-Vilcahuasi replican la planitud (CV<0.25) y descenso de UR278?",
        f"JC031 (KH0660): solo 5 positivos (rho=0.0, CV=0.61); JC024 (KH0653): 8 positivos, rho={d31['JC024_Quipu8']['rho']}, p={d31['JC024_Quipu8']['p']}, pero CV={d31['JC024_Quipu8']['cv']} (no plano)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "SIN POTENCIA / REFUTA PLANITUD",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json",
        "primera prueba directa de Predicción #13 sobre Huacones-Vilcahuasi")

    x = by(p3, "P03.2")
    add("P03.2", "Bloque B (Casos abiertos)", "UR053E → UR053B/C", "Prerregistrada (Holm)",
        "¿Tramos contiguos de tríos W/R/AB de UR053E suman exactamente valores de UR053B/C?",
        f"{x['obs_exactos']} exactos ({x['obs_tol1']} ±1) vs {x['nulo_medio']} nulo medio ({x['n_grupos_E']} tríos W en UR053E)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json",
        "cierra la hipótesis de consolidación directa UR053E → B/C")

    x = by(p3, "P03.3")
    add("P03.3", "Bloque B (Casos abiertos)", "Inkawasi no leídos", "Prerregistrada (Holm)",
        "¿Los 4 quipus no leídos de Inkawasi (UR272/276/277/279, valores OKR reales) cuadran con los 252 objetivos del depósito?",
        f"{x['obs_aciertos']} aciertos vs {x['nulo_medio']} nulo medio",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json",
        "cierra la hipótesis de vínculo aritmético directo con los libros conocidos")

    x = by(p3, "P03.4")
    add("P03.4", "Bloque B (Casos abiertos)", "KH0674 (Dumbarton Oaks)", "Prerregistrada (Holm)",
        "¿KH0674 (held-out, 41 grupos) contiene sumas exactas de grupo en colgantes o colgantes+subs?",
        f"{x['solo_colgantes']['obs']}/{x['n_grupos']} grupos con cuerda-resumen exacta vs {x['solo_colgantes']['nulo_medio']} nulo medio",
        f"p={x['p']}", f"p_Holm={x['p_holm']}",
        "CONFIRMADO" if (x["p_holm"] is not None and x["p_holm"] < 0.05) else "NEGATIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json",
        "HALLAZGO NUEVO prerregistrado en quipu held-out (Dumbarton Oaks)")

    x = by(p3, "P03.5")
    add("P03.5", "Bloque B (Casos abiertos)", "Bases mixtas (Damerow–Englund)", "Prerregistrada (Holm)",
        "¿Algún quipu no-decimal/multiunidad mejora sus sumas exactas bajo pares de bases mixtas (r1, r2)?",
        f"{x['n_quipus_evaluados']} quipus evaluados; mejor ganancia máxima = +1 acierto (p_min = 0.54)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json",
        "refuta hipótesis de sistemas metrológicos de base mixta tipo proto-cuneiforme")

    fl3 = load_json(AN / "37_bloque_B/resultados_flecos_P03.json")
    e36 = p3["post_hoc_E03_6_QU005"]
    e36c = fl3["E03_6_QU005_copias"]
    add("E03.6", "Bloque B (Casos abiertos)", "QU005 (Dallas)", "Post hoc (auditada)",
        "Auditoría de bloques de 19 colgantes en QU005 (57 colgantes = 3 bloques) + barrido de copias en 689 quipus",
        f"{e36['mejor_trio']} en {e36['obs_exactas']}/19 exactas ({e36['obs_tol1']}/19 ±1) vs {e36['nulo_max_medio']} máx nulo sobre 3 tríos; barrido de copias en corpus: 0 copias confirmadas (top SW={e36c['top_5'][0]['sw']}, p_bonf=1.0)",
        f"p_corr={e36['p_corregido_trios']}", f"p_corr={e36['p_corregido_trios']}",
        "APOYADO (POST HOC)",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json; resultados_flecos_P03.json",
        "HALLAZGO POST HOC: 3.ª tabla jerárquica por columnas observada (sin copia en el corpus)")

    bm = fl3["E03_7_British_Museum"]
    bm_sum = ", ".join(f"{k}:{v['n_colgantes']}c/{v['g_sum_hits']}s" for k, v in bm.items())
    add("E03.7", "Bloque B (Casos abiertos)", "British Museum (KH0633–635, KH0702)", "Exploratoria",
        "Barrido exploratorio de sumas internas y copias en los 4 quipus held-out del British Museum",
        f"0/4 con sumas internas significativas ni copias confirmadas en 689 quipus ({bm_sum}; todo p_bonf=1.0)",
        "p_min=0.549", "p_bonf=1.0", "NEGATIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_flecos_P03.json",
        "cierre exploratorio de los 4 quipus held-out del British Museum")

    d38 = fl3["D03_8_UR050_OKR"]
    add("D03.8", "Bloque B (Casos abiertos)", "UR050 (alturas relativas OKR)", "Descriptiva",
        "Reverificación de las 3 zonas relativas de altura de nudos de UR050 (KH0280) directamente sobre OKR khipu.db",
        f"{d38['n_racimos_okr']} racimos en {d38['n_colgantes_con_altura']} colgantes OKR; centroides={d38['centroides_3_zonas_okr']} ({d38['conteos_por_zona']}); ΔBIC={d38['delta_BIC_1_vs_3']}",
        "—", "—", "CONFIRMADO (RÉPLICA OKR)" if d38["reproduce_zonas_020_041_075"] else "NEGATIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_flecos_P03.json",
        "reproduce C11 (0.20/0.41/0.75) directamente sobre coordenadas crudas OKR")

    d39 = p3["descriptivo_D03_9_canete"]
    add("D03.9", "Bloque B (Casos abiertos)", "Valle de Cañete (Huacones vs Inkawasi)", "Descriptiva",
        "Comparación estructural entre Huacones-Vilcahuasi, Inkawasi Sector A (UR) e Inkawasi Sector B (JC)",
        f"Huacones: med={d39['Huacones']['mediana_n_cuerdas']:.0f} cuerdas (max={d39['Huacones']['mediana_max_val']:.0f}) ≈ Inkawasi B (med={d39['Inkawasi_B_JC']['mediana_n_cuerdas']:.0f}, max={d39['Inkawasi_B_JC']['mediana_max_val']:.0f}) vs Inkawasi A (med={d39['Inkawasi_A_UR']['mediana_n_cuerdas']:.0f}, max={d39['Inkawasi_A_UR']['mediana_max_val']:.0f})",
        "—", "—", "DESCRIPTIVO",
        "P03_huacones_y_casos_abiertos.md", "analisis/37_bloque_B/resultados_P03.json", "nuevo")

    # --- P04 ---
    x = by(p4, "P04.1")
    add("P04.1", "Bloque C (Física y Auditoría)", "Color perceptual CIELAB", "Prerregistrada (Holm)",
        "¿Las copias entre transcriptores distintos preservan la cercanía perceptual ΔE2000 pese al cambio de etiqueta textual?",
        f"mediana ratio ΔE2000 = {x['obs_ratio_dE_mediano']:.3f} en {x['n_pares_distinto_investigador']} pares (sí en policromos UR1175~UR232/233: ratio=0.44, p=0.0005; diluido por monocromos)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P04_cielab_y_geometria_2d.md", "analisis/38_bloque_C/resultados_P04.json",
        "primera prueba perceptual CIELAB ΔE2000 entre transcriptores")

    x = by(p4, "P04.2")
    add("P04.2", "Bloque C (Física y Auditoría)", "Color perceptual CIELAB", "Prerregistrada (Holm)",
        "¿La luminancia continua CIE L* correlaciona positivamente con log(1+valor) intra-grupo, incluso EXCLUYENDO el blanco (W)?",
        f"Con W: med_rho=+{x['con_W']['med_rho_global']:.4f} (n={x['con_W']['n_quipus']}, p={x['con_W']['p']}); SIN W: med_rho=+{x['sin_W']['med_rho_global']:.4f} (n={x['sin_W']['n_quipus']}, UR=+0.0595, AS=+0.0083)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}",
        "CONFIRMADO" if (x["p_holm"] is not None and x["p_holm"] < 0.05) else "NEGATIVO",
        "P04_cielab_y_geometria_2d.md", "analisis/38_bloque_C/resultados_P04.json",
        "HALLAZGO NUEVO: gradiente continuo de luminancia L* → magnitud más allá de la convención del blanco")

    x = by(p4, "P04.3")
    add("P04.3", "Bloque C (Física y Auditoría)", "Geometría 2D (OKR)", "Prerregistrada (Holm)",
        "¿La segmentación puramente física por huecos en cm (k=2.0, sin etiquetas humanas) replica las tendencias monótonas intra-grupo?",
        f"{x['n_sig_p005']}/{x['n_quipus_elegibles']} ({x['tasa_obs']:.1%}) quipus con p<0.05 vs {x['exp_p005']} esperados",
        f"p={x['p']:.2e}", f"p_Holm={x['p_holm']:.2e}",
        "CONFIRMADO" if (x["p_holm"] is not None and x["p_holm"] < 0.05) else "NEGATIVO",
        "P04_cielab_y_geometria_2d.md", "analisis/38_bloque_C/resultados_P04.json",
        "HALLAZGO NUEVO: validación física independiente de la segmentación en grupos")

    x = by(p4, "P04.4")
    add("P04.4", "Bloque C (Física y Auditoría)", "Geometría 2D (OKR)", "Prerregistrada (Holm)",
        "¿Los quipus aritméticamente enlazados comparten 'mano física' 2D independiente del valor (estratificado por sitio×capturista)?",
        f"dist media enlazados={x['dist_media_enlazados']:.2f} vs no-enlazados={x['dist_media_no_enlazados']:.2f} (n={x['n_pares_enlazados']} pares en 3 estratos)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NEGATIVO",
        "P04_cielab_y_geometria_2d.md", "analisis/38_bloque_C/resultados_P04.json",
        "nuevo control estratificado sin circularidad por valor")

    d45 = p4["descriptivo_D04_5"]
    add("D04.5", "Bloque C (Física y Auditoría)", "Auditoría de confusión OKR", "Descriptiva (alerta)",
        "PERMANOVA de varianza geométrica 2D: sitio arqueológico vs capturista (CREATED_BY) vs museo",
        f"R²_created_by={d45['R2_created_by']:.3f} > R²_sitio={d45['R2_sitio']:.3f}; R²_museo={d45['R2_museo']:.3f} (n={d45['n_quipus']})",
        "—", "—", "ALERTA DE CONFUSIÓN",
        "P04_cielab_y_geometria_2d.md", "analisis/38_bloque_C/resultados_P04.json",
        "advertencia metodológica crítica para modelos ML sobre geometría OKR")

    # --- P05 (etiquetas exactas del protocolo P05 §2) ---
    x = by(p5, "P05.1")
    add("P05.1", "Bloque C (Auditoría 2026)", "khipu-rv-reproducibility (2026)", "Protocolo congelado SHA-256 (Holm)",
        "¿Sobrevive la entropía de transiciones R/V a un nulo que preserva longitudes de racha y sin el corte arbitrario Top-100?",
        f"Fisher-Yates: {x['cohorte_27']['q_fy_lt005']}/27 y {x['cohorte_completa_sin_top100']['q_fy_lt005']}/39 q<0.05; bajo nulo de rachas: 0/27 y 0/39 q<0.05",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "FRÁGIL A RACHAS",
        "P05_auditoria_2026.md", "analisis/38_bloque_C/resultados_P05.json",
        "auditoría: señal colapsa a 0/39 bajo nulo de rachas (etiqueta exacta P05)")

    x = by(p5, "P05.2")
    add("P05.2", "Bloque C (Auditoría 2026)", "Khipu-ML / Contreras (2026)", "Protocolo congelado SHA-256 (Holm)",
        "¿Sobrevive la firma de torsión imperial (S vs Z) al excluir quipus con >50 % U y evaluar con CV agrupada por sitio?",
        f"Sin >50% U (n={x['n_quipus_sin_U']}): frac_S imperial={x['frac_S_imperiales']:.1%} < otros={x['frac_S_otros']:.1%}; F1 cae de {x['f1_estratificado_sin_U']:.3f} a {x['f1_agrupado_por_sitio_sin_U']:.3f}",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "INFLADO POR SESGO U / FUGA",
        "P05_auditoria_2026.md", "analisis/38_bloque_C/resultados_P05.json",
        "auditoría: colapso en CV agrupada por sitio (etiqueta exacta P05)")

    x = by(p5, "P05.3")
    add("P05.3", "Bloque C (Auditoría 2026)", "Khipu-ML Santa Valley (2026)", "Protocolo congelado SHA-256 (Holm)",
        "¿Es OKR una fuente independiente de collca.db en el Santa, y es rara la firma '5 puros + 1 mixto'?",
        f"Concordancia OKR vs collca.db = {x['concordancia_OKR_vs_collca_Santa']:.1%} (100 % misma fuente); tasa base en otros sitios = {x['tasa_base_5puros_1mixto']:.1%}",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "NO INDEPENDIENTE (MISMA FUENTE)",
        "P05_auditoria_2026.md", "analisis/38_bloque_C/resultados_P05.json",
        "auditoría: pseudorreplicación entre bases espejadas (etiqueta exacta P05)")

    x = by(p5, "P05.4")
    add("P05.4", "Bloque C (Auditoría 2026)", "K-CAT color×magnitud (2026)", "Protocolo congelado SHA-256 (Holm)",
        "¿El Kruskal-Wallis p=3.6e-267 de color×magnitud refleja un léxico global o pseudorreplicación + clave local?",
        f"H ingenuo={x['kw_ingenuo_H']} (p={x['kw_ingenuo_p']:.1e}); clave local R²={x['R2_clave_local_intra_quipu']:.1%} vs etiqueta global R²={x['R2_etiqueta_global_obs']:.2%} (<2 %)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "PSEUDORREPLICACIÓN Y CLAVE LOCAL",
        "P05_auditoria_2026.md", "analisis/38_bloque_C/resultados_P05.json",
        "auditoría: 15× más varianza local que global (etiqueta exacta P05)")

    x = by(p5, "P05.5")
    add("P05.5", "Bloque C (Auditoría 2026)", "K-CAT padre = Σ hijos (2026)", "Protocolo congelado SHA-256 (Holm)",
        "¿La igualdad padre = Σ subsidiarias supera el nulo intra-quipu (permutación de subsidiarias)?",
        f"{x['obs_exactos']}/{x['n_colgantes_ge2subs']} ({x['tasa_obs']:.2%}) vs {x['nulo_medio']} ({x['tasa_nula']:.2%}) nulo; 0 quipus individuales pasan BH",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "SEÑAL REAL (AGREGADA)",
        "P05_auditoria_2026.md", "analisis/38_bloque_C/resultados_P05.json",
        "réplica positiva a nivel agregado, sin potencia quipu por quipu")

    x = by(p5, "P05.6")
    add("P05.6", "Bloque C (Auditoría 2026)", "Zenil & Uthamacumaran (2026)", "Protocolo congelado SHA-256 (Holm)",
        "¿La similitud algorítmica padre-hijo sobrevive a un re-cableado estricto que preserva (quipu, grupo, magnitud)?",
        f"AUC distal replicado={x['auc_rol_distal_holdout']:.3f}; nulo (fibra/torsión) z={x['rewiring_b1_quipu_fibra_torsion']['z']}, p=0.002 -> nulo (grupo/magnitud) z={x['rewiring_b2_quipu_grupo_magnitud']['z']}",
        f"p={x['p']}", f"p_Holm={x['p_holm']}", "EXPLICADO POR ESCALA LOCAL",
        "P05_auditoria_2026.md", "analisis/38_bloque_C/resultados_P05.json",
        "auditoría: aísla el escalado decimal local como mecanismo")

    # --- P06 ---
    x = by(p6, "P06.1")
    add("P06.1", "Bloque D (Torneo Colonial)", "Corpus Colonial Ampliado", "Prerregistrada (Holm)",
        "¿Son separables los géneros fiscales coloniales bajo LODO y bajo Leave-One-Source-Out (LOSO) sin aprender autor?",
        f"n={x['n_items']} ítems en {x['n_tablas']} tablas; LODO bAcc={x['balanced_acc_LODO']:.3f} (p={x['p_LODO']}); LOSO bAcc={x['balanced_acc_LOSO']:.3f} (p={x['p_LOSO']})",
        f"p={x['p']}", f"p_Holm={x['p_holm']}",
        "CONFIRMADO" if x["veredicto"] == "SEPARABLES" else "NEGATIVO",
        "P06_torneo_colonial_generativo.md", "analisis/39_bloque_D/resultados_P06.json",
        "torneo generativo multi-fuente con control LOSO")

    x = by(p6, "P06.2")
    dc = x["detalle_controles"]
    c_str = ", ".join(f"{k}:{v['hits']}/{v['n']}({v['acc']:.0%})" for k, v in dc.items())
    add("P06.2", "Bloque D (Torneo Colonial)", "Controles positivos no circulares", "Prerregistrada (Holm)",
        "¿El modelo entrenado solo en textos coloniales acierta los 3 controles cerrados (ASG, PAD Santa, TAL OOD)?",
        f"acierto medio={x['acierto_medio_3_controles']:.1%} ({c_str})",
        f"p={x['p']}", f"p_Holm={x['p_holm']}",
        "CONFIRMADO" if x["veredicto"] == "CONTROLES_CONFIRMADOS" else "NEGATIVO",
        "P06_torneo_colonial_generativo.md", "analisis/39_bloque_D/resultados_P06.json",
        "controles no circulares cerrados antes del hash")

    x = by(p6, "P06.3")
    add("P06.3", "Bloque D (Torneo Colonial)", "Frontera 180 quipus + FPR", "Prerregistrada (Holm)",
        "¿Asigna el modelo generativo la frontera de 180 quipus con FPR empírica < 5 % en 1,000 sintéticos?",
        f"{x['n_asignados_post070_chi005']}/{x['n_frontera_ge10']} ({x['tasa_asignada_frontera']:.1%}) asignados vs FPR sintética={x['FPR_sinteticos_1000']:.1%}",
        f"p={x['p']}", f"p_Holm={x['p_holm']}",
        "APOYADO" if x["veredicto"] == "APOYADO" else "NEGATIVO / FPR ALTA",
        "P06_torneo_colonial_generativo.md", "analisis/39_bloque_D/resultados_P06.json",
        "calibración abierta con rechazo OOD y FPR en 1,000 sintéticos")

    x = by(p6, "P06.4")
    add("P06.4", "Bloque D (Torneo Colonial)", "Predicción #17 (sin Bambamarca)", "Protocolo congelado SHA-256 (Holm)",
        "¿Descienden sistemáticamente de mayor a menor las listas coloniales de >=7 unidades (excluyendo Bambamarca)?",
        f"{x['n_listas_ge7_sin_Bambamarca']} listas independientes; mediana rho={x['mediana_rho']:+.4f} (no cruza umbral binario congelado < −0.30; nota: 6/8 negativas, p_Holm={x['p_holm']}), mediana CV={x['mediana_cv']:.3f}; 0/8 igualan a UR278 en pendiente (−0.73) ni planitud (CV=0.173)",
        f"p={x['p']}", f"p_Holm={x['p_holm']}",
        "CONFIRMA PREDICCIÓN #17 (REGLA BINARIA P06.4)" if x["veredicto"] == "ORDEN_DE_PRESTIGIO_CONFIRMA_P17" else "DESCENSO SISTEMÁTICO",
        "P06_torneo_colonial_generativo.md", "analisis/39_bloque_D/resultados_P06.json",
        "regla binaria exacta P06.4 cumplida sin mover umbrales, por un margen de 0.006 (med_rho=-0.2939 >= -0.30); con 6/8 listas negativas, el ensayo lo trata como resultado ambiguo")

    build_bloque_e(add)
    build_bloque_f(add)
    return entries


def holm(pvals, m=None):
    """Holm step-down; pvals: dict id -> p. Devuelve dict id -> p_Holm (monótono, tope 1)."""
    m = m or len(pvals)
    out, rmax = {}, 0.0
    for i, (k, p) in enumerate(sorted(pvals.items(), key=lambda kv: kv[1])):
        rmax = max(rmax, min(1.0, (m - i) * p))
        out[k] = round(rmax, 4)
    return out


def build_bloque_e(add):
    B = "Bloque E (Plantillas y Auditoría Equal Sums)"
    d40, d41, d42 = AN / "40_copias_plantilla", AN / "41_auditoria_equal_sums", AN / "42_plantillas_intra_archivo"
    p7 = load_json(d40 / "resultados_P07.json")
    f1 = load_json(d42 / "F1.json")
    f2 = load_json(d42 / "F2_resumen.json")
    e3 = load_json(d42 / "E3_clasificacion_resumen.json")
    ax7 = load_json(d42 / "anexo_posthoc_P07b.json")
    p8 = load_json(d41 / "resultados_P08.json")
    ax8 = load_json(d41 / "anexo_posthoc_P08.json")
    loc8 = load_json(d41 / "anexo_locales_P08.json")

    # --- P07 (veredicto global congelado §4.2: SIN_POTENCIA + bandera DESCALIBRADO) ---
    ca, cb = p7["cohorte_A"], p7["cohorte_B"]
    add("P07.A", B, "Copias-plantilla: Cohorte A (color)", "Protocolo congelado SHA-256 (BH/BY)",
        "¿Existen pares de quipus del mismo registrador con alineamiento cromático de plantilla por encima de nulos de bloques (búsqueda ciega corpus-wide)?",
        f"{ca['n_quipus']} quipus, m_A={ca['m_A']:,} pares; {ca['n_sig_bh']} pasan q_BH<0.05 y {ca['n_sig_by']} q_BY<0.05; "
        f"bandera {p7['bandera_adicional']} (FWER señuelo B6 3/20) resuelta en P07b B6b-D (4/4 FP = espejos UR1xxx; B6b={f1['B6b_veredicto']})",
        f"min q_BH={min(x['q_BH'] for x in ca['top5']):.3f}", "0 BH / 0 BY",
        "SIN POTENCIA + DESCALIBRADO (RESUELTO EN B6b-D)",
        "P07_copias_plantilla.md", "analisis/40_copias_plantilla/resultados_P07.json",
        "búsqueda ciega sin potencia en L<=15; motiva P07b")
    add("P07.B", B, "Copias-plantilla: Cohorte B (estructura)", "Protocolo congelado SHA-256 (BH/BY)",
        "¿Existen pares de quipus con alineamiento estructural de grupos (plantilla) en todo el corpus por encima de nulos de bloques?",
        f"{cb['n_quipus']} quipus, m_B={cb['m_B']:,} pares; {cb['n_sig_bh']} pasan q_BH<0.05 y {cb['n_sig_by']} q_BY<0.05; control UR118~UR119 no recuperado",
        f"min q_BH={min(x['q_BH'] for x in cb['top5']):.3f}", "0 BH / 0 BY",
        "SIN POTENCIA",
        "P07_copias_plantilla.md", "analisis/40_copias_plantilla/resultados_P07.json",
        "búsqueda ciega sin potencia; motiva P07b")

    # --- P07b (familia Holm m=3; veredicto global §7 nodo 8) ---
    h = f2["holm"]
    h7 = holm({k: h[k]["p"] for k in ("F1a", "F2", "F1b")})
    vf = e3["veredicto_final"]
    glob = f"veredicto global §7: {vf['veredicto'].replace('_', ' ')} (nodo {vf['nodo_arbol_7']}), B6b={f1['B6b_veredicto']}"
    x, c1 = f1["F1a"]["primario"], ax7["C1"]
    add("P07b.F1a", B, "Plantillas intra-archivo (F1a)", "Protocolo congelado SHA-256 (Holm m=3)",
        "¿Hay exceso de similitud de plantilla intra-archivo frente a inter-archivo (estratificado)?",
        f"T={x['T']:+.4f}, p={x['p']:.4f} (umbral Holm paso 1 = 0.0167); post-hoc C1 sin alfa: sin Incahuasi p={c1['a_sin_incahuasi']['p']:.3f}, "
        f"sin z degenerados p={c1['b_sin_z_degenerados']['p']:.4f}, sin ambos p={c1['c_ambas']['p']:.3f}; {glob}",
        f"p={x['p']:.4f}", f"p_Holm={h7['F1a']}",
        "NEGATIVO (NOMINAL EXPLICADO POR INCAHUASI)",
        "P07b_plantillas_intra_archivo.md", "analisis/42_plantillas_intra_archivo/F1.json",
        "señal nominal sostenida por las unidades LOTE de Incahuasi (anexo C1)")
    x = f1["F1b"]
    add("P07b.F1b", B, "Plantillas intra-archivo (F1b)", "Protocolo congelado SHA-256 (Holm m=3)",
        "¿Muestran los pares intra-archivo no-copia la firma agregada de «censo actualizado» (valores correlacionados no idénticos)?",
        f"tau_b={x['tau']:+.4f} (A: {x['por_cohorte']['A']['tau']:+.4f}, n={x['por_cohorte']['A']['n']}; B: {x['por_cohorte']['B']['tau']:+.4f}, n={x['por_cohorte']['B']['n']}); {glob}",
        f"p={x['p']:.3f}", f"p_Holm={h7['F1b']}",
        "NEGATIVO",
        "P07b_plantillas_intra_archivo.md", "analisis/42_plantillas_intra_archivo/F1.json",
        "sin firma de censo actualizado")
    rep = vf["pares_replica_umbral_rango1"]
    ficha = next(fc for fc in e3["fichas"] if fc["role"] == "REPLICACION_ALCANZA_LOTE")
    add("P07b.F2", B, "Plantillas intra-archivo (F2)", "Protocolo congelado SHA-256 (Holm m=3)",
        "¿Hay pares nuevos intra-archivo con plantilla significativa (Simes ponderado, anti-circularidad B6)?",
        f"m_F2={f2['m_F2']:,}; Simes ponderado p={f2['p_F2']:.3f}; {f2['n_rechazados_BH_w']} nuevos BH/BY; "
        f"replicación exploratoria {ficha['par']} p={ficha['p_real']:.2e} alcanza umbral rango 1 {ficha['nivel']} ({len(rep)} par); {glob}",
        f"p={f2['p_F2']:.3f}", f"p_Holm={h7['F2']}",
        "SOLO REPLICACIÓN EXPLORATORIA",
        "P07b_plantillas_intra_archivo.md", "analisis/42_plantillas_intra_archivo/F2_resumen.json",
        "0 pares nuevos; solo replica UR053A~UR053C de P07")

    # --- P08 (familia Holm m=8; B13: p := 1 en pruebas NO_VALIDADO por CPS) ---
    a1, a2, a3 = p8["P08_1"], p8["P08_2_KH0326"], p8["P08_3_KH0696"]
    a4, a5, a6 = p8["P08_4_gradiente"], p8["P08_5_RV_y_blanco"], p8["P08_6_taxonomia"]
    sc, k6 = ax8["pps_ips_sin_cps"], ax8["kh0326_pps_only"]
    raw = {"P08.1a": a1["p_1a_M2"], "P08.1b": a1["p_1b_M2"], "P08.2": a2["p_primario"], "P08.3": a3["p_LEE"],
           "P08.4": a4["p_M1"], "P08.5a": a5["p_5a"], "P08.5b": a5["p_5b"], "P08.6": a6["p_6"]}
    no_validado = {"P08.1a", "P08.2", "P08.5a", "P08.5b", "P08.6"}
    h8 = holm({k: 1.0 if k in no_validado else v for k, v in raw.items()}, m=8)
    pd = a1["poisson_diag"]
    P8 = ("P08_auditoria_equal_sums.md", "analisis/41_auditoria_equal_sums/resultados_P08.json")
    nov = "auditoría Khosla & Da Fieno Delucchi (nov. 2026)"

    def add8(tid, dom, preg, est, ver, nota):
        add(tid, B, dom, "Protocolo congelado SHA-256 (Holm m=8, B13)", preg, est,
            f"p={raw[tid]:.4f}", f"p_Holm={h8[tid]}", ver, *P8, f"{nov}: {nota}")

    add8("P08.1a", "Equal Sums: prevalencia global",
         "¿La prevalencia global de Equal Sums (~28 % de quipus) y el factor «368× sobre Poisson» exceden nulos de permutación calibrados?",
         f"{a1['obs_tot']:,} obs vs M2={a1['E_M2_tot']:,.1f} ({a1['frac_azar_M2']:.1%} azar); Poisson subestima M2 {pd['underestimation_vs_M2']}×; "
         f"sin CPS: {sc['obs_tot']:,} vs M2={sc['E_M2']:,.1f} (p={sc['p_M2_sup']:.3f}), M_IG={sc['E_M_IG']:,.1f} (p={sc['p_M_IG']:.3f})",
         "NO VALIDADO (CPS) / NEGATIVO SIN CPS", "el «368×» es artefacto del nulo Poisson")
    add8("P08.1b", "Equal Sums: locales y caros (PPS)",
         "¿Hay exceso de Equal Sums locales (tramos adyacentes) y caros (S>=100, solo PPS)?",
         f"{a1['obs_local_exp']} obs vs M2={a1['E_M2_loc']} ({a1['obs_local_exp']/a1['E_M2_loc']:.1f}×); frente a M_IG (anexo C5, con filtro) p={loc8['pps_local']['PPS_local_con_filtro_KFG']['S>=100']['p_M_IG']:.3f}",
         "NEGATIVO (TOTALIZACIÓN DE GRUPO EN M_IG)", "exceso nominal absorbido por totalización de grupo")
    add8("P08.2", "Equal Sums: KH0326/UR090",
         "¿Excede KH0326.xlsx (UR090) sus Equal Sums esperados bajo nulos intra-quipu?",
         f"{a2['obs_tot']} obs vs M2={a2['E_null']['M2']:.2f}; solo PPS: M2={k6['E_null']['M2']:.2f} (p={k6['p_null']['M2']:.3f}), M3c={k6['E_null']['M3c']:.2f} (p={k6['p_null']['M3c']:.3f})",
         "NO VALIDADO (CPS) / NEGATIVO SOLO PPS", "caso emblemático sin exceso")
    add8("P08.3", "Equal Sums: clase DE (KH0696)",
         "¿Es excepcional la clase DE de KH0696 tras corregir por efecto de búsqueda (LEE) en el corpus?",
         f"local (descriptivo post hoc): p_DE(M2)={a3['kh0696_specific']['p_DE_M2']}; corpus (690): {a3['obs_de_690']} obs vs M2={a3['E_de_690_M2']} (LEE p={a3['p_LEE']:.3f}); corte C=L+R al azar en {a3['tautologia_C_eq_LR']['pct_exists_C68_and_LK_RK_13']} %",
         "NEGATIVO (LEE) / G4–G5 LOCAL GENUINO", "bloque g4–g5 respaldado físicamente (lazo p32), no excepcional en el corpus")
    add8("P08.4", "Equal Sums: gradiente centro-afuera",
         "¿Sobrevive el gradiente centro-afuera (rho≈-0.64) al estratificar por número de sumandos k?",
         f"rho sin estratificar={a4['obs_pooled_unstrat']:+.3f}; estratificado por k: {a4['obs_kh_strat']:+.3f} vs M1 {a4['E_M1_kh_strat']:+.3f} (IC95 [{a4['ci95_kh_strat'][0]:+.3f}, {a4['ci95_kh_strat'][1]:+.3f}])",
         "REFUTADO (PARADOJA DE SIMPSON)", "gradiente creado por mezcla de k")
    add8("P08.5a", "Equal Sums: uniones mixtas R/V",
         "¿Se asocian los Equal Sums a uniones mixtas R/V ajustando por tamaño y registrador?",
         f"beta={a5['beta_rv_obs']:+.3f} vs M1 {a5['E_beta_rv_M1']:+.3f}; sin CPS: beta={sc['rv_beta_obs']:+.3f} vs {sc['rv_E_beta_M1']:+.3f} (p={sc['rv_p_M1']:.3f})",
         "NO VALIDADO (CPS) / NEGATIVO SIN CPS", "sin asociación R/V")
    add8("P08.5b", "Equal Sums: predominio blanco (W)",
         "¿Predomina el color blanco (W) en las cuerdas suma frente a M2_pos?",
         f"{a5['white_es_obs']:.1%} vs M2_pos {a5['white_M2_pos']:.1%}; sin CPS: {sc['white_obs']:.1%} vs {sc['white_E_M2_pos']:.1%} (p={sc['white_p_M2_pos']:.3f} nominal)",
         "NO VALIDADO (CPS) / NEGATIVO HOLM", "nominal sin CPS, no sobrevive Holm")
    add8("P08.6", "Equal Sums: taxonomía arquitectónica",
         "¿Es la taxonomía de 5 clases de grafos (Waterfall, Pyramid…) distinta de la que produce el azar (M2)?",
         f"MAD={a6['tvd_obs']} vs M2 {a6['E_tvd_M2']}; M2 a 0.6–3.1 pp de nuestra reimplementación y 0.7–4.3 pp de KFG publicado (grafo incluye CPS)",
         "NO VALIDADO (CPS) / NEGATIVO", "taxonomía reproducida por azar")

    sf = loc8["pps_local"]["PPS_local_sin_filtro (incluye intra-grupo)"]
    det = "; ".join(f"{s}: {v['obs']} vs M_IG {v['E_M_IG']:.2f} (p={v['p_M_IG']:.3f}), vs M2 p={v['p_M2']:.3f}" for s, v in sf.items())
    add("D08.7", B, "Equal Sums locales sin filtro (anexo C5)", "Descriptiva / post hoc (sin alfa)",
        "¿Aparecen Equal Sums locales en exceso al quitar el post-filtro inter-grupo KFG, frente a M2 y M_IG?",
        det, "—", "—", "DESCRIPTIVO (TOTALIZACIÓN UNILATERAL)",
        "P08_auditoria_equal_sums.md", "analisis/41_auditoria_equal_sums/anexo_locales_P08.json",
        "exceso sobre M2 desaparece frente a M_IG; P08b demuestra que los 3 casos caros son cuerdas T")

    # --- P08b (familia Holm m=5 + anexo forense post-hoc T→p en KFG) ---
    d43 = AN / "43_totalizacion_singleton"
    p8b = load_json(d43 / "resultados_P08b.json")
    ax8b = load_json(d43 / "anexo_posthoc_T_P08b.json")
    hm8b = {x["test"]: x for x in p8b["holm"]}
    P8B = ("P08b_totalizacion_singleton_y_grupos.md", "analisis/43_totalizacion_singleton/resultados_P08b.json")
    b1, b2, b3, b4, b5 = p8b["P08b.1"], p8b["P08b.2"], p8b["P08b.3"], p8b["P08b.4"], p8b["P08b.5"]
    pp = ax8b["P08b1_estratificado"]["sin_T_estricto_sin_M_PENDANT_P_PURO"]
    tp = ax8b["P08b1_estratificado"]["solo_TOP_CORD_T_estricto"]
    p5p = ax8b["P08b5_solo_PENDANT_P_PURO"]

    add("P08b.1", B, "Singletons: prevalencia totalizadora", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Totalizan los singletons (grupos de 1 cuerda) al grupo adyacente por encima de M2 y M_grp (excluyendo motivadores)?",
        f"Congelado: {b1['T_obs']}/{b1['N']} vs M2={b1['M2']['E']:.2f}, M_grp={b1['M_grp']['E']:.2f} (3.71×). "
        f"Auditoría post-hoc OKR/KFG: {tp['T_obs']}/{b1['T_obs']} (89.6 %) son cuerdas superiores T + 1 marcadora M; "
        f"en {pp['N']} colgantes puros: {pp['T_obs']}/{pp['N']} vs M_grp={pp['E_M_grp']:.2f} (p={pp['p_M_grp']:.4f}, R1 incumplido)",
        f"p={hm8b['P08b.1']['p']:.4f}", f"p_Holm={hm8b['P08b.1']['p_holm']:.4f}",
        "FUGA T EN KFG (CONGELADO: CONFIRMADO / P PURO: NEGATIVO)",
        *P8B, "veredicto congelado invalidado en lectura de colgantes por fuga T→p en KFG (anexo §8)")

    add("P08b.2", B, "Singletons: dirección de lectura", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Existe una dirección de lectura preferente (grupo izquierdo vs derecho) al permutar signos por quipu?",
        f"T2=+{b2['T2']} en Q2={b2['Q2']} ({b2['aciertos_solo_izq']} izq vs {b2['aciertos_solo_der']} der); "
        f"10/13 derechos vienen de UR118/UR119 (Paracas, cuerdas T reales)",
        f"p={hm8b['P08b.2']['p']:.4f}", f"p_Holm={hm8b['P08b.2']['p_holm']:.4f}",
        "NEGATIVO", *P8B, "heterogeneidad entre quipus; revela bidireccionalidad de cuerdas T")

    add("P08b.3", B, "Singletons: acumulado multigrupo (k=2..6)", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Se generaliza la totalización acumulada de varios grupos (patrón KH0696) al corpus?",
        f"{b3['T_obs']}/{b3['N']} vs M2={b3['M2']['E']:.2f}, M_grp={b3['M_grp']['E']:.2f} (M_grp_estr p={b3['M_grp_estr']['p']:.3f})",
        f"p={hm8b['P08b.3']['p']:.4f}", f"p_Holm={hm8b['P08b.3']['p_holm']:.4f}",
        "NEGATIVO", *P8B, "no supera Holm; además KH0696 p32 es cuerda recolectora ('Loop thru P33-p38')")

    add("P08b.4", B, "Singletons: marcaje cromático", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Llevan color distinto al grupo de referencia los singletons sumadores frente a los no sumadores?",
        f"T4={b4['T4']}/{b4['sumadores_en_informativos']} ({b4['tasa_X_sumadores']:.1%}) vs {b4['tasa_X_no_sumadores']:.1%} no-sumadores (E={b4['E']:.2f}, {b4['quipus_informativos']} quipus)",
        f"p={hm8b['P08b.4']['p']:.4f}", f"p_Holm={hm8b['P08b.4']['p_holm']:.4f}",
        "NEGATIVO", *P8B, "sin marcaje diferencial por color, blanco W ni unión R/V")

    add("P08b.5", B, "Singletons: catálogo por quipu (Tarone+BH)", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Qué quipus individuales superan BH (q<0.05) en totalización por singletons?",
        f"Congelado: K={b5['K']}, 7 quipus BH ({', '.join(b5['catalogo_BH_q_lt_005'])}). "
        f"Post-hoc OKR/KFG: 7/7 (39/39 aciertos) son cuerdas T; en colgantes puros K={p5p['K_pure']}, p_Simes={p5p['p_Simes_pure']:.3f}, {p5p['n_confirmados_BH_lt_005']} confirmados",
        f"p={hm8b['P08b.5']['p']:.4f}", f"p_Holm={hm8b['P08b.5']['p_holm']:.4f}",
        "FUGA T EN KFG (CONGELADO: 7 QUIPUS / P PURO: 0)",
        *P8B, "todos los confirmados son quipus con cuerdas superiores T")

    dt = ax8b["duplicacion_maestro"]["tipo_t_okr_rescate"]
    dm = ax8b["duplicacion_maestro"]["tipo_m_okr_rescate"]
    mpb = p8b["mapa_5"]["global"]["borde"]
    dirT = ax8b["direccionalidad_TOP_CORD_T_conf"]
    add("D08b.6", B, "Mapa 3 convenciones + higiene KFG/OKR (anexo §8)", "Descriptiva / post hoc (alerta)",
        "Comparación de cuerda superior T, singleton y borde intra-grupo (689 quipus) + auditoría forense T→p en KFG",
        f"Borde intra-grupo: {mpb['instancias']}/{mpb['candidatos']:,} vs E={mpb['E_M2']:.2f} ({mpb['razon']:.2f}× = azar). "
        f"Duplicación maestro: {dt['coincide_solo_valor']}/{dt['total_filas']} tipo='t' ({dt['coincide_grupo_valor_o_valor_largo']} estrictos en {dt['quipus_con_duplicado_estricto']} quipus) y {dm['coincide_valor_y_largo']}/{dm['total_filas']} tipo='m'. "
        f"T bidireccional: {dirT['hits_izq']} izq (g-1) vs {dirT['hits_der']} der (g+1: UR118=6, UR119=4, UR166=2, QU009=1)",
        "—", "—", "ALERTA DE ESQUEMA + BIDIRECCIONALIDAD T",
        "P08b_totalizacion_singleton_y_grupos.md", "analisis/43_totalizacion_singleton/anexo_posthoc_T_P08b.json",
        "explica P08b y los 3 locales de P08; borde intra-grupo es nulo; T opera en ambas direcciones")


def build_bloque_f(add):
    B = "Bloque F (Microcodificación OKR, Matrices/T y Enlaces Inter-quipu)"
    d44 = AN / "44_microcodificacion_fisica"
    d45 = AN / "45_contabilidad_matricial_y_T"
    d46 = AN / "46_enlaces_aritmeticos_archivo"
    p9 = load_json(d44 / "resultados_P09.json")
    ax9 = load_json(d44 / "anexo_posthoc_P09.json")
    p10 = load_json(d45 / "resultados_P10.json")
    ax10 = load_json(d45 / "anexo_posthoc_P10.json")
    p11 = load_json(d46 / "resultados_P11.json")
    ax11 = load_json(d46 / "anexo_posthoc_P11.json")

    # --- P09 (familia Holm m=5 + anexo post-hoc literal P09.4 y descomposición S/L) ---
    hm9 = {x["test"]: x for x in p9["holm"]}
    P9 = ("P09_microcodificacion_fisica_okr.md", "analisis/44_microcodificacion_fisica/resultados_P09.json")
    r91, r92, r93, r94, r95 = p9["P09.1"], p9["P09.2"], p9["P09.3"], p9["P09.4"], p9["P09.5"]
    lit94 = ax9["hallazgo_desviacion_P09_4_literal"]
    for94 = ax9["P09_4_forense_intra_padre"]
    dec92 = ax9["P09_2_descomposicion_mecanica_SL"]

    add("P09.1", B, "Microcodificación OKR: S/Z × R/V (Urton 2003)", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Asocia la dirección de nudo S/Z con la atadura R/V intra-grupo físico (CONTROLANDO autocorrelación de grupo)?",
        f"Intra-grupo: Δ={r91['T_obs']:+.4f} en K={r91['n_quipus']} ({r91['n_estratos']} estratos, {r91['n_cuerdas']} cuerdas), LORO sin katie invierte signo (-0.0267); "
        f"en contraste, permutación libre intra-quipu infla a Δ={r91['sens_libre_intra_quipu']['T_obs']:+.4f} (p={r91['sens_libre_intra_quipu']['p']:.4f}) por autocorrelación entre grupos",
        f"p={hm9['P09.1']['p']:.4f}", f"p_Holm={hm9['P09.1']['p_holm']:.4f}",
        "NEGATIVO", *P9, "refuta asociación binaria S/Z×R/V intra-grupo (paralelo exacto a P05.1)")

    add("P09.2", B, "Microcodificación OKR: S/Z × magnitud", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Correlaciona la dirección residualizada de nudo S/Z con log(1+valor) intra-grupo × n_nudos_bin en cuerdas intactas?",
        f"Congelado: T={r92['T_obs']:+.4f} (E={r92['E']:+.4f}, K={r92['n_quipus']}). "
        f"Anexo post-hoc: ~78 % es artefacto mecánico de mezcla S/L; al estratificar por firma de tipos colapsa (p_cent={dec92['mas_firma_tipos']['p_centrada']:.3f}; tipo único p={dec92['solo_cuerdas_tipo_unico']['p_centrada']:.3f})",
        f"p={hm9['P09.2']['p']:.4f}", f"p_Holm={hm9['P09.2']['p_holm']:.4f}",
        "NEGATIVO", *P9, "artefacto mecánico de mezcla de tipos S/L desmontado en anexo post-hoc")

    add("P09.3", B, "Microcodificación OKR: S/Z × luminancia L*", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Correlaciona la dirección residualizada de nudo S/Z con la luminancia continua CIE L* intra-grupo?",
        f"T={r93['T_obs']:+.4f} (K={r93['n_quipus']}, {r93['n_cuerdas']} cuerdas); sin blanco W: T={r93['sens_sin_blanco_W']['T_obs']:+.4f} (p={r93['sens_sin_blanco_W']['p']:.3f})",
        f"p={hm9['P09.3']['p']:.4f}", f"p_Holm={hm9['P09.3']['p_holm']:.4f}",
        "NEGATIVO", *P9, "sin acoplamiento entre dirección de nudo y luminancia")

    add("P09.4", B, "Microcodificación OKR: altura subsidiaria × magnitud", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Portan mayores valores las subsidiarias atadas por encima del primer nudo de su padre (estratificado por dígitos del padre)?",
        f"Script congelado (rangos globales): T={r94['T_obs']:+.4f} (E={r94['E']:+.4f}, K={r94['n_quipus']}). "
        f"Auditoría post-hoc (estadístico literal P09 §1): T={lit94['T_literal']:+.4f}, p={lit94['p_literal']:.4f}, Holm={lit94['holm_con_P09_4_literal']['P09.4']:.4f} (LORO min={lit94['loro_min_T']:+.4f}); "
        f"intra-padre ({for94['n_padres']} padres, {for94['n_subs']} subs): mediana {for94['mediana_valor_arriba']} vs {for94['mediana_valor_abajo']}, Δ={for94['delta_logv_medio_por_padre']:+.3f} (FE control longitud={for94['fe_padre_beta_control_long']:+.3f})",
        f"p={hm9['P09.4']['p']:.4f}", f"p_Holm={hm9['P09.4']['p_holm']:.4f} (literal: {lit94['holm_con_P09_4_literal']['P09.4']:.4f})",
        "APOYADO (AUDITORÍA POST HOC / ESTADÍSTICO LITERAL)",
        "P09_microcodificacion_fisica_okr.md", "analisis/44_microcodificacion_fisica/resultados_P09.json; anexo_posthoc_P09.json",
        "HALLAZGO NUEVO: subsidiarias superiores duplican valor; resiste longitud, ceros y LORO (congelado NEGATIVO por desviación de implementación)")

    add("P09.5", B, "Microcodificación OKR: grosor × magnitud", "Protocolo congelado SHA-256 (Holm m=5)",
        "¿Correlaciona el grosor físico (THICKNESS) con log(1+valor) intra-grupo en cuerdas intactas?",
        f"T={r95['T_obs']:+.4f} (E={r95['E']:+.4f}, K={r95['n_quipus']}); centrada p={ax9['centrado_y_residuos']['tests']['P09.5']['p_centrada']:.3f}, solo positivos p={r95['sens_solo_positivos']['p']:.3f}; incluir rotas infla a p={r95['sens_con_rotas']['p']:.4f}",
        f"p={hm9['P09.5']['p']:.4f}", f"p_Holm={hm9['P09.5']['p_holm']:.4f}",
        "NEGATIVO", *P9, "sin señal en intactas; inclusión de rotas introduce sesgo de preservación")

    d96m = p9["D09.6_mecanica"]["dif_frac_Z_S_menos_L"]
    d97t = p9["D09.7_cambios_mismo_tipo"]["por_tipo"]
    add("D09.6", B, "Diagnósticos OKR: TWIST, cambios S/Z y fibras", "Descriptiva / post hoc",
        "Acoplamiento TWIST×nudo, cambios de dirección del mismo tipo intra-cuerda y corrección del diccionario fiber_dc",
        f"S−L frac_Z={d96m['media']:+.4f} ({d96m['n_quipus']} quipus); {sum(d97t.values())} cambios intra-cuerda ({d97t['S']} S, {d97t['L']} L, {d97t['E']} E); "
        f"corrección fiber_dc: V=vegetal (no camélido), las 43 cuerdas sin nudos de KH0468 son 4 grupos completos de fibra vegetal",
        "—", "—", "DESCRIPTIVO",
        "P09_microcodificacion_fisica_okr.md", "analisis/44_microcodificacion_fisica/resultados_P09.json; anexo_posthoc_P09.json",
        "corrige mapeo de fibras OKR y cuantifica la asimetría S−L")

    # --- P10 (familia Holm m=4 + anexo post-hoc P10.4 y KH0362/KH0405) ---
    hm10 = {x["test"]: x for x in p10["holm"]}
    P10 = ("P10_contabilidad_matricial_y_T.md", "analisis/45_contabilidad_matricial_y_T/resultados_P10.json")
    q1, q2, q3, q4 = p10["P10.1"], p10["P10.2"], p10["P10.3"], p10["P10.4"]
    s104 = ax10["P10_4_sensibilidades_posthoc"]
    c362 = ax10["KH0362_matriz_danada_4x18"]["columnas_intactas"]

    add("P10.1", B, "Contabilidad matricial por columnas (sin S_EXP)", "Protocolo congelado SHA-256 (Holm m=4)",
        "¿Existen nuevas tablas matriciales de totales por columna fuera de los 48 quipus expuestos S_EXP?",
        f"K={q1['K']} quipus (controles S_EXP: KH0049 14/15, KH0134 7/8, QU005 12/19, todos p=2e-5); único candidato BH fuera de S_EXP: KH0362/UR122 (p=0.0001, q_BH=0.0214), "
        f"copia parcial dañada de KH0049/AS38 (Chirinos 2010), recuperada a ciegas en sus {len(c362)} columnas intactas (2283=2283, 2274=2274, 15649 vs 15652)",
        f"p={hm10['P10.1']['p']:.4f}", f"p_Holm={hm10['P10.1']['p_holm']:.4f}",
        "NEGATIVO", *P10, "recuperación ciega de UR122 (copia de KH0049); 0 sistemas matriciales nuevos independientes")

    add("P10.2", B, "Totales codificados por color de Ascher", "Protocolo congelado SHA-256 (Holm m=4)",
        "¿Totalizan por color los grupos extremos de quipus fuera de S_EXP frente a nulos M_col y M2?",
        f"{q2['T_obs']}/{q2['n_extremos']} extremos ({q2['n_quipus']} quipus: KH0052 MB=18, KH0149 G=50) vs E(M_col)={q2['M_col']['E']:.2f}, E(M2)={q2['M2']['E']:.2f}",
        f"p={hm10['P10.2']['p']:.4f}", f"p_Holm={hm10['P10.2']['p_holm']:.4f}",
        "NEGATIVO", *P10, "refuta generalización a escala de corpus de totales por color en extremos")

    add("P10.3", B, "Cuerdas T: extensión P+S (con subsidiarias)", "Protocolo congelado SHA-256 (Holm m=4)",
        "¿Suman las cuerdas superiores T no intercaladas la suma P+S (colgantes + subsidiarias) por encima del azar?",
        f"{q3['T_obs']}/{q3['N']} (solo KH0055 p28=34 y p64=48) vs E(M_grp)={q3['M_grp']['E']:.2f}, E(M2)={q3['M2']['E']:.2f}; conciliados n_T==n_superiores: {q3['sens_nT_eq_nsuperiores']['T_obs']}/{q3['sens_nT_eq_nsuperiores']['N']}",
        f"p={hm10['P10.3']['p']:.4f}", f"p_Holm={hm10['P10.3']['p_holm']:.4f}",
        "NEGATIVO", *P10, "las cuerdas T totalizan colgantes P, no P+S de forma general")

    add("P10.4", B, "Cuerdas T: desajustes |Δd|=1 en Hamming-1", "Protocolo congelado SHA-256 (Holm m=4)",
        "¿Presentan las cuerdas T con desajuste Hamming-1 en base 10 un exceso de diferencias |Δd|=1 (fuera de los 5 quipus expuestos)?",
        f"Congelado: {q4['T_obs_delta1']}/{q4['N_hamming1']} ({q4['tasa_obs']:.1%}) vs E(M_grp)={q4['E_tasa_M_grp']:.1%}. "
        f"Anexo post-hoc: resiste sin 3 artefactos de centenas ({s104['sin_3_artefactos_centenas']['T_obs_delta1']}/{s104['sin_3_artefactos_centenas']['N_hamming1']}, p={s104['sin_3_artefactos_centenas']['p']:.4f}) y sin todo S_EXP ({s104['sin_todo_S_EXP']['T_obs_delta1']}/{s104['sin_todo_S_EXP']['N_hamming1']}, p={s104['sin_todo_S_EXP']['p']:.4f}), "
        f"pero 0 acarreos olvidados (pico en ±1 nudo); errata en copia KFG 2023/2024 de KH0577 p17 (7S=798, ya corregida en KFG abr. 2024)",
        f"p={hm10['P10.4']['p']:.4f}", f"p_Holm={hm10['P10.4']['p_holm']:.4f}",
        "CONFIRMADO",
        "P10_contabilidad_matricial_y_T.md", "analisis/45_contabilidad_matricial_y_T/resultados_P10.json; anexo_posthoc_P10.json",
        "HALLAZGO CONFIRMADO (acotado en anexo): exceso de desajustes ±1 nudo en T fuera de muestra; copia KFG 2023/2024 de KH0577 ya corregida en KFG 2024")

    d105 = p10["D10.5_bidireccionalidad_T"]
    add("D10.5", B, "Bidireccionalidad y jerarquía de cuerdas T", "Descriptiva / post hoc",
        "Distribución por quipu de cuerdas T que totalizan a izquierda, derecha o de forma mixta/jerárquica",
        f"{d105['n_quipus_con_aciertos_exclusivos']} quipus: {d105['quipus_solo_izq']} solo izq, {d105['quipus_solo_der']} solo der (KH0358, KH0359), "
        f"{d105['quipus_mixtos']} mixto (KH0405: p5=g0 izq, p11=g5 der, p20=g6 izq, p26=g11 der + total jerárquico p21=1417=p11+p20)",
        "—", "—", "DESCRIPTIVO",
        "P10_contabilidad_matricial_y_T.md", "analisis/45_contabilidad_matricial_y_T/resultados_P10.json; anexo_posthoc_P10.json",
        "revela arquitectura bidireccional y jerárquica de 2.º nivel en KH0405")

    # --- P11 (familia Holm m=2 + P11.3 exploratorio por regla B4) ---
    hm11 = {x["test"]: x for x in p11["holm"]}
    P11 = ("P11_enlaces_aritmeticos_archivo.md", "analisis/46_enlaces_aritmeticos_archivo/resultados_P11.json")
    top_u = ax11["chequeo_sin_orden_ge50"]["top_5_intra_archivo"][0]

    add("P11.1", B, "Enlaces inter-quipu: sumas de grupo → colgantes", "Protocolo congelado SHA-256 (Holm m=2)",
        "¿Existen transferencias aritméticas monótonas tipo Inkawasi entre pares intra-archivo fuera de Inkawasi/Puruchuco?",
        f"m={p11['P11.1']['m']:,} pares (FPR inter-archivo=0/1 000; controles UR278→UR266 p=5e-5, UR278→UR275 p=3e-4); 0 pares q_BH_w<0.05 (top nominal KH0468↔KH0470 p=0.047); "
        f"anexo sin orden: top {top_u['src']}→{top_u['dst']} p_M2={top_u['p_M2_contencion']:.3f}; cota: ausencia de enlaces k>=7–9 (potencia 76–88 %)",
        f"p={hm11['P11.1']['p']:.4f}", f"p_Holm={hm11['P11.1']['p_holm']:.4f}",
        "NEGATIVO", *P11, "Inkawasi y Puruchuco siguen siendo únicos en enlaces aritméticos inter-quipu")

    add("P11.2", B, "Enlaces inter-quipu: escalamiento proporcional", "Protocolo congelado SHA-256 (Holm m=2)",
        "¿Existen pares intra-archivo con escalamiento proporcional racional r∈{2,3,4,5,10,3/2,4/3,5/4} fuera de copias y controles?",
        f"m={p11['P11.2']['m']:,} pares (FPR inter-archivo=0/1 000; potencia sintética=100 %); 0 pares q_BH_w<0.05 (top nominal KH0240↔KH0252 r=0.5, p=0.0081, q_BH_w=1.0)",
        f"p={hm11['P11.2']['p']:.4f}", f"p_Holm={hm11['P11.2']['p_holm']:.4f}",
        "NEGATIVO", *P11, "descarta escalamientos proporcionales sistemáticos fuera de archivos conocidos")

    add("P11.3", B, "Enlaces inter-quipu: tríos aditivos T=X+Y", "Exploratoria (regla B4 P11)",
        "¿Existen tríos intra-archivo con consolidación aditiva alineada T=X+Y en ventanas contiguas (movida a exploratoria por B4)?",
        f"m={p11['P11.3']['m']:,} tríos (controles reales Inkawasi/Puruchuco no alinean índice-a-índice: obs=1); p_Simes={p11['P11.3']['p_Simes']:.4f}, 0 tríos q_BH<0.05",
        f"p={p11['P11.3']['p_Simes']:.4f}", "fuera de Holm (B4)",
        "NEGATIVO", *P11, "sin consolidación aditiva alineada en 2 326 tríos intra-archivo")


def build_legacy_entries():
    entries = []
    with open(AN / "paquete_revision/tabla_hallazgos.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            hid = r["id"]
            entries.append({
                "id": hid,
                "bloque": "Rondas 1–19 (Paquete de revisión)",
                "dominio": classify_legacy_domain(hid),
                "tipo": "Exploratoria / Verificada (v1)",
                "pregunta": r["hallazgo"],
                "estadistico": r["estadistico"],
                "p_raw": r["p_o_q"],
                "p_corr": r["p_o_q"],
                "veredicto": normalize_legacy_verdict(r["nivel"]),
                "preregistro": "analisis/n_plantillas/predicciones_preregistradas.md" if hid == "C21" else "",
                "sha256": "",
                "fuente": r["archivo_fuente"],
                "novedad": r["nuevo_o_publicado"],
            })
    return entries


HTML_TEMPLATE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Registro Unificado de Pruebas — Lo que suman los quipus (v2.0)</title>
<style>
  :root {
    --bg: #faf8f4; --card: #ffffff; --ink: #1f1e1c; --muted: #66615a;
    --line: #e4ded3; --accent: #7a2e1d; --ok: #1d6b45; --ok-bg: #e8f5ee;
    --warn: #8a5600; --warn-bg: #fdf3dc; --bad: #992424; --bad-bg: #fbeaea;
    --neu: #4a5568; --neu-bg: #edf0f5;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: Georgia, "Times New Roman", serif; background: var(--bg); color: var(--ink); line-height: 1.5; }
  header { background: #1e1a17; color: #f6f1e9; padding: 28px 24px 22px; border-bottom: 4px solid var(--accent); }
  .wrap { max-width: 1260px; margin: 0 auto; padding: 0 20px; }
  h1 { margin: 0 0 6px; font-size: 1.85rem; font-weight: 600; letter-spacing: -0.01em; }
  .sub { margin: 0; color: #cfc6b9; font-family: system-ui, -apple-system, sans-serif; font-size: 0.94rem; }
  .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 20px 0 18px; }
  .stat { background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px; font-family: system-ui, sans-serif; }
  .stat .n { font-size: 1.65rem; font-weight: 700; color: var(--ink); line-height: 1.1; }
  .stat .l { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; margin-top: 4px; }
  .controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 16px; font-family: system-ui, sans-serif; }
  input[type=search], select { padding: 8px 11px; border: 1px solid #cfc7ba; border-radius: 6px; background: #fff; font-size: 0.9rem; color: var(--ink); }
  input[type=search] { flex: 1 1 260px; }
  .pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; font-family: system-ui, sans-serif; }
  .pill { border: 1px solid var(--line); background: #fff; padding: 5px 11px; border-radius: 999px; font-size: 0.8rem; cursor: pointer; color: var(--ink); }
  .pill.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .manifest { background: #fff; border: 1px solid var(--line); border-radius: 8px; padding: 12px 16px; margin-bottom: 18px; font-family: system-ui, sans-serif; font-size: 0.84rem; }
  .manifest summary { cursor: pointer; font-weight: 600; color: var(--accent); }
  .manifest code { font-family: ui-monospace, Consolas, monospace; font-size: 0.76rem; color: #3a342e; word-break: break-all; }
  table { width: 100%; border-collapse: collapse; background: var(--card); border: 1px solid var(--line); border-radius: 8px; overflow: hidden; font-family: system-ui, -apple-system, sans-serif; font-size: 0.86rem; }
  th { background: #f2ece2; text-align: left; padding: 10px 10px; font-weight: 600; font-size: 0.77rem; text-transform: uppercase; letter-spacing: 0.04em; color: #4a433b; border-bottom: 1px solid var(--line); }
  td { padding: 10px 10px; border-bottom: 1px solid #efeae1; vertical-align: top; }
  tr:hover td { background: #fcfaf6; }
  .idcell { font-family: ui-monospace, Consolas, monospace; font-weight: 700; white-space: nowrap; color: var(--accent); }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.73rem; font-weight: 600; white-space: nowrap; }
  .b-ok { background: var(--ok-bg); color: var(--ok); }
  .b-warn { background: var(--warn-bg); color: var(--warn); }
  .b-bad { background: var(--bad-bg); color: var(--bad); }
  .b-neu { background: var(--neu-bg); color: var(--neu); }
  .meta { font-size: 0.76rem; color: var(--muted); margin-top: 4px; }
  .sha { font-family: ui-monospace, Consolas, monospace; font-size: 0.7rem; color: #6e655b; }
  .countbar { font-family: system-ui, sans-serif; font-size: 0.84rem; color: var(--muted); margin-bottom: 8px; }
  footer { margin: 28px 0 40px; text-align: center; font-family: system-ui, sans-serif; font-size: 0.8rem; color: var(--muted); }
</style>
</head>
<body>
<header>
  <div class="wrap">
    <h1>Registro Unificado de Pruebas — <em>Lo que suman los quipus</em> (v2.0)</h1>
    <p class="sub">Auditoría completa y sin conexión de todas las pruebas ejecutadas: positivas, negativas, refutadas, sin potencia y selladas criptográficamente con SHA-256 (Bloques A–E + Rondas 1–19) · <span id="ntot"></span> pruebas.</p>
  </div>
</header>
<div class="wrap">
  <div class="stats" id="stats"></div>

  <details class="manifest">
    <summary>Manifiesto SHA-256 de prerregistros congelados antes de ejecutar código (P01–P08 y artefactos P07b/P08, v1.1 post-equipo-rojo)</summary>
    <div id="manifest-list" style="margin-top:8px"></div>
  </details>

  <div class="controls">
    <input type="search" id="q" placeholder="Buscar por ID (P03.4, P07b.F2, P08.4, I01...), quipu (KH0674, QU005, UR278...), método o palabra...">
    <select id="f-bloque"><option value="">Todos los bloques</option></select>
    <select id="f-tipo"><option value="">Todos los tipos</option></select>
  </div>
  <div class="pills" id="pills"></div>
  <div class="countbar" id="countbar"></div>

  <table>
    <thead>
      <tr>
        <th style="width:76px">ID</th>
        <th style="width:155px">Bloque / Tipo</th>
        <th>Pregunta / Hipótesis</th>
        <th style="width:270px">Estadístico y evidencia</th>
        <th style="width:125px">p / Holm / q</th>
        <th style="width:145px">Veredicto</th>
      </tr>
    </thead>
    <tbody id="tbody"></tbody>
  </table>

  <footer>
    Generado automáticamente por <code>analisis/registro_pruebas/construir_registro.py</code> · Semilla fija <code>20261127</code> · Todas las pruebas negativas se publican con idéntica visibilidad que las positivas.
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const MANIFEST = __MANIFEST_JSON__;

function vClass(v) {
  const s = v.toUpperCase();
  if (s.includes("FUGA T") || s.includes("ALERTA") || s.includes("POTENCIA") || s.includes("NO EJECUTADO") || s.includes("REPLICACIÓN EXPLORATORIA") || s.includes("PROPUESTO")) return "b-warn";
  if (s.includes("CONFIRMADO") || s.includes("ROBUSTO") || s.includes("CONFIRMA PRED") || s.includes("SEÑAL REAL")) return "b-ok";
  if (s.includes("APOYADO")) return "b-ok";
  if (s.includes("REFUTADO") || s.includes("NEGATIVO") || s.includes("RETIRADO") || s.includes("EXPLICADO") || s.includes("FRÁGIL") || s.includes("INFLADO") || s.includes("MISMA FUENTE") || s.includes("CLAVE LOCAL")) return "b-bad";
  return "b-neu";
}
function vGroup(v) {
  const s = v.toUpperCase();
  if (s.includes("FUGA T") || s.includes("ALERTA") || s.includes("POTENCIA") || s.includes("NO EJECUTADO") || s.includes("REPLICACIÓN EXPLORATORIA")) return "Sin potencia / Pendiente";
  if (s.includes("CONFIRMADO") || s.includes("APOYADO") || s.includes("ROBUSTO") || s.includes("CONFIRMA PRED") || s.includes("SEÑAL REAL")) return "Positivo / Apoyado";
  if (s.includes("REFUTADO") || s.includes("NEGATIVO") || s.includes("RETIRADO") || s.includes("EXPLICADO") || s.includes("FRÁGIL") || s.includes("INFLADO") || s.includes("MISMA FUENTE") || s.includes("CLAVE LOCAL")) return "Negativo / Refutado";
  if (s.includes("PROPUESTO")) return "Propuesto";
  return "Descriptivo";
}

// Stats
const tot = DATA.length;
const nPrereg = DATA.filter(d => d.tipo.startsWith("Prerregistrada") || d.tipo.startsWith("Protocolo congelado")).length;
const nPos = DATA.filter(d => vGroup(d.veredicto) === "Positivo / Apoyado").length;
const nNeg = DATA.filter(d => vGroup(d.veredicto) === "Negativo / Refutado").length;
const nLow = DATA.filter(d => vGroup(d.veredicto) === "Sin potencia / Pendiente").length;
const nProp = DATA.filter(d => vGroup(d.veredicto) === "Propuesto").length;
document.getElementById("ntot").textContent = tot;
document.getElementById("stats").innerHTML = [
  [tot, "Pruebas registradas"],
  [nPrereg, "Prerregistradas (SHA-256)"],
  [nPos, "Confirmadas / Apoyadas"],
  [nNeg, "Negativas / Refutadas"],
  [nLow, "Sin potencia / Alertas"],
  [nProp, "Propuestas"]
].map(([n, l]) => `<div class="stat"><div class="n">${n}</div><div class="l">${l}</div></div>`).join("");

document.getElementById("manifest-list").innerHTML = Object.entries(MANIFEST).map(
  ([f, h]) => `<div style="margin:4px 0"><strong>${f}</strong>: <code>${h}</code></div>`
).join("");

// Populate selects
const bloques = [...new Set(DATA.map(d => d.bloque))];
const tipos = [...new Set(DATA.map(d => d.tipo))];
const fb = document.getElementById("f-bloque");
bloques.forEach(b => fb.insertAdjacentHTML("beforeend", `<option value="${b}">${b}</option>`));
const ft = document.getElementById("f-tipo");
tipos.forEach(t => ft.insertAdjacentHTML("beforeend", `<option value="${t}">${t}</option>`));

let activeGroup = "TODOS";
const groups = ["TODOS", "Positivo / Apoyado", "Negativo / Refutado", "Sin potencia / Pendiente", "Propuesto", "Descriptivo"];
const pills = document.getElementById("pills");
function renderPills() {
  pills.innerHTML = groups.map(g => `<button class="pill ${activeGroup===g?'active':''}" data-g="${g}">${g}</button>`).join("");
  pills.querySelectorAll(".pill").forEach(btn => btn.onclick = () => { activeGroup = btn.dataset.g; renderPills(); render(); });
}

function esc(s) {
  return String(s || "").replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
}

function render() {
  const q = document.getElementById("q").value.trim().toLowerCase();
  const b = fb.value;
  const t = ft.value;
  const rows = DATA.filter(d => {
    if (b && d.bloque !== b) return false;
    if (t && d.tipo !== t) return false;
    if (activeGroup !== "TODOS" && vGroup(d.veredicto) !== activeGroup) return false;
    if (q) {
      const hay = `${d.id} ${d.bloque} ${d.dominio} ${d.pregunta} ${d.estadistico} ${d.veredicto} ${d.fuente} ${d.novedad}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
  document.getElementById("countbar").textContent = `Mostrando ${rows.length} de ${DATA.length} pruebas.`;
  document.getElementById("tbody").innerHTML = rows.map(d => `
    <tr>
      <td class="idcell">${esc(d.id)}</td>
      <td>
        <div><strong>${esc(d.dominio)}</strong></div>
        <div class="meta">${esc(d.bloque)} · ${esc(d.tipo)}</div>
      </td>
      <td>
        <div>${esc(d.pregunta)}</div>
        <div class="meta">${esc(d.novedad)} · <code>${esc(d.fuente)}</code></div>
        ${d.sha256 ? `<div class="sha">SHA-256: ${d.sha256.slice(0, 16)}… (${esc(d.preregistro)})</div>` : ""}
      </td>
      <td>${esc(d.estadistico)}</td>
      <td>
        <div>${esc(d.p_corr || d.p_raw || "—")}</div>
        ${d.p_raw && d.p_corr && d.p_raw !== d.p_corr ? `<div class="meta">${esc(d.p_raw)}</div>` : ""}
      </td>
      <td><span class="badge ${vClass(d.veredicto)}">${esc(d.veredicto)}</span></td>
    </tr>
  `).join("");
}

document.getElementById("q").addEventListener("input", render);
fb.addEventListener("change", render);
ft.addEventListener("change", render);
renderPills();
render();
</script>
</body>
</html>
"""


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    new_entries = build_new_entries(manifest)
    legacy_entries = build_legacy_entries()
    all_entries = new_entries + legacy_entries

    # JSON
    out_json = {
        "version": "2.0",
        "semilla": 20261127,
        "total_pruebas": len(all_entries),
        "nuevas_v2": len(new_entries),
        "historicas_v1": len(legacy_entries),
        "manifiesto_sha256": manifest,
        "conteo_veredictos": dict(Counter(e["veredicto"] for e in all_entries)),
        "pruebas": all_entries,
    }
    (DIR / "test_register.json").write_text(json.dumps(out_json, indent=2, ensure_ascii=False), encoding="utf-8")

    # CSV
    fields = ["id", "bloque", "dominio", "tipo", "pregunta", "estadistico", "p_raw", "p_corr",
              "veredicto", "preregistro", "sha256", "fuente", "novedad"]
    with open(DIR / "test_register.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(all_entries)

    # Offline searchable HTML
    html = HTML_TEMPLATE.replace(
        "__DATA_JSON__", json.dumps(all_entries, ensure_ascii=False).replace("</", "<\\/")
    ).replace(
        "__MANIFEST_JSON__", json.dumps(manifest, ensure_ascii=False).replace("</", "<\\/")
    )
    (DIR / "test_register.html").write_text(html, encoding="utf-8")
    (RAIZ / "articulo/registro_pruebas.html").write_text(html, encoding="utf-8")

    print(f"=== REGISTRO UNIFICADO DE PRUEBAS CONSTRUIDO ===")
    print(f"Total: {len(all_entries)} ({len(new_entries)} nuevas v2 + {len(legacy_entries)} históricas v1)")
    for k, v in sorted(out_json["conteo_veredictos"].items()):
        print(f"  {k:32s}: {v}")
    print(f"Archivos: test_register.json, test_register.csv, test_register.html ({len(html)//1024} KB)")


if __name__ == "__main__":
    main()
