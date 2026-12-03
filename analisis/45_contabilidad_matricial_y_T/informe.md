# Informe P10 v1.1 — Contabilidad matricial por columnas, totales por color de Ascher, extensión `P+S` en cuerdas `T` y desajustes de un solo dígito

**Protocolo prerregistrado:** [`P10_contabilidad_matricial_y_T.md`](../35_preregistros/P10_contabilidad_matricial_y_T.md) (SHA-256 sellado en `MANIFEST_SHA256.csv` antes de ejecutar).  
**Código ejecutable:** [`00_compuerta_P10.py`](00_compuerta_P10.py), [`01_ejecutar_P10.py`](01_ejecutar_P10.py) y [`02_anexo_posthoc_P10.py`](02_anexo_posthoc_P10.py).  
**Insumos y resultados:** [`dedup_T_M_P10.csv`](dedup_T_M_P10.csv), [`compuerta_P10.json`](compuerta_P10.json), [`resultados_P10.json`](resultados_P10.json) y [`anexo_posthoc_P10.json`](anexo_posthoc_P10.json).  
**Semilla fija:** `20261210` · **Familia Holm–Bonferroni:** `m = 4` (`P10.1`–`P10.4`), más descriptivo por quipu `D10.5`.

---

## 1. Veredicto global y hallazgos principales

- **Veredicto congelado (`01_ejecutar_P10.py`):** **`SOLO_PATRON_ERROR_DECIMAL`** (`1/4` rechazos bajo Holm–Bonferroni: **`P10.4 CONFIRMADO`**, `p = 0.0035`, `p_Holm = 0.0140`).
- **Calibración y controles previos (`assert` superados):**
  - Controles positivos `P10.1`: `KH0049` (`14/15`, `p = 5×10⁻⁵`) y `QU005` (`12/19`, `p = 5×10⁻⁵`). En la sensibilidad `sens_con_S_EXP`, los tres casos conocidos (`KH0049`, `KH0134` `7/8`, `QU005`) alcanzan `p = 2×10⁻⁵` (`p_Simes = 0.0016`).
  - Potencia sintética y error tipo I de `P10.1`: potencia **`90.0 %`** (`n = 30`) al 50 % de columnas exactas; tasa de falsos positivos sintéticos **`0.0 %`** (`0/60` a `p < 0.05`).
- **Tres descubrimientos forenses de la auditoría adversarial post-ejecución (Claude Opus 5.5 + `02_anexo_posthoc_P10.py`):**
  1. **`P10.4` resiste la retirada de todos los artefactos, pero debe acotarse su alcance:** `3` de los `12` casos de `|Δd| = 1` en centenas son artefactos de estructura o fuente (`KH0079 p104`: cuerda `T` centrada `200 = 100 + 100`; `KH0405 p21`: total jerárquico exacto `1417 = p11[612] + p20[805]`; `KH0577 p17`: errata en nuestra copia KFG 2023/2024 de `HP047.xlsx` donde `7S` se sumó como `798` en vez de `700`, ya corregida por Karen Thompson en el KFG vivo el 14/04/2024 a `744`). Sin esos 3 artefactos, `P10.4` sigue siendo significativo (`9/16` frente a `E = 20.4 %`, **`p = 0.0051`**, `×4 = 0.0204`), y también excluyendo todo `S_EXP` (`8/13`, **`p = 0.0085`**, `×4 = 0.0340`). Sin embargo, hay **`0` acarreos olvidados genuinos**: el patrón limpio es un pico en `±1` unidad (`7` casos frente a `3` en `±2`) y algunos `+10`, compatible con un nudo de más o de menos, sin demostrar especificidad de acarreo decimal.
  2. **Recuperación ciega de `KH0362` (`UR122`, copia parcial dañada de `KH0049`/`AS38`, Chirinos 2010) en `P10.1`:** aunque `P10.1` fuera de `S_EXP` queda `NEGATIVO` bajo Holm (`p_Simes = 0.0214`, `p_Holm = 0.0642`), su único candidato con `q_BH < 0.05` (`KH0362`, `p = 0.0001`, `q_BH = 0.0214`) corresponde precisamente a **`UR122`**, la copia parcial de `KH0049`/`AS38` identificada por Chirinos (2010) (que no estaba listada en `S_EXP`). Pese a tener roturas (`TERMINATION = B`) en `15` de las `18` columnas, el detector la recuperó a ciegas desde sus **3 únicas columnas completamente intactas**: **columna 1: `457 + 951 + 875 = 2 283` (exacta)**, **columna 8: `447 + 855 + 972 = 2 274` (exacta)** y **columna 0: `2 967 + 6 197 + 6 485 = 15 649` frente a `15 652` (`+3`, el mismo desajuste `15652/15649` compartido con `KH0049`)**. Eso confirma a la vez la altísima sensibilidad del escáner y que **no existe ninguna tabla matricial nueva independiente** fuera de los tres sistemas ya conocidos (`KH0049`/`UR122`, `KH0134`/Puruchuco y `QU005`).
  3. **Arquitectura `T` bidireccional y jerárquica en `KH0405` (`D10.5`):** único quipu mixto del corpus, con totalización genuina en ambos sentidos (`p5 = 658` suma `g0` a su izquierda; `p11 = 612` suma `g5` a su derecha; `p20 = 805` suma `g6` a su izquierda; `p26 = 17` suma `g11` a su derecha) rematada por una cuerda `T` de segundo nivel (`p21 = 1 417 = p11 + p20`).

---

## 2. Tabla resumen de resultados confirmatorios (familia Holm `m = 4`)

| Prueba | Pregunta | Muestra | Estadístico observado | Esperado nulo | `p` primaria | `p_Holm` (`m = 4`) | Etiqueta |
|---|---|---|---:|---:|---:|---:|---|
| **P10.1** | Escáner matricial por columnas (excluyendo `48` quipus `S_EXP`) | `K = 214` quipus | `1` quipu `q_BH < 0.05` (`KH0362`, `p = 0.0001`) | `p_Simes` uniforme | `0.0214` | `0.0642` | **NEGATIVO** *(anexo forense: `KH0362` tabla dañada `4×18`)* |
| **P10.2** | Totales codificados por color de Ascher en grupos extremos (sin `S_EXP`) | `104` quipus, `149` extremos | `2` aciertos (`KH0052` MB=`18`, `KH0149` G=`50`) | `0.90` (`M_col`), `0.74` (`M2`) | `0.2274` | `0.2358` | **NEGATIVO** |
| **P10.3** | Extensión `P + S` (colgantes + subsidiarias) en cuerdas superiores `T` no intercaladas | `N = 69` cuerdas `T` | `2` aciertos (`KH0055`: `p28 = 34`, `p64 = 48`) | `0.33` (`M_grp`), `0.61` (`M2`) | `0.1179` | `0.2358` | **NEGATIVO** *(0/45 cuando `n_T == n_superiores`)* |
| **P10.4** | Tasa de `|Δd| = 1` entre desajustes Hamming-1 en base 10 (excl. 5 quipus `10_tablas`) | `N = 19` pares Hamming-1 | **`12 / 19` (`63.16 %`)** | **`27.72 %`** (`M_grp`) | **`0.0035`** | **`0.0140`** | **CONFIRMADO** *(acotado: pico `±1` nudo, 0 acarreos olvidados)* |

---

## 3. Sensibilidades post-hoc de `P10.4` (`02_anexo_posthoc_P10.py`, `B = 10 000`)

| Variante de `P10.4` | `|Δd|=1 / N` | Tasa obs. | `E` (`M_grp`) | `p` | `×4` (Holm aprox.) |
|---|---:|---:|---:|---:|---:|
| Base congelada (excl. 5 quipus prerregistrados) | `12 / 19` | `63.16 %` | `27.72 %` | `0.0035` | `0.0140` |
| Sin 3 artefactos de centenas (`KH0079`, `KH0405`, `KH0577`) | `9 / 16` | `56.25 %` | `20.38 %` | `0.0051` | `0.0204` |
| Sin 3 artefactos y sin `KH0482` (`S_EXP`) | `8 / 15` | `53.33 %` | `19.44 %` | `0.0082` | `0.0328` |
| `KH0577 p17` recodificado a `744` (sin `KH0079`, `KH0405`) | `9 / 17` | `52.94 %` | `19.09 %` | `0.0044` | `0.0176` |
| Excluyendo todo `S_EXP` (`48` quipus) | `8 / 13` | `61.54 %` | `23.61 %` | `0.0085` | `0.0340` |
| Incluyendo los 5 quipus prerregistrados excluidos (`sens_con_expuestos`) | `13 / 31` | `41.94 %` | `27.27 %` | `0.0707` | — |

La caída al incluir los 5 quipus excluidos tiene explicación mecanística directa: `KH0055` aporta 4 diferencias por subsidiarias (`P+S`), `KH0389` presenta grupos severamente rotos (hasta `7/8` cuerdas `B`) y en `KH0358`/`KH0359` muchas `T` no son sumas de grupo.

---

## 4. Descriptivo `D10.5` (bidireccionalidad de `T` por quipu) y nota de versión sobre `KH0577 p17`

- **`D10.5`:** de `23` quipus con aciertos exclusivos de `T`, **`20` suman solo a la izquierda**, **`2` solo a la derecha** (`KH0358`/`UR118` con `6/17`, `KH0359`/`UR119` con `4/8`) y **`1` es genuinamente mixto y jerárquico** (`KH0405`, `2` izquierda + `2` derecha + `p21 = p11 + p20`).
- **Nota de versión sobre `KH0577 p17` (`HP047.xlsx`):** en nuestra copia KFG 2023/2024 (`HP047.xlsx`, 2023-05-29), `p17` codifica `7S(8.0,S),798;4S…,40;4L…,4` con valor `842` en lugar de `744`. Al contrastar contra el `KH0577.xlsx` vivo de KFG, comprobamos que Karen Thompson ya corrigió este registro el 14/04/2024 (`798 → 700`, `Value = 744`, nota `T2`). No es por tanto una errata pendiente en KFG, sino una diferencia de versión de nuestra copia base congelada.
- **Cierre negativo de `P10.2` y `P10.3`:** los totales codificados por color en grupos extremos (`P10.2`, `2/149`, `p = 0.227`) y la inclusión de subsidiarias en cuerdas superiores `T` (`P10.3`, `2/69`, `p = 0.118`; `0/45` en conciliados) no constituyen convenciones generalizadas a escala de corpus.
