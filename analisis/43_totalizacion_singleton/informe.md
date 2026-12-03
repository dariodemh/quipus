# 43 · Totalización de grupos por cuerdas aisladas («singletons») y por bloques de grupos — Preregistro P08b

- **Preregistro sellado:** [P08b_totalizacion_singleton_y_grupos.md](../35_preregistros/P08b_totalizacion_singleton_y_grupos.md) (`v1.1 post-equipo-rojo`, SHA-256 `19e5ee13…598d`), con `P08b_compuerta` (`091495cf…313d`) y `P08b_expuestos` (`286f438d…04d2`) en [MANIFEST_SHA256.csv](../35_preregistros/MANIFEST_SHA256.csv).
- **Scripts:** [00_potencia_P08b.py](00_potencia_P08b.py) (§4.2, ejecutado antes que `01`) y [01_ejecutar_P08b.py](01_ejecutar_P08b.py) (script único: recompuerta, detector, nulos, Holm, árbol §6 y mapa §5). Los dos se sellaron en el manifiesto **antes** de su ejecución completa (`P08b_script_01` = `bfa39171…c288`; `P08b_script_00_potencia` = `529b6a0e…a924`).
- **Salidas:** [resultados_P08b.json](resultados_P08b.json), [singletons_P08b.csv](singletons_P08b.csv) (379 filas), [quipus_P08b.csv](quipus_P08b.csv) (142 quipus con elegibles), [mapa_convenciones.csv](mapa_convenciones.csv) (689 quipus), [potencia_P08b.json](potencia_P08b.json), [fichas/](fichas/) (11 fichas cuerda a cuerda), trazas [trazas/01_P08b.log](trazas/01_P08b.log) y [trazas/00_potencia.log](trazas/00_potencia.log).
- **Entorno:** Python `3.13.14`, numpy `2.3.5`, pandas `2.3.3`, numba `0.68.0`; semilla `20261204`; $B = 10\,000$.

---

## 0. Dictamen

**Veredicto §6: `CONVENCION_DE_TOTALIZACION_SINGLETON_CONFIRMADA`** (nodo 7.1: `P08b.1` en (2a) sin sufijos y `P08b.5` rechaza, también sin sufijo).

1. **`P08b.1` (prevalencia):** fuera de la muestra que generó la hipótesis (138 quipus, 365 singletons elegibles, sin los 4 motivadores), **67** singletons igualan la suma completa de un grupo adyacente, frente a `4.94` esperados bajo `M2` y `18.08` bajo `M_grp` ($p_{\text{prim}} = 1/10\,001$, $p_{\text{Holm}} = 0.0005$; razón `3.71` sobre el máximo de $E$, exceso `+48.9`). Resiste todas las sensibilidades: sin grupos de valores idénticos (`63`), sin los 17 quipus expuestos (`58` de 335; $E_{M\_grp} = 12.75$), con `M_sing` ($E = 25.39$) y `M_sing_corpus` ($E = 5.36$), con `M_grp` estratificado por longitud ($E = 21.35$) y sin los 58 quipus casi todo singletons. Todos con $p = 1/10\,001$.
2. **`P08b.5` (quipus concretos):** Simes sobre los $K = 48$ quipus del filtro de Tarone da $p = 0.0012$ ($p_{\text{Holm}} = 0.0048$); sin expuestos, $p = 0.0011$. **Catálogo BH ($q < 0.05$): 7 quipus** — `KH0055`, `KH0079`, `KH0217`, `KH0358` ($q = 0.0012$), `KH0109` ($q = 0.0019$), `AS007`, `KH0359` ($q = 0.0027$). Los 7 tienen además $p_k < 0.01$.
3. **No replican:** la totalización acumulada multi-grupo (`P08b.3`: 8 frente a 3.82, $p = 0.029$, $p_{\text{Holm}} = 0.088$), la dirección de lectura (`P08b.2`: $T_2 = +27$, $p = 0.085$) y el marcaje cromático (`P08b.4`: 21 frente a 19.0, $p = 0.26$).
4. **ADVERTENCIA CRÍTICA POST-HOC (§6.2 y §8 — invalida la lectura sustantiva como «nueva convención de colgantes»):** la auditoría forense directa contra OKR `khipu.db`, `union == 'T'` de KFG y `KH0696.xlsx` ([02_anexo_posthoc_T_P08b.py](02_anexo_posthoc_T_P08b.py) → [anexo_posthoc_T_P08b.json](anexo_posthoc_T_P08b.json)) demuestra que **60 de los 67 aciertos confirmatorios de `P08b.1` (89.6 %)** —y **7 de los 7 quipus confirmados de `P08b.5` (100 %: 39/39 aciertos)**, así como **14/14 singletons de los 3 motivadores del maestro (`AS006`, `KH0277`, `KH0482`)** y `KH0696 p32 = 149` (nota: *«Loop thru P33-p38»*)— son físicamente **cuerdas superiores (`T`)** aplanadas como colgantes `tipo = 'p'` en KFG (incluyendo `AS001`–`AS004`, `AS007`, `QU009`, `QU014`–`QU016`, `QU019` con `union = 'T'`, y `KH0055`, `KH0079`, `KH0109`, `KH0217`, `KH0358`, `KH0359`, `KH0405`, `KH0424` emparejados con `CORD_CLASSIFICATION = 'T'` en OKR `khipu.db` / `okr_rescate_T`). Otro acierto (`KH0082 p286`) es una cuerda marcadora (`M`). Al restringir el análisis a los **171 singletons colgantes genuinos (`PENDANT_P_PURO`, sin `T` ni `M`)**, el exceso desaparece: **$T_{\text{obs}} = 6$ (0 izq., 6 der.; 5 en S-IDENT) frente a $E_{M\_grp} = 3.40$, $p_{M\_grp} = 0.0529$** (incumple $\alpha = 0.05$ y el criterio de tamaño R1: $\text{dif} = 2.60 < 3$), y **`P08b.5` colapsa a $p_{\text{Simes}} = 1.000$ (0 quipus confirmados en $K = 23$)**. El veredicto congelado se conserva por disciplina de preregistro, pero **NO respalda una convención nueva de totalización por colgantes aislados**. Lo que sí sobrevive es: (i) el hallazgo de higiene de datos (`T → p` en KFG y duplicación 249/249 de `okr_rescate_T` en `maestro_cuerdas.csv`), (ii) la **bidireccionalidad real de las cuerdas superiores `T`** (48 aciertos hacia `grupo - 1` vs 13 hacia `grupo + 1`, liderados por `KH0358/UR118` y `KH0359/UR119`, que `P01.3b` omitía por mirar solo `grupo - 1`), y (iii) la ausencia de exceso en cuerdas de borde intra-grupo.
5. **Mapa §5:** la convención de **cuerda de borde intra-grupo no muestra exceso** (45 casos frente a 48.2 esperados, razón `0.94`). Las convenciones singleton (74 casos en 30 quipus, razón `13.1`) y cuerda `T` de `P01.3b` (53 en 15 quipus, razón `12.3`) sí lo muestran, y aparecen juntas en 10 quipus. Los 58 quipus casi todo singletons (R10) no aportan ningún caso.

---

## 1. Compuerta e insumos

- **§0.1:** los seis SHA-256 coinciden (`maestro_quipus.csv`, `maestro_cuerdas.csv`, `KH0696.xlsx`, preregistro, `compuerta_P08b.json`, `quipus_expuestos_P08b.csv`).
- **§0.3:** `01` recalcula todos los recuentos congelados de `compuerta_P08b.json` y **todos coinciden** (`diferencias = []`): `N_conf = 365`, `Q_conf = 138`, `27/13/14/311` por $J_v$, fracción informativa `0.926`, `83/78/204` por lado, `N_both = 204` en `61` quipus, `305` con $v \ge 20$ en `118` quipus, `58` quipus con $\ge 2$ elegibles, `K = 48` con `263` singletons, `3` sin color, `1` en `held_out`, `58` quipus R10, y `17 / 30 / 9` expuestos.
- **R8:** `0` singletons con valor no entero o nulo; `102` cuerdas en grupos multi-cuerda con valor no entero o nulo (cuentan como `0`); `0` cambios de clase de dígitos (los estratos `M2` son homogéneos por construcción).
- **$n_{\text{ord}} = 1$ por sumas repetidas en $K$:** ningún quipu.

---

## 2. Familia Holm ($m = 5$, $\alpha = 0.05$)

| # | Prueba | Estadístico observado | Nulos ($E$) | $p$ primario | $p_{\text{Holm}}$ | Etiqueta |
|---:|---|---|---|---:|---:|---|
| 1 | **P08b.1** prevalencia singleton = grupo adyacente | $T_1 = 67$ / 365 | `M2` 4.94 · `M_grp` 18.08 | $9.999\times10^{-5}$ | **0.0005** | `TOTALIZACION_SINGLETON_REAL` |
| 2 | **P08b.2** asimetría direccional por quipu | $T_2 = +27$ ($Q_2 = 19$) | cambio de signo ($2^{19} > 2^{14}$: $B = 10\,000$) | 0.0848 | 0.1696 | `SIN_DIRECCION_PREFERENTE` |
| 3 | **P08b.3** acumulado multi-grupo ($k = 2..6$) | $T_3 = 8$ / 305 | `M2` 1.72 · `M_grp` 3.82 | 0.0292 | 0.0876 | `SIN_EXCESO_MULTIGRUPO` |
| 4 | **P08b.4** marcaje cromático intra-quipu | $T_4 = 21$ / 59 sumadores | permutación de $H$ intra-quipu 19.04 | 0.2565 | 0.2565 | `SIN_MARCAJE_DIFERENCIAL` |
| 5 | **P08b.5** Simes sobre $K = 48$ | 7 quipus con $p_k \le 4\times10^{-4}$ | `M2` + `M_grp` por quipu | 0.0012 | **0.0048** | `QUIPUS_TOTALIZADORES_IDENTIFICADOS` |

**Árbol §6:** compuerta superada → `P08b.1` en (2a): rechaza en Holm, cumple R1 (razón `3.71` $\ge 1.5$ y exceso `48.9` $\ge 3$) y S-IDENT mantiene $p_{\text{prim}} = 10^{-4} < 0.05$. Calificadores §3.2: `M_sing` $p = 10^{-4}$ y `M_sing_corpus` $p = 10^{-4}$ (sin `_ESCALA_NO_DESCARTADA`); S-EXP $p_{\text{prim}} = 10^{-4}$ (sin `_DEPENDE_DE_EXPUESTOS`). `P08b.3` en (3c). `P08b.2` y `P08b.4` no rechazan. `P08b.5` rechaza y su S-EXP da $p = 0.0011$ (sin sufijo). Regla 7.1 → **`CONVENCION_DE_TOTALIZACION_SINGLETON_CONFIRMADA`**.

---

## 3. Sensibilidades y secundarios

### 3.1 `P08b.1` (todas con $B = 10\,000$ y la misma semilla)

| Variante | $N$ | $T_{obs}$ | $E_{M2}$ | $E_{M\_grp}$ | $E_{M\_sing}$ | $E_{M\_sing\_corpus}$ | $E_{M\_grp\,\text{estr}}$ | $p_{\text{prim}}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Primaria** | 365 | **67** | 4.94 | 18.08 | 25.39 | 5.36 | 21.35 | $10^{-4}$ |
| S-IDENT (sin aciertos contra grupos idénticos) | 365 | 63 | 4.79 | 17.07 | — | — | — | $10^{-4}$ |
| S-TOL ($\pm 1$) | 365 | 82 | 9.62 | 25.12 | — | — | — | $10^{-4}$ |
| S-EXP (sin los 17 expuestos) | 335 | 58 | 3.22 | 12.75 | 20.52 | 4.68 | 16.00 | $10^{-4}$ |
| Muestra completa (con motivadores) | 379 | 74 | 5.67 | 21.00 | 28.53 | 12.36 | 24.27 | $10^{-4}$ |
| Sin los 58 quipus R10 | 358 | 67 | 4.94 | 18.08 | — | — | — | $10^{-4}$ |
| Solo acierto izquierdo (total **después** del grupo) | 365 | 48 | 2.65 | 9.37 | — | — | — | $10^{-4}$ |
| Solo acierto derecho (total **antes** del grupo) | 365 | 20 | 2.31 | 8.84 | — | — | — | $10^{-4}$ |
| $v \in [10, 49]$ | 136 | 20 | 1.62 | 5.80 | — | — | — | $10^{-4}$ |
| $v \in [50, 99]$ | 50 | 12 | 0.86 | 4.38 | — | — | — | $10^{-4}$ |
| $v \ge 100$ | 179 | 35 | 2.46 | 7.91 | — | — | — | $10^{-4}$ |

Un solo singleton acierta a ambos lados (`QU009 p70 = 83`). Todos los $p$ están en el mínimo $1/10\,001$; los IC 97.5 % de los nulos no pasan de 32 (`M_sing`), lejos de 67.

### 3.2 `P08b.3`

| Variante | $N$ | $T_3$ | $E_{M2}$ ($p$) | $E_{M\_grp}$ ($p$) | $E_{M\_sing}$ ($p$) | $E_{M\_sing\_corpus}$ ($p$) | $E_{M\_grp\,\text{estr}}$ ($p$) | $p_{\text{prim}}$ |
|---|---:|---:|---|---|---|---|---|---:|
| **Primaria** | 305 | **8** | 1.72 (0.0005) | 3.82 (0.0292) | 5.19 (0.0452) | 2.05 (0.0006) | 4.90 (0.0792) | 0.0292 |
| S-IDENT | 305 | 7 | 1.60 (0.0013) | 3.33 (0.0413) | — | — | — | 0.0413 |
| S-EXP | 282 | 8 | 1.55 (0.0002) | 3.54 (0.0167) | 5.14 (0.0404) | 1.82 (0.0003) | 4.48 (0.0457) | 0.0167 |
| Con motivadores | 305 | 8 | 1.73 (0.0005) | 3.82 (0.0292) | — | — | — | 0.0292 |

- Desglose §1.3: **solo $k = 1$: 59**; **solo $k \ge 2$: 8**; ambos: 0. $k_{\min}$ entre los 8: $k = 2$: 6, $k = 3$: 1, $k = 4\text{–}6$: 1 (`KH0079 p104 = 200 = 100 + 25 + 50 + 25`, $k = 4$ hacia la izquierda).
- `KH0696.xlsx` (descriptivo): `p32 = 149 = 73 + 32 + 44` ($k = 3$, $H^{(3)} = 1$; sin acierto con $k = 1$).
- R1 se cumple (razón `2.10`, exceso `4.2`), pero Holm no rechaza.

### 3.3 `P08b.2`

- Aciertos entre los 204 singletons con vecino a ambos lados: solo izquierda `40`, solo derecha `13`, ambos `1`. $d_q \ne 0$ en $Q_2 = 19$ quipus; 15 positivos y 4 negativos.
- Binomial exacta bilateral (duplicando la cola) sobre los signos: $p = 0.0192$ (secundario, sin alfa).
- Sin el quipu de mayor $\lvert d_q \rvert$ (empate a 6 entre `KH0055`, `KH0109`, `KH0217` y `KH0358`; se excluye el primero por `kh_id`, `KH0055`): $T_2 = 21$, $p = 0.151$.
- Control de escala R6 (`M_grp` de $T_2$): $E = -0.02$, $p = 10^{-4}$ (no se interpreta: la prueba primaria no rechaza).
- Lo que impide la dirección es el **par de Paracas `KH0358`/`KH0359`**: $d = -6$ y $-4$, con el total **antes** del grupo (cabecera), mientras que `KH0055`, `KH0079`, `KH0109`, `KH0217` y `AS007` lo ponen **después** (pie). Por región, `Unknown` concentra `33/12` y `Inka, Late Horizon` `7/0`.

### 3.4 `P08b.4`

- Excluidos antes de elegir quipus informativos: 3 sin color y 0 con grupo de referencia con < 50 % de colores conocidos. **21 quipus informativos**, 154 singletons y 59 sumadores; 11 quipus con un solo sumador. Empates de moda: 15 entre los informativos y 51 en total.
- Tasa de color distinto del modal del grupo: sumadores `0.356` y no sumadores `0.326`.

| Secundario (misma permutación, $p$ nominal) | $T_{obs}$ | $E$ | $p$ |
|---|---:|---:|---:|
| (a) R3, referencia = grupo acertado | 16 | 16.72 | 0.704 |
| (b) R4, sin quipus con 1 sumador | 19 | 15.86 | 0.088 |
| (d) blanco (`color_base == 'W'`) | 29 | 31.43 | 0.912 |
| (d) unión R/V distinta de la modal del grupo | 0 | 0.91 | 1.000 |
| (d) `largo` > mediana del grupo | 23 | 18.53 | 0.054 |

### 3.5 `P08b.5`

- $p_k$ ordenados ($K = 48$): `1e-4 ×4`, `2e-4`, `4e-4 ×2`, `0.0108`, `0.0111`, `0.0291`, `0.0714`, `0.0788`, `0.0896`, `0.10`, `0.1029`, `0.185`, `0.209`, `0.40`, `0.467`, `0.75` y 28 valores de `1.0` (quipus con $T_{1,k} = 0$).
- S-EXP (Simes sobre los 45 quipus de $K$ no expuestos): $p = 0.0011$. `AS007` es el único expuesto del catálogo.
- Cruce con unidades `P07b`: `KH0109` (`museo_consecutivo:KH0102+KH0108+KH0109`, `procedencia:pachacamac`), `KH0358` y `KH0359` (`museo_consecutivo:KH0358+KH0359+KH0365`, `procedencia:paracas`). `AS007`, `KH0055`, `KH0079` y `KH0217` no pertenecen a ninguna unidad `P07b`.
- **Todos los quipus con $p_k < 0.05$** (incluidos los que no están en $K$, motivadores y `held_out`): los 7 del catálogo, `QU009` (0.0108), `KH0405` (0.0111), `AS006` (motivador, 0.025) y `KH0424` (0.0291). El quipu `held_out` (`KH0648`) tiene $p_k = 1$.

---

## 4. Reportes fuera de familia

### 4.1 `held_out == 1`
`KH0648 p1 = 56`, sin vecino izquierdo; el grupo derecho suma `47`. **Sin acierto** ($H = 0$, $H^{(3)} = 0$).

### 4.2 Potencia previa (`00_potencia_P08b.py`; aciertos sembrados en réplicas `M2`; $B = 1\,000$)

| Tasa sembrada | `P08b.1` ($p < 0.05$ / $< 0.01$; $R = 200$) | `P08b.3` ($R = 200$) | `P08b.5` Simes ($R = 50$) |
|---:|---|---|---|
| 5 % (18 / 15 sembrados) | 1.00 / 1.00 | 1.00 / 1.00 | 0.10 / 0.00 |
| 10 % (36 / 30) | 1.00 / 1.00 | 1.00 / 1.00 | 0.46 / 0.00 |
| 20 % (73 / 61) | 1.00 / 1.00 | 1.00 / 1.00 | 0.98 / 0.04 |

Las pruebas de corpus tienen potencia completa desde el 5 %. `P08b.5` es la menos potente; la tasa observada (67/365 = 18 %, muy concentrada en pocos quipus) superó esa limitación.

### 4.3 Quipus motivadores (solo descriptivo)

| Quipu | Elegibles | $H$ | $H^{(3)}$ | $p_{M2}$ | $p_{M\_grp}$ ($n_{\text{ord}}$) | Aciertos |
|---|---:|---:|---:|---:|---|---|
| `AS006` | 6 | 4 | 0 | $10^{-4}$ | 0.025 (720, exacto) | `p7 = 105`, `p14 = 120`, `p28 = 138`, `p35 = 140` (todos = grupo izquierdo) |
| `KH0277` | 4 | 2 | 0 | 0.0119 | 0.20 (20) | `p7 = 60` (izq.), `p30 = 100` (ambos lados; grupos idénticos `10×10`) |
| `KH0482` | 4 | 1 | 0 | 0.0169 | 0.50 (24) | `p25 = 288` (izq.) |
| `KH0696` (`.xlsx`) | 1 | 0 | 1 | 1.0 | 1.0 (24) | `p32 = 149 = g1 + g2 + g3` ($k = 3$) |

---

## 5. Catálogo cuerda a cuerda

Fichas completas en [fichas/](fichas/) (racha, grupo, ℓ, cuerdas `orden:valor/color`, suma y acierto). `orden` es la posición en `maestro_cuerdas.csv` (cuenta también subsidiarias). Resumen de los aciertos:

| Quipu | $p_k$ / $q_{\text{BH}}$ | $T_{1,k}$ / elegibles | Aciertos (singleton = suma del grupo) | Lado | `t` OKR igual |
|---|---|---|---|---|---|
| `KH0055` | 1e-4 / 0.0012 | 6 / 11 | `p14 = 40` (1+8+7+17+4+3), `p35 = 33`, `p71 = 49`, `p78 = 40`, `p85 = 32`, `p92 = 76` | izq. (pie) | 6/6 (`t2, t5, t8–t11`) |
| `KH0079` | 1e-4 / 0.0012 | 6 / 19 | `p117 = 32` (8×4), `p126 = 237`, `p144 = 40` (8×5), `p153 = 200`, `p162 = 50`, `p171 = 32` (8×4); más $H^{(3)}$: `p50 = 50 = 25 + 25` ($k = 2$) y `p104 = 200 = 100 + 25 + 50 + 25` ($k = 4$) | izq. | 6/6 (`t18, t19, t21–t24`) |
| `KH0217` | 1e-4 / 0.0012 | 7 / 12 | `p15 = 50`, `p36 = 513`, `p43 = 463`, `p50 = 196`, `p57 = 489`, `p64 = 587`, `p85 = 127`; cuasi-aciertos `p71 = 492` (493) y `p78 = 922` (919) | izq. | 6/7 (`t2, t5, t6, t8, t9, t12`) |
| `KH0358` | 1e-4 / 0.0012 | 6 / 18 | `p59 = 369`, `p66 = 458`, `p80 = 395`, `p124 = 581`, `p138 = 530`, `p145 = 392` | **der. (cabecera)** | 0 |
| `KH0109` | 2e-4 / 0.0019 | 6 / 8 | `p21 = 60`, `p28 = 15`, `p35 = 12`, `p42 = 17`, `p49 = 45`, `p56 = 26` | izq. | 6/6 (`t3–t8`) |
| `AS007` (expuesto) | 4e-4 / 0.0027 | 4 / 9 | `p20 = 131`, `p81 = 147`, `p96 = 80`, `p103 = 124`; cuasi-acierto `p88 = 152` (153) | izq. | 0 |
| `KH0359` | 4e-4 / 0.0027 | 4 / 8 | `p52 = 416`, `p59 = 390`, `p66 = 406`, `p73 = 481` | **der. (cabecera)** | 0 |
| `AS006` (motivador) | 0.025 / — | 4 / 6 | ver §4.3 | izq. | 0 |
| `KH0277` (motivador) | 0.20 / — | 2 / 4 | ver §4.3 | izq. / ambos | 2/2 (`t1, t3`) |
| `KH0482` (motivador) | 0.50 / — | 1 / 4 | ver §4.3 | izq. | 1/1 (`t3`); además `t1 = 283 = p1` |

Rasgos comunes: en `KH0055`, `KH0109`, `KH0217`, `KH0358` y `KH0359` la estructura es casi periódica (grupo de 6 colgantes + 1 total). En `AS007` los grupos tienen entre 4 y 8 cuerdas. En `KH0079` los grupos son de 4 u 8 cuerdas casi idénticas (`8×4`, `8×5`) y el total les sigue. En el par `KH0358`/`KH0359` (Paracas, consecutivos de museo y con plantilla compartida en `P07b`) el total va **delante** del grupo.

---

## 6. Mapa andino de las tres convenciones de totalización (§5; descriptivo, sin $p$ confirmatorio)

$E_{M2}$: conv. 1 y 2 bajo `M2` de corpus; conv. 3 bajo `M2` intra-grupo. Instancias = cuerdas que aciertan.

### 6.1 Global (689 quipus)

| Convención | Candidatos | Instancias | Quipus | $E_{M2}$ | obs/$E$ |
|---|---:|---:|---:|---:|---:|
| 1. Cuerda superior `T` (regla `P01.3b`, `okr_rescate_T`) | 174 | 53 | 15 | 4.31 | 12.3 |
| 2. Singleton totalizador $H$ | 379 | 74 | 30 | 5.67 | 13.1 |
| 2b. Singleton acumulado $H^{(3)}$ ($k \ge 2$) | 379 | 8 | 7 | 1.73 | 4.6 |
| 3. Cuerda de borde (ℓ ≥ 3): cabecera 24 + pie 21 | 4 521 grupos | 45 | 39 | 48.15 | **0.94** |
| — sin motivadores ni expuestos (669 quipus): `T` / singleton / borde | 156 / 335 / 4 219 | 48 / 58 / 41 | 12 / 21 / 37 | 2.56 / 3.22 / 40.89 | 18.7 / 18.0 / 1.00 |
| — solo los 58 quipus R10 | 0 / 7 / 11 | 0 / 0 / 0 | 0 | ≈ 0 | — |

**Coocurrencia por quipu** (`T`, singleton, borde): ninguna 616; solo borde 38; solo singleton 19; singleton + borde 1; solo `T` 5; **`T` + singleton 10**; `T` + borde 0; las tres 0. La cuerda de borde no coincide con las otras dos convenciones y sus aciertos son sobre todo sumas pequeñas (p. ej. `4 = 1 + 1 + 2`, `S = 8`), compatibles con el azar intra-grupo.

### 6.2 Doble registro singleton / cuerda superior y cierre forense (post-hoc; detalle completo en §8)

La auditoría forense directa contra OKR `khipu.db`, `union = 'T'` de KFG y `maestro_cuerdas.csv` (`02_anexo_posthoc_T_P08b.py`) resuelve completamente la superposición:
- **Duplicación sistemática de `okr_rescate_T` y `okr_rescate_M`:** las **249/249** filas `tipo = 't'` de `maestro_cuerdas.csv` coinciden en valor con una fila `tipo = 'p'` del mismo quipu (**245/249** en `(valor, largo)` exacto; **246/249** en `(grupo, valor)` o `(valor, largo)` en 35 quipus), y **493/500** filas `tipo = 'm'` coinciden en `(valor, largo)` exacto en 59 quipus. Al cruzar KFG (`p#`) y OKR (`t#`/`m#`) por nombre, `02_construir_maestro.py` anexó las cuerdas `T`/`M` de OKR sin retirar sus equivalentes aplanados como `p#` en KFG.
- **Auto-igualaciones en `P01.3b` / mapa §5:** al menos 19 de los 53 aciertos de la convención 1 en §6.1 —incluidos 15 en `KH0389` (`t1 = p1 = 20`, `t2 = p10 = 50`, `t5 = p37 = 480`…), `KH0011`, `KH0439`, `KH0477` y `KH0482`— son la cuerda `t` igualando a su propio duplicado `p` en el mismo grupo, lo que infla el recuento de `P01.3b` en §6.1 y la coocurrencia `T + singleton = 10 quipus`.
- **Cierre sobre los 67 aciertos de `P08b.1` y los 7 quipus de `P08b.5`:** **60 de los 67 aciertos (89.6 %)** —no solo 30— son explícitamente cuerdas superiores `T`: 43 emparejadas con `tipo = 't'` / OKR `CORD_CLASSIFICATION = 'T'` (incluyendo los **6/6** de `KH0358/UR118` y **4/4** de `KH0359/UR119` hacia la derecha, más `KH0055`, `KH0079`, `KH0109`, `KH0217`, `KH0405`, `KH0424`, `KH0235`, `KH0323`) y **17** con `union = 'T'` explícito en KFG (`AS001`–`AS004`, `AS007`, `KH0085`, `QU009`, `QU014`–`QU016`, `QU019`). Otro acierto (`KH0082 p286`) es la cuerda marcadora `m40` (`CORD_CLASSIFICATION = 'M'`). Descontadas `T` y `M`, quedan **6 aciertos en 171 colgantes puros** ($p_{M\_grp} = 0.0529$, R1 incumplido, 0 quipus confirmados en `P08b.5`; ver §8).

### 6.3 Por región (`maestro_quipus.region`; solo filas con algún caso)

| Región | Quipus | `T` (inst./quipus) | Singleton (inst./quipus; obs/$E$) | $H^{(3)}$ | Borde (cab./pie) |
|---|---:|---|---|---:|---|
| Unknown | 526 | 49 / 12 | 63 / 22 (11.9) | 7 | 29 (17/12) |
| Inka, Late Horizon | 19 | 0 | 8 / 5 (59.8) | 1 | 2 (1/1) |
| Central Coast, Peru | 27 | 3 / 2 | 1 / 1 | 0 | 2 (1/1) |
| Chachapoyas | 22 | 1 / 1 | 1 / 1 | 0 | 1 (1/0) |
| South Coast, Peru | 19 | 0 | 1 / 1 | 0 | 4 (0/4) |
| Nazca | 6 | 0 | 0 | 0 | 3 (2/1) |
| Huacho | 1 | 0 | 0 | 0 | 1 (1/0) |
| SIN_DATO | 28 | 0 | 0 | 0 | 3 (1/2) |
| Puruchuco | 24 | 0 | 0 | 0 | 0 |

El 81 % de los quipus no tiene región útil (`Unknown`, `unknown` o vacía: 556 de 689), así que el mapa regional casi no informa. Lo único claro es que la convención singleton aparece en el Horizonte Tardío inca (5 quipus del Dallas Museum of Art) y **no aparece** en Puruchuco (24 quipus) ni en Incahuasi (48, por museo).

### 6.4 Por museo (selección: museos con algún caso singleton o `T`)

| Museo | Quipus | `T` | Singleton | Borde |
|---|---:|---|---|---:|
| American Museum of Natural History, NY | 33 | 10 / 3 | 13 / 3 (64.2) | 1 |
| Dallas Museum of Art | 19 | 0 | 8 / 5 (59.8) | 2 |
| Ethnologisches Museum, Berlin | 58 | 4 / 3 | 2 / 2 (6.7) | 6 |
| Centro Mallqui, Leymebamba | 22 | 1 / 1 | 1 / 1 | 1 |
| Proyecto Incahuasi | 48 | 0 | 0 | 0 |
| Puruchuco Museum | 23 | 0 | 0 | 0 |
| University Museum, Pennsylvania | 14 | 0 | 0 | 1 |

La tabla completa (todos los museos, con $E$) está en `resultados_P08b.json → mapa_5.por_museo` y, por quipu, en `mapa_convenciones.csv`.

### 6.5 Por registrador (`created_by`)

| Registrador | Quipus | `T` (inst./quipus) | Singleton (inst./quipus; obs/$E$) | $H^{(3)}$ | Borde (obs/$E$) |
|---|---:|---|---|---:|---|
| SIN_DATO | 55 | 0 | 20 / 11 (12.4) | 1 | 7 / 7.25 |
| tania | 46 | 12 / 2 | 16 / 3 (35.9) | 1 | 6 / 7.09 |
| katie | 147 | 9 / 4 | 12 / 5 (9.9) | 0 | 7 / 8.08 |
| gurton | 118 | 8 / 5 | 8 / 4 (16.4) | 1 | 10 / 8.19 |
| eric | 47 | 21 / 2 | 7 / 2 (17.4) | 2 | 2 / 2.02 |
| chandra | 13 | 0 | 6 / 1 (157) | 0 | 1 / 1.32 |
| cbrezine | 61 | 1 / 1 | 2 / 2 (6.4) | 0 | 4 / 4.27 |
| leah | 66 | 2 / 1 | 2 / 1 (2.5) | 1 | 3 / 3.30 |
| julia | 59 | 0 | 1 / 1 (3.3) | 1 | 2 / 1.35 |
| jclindaniel | 37 | 0 | 0 | 1 | 0 / 1.13 |
| okr_extra_xlsx / okr_transcritos_pdf / huacones_jpg / ascher_databook / luca / Chandra | 19 / 3 / 11 / 3 / 3 / 1 | 0 | 0 | 0 | 1 / 2 / 0 / 0 / 0 / 0 |

La convención singleton aparece con ocho registradores distintos de KFG y en los quipus sin registrador (`SIN_DATO`, sobre todo `AS` y `QU`), así que **no depende de un solo transcriptor**. La convención de borde ronda obs/$E \approx 1$ con todos ellos.

---

## 7. Desviaciones declaradas y decisiones operativas

1. **Nombres de salidas** (por instrucción de la tarea): `singletons_P08b.csv` (§7: `singletons_elegibles.csv`), `quipus_P08b.csv` (`por_quipu_P08b.csv`), `trazas/01_P08b.log` (`trazas/01_ejecutar_P08b.log`). El mapa §5 está en `resultados_P08b.json → mapa_5` y en `mapa_convenciones.csv`; no se generó `mapa_convenciones.json` aparte.
2. **Subsemillas no fijadas en §2** (extensiones del orden R5 que no alteran las siete fijadas): `M_grp` estratificado = `hijo[M_grp].spawn(1)[0]`; §5 = `SeedSequence(20261204).spawn(9)[7]`; potencia = `…spawn(9)[8]`; quipus descriptivos fuera de $K$ (y `KH0696.xlsx`) = segunda llamada `hijo[P08b.5].spawn(n)` en orden de `kh_id`, después de los 48 nietos de $K$.
3. **§5 con $B = 1\,000$** (no $10\,000$) para los nulos de las convenciones 1 y 3. Es descriptivo y sin $p$; la convención 2 usa las $10\,000$ réplicas `M2` de la familia.
4. **Potencia §4.2:** $R = 200$ conjuntos sintéticos por tasa para `P08b.1`/`P08b.3` y $R = 50$ para `P08b.5`, con $B = 1\,000$. La potencia es la fracción con $p_{\text{prim}} < 0.05$ y $< 0.01$. Para que corriera, `00_potencia_P08b.py` se corrigió antes de su primera ejecución completa (registrar el módulo importado en `sys.modules`); su fila del manifiesto se actualizó con el hash final. También se ejecutó con `NUMBA_CACHE_DIR` propio, que no afecta a los resultados.
5. **Interpretaciones operativas** (no especificadas literalmente en v1.1):
   - S-IDENT en `P08b.3` excluye un acierto acumulado si el bloque contiene **algún** grupo idéntico.
   - Solo los grupos válidos pueden ser «idénticos».
   - `M_sing_corpus` permuta los 365 elegibles confirmatorios.
   - En `P08b.4` también se excluyen, antes de elegir quipus informativos, los singletons cuyo grupo de referencia tiene < 50 % de colores conocidos (fueron 0).
   - La unión solo se considera conocida si es `R` o `V`.
   - En la variante R3, la etiqueta $X$ queda fija al permutar $H$.
   - Binomial bilateral de `P08b.2` por duplicación de la cola menor.
   - El empate de mayor $\lvert d_q \rvert$ se resuelve por el primer `kh_id`.
   - Convención 1: el filtro `fuente_cuerda == 'okr_rescate_T'` de `P01.3b` se aplica a los 689 quipus; las 248 cuerdas rescatadas pertenecen todas a quipus con `held_out = 0`.
   - Convención 3: el nulo es `M2` restringido a cada grupo.
6. **Modos de depuración en `01`:** `--prueba` (solo los motivadores, ya vistos en `P08`) y `--humo` (todo el pipeline sobre una réplica `M2` del corpus, ciega a las igualdades reales; $B = 50$; salidas en `_humo/`, que no forman parte de los resultados). Se usaron solo **antes** de sellar `01`. El código sellado es el que produjo `resultados_P08b.json`. `01` no se editó después de sellarlo.
7. **Análisis post-hoc y determinismo de sellado (`D1`):** §6.2 y §8 (`02_anexo_posthoc_T_P08b.py` → `anexo_posthoc_T_P08b.json`) son estrictamente post-hoc. Asimismo, una re-ejecución inmediata de `00_potencia_P08b.py` y `01_ejecutar_P08b.py` tras el sellado inicial de las 05:02:31Z cambió únicamente el campo `"tiempo_s"` (`311.2 → 309.5` y `9.8 → 7.2`, mismo tamaño en bytes: 1 242 y 140 010 B); la verificación criptográfica confirmó coincidencia exacta bit a bit con los SHA-256 originales (`6372cd74…` y `de6db37d…`) al restaurar esos dos tiempos. Se añadieron al manifiesto las entradas de resellado y del anexo post-hoc sin borrar las originales.

---

## 8. Anexo forense post-hoc: estratificación `T` / `M` / `P` y bidireccionalidad de cuerdas superiores

**Script y salida:** [02_anexo_posthoc_T_P08b.py](02_anexo_posthoc_T_P08b.py) → [anexo_posthoc_T_P08b.json](anexo_posthoc_T_P08b.json) (estrictamente post-hoc, misma semilla `20261204` y $B = 10\,000$).

### 8.1 Clasificación física de los 365 singletons confirmatorios (verificada por valor exacto en OKR `khipu.db` + KFG)

| Categoría física | $N_{\text{conf}}$ | Aciertos $H$ | Izq. / Der. | Tasa $H$ | $H^{(3)}$ |
|---|---:|---:|---|---:|---:|
| `TOP_CORD_T_EXPLICITO` (`union='T'` u OKR `T` verificado por valor) | 175 | **60** | 48 / 13 | 34.3 % | 3 |
| `TOP_CORD_T_GEMELO` (emparejado 1-a-1 con `tipo='t'` por grupo/largo) | 15 | 0 | 0 / 0 | 0.0 % | 0 |
| `MARKER_M` (OKR `M` / gemelo `tipo='m'`, p. ej. `KH0082 p286`) | 4 | 1 | 0 / 1 | 25.0 % | 0 |
| **`PENDANT_P_PURO`** (colgantes primarios genuinos, sin `T` ni `M`) | **171** | **6** | **0 / 6** | **3.5 %** | 5 |
| **Total confirmatorio (`P08b.1`)** | **365** | **67** | **48 / 20** | **18.4 %** | **8** |

- **Motivadores (`AS006`, `KH0277`, `KH0482`):** **14/14** singletons y **7/7** aciertos son `TOP_CORD_T` (0 colgantes puros). En `KH0696.xlsx`, `p32 = 149` lleva la nota física *«Loop thru P33-p38, animal fiber (hair?) thru cord, two ply cord»* (cuerda recolectora/superior).
- **Los 7 confirmados de `P08b.5`:** **39/39** aciertos son `TOP_CORD_T_EXPLICITO`; los 4 singletons `PENDANT_P_PURO` dentro de `KH0079` (3) y `KH0358` (1) tienen **0 aciertos**.

### 8.2 Recálculo exacto de `P08b.1` y `P08b.5` sobre colgantes puros (`PENDANT_P_PURO`)

| Estrato post-hoc ($B = 10\,000$, semilla `20261204`) | $N$ | $T_{\text{obs}}$ (Izq./Der.) | $E_{M2}$ ($p_{M2}$) | $E_{M\_grp}$ ($p_{M\_grp}$) | $p_{\text{prim}}$ | $\text{dif}$ / R1 |
|---|---:|---:|---|---|---:|---|
| `P08b.1` original (todos) | 365 | 67 (48/20) | 4.94 (0.0001) | 18.08 (0.0001) | 0.0001 | +48.9 / sí |
| Solo `TOP_CORD_T` (estricto) | 190 | 60 (48/13) | 2.73 (0.0001) | 14.62 (0.0001) | 0.0001 | +45.4 / sí |
| Sin `T`, con `M` | 175 | 7 (0/7) | 2.21 (0.0014) | 3.46 (0.0153) | 0.0153 | +3.54 / sí |
| **`PENDANT_P_PURO` (sin `T` ni `M`)** | **171** | **6 (0/6)** | **2.14 (0.0057)** | **3.40 (0.0529)** | **0.0529** | **+2.60 / NO** |
| `PENDANT_P_PURO` S-IDENT | 171 | 5 (0/5) | 2.05 (0.0202) | 2.64 (0.0497) | 0.0497 | +2.36 / NO |
| `PENDANT_P_PURO` S-EXP | 165 | 6 (0/6) | 2.08 (0.0045) | 3.14 (0.0268) | 0.0268 | +2.86 / NO |

- **`P08b.5` en `PENDANT_P_PURO`:** $K_{\text{puro}} = 23$ quipus, **$p_{\text{Simes}} = 1.000$**, **0 quipus confirmados** a $q_{BH} < 0.05$ (mejor quipu: `KH0246`, 1/5, $p_k = 0.212$, $q_{BH} = 1.0$). Los 6 aciertos son casos aislados (1 por quipu, todos hacia la derecha): `KH0113 p1 = 259`, `KH0142 p1 = 175` ($J_v = 1$), `KH0235 p12 = 14`, `KH0246 p91 = 112`, `KH0460 p1 = 17`, `KH0583 p7 = 40` (= 20+20, excluido en S-IDENT).
- **`P08b.3` en `PENDANT_P_PURO` ($N = 131$):** $T_3 = 5$ vs $E_{M2} = 0.79$ ($p = 0.0008$) y $E_{M\_grp} = 1.68$ ($p = 0.0122$); subgrupo post-hoc cuya prueba preregistrada global no superó Holm ($p_{\text{Holm}} = 0.088$), sin reclamar como hallazgo.

### 8.3 Bidireccionalidad real de las cuerdas superiores (`T`) e impacto en `P01`–`P08`

- **Bidireccionalidad de `T`:** entre las cuerdas `TOP_CORD_T`, 48 aciertos suman `grupo - 1` (izquierda / pos-grupo) y **13 suman `grupo + 1` (derecha / pre-grupo)**, concentrados en `KH0358/UR118` (6), `KH0359/UR119` (4), `KH0405/UR166` (2 izq. + 2 der.) y `QU009` (1 a ambos lados). Esto explica por qué `P01.3b` (unidireccional hacia `grupo - 1`) obtuvo 0/25 en Göteborg.
- **Impacto en `P01`–`P08`:** `P02`–`P07b` filtran estrictamente `nivel = 0 & tipo = 'p'`, de modo que las filas `okr_rescate_T`/`M` nunca entraron en sus análisis. En `P08` (que replica el esquema `tipo = 'p'` de KFG), las 3 sumas locales caras supervivientes (`AS006 p7`, `KH0277 p30`, `KH0482 p25`) y `KH0696 p32` se explican todas por esta fuga `T → p` en KFG. `maestro_cuerdas.csv` permanece inmutable para no romper los sellos SHA-256 de `P01`–`P08b`; la deduplicación queda anotada para un eventual Corpus Maestro v3.

---

*Ejecución: 2026-12-03. `01_ejecutar_P08b.py` sobre el corpus completo: 7.2 s de cómputo; `00_potencia_P08b.py`: ≈ 310 s; `02_anexo_posthoc_T_P08b.py`: 6.3 s.*
