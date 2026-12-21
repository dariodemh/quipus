# Informe P11 v1.1 — Escáner intra-archivo de enlaces aritméticos inter-quipu

**Protocolo prerregistrado:** [`P11_enlaces_aritmeticos_archivo.md`](../35_preregistros/P11_enlaces_aritmeticos_archivo.md) (SHA-256 sellado en `MANIFEST_SHA256.csv` antes de ejecutar).  
**Código ejecutable:** [`00_compuerta_P11.py`](00_compuerta_P11.py), [`01_ejecutar_P11.py`](01_ejecutar_P11.py) y [`02_anexo_posthoc_P11.py`](02_anexo_posthoc_P11.py).  
**Resultados JSON:** [`compuerta_P11.json`](compuerta_P11.json), [`potencia_y_calibracion_P11.json`](potencia_y_calibracion_P11.json), [`resultados_P11.json`](resultados_P11.json) y [`anexo_posthoc_P11.json`](anexo_posthoc_P11.json).  
**Semilla fija:** `20261211` · **Permutaciones adaptativas Besag–Clifford:** `h = 10`, `B_max = 300 000` · **Familia Holm–Bonferroni:** `m = 2` (`P11.1`, `P11.2`; `P11.3` pasó a exploratorio por regla congelada `B4`).

---

## 1. Veredicto global

**Veredicto congelado:** **`SIN_NUEVOS_ENLACES_ARITMETICOS_DETECTADOS`** (`p_Simes_w = 1.0`, `p_Holm = 1.0`, **`0`** pares o tríos con `q_BH < 0.05` en las tres familias evaluadas).

Excluyendo los dos archivos administrativos ya conocidos (**Inkawasi** y **Puruchuco**, `76` quipus) y los `266` pares de copias/duplicados detectados previamente (`P07`/`P07b`, `UR118–119`, `UR053*`), **ningún otro lote museístico ni archivo de procedencia del Corpus Maestro de 689 quipus exhibe enlaces aritméticos inter-quipu de transferencia monótona tipo Inkawasi, escalamiento proporcional racional ni consolidación aditiva triádica alineada**.

---

## 2. Calibración previa, controles positivos y potencia

| Validación pre-confirmatoria | Resultado observado | Criterio congelado | Estado |
|---|---:|---|:---:|
| **Control positivo `P11.1` (`UR278 → UR266`)** | `score = 125.30 bits`, `ndist = 10`, `p_M2 = 5×10⁻⁵`, `p_Mgrp = 5×10⁻⁵` | `p < 0.001` | **SUPERADO** |
| **Control positivo `P11.1` (`UR278 → UR275`)** | `score = 86.64 bits`, `ndist = 7`, `p = 0.0003` | `p < 0.001` | **SUPERADO** |
| **Controles reales `P11.3` (`UR273A+B → UR266`, Puruchuco `UR063/064/068`)** | `obs = 1`, `p = 1.0` (en ambos la consolidación opera por cabeceras/colores no alineados índice-a-índice) | `p < 0.01` para entrar en Holm | **NO SUPERADO → `P11.3` EXPLORATORIO (`m = 2`)** |
| **Calibración empírica inter-archivo `P11.1` (`n = 1 000`)** | **`0 / 1 000` (`0.00 %`)** falsos positivos a `p < 0.01` | `FPR ≤ 2.0 %` | **SUPERADO** |
| **Calibración empírica inter-archivo `P11.2` (`n = 1 000`)** | **`0 / 1 000` (`0.00 %`)** falsos positivos a `p < 0.01` | `FPR ≤ 2.0 %` | **SUPERADO** |
| **Potencia sintética (`R = 30`, `p < 0.005`)** | `P11.1` (`k = 6`): `46.7 %`; `P11.2` (`r = 2, 3/2`): **`100.0 %`**; `P11.3`: **`100.0 %`** | Diagnóstico | **DOCUMENTADO** |

---

## 3. Resultados confirmatorios y exploratorios

| Prueba | Familia evaluada (`m` unidades) | Nulo | `p_Simes_w` | `p_Holm` (`m = 2`) | `q_BH < 0.05` | Mejor candidato nominal | Etiqueta |
|---|---:|---|---:|---:|---:|---|---|
| **P11.1** | `1 563` pares intra-archivo (`LOTE` peso `4×`, `PROC` peso `1×`) | `max(p_M2, p_Mgrp)` | `1.0000` | `1.0000` | `0` | `KH0468 ↔ KH0470` (`LOTE`, `6` sumas, `53.44 bits`, `p = 0.0474`, `q_BH_w = 1.0`) | **NEGATIVO** |
| **P11.2** | `2 022` pares intra-archivo (razones `r ∈ {2, 3, 4, 5, 10, 3/2, 4/3, 5/4}` y recíprocos) | `M2` | `1.0000` | `1.0000` | `0` | `KH0240 ↔ KH0252` (`PROC` Leymebamba, `r = 0.5`, `8` coincidencias, `p = 0.0081`, `q_BH_w = 1.0`) | **NEGATIVO** |
| **P11.3** *(exploratoria)* | `2 326` tríos intra-archivo (`T = X + Y` en ventanas contiguas) | `M_grp` + `M2` | `1.0000` | *(fuera de Holm)* | `0` | `KH0152/KH0156/KH0235` (`PROC` Nazca, `obs = 5`, `p = 0.0298`, `q_BH = 1.0`) | **NEGATIVO (EXPLORATORIO)** |

---

## 4. Auditoría post-ejecución y cota superior honesta (`02_anexo_posthoc_P11.py`)

La auditoría adversarial independiente (Claude Opus 5.5) y su reproducción determinista en [`02_anexo_posthoc_P11.py`](02_anexo_posthoc_P11.py) verificaron tres aspectos cruciales:

1. **Curva de potencia exacta y cota superior reportable de `P11.1`:** debido al piso combinatorio de permutación de orden de grupos (`≈ 4 / k!` bajo `M_grp`), la potencia para `p < 0.005` crece de **`0 %` en `k = 4–5`** a **`60 %` en `k = 6`**, **`76 %` en `k = 7`** y **`88 %` en `k = 8–9`** (alcanzando `p ≤ 5×10⁻⁴` en `56 %–72 %` de pares a `k = 8–9`). Por tanto, la cota superior honesta de `P11.1` es la **ausencia de transferencias aritméticas monótonas de escala Inkawasi (`k ≥ 7–9` sumas distintas en orden)** fuera de Inkawasi y Puruchuco, mientras transferencias breves (`k ≤ 5`) quedan por debajo del suelo combinatorio de orden.
2. **Chequeo de punto ciego sin orden monótono:** evaluando la contención sin orden de sumas de grupo `≥ 50` en colgantes del otro quipu sobre los `3 126` pares dirigidos de `P11.1`, incluso el par con mayor solapamiento bruto (`KH0192 → KH0562`, `k = 10` valores entre `119` y `302`, `τ = −0.16`) **no supera el nulo `M2` de contención (`p = 0.0805`)** debido a la alta densidad numérica de `KH0562`, mientras los dos controles de Inkawasi alcanzan **`p = 0.0005`** (`UR278 → UR266`, `k = 11`; `UR278 → UR275`, `k = 7`).
3. **Inspección de candidatos nominales y `P11.3`:** el mejor par nominal de `P11.1` (`KH0468 ↔ KH0470`, `p = 0.0474`) y de `P11.2` (`KH0240 ↔ KH0252`, `p = 0.0081`) se ubican exactamente donde se espera el mínimo de `1 563` y `2 022` pruebas nulas (`q_BH_w = 1.0`). En `P11.3`, la caída de los controles reales (`obs = 1`) se debe a que tanto `UR273A+B → UR266` como Puruchuco consolidan por cabeceras o categorías de color, no por ventanas contiguas índice-a-índice.

---

## 5. Implicación para el Corpus Maestro

`P11` cierra con evidencia calibrada (`0 %` FPR inter-archivo, `88–100 %` potencia en régimen Inkawasi/proporcional) la búsqueda de archivos contables multi-quipu enlazados aritméticamente en el resto del corpus publicado: **Inkawasi y Puruchuco siguen siendo, hasta hoy, los únicos archivos con contabilidad inter-quipu aritméticamente enlazada verificable en los 689 quipus** (distinta de las copias gemelas auditadas en `P07`/`P07b`).

> **Corrección (diciembre de 2026).** La frase anterior es demasiado amplia. Thompson (2024, *Ñawpa Pacha* 45(1): 83-104) publicó una conexión numérica entre dos quipus excavados juntos cerca de Arica, uno de ellos el más grande registrado (probablemente `KH0082`/`AS069` y `KH0083`/`AS070`). Ese par no se probó en `P11`: `KH0083` no quedó asignado a ninguna unidad en `archivos_P07b.csv`. Lo que `P11` sostiene es que no aparecen enlaces nuevos **en los pares evaluados**. Las cifras no cambian.
