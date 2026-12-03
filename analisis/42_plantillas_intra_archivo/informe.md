# 42 · Búsqueda y evaluación confirmatoria de plantillas administrativas intra-archivo — Preregistro P07b

- **Preregistro sellado (SHA-256):** [P07b_plantillas_intra_archivo.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/35_preregistros/P07b_plantillas_intra_archivo.md) (`v1.1 post-equipo-rojo`, `3452fd5857968df1220bc4041521ce551e768b49e7baae1ab8c0edb1304fcc8e` en [MANIFEST_SHA256.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/35_preregistros/MANIFEST_SHA256.csv)), auditado pre-hash de forma adversarial independiente por `claude-opus-5-5` (14 bloqueantes `B1–B14` y 10 recomendaciones `R1–R10` incorporados antes del sellado).
- **Etapa `E1` sellada en `MANIFEST_SHA256.csv` antes de abrir `E2` (§0.3):**
  - `P07b_E1_B6b` (`B6b.json`): `91728ed9c0f430b37d1d92f86e198b03fcbce42300616e099c4341ebe251edec`
  - `P07b_E1_B7b` (`B7b.json`): `cc391e591f1612b7eabdb02c4d44bf5a08869dd85bfbf632070f34dc0741f299`
- **Scripts reproducibles y trazas literales (`analisis/42_plantillas_intra_archivo/`):**
  - `E0`: [00_definir_archivos.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/00_definir_archivos.py) → [denominadores_P07b.json](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/denominadores_P07b.json), [pares_P07b.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/pares_P07b.csv), [anexo_A_E0.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/anexo_A_E0.md).
  - Motor compartido y benchmark §9.1: [_motor_P07b.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/_motor_P07b.py) → [benchmark_E1.json](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/benchmark_E1.json), `trazas/00_benchmark_E1.log`.
  - `E1`: [01_B6b_diagnostico_y_senuelos.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/01_B6b_diagnostico_y_senuelos.py) (`B6b.json`, `B6b_diagnostico_P07.csv`, `B6b_falsos_positivos.csv`, `trazas/01_B6b.log`) y [02_B7b_potencia.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/02_B7b_potencia.py) (`B7b.json`, `trazas/02_B7b.log`).
  - `E2`: [03_ejecutar_F1.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/03_ejecutar_F1.py) (`F1.json`, `F1_z_pares.csv.gz`, `trazas/03_F1.log`) y [04_ejecutar_F2.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/04_ejecutar_F2.py) (`F2_pares.csv`, `F2_resumen.json`, `trazas/04_F2.log`).
  - `E3`: [05_clasificar_e_inspeccionar.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/05_clasificar_e_inspeccionar.py) (`clasificacion_P07b.csv`, `E3_clasificacion_resumen.json`, `fichas/` [19 fichas], `trazas/05_E3.log`).
  - Anexo post-hoc (no confirmatorio): [06_anexo_posthoc_P07b.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/06_anexo_posthoc_P07b.py) (`anexo_posthoc_P07b.json`, `trazas/06_anexo_posthoc.log`), §5.

---

## 0. Dictamen ejecutivo

**Veredicto congelado del árbol §7 de `P07b`:** **`SOLO_REPLICACION_EXPLORATORIA`** (nodo 8; `F2_REPLICA` por `UR053A~UR053C`, $p = 7.615\times10^{-6}$ ≤ umbral de rango 1 `LOTE` con cualquier $\alpha_{F2}$; sin `F1+`; banderas: ninguna; `B6b` = `CALIBRADO`; `SIN_RESOLUCION_F2` = 0; `A4` OK). Corrección declarada en §4.8: la versión inicial de `05_` exigía rechazar $H_{F2}$ y emitió `SIN_POTENCIA`. Criterios de §6.3.8 que fallan (solo condicionan negativos): `POTENCIA_F2_LOTE = 4 %`, `POTENCIA_F2_ARCHIVO = 20 %`, `POTENCIA_F1 = 32 %`, `CONTROLES_OK = 0/3`. Resultados:

1. **Falsos positivos del `B6` de `P07` explicados (`B6b-D` + `B6b = CALIBRADO`):** Al reejecutar el `B6` de `P07` se reprodujo exactamente `[0,0,0,0,1,2,0,…,1,…]` y se demostró que los 4 falsos positivos eran 100 % **causa `(a)`** (espejos `UR1xxx` ocultos en el lado `AS`: `UR1088` y `UR1034`). En el banco limpio de `P07b` (`23,836` pares A + `12,738` pares B, sin muestreo), los tres criterios de calibración pasan sin remediación (`X_40 = 0/40 <= 4`, `X_100 = 2/100 <= 9`, y las 3 colas `P_Poisson >= 0.089 >= 0.01`). La cola del banco B (3 `p` ≤ 6.06e-5) corresponde por entero a `AS069` frente a `UR118`, `UR119` y `UR149`, pares ya vistos en `P07`.
2. **Familia Holm ($m = 3$, $\alpha = 0.05$) sin rechazos confirmatorios (`0 de 3`):**
   - **`P07b.F1a` (exceso de plantilla intra-archivo vs. inter-archivo):** $T_{F1a} = +0.4293$ (IC 95 % bootstrap `[+0.023, +0.906]`), **$p = 0.0360$** (vs. paso 1 Holm `0.0167` → no rechazada). Señal nominal no confirmatoria. Las dos componentes aportan casi lo mismo a $T$ (A 0.216; B 0.213). Solo B destaca frente a su nulo ($p = 0.0062$, secundario sin alfa), y esa componente proviene de las unidades LOTE de Incahuasi, archivo motivador: sin ellas, $T_B$ ≈ 0.054 (§2.2). La componente A está inflada por $z$ degenerados recortados por R3 (0.216 → 0.124 sin ellos). La exclusión literal de §4.4(1) solo retiró `procedencia:incahuasi`.
   - **`P07b.F2` (pares nuevos individuales, `m_F2 = 4,128` con regla anti-circularidad `B6`: `p := 1` en vistos/controles/copias):** Simes ponderado **$p_{F2} = 0.4731$** (vs. paso 2 Holm `0.0250` → no rechazada). **`0` pares nuevos** superan BH ponderado, BY ponderado o BH sin ponderar.
   - **`P07b.F1b` (firma agregada de «censo actualizado»):** $\tau_b = -0.0288$, **$p = 0.8332$** (`n = 391` pares intra-archivo no-copia; A: $\tau = -0.010$, B: $\tau = -0.044$). En el conjunto del corpus intra-archivo, alinear por color o grupos **no** predice correlación numérica positiva generalizada.
3. **Replicación intra-archivo de `UR053A ~ UR053C` (`ATE 3517`, etiquetado `VISTO_EN_P07`):** Evaluado aparte contra el umbral de rango 1 de `LOTE` (`6.06e-5` a $\alpha = 0.05$, `2.02e-5` a $\alpha = 0.0167$), **`KH0283/UR053A ~ KH0285/UR053C`** alcanza **$p = 7.615\times 10^{-6}$** (`T = 7.011`, `43` cuerdas en 14 tríadas repetidas `W / RL(RB) / AB`, `88.4 %` color exacto, `0.0 %` valor exacto, $\rho = +0.613$ agrupada ($p_{\text{estrat}} = 0.001$), que dentro de cada color se reduce a `W` ($\rho = 0.66$, n = 15; `RL/RB` y `AB` ≈ 0), cociente de totales `36,816 / 1,415 = 26.0×`, y comparte 8 entradas en `22_formularios`). Queda estrictamente clasificado como **`REPLICACION_P07`** (no cuenta como descubrimiento independiente en F2). Re-detección sobre los mismos datos con otro puntaje; no es una replicación independiente.
4. **Curva de potencia (descriptiva, no habilita un negativo).** Celdas no decisivas (n = 30) dan 0.67 con `L = 20` y 0.93 con `L = 30` para plantillas cromáticas exactas en `LOTE`. En Cohorte B, `g = 20` da 0.80–0.97, pero se muestreó con reemplazo sobre solo 12 receptores distintos. Con `CONTROLES_OK = 0/3` el árbol no permite afirmar ausencia. `F1a` observada ($p = 0.036$) está entre las medianas simuladas con $\pi = 0.02$ (0.27) y $\pi = 0.05$ (0.049): no excluye una prevalencia de ≈5 %.
5. **Par subumbral no significativo `UR227~UR228`** ($p = 5.73\times10^{-4}$, $q_{BH,w} = 0.473$): 19 cuerdas de color base `W` que alternan dos colores; solo las 10 posiciones `W:BG` coinciden exactamente. Los inventarios solo difieren en mayúsculas y formato. La verificación de §8.3 descarta un duplicado (largos 28.5–41 cm frente a 10–31.5 cm, 6/20 cuerdas rotas, construcción `:` frente a `-`).

---

## 1. Definición de archivos (`E0`), calibración (`B6b`) y potencia (`B7b`)

### 1.1 Universo congelado (`E0`, determinista)
- **Reglas `B1–B8` aplicadas antes del sellado:** `[E5]` desactivó `R2` en 6 museos con numeración ordinal (`Museo Temple Radicati`, `Puruchuco Museum`, `Museo Larco`, `O. Nunez del Prado`, `Museo de Ica (Ica, Perú)`, `Colección Dauelsberg`), disolvió 10 lotes R2 (incluido el de 24 quipus de Radicati); `R3` retuvo `28` procedencias arqueológicas limpias (`Pachacamac` aporta `59.3 %` de $m^{\text{PROC}}$ e `Incahuasi` `20.4 %`); `B4` fusionó `139` archivos en **`125` unidades únicas** (`102` con $\ge 2$ quipus elegibles); el filtro Tarone `N2` (`B8`) retiró 4 pares no rechazables (`UR1033C~D`, `AS092~AS093`, `AS202~AS203`, `UR257~UR260`, todos posteriormente con `p = 1` por filtro de tramo).
- **Denominadores vinculantes:** $m_A = 1\,891$ (`LOTE = 233`, `PROC = 1\,658`), $m_B = 2\,237$ (`LOTE = 117`, `PROC = 2\,120`), **$m_{F2} = 4\,128$** ($w_{\text{LOTE}} = 5.0$, $w_{\text{PROC}} = 0.629434$; `24` filas con `p_forzado_1 = 1` en Simes/BH por `B6`). Pares inter-archivo en `F1`: `44,121` (A) y `64,923` (B).
- **Micro-benchmark §9.1:** `1.58 × 10⁹` celdas/s en 20 hilos Numba (`1.03 s` por `10⁵` alineamientos), `A4` inicial `1.26 × 10⁻⁵`, determinismo bit a bit verificado, escalón congelado **`ESCALON_2`** (`n_b7 = 50`, `n_std = 200`).

### 1.2 Diagnóstico `B6b-D` y calibración `B6b` (`CALIBRADO`)

| Prueba | Resultado | Umbral congelado (§6.2.4) | Estado |
|---|---|---|---|
| `B6b-D` (réplica literal `B6` de `P07`) | `[0,0,0,0,1,2,0,…,1,…]` (4/4 FP = causa `a`: espejos `UR1088`/`UR1034`) | Diagnóstico previo | **RESUELTO** |
| `X_40` (40 corpus `ARCHIVO`, banco `23,836 A + 12,738 B`) | **`0 / 40`** *(Simes sin filtro NMI rechaza 9/40, IC 95 % [12 %, 38 %], siempre por `AS069~UR118`, `p = 1.5e-6`, `p_NMI = 0.64`, par ya visto en `P07`; debilidad de la definición de $H_{F2}$, §4.12)* | `<= 4` | **PASA** |
| `X_100` (100 corpus `LOTE`) | **`2 / 100`** *(otro par, A `UR010~AS207A`, `p = 1.2e-4`; causa `(b)` según el clasificador, aunque `n_eff = 2.9` también cumple `(c)`)* | `<= 9` | **PASA** |
| Cola `t = 6.056e-5` | `N_t = 3`, `n·t = 2.22`, cociente `1.35`, `P_Poisson = 0.38` | `cociente <= 2` o `P >= 0.01` | **PASA** |
| Cola `t = 7.624e-6` | `N_t = 1`, `n·t = 0.28`, cociente `3.6`, `P_Poisson = 0.24` | `cociente <= 2` o `P >= 0.01` | **PASA** |
| Cola `t = 2.541e-6` | `N_t = 1`, `n·t = 0.093`, cociente `10.8`, `P_Poisson = 0.089` | `cociente <= 2` o `P >= 0.01` | **PASA** |
| Gumbel descriptivo (627 pares A que pasan filtro) | `3.35 %` con `p < 1e-3`; `1.59 %` con `p < 1e-4` | Solo descriptivo | Mal calibrado (no usado en inferencia) |

### 1.3 Curva de potencia sembrada `B7b` (IC Wilson 95 %)

| Celda | $n$ | `LOTE @0.0167` | `LOTE @0.05` | `PROC @0.0167` | `PROC @0.05` |
|---|---:|---:|---:|---:|---:|
| **A · `L=15` ruido 30 % (`LOTE`, decisiva)** | 50 | **0.04** `[0.01, 0.14]` | 0.10 `[0.04, 0.21]` | — | — |
| **A · `L=20` ruido 30 % (`PROC`, decisiva)** | 50 | — | — | **0.20** `[0.11, 0.33]` | 0.28 `[0.18, 0.42]` |
| A · `L=10` exacta / ruido (`LOTE`) | 30 | 0.03 / 0.03 | 0.03 / 0.03 | — | — |
| A · `L=15` exacta (`LOTE`) | 30 | 0.27 | 0.40 | — | — |
| A · `L=20` exacta / ruido (`LOTE`) | 30 | **0.67** / 0.27 | **0.67** / 0.37 | — | — |
| A · `L=30` exacta / ruido (`LOTE`) | 30 | **0.93** / **0.50** | **0.93** / **0.60** | — | — |
| A · `L=30` ruido (`PROC`) | 30 | 0.67 | 0.70 | 0.37 | **0.57** |
| B · `g=12` exacta / ruido / bicromática (`LOTE`) | 30 | 0.43 / 0.17 / **0.50** | **0.60** / 0.33 / **0.63** | — | — |
| B · `g=20` exacta / ruido / bicromática (`LOTE`) (12 receptores distintos, con reemplazo) | 30 | **0.97** / **0.80** / **0.83** | **0.97** / **0.87** / **0.90** | — | — |

- **Controles positivos reales (`CONTROLES_OK = False`, `0/3`):** `UR118~UR119` (`p_B = 7.8e-5` en `B7b` / `1.34e-4` en `F2`, justo sobre `LOTE = 6.06e-5`, con `p_NMI = 0.018`), `UR064~UR068` (fuera de dominio, `p_A = 3.8e-3`), `UR066~UR067` (`p_A = 1.7e-2`).
- **`B7b-F1` (`POTENCIA_F1 = False`):** `F1a` alcanza `0.04` ($\pi = 0.02$), **`0.32`** `[0.24, 0.42]` ($\pi = 0.05$) y **`0.83`** ($\pi = 0.10$); `F1b` `0.98 / 1.00 / 1.00` (cota optimista por fijar filtros de valor bajo nulo en el benchmark).
- **Cohorte C exploratoria (§6.4):** `48/560` siembras detectadas **solo** por C (todas en Cohorte B: `g=12` ruido `11/30`, `g=12` bicromática `13/30`, `g=8` exacta `6/30`; `0` en Cohorte A), sugiere (umbral normal $z = 4.105$ no calibrado) que la pérdida de potencia por omitir C se concentra en formatos de grupos medianos con partición bicromática.

---

## 2. Resultados confirmatorios (`E2`): Familia Holm ($m = 3$), `F1` y `F2`

### 2.1 Tabla oficial de la familia Holm ($\alpha = 0.05$)

| Paso Holm | Hipótesis | Estadístico observado | $p$ observado | Umbral Holm | Decisión |
|---:|---|---|---:|---:|---|
| 1 | **`P07b.F1a`** (exceso intra- vs. inter-archivo) | $T_{F1a} = +0.4293$ (IC95 `[+0.023, +0.906]`) | `0.03600` | `0.01667` | **No rechazada** |
| 2 | **`P07b.F2`** (Simes ponderado, `p_forzado_1 := 1`) | $p_{\text{Simes},w}$ sobre `4,128` hipótesis | `0.47310` | `0.02500` | **No rechazada** |
| 3 | **`P07b.F1b`** (firma «censo actualizado») | $\tau_b = -0.0288$ (`n = 391` pares no-copia) | `0.83322` | `0.05000` | **No rechazada** |

### 2.2 Detalle y robustez de Familia 1 (`F1a` y `F1b`)

- **Secundarios descriptivos de `F1a` (sin alfa propio porque la primaria no rechaza):**
  - `(i)` solo `ARCH_LOTE`: $T = +0.4320$, $p = 0.0564$.
  - `(ii)` por cohorte: **Cohorte B (grupos)** $T = +0.2130$, **$p = 0.0062$**; Cohorte A (color) $T = +0.2163$, $p = 0.1670$.
  - `(iii)` ponderado por par (en vez de balanceado por archivo): $T = -0.0135$, $p = 0.4697$ (compatible con que el exceso nominal resida en unidades pequeñas de pocos quipus, no en las grandes procedencias).
- **Robustez obligatoria §4.4:**
  - Sin archivos motivadores (`UR053` + `Incahuasi`): `F1a p = 0.0342`, `F1b τ = -0.032 (p = 0.835)`.
  - Sin `Pachacamac` (`R4`): `F1a p = 0.0355`, `F1b τ = +0.054 (p = 0.160, n = 164)`.
  - Sin `EXPUESTO_P07`: `F1a p = 0.0358`, `F1b τ = -0.029 (p = 0.832)`.
  - Sin todas las unidades de Incahuasi (LOTE + PROC): $T_B$ = 0.054 y $T_A$ = 0.153 (observado, exploratorio; con el kernel de 10,000 permutaciones, $p_B = 0.2486$ y $p_{F1a} = 0.2284$, §5.1).
  - Pares con $|z_{N1}|$ o $|z_{N3}| > 100$ excluidos: $T_A$ = 0.124 y $T_B$ sin cambio (0.2129; §5.1).
  - Dejar-uno-fuera (`102` unidades): `F1a p ∈ [0.0255, 0.0953]` (unidad más influyente: `Playa Miller #6, Arica`, $\Delta p = +0.059$); `F1b p ∈ [0.1508, 0.8911]` (más influyente: `Pachacamac`).
- El bootstrap mantiene fijo el término inter-archivo.
- **Comparador inter-archivo de `F1b`:** $\tau_{\text{inter}} = -0.0020$ (`n = 10,791`), $\tau_{\text{intra}} - \tau_{\text{inter}} = -0.0268$ ($p = 0.957$).

### 2.3 Reporte completo de Familia 2 (`p_real <= 1e-3` y replicaciones `VISTO_EN_P07`)

Verificación `A4` sobre los `14` candidatos reales de Etapa 2 de Cohorte A: $\max|f_{32} - f_{64}| = 2.404 \times 10^{-5} < 10^{-4}$ (**OK**). Ningún par llegó a `SIN_RESOLUCION_F2` (`0` pares en techo `L = 2e6`).

| Par (`KH` / `KFG`) | Coh. | Nivel | Etiqueta `P07` | $T$ | $p_{\text{real}}$ | $q_{\text{BH},w}$ | $p_{\text{NMI}}$ | `n_anu` | `val_ex` | $\rho_{\text{val}}$ ($p_{\text{estrat}}$) | Especif. / Clase §5.5 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`KH0283/UR053A` ~ `KH0285/UR053C`** | A | `LOTE` | `VISTO_EN_P07` | 7.011 | **`7.62e-6`** *(alcanza LOTE)* | 1.0 *(forz.)* | — | 43 | 0.0 % | **+0.613 (0.001)** | `PLANTILLA_DE_ARCHIVO` / `REPLICACION_P07` |
| `KH0505/UR268` ~ `KH0511/UR273B` | B | `PROC` | `VISTO_EN_P07` | 5.466 | `1.04e-4` | 1.0 *(forz.)* | 0.402 | 24 | 0.0 % | +0.379 (0.123) | `REPLICACION_P07` *(sin NMI)* |
| `KH0358/UR118` ~ `KH0359/UR119` | B | `LOTE` | `CONTROL_POS` | 5.347 | `1.34e-4` | 1.0 *(forz.)* | 0.018 | 123 | 1.6 % | +0.091 (0.993) | `CONTROL_POSITIVO` |
| `KH0505/UR268` ~ `KH0514/UR275` | B | `PROC` | `VISTO_EN_P07` | 5.221 | `1.64e-4` | 1.0 *(forz.)* | **0.0005** | 93 | 0.0 % | **+0.839 (0.002)** | `REPLICACION_P07` *(13 tipos en `22_form`)* |
| `KH0500/UR264` ~ `KH0511/UR273B` | B | `PROC` | `EXPUESTO_P07` | 4.986 | `2.88e-4` | 0.609 | 0.374 | 18 | 0.0 % | +0.258 (0.808) | `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` |
| **`KH0464/UR227` ~ `KH0465/UR228`** | A | `LOTE` | **`NUEVO_ESTRICTO`** | 4.535 | `5.73e-4` | 0.473 | — | 0 | — | — | `INDETERMINADO_VALORES` *(tramo B sin nudos)* |
| `KH0101/UR1088` ~ `KH0433/UR195` | B | `PROC` | `EXPUESTO_P07` | 4.130 | `6.90e-4` | 0.905 | 0.029 | 47 | 27.7 % | −0.106 (0.419) | `ZONA_GRIS_MIXTA` |
| `KH0504/UR267B` ~ `KH0506/UR269` | B | `PROC` | **`NUEVO_EN_ARCHIVO_VISTO`** | 4.610 | `9.21e-4` | 1.000 | 0.0014 | 64 | 1.6 % | +0.081 (0.726) | `PLANTILLA_INDEPENDIENTE` |

*(Los demás `VISTO_EN_P07` en `F2` quedan por encima de `1e-3`: `UR064~UR067` `p=1.84e-3`, `UR053C~UR053D` `p=3.18e-3`, `HP025~HP026` `p=4.40e-3`, `UR118~UR119` (A) `p=0.235`, `UR268~UR275` (A) `p=0.647`, `UR268~UR273B` (A) `p=1.0`.)*

---

## 3. Inspección física y arqueológica (`E3`, §8 y `B13`)

Se generaron **19 fichas cuerda a cuerda** en `analisis/42_plantillas_intra_archivo/fichas/` (los 8 pares con `p_real <= 1e-3` más hasta 2 pares de contraste no significativos del mismo archivo por cada par, semilla `20261203`), aplicando exclusivamente los indicadores objetivos congelados en `B13`:

1. **`KH0283/UR053A ~ KH0285/UR053C`** ([01_A_KH0283_KH0285.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/fichas/01_A_KH0283_KH0285.md)): ambos en el Banco Central de la Reserva bajo el mismo inventario `ATE 3517` (`created_by = cbrezine`). Alinea `43` cuerdas consecutivas en `14` repeticiones de la tríada cromática `W / RL(o RB) / AB` (`88.4 %` color exacto), con un patrón de escala muy nítido: `UR053A` suma `36,816` (`W` en `128–2,716`, `RL` en `137–734`, `AB` en `72–756`) y `UR053C` suma `1,415` (`W` en `16–74`, `RL/RB` en `10–26`, `AB` en `2–17`; cociente `26.0×`, $\rho = +0.613$, $p_{\text{estrat}} = 0.001$). Comparte `8` claves de formulario en `22_formularios` (incluida `Cg: W|R`, `bien apoyado-local`). Es compatible con dos registros de un mismo formato a escalas distintas; la coherencia numérica cuerda a cuerda solo aparece en `W` (§5.3).
2. **`KH0505/UR268 ~ KH0514/UR275`** ([04_B_KH0505_KH0514.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/fichas/04_B_KH0505_KH0514.md)): archivo de Incahuasi, `26` grupos alineados (`80.8 %` igualdad exacta de tamaño de grupo), partición de color conservada (`p_NMI = 0.0005`), `0 %` valores exactos, $\rho = +0.839$ (`p_estrat = 0.002`), compartiendo `13` entradas en `22_formularios/formularios.csv` (`0` sumas cruzadas en `13_sistema_incahuasi`). No alcanza el umbral `PROC` (`1.64e-4` vs. `7.62e-6`), pero constituye el ejemplo más claro de formato estructural compartido con cifras distintas en Incahuasi.
3. **`KH0464/UR227 ~ KH0465/UR228`** ([06_A_KH0464_KH0465.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/fichas/06_A_KH0464_KH0465.md)): Ethnologisches Museum (Berlín), procedencia Pisco, mismo inventario `VA44677a(B)` / `VA 44677 a(b)` (`created_by = gurton`). Alinea `19` cuerdas alternantes `W:BG / W:MB(W-AB)` (`100 %` `color_base = W`), anudadas en `UR227` (`10–90`; suma del tramo 600 (690 es el total del quipu); 14 de 19 cuerdas anudadas) pero completamente sin anudar (`0`) en el tramo correspondiente de `UR228` (`orden 54..72`, grupos `28..37`), por lo que entra en `INDETERMINADO_VALORES` y no supera BH (`q_BH_w = 0.473`). Comparación física de §8.3: no es un duplicado. Largos y terminaciones distintos (`UR227` 28.5–41 cm, terminación `K`; `UR228` 10–31.5 cm, 6 de 20 cuerdas rotas `B`); construcción `W:MB` (`:`) frente a `W-MB`/`W-AB` (`-`); solo las 10 posiciones `W:BG` son exactas y las 9 restantes coinciden solo en el color base. Otros 5 pares de inventarios de Berlín y Peabody que difieren solo en mayúsculas y formato (`AS173/AS174`, `AS177/AS178`, `UR213/UR214`, `UR041/UR042`, `UR1180/KH0198`) son objetos distintos. Incoherencia de catálogo: `UR226` (`a(A)`) figura como Pachacamac y `(B)`/`(b)` como Pisco.

**Comparación cuantitativa §8.2, sobrevivientes ($p_{\text{real}} \le 10^{-3}$) frente a contrastes del mismo archivo** (`E3_clasificacion_resumen.json`; `n` = fichas con el indicador definido):

| Indicador | `n` sobrev. | Mediana sobrev. | Media sobrev. | `n` contr. | Mediana contr. | Media contr. | Δ medianas |
|---|---:|---:|---:|---:|---:|---:|---:|
| $T$ | 8 | 5.1034 | 5.1632 | 11 | 0.3776 | 0.7668 | +4.7258 |
| fracción color base igual | 2 | 0.9419 | 0.9419 | 1 | 1.0000 | 1.0000 | −0.0581 |
| fracción de grupo igual | 7 | 0.6250 | 0.6156 | 10 | 0.6863 | 0.6504 | −0.0613 |
| tasa de valor exacto | 7 | 0.0000 | 0.0441 | 2 | 0.0000 | 0.0000 | 0.0000 |
| $\rho_{\text{val}}$ | 7 | 0.2578 | 0.3079 | 2 | 0.0699 | 0.0699 | +0.1878 |
| entradas en `22_formularios` | 8 | 2.0 | 3.75 | 11 | 1.0 | 1.2727 | +1.0 |

Fuera de $T$, que define la selección, las diferencias de mediana son pequeñas y en tres indicadores hay solo 1–2 contrastes: la inspección no separa a los sobrevivientes de sus contrastes salvo por el propio puntaje.

---

## 4. Desviaciones y decisiones técnicas declaradas (§9)

Todas las decisiones técnicas se tomaron en `E1` (antes de abrir `E2`) o durante `E2` respetando estrictamente los umbrales, pesos, denominadores y el árbol §7 sellados:

1. **Escalón congelado `ESCALON_2` (§9.1):** Activado en el micro-benchmark previo a `E1` (`n_b7 = 50` en celdas decisivas, `n_std = 200`).
2. **Estandarización de Cohorte B:** El preregistro no fijaba qué nulo usar para estandarizar `T_B`; se utilizó `N_B1` (equivalente en grupos al `N3` de A) de manera uniforme en `E1` y `E2`.
3. **Exclusiones del banco `B6b`:** Se aplicó la unión de las exclusiones de §6.2.1 y §6.2.2 a ambas cohortes A y B (más conservador contra duplicados ocultos). En `B6b` el `p_N2` exacto solo se disparó cuando $D \le 10^5$ y los demás nulos daban $p \le 0.06$ (idéntico para la decisión).
4. **Simplificaciones declaradas de `B7b` (anotadas en `B7b.json`):** (i) regla de parada del primer cruce `(h+1)/(n+1) <= umbral` (ligeramente optimista respecto a Clopper–Pearson, pero ninguna celda decisiva superó `0.20`); (ii) línea base de `B7b-F1` tomada de señuelos `B6b` para no abrir `E2`; (iii) en `B7b-F1b` se usó solo escala A con filtros de valor fijos (potencia `0.98–1.00` es cota superior); (iv) en `B7b` Cohorte B `g = 12, 20` se muestreó con reemplazo sobre los `21` y `12` receptores disponibles; en `B7b-F1` B se usó `g = 8` con ruido ±1.
5. **Implementación del nulo `F1b` y `z` degenerados (`03_ejecutar_F1.py`):** Claves aleatorias compartidas por `(quipu, réplica, cuerda)` dentro de cada cohorte (manteniendo exacta la distribución uniforme dentro de `quipu × tramo × estrato` y la invariancia de $\mathbb{E}_{\text{estrat}}[\rho]$), sin acoplar índices de cuerda entre A y B; dejar-uno-fuera de `F1b` con `1,000` réplicas (vs. `10,000` en la primaria). El piso `max(sd, 1e-6)` de la estandarización produce `z` degenerados en N1 **y en N3**: en el conjunto de `F1a`, Cohorte A tiene 1,297 pares con `z_N1 < −100` y 1,270 con `z_N3 < −100` (1,647 con `z_pair < −100`); Cohorte B, 1. El recorte R3 los envía a −5 o a +10, de forma asimétrica. El mismo defecto explica la media de −18.40 (mediana 4.61) de las siembras A en `B7b-F1` y probablemente rebajó `POTENCIA_F1`.
6. **Corrección de `tol_rate` en `04_ejecutar_F2.py`, posterior a la corrida:** la alineación de `tol_rate` con `P07 §3.2 (R4)` ($\pm 1$ en un dígito, $\min(a,b) \ge 10$) se hizo a las 20:18, después de la corrida de las 20:01 (la versión ejecutada usaba $|a-b| \le \max(1, 10\,\%\cdot\max)$). `F2_pares.csv` se regeneró con el código actual (A2): todas las columnas salvo `tasa_tol_val` salen idénticas. Efecto nulo en las decisiones (`tasa_tol_val` no entra en §5.5 ni en `F1`).
7. **Herramientas y revisión:** El red-team pre-hash (`B1–B14`, `R1–R10`), `E0`, el motor `_motor_P07b.py`, `E1` (`B6b`, `B7b`) y `E2` (`F1`) se implementaron con `claude-opus-5-5`. La cuota de Claude CLI se agotó tras escribir `04_ejecutar_F2.py`; la ejecución de `04_` y `05_` y la primera redacción de este informe se hicieron sin esa herramienta. Después hubo una auditoría red-team post-ejecución, cuyas correcciones constan en los puntos 5, 6 y 8–12.
8. **Veredicto (A1):** `05_clasificar_e_inspeccionar.py` exigía rechazar $H_{F2}$ para `F2_REPLICA`, en contra del texto sellado de §7. Se corrigió como implementación infiel (no es un cambio del árbol, §9) y se reejecutó `05_`: el veredicto pasa de `SIN_POTENCIA` (nodo 10) a `SOLO_REPLICACION_EXPLORATORIA` (nodo 8).
9. **Fallos de `05_` (A3):** columna `obs_tot` (no `obs_total`; valores reales `UR053A` 0, `UR053C` 0, `UR227` 1, `UR228` 2); columna `nudos` (no `tipo_nudo`), que dejaba vacía la columna de nudos de las 19 fichas; concordancia de límites de grupo, que daba un 100 % trivial sin límites (`UR053C` tiene `grupo = 0` en 61/61 cuerdas) y ahora se mide como Jaccard sobre el conjunto de límites; se añadió la comparación §8.2 (tabla de §3). Fichas regeneradas; scripts y salidas sellados en `MANIFEST_SHA256.csv` (C0).
10. **Bootstrap de `F1a`:** remuestrea unidades solo en el término intra; el término inter-archivo queda fijo.
11. **Falso positivo de `B6b` (`X_100`):** `UR010~AS207A` (`p = 1.2e-4`) se asignó a la causa `(b)` porque el clasificador prueba `(b)` antes que `(c)`; con `n_eff_min = 2.91 ≤ 3` también cumple `(c)`. No cambia `CALIBRADO`.
12. **Debilidad de $H_{F2}$ (A5):** Simes se aplica a los `p_B` sin el requisito NMI. En señuelos rechaza en 9/40 corpus (22.5 %, IC Wilson 95 % ≈ [12 %, 38 %]) por un solo par «solo estructura» (`AS069~UR118`), con `X_40 = 0`. El criterio de cola agrega A y B: solo en B (`n_B = 12,738`), con `t = 6.06e-5` hay `N = 3` frente a 0.77 esperados (`P ≈ 0.043`) y con `t = 2.54e-6` el cociente es ≈31 (`P ≈ 0.032`); ninguno falla a 0.01. Sin efecto en `P07b` (`p_F2 = 0.47`).

---

## 5. Anexo explicativo post-hoc (`C1`, `C2`, `C4`) — no confirmatorio

Calculado por [06_anexo_posthoc_P07b.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/42_plantillas_intra_archivo/06_anexo_posthoc_P07b.py) (`anexo_posthoc_P07b.json`, `trazas/06_anexo_posthoc.log`) después del sellado de `E2`/`E3`, a raíz del dictamen red-team post-ejecución. **No tiene alfa, no entra en la familia Holm y no modifica el veredicto congelado (`SOLO_REPLICACION_EXPLORATORIA`, nodo 8).** Solo lee archivos sellados.

### 5.1 `C1` — Descomposición de `F1a`

Mismo kernel (copia literal de `f1a_kernel`), mismas 10,000 permutaciones (`F1a|perm`), mismos estratos y misma tabla `F1_z_pares.csv.gz`. El script reproduce primero la corrida sellada ($T = 0.4293$, $p = 0.0360$; robustez §4.4(1) $p = 0.0342$) y se detiene si no coincide. Lectura anotada antes de correr: (a) $T_B$ ≈ 0.054 con $p$ no pequeño; (b) $T_A$ ≈ 0.124 y $T_B$ sin cambio.

| Variante | $T_{F1a}$ | $p$ | $T_A$ | $p_A$ | $T_B$ | $p_B$ |
|---|---:|---:|---:|---:|---:|---:|
| Primaria sellada (referencia) | 0.4293 | 0.0360 | 0.2163 | 0.1670 | 0.2130 | 0.0062 |
| (a) sin ninguna unidad de Incahuasi (`procedencia:incahuasi` + 6 `LOTE`) | 0.2069 | 0.2284 | 0.1530 | 0.2960 | 0.0539 | 0.2486 |
| (b) sin pares con $\lvert z_{N1}\rvert$ o $\lvert z_{N3}\rvert > 100$ | 0.3372 | 0.0025 | 0.1243 | 0.0741 | 0.2129 | 0.0062 |
| (c) ambas | 0.1144 | 0.1688 | 0.0606 | 0.2444 | 0.0538 | 0.2491 |

- (a) usa `use_u = 0` en las 7 unidades, igual que §4.4 de `03_`: sus pares salen del término intra y del inter. (b) excluye 4,240 pares A (175 intra) y 2 pares B (0 intra); el criterio $\lvert z\rvert > 100$ incluye también `z` positivos extremos, por eso supera los 1,647 pares con `z_pair < −100` de §4.5.
- Lectura: la componente B depende entera de Incahuasi. Al retirar los `z` degenerados, el ruido del nulo baja (sd 0.210 → 0.115) y el $p$ global de (b), 0.0025, queda por debajo del paso 1 de Holm; pero ese $p$ sigue sostenido por la componente B de Incahuasi, y al quitar también Incahuasi (c) no queda señal ($p = 0.169$). Al ser post-hoc, (b) no rescata `F1a`.

### 5.2 `C2` — Cohorte B fuera de Incahuasi

61 unidades no-Incahuasi tienen pares B en `F1a`. Top 10 por `z` medio (z_pair recortado a [−5, 10]):

| Unidad (`KFG`) | Museo | Inventarios | Pares B | `z` medio | `z` máx | `held_out` |
|---|---|---|---:|---:|---:|---:|
| `UR040–UR042` | Peabody Museum, Harvard | `32.30.30/53(A)`, `/53a`, `/54` | 1 | 1.845 | 1.845 | 0/3 |
| `AS036–AS037` | Museo Jijón y Caamaño (Quito) | `P501A`, `P501B` | 1 | 1.372 | 1.372 | 0/2 |
| `UR1144`, `UR1165` | Museum für Völkerkunde, Berlín | `VA42563`, `VA42564` | 1 | 1.360 | 1.360 | 0/2 |
| `AS074–AS080` | Musée Quai Branly / Musée de l'Homme | `64.19.1.2–8` | 9 | 1.044 | 3.235 | 0/7 |
| `UR226–UR228` | Ethnologisches Museum, Berlín | `VA44677a(A)`, `a(B)`, `a(b)` | 3 | 0.913 | 1.884 | 0/3 |
| `UR131A–C` | Museo Chileno de Arte Precolombino | `21163` | 3 | 0.861 | 1.303 | 0/3 |
| `procedencia:rt 16905 mnaahp decomiso` | MNAAHP | `RT-16905` | 1 | 0.762 | 0.762 | 2/2 |
| `UR117A–D` | Museum of Worldculture, Gotemburgo | `32.7.3` | 2 | 0.542 | 1.068 | 0/4 |
| `UR242–UR244`, `UR246` | Ethnologisches Museum, Berlín | `VA42607(A–C)`, `VA 42607 d` | 6 | 0.473 | 1.387 | 0/4 |
| Dumbarton Oaks | Dumbarton Oaks | `PC.WBC.2016.071`, `.072` | 1 | 0.452 | 0.452 | 2/2 |

- La mayoría de estas unidades aporta 1–3 pares; solo `AS074–AS080` (9 pares) y `VA42607` (6) tienen más de 3. `held_out == 1` cubre 5 quipus en las 61 unidades, 4 de ellos en este top 10 (`RT-16905` y Dumbarton Oaks): la columna no ofrece una muestra de confirmación útil para B.
- **`AS069 ~ {UR118, UR119, UR149}`** (Lluta frente a Paracas y Hacienda Ullujalla y Callengo; `VISTO_EN_P07`, fuera de `F1`): en `P07`, $p_B$ = 1e-6, 5e-6 y 2e-5 (45, 48 y 32 grupos alineados), con $p_{\text{NMI}}$ = 0.691, 0.076 y 0.949; en el banco `B6b`, $p$ = 1e-6, 1.5e-5 y 2.4e-5, con $p_{\text{NMI}}$ = 0.639, 0.117 y 0.879. Es una similitud de estructura de grupos sin partición cromática compartida.

### 5.3 `C4` — Anatomía de `UR053A ~ UR053C`

Las 43 cuerdas alineadas son `UR053A` orden 0–42 y `UR053C` orden 7–49, todas colgantes primarias. Suma del tramo: 34,026 y 1,055; totales primarios: 36,816 y 1,415. $\rho$ agrupada = 0.6130.

| Color | n | $\rho$ (p) | Tendencia en tríada A / C | $\rho$ parcial \| tríada | ΣA/ΣC | Mediana A/C [IQR] | Rango A / C |
|---|---:|---|---|---:|---:|---|---|
| `W` | 15 | **+0.661** (0.0073) | −0.575 (0.025) / −0.741 (0.0016) | +0.427 | 33.58 | 32.09 [25.72, 41.08] | 128–2,716 / 16–74 |
| `RL/RB` | 14 | −0.066 (0.822) | +0.266 (0.358) / +0.269 (0.352) | −0.149 | 26.55 | 26.98 [16.31, 44.81] | 137–734 / 10–26 |
| `AB` | 14 | +0.115 (0.694) | +0.771 (0.0012) / +0.293 (0.309) | −0.182 | 35.07 | 38.75 [23.51, 54.76] | 72–756 / 2–17 |

- **Permutación dentro de cada color** (10,000): Σρ = 0.710, $p = 0.0650$ (nulo −0.014 ± 0.480). Tras descontar la tendencia lineal en el índice de tríada (residuos de rango), Σr = 0.097, $p = 0.4131$. La coherencia cuerda a cuerda se concentra en `W` y se explica en buena parte por el descenso que comparten las dos series. Al descontar la tríada, `W` conserva $\rho$ parcial = +0.43, pero el conjunto deja de destacar.
- **Escala por color:** los cocientes A/C son del mismo orden en los tres colores (medianas 27–39) y tienen IQR anchos, así que no hay un factor de conversión fijo cuerda a cuerda.
- **Sumas cruzadas con `UR053B`, `D` y `E`** (objetivos: valores ≥ 10 y totales; fuente: sumas de tramos contiguos de ≥ 2 colgantes primarios de A o C; nulo: orden permutado, 1,000 réplicas). Con `UR053A`: 0 coincidencias en los tres miembros. Con `UR053C`: 12 (B; nulo 18.2), 35 (D; nulo 36.4) y 13 (E; nulo 16.3), todas en o por debajo del nulo. El total primario de `UR053E` (1,032) coincide con dos tramos de `UR053C`, pero eso ocurre en el 67.1 % de las permutaciones. Ningún total de un miembro es suma exacta de otros dos (totales primarios: A 36,816; B 1,000; C 1,415; D 4,181; E 1,032).

### 5.4 Borrador `C3` para un eventual `P07c` (no ejecutado; condiciones de diseño)

1. Incahuasi (`procedencia` + las 6 unidades `LOTE`) excluido de la prueba primaria y analizado aparte como archivo ya visto.
2. `z` robusto basado en rangos, sin piso `sd ≥ 1e-6` ni recorte asimétrico.
3. $H_{F2}$ con $p_B^* = \max(p_B, p_{\text{NMI}})$ y calibración directa de Simes en señuelos, con cola evaluada por cohorte.
4. Banco de señuelos sin pares ya vistos; Cohorte C conjunta (48/560 siembras solo detectadas por C, todas en B con `g` = 8–12).
5. `AS069 ~ {UR118, UR119, UR149}` como pregunta separada entre archivos, declarada como ya vista.
6. Se preregistra y se sella antes de abrir datos nuevos; ninguna cifra de este anexo sirve de umbral.
