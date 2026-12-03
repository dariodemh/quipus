# Preregistro P08b — Totalización de grupos por cuerdas aisladas («singletons») y por bloques de grupos (v1.1 post-equipo-rojo)

- **ID:** `P08b`
- **Estado:** `v1.1 post-equipo-rojo` (sellado en `MANIFEST_SHA256.csv` como `P08b`, junto con `P08b_compuerta` y `P08b_expuestos`). Incorpora los 10 bloqueantes `B1–B10` y las 10 recomendaciones `R1–R10` de la auditoría adversarial de `v1.0` (veredicto de entonces: «NO SELLAR»). La correspondencia está en §8.
- **Fecha de redacción:** 2026-12-02 (`v1.0`); 2026-12-03 (`v1.1`)
- **Semilla fija:** `20261204`
- **Réplicas:** $B = 10\,000$ en toda prueba que use nulo de permutación ($p_{\min} = 1/10\,001 \approx 10^{-4} \ll 0.05/5 = 0.01$), salvo donde se fija enumeración exacta.
- **Entorno congelado:** Python `3.13.14`, numpy `2.3.5`, pandas `2.3.3`, numba `0.68.0` (igual que `P08`)
- **Origen:** `analisis/41_auditoria_equal_sums/informe.md` §5 (anexo exploratorio post-hoc `C5` de `P08`). Allí se vio que los 3 casos locales y caros de `P08.1b` (`AS006`, `KH0277/UR047`, `KH0482/UR246`) no son ecuaciones bilaterales `L = S = R`, sino **una cuerda colgante aislada en un grupo propio (`len(grupo) == 1`) cuyo valor iguala la suma total del grupo completo adyacente**. En `KH0696`, `p32 = 149` es una cuerda aislada que iguala la suma de los tres grupos completos anteriores (`g1 + g2 + g3`).
- **Objetivo:** Poner a prueba, **fuera de la muestra que generó la hipótesis**, si la totalización por singleton es una convención extendida en el corpus, en qué dirección se lee, si se extiende a bloques de varios grupos, si se marca físicamente y en qué quipus concretos aparece. La familia es Holm exacta con $m = 5$ y un único $p$ primario por prueba.

## 0. Insumos congelados, exposición previa y compuerta de datos

### 0.1 Insumos (SHA-256)

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| `analisis/36_corpus_maestro/maestro_quipus.csv` | 87 401 | `39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0` |
| `analisis/36_corpus_maestro/maestro_cuerdas.csv` | 8 621 813 | `52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f` |
| `analisis/41_auditoria_equal_sums/insumos/KH0696.xlsx` (desc. 2026-12-02) | 13 167 | `2b051eb4ef2a7c1c918a200c94314ed3b42166ca5d5430fb5166f5ae1dbee81f` |
| `analisis/43_totalizacion_singleton/compuerta_P08b.json` (compuerta ciega ejecutada) | 2 225 | `091495cf3fb5efb5b7d1d8edc8f93dc8e345a0b2f6cf2688f44a04256ab9313d` |
| `analisis/43_totalizacion_singleton/quipus_expuestos_P08b.csv` (lista S-EXP, B9) | 974 | `286f438dd8404738c8812366f908d301ae1a8d44ff1a03aa18a5ffd9886804d2` |

Los dos primeros hashes se copian de `P08 v1.1` §0 y los dos últimos son los de los archivos que generó `00_compuerta_P08b.py`. **El script `01` vuelve a calcular todos antes de leer cualquier dato.** Si alguno no coincide, la ejecución se aborta con estado `INSUMOS_ALTERADOS` y no se corre ningún nulo. Las definiciones de `P01.3b` (cuerdas superiores `T`) y `P03.4` (`KH0674`) que usa el §5 se importan **sin cambios** de sus preregistros sellados, citados por su hash en `MANIFEST_SHA256.csv`.

### 0.2 Exposición previa (declaración anti-HARKing)

1. **Quipus motivadores, excluidos de la muestra confirmatoria primaria:** `AS006` (`KH0006`), `KH0277/UR047`, `KH0482/UR246` y `KH0696`. Se analizaron cuerda a cuerda en `P08` §5.1 y en ellos se vio el patrón por primera vez. Se reportan aparte (§4.3), sin $p$ inferencial. Con las reglas de §1 aportan `6`, `4`, `4` y `0` singletons elegibles.
   - *Nota:* `KH0696` **no pertenece** al Corpus Maestro de 689 quipus (solo existe en `KH0696.xlsx`; la compuerta lo verifica: `KH0696_en_maestro = false`). Su exclusión del recuento sobre `maestro_cuerdas.csv` es nominal. La diferencia `141 → 138` quipus y `379 → 365` singletons se debe a los otros tres.
2. **Quipus expuestos (S-EXP, B9).** Otros quipus vistos en `P08` §5 o en `P03.4`, que no motivaron el patrón singleton: se mantienen en la muestra confirmatoria, pero se declaran por ID en `quipus_expuestos_P08b.csv` (SHA-256 en §0.1). Son **17**: `KH0123/UR1109` (`p175 = 200`, intra-grupo), `KH0478/UR242` (`p64 = 170`, última cuerda de `g1`), `KH0323/UR087`, los hermanos de archivo `AS001–AS005`, `AS007`, `KH0275`, `KH0276`, `KH0278`, `KH0279`, `KH0479–KH0481`, y `KH0674` (`P03.4`, cuerda de borde intra-grupo, misma convención de sumas). Entre todos aportan **30** singletons confirmatorios en **9** quipus. En `P08` §5.1 se inspeccionaron sus *singletons* solo para buscar repeticiones de `S`, de tramos y de color; no se buscó totalización singleton→grupo. En `P01.3b` las cuerdas `T` se evaluaron en agregado; no consta inspección quipu a quipu fuera de `KH0674`. La sensibilidad S-EXP repite `P08b.1`, `P08b.3` y `P08b.5` **excluyendo estos 17 quipus** y **sí tiene efecto en el veredicto** (§6, sufijo `_DEPENDE_DE_EXPUESTOS`).
3. **Conocimiento previo del recuento ciego a sumas:** los conteos de §0.3 se midieron con `00_compuerta_P08b.py` solo con el esqueleto (`grupo`, `nivel`, `tipo`, `orden`, `valor > 0`, `valor >= 10`, `valor >= 20`, `color_base` nulo o no, `held_out`). **No se calculó ninguna suma de grupo ni ninguna igualdad** sobre los 138 quipus confirmatorios (`ciego_a_sumas = true` en la compuerta). Se declara que el autor conoce la literatura (Urton, Ascher & Ascher) sobre cuerdas de totalización de grupo. La hipótesis no es nueva en sentido absoluto; lo nuevo es su **cuantificación calibrada en todo el corpus**.
4. **`held_out == 1`:** contiene solo `1` singleton elegible (`1` quipu). **No se gasta alfa en una prueba separada de `held_out`**: se reporta descriptivamente (acierto sí/no, valores) y ese quipu se queda dentro de la muestra confirmatoria.

### 0.3 Compuerta de datos (ejecutada y superada; `01` debe reproducirla exactamente)

`00_compuerta_P08b.py` se ejecutó con las reglas de §1.1 (`v1.1`) y devolvió `estado = COMPUERTA_SUPERADA`. Valores congelados (todos sobre `maestro_cuerdas.csv`, 689 quipus):

| Recuento ciego | Valor congelado |
|---|---:|
| Duplicados `(kh_id, orden)` en colgantes primarios (B7-iv) | `0` |
| Quipus con colgantes primarios / sin ellos | `689` / `0` |
| `grupo` por quipu (B7-i): solo `0` / solo `≥ 1` / mezcla `0` y `≥ 1` / todo nulo | `88` / `1` / `596` / `4` |
| Quipus con algún `grupo` nulo / cuerdas primarias con `grupo` nulo / `grupo` no entero | `6` / `247` / `0` |
| Rachas singleton (`ℓ == 1`) / quipus que las contienen | `5 686` / `348` |
| Singletons con `valor` no entero o nulo (R8) | `0` |
| Singletons elegibles en el corpus (§1.2) / quipus | `379` / `141` |
| Muestra confirmatoria $N_{\text{conf}}$ / $Q_{\text{conf}}$ (sin motivadores) | `365` / `138` |
| $N_{\text{conf}}$ por $J_v$ del quipu (B2c): $\le 1$ / $= 2$ / $= 3$ / $\ge 4$ | `27` / `13` / `14` / `311` |
| $N_{\text{conf}}$ informativos para `M_grp` ($J_v \ge 2$) / fracción (R2) | `338` / `0.926` |
| Con vecino válido solo a la izquierda / solo a la derecha / a ambos lados | `83` / `78` / `204` |
| `P08b.2`: $N_{\text{both}}$ / quipus con algún singleton a ambos lados | `204` / `61` |
| `P08b.3`: singletons con $v^{obs} \ge 20$ / quipus | `305` / `118` |
| `P08b.5`: quipus con $\ge 2$ elegibles / de ellos con $J_v \ge 4$ ($K$) / singletons en esos $K$ | `58` / `48` / `263` |
| Elegibles confirmatorios sin `color_base` | `3` |
| Elegibles en `held_out == 1` / quipus | `1` / `1` |
| Quipus con $\ge 90\,\%$ de rachas singleton (R10) | `58` |
| Expuestos S-EXP: quipus / singletons confirmatorios / quipus con elegibles | `17` / `30` / `9` |

- `01_ejecutar_P08b.py` recalcula estos recuentos antes de calcular cualquier suma. Si alguno difiere, aborta con estado `COMPUERTA_FALLADA`; la discrepancia se documenta y, antes de ver ninguna igualdad, se emite `v1.2` con la definición corregida.
- **Columnas** (nombres reales verificados por la compuerta, con cobertura sobre colgantes primarios o sobre `maestro_quipus.csv`): `color_base` `0.9707`, `union` `0.9673`, `largo` `0.9851` (en `maestro_cuerdas.csv`); `region` `0.9594`, `museo` `0.9971`, `created_by` (registrador) `0.9202` (en `maestro_quipus.csv`). Todas superan el $50\,\%$. Si en `01` alguna faltara, la prueba o el desglose afectado queda `NO_EVALUABLE`; en Holm entra con $p = 1.0$ y **sin reducir $m$**.

## 1. Definiciones exactas

### 1.1 Secuencia de colgantes y rachas (B7)

Para cada quipu $q$:
1. **(B7-iii)** Se eliminan **antes de formar rachas** todas las cuerdas con `tipo != 'p'` o `nivel > 0`. Queda la secuencia de colgantes primarios.
2. **(B7-iv)** Se ordena por `orden` ascendente; los empates se resuelven por el orden de fila del CSV. Si existe algún duplicado `(kh_id, orden)` entre colgantes primarios, la compuerta aborta (recuento congelado: `0`).
3. **(B7-i)** `grupo` se lee como entero. **`grupo == 0` es un identificador de grupo real (`g0`), no un código de «sin asignar».** Justificación: en 596 de los 689 quipus el `0` convive con valores $\ge 1$ y en 88 es el único valor; tratarlo como nulo borraría el primer grupo de casi todo el corpus. Solo es nulo el `grupo` vacío o no numérico (`247` cuerdas en `6` quipus; `4` quipus sin ningún `grupo`).
4. **(B7-ii)** Las cuerdas con `grupo` nulo se eliminan de la secuencia **y rompen la adyacencia**: dividen la secuencia en segmentos, y dos rachas de segmentos distintos nunca son vecinas. Un singleton separado de un grupo por una cuerda nula no tiene ese vecino.
5. `valor` nulo o no entero se trata como `0` en las sumas y cuenta como «no anudado» (recuento congelado entre singletons: `0`; se reporta el recuento en grupos).
6. **Racha:** subsecuencia maximal de cuerdas consecutivas del mismo segmento con el mismo `grupo`. Las rachas $R_1, \dots, R_J$ se indexan por posición. Si un mismo identificador `grupo` reaparece de forma no contigua, cada aparición es una racha distinta.
7. Para cada racha: $\ell_j = |R_j|$ (longitud), $a_j = \#\{c \in R_j : v_c > 0\}$ (cuerdas anudadas) y $S_j = \sum_{c \in R_j} v_c$ (suma).

### 1.2 Singleton elegible y grupo multi-cuerda válido

- **Grupo multi-cuerda válido:** racha con $\ell_j \ge 2$ **y** $a_j \ge 2$. Así quedan fuera las igualdades triviales como `100 = 100 + 0 + 0`. $J_{v,q}$ es el número de grupos válidos del quipu.
- **Singleton elegible:** racha $R_i$ con $\ell_i = 1$, cuyo valor $v_i$ es entero, $v_i \ge 10$, y que tiene **al menos una racha inmediatamente vecina en su mismo segmento** ($R_{i-1}$ o $R_{i+1}$) que es un grupo multi-cuerda válido.
- **Lado disponible:** $L_i = 1$ si $R_{i-1}$ existe, está en el mismo segmento y es válido; $D_i = 1$ si lo es $R_{i+1}$.
- El conjunto elegible, $L_i$, $D_i$, $N_{\text{conf}}$ y el conjunto de `P08b.3` ($v_i^{obs} \ge 20$) se fijan **una vez, sobre los datos observados**, y no cambian en ninguna réplica de ningún nulo (B1, B5).

### 1.3 Aciertos

- **Acierto izquierdo exacto:** $L_i = 1$ y $v_i = S_{i-1}$. **Derecho:** $D_i = 1$ y $v_i = S_{i+1}$.
- **Acierto unilateral (`P08b.1`):** $H_i = \mathbb{1}[\text{izq} \lor \text{der}]$. Cada singleton cuenta **como máximo una vez**.
- **Acierto acumulado multi-grupo (`P08b.3`, B6):** solo para singletons con $v_i^{obs} \ge 20$.
  1. Antes de evaluar $k$ se **colapsan las rachas con $S_j = 0$** (singletons sin anudar y grupos con todas sus cuerdas en cero): no cuentan para $k$ ni detienen el bloque, pero sí se detiene el bloque en el **borde del segmento** (B7-ii).
  2. $k$ es el número de rachas con $S_j > 0$ en el bloque contiguo, a la izquierda ($R_{i-1}, R_{i-2}, \dots$) o a la derecha ($R_{i+1}, \dots$). **$k \le 6$** (fijado antes del sellado).
  3. El bloque puede incluir otros singletons, pero debe contener **al menos un grupo multi-cuerda válido** y $\ge 2$ cuerdas anudadas en total, y **no puede cruzar otro singleton elegible que ya acierte** ($H = 1$) por sí mismo: así no se suma dos veces un subtotal.
  4. $k_{\min}$ es el menor $k \in \{1, \dots, 6\}$ que acierta (por cualquier lado). $H^{(3)}_i = 1$ si existe acierto con algún $k \in \{2, \dots, 6\}$. Cada singleton cuenta una sola vez. Desglose obligatorio: {solo $k = 1$, solo $k \ge 2$, ambos}; «solo $k \ge 2$» exige que **no** exista acierto con $k = 1$.
- **Grupo de valores idénticos:** grupo cuyas cuerdas anudadas tienen todas el mismo valor (p. ej. `10×10`). Se decide **una vez, sobre los datos observados** (B5). Excluir los aciertos contra estos grupos es la sensibilidad obligatoria S-IDENT: en cada réplica se excluyen los aciertos contra los grupos que eran idénticos en el observado.
- **Tolerancia ±1** ($|v_i - S| \le 1$): solo como secundaria (S-TOL).

## 2. Nulos (los tres conservan intactos los ceros, los huecos, los límites de racha y segmento, `grupo`, colores y uniones)

- **`M2` (permutación por clase de dígitos, como `P08`):** en cada quipu se permutan los valores de **todos** los colgantes anudados de la secuencia §1.1 (singletons incluidos) dentro de su clase de número de dígitos (`1`, `2`, `3`, `4+`). Las posiciones con $v = 0$ no cambian. Como $v \ge 10$ se conserva dentro de las clases `2+`, el conjunto elegible es invariante. El conjunto de `P08b.3` **no** se recalcula: se usa el fijado con $v^{obs} \ge 20$ (B5), aunque un singleton reciba otro valor de dos dígitos por debajo o por encima de 20. R8: se reporta cuántos valores pasan de clase `3` a `4+` (no puede ocurrir dentro de la permutación; el recuento verifica que la clase se asigna antes de permutar).
- **`M_grp` (B1). Versión elegida:** en cada quipu se permutan **solo las rachas multi-cuerda válidas** ($\ell \ge 2 \land a_j \ge 2$) entre los índices de racha que ocupan las válidas. Las rachas con $\ell = 1$ y las multi-cuerda no válidas **quedan fijas** en su índice. Cada grupo válido se mueve como bloque, con su orden interno, sus ceros y su suma. La permutación es dentro del quipu y cruza segmentos: lo que se fija es qué índices son válidos, no qué grupo los ocupa.
  - **Por qué:** el esqueleto (qué índices son singleton, cuáles válidos y cuáles no válidos) es idéntico al observado, así que el conjunto elegible, $L_i$, $D_i$ y $N_{\text{conf}}$ son **invariantes en todas las réplicas**, coherente con $T_1$ definido sobre los $N_{\text{conf}}$ fijos (§3). Lo único que se rompe es *qué* grupo concreto queda junto a *qué* singleton, que es lo que afirma la hipótesis.
  - **Degeneración y enumeración exacta (B2):** el número de ordenaciones distintas **sobre lo que ve el estadístico** es $n_{\text{ord},q} = J_{v,q}! / \prod_s m_s!$, donde $m_s$ es la multiplicidad de cada suma distinta entre los $J_{v,q}$ grupos válidos. Si $n_{\text{ord},q} = 1$ (incluye $J_v \le 1$ y todos los grupos con la misma suma), el aporte del quipu es fijo y $p_{M\_grp,q} = 1$. El $p$ mínimo alcanzable por quipu es $p^{\min}_{M\_grp,q} = 1/n_{\text{ord},q}$ (con 2 grupos distintos, $\tfrac12$; con 3, $\tfrac16$). Si $n_{\text{ord},q} \le 10\,000$, `M_grp` por quipu (`P08b.5`) se calcula por **enumeración exacta**: $p = \#\{T \ge T_{obs}\} / n_{\text{ord},q}$. En las pruebas de corpus (`P08b.1`, `P08b.3`) se muestrea con $B = 10\,000$ en todos los quipus a la vez.
  - **Fracción informativa (B2c, R2):** de los $N_{\text{conf}} = 365$, `27` están en quipus con $J_v \le 1$ (sin información para `M_grp`), `13` con $J_v = 2$, `14` con $J_v = 3$ y `311` con $J_v \ge 4$; la fracción con $J_v \ge 2$ es `0.926` (`338`). El número de quipus con $n_{\text{ord}} = 1$ por sumas repetidas no se puede contar a ciegas; se reporta tras la ejecución.
- **`M_sing` (permutación solo entre singletons, grupos multi-cuerda intactos):** en cada quipu se permutan los valores de los singletons anudados (todas las rachas con $\ell = 1$ y $v > 0$) entre sí, dentro de su clase de dígitos. Los grupos multi-cuerda no se tocan. El conjunto elegible y el de `P08b.3` quedan fijos (los de §1.2). Mide si el acierto depende de que *ese* singleton esté en *esa* posición, o solo de que los singletons tengan la escala de las sumas de grupo.
  - **`M_sing_corpus` (secundaria, R7):** permuta los valores de singletons elegibles **entre quipus** dentro de estratos `clase de dígitos × region` (columna `region` de `maestro_quipus.csv`; `region` nula forma la categoría `SIN_REGION`). Un estrato con un solo elemento se fusiona con el estrato de solo `clase de dígitos`. Sirve para los quipus con un único singleton, donde `M_sing` intra-quipu es degenerado.
- **Por qué `M_IG` (`P08` §5.2) no sirve aquí:** `M_IG` permuta valores dentro de cada grupo. Con eso **no cambian ni el valor del singleton ni la suma de ningún grupo**, así que el estadístico `P08b.1` es invariante bajo `M_IG` y la prueba no tendría información.

**$p$ empíricos:** unilaterales superiores, $p = (1 + \#\{T^{(b)} \ge T_{\text{obs}}\}) / (B + 1)$, salvo enumeración exacta. **Subsemillas (R5):** `numpy.random.SeedSequence(20261204).spawn(7)` en el orden fijo `[M2, M_grp, M_sing, M_sing_corpus, P08b.4, P08b.2_signo, P08b.5]`. El hijo `P08b.5` se divide a su vez con `.spawn(K)` en orden ascendente de `kh_id` de los $K = 48$ quipus, y cada nieto se divide en `[M2, M_grp]`.

**Regla de unión-intersección (`P08b.1`, `P08b.3`, `P08b.5`; R9):** $p_{\text{prim}} = \max(p_{M2}, p_{M\_grp})$. Para rechazar hay que vencer a **ambos** nulos. Es válida y conservadora; se declara así. $p_{M2}$ y $p_{M\_grp}$ se reportan por separado en `resultados_P08b.json` como **no confirmatorios**.

## 3. Familia confirmatoria (Holm exacto, $m = 5$, $\alpha = 0.05$, un único $p$ primario por prueba)

Muestra primaria de todas las pruebas: los $Q_{\text{conf}} = 138$ quipus con $N_{\text{conf}} = 365$ singletons elegibles, **excluyendo motivadores** (§0.2). Las pruebas no evaluables entran con $p = 1.0$ sin reducir $m$.

**Criterio de tamaño (R1):** en `P08b.1` y `P08b.3` el exceso exige razón $T_{obs} / \max(E_{M2}, E_{M\_grp}) \ge 1.5$ **y** $T_{obs} - \max(E) \ge 3$. Si $\max(E) < 2$, la razón no se aplica y solo cuenta $T_{obs} - \max(E) \ge 3$.

| # | Test ID | Qué se prueba exactamente | $p$ primario único (entra a Holm) | Criterio binario congelado |
|---:|---|---|---|---|
| 1 | **P08b.1** | **Prevalencia de totalización unilateral por singleton.** $T_1 = \sum_i H_i$ sobre los $N_{\text{conf}} = 365$ singletons elegibles. | $\max(p_{M2}, p_{M\_grp})$ de $T_1$, con $B = 10\,000$ cada uno. | `TOTALIZACION_SINGLETON_REAL` si $p_{\text{Holm},1} < 0.05$ **y** criterio de tamaño (R1); si no, `SIN_EXCESO_SINGLETON`. |
| 2 | **P08b.2** | **Asimetría direccional, por quipu (B4).** Entre los $N_{\text{both}} = 204$ singletons con vecino válido a ambos lados (en $61$ quipus), por quipu: $n_{L,q}$ = aciertos solo izquierda, $n_{D,q}$ = solo derecha, $d_q = n_{L,q} - n_{D,q}$. Estadístico $T_2 = \sum_q d_q$. Los aciertos a ambos lados se reportan pero no entran. | Nulo de **cambio de signo por quipu** ($d_q \to \pm d_q$) sobre los $Q_2$ quipus con $d_q \ne 0$. Exacto si $2^{Q_2} \le 2^{14}$; si no, $B = 10\,000$. Bilateral: $p = \Pr(\lvert T_2^{(b)} \rvert \ge \lvert T_{2,obs} \rvert)$. Si $Q_2 = 0$, $p = 1.0$. | Si $p_{\text{Holm},2} < 0.05$: `TOTAL_DESPUES_DEL_GRUPO` cuando $T_2 > 0$ (el total sigue al grupo en el orden de `orden`) o `TOTAL_COMO_CABECERA` cuando $T_2 < 0$. Si no: `SIN_DIRECCION_PREFERENTE`. |
| 3 | **P08b.3** | **Totalización acumulada multi-grupo («`KH0696` generalizado»).** $T_3 = \sum_i H^{(3)}_i$ sobre los `305` singletons confirmatorios con $v_i^{obs} \ge 20$ (en `118` quipus), con $k \in \{2, \dots, 6\}$ según §1.3. | $\max(p_{M2}, p_{M\_grp})$ de $T_3$. | `TOTALIZACION_MULTIGRUPO_REAL` si $p_{\text{Holm},3} < 0.05$ **y** criterio de tamaño (R1); si no, `SIN_EXCESO_MULTIGRUPO`. |
| 4 | **P08b.4** | **Marcaje cromático diferencial (intra-quipu, B10).** Color: cadena exacta de `color_base` tras `strip().upper()`; los colores compuestos (`AB:W`, `AB-W`, …) son categorías propias. Los singletons sin `color_base` (`3`) se excluyen **antes** de decidir qué quipus son informativos. Entran los quipus con $\ge 1$ singleton sumador ($H_i = 1$) **y** $\ge 1$ no sumador. $X_i = 1$ si el color del singleton $\ne$ color modal de su **grupo de referencia** (vecino válido izquierdo si existe; si no, el derecho; fijado a priori, no depende del acierto). Empates de modas (incluido el grupo de 2 cuerdas y 2 colores): $X_i = 1$ solo si el singleton difiere de **todas** las modas; se reporta cuántos casos hay. $T_4 = \sum_{i: H_i = 1} X_i$. | Permutación estratificada por quipu: dentro de cada quipu se barajan las etiquetas $H$ entre sus singletons elegibles con color ($B = 10\,000$). Unilateral superior. | `SUMADORES_MARCADOS` si $p_{\text{Holm},4} < 0.05$; si no, `SIN_MARCAJE_DIFERENCIAL`. Si hay $< 5$ quipus informativos o $< 10$ sumadores en ellos: `NO_EVALUABLE`, $p = 1.0$. |
| 5 | **P08b.5** | **Exceso por quipu individual (B3, filtro de Tarone a priori).** Entran solo los quipus con $\ge 2$ singletons elegibles **y** $J_v \ge 4$ (es decir, $\ge 24$ ordenaciones de bloques si las sumas son distintas). El filtro se calculó sobre el esqueleto, sin sumas: **$K = 48$** quipus, con `263` singletons (de `58` quipus con $\ge 2$ elegibles). En cada quipu $k$, $p_k = \max(p_{M2,k}, p_{M\_grp,k})$ para $T_{1,k}$ ($B = 10\,000$ en `M2`; `M_grp` exacto si $n_{\text{ord}} \le 10\,000$). | Simes global sobre los $K = 48$ valores $\{p_k\}$: $p_{\text{Simes}} = \min_r (K \, p_{(r)} / r)$. | `QUIPUS_TOTALIZADORES_IDENTIFICADOS` si $p_{\text{Holm},5} < 0.05$. En ese caso se publica el catálogo BH (`q < 0.05`) con ficha cuerda a cuerda. Si no, `SIN_QUIPU_INDIVIDUAL_SIGNIFICATIVO` y ficha descriptiva de todos los quipus con $p_k < 0.01$. |

**Notas de diseño:**
- `P08b.2` (B4): el nulo por quipu evita la pseudorreplicación; un quipu con muchos aciertos del mismo lado no puede dominar como si sus singletons fueran independientes. **Potencia, declarada de antemano:** si $Q_2 < 8$, ni el caso extremo alcanza $p < 0.01$ (el umbral de Holm de rango 1). **Control por escala (R6):** permutación `M_grp` de $T_2$ (misma subsemilla `M_grp`, $B = 10\,000$), unilateral en el signo observado. Si $p \ge 0.05$, la etiqueta se acompaña de `(explicable_por_escala)`.
- `P08b.4`, color modal: moda del color normalizado sobre las cuerdas del grupo de referencia con color conocido. Quedan fuera los grupos de referencia con $< 50\,\%$ de colores conocidos.
- `P08b.5`: los quipus son independientes, así que Simes es válido (PRDS trivial). Los $p_k$ discretos hacen la prueba conservadora. Un quipu del filtro cuyo $n_{\text{ord}}$ resulte $= 1$ por sumas repetidas recibe $p_{M\_grp,k} = 1$ y **sigue contando en $K$**: $K = 48$ no cambia tras ver los datos.

### 3.1 Secundarios obligatorios (sin coste de alfa)

| Prueba | Secundario |
|---|---|
| `P08b.1` | (a) `M_sing` y `M_sing_corpus`; (b) S-TOL (±1); (c) S-IDENT; (d) muestra completa con motivadores ($365 + 14 = 379$); (e) S-EXP (sin los 17 quipus de `quipus_expuestos_P08b.csv`); (f) aciertos por umbral de valor $v \in [10,49], [50,99], \ge 100$; (g) $T_1$ restringido a izquierda y a derecha por separado; (h) **`M_grp` estratificado por longitud de grupo** (permutación solo entre grupos válidos de la misma clase $\ell \in \{2\}, \{3\text{–}5\}, \{\ge 6\}$; R2); (i) sin los `58` quipus con $\ge 90\,\%$ de rachas singleton (R10). |
| `P08b.2` | Binomial exacta bilateral sobre los quipus con $d_q \ne 0$ (signo de $d_q$); $Q_2$; sensibilidad excluyendo el quipu de mayor $\lvert d_q \rvert$; desglose por `region` y `museo`; control por escala (R6). |
| `P08b.3` | `M_sing`; desglose por $k_{\min}$ (2, 3, 4–6) y por {solo $k = 1$, solo $k \ge 2$, ambos}; S-IDENT; S-EXP; muestra con `KH0696` añadido (descriptivo). |
| `P08b.4` | (a) Variante con el grupo de referencia igual al grupo acertado (R3); (b) número de quipus con exactamente 1 sumador y sensibilidad sin ellos (R4); (c) número de casos de empate de modas; (d) descriptivos: blanco (`color_base == 'W'`), `union` distinta de la unión modal del grupo y `largo` mayor que la mediana del grupo; misma permutación intra-quipu, $p$ solo nominales. |
| `P08b.5` | Curva de $p_k$ ordenados; $p^{\min}_{M\_grp,k}$ y $n_{\text{ord},k}$ por quipu; S-EXP; quipus con $p_k < 0.01$ cruzados con unidades `P07b`. |
| Todos | R8: número de valores no enteros o nulos (singletons: `0`; grupos: se reporta). R9: $p_{M2}$ y $p_{M\_grp}$ por separado, no confirmatorios. |

### 3.2 Calificadores del veredicto (`M_sing`, S-IDENT, S-EXP)

- **Escala (`M_sing`):** si una prueba rechaza en Holm pero $p_{M\_sing} \ge 0.05$ **y** $p_{M\_sing\_corpus} \ge 0.05$, el exceso podría deberse a que los singletons tienen la escala de las sumas de grupo y no a su posición: sufijo `_ESCALA_NO_DESCARTADA`.
- **S-IDENT (B8):** el umbral es $p_{\text{prim}}$ **nominal** $< 0.05$, con el mismo $B$ y la misma semilla que la prueba principal.
- **S-EXP (B9):** si una prueba (`P08b.1`, `P08b.3` o `P08b.5`) rechaza en Holm pero en S-EXP da $p_{\text{prim}} \ge 0.05$ (mismo $B$ y semilla), la etiqueta lleva el sufijo `_DEPENDE_DE_EXPUESTOS`.

## 4. Reportes fuera de la familia

### 4.1 `held_out == 1`
Ficha del único singleton elegible: valor, vecinos, sumas, acierto sí/no. Sin $p$.

### 4.2 Potencia previa (antes de ejecutar, sobre datos sintéticos)
Se siembran aciertos artificiales en réplicas `M2` del corpus (tasas de 5 %, 10 % y 20 % de los singletons elegibles) y se estima la potencia de `P08b.1`, `P08b.3` y `P08b.5` con $B = 1\,000$. **Se reporta en el informe tal cual salga y no modifica la familia.**

### 4.3 Quipus motivadores
`AS006`, `KH0277`, `KH0482` (sobre `maestro_cuerdas.csv`) y `KH0696` (sobre `KH0696.xlsx`): recuento de aciertos $H$ y $H^{(3)}$, $p_{M2}$ y $p_{M\_grp}$ por quipu. **Solo descriptivo** (están seleccionados por el resultado).

## 5. Análisis descriptivo comparativo: mapa de tres convenciones de totalización (sin coste de alfa)

Sobre los 689 quipus (con motivadores y expuestos marcados) se identifican por cuerda tres convenciones:
1. **Cuerdas superiores `T`:** definición sellada de `P01.3b`, importada sin cambios.
2. **Singleton totalizador:** $H_i = 1$ (§1.3), y además $H^{(3)}_i$.
3. **Cuerda de borde intra-grupo:** en un grupo multi-cuerda con $\ell \ge 3$, la **primera** o la **última** cuerda iguala la suma de las demás del grupo ($\ge 2$ anudadas). Es comparable con `KH0674` (`P03.4`) y con `KH0478` `p64 = 170` (`P08` §5.1). Se reporta por separado si es la primera (cabecera) o la última (pie).

Para cada convención: número de quipus y de instancias, $E_{M2}$ y razón obs/$E$ (la convención 3 usa el nulo `M2` intra-grupo). Se desglosa por `region`, `museo` y registrador (`created_by`) y se construye una matriz de coocurrencia de las tres convenciones por quipu. **R10:** los `58` quipus con $\ge 90\,\%$ de rachas singleton se marcan y se desglosan aparte, porque pueden ser transcripciones sin agrupamiento y no una convención. **Ningún $p$ de esta sección es confirmatorio.** El desglose por registrador puede delatar diferencias de transcripción y se interpretará así.

## 6. Árbol de veredicto congelado

Primero se aplica Holm ($m = 5$) a $\{p_1, \dots, p_5\}$. Después:

1. **Compuerta:** si §0.1 o §0.3 fallan, `NO_EJECUTADO` y se detiene el árbol.
2. **`P08b.1`:**
   - (a) `TOTALIZACION_SINGLETON_REAL` si $p_{\text{Holm},1} < 0.05$, cumple el criterio de tamaño (R1) y S-IDENT mantiene $p_{\text{prim}} < 0.05$ nominal.
   - (b) `TOTALIZACION_SINGLETON_TRIVIAL` si pasa (a) salvo que S-IDENT da $p_{\text{prim}} \ge 0.05$: el exceso se debe a grupos de valores idénticos.
   - (c) Si no, `SIN_EXCESO_SINGLETON`.
   - Sufijos `_ESCALA_NO_DESCARTADA` y `_DEPENDE_DE_EXPUESTOS` según §3.2, aplicables a (a) y (b).
3. **`P08b.3`:** misma lógica, con (3a) `TOTALIZACION_MULTIGRUPO_REAL` / (3b) `TOTALIZACION_MULTIGRUPO_TRIVIAL` / `SIN_EXCESO_MULTIGRUPO` y los mismos sufijos. Si `P08b.3` rechaza pero **ningún** acierto es «solo $k \ge 2$» (desglose §1.3), la etiqueta pasa a `MULTIGRUPO_REDUCIBLE_A_K1`.
4. **`P08b.2`:** se interpreta solo si (2a) o (2b). Si `P08b.1` no rechaza, una asimetría significativa se etiqueta `ASIMETRIA_SIN_CONVENCION_ESTABLECIDA` y no se interpreta como orden de lectura.
5. **`P08b.4`:** se interpreta solo si (2a) o (2b). En otro caso, `SUMADORES_MARCADOS_SIN_CONVENCION` o `SIN_MARCAJE_DIFERENCIAL`.
6. **`P08b.5`:** su resultado es independiente de las demás pruebas (con sufijo `_DEPENDE_DE_EXPUESTOS` según §3.2).
7. **Conclusión global (B8; se aplica la primera regla que se cumpla):**
   1. `CONVENCION_DE_TOTALIZACION_SINGLETON_CONFIRMADA`: (2a) sin sufijos **y** `P08b.5` rechaza.
   2. `CONVENCION_CONFIRMADA_CON_RESERVAS`: (2a) con algún sufijo, o (2a) sin que `P08b.5` rechace.
   3. `CONVENCION_TRIVIAL`: (2b), rechace o no `P08b.5` o `P08b.3`. El exceso se atribuye a grupos de valores idénticos.
   4. `TOTALIZACION_SOLO_MULTIGRUPO`: (3a) o (3b) sin (2a) ni (2b), rechace o no `P08b.5`.
   5. `CONVENCION_LOCAL`: `P08b.5` rechaza sin (2a), (2b), (3a) ni (3b): convención **local de unos pocos quipus**, no extendida en el corpus.
   6. `PATRON_DE_P08_NO_REPLICA_FUERA_DE_MUESTRA`: ni `P08b.1`, ni `P08b.3`, ni `P08b.5` rechazan. En ese caso los motivadores se interpretan como coincidencias o casos aislados, y **no** se rescata la hipótesis con secundarios ni con S-TOL.
   - Los sufijos `_DEPENDE_DE_EXPUESTOS` y `_ESCALA_NO_DESCARTADA` de las pruebas que fundamentan la conclusión se arrastran a la etiqueta global.

Ningún secundario, sensibilidad ni análisis del §5 cambia una etiqueta primaria salvo los calificadores declarados en §3.2. Cualquier análisis no previsto aquí se marca `post-hoc` en el informe.

## 7. Plan de salidas (`analisis/43_totalizacion_singleton/`)

| Archivo | Contenido |
|---|---|
| `00_compuerta_P08b.py` | Compuerta ciega a sumas (ya ejecutada; §0.3). |
| `compuerta_P08b.json` | Recuentos §0.3, hashes de insumos y cobertura de columnas. Sellado (`P08b_compuerta`). |
| `quipus_expuestos_P08b.csv` | Lista S-EXP de 17 quipus con motivo, `en_maestro` y `elegibles_conf`. Sellado (`P08b_expuestos`). |
| `01_ejecutar_P08b.py` | Script único: recompuerta, detector, nulos, Holm y árbol. Su SHA-256 se registra **antes** de la primera ejecución completa. Cualquier edición posterior se declara como desviación. |
| `00_potencia_P08b.py` | Simulación de potencia §4.2, que se ejecuta antes que `01`. |
| `singletons_elegibles.csv` | Una fila por singleton: `quipu_id`, `orden`, `grupo`, `segmento`, `valor`, `L`, `D`, `S_izq`, `S_der`, `a_izq`, `a_der`, `H`, `H_izq`, `H_der`, `H3`, `k_min`, `ident_izq/der`, `color_norm`, `union`, `largo`, `J_v`, `motivador`, `expuesto_P08b`, `held_out`. |
| `resultados_P08b.json` | $T_{\text{obs}}$, $E$, cuantiles 2.5/97.5 y $p$ por nulo; $p_{\text{prim}}$; tabla Holm; calificadores §3.2; etiquetas del árbol §6. |
| `por_quipu_P08b.csv` | $T_{1,k}$, $p_{M2,k}$, $p_{M\_grp,k}$, $n_{\text{ord},k}$, $p^{\min}_{M\_grp,k}$, $p_k$, $q_{\text{BH}}$, indicador de enumeración exacta. |
| `mapa_convenciones.csv` / `mapa_convenciones.json` | §5: instancias por convención × región × museo × registrador y matriz de coocurrencia. |
| `fichas/` | Ficha cuerda a cuerda (Markdown) de cada quipu de catálogo (`q < 0.05` o $p_k < 0.01$) y de los 4 motivadores. |
| `trazas/01_ejecutar_P08b.log` | Log con semilla, versiones y tiempos. |
| `informe.md` | Informe en el formato del informe 41: dictamen, tabla Holm, secundarios, §5 y desviaciones declaradas. |

## 8. Resolución de la auditoría del equipo rojo (`v1.0` → `v1.1`)

| Punto | Resolución en `v1.1` |
|---|---|
| **B1** `M_grp` cambiaba el denominador | §2: solo se permutan las rachas multi-cuerda válidas; las demás quedan fijas. Eliminado el «Matiz». Elegibles, $L_i$, $D_i$, $N_{\text{conf}}$ invariantes. |
| **B2** degeneración y cuenta de ordenaciones | §2: $n_{\text{ord},q} = J_v!/\prod_s m_s!$ sobre las sumas; $p^{\min} = 1/n_{\text{ord}}$; enumeración exacta $\le 10\,000$; §0.3 con $N_{\text{conf}}$ por $J_v$ (`27`/`13`/`14`/`311`). |
| **B3** Simes diluido | §3 `P08b.5`: filtro de Tarone a priori ($\ge 2$ elegibles y $J_v \ge 4$), $K = 48$ fijado en la compuerta. |
| **B4** pseudorreplicación en `P08b.2` | §3: $T_2 = \sum_q d_q$ con cambio de signo por quipu; secundarios por quipu; nota de potencia $Q_2 < 8$. |
| **B5** `M2` cambiaba el conjunto de `P08b.3` y S-IDENT | §1.2, §1.3, §2: conjunto $v^{obs} \ge 20$ y grupos idénticos fijados sobre el observado. |
| **B6** rachas de suma cero en `P08b.3` | §1.3: colapso de $S_j = 0$, $k_{\min}$, «solo $k \ge 2$» exige no acertar con $k = 1$, $k \le 6$, prohibido cruzar un singleton que ya acierta. |
| **B7** definición de `grupo` y adyacencia | §1.1: (i) **`grupo == 0` es el grupo real `g0`**, con el desglose `88`/`1`/`596`/`4` en la compuerta; (ii) los nulos rompen la adyacencia (segmentos); (iii) filtro `tipo`/`nivel` antes de formar rachas; (iv) empates por fila del CSV y aborto con duplicados (`0`). §0.3 rehecho con estas reglas. |
| **B8** casos sin etiqueta y umbral S-IDENT | §6.7: `TOTALIZACION_SOLO_MULTIGRUPO` y `CONVENCION_TRIVIAL`, con orden de precedencia; §3.2: S-IDENT con $p_{\text{prim}}$ nominal $< 0.05$, mismo $B$ y semilla. |
| **B9** S-EXP sin efecto | §0.2.2, §3.2: sufijo `_DEPENDE_DE_EXPUESTOS`; 17 quipus listados en `quipus_expuestos_P08b.csv` (sellado), incluido `KH0674` (`P03.4`). |
| **B10** color sin definir | §3 `P08b.4`: `strip().upper()`, compuestos como categoría propia, empates declarados y contados, sin color excluidos antes (`3`). |
| **R1** razón con $E$ pequeño | §3: razón $\ge 1.5$ y $T - E \ge 3$; si $E < 2$, solo $T - E \ge 3$. |
| **R2** `M_grp` estratificado y fracción informativa | §3.1 (h); §0.3: fracción `0.926`. |
| **R3** referencia = grupo acertado | §3.1 `P08b.4` (a). |
| **R4** quipus con 1 sumador | §3.1 `P08b.4` (b). |
| **R5** subsemillas por quipu | §2: `spawn(7)` y `spawn(K)` en orden de `kh_id`. |
| **R6** control por escala de `P08b.2` | §3, notas: permutación `M_grp` de $T_2$, unilateral en el signo observado. |
| **R7** estratos de `M_sing_corpus` | §2: `clase × region`, `SIN_REGION`, fusión de estratos de 1 elemento. |
| **R8** valores no enteros y cambio de clase | §0.3 (`0` singletons) y §3.1. |
| **R9** unión-intersección conservadora | §2: declarada; $p_{M2}$ y $p_{M\_grp}$ por separado como no confirmatorios. |
| **R10** quipus casi todo singletons | §0.3 (`58`), §3.1 `P08b.1` (i) y §5. |

Los cinco puntos «pendientes para el equipo rojo» de `v1.0` §8 quedan resueltos por `B2`/`R2` (punto 1), `R1` (punto 2), `B6` (punto 3), la compuerta §0.3 (punto 4) y §0.3, columnas (punto 5: `region`, `museo`, `created_by`; la longitud es `largo`, no `largo_cm`).
