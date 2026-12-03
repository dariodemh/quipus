# 41 · Auditoría con nulos calibrados de los «Equal Sums» (Khosla & Da Fieno Delucchi, nov. 2026) — Preregistro P08

- **Preregistro sellado (SHA-256):** [P08_auditoria_equal_sums.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/35_preregistros/P08_auditoria_equal_sums.md) (`v1.1 post-equipo-rojo`, `49bc10690afbae7c8c4a2a3637516946fb1acdcdf98e7251a2580e11f9ee6692` en [MANIFEST_SHA256.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/35_preregistros/MANIFEST_SHA256.csv)), auditado pre- y post-ejecución por Claude Opus (CLI).
- **Scripts reproducibles:**
  - Ejecución primaria sellada: [01_ejecutar_P08_equal_sums.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/01_ejecutar_P08_equal_sums.py) (semilla fija `20261202`; `245.5 s`).
  - Anexo post-hoc (respuesta a red-team post-ejecución de Claude Opus): [02_anexo_posthoc_P08.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/02_anexo_posthoc_P08.py) (semilla fija `20261203`; `178.0 s`).
- **Salidas:** [resultados_P08.json](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/resultados_P08.json), [equal_sums_por_quipu.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/equal_sums_por_quipu.csv), [anexo_posthoc_P08.json](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/anexo_posthoc_P08.json) e insumos KFG oficiales congelados en `insumos/` (`KH0326.xlsx`, `KH0696.xlsx`, `kfg_equal_sums_gt.json`, `kfg_2084_equal_sums.csv`).
- **Estudios auditados:**
  1. Khosla, A. & Da Fieno Delucchi, A. (nov. 2026), *"From Arithmetic to Algebra: New Perspectives on Equality, Equations and Double-Entry Accounting in Khipus"* (`khipufieldguide.ghost.io`).
  2. Da Fieno Delucchi, A. (2026), *"Equal Sum Khipus — Statistical Analysis"* (`khipufieldguide.com/notebook/analyses/equal_sums_inquiry_stats.html`).

---

## 0. Dictamen ejecutivo

**Las ocho pruebas preregistradas de la familia Holm ($m = 8$) no detectan exceso de *Equal Sums* sobre nulos de permutación calibrados (`0 de 8` pasan $p_{\text{Holm}} < 0.05$; no rechazar $H_0$ no prueba ausencia de contabilidad en quipus concretos, pero sí refuta que la métrica corpus-nivel sea evidencia de un operador algebraico extendido).** Además, por transparencia estricta con la regla `B13` del preregistro, declaramos explícitamente que la **compuerta de validación §0 falló para el sub-detector `CPS`** (`r = 0.913 < 0.98`; `within ±1 = 83.0 % < 90 %` en el agregado `same-N`), por lo que las 5 pruebas que incluyen `CPS` reciben $p = 1.0$ y etiqueta `NO_VALIDADO (CPS)` en la tabla Holm sellada y se evalúan con **p-valores empíricos exactos restringidos a `PPS + IPS` (sin `CPS`)** en el anexo post-hoc (§4): en todos los casos el veredicto nulo se refuerza.

1. **Prevalencia global (27–29 %, ~2 100 instancias) y el «368× sobre Poisson» (`P08.1a`):** En el Corpus Maestro (689 quipus) observamos `2 169` Equal Sums (`PPS=1 192`, `CPS=697`, `IPS=280`) en `198` quipus (`28.7 %`). Los nulos calibrados predicen `2 220.8` (`M1`, `102.4 %` azar) y `2 239.0` (`M2`, `103.2 %` azar, $p_{\text{raw}} = 0.958$), con `203.0` quipus (`29.5 %`) con $\ge 1$ Equal Sum por azar. Restringiendo estrictamente a **`PPS + IPS` (sin `CPS`)**: `1 472` observados frente a `1 563.2` bajo `M2` (`106.2 %` azar, $p_{\text{sup}} = 0.994$, $p_{\text{inf}} = 0.007$) y **`1 508.0` bajo permutación intra-grupo `M_IG`** (`102.4 %` azar, $p = 0.915$; `PPS` solo: `1 192` vs. `1 205.7`, $p = 0.734$), descartando que el nulo infle coincidencias al romper los grupos. Con $B = 50\,000$ réplicas en los candidatos top ($p_{\min} = 2\times 10^{-5} < 0.05/383 = 1.3\times 10^{-4}$, resolución completa para BH), el menor $p$ de todo el corpus es `0.0071` (`KH0372`, `q_BH = 1.0`): **ningún quipu individual (0/383) pasa `q_BH < 0.05`**. El factor «368×» del notebook KFG surge de una subestimación de **355×** en su heurística de Poisson $\lambda_k = N_k / \bar{V}^2$ ($\lambda = 6.30$ vs. $E_{M2} = 2\,239.0$). *(Nota sobre `M4`: véase §2.2, desviación declarada.)*
2. **Equal Sums locales y caros (`P08.1b`, solo `PPS`, validada):** Con la definición congelada (ambos tramos inmediatamente adyacentes a la cuerda suma y $S \ge 100$) aparecen **3 casos** en 689 quipus (`AS006`, `KH0277/UR047`, `KH0482/UR246`) frente a `0.62` esperados bajo `M2` ($4.8\times$, $p_{\text{raw}} = 0.018$, $p_{\text{Holm}} = 0.144$). Dado el bajo recuento esperado y que el post-filtro KFG excluye sumas locales intra-grupo, esto se interpreta como **señal sugerente pero no confirmatoria** (baja potencia), no como prueba de ausencia.
3. **Caso de estudio `KH0326` (`UR090`, Valle de Santa — invitación directa de A. Khosla; `P08.2`):** Sobre el Excel oficial `KH0326.xlsx` reproducimos exactamente los **5 Equal Sums** (`p8=22`, `p38=172`, `p48=85`, `p54=19`, `p56=14`; todos `PPS`, `CPS=IPS=0`). En la corrida sellada (`PPS+CPS+IPS`) el nulo da `E[M2] = 2.40` ($p = 0.084$) y `E[M3c] = 2.21` ($p = 0.063$). Al eliminar el sesgo conservador de incluir `CPS`/`IPS` en el nulo (**sensibilidad `PPS`-only**, $B = 10\,000$, anexo §4), los resultados siguen sin alcanzar significancia nominal: `E[M1] = 2.21` ($p = 0.070$), `E[M2] = 2.31` ($p = 0.071$), `E[M3a] = 2.19` ($p = 0.062$), `E[M3c] = 2.15` ($p = 0.052$), $\max(p_{M2}, p_{M3c}) = 0.071$. El balance Verso-izquierda / Recto-derecha destacado en `g3p4 = p48 = 85` ocurre en `2/5` (`40.0 %`) frente a `33.1–34.0 %` en los nulos con R/V fijo.
4. **Caso insignia `KH0696` («Double-Entry Accounting»; `P08.3`):** Conviene separar dos afirmaciones distintas:
   - **El bloque de resumen `g4–g5` sí es físicamente y aritméticamente genuino dentro de `KH0696`:** `p32 = 149 = Σ(p1..p31) = p33:68 + p34:81`, con `p35:33 + p36:8 + p37:27 = 68` y `68 + p38:13 = 81` (respaldado por el propio objeto: `p32`, que el artículo ya identifica como cuerda recolectora `T`, lleva la nota *«Loop thru P33-p38»* y `p33–p36` cuelgan de ese lazo; descriptivamente, la clase `DE` calibrada post-hoc sobre `KH0696` da $P(\text{DE}\mid M2) = 0.0004$ y $P(\text{DE}\mid M1) = 0.0081$ en `KH0696` aislado). Sin embargo, en la búsqueda de esa clase en todo el universo de 690 quipus (`689 + KH0696`), `obs = 2` (`KH0696`, `KH0369`) frente a `E[M2] = 1.831` ($p_{\text{LEE}} = 0.565$), e incluso condicionando a quipus de tamaño comparable ($n \le 100$, $N = 571$ quipus, anexo §4), `obs = 2` frente a `E[M2] = 1.104` ($p_{\text{LEE}, n\le 100} = 0.308$).
   - **La descomposición «doble entrada» `C = L + R` en `p1..p31` tiene una probabilidad nula de `18.5 %`:** Khosla & Da Fieno Delucchi (§2.2.1) infieren `Centersum = Leftsum + Rightsum` (`Assets = Equity + Liabilities`) cortando `p1..p31` (0 cuerdas con valor 0) en `p14..p25 = 68` flanqueado por `p13 = 6` y `p26 = 7` (`6 + 7 = 13`) —un corte que no coincide con los grupos físicos (`g1=73`, `g2=32`, `g3=44`), ni con R/V (`V=73`, `R=76`), ni con los colores. Fijando `g4–g5` (donde $149 = 68 + 81$ y $81 = 68 + 13$) y permutando al azar `p1..p31` ($B = 10\,000$), **el `98.4 %` contiene algún subintervalo contiguo $C = 68$** y **el `18.5 %` (casi 1 de cada 5 permutaciones aleatorias)** tiene además $L_K + R_K = 13$ en los flancos, lo que implica $L + R = 149 - 68 - 13 = 68 = C$ como consecuencia directa de `g5`.
5. **Gradiente centro-afuera ($\rho = -0.64$, «salience ordering»; `P08.4`, solo `PPS`, validada):** Replicamos casi exactamente el estadístico sin estratificar de `PPS` del notebook KFG (`-0.5861` vs. `-0.5859`; no evaluamos aquí el `-0.6350` «All» que incluye `CPS` no validado). La media por quipu sin estratificar es igual en datos y azar (`obs = -0.2265` vs. `M1 = -0.2208`). Al estratificar por franjas de longitud $k \in \{2, 3, 4, 5, 6\text{–}8, \ge 9\}$, la media por quipu es `+0.0142` (IC 95 % `[-0.0298, +0.0576]`) vs. `M1 = -0.0059` ($\Delta\rho = +0.0200$, $p_{M1} = 0.835$, $p_{\text{Holm}} = 1.000$). Desglosando **por cada longitud exacta $k = 2, 3, \dots, 12$** (anexo §4), los valores van de `+0.0922` a `-0.0731` (`k=2: +0.092`, `k=3: +0.003`, `k=4: +0.031`, `k=5: +0.009`, `k=6: +0.018`, `k=7: -0.0731`, `k=8: -0.036`, `k=9: -0.037`, `k=10: -0.029`, `k=11: -0.054`, `k=12: -0.017`; con `k = 7..12` levemente por debajo del nulo `M1` en `-0.03` a `-0.09`): casi todo el `-0.375` del bin abierto $k \ge 9$ y el `-0.586` agregado provienen de mezclar longitudes distintas $k$ (paradoja de Simpson por $E[v/S] = 1/k$).
6. **Uniones mixtas R/V (`P08.5a`) y predominio blanco (`P08.5b`):** Las tasas base de nuestro corte (430 quipus con $\ge 5$ cuerdas R/V: `36.3 % → 50.7 %`; color base `W`: `37.5 %` fondo vs. `35.7 %` en ES) difieren de las del artículo (`26 % → 40 %` sobre 711 quipus con desconocidos incluidos; `29 %` en PPS vs. `38 %` en ES sobre códigos exactos `W`), por lo que la comparación es de especificación controlada, no réplica exacta de denominadores. Bajo el modelo ajustado (y confirmado en la sensibilidad `PPS+IPS` con spline exacta de 3 columnas: $\hat{\beta}_{\text{obs}} = +0.500$, OR `1.649` vs. `E[M1] = +0.441`, $p_{M1} = 0.378$; tasas brutas `50.7 %` obs vs. `50.0 %` `M1`), la asociación R/V queda explicada por tamaño y registrador. El color blanco en `PPS+IPS` (`37.3 %` vs. `35.5 %` en `M2_pos`) da $p = 0.035$ nominal, insuficiente tras corrección múltiple.
7. **Taxonomía arquitectónica (`P08.6`):** Nuestra reimplementación del clasificador de grafos de Da Fieno Delucchi (sobre el grafo completo con `CPS` incluido) reproduce dentro de `0.1–2.0 pp` las seis prevalencias publicadas en §7 del notebook (`Waterfall` `77.9 %` vs. `77.3 %`, `Pyramid` `84.8 %` vs. `82.8 %`, `Apex` `70.1 %` vs. `70.2 %`, `Cascade` `74.5 %` vs. `74.2 %`, `Distributed` `40.2 %` vs. `39.9 %`, `Multi-root` `92.2 %` vs. `92.9 %`). Al aplicarla a 1 000 réplicas `M2`, las prevalencias nulas coinciden dentro de `0.6–3.1 pp` con nuestra reimplementación y dentro de `0.7–4.3 pp` con las prevalencias publicadas (`MAD` media estratificada sobre las 5 clases, sin `Multi-root` que el propio notebook descarta como artefacto de conectividad: `0.0255` vs. `0.0290` en `M2`, $p = 0.717$).

---

## 1. Compuerta §0: FALLADA para `CPS` (regla B13) y desviaciones declaradas

### 1.1 Estado de la compuerta §0

| Métrica de compuerta §0 | Criterio congelado (`P08 v1.1`) | Resultado observado | Estado |
|---|---|---|---|
| Agregado `same-N` (`n = 141` quipus en `689 ∩ 194`) | `r >= 0.98` y `within ±1 >= 90 %` | `r = 0.9871`, `exact = 66.0 %`, **`within ±1 = 83.0 %`** | **FALLA** (`< 90 %`) |
| Nivel de cuerda (`141 same-N` vs. `kfg_2084_equal_sums.csv`, anexo) | — (verificación adicional) | Jaccard medio `0.8359`, Recall `89.69 %` | Parcial |
| `PPS` (11 referencias KFG con desglose publicado*) | `r >= 0.98` | `r = 0.9864` (8/11 exactos al entero) | **Desviación** (`n=11`, no 141) |
| `IPS` (11 referencias KFG con desglose publicado*) | `r >= 0.98` | `r = 0.9900` | **Desviación** (`n=11`, no 141) |
| `CPS` (11 referencias KFG con desglose publicado*) | `r >= 0.98` | **`r = 0.9126`** (`KH0674`: 84 vs. 33) | **`NO_VALIDADO`** |
| Excel oficiales `KH0326.xlsx` y `KH0696.xlsx` | Reproducción exacta (`5` y `1`) | `KH0326`: **5/5** (`p8,p38,p48,p54,p56`); `KH0696`: **1/1** (`p32=149`) | **PASA** |

*\*Nota transparente:* `kfg_2084_equal_sums.csv` (extraído del Plotly de `equal_sums.html`) contiene el total de instancias por quipu y cuerda pero no la columna `fieldmark_name` (`PPS`/`CPS`/`IPS`), por lo que la correlación por detector se evaluó únicamente sobre los 11 quipus con desglose por tipo publicado en las tablas de `equal_sums_inquiry_stats.html` (`KH0082`, `KH0240`, `KH0246`, `KH0252`, `KH0258`, `KH0326`, `KH0349`, `KH0156`, `KH0428`, `KH0468`, `KH0674`). En estricto cumplimiento de la regla `B13`, las 5 pruebas primarias que incorporan `CPS` (`P08.1a`, `P08.2`, `P08.5a`, `P08.5b`, `P08.6`) entran en la familia Holm oficial con **`p = 1.0`** y estado **`NO_VALIDADO (CPS)`**, reportando aparte sus resultados numéricos sin censura y su replicación exacta sin `CPS` (`PPS + IPS` / `PPS`-only) en el §4.

### 1.2 Desviaciones declaradas del código respecto a `P08 v1.1`

1. **Nulo `M4` mal calibrado y apartado del preregistro:** `01_ejecutar_P08_equal_sums.py` congeló sumas ordinarias usando `pps_side_full` (que ya incluye el post-filtro inter-grupo, excluyendo las sumas canónicas intra-grupo de `kfg.py`). El resultado quedó descalibrado: lo observado cayó por debajo del 100 % de las réplicas de `M4` (`p_1a_M4 = 1.0`, `p_1b_M4 = 1.0`, `E[M4]_loc = 4.75` vs. `obs = 3`). Por tanto, **no se utiliza `M4` para inferencia** en este informe.
2. **Grados de libertad de la spline en `P08.5a`:** El script sellado usó `SplineTransformer(n_knots=4, degree=3, include_bias=False)` (**5 columnas** en vez de `df = 3`). En el anexo post-hoc (§4) se corrigió a la spline cúbica exacta de **3 columnas** (`n_knots=2, degree=3, include_bias=False`) y el resultado no cambia (`p = 0.378`).
3. **Estadístico de `P08.6`:** El código calcula la diferencia absoluta media (`MAD`) sobre la matriz `3 × 5` de prevalencias de etiquetas no excluyentes (no una distancia de variación total sobre una distribución que suma 1).
4. **Calibración de la clase `DE` en `P08.3`:** La regla de `≥ 3` igualdades aditivas internas en el grupo adyacente se formuló mirando la estructura de `KH0696` (`g4–g5`), lo cual se declara explícitamente; el LEE se reporta tanto sobre 690 quipus como condicionado a $n \le 100$ ($N = 571$).

---

## 2. Tabla oficial de la familia Holm ($m = 8$, aplicando estrictamente `B13`)

| # | Test ID | Prueba | Resultado observado vs. nulo (corrida sellada) | $p_{\text{raw}}$ (corrida) | $p$ en Holm (`B13`) | $p_{\text{Holm}}$ (`B13`) | Veredicto oficial (`B13`) | Sensibilidad post-hoc sin `CPS` (§4) |
|---:|---|---|---|---:|---:|---:|---|---|
| 1 | **P08.1a** | Prevalencia global Equal Sums vs. `M2` | 2 169 vs. `M2` 2 239.0 | 0.9580 | **1.0000** | **1.0000** | `NO_VALIDADO (CPS)` | `PPS+IPS`: 1 472 vs. `M2` 1 563.2 ($p=0.994$); `M_IG` 1 508.0 ($p=0.915$) |
| 2 | **P08.1b** | Locales y caros (`PPS`, adyacentes y $S \ge 100$) | 3 vs. `M2` 0.62 | 0.0180 | **0.0180** | **0.1439** | `SIN_SEÑAL_LOCAL_CARA` *(sugerente, baja potencia)* | Solo `PPS` (validada en §0) |
| 3 | **P08.2** | `KH0326.xlsx` (`UR090`, $B=10\,000$) | 5 vs. `M2` 2.40 / `M3c` 2.21 | 0.0840 | **1.0000** | **1.0000** | `NO_VALIDADO (CPS en nulo)` | **`PPS`-only:** 5 vs. `M2` 2.31 ($p=0.071$) / `M3c` 2.15 ($p=0.052$) |
| 4 | **P08.3** | Clase `DE` tipo `KH0696` ($N=690$, `LEE`) | 2 (`KH0696`,`KH0369`) vs. `M2` 1.831 | 0.5654 | **0.5654** | **1.0000** | `COMPATIBLE_CON_LEE_CORPUS` | Condicionado $n \le 100$: 2 vs. 1.104 ($p=0.308$) |
| 5 | **P08.4** | Gradiente centro-afuera (`PPS`) estratificado por $k$ | $\bar{\rho}_k = +0.0142$ vs. `M1` $-0.0059$ | 0.8352 | **0.8352** | **1.0000** | `ARTEFACTO_MECANICO_Y_STOPPING_TIME` | Por $k$ exacto `2..12`: rango `+0.092` a `-0.0731` (`k=7..12` levemente bajo nulo) |
| 6 | **P08.5a** | Uniones mixtas R/V (`has_ES ~ mixed_RV + spline + reg`) | $\hat{\beta}=+0.574$ (`50.7 %` vs. `50.0 %` `M1`) | 0.3217 | **1.0000** | **1.0000** | `NO_VALIDADO (CPS)` | `PPS+IPS` + spline 3 cols: $\hat{\beta}=+0.500$ vs. `+0.441` ($p=0.378$) |
| 7 | **P08.5b** | Predominio blanco (`color_base == 'W'`) vs. `M2_pos` | `35.7 %` vs. `34.3 %` | 0.0500 | **1.0000** | **1.0000** | `NO_VALIDADO (CPS)` | `PPS+IPS`: `37.3 %` vs. `35.5 %` ($p=0.035$ nominal) |
| 8 | **P08.6** | Taxonomía arquitectónica (`MAD` estratificada, 5 clases) | `MAD = 0.0255` vs. `M2` `0.0290` | 0.7173 | **1.0000** | **1.0000** | `NO_VALIDADO (CPS en grafo)` | Valida prevalencias KFG a `0.1–2.0 pp`; `M2` a `0.6–3.1 pp` de reimpl. (`0.7–4.3 pp` de KFG) |

---

## 3. Análisis detallado de los hallazgos

### 3.1 Tres supuestos que subestiman en 355× el nulo de Poisson (`P08.1`)

En el §3 del notebook (`equal_sums_inquiry_stats.html`), la fórmula $\lambda_k = N_k / \bar{V}^2$ ($\bar{V} = 71.5$) predice $\lambda = 5.67$ (en nuestro corte de 689 quipus, $\lambda = 6.30$ frente a `E[M2] = 2 239.0`, una subestimación de **355×**) por tres supuestos simplificadores:
1. Trata cada posición $i$ como si probara un único tramo candidato por lado ($O(N)$), cuando el detector busca todos los inicios contiguos $s$ a izquierda y derecha ($O(N^3)$ en el peor caso, con escalado superlineal en la práctica).
2. Suma en el numerador tres familias (`PPS + CPS + IPS`) sin multiplicar el denominador.
3. Sustituye la distribución asimétrica de valores (abundantes en 1–20) por la media de las cuerdas-suma ($\bar{V} = 71.5$).

Ninguno de los quipus insignia del artículo supera `q_BH < 0.05` (confirmado con $B = 50\,000$, donde `p_min = 2e-5 < 1.3e-4` y el menor $p$ del corpus es `0.00712` en `KH0372`):

| Quipu (caso de estudio) | Colgantes | Obs (KFG) | $E_{M2}$ | $p_{M2}$ | $q_{\text{BH}}$ |
|---|---:|---:|---:|---:|---:|
| `KH0082` (`AS069`, #1 corpus) | 1 650 | 223 (236) | 203.0 | 0.059 | 1.00 |
| `KH0240` (`UR004`, #3 corpus) | 482 | 112 (107) | 131.1 | 0.995 | 1.00 |
| `KH0258` (`UR022`, Caso 1 R/V) | 266 | 57 (57) | 49.7 | 0.181 | 1.00 |
| `KH0468` (`UR231`, asimétricos) | 864 | 39 (39) | 39.1 | 0.541 | 1.00 |
| `KH0252` (`UR016`, Pirámide) | 222 | 41 (41) | 42.6 | 0.784 | 1.00 |
| `KH0232` (`AS212`, Caso 3 Pirámide) | 68 | 15 (13) | 9.4 | 0.012 *(50k)* | 1.00 |
| `KH0057` (Caso 4 Cascada) | 79 | 7 (4) | 5.2 | 0.258 | 1.00 |
| `KH0326` (`UR090`, Caso 1 Santa) | 108 | 5 (5) | 2.31 *(PPS)* | 0.071 *(PPS)* | 1.00 |
| `KH0447` (`UR209`, tipo KH0696) | 71 | 2 (2) | 0.8 | 0.174 | 1.00 |

### 3.2 `KH0326` (`UR090`, Valle de Santa; `P08.2`)

Los 5 Equal Sums exactos de `KH0326.xlsx` (todos `PPS`, `CPS = IPS = 0`):
- `p8 = 22` (`V`): izq `p2–p3` (`15+7`, V, dist. 4) | der `p77–p78` (`10+12`, R, **dist. 68**).
- `p38 = 172` (`V`): izq `p6–p17` (12 cuerdas, V, **dist. 20**) | der `p71–p80` (10 cuerdas, mixto V/R, **dist. 32**).
- `p48 = 85` (`g3p4`, `RB`, `V`): izq `p41–p42` (`7+78`, W, V, dist. 5) | der `p78–p85` (8 cuerdas, R, **dist. 29**).
- `p54 = 19` (`V`): izq `p17–p18` (`9+10`, V, **dist. 35**) | der `p59–p60` (`10+9`, V, dist. 4).
- `p56 = 14` (`V`): izq `p12–p13` (`9+5`, V, **dist. 42**) | der `p73–p74` (`6+8`, V, **dist. 16**).

Cada uno tiene **al menos un** tramo a 16–68 cuerdas de distancia (ninguno es adyacente en ambos lados). Con el nulo limpio `PPS`-only ($B = 10\,000$), `KH0326` sigue por encima de $\alpha = 0.05$ en los cuatro nulos (`M1`: $p = 0.070$, `M2`: $p = 0.071$, `M3a` por filas de 6: $p = 0.062$, `M3c` dentro de columnas: $p = 0.052$), y la polaridad V-izquierda / R-derecha (`40.0 %`) apenas difiere de la tasa base con R/V fijo (`33.1–34.0 %`).

### 3.3 `KH0696` (`P08.3`)

En `KH0696.xlsx` (38 colgantes; 0 cuerdas sin nudos en `p1..p31`), `p32 = 149` iguala `Σ(p1..p31)` y el grupo final `g5 = [68, 81, 33, 8, 27, 13]` cierra internamente (`68 + 81 = 149`, `33 + 8 + 27 = 68`, `68 + 13 = 81`), con $P(\text{DE} \mid M2) = 0.0004$ en `KH0696` aislado. Eso apoya que **`g4–g5` es un bloque genuino de totalización y desglose**.

Lo que no se sostiene es el paso interpretativo del §2.2.1 del artículo (*«Centersum = Leftsum + Rightsum … analogous to Assets = Equity + Liabilities»*), que segmenta `p1..p31` en un bloque central `C = p14..p25 = 68` flanqueado por `LK = p13 = 6` y `RK = p26 = 7` ignorando grupos (`g1=73`, `g2=32`, `g3=44`), uniones (`V=73`, `R=76`) y colores. Dada la estructura real de `g5` (`149 = 68 + 81` y `81 = 68 + 13`), permutar al azar `p1..p31` produce algún subintervalo contiguo $C = 68$ en el **98.4 %** de las réplicas y flancos $L_K + R_K = 13$ en el **18.5 %** (lo cual fuerza $L + R = 68 = C$).

### 3.4 Gradiente centro-afuera (`P08.4`) y taxonomía de grafos (`P08.6`)

- **Gradiente por longitud exacta $k = 2..12$ (`PPS`, anexo §4):**

| Longitud $k$ | $n$ cuerdas | $\rho_{\text{obs}}$ | $\rho_{M1}$ |
|---:|---:|---:|---:|
| 2 | 1 142 | `+0.0922` | `+0.0235` |
| 3 | 1 116 | `+0.0031` | `+0.0186` |
| 4 | 1 168 | `+0.0312` | `+0.0232` |
| 5 | 950 | `+0.0085` | `+0.0265` |
| 6 | 1 146 | `+0.0182` | `+0.0226` |
| 7 | 749 | `-0.0731` | `+0.0203` |
| 8 | 808 | `-0.0357` | `+0.0136` |
| 9 | 648 | `-0.0368` | `+0.0139` |
| 10 | 460 | `-0.0287` | `+0.0057` |
| 11 | 627 | `-0.0536` | `+0.0053` |
| 12 | 468 | `-0.0165` | `+0.0170` |

Ninguna longitud exacta $k \in \{2,\dots,12\}$ muestra el gradiente masivo de `-0.59 / -0.64`; el efecto agregado surge al apilar tramos cortos (media `val/S = 1/k` alta, presentes solo en `dist = 1–2`) con tramos largos (media `1/k` baja, únicos presentes a distancias altas).

- **Taxonomía arquitectónica (`P08.6`, validación directa frente a Da Fieno Delucchi §7 y contraste con `M2`):**

| Etiqueta | Publicado KFG (`198` comp.) | Reimplementación obs (`204` comp.) | Nulo `M2` (`209.9` comp.) | Obs − `M2` |
|---|---:|---:|---:|---:|
| Waterfall | `77.3 %` (153) | `77.9 %` | **`78.5 %`** | −0.6 pp |
| Pyramid | `82.8 %` (164) | `84.8 %` | **`87.1 %`** | −2.3 pp |
| Apex | `70.2 %` (139) | `70.1 %` | **`71.9 %`** | −1.8 pp |
| Cascade | `74.2 %` (147) | `74.5 %` | **`77.1 %`** | −2.6 pp |
| Distributed | `39.9 %` (79) | `40.2 %` | **`43.3 %`** | −3.1 pp |
| Multi-root | `92.9 %` (184) | `92.2 %` | **`93.6 %`** | −1.4 pp |

---

## 4. Anexo post-hoc (`02_anexo_posthoc_P08.py`, fuera de la familia Holm sellada)

Resumen consolidado de las sensibilidades adicionales solicitadas en el red-team post-ejecución de Claude Opus:
- **Validación por cuerda (`141 same-N` vs. `kfg_2084_equal_sums.csv`):** Jaccard medio `0.8359`, recall `89.69 %`.
- **Solo `PPS + IPS` (sin `CPS` no validado, $B = 1\,000$):** `obs = 1 472` (`190` quipus) vs. `M1 = 1 568.5` ($p = 0.996$), `M2 = 1 563.2` ($p_{\text{sup}} = 0.994$, $p_{\text{inf}} = 0.007$) y **permutación estrictamente intra-grupo `M_IG = 1 508.0`** ($p = 0.915$; `PPS` solo `1 192` vs. `1 205.7`, $p = 0.734$). Esto responde directamente a la objeción de que barajar globalmente inflaría las colisiones: incluso preservando al 100 % cada grupo y su escala, el azar iguala o supera ligeramente los recuentos reales.
- **`KH0326` `PPS`-only ($B = 10\,000$):** `obs = 5` vs. `M2 = 2.31` ($p = 0.071$), `M3c = 2.15` ($p = 0.052$), $\max = 0.071$.
- **`KH0696` `LEE` condicionado a tamaño $n \le 100$ ($N = 571$):** `obs = 2` vs. `E[M2] = 1.104` ($p = 0.308$); `0` cuerdas sin nudos en `p1..p31`.
- **BH por quipu con potencia verificada ($B = 50\,000$):** menor $p$ del corpus = `0.00712` (`KH0372`, 355/50 000 excedencias; `q_BH = 1.0`, frente al umbral rango 1 de `1.3e-4`), confirmando `0/383` con resolución suficiente.
- **`P08.5a` sin `CPS` + spline exacta de 3 columnas:** $\hat{\beta}_{\text{obs}} = +0.500$ (OR `1.649`) vs. `E[M1] = +0.441` ($p_{M1} = 0.378$).
- **`P08.5b` sin `CPS` (`color_base == 'W'` en `PPS+IPS`):** `37.3 %` (`526/1 409`) vs. `35.5 %` en `M2_pos` ($p = 0.035$ nominal).

---

## 5. Anexo exploratorio: inspección de P08.1b, Equal Sums locales intra-grupo y cruce con P07b

> **Etiqueta:** anexo exploratorio / post-hoc `C5`, fuera de la familia Holm sellada; no modifica §§0–4 ni ningún resultado de `resultados_P08.json` / `anexo_posthoc_P08.json`. Script: [03_anexo_locales_y_cruce_P08.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/03_anexo_locales_y_cruce_P08.py) (semilla `20261204`, $B = 1\,000$, `5.0 s`); salidas [anexo_locales_P08.json](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/anexo_locales_P08.json) y [trazas/03_anexo_locales.log](file:///c:/Users/D/Documents/GitHub/quipus/analisis/41_auditoria_equal_sums/trazas/03_anexo_locales.log). Los $p$ de esta sección son descriptivos.

**Definición `PPS_local`.** Para cada colgante con $v > 10$, el tramo izquierdo y el derecho empiezan en la primera cuerda anudada contigua (saltando ceros) y suman exactamente $v$ con la regla KFG (longitud $\ge 2$, $v >$ longitud). Variante *con filtro* = post-filtro inter-grupo KFG; *sin filtro* = permite tramos contenidos en el grupo de la cuerda suma. Control de implementación: con filtro y $S \ge 100$ se recuperan exactamente los `3` casos sellados de `P08.1b` y $E[M2] = 0.626$ (sellado `0.62`).

### 5.1 Los 3 casos `P08.1b`, cuerda a cuerda

| Quipu | Cuerda suma | Tramo izquierdo | Tramo derecho | Lectura estructural |
|---|---|---|---|---|
| `AS006` (Heye; procedencia desconocida) | `p7 = 105` (`g1`, grupo de 1 cuerda, `W:MB`, unión `T`) | `p1..p6` = `5+24+9+47+10+10` = **grupo `g0` completo** (`W`/`W:MB`) | `p8..p12` = `6+28+12+51+8` = `g2` **parcial** (falta `p13 = 15`; `g2 = 120`) | Alternancia «grupo de 6 → singleton»: **4/6** singletons igualan el total del grupo previo (`105=105`, `120=120`, `138=138`, `140=140`; fallan `127≠118`, `93≠102`) |
| `KH0277/UR047` (Museo Larco, `#3`) | `p30 = 100` (`g6`, singleton `W`, unión `U`) | `p20..p29` = `10×10` = **`g5` completo** (`W`, `R`) | `p31..p40` = `10×10` = **`g7` completo** (`W`/`W:AB`, `R`; `p40` `V`) | Tres grupos de diez cuerdas de valor `10` (`g3`, `g5`, `g7`); `2/4` singletons igualan el total del grupo previo (`60=60`, `100=100`). Igualdad aritméticamente trivial (cuenta decimal) |
| `KH0482/UR246` (Berlín, `VA 42607 d`, Pachacamac) | `p25 = 288` (`g5`, singleton `AB`, unión `U`) | `p17..p24` = `8+91+6+7+147+9+11+9` = **`g4` completo** (`AB`, `V`) | `p26..p32` = `8+95+5+11+151+11+7` = `g6` **parcial** (falta `p33 = 18`; `g6 = 306`) | `1/3` singletons igualan el total previo (`288=288`; `290≠211`, `316≠306`). Los grupos `g4` y `g6` comparten perfil (dos cuerdas grandes `91/147` vs. `95/151` entre pequeñas) |

**Lectura.** En los tres casos la cuerda suma es un **grupo de una sola cuerda que totaliza el grupo completo inmediatamente anterior**, una convención de totalización de grupo ya conocida; la igualdad con el lado derecho es completa solo en `KH0277` (donde es trivial: `10×10`) y en `AS006` y `KH0482` es un **tramo parcial** del grupo siguiente. La señal positiva de `P08.1b` es real pero es de **totalización unilateral de grupo**, no de una ecuación bilateral `L = S = R`.

**Repetición en el mismo archivo/lote** (valor `S`, tramos exactos, ventana completa, secuencia de colores del grupo y `PPS_local` sin filtro en los hermanos): ningún hermano repite `S`, ni los tramos, ni la ventana — `AS006` frente a `AS001–AS005`, `AS007` (Heye); `KH0277` frente a `KH0275`, `KH0276`, `KH0278`, `KH0279` (Larco); `KH0482` frente a `KH0478–KH0481` (lote Berlín `VA42607`). Solo coincide la firma trivial de color del singleton (`AS004`, `AS007`, `KH0478`). Dentro del lote Berlín, `KH0478/UR242` tiene un `PPS_local` intra-grupo propio (`p64 = 170`, última cuerda de `g1`) de estructura distinta.

### 5.2 `PPS_local` con y sin post-filtro inter-grupo, frente a `M2` y `M_IG` ($B = 1\,000$)

| Detector | $S \ge$ | Obs (intra) | $E[M2]$ | obs/$E_{M2}$ | $p_{M2}$ | $E[M_{IG}]$ | obs/$E_{M_{IG}}$ | $p_{M_{IG}}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sin filtro (incluye intra-grupo) | 20 | 33 (23) | 20.49 | 1.61 | 0.007 | 25.22 | 1.31 | 0.043 |
| Sin filtro (incluye intra-grupo) | 50 | 12 (6) | 4.97 | 2.42 | 0.004 | 11.06 | 1.08 | 0.411 |
| Sin filtro (incluye intra-grupo) | 100 | 5 (2) | 1.13 | 4.42 | 0.007 | 4.54 | 1.10 | 0.474 |
| Con filtro KFG | 20 | 10 | 7.92 | 1.26 | 0.275 | 11.28 | 0.89 | 0.760 |
| Con filtro KFG | 50 | 6 | 2.62 | 2.29 | 0.049 | 6.30 | 0.95 | 0.663 |
| Con filtro KFG | 100 | 3 | 0.63 | 4.79 | 0.024 | 2.13 | 1.41 | 0.321 |

Quipus con $\ge 1$ `PPS_local` sin filtro y $S \ge 100$: `AS006` (`p7=105`), `KH0277/UR047` (`p30=100`), `KH0482/UR246` (`p25=288`), y dos nuevos intra-grupo, `KH0123/UR1109` (`p175=200` entre una serie de colgantes de valor `100`: `100+100`, trivial) y `KH0478/UR242` (`p64=170`).

**Lectura.** Quitar el post-filtro sí destapa Equal Sums locales en exceso sobre `M2` en los tres umbrales (`1.6–4.4×`, $p_{M2} \le 0.007$; `23/33` intra-grupo en $S \ge 20$). Pero frente a `M_IG`, que conserva el total y la escala de cada grupo, el exceso desaparece en $S \ge 50$ y $S \ge 100$ (`obs/E ≈ 1.1`) y en $S \ge 20$ queda marginal (`1.31×`, $p = 0.043$, sin corrección). Por tanto, el exceso sobre `M2` se explica por la **organización de los grupos** (totales de grupo y grupos homogéneos como `10×10` o series de `100`), no por una colocación de los valores dentro del grupo que construya igualdades bilaterales. Un `P08b` confirmatorio debería preregistrar la hipótesis unilateral «singleton = total del grupo adyacente» con `M_IG` como nulo primario, no el criterio bilateral.

### 5.3 Cruce `P08 × P07b` (`C5`)

| Quipu | `PPS_local` (sin filtro) | Unidad(es) P07b | Pares P07b | min $p_{\text{real}}$ (par, clase) | min $q_{\text{BH},w}$ |
|---|---:|---|---:|---|---:|
| `AS006` | 1 | — (Heye, procedencia `Unknown`: sin lote R1/R2 ni procedencia R3) | 0 | — | — |
| `KH0277/UR047` | 1 | — (Museo Larco: `R2` desactivado por numeración ordinal, `[E5]`) | 0 | — | — |
| `KH0482/UR246` | 1 | lote `KH0478–KH0482` (`VA42607`); `procedencia:pachacamac` | 76 | `0.078` (`KH0451~KH0482`, `INDETERMINADO_VALORES`) | 1.00 |
| `KH0326/UR090` | 0 | `procedencia:santa` | 5 | `0.196` (`KH0326~KH0328`, `INDETERMINADO_VALORES`) | 1.00 |
| `KH0696` | — (`p32=149` en el Excel) | — (fuera del Corpus Maestro y del universo P07b) | 0 | — | — |
| `KH0323/UR087` (máx. `PPS_local` = 5) | 5 | `procedencia:santa` | 6 | `0.294` (`KH0323~KH0325`) | 1.00 |

Ninguno de los quipus con Equal Sums locales, ni los casos insignia `KH0326`/`KH0696`, pertenece a una unidad de archivo con exceso estructural en `P07b`: todos los pares que los incluyen tienen `q_BH_w = 1.00` y la influencia de sus unidades sobre `F1a` al dejarlas fuera es despreciable ($|\Delta p| \le 0.0073$). No hay asociación observable entre Equal Sums locales y plantillas intra-archivo; con tan pocos casos, el cruce carece de potencia para descartarla.

### 5.4 Cierre forense posterior (`P08b` §7): las 3 sumas locales caras y `KH0696 p32` son cuerdas superiores (`T`)

La auditoría forense post-hoc del protocolo de seguimiento `P08b` (`analisis/43_totalizacion_singleton/02_anexo_posthoc_T_P08b.py` → `anexo_posthoc_T_P08b.json`, cruzando contra OKR `khipu.db` y `KH0696.xlsx`) resolvió definitivamente el origen físico de estos casos: **los tres Equal Sums locales caros supervivientes de `P08.1b` son cuerdas superiores (`T`) codificadas como colgantes `p#` en KFG** —`AS006 p7 = 105` (`union = 'T'`), `KH0277 p30 = 100` (gemelo exacto de `t3` en OKR) y `KH0482 p25 = 288` (`CORD_CLASSIFICATION = 'T'`, `t3` en OKR)— y `KH0696 p32 = 149` lleva en `KH0696.xlsx` la nota física *«Loop thru P33-p38, animal fiber (hair?) thru cord, two ply cord»* (cuerda superior/recolectora). En consecuencia, el residuo local observado en `P08.1b` también procede de la inclusión de cuerdas superiores (`T`) dentro de la tabla de colgantes de KFG y no de colgantes ordinarios.
