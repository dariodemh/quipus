# Preregistro P07 — Búsqueda de copias «de plantilla» (color y estructura con valores distintos) (v1.1 post-equipo-rojo)

- **ID:** `P07`
- **Fecha de congelación:** 2026-12-02 (revisión pre-hash tras auditoría adversarial independiente con Claude Opus via CLI)
- **Semilla fija:** `20261202` (semilla determinista por par = `sha256("20261202|" + min(idA,idB) + "|" + max(idA,idB))[:8]` como entero sin signo de 32 bits, independiente del orden de iteración)
- **Entorno congelado:** Python `3.13.14`, numpy `2.3.5`, pandas `2.3.3`, numba `0.68.0`
- **Origen:** Punto pendiente §5 y §7.2 de `analisis/14_copias/informe.md` («alinear las secuencias de color con nulo de bloques dentro de cada registrador y ver si hay pares que copian el color y no los valores; es la contraparte sin sesgo de selección del resultado "valor = contenido"»).
- **Objetivo:** Determinar si existen en el Corpus Maestro (689 quipus) pares de quipus que compartan una **plantilla cromática y/o estructural** específica pero contengan **valores numéricos distintos**, separando copias de valor conocidas, plantillas con actualización numérica coherente, plantillas de registros paralelos independientes y formularios genéricos del corpus.

## 0. Insumos congelados (SHA-256) y registro de cambios v1.0 → v1.1

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| `analisis/36_corpus_maestro/maestro_quipus.csv` | 87 401 | `39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0` |
| `analisis/36_corpus_maestro/maestro_cuerdas.csv` | 8 621 813 | `52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f` |
| `analisis/04_concordancias/resultados/pares_significativos.csv` | 8 326 | `c293329951ba15861a9f53e72ddc578fe0ff04133fae0223905dee42f57fed6d` |
| `analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json` | 1 543 | `0a711570bea3f05f0da36a5754a1169921e1da286122b3f5e9bf25c84b56a407` |

**Cambios aplicados tras red-team pre-hash de Claude Opus (B1–B7, R1–R8):**
- `B1`: Permutación secuencial Besag–Clifford hasta $h = 10$ excedencias o $L = 2 \times 10^6$ ($p_{\min} = 5 \times 10^{-7} < 0.05/m_A = 1.09 \times 10^{-6}$ y $< 0.05/m_B = 7.44 \times 10^{-7}$), más regla `SIN_RESOLUCION` y respaldo Gumbel/Karlin–Altschul validado en señuelos. Denominadores $m_A$ y $m_B$ congelados antes de alinear.
- `B2`: $p$ primario único de unión-intersección $p_{\text{par}} = \max(p_{N1}, p_{N2}, p_{N3})$ y **una sola** corrección BH por cohorte; cribado $B_0$ incluye los tres nulos (N1, N2 y N3).
- `B3`: Degeneración de N2 controlada: columna fuente exacta `grupo` de `maestro_cuerdas.csv`, caída a bloques $L=5$ elevada a $g \le 7$ grupos, cálculo del número de permutaciones distintas $D$ y etiqueta `NO_EVALUABLE_N2` cuando $1/D > 0.05/m_A$.
- `B4`: Cohorte B completamente especificada (`n_subsidiarias_del_grupo`, puntaje exacto para $\pm 1$ y criterio propio `q_B < 0.05` + `p_NMI < 0.01`).
- `B5`: Control de especificidad recíproca (`S(A,B) > P99` de `{S(A,X)}` y `{S(B,X)}` entre quipus del mismo `reg` con longitud dentro de $\pm 30\%$, reportando `z_fila(A)` y `z_fila(B)`).
- `B6`: Control negativo no tautológico con 20 corpus señuelo inter-registrador (biyección aleatoria de colores que preserva frecuencias).
- `B7`: Benchmark de potencia sembrada (longitudes 10, 15, 20, 30 sobre 100 quipus aleatorios) y veredicto `SIN_POTENCIA`.
- `R1–R8`: `ZONA_GRIS_MIXTA` (`0.25–0.40`), requisito `n_anudados_alineados >= 8`, `exceso_exacto = obs - E_nulo`, tolerancia restringida a `min(v) >= 10`, nulo estratificado para `rho_val`, piso de discordancia `-1.0` bit, sensibilidad Benjamini–Yekutieli (BY) y componentes conexas para familias.

## 1. Datos, elegibilidad y denominadores congelados

- **Secuencia cromática:** colgantes de nivel 0 (`nivel == 0` y `tipo == 'p'`) en `orden`, reteniendo solo colgantes con `color` no nulo y no vacío (nunca `"nan"`). Los límites de grupo se toman literalmente de la columna `grupo` de `maestro_cuerdas.csv`.
- **Asignación de registrador (`reg`):** `AS` si `as_id` no es vacío o `ur_id` empieza por `UR1` (longitud $\ge 6$); en otro caso prefijo de `kfg_id` (`UR`, `AS`, `HP`, `MM`, `QU`, `JC`, `KH`). Se excluye `UNK`.
- **Denominadores congelados (calculados antes de alinear):**
  - **Cohorte A (intra-registrador, color exacto):** 513 quipus con $\ge 10$ colgantes con color y $\ge 2$ colores distintos (`UR`: 238, `AS`: 182, `HP`: 45, `QU`: 20, `MM`: 14, `JC`: 13, `KH`: 1) $\implies$ **$m_A = 46\,023$ pares**. Umbral BH rango 1: $1.086 \times 10^{-6}$.
  - **Cohorte B (corpus completo, estructura de grupos):** 367 quipus con $\ge 5$ grupos no nulos (`grupo` no nulo) y $\ge 2$ tamaños distintos de grupo $\implies$ **$m_B = 67\,161$ pares**. Umbral BH rango 1: $7.445 \times 10^{-7}$.

## 2. Estadísticos de alineamiento, nulos y resolución secuencial

### 2.1 Cohorte A (alineamiento cromático intra-registrador)
- **Alineamiento:** Smith–Waterman local en ambos sentidos (directo e invertido; el estadístico es el máximo de ambas orientaciones, y se toma el máximo de ambas orientaciones dentro de **cada** réplica nula), penalización de hueco lineal $g = 4.0$ bits, matriz log-odds en bits sobre la composición conjunta del par (suavizado $+0.5$):
  - coincidencia exacta (`color_A == color_B`): $\log_2(0.80 / f_{\text{par}}(c))$;
  - coincidencia parcial (`color_base_A == color_base_B`, distinto detalle): $\max(0.0, \log_2(0.10 / f_{\text{base,par}}(c_{\text{base}})))$;
  - discordancia: $\min(-1.0, \log_2(0.10 / \max(1 - f_{\text{base,par}}, 10^{-3})))$ (piso de penalización $-1.0$ bit).
- **Filtro mínimo del tramo alineado:** $\ge 10$ colgantes alineados, $\ge 3$ colores distintos en ambos quipus dentro del tramo y entropía de Shannon $H \ge 1.0$ bits en ambos quipus dentro del tramo. Los pares que no cumplen este filtro en el alineamiento observado reciben $p = 1.0$ (pero permanecen en el denominador $m_A$).
- **Tres nulos en competencia (prueba de unión-intersección $p_{\text{par}} = \max(p_{N1}, p_{N2}, p_{N3})$):**
  - **N1 (rachas):** permutación de las rachas maximales `(color, longitud)` de cada quipu.
  - **N2 (bloques de grupo):** permutación de los grupos completos (`grupo`) de cada quipu cuando el quipu tiene $g \ge 8$ grupos (y permutaciones distintas $D$ suficientes); si $g \le 7$, caída explícita a bloques contiguos de longitud $L = 5$ con fase aleatoria. Para todo par se calcula el número máximo de permutaciones distintas $D = \min(D_A \cdot D_B, 10^{12})$ contando secuencias de grupo idénticas como intercambiables; si $1/D > 0.05/m_A$ en el modo de grupos (sin caída $g \le 7$), el par se marca `NO_EVALUABLE_N2` (no cuenta como negativo ni como artefacto).
  - **N3 (bloques fijos $L = 5$ con fase aleatoria):** análogo directo a `04_concordancias`.
- **Resolución Besag–Clifford y BH-FDR única:**
  1. Etapa 0: todos los pares elegibles (que pasan el filtro de tramo) reciben $B_0 = 50$ réplicas en **N1, N2 y N3**.
  2. Etapa 1: todo par con $\max(p_{N1}, p_{N2}, p_{N3}) \le 0.06$ recibe $B_1 = 2\,000$ réplicas en los tres nulos.
  3. Etapa 2 (Besag–Clifford secuencial): todo par con $\max(p_{N1}, p_{N2}, p_{N3}) \le 0.005$ entra en muestreo secuencial por cada nulo que siga $\le 0.005$, deteniéndose al alcanzar $h = 10$ excedencias (entonces $p = h / n_{\text{iter}}$) o el techo $L = 2 \times 10^6$ (entonces $p = (h + 1) / (L + 1)$).
  4. **Regla de resolución:** si algún par top queda en techo con $1/(L+1) > 0.05/m_A$, declarar `SIN_RESOLUCION`. Como respaldo descriptivo (no sustituto del $p$ empírico), se ajusta una cola Gumbel/Karlin–Altschul por par sobre las 2 000 réplicas de N2 y se valida su calibración en los corpus señuelo.
  5. **Una sola corrección BH-FDR** sobre $p_{\text{par}} = \max(p_{N1}, p_{N2}, p_{N3})$ en los $m_A$ pares, reportando **Benjamini–Yekutieli (BY)** como análisis de sensibilidad por dependencia entre pares.

### 2.2 Cohorte B (alineamiento estructural de grupos, corpus completo)
- **Secuencia de cada quipu:** lista ordenada de tuplas `(n_colgantes, n_subsidiarias_del_grupo)` por cada grupo no nulo (`grupo`).
- **Puntaje Smith–Waterman local (ambos sentidos, hueco $g = 4.0$ bits):** sobre la composición conjunta del par de tamaños de grupo $f_{\text{par}}(k)$ (suavizado $+0.5$):
  - coincidencia exacta de `n_colgantes`: $s_{\text{ex}} = \log_2(0.80 / f_{\text{par}}(k))$, más un bono de $+0.5$ bits si coincide también la presencia de subsidiarias (`(n_sub_A > 0) == (n_sub_B > 0)` cuando ambos tienen $>0$ o ambos $0$ y al menos un quipu tiene subsidiarias);
  - coincidencia tolerante (`|k_A - k_B| == 1` con $\min(k_A, k_B) \ge 3$): $s_{\text{tol}} = 0.5 \cdot \min(s_{\text{ex}}(k_A), s_{\text{ex}}(k_B))$;
  - discordancia: $\min(-1.0, \log_2(0.10 / \max(1 - f_{\text{par}}(k_A) - f_{\text{par}}(k_B), 10^{-3})))$.
- **Nulos y criterio propio de Cohorte B:** permutación de grupos (`N_B1`) y permutación por bloques de 3 grupos (`N_B2`, caída a permutación simple si $g \le 7$), con $p_B = \max(p_{B1}, p_{B2})$ bajo el mismo esquema Besag–Clifford ($L = 2 \times 10^6$) y una sola BH sobre $m_B = 67\,161$ pares. Filtro mínimo: $\ge 5$ grupos alineados con $\ge 2$ tamaños distintos. Para los pares con $q_B < 0.05$, se evalúa conservación de partición cromática invariante a etiquetas (**NMI** de `color_base` sobre las cuerdas de los grupos alineados, 2 000 permutaciones de bloques de grupo dentro del tramo, requiriendo $p_{\text{NMI}} < 0.01$ para validar coincidencia cromática inter-registrador).

## 3. Control de especificidad y separación valor vs. plantilla

Para cada par con $q_{\text{BH}} < 0.05$ en Cohorte A (o $q_B < 0.05$ y $p_{\text{NMI}} < 0.01$ en Cohorte B):
1. **Especificidad recíproca (contra formularios genéricos del corpus, B5):** en Cohorte A se calcula la distribución de puntuaciones $\{S(A, X)\}$ y $\{S(B, X)\}$ frente a todos los demás quipus $X$ del mismo `reg` cuya longitud esté dentro de $\pm 30\%$ de la del compañero (mínimo 10 comparadores; si hay menos de 10, se amplía al registrador completo). Se exige **especificidad recíproca**: $S(A,B) > P_{99}(\{S(A,X)\})$ **y** $S(A,B) > P_{99}(\{S(B,X)\})$, y se reportan `z_fila(A)` y `z_fila(B)`. Un par que falla esta regla se etiqueta `FORMULARIO_GENERICO_DEL_CORPUS`.
2. **Evaluación de valores en el tramo alineado:** sobre los colgantes alineados con ambos valores anudados ($v_A > 0$ y $v_B > 0$, exigiendo `n_anudados_alineados >= 8`; si $< 8$, clase `INDETERMINADO_VALORES`):
   - `tasa_exacta_val` y `exceso_exacto = tasa_exacta_val - E_nulo` (1 000 permutaciones de los valores de B dentro del tramo);
   - `tasa_tol_val` restringida a pares con $\min(v_A, v_B) \ge 10$ y $|v_A - v_B| \in \{0, 1, 10, 100, 1000\}$;
   - `rho_val` (Spearman) probado contra un nulo estratificado dentro de `(posición_en_grupo × clase_de_dígitos)` (1 000 permutaciones) para evitar confusión por estructura del formulario;
   - `cv_ratio` (coeficiente de variación de $v_B / v_A$) frente al nulo intra-tramo (1 000 permutaciones).

**Clasificación congelada (orden estricto):**
1. `COPIA_DE_VALOR_CONOCIDA`: par presente en `04_concordancias` o `issue2_tabla_compartida_20261202.json`, o con `tasa_exacta_val >= 0.40`.
2. `FORMULARIO_GENERICO_DEL_CORPUS`: pasa BH pero falla especificidad recíproca $> P_{99}$.
3. `ZONA_GRIS_MIXTA`: $0.25 \le \text{tasa\_exacta\_val} < 0.40$ (se reporta íntegra, no cuenta para el veredicto).
4. `INDETERMINADO_VALORES`: `n_anudados_alineados < 8`.
5. `COPIA_DE_PLANTILLA_ACTUALIZADA`: par nuevo con especificidad recíproca, `tasa_exacta_val < 0.25` (y `exceso_exacto < 0.15`), y relación numérica coherente (`rho_val >= 0.50` con $p_{\text{estrat}} < 0.01$ o `cv_ratio` menor que el nulo con $p_{\text{perm}} < 0.01$).
6. `COPIA_DE_PLANTILLA_INDEPENDIENTE`: mismo criterio con `tasa_exacta_val < 0.25` (y `exceso_exacto < 0.15`), sin relación numérica coherente.

La desduplicación por «familias independientes» se define mediante las **componentes conexas** del grafo de pares que pasan `q_BH < 0.05`.

## 4. Controles obligatorios (calibración y potencia) y veredicto binario

- **Control negativo señuelo (no tautológico, B6):** construir **20 corpus señuelo** emparejando quipus `UR` contra `AS` (donde los vocabularios son independientes y las parejas de mismo objeto conocidas se excluyen), reetiquetando los colores de `AS` mediante una biyección aleatoria que preserva las frecuencias de color de `UR`, y pasarlos por el pipeline completo de Cohorte A. Requisito: FDR empírico medio $\le 0.05$.
- **Benchmark de potencia sembrada (B7):** sembrar plantillas sintéticas (secuencia de color copiada de un quipu donante con valores redibujados independientemente del quipu receptor) de longitudes $L \in \{10, 15, 20, 30\}$ en **100 pares al azar** dentro de `UR`/`AS`, y medir la tasa de recuperación a `q_BH < 0.05` (además de comprobar recuperación de `UR118~UR119` y de las copias intra-registrador con color conservado de `14_copias`: `UR053B~C`, `UR064~068`, `UR066~067`, `UR006~009`).
- **Veredicto binario congelado de `P07` (orden estricto):**
  1. `SIN_RESOLUCION`: si el techo Besag–Clifford impide resolver BH ($1/(L+1) > 0.05/m$).
  2. `SIN_POTENCIA`: si la potencia sembrada en longitud $\ge 15$ es $< 0.50$ **o** no se recupera `UR118~UR119` (en Cohorte A o B).
  3. `DESCALIBRADO`: si el FDR empírico en los 20 corpus señuelo supera $0.05$.
  4. `PLANTILLAS_ACTUALIZADAS_CONFIRMADAS`: existen $\ge 1$ familias independientes `COPIA_DE_PLANTILLA_ACTUALIZADA`.
  5. `SOLO_PLANTILLAS_PARALELAS_SIN_ACTUALIZACION`: 0 familias actualizadas, pero $\ge 1$ familias nuevas `COPIA_DE_PLANTILLA_INDEPENDIENTE` (distintas de `UR118~UR119`).
  6. `NEGATIVO_CON_POTENCIA_VERIFICADA`: 0 familias de plantilla nuevas pese a potencia $\ge 0.50$ y calibración verificada.
