# Preregistro P11 (v1.1 — post-equipo-rojo): Escáner intra-archivo de enlaces aritméticos entre quipus en las 125 unidades de archivo de `P07b`

**Estado:** `v1.1` revisado tras auditoría adversarial pre-hash de Claude Opus 5.5 (todas las bloqueantes `B1–B9` y recomendaciones clave incorporadas). Ningún par ni trío confirmatorio ha sido evaluado en datos reales.

---

## §0 Motivación, exclusiones estrictas y compuertas obligatorias

### §0.1 Problema científico
Los dos grandes sistemas contables inter-quipu conocidos en la arqueología andina —**Puruchuco** (Urton & Brezine 2005) e **Inkawasi** (Urton & Chu 2015, 2018; nuestra cadena `UR270 → UR278 → UR266/UR275`)— operan **entre quipus del mismo archivo**. En `P07b` sellamos 125 unidades de archivo (`archivos_P07b.csv`, `pares_P07b.csv`). Aquí auditamos esos mismos archivos buscando **enlaces aritméticos directos entre quipus** fuera de Inkawasi, Puruchuco y las copias/pares ya vistos.

### §0.2 Exclusiones estrictas *a priori* (`B1`, `R3`)
1. **Lista explícita de quipus de control (Inkawasi y Puruchuco):** todos los `kh_id` cuya procedencia o museo corresponda a Inkawasi/Incahuasi o Puruchuco, **más explícitamente `KH0304` (`UR067`)**, quedan fuera de la muestra confirmatoria.
2. **Lista explícita de pares ya vistos o copias (`pares_copia` + `P07b`):** se excluyen de `P11.1`, `P11.2`, `P11.3` **y** de la calibración inter-archivo:
   - Todos los pares en `analisis/42_plantillas_intra_archivo/duplicados_excluidos_P07b.csv`;
   - Todos los pares con `copia_valor_conocida == 1` en `pares_P07b.csv`;
   - Todos los pares presentes en `analisis/33_estematica/pares_copia.csv` (incluidos `UR1034~UR1145`, `HP037~HP039`, `AS101_Part_2~AS156`, `UR1165~UR246`, `HP003~HP017`, `UR1096~UR226`, `KH0049~UR122`, `UR1104~UR234`, `HP055~UR1084`);
   - La pareja `UR118~UR119` (`KH0358~KH0359`, ya vista en `P07b` y `P08b`) y todos los pares de la serie `UR053A~E` (ya vistos en `P07` y `P07b`).
3. **Deduplicación física de cuerdas superiores `T` (`R6`):** se excluyen de la secuencia de colgantes primarios `p` las cuerdas con `union == 'T'` o emparejadas con `tipo == 't'` dentro del mismo `(kh_id, grupo, valor)` (o `(kh_id, valor, largo)` cuando `grupo` sea nulo).

### §0.3 Compuerta única compartida (`B8`) y compuertas de validación (`B4`, `B6`, `B7`)
- El mismo módulo de elegibilidad (`00_compuerta_P11.py` importado por `01_ejecutar_P11.py`) produce exactamente las listas y conteos $(m_1, m_2, m_3)$ congelados en `compuerta_P11.json` antes de correr el motor confirmatorio.
- **Compuerta de controles positivos (`--control`, con `assert` vinculante):**
  - `P11.1`: recuperar `UR278 → UR266` y `UR278 → UR275` con $p < 0.001$.
  - `P11.2` y `P11.3`: benchmark sintético sembrado (`--potencia`, $R = 30$ conjuntos por escenario: transferencia de 6 sumas en `P11.1`, proporcionalidad $r \in \{2, 3/2\}$ con ruido $\pm 1$ en 10 % de cuerdas en `P11.2`, y tríos sembrados $A = B + C$ de 6 posiciones en `P11.3`), exigiendo tasa de recuperación $\ge 80\%$ bajo el umbral de rango 1. Adicionalmente, en `--control` se verifica `UR273A + UR273B → UR266` (Inkawasi) y `UR063/UR064/UR068` (Puruchuco) con la vista cuerda-a-cuerda / grupo de `P11.3`; si ninguno de los controles reales supera $p < 0.01$ en `P11.3`, `P11.3` pasa a exploratorio fuera de Holm (`m = 2`).
- **Compuerta de calibración inter-archivo (`B6`, con `assert` vinculante):** `n = 1 000` pares inter-archivo aleatorios (excluyendo todas las copias de §0.2) para `P11.1` y `P11.2`. Se exige tasa empírica de $p < 0.01$ inferior a `0.020` (un solo umbral unificado); si supera `0.020`, la prueba queda marcada `DESCALIBRADA` y no entra en reclamo confirmatorio.

### §0.4 Resolución de Monte Carlo exacta (`B5` — parada adaptativa de Besag–Clifford)
Para garantizar que $p_{\min}$ quede por debajo del umbral de Holm paso 1 incluso para pares `PROC` ($\approx 6.4 \times 10^{-6}$), **todas las pruebas (`P11.1`, `P11.2`, `P11.3`)** usan la regla exacta de parada secuencial de Besag & Clifford (1991):
- Parámetros fijos: `h = 10` excedencias, `B_max = 300 000` réplicas.
- Si se alcanzan `h = 10` excedencias en la réplica $b \le B_{\max}$, el $p$-valor exacto insesgado es $p = h / b$.
- Si se completa $B_{\max}$ con $g < h$ excedencias, $p = (g + 1) / (B_{\max} + 1)$ ($p_{\min} = 3.33 \times 10^{-6} < 6.4 \times 10^{-6}$).
- Semilla única: `SEMILLA = 20261211`.

---

## §1 Familia confirmatoria (Holm step-down, $m = 3$, $\alpha = 0.05$)

Ponderación jerárquica por nivel de archivo (idéntica a `P07b`): `LOTE` peso $w = 4$, `PROC` peso $w = 1$, normalizados a media 1 para Simes ponderado, BH ponderado ($q_w < 0.05$) y BY ponderado (sensibilidad `R7` ante dependencia entre pares que comparten quipus).

### `P11.1` — Transferencia de totales de grupo en orden (`A → B`, estilo Inkawasi `UR278 → UR266`)
- **Elegibilidad:** pares confirmatorios donde al menos una dirección tiene $\ge 5$ sumas de grupo válidas ($\ell \ge 2$, $\ge 2$ positivos, suma $\ge 10$) en `A` y $\ge 5$ colgantes con valor $\ge 10$ en `B`.
- **Estadístico corregido (`B2`, `R1`):** subsecuencia común más larga (LCS que respeta el orden, directa o invertida en `B`) sobre los valores de $G_A$ y $V_B$. Se reconstruye el camino óptimo y se evalúa **únicamente la suma de pesos de los valores distintos presentes dentro del camino reconstruido** (`ndist >= 4`, ponderando cada valor distinto una sola vez; se elimina la vía «$\ge 5$ totales»). Los pesos de información $w(v) = -\log_2 \hat{p}_{\text{union}}(v)$ se estiman sobre la **unión** de colgantes $\ge 10$ y sumas de grupo $\ge 10$ del corpus. El estadístico del par es $I_{AB} = \max(A \to B, B \to A)$ sobre orientaciones directa e invertida.
- **Nulo conservador (`B3`):** $p = \max(p_{M2}, p_{M\_grp})$, ambos con Besag–Clifford (`h = 10, B_max = 300 000`):
  - `M2`: permutación intra-quipu por clases de dígitos en `A` y `B` (sin poner a 0 si una réplica pierde algún grupo $\ge 10$: se evalúa el mismo LCS con `ndist >= 4` siempre que haya $\ge 4$ elementos).
  - `M_grp`: permutación del orden de las sumas de grupo reales de `A` (preservando la homogeneidad/heterogeneidad exacta de sus grupos) junto con permutación de bloques de grupo de `B` (preservando la estructura local de `B`).
- **Control `R2`:** para todo candidato con $q_w < 0.05$, se reporta también la auto-transferencia $A \to A$ y la fracción de valores literales compartidos entre colgantes de `A` y `B` para descartar copias parciales.

### `P11.2` — Proporcionalidad a razón racional fija $r \ne 1$ (estilo Chirinos)
- **Elegibilidad:** pares confirmatorios no-copia donde ambos quipus tienen $\ge 10$ colgantes positivos.
- **Estadístico:** sobre todas las cuerdas primarias limpias de `A` y `B` (incluyendo ceros para preservar el alineamiento físico de cuerdas, `R4`), máximo sobre el conjunto cerrado $R = \{1/5, 1/4, 1/3, 1/2, 2/3, 3/4, 4/3, 3/2, 2, 3, 4, 5, 10\}$ (todo $r \notin [0.90, 1.11]$), orientación directa/invertida y desplazamiento contiguo sin huecos del número de **valores distintos** $x_i \ge 10$ alineados con $y_j \ge 10$ tales que $|y_j - r x_i| \le \max(1, 0.02 \max(y_j, r x_i))$, exigiendo $\ge 6$ valores distintos. (No se promete razón libre ni alineamiento por grupos en el texto confirmatorio, `B9`).
- **Nulo:** permutación intra-quipu por clases de dígitos (`M2`) en `A` y `B` con Besag–Clifford (`h = 10, B_max = 300 000`), más calibración empírica vinculante en `n = 1 000` pares inter-archivo (`B6`).

### `P11.3` — Partición aditiva en tríos `A = B + C` intra-archivo
- **Elegibilidad:** tríos únicos `(A, B, C)` dentro de unidades `LOTE` o `PROC` con $3 \le n_{\text{elig}} \le 25$ miembros fuera de Inkawasi/Puruchuco (las unidades con $> 25$ miembros excluidas se listan explícitamente en la salida, `R5`), donde los tres quipus tienen $\ge 4$ sumas de grupo con $\ge 1$ positivo y suma $\ge 10$, o $\ge 6$ colgantes positivos.
- **Estadístico combinado (`B4`, `R5`):** máximo sobre roles $(T = X + Y)$, orientaciones directas/invertidas y **ventanas contiguas arbitrarias** en dos vistas (evaluando el mismo máximo en el nulo):
  - **Vista G (sumas de grupo $\ge 10$, admitiendo grupos con $\ge 1$ positivo):** número de valores distintos de $T$ acertados con $S_{T,j} = S_{X,j} + S_{Y,j}$ ($S_{X,j}, S_{Y,j} > 0$, $L \ge 4$).
  - **Vista C (colgantes primarios alineados):** número de valores distintos de $T \ge 10$ acertados con $v_{T,j} = v_{X,j} + v_{Y,j}$ ($v_{X,j}, v_{Y,j} > 0$, $L \ge 6$).
- **Nulo:** permutación condicional de las secuencias de `B` y `C` dejando fija `A` (`M_grp` para Vista G y `M2` para Vista C en cada réplica), con Besag–Clifford (`h = 10, B_max = 300 000`).

---

## §2 Reglas de decisión y veredicto congelado (`B9`)

1. Las compuertas `--control`, `--potencia` y la calibración inter-archivo (`n = 1 000`, tasa $p < 0.01 < 0.020$) son vinculantes (`assert`).
2. Familia Holm ($m = 3$, o $m = 2$ si `P11.3` no pasa control positivo) sobre los $p_{\text{Simes}}$.
3. Un par o trío solo se declara hallazgo confirmado si: (i) pertenece a una prueba que **rechaza en Holm** ($p_{\text{Holm}} < 0.05$), (ii) supera BH ponderado ($q_w < 0.05$; reportando además BY ponderado), y (iii) supera la inspección forense obligatoria (no es copia/duplicado ni artefacto de un valor repetido).
4. Veredicto global:
   - `NUEVOS_ENLACES_ARITMETICOS_INTERQUIPU_CONFIRMADOS` si $\ge 1$ par/trío cumple los tres criterios;
   - `EXCESO_AGREGADO_SIN_PAR_INDIVIDUAL` si alguna prueba rechaza Holm con 0 pares/tríos confirmados;
   - `SIN_NUEVOS_ENLACES_ARITMETICOS_DETECTADOS` si ninguna prueba rechaza Holm (reportando la potencia medida en `--potencia` para acotar qué magnitudes habría detectado el escáner).
