# Preregistro P10 (v1.1 — post-equipo-rojo): Contabilidad matricial por columnas, totales por color de Ascher, extensión `P + S` de cuerdas superiores `T` y errores de un solo dígito decimal

**Estado:** `v1.1` revisado tras auditoría adversarial pre-hash de Claude Opus 5.5 (todas las bloqueantes `B1–B10` y recomendaciones `R1–R6` incorporadas). Ningún estadístico confirmatorio ha sido evaluado en los datos reales.

---

## §0 Correcciones críticas tras el equipo rojo (`B1–B10`)

1. **Deduplicación 1:1 congelada de `T` y `M` (`B1`, `B2`, `B3`):** `00_compuerta_P10.py` realiza un emparejamiento estricto **1 a 1 sin reutilización** de cada fila `tipo == 't'` (249) y `tipo == 'm'` (500) contra una única fila colgante `tipo == 'p', nivel == 0` del mismo quipu (orden de prioridad: `(grupo, valor, largo)` exacto → `(grupo, valor)` → `(valor, largo)` exacto), sumado a `union == 'T'` explícito de KFG, y congela la tabla resultante en `dedup_T_M_P10.csv` (sellada en `MANIFEST_SHA256.csv`). Tanto la compuerta como el motor leen ese mismo archivo. Se reconcilia `n_T` vs `n_superiores` quipu por quipu y se añade sensibilidad excluyendo quipus con discrepancia (`B3`).
2. **Asignación exacta de subsidiarias y `T` intercaladas (`B4`):** las subsidiarias se agregan recorriendo la columna `padre` hasta su colgante raíz (soportando nombres no-`p\d+` y evitando duplicados en pares `(kh_id, cuerda)` mediante el índice de fila). Las cuerdas `T` intercaladas dentro de un grupo partido quedan excluidas de `P10.3` y `P10.4` para no comparar contra medio grupo.
3. **Exclusión de quipus ya expuestos `S_EXP` (`B8`):** reconocemos explícitamente el barrido previo de `analisis/10_tablas/informe.md` y excluimos de la muestra confirmatoria primaria de `P10.1`, `P10.2` y `P10.3` todos los quipus previamente expuestos (`S_EXP`: `KH0049`, `QU005`, `KH0134`, `AS008`, `KH0468`, `KH0440`, `KH0436`, `KH0491`, `KH0492`, `KH0502`, `KH0503`, `KH0504`, `KH0506`, `KH0513`, `KH0514`, `KH0517`, `KH0247`, `KH0160`, `KH0195`, `KH0197`, `KH0135`, `KH0300`–`KH0305`, `AS006`, `KH0277`, `KH0482`, `KH0696` y todos los de `quipus_expuestos_P08b.csv`). Los 39 quipus `held_out` permanecen incluidos con desglose separado (`R4`).
4. **Exclusión de `P10.4` (bidireccionalidad `T`) de la familia Holm (`B9`):** dado que `anexo_posthoc_T_P08b.json` ya observó `hits_der = 13` (`KH0358`, `KH0359`, `KH0405`, `QU009`), la bidireccionalidad de `T` sale de la familia confirmatoria (**Holm $m = 4$**) y pasa a resumen descriptivo por quipu (`D10.5`, `R5`).
5. **Compuertas obligatorias (`B5`, `B6`):**
   - `--control`: recuperar `KH0049` y `QU005` a $p < 0.005$ (`assert`).
   - `--potencia`: potencia sintética $\ge 0.90$ con 50 % de columnas exactas en `P10.1` **y** tasa de error tipo I sintético bajo el nulo $\approx 0.05$ (`<= 0.10`, `assert`).
- Semilla única: `SEMILLA = 20261210`, `SeedSequence(20261210).spawn(6)`.

---

## §1 Familia confirmatoria (Holm step-down, $m = 4$, $\alpha = 0.05$)

### `P10.1` — Escáner corpus-wide de contabilidad matricial por columnas (excluyendo `S_EXP`)
- **Secuencia limpia:** colgantes `nivel == 0, tipo == 'p'` tras retirar `T` y `M` 1:1 de `dedup_T_M_P10.csv`.
- **Dos vistas exactas (idénticas en compuerta y motor, `B5`):**
  - **Vista G:** mayor racha contigua de $M \ge 3$ grupos físicos de igual longitud $L \ge 4$ (`primero` = suma de los demás, `ultimo` = suma de los demás; si $M \ge 4$, también `b0 = b1 + b2` y `b_last = prev2`).
  - **Vista B:** partición exacta de $N$ colgantes en $B_{\text{blq}} \in \{3, 4, 6\}$ bloques de longitud $L = N / B_{\text{blq}} \ge 8$ (mismos modos).
- **Filtro de elegibilidad por quipu:** al menos una vista/modo con $\ge 4$ columnas no triviales ($\ge 2$ sumandos $> 0$ y objetivo $> 0$).
- **Nulo doble conservador (`B7`):** $p_k = \max(p_{\text{fila}}, p_{\text{fila\_dig}})$, donde `fila` permuta valores dentro de cada fila/bloque y `fila_dig` permuta **dentro de cada fila y clase decimal** (evitando falsos positivos por columnas con escala fija!). Parada adaptativa Besag–Clifford (`h = 10`, `B_max = 50 000`, $p_{\min} = 2 \times 10^{-5} < 0.05 / K$).
- **Prueba de familia:** Simes sobre los $K_1$ quipus confirmatorios + catálogo BH ($q < 0.05$).
- **Sensibilidades implementadas (`B5`, `R3`):** tolerancia $\pm 1$, `P + S1`, columna objetivo $\ge 10$, e inclusión de `S_EXP`.

### `P10.2` — Totales codificados por color entre grupos (Ascher & Ascher, excluyendo `S_EXP`)
- **Elegibilidad fija (`R1`):** quipus con $\ge 3$ grupos multi-cuerda ($L \ge 2$) donde el primer o último grupo $g^*$ contiene $\ge 3$ colores distintos tales que cada color `C` aparece en **$\ge 2$ grupos distintos** de los demás y representa **$\le 50\%$** de las cuerdas de los otros grupos (control de gran total!).
- **Estadístico primario $T_2$:** suma sobre ambos extremos elegibles del número de pares `(quipu, extremo, color)` con acierto exacto ($v_{\text{sum},C}(g^*) \ge 10$, $\ge 2$ grupos aportantes, $v = \sum_{g \ne g^*, C} v$).
- **Nulo doble obligatorio (`R1`, `R2`):** $p = \max(p_{M\_col}, p_{M2})$ ($B = 10\,000$), donde `M_col` permuta etiquetas de color dentro de cada grupo y `M2` permuta valores intra-quipu por clase de dígitos (conservando el acoplamiento color–escala!). Nunca se informa `M_col` sin `M2`.
- **Sensibilidades implementadas (`R1`):** (a) cuerda individual en $g^*$ (no suma de varias cuerdas del mismo color); (b) intersección con `P10.1`; (c) catálogo Simes + BH por quipu; (d) incluyendo `S_EXP`.

### `P10.3` — Extensión `P + S` (colgantes + subsidiarias) en cuerdas superiores `T` deduplicadas (excluyendo `S_EXP` y `T` intercaladas)
- **Elegibilidad:** cuerdas `T` no intercaladas (de `dedup_T_M_P10.csv`, con $v \ge 10$, en quipus fuera de `S_EXP`) que NO igualan `sum(P)` de su grupo vecino válido, pero cuyo grupo vecino válido tiene $\sum S > 0$.
- **Acierto:** $v_T = \sum_{\text{grupo}} (P + S_{\text{todas}})$ (sensibilidad: solo nivel 1 `P + S1`, y sensibilidad restringida a quipus donde `n_T == n_superiores`, `B3`).
- **Nulo conservador:** $\max(p_{M2}, p_{M\_grp})$ ($B = 10\,000$).

### `P10.4` (antes `P10.5`, rediseñado por `B10`) — Errores de $\pm 1$ en un único dígito decimal entre cuasi-aciertos de cuerdas `T`
- **Exclusiones anti-exposición (`B10`):** se excluyen los quipus cuyas cuasi-coincidencias ya aparecieron en `10_tablas` (`KH0055`, `KH0109`, `KH0358`, `KH0359`, `KH0389`).
- **Muestra condicionada (inmune al redondeo a múltiplos de 10 y a la proximidad!):** entre todas las cuerdas `T` no intercaladas con $v \ge 20$ que **NO** aciertan exactamente ($v_T \ne S$), tomamos el grupo vecino preferente del quipu (lado con más aciertos exactos, o el más cercano en caso de empate) y nos quedamos **únicamente** con los pares $(v_T, S)$ que difieren en **exactamente un dígito decimal** (distancia de Hamming $= 1$ en representación base 10 con relleno de ceros a la izquierda; p. ej. `248` vs `238`, `156` vs `157`, `340` vs `440`).
- **Estadístico primario (`B10`):** **tasa** (no conteo!) de esos desajustes de un solo dígito en los que la diferencia de ese dígito es $|\Delta d| = 1$ (frente a $|\Delta d| \in \{2,\dots,9\}$).
- **Nulo:** tasa esperada bajo `M_grp` (permutación de grupos válidos intra-quipu, $B = 10\,000$, condicionada a que exista al menos un par con distancia de Hamming $= 1$ en la réplica).
- **Nota interpretativa obligatoria (`B10`):** un exceso de $|\Delta d| = 1$ es compatible tanto con un error de cálculo decimal posicional (*yupana*/conteo) como con un error moderno de transcripción de una vuelta de nudo; el test no distingue entre ambas causas. Si $N_{\text{Hamming}=1} < 10$, la prueba queda `SIN_POTENCIA`.

---

## §2 Descriptivo fuera de familia (`D10.5`, `B9`, `R5`)

- **`D10.5` (Bidireccionalidad de cuerdas `T` por quipu):** recuento por quipu de cuerdas `T` deduplicadas con acierto exclusivo a izquierda (`g − 1`) vs exclusiva a derecha (`g + 1`), sin coste de alfa.

---

## §3 Veredicto congelado

1. Holm step-down ($m = 4$, $\alpha = 0.05$) sobre `(P10.1, P10.2, P10.3, P10.4)`.
2. Toda prueba con $N$ insuficiente (`P10.3` $N < 10$ o `P10.4` $N_{\text{Hamming}=1} < 10$) se etiqueta `SIN_POTENCIA` (su $p$ entra como `1.0` en Holm).
3. Veredicto global:
   - `CONTABILIDAD_ESTRUCTURAL_NUEVA_CONFIRMADA` si $\ge 1$ prueba de `P10.1`–`P10.3` rechaza Holm (y en `P10.1` al menos 1 quipu pasa BH fuera de `S_EXP`);
   - `SOLO_PATRON_ERROR_DECIMAL` si solo `P10.4` rechaza Holm;
   - `SIN_NUEVA_CONTABILIDAD_MATRICIAL_O_COLOR` si ninguna prueba rechaza Holm.
