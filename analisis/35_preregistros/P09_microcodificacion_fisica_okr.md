# Preregistro P09 (v1.1 — post-equipo-rojo): Micro-codificación física en OKR (`knot.DIRECTION`, `ATTACH_POS` de subsidiarias y `THICKNESS`)

**Estado:** `v1.1` revisado tras auditoría adversarial pre-hash de Claude Opus 5.5 (todas las bloqueantes `B1–B8` incorporadas). Ningún estadístico confirmatorio ha sido evaluado en los datos reales.

---

## §0 Motivación, confusores cerrados y diseño v1.1

### §0.1 Problema científico e insumos sellados
Evaluamos tres capas físicas de `data/external/open-khipu-repository/data/khipu.db` (OKR v2.1.0, SHA-256 `607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db`) —todas las variables (incluyendo CIE $L^*$ desde `ascher_color_dc` + `ascher_cord_color`) salen directamente de `khipu.db` (`B8`, eliminando cualquier desajuste con `maestro_cuerdas.csv`):
1. **Dirección de anudado `knot.DIRECTION` (`S` vs `Z`, Urton 2003):** 98 110 nudos `S`/`Z` en 257 quipus mixtos.
2. **Altura física de inserción de subsidiarias (`cord.ATTACH_POS` vs `min(knot_cluster.START_POS)` del padre):** 9 305 subsidiarias de nivel 2 (`PENDANT_FROM` hacia padre de nivel 1).
3. **Grosor físico del colgante (`cord.THICKNESS` en unidades nativas OKR, heterogéneas entre quipus; las pruebas usan rangos intra-quipu, `B8`):** 4 421 colgantes de nivel 1.

### §0.2 Correcciones críticas incorporadas tras el equipo rojo (`B1–B8`)
- **Confusor mecánico de tipo de nudo (`S` 73.6 % `Z`, `E` 72.7 % `Z`, `L` 52.4 % `S`) + nulidad conjunta por cuerda (`B1`):** en lugar de permutar independientemente los estratos `(quipu, TYPE_CODE)` (lo que rompía las 11 649 cuerdas con 2+ tipos), cada cuerda primaria `c` (`CORD_LEVEL = 1`, excluyendo `CORD_CLASSIFICATION ∈ {'T', 'M', 'TPA', 'PA', 'X'}`) recibe un **único puntaje residualizado por tipo de nudo** (en `P09.1`–`P09.3`) o se permuta **una sola vez por cuerda** dentro de su estrato físico conjunto!
- **Autocorrelación por grupos de colgantes (`B2`):** las permutaciones primarias de `P09.1`, `P09.2`, `P09.3` y `P09.5` operan **dentro de cada grupo físico `(KHIPU_ID, CLUSTER_ID)`** (con sensibilidad de permutación libre intra-quipu).
- **Confusor `n_nudos → valor` (`B3`):** en `P09.2` y `P09.3` la dirección por `(cuerda, tipo)` se binariza (`dir_dom = 1` si `nZ > nS`, `0` si `nS > nZ`, excluyendo empates exactos) y se permuta **dentro de `(KHIPU_ID, CLUSTER_ID, n_nudos_bin)`** (con `n_nudos_bin ∈ {1, 2, 3, 4+}`) — y en la vista por tipo de nudo se exige minoría `>= 2` cuerdas por estrato.
- **Confusor mecánico de altura en `P09.4` (`B4`):** como `min(START_POS_padre)` disminuye mecánicamente con el número de dígitos de `v_padre`, la prueba primaria de `P09.4` estratifica por **`(KHIPU_ID, floor(log10 v_padre))`** (y declara el signo mecánico negativo esperado sin control), añadiendo la permutación **dentro del mismo padre** (168 padres mixtos, 571 subsidiarias) como sensibilidad clave.
- **Estadístico no degenerado (`B5`):** se sustituye la mediana (que degeneraba en átomos exactos `0`) por la **media entre quipus** de las correlaciones intra-quipu $\bar{\rho}$, con umbral de tamaño de efecto práctico `|T| >= 0.05` (en `P09.1`, diferencia media estratificada `|Δz| >= 0.05`).
- **Exclusión de cuerdas rotas (`B6`):** en `P09.2`, `P09.4` y `P09.5` se excluyen en el primario las cuerdas con `TERMINATION = 'B'` (16 % de colgantes, truncamiento de valor y sesgo de conservación hacia cuerdas gruesas), reportando la muestra completa como sensibilidad.
- **Criterio LORO por signo y tamaño (`B7`):** `CREATED_BY` se normaliza a minúsculas (`chandra` unificado) y el criterio LORO evalúa **estabilidad del signo y retención de al menos el 50 % del tamaño de efecto** (no $p < 0.05$, evitando penalizar `gurton` por tamaño muestral en `P09.5`). También se reporta LORO por prefijo de observador (`AS`, `UR`, etc.).
- Semilla única: `SEMILLA = 20261209`, `SeedSequence(20261209).spawn(8)`, $B = 10\,000$ permutaciones (`B_sens = 2\,000` en sensibilidades).

---

## §1 Familia confirmatoria (Holm step-down, $m = 5$, $\alpha = 0.05$)

Exclusión global de clasificadores no colgantes (`T`, `M`, `TPA`, `PA`, `X`) y del duplicado `KH0469` si coincide con `KH0155` (documentado en `R5`).

### `P09.1` — Acoplamiento binario `knot.DIRECTION (S/Z)` × `ATTACHMENT_TYPE (R/V)` (Urton 2003)
- **Puntaje por cuerda primaria `c` (`B1`):** media de los residuos centrados por tipo de nudo $r_c = \frac{1}{|T_c|} \sum_{t \in T_c} (z_{c,t} - \bar{z}_{k,t})$ sobre los tipos `t ∈ {'S', 'L', 'E'}` presentes en la cuerda (`z_{c,t} = nZ / (nS + nZ)`). Un único valor por cuerda elimina la doble cuenta de cuerdas con 2+ tipos.
- **Estratos de permutación (`B2`):** grupos físicos `(KHIPU_ID, CLUSTER_ID)` con $\ge 2$ cuerdas `R`, $\ge 2$ cuerdas `V` y $\text{sd}(r_c) > 0$.
- **Estadístico primario congelado (`B5`):** diferencia media ponderada por varianza de Mantel-Haenszel $\hat{\Delta}_1 = \frac{\sum_s \sum_{i \in s} (I_{R,i} - \bar{I}_{R,s}) r_i}{\sum_s n_s \bar{I}_{R,s}(1 - \bar{I}_{R,s})}$ (en unidades directas de diferencia de fracción `Z` entre cuerdas `R` y `V`), **bilateral** ($|\hat{\Delta}_1|$). Umbral de efecto práctico: $|\hat{\Delta}_1| \ge 0.05$.
- **Nulo:** permutación conjunta de `ATTACHMENT_TYPE` (`R`/`V`) por cuerda **dentro de cada grupo `(KHIPU_ID, CLUSTER_ID)`** ($B = 10\,000$).
- **Sensibilidades (implementadas, `B8`):** (a) estratificación adicional por `TWIST ∈ {'S', 'Z'}` (y co-primaria si `D09.6` muestra asociación fuerte `TWIST × knot.DIRECTION`, `R2`); (b) permutación libre intra-quipu; (c) por tipo de nudo (`S`, `L`, `E` por separado); (d) LORO por `CREATED_BY` y por prefijo `AS`/`UR`.

### `P09.2` — Dirección de nudo (`S`/`Z`) × magnitud numérica `log(1+valor)` (controlando tipo de nudo, grupo y número de nudos)
- **Muestra:** colgantes primarios intactos (`TERMINATION != 'B'`, `B6`) con valor entero $v_i > 0$ y dirección dominante conocida por tipo (`dir_dom ∈ {0, 1}`, excluyendo empates).
- **Puntaje conjunto por cuerda (`B1`):** $d_c = \frac{1}{|T_c|} \sum_{t \in T_c} (\text{dir\_dom}_{c,t} - \bar{d}_{k,t})$ (una sola observación por cuerda).
- **Nulo estricto (`B2`, `B3`):** permutación de $d_c$ por cuerda **dentro de cada estrato `(KHIPU_ID, CLUSTER_ID, n_nudos_bin)`** (`n_nudos_bin ∈ {1, 2, 3, 4+}` según total de nudos `S/L/E` de la cuerda), conservando exactamente la estructura de grupos y la relación mecánica `n_nudos → valor`! Exige quipus informativos con $\ge 5$ cuerdas en estratos con varianza no nula y $\ge 2$ cuerdas minoritarias.
- **Estadístico primario (`B5`):** **media entre quipus** de la correlación de Spearman intra-quipu $\bar{\rho}_2 = \frac{1}{K} \sum_k \rho_s(d_c, \log(1+v_c))$, **bilateral** ($|\bar{\rho}_2|$). Umbral de efecto práctico: $|\bar{\rho}_2| \ge 0.05$.
- **Sensibilidades:** (a) paridad `v mod 2`; (b) incluyendo `TERMINATION = 'B'`; (c) control adicional por `TWIST`; (d) por tipo de nudo (`S`, `L`, `E` con minoría $\ge 2$); (e) LORO `CREATED_BY` y prefijo.

### `P09.3` — Dirección de nudo (`S`/`Z`) × luminancia perceptual CIE $L^*$ (controlando tipo, grupo y `n_nudos`)
- **Muestra:** colgantes primarios con $L^*$ conocida y dirección dominante por tipo (`d_c` idéntico a `P09.2`), en quipus informativos ($\ge 5$ cuerdas en estratos con varianza no nula y minoría $\ge 2$).
- **Estadístico primario (`B5`):** **media entre quipus** $\bar{\rho}_3 = \frac{1}{K} \sum_k \rho_s(d_c, L^*_c)$, **bilateral** ($|\bar{\rho}_3|$). Umbral de efecto: $|\bar{\rho}_3| \ge 0.05$.
- **Nulo estricto (`B2`, `B3`):** permutación de $d_c$ por cuerda dentro de `(KHIPU_ID, CLUSTER_ID, n_nudos_bin)` ($B = 10\,000$).
- **Sensibilidades:** (a) excluyendo blanco `W`; (b) solo binario `W` vs no-`W`; (c) control adicional por `TWIST`; (d) LORO `CREATED_BY`.

### `P09.4` — Geometría de inserción de subsidiarias (`ATTACH_POS` vs `min(START_POS_padre)`), controlando dígitos del padre (`B4`)
- **Muestra:** subsidiarias de nivel 2 intactas (`TERMINATION != 'B'`, padre de nivel 1 intacto con $v_{\text{padre}} > 0$ y `min_kpos > 0`, `ATTACH_POS > 0`).
- **Posición relativa:** $I_{\text{arr}} = 1$ si `ATTACH_POS < min_kpos`, `0` en caso contrario.
- **Estratos primarios anti-confusor (`B4`):** `(KHIPU_ID, floor(log10 v_padre))` con $\ge 2$ subsidiarias `arriba`, $\ge 2$ `entre/abajo` y $\text{sd}(v_{\text{sub}}) > 0$.
- **Estadístico primario (`B5`):** **media entre quipus** (promediando primero sobre los estratos de dígitos del mismo quipu) de $\rho_s(I_{\text{arr}}, \log(1+v_{\text{sub}}))$, **bilateral** ($|\bar{\rho}_4|$). Umbral de efecto: $|\bar{\rho}_4| \ge 0.05$.
- **Nulo:** permutación de $I_{\text{arr}}$ **dentro de cada estrato `(KHIPU_ID, floor(log10 v_padre))`** ($B = 10\,000$).
- **Sensibilidades (`B4`, `B6`, `B8`):** (a) **permutación dentro del mismo padre (`PENDANT_FROM`)** en padres con subsidiarias arriba y abajo; (b) sin estratificar por dígitos del padre (para mostrar explícitamente el tamaño del confusor mecánico negativo); (c) proporción de subsidiarias con valor 0; (d) mismo color que el padre; (e) incluyendo cuerdas rotas `TERMINATION='B'`; (f) LORO `CREATED_BY`.

### `P09.5` — Grosor físico (`THICKNESS`) × magnitud numérica `log(1+valor)`
- **Muestra:** colgantes primarios intactos (`TERMINATION != 'B'`, `B6`) con `THICKNESS > 0` y valor entero $v_i \ge 0$, en quipus con $\ge 10$ colgantes medidos, $\ge 2$ valores distintos de grosor y varianza no nula dentro de grupos.
- **Estadístico primario (`B5`):** **media entre quipus** de $\rho_s(\text{THICKNESS}_i, \log(1+v_i))$, **bilateral** ($|\bar{\rho}_5|$). Umbral de efecto: $|\bar{\rho}_5| \ge 0.05$.
- **Nulo (`B2`):** permutación de `THICKNESS` **dentro de cada grupo físico `(KHIPU_ID, CLUSTER_ID)`** ($B = 10\,000$).
- **Sensibilidades:** (a) permutación libre intra-quipu; (b) solo colgantes positivos $v_i > 0$; (c) control por `color_base` ($\ge 4$ cuerdas por color); (d) incluyendo `TERMINATION = 'B'` (cuantifica el sesgo de conservación); (e) LORO `CREATED_BY` y prefijo.

---

## §2 Diagnósticos descriptivos (fuera de familia, `B8` completos)

- **`D09.6` (Mecánica de nudos):** asociación intra-grupo `TWIST (S/Z) × knot.DIRECTION (S/Z)` y diferencia intra-quipu `frac_Z(S) − frac_Z(L)` (regla `R2`: si `TWIST × knot.DIRECTION` tiene $p < 0.001$ y $|\hat{\Delta}| \ge 0.10$, el control por `TWIST` en `P09.1` se reporta como co-primario).
- **`D09.7` (Cambios intra-cuerda del mismo `TYPE_CODE`, `B8`):** inventario de las cuerdas donde un mismo `TYPE_CODE ∈ {'S','L','E'}` cambia `S ↔ Z`, desglosado por `knot_cluster.ORDINAL` (posición decimal) y por `CREATED_BY`.
- **`D09.8` (Fibra mixta algodón/camélido):** descriptivo de los 4 quipus elegibles (`KH0240`, `KH0249`, `KH0281`, `KH0468`).

---

## §3 Veredicto congelado

1. Holm step-down ($m = 5$, $\alpha = 0.05$).
2. Sufijo `_EFECTO_TRIVIAL` si rechaza Holm pero $|\text{efecto}| < 0.05$; sufijo `_FRAGIL_LORO` si al retirar un único `CREATED_BY` se invierte el signo o el efecto cae a $< 50\%$ del global.
3. Veredicto global:
   - `MICROCODIFICACION_FISICA_CONFIRMADA` si $\ge 1$ prueba rechaza Holm sin sufijos;
   - `SENAL_FRAGIL_O_TRIVIAL` si solo rechazan pruebas con sufijo;
   - `SIN_EVIDENCIA_MICROCODIFICACION_ADICIONAL` si ninguna prueba rechaza Holm.
