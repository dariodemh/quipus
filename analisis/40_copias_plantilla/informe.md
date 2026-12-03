# 40 · Búsqueda de copias «de plantilla» (color y estructura con valores distintos) — Preregistro P07

- **Preregistro sellado (SHA-256):** [P07_copias_plantilla.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/35_preregistros/P07_copias_plantilla.md) (`v1.1 post-equipo-rojo`, `ac13f52d8806e85bcc710839004f5c02a4601b8a5517d1b2eb36de8e9b9fa9a0` en [MANIFEST_SHA256.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/35_preregistros/MANIFEST_SHA256.csv)), auditado pre-hash y post-ejecución por Claude Opus (CLI).
- **Scripts reproducibles y trazas:**
  - Barrido completo Cohorte A, Cohorte B y 20 corpus señuelo (B6): [01_ejecutar_P07_copias_plantilla.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/40_copias_plantilla/01_ejecutar_P07_copias_plantilla.py) (semilla fija `20261202`).
  - Curva de potencia sembrada (B7) y consolidación: [02_completar_P07_potencia_y_resumen.py](file:///c:/Users/D/Documents/GitHub/quipus/analisis/40_copias_plantilla/02_completar_P07_potencia_y_resumen.py) (semilla fija `20261202`).
  - Trazas completas de las corridas por etapas archivadas en `trazas/` (`01_cohorte_A_y_pos_controls.log` a `04_B7_L20_L30_y_consolidacion.log`).
- **Salidas:** [resultados_P07.json](file:///c:/Users/D/Documents/GitHub/quipus/analisis/40_copias_plantilla/resultados_P07.json), [cohorte_A_resultados.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/40_copias_plantilla/cohorte_A_resultados.csv), [cohorte_B_resultados.csv](file:///c:/Users/D/Documents/GitHub/quipus/analisis/40_copias_plantilla/cohorte_B_resultados.csv) e insumo congelado `insumos/issue2_tabla_compartida_20261202.json`.
- **Origen:** Punto pendiente §5 y §7.2 de [analisis/14_copias/informe.md](file:///c:/Users/D/Documents/GitHub/quipus/analisis/14_copias/informe.md#L272).

---

## 0. Dictamen ejecutivo

**Veredicto binario congelado de `P07`:** **`SIN_POTENCIA`** (regla congelada §4.2: el control positivo `UR118~UR119` no se recupera a `q_BH < 0.05` en ninguna cohorte y la potencia sembrada en $L = 15$ es `2.0 % < 50 %`), **con bandera adicional `DESCALIBRADO`** (FWER empírica = FDR bajo nulo global en los 20 corpus señuelo B6 = `3/20 = 0.150 > 0.05`, aunque con evidencia estadística débil: IC 95 % `[0.03, 0.38]`, binomial $P(X \ge 3 \mid 0.05) = 0.075$). Por tanto, **no se puede emitir `NEGATIVO_CON_POTENCIA_VERIFICADA`**.

El experimento establece los límites concretos de una búsqueda ciega corpus-wide por color/estructura:

1. **Cero detecciones a escala corpus-wide en ambas cohortes:**
   - **Cohorte A (alineamiento cromático intra-registrador, 513 quipus, $m_A = 46\,023$ pares):** `0` pares pasan `q_BH < 0.05` (y `0` pasan `q_BY < 0.05`) bajo $p_{\text{par}} = \max(p_{N1}, p_{N2}, p_{N3})$ resuelto por Besag–Clifford hasta $L = 2\times 10^6$ ($p_{\min} = 5\times 10^{-7} < 0.05/m_A = 1.09\times 10^{-6}$).
   - **Cohorte B (alineamiento estructural de grupos en todo el corpus, 367 quipus, $m_B = 67\,161$ pares):** `0` pares pasan `q_BH < 0.05` bajo $\max(p_{B1}, p_{B2})$ con Besag–Clifford hasta $L = 2\times 10^6$.
2. **Qué acota la curva de potencia sembrada (`B7`) y qué queda abierto:**
   - Para plantillas cortas o medianas ($L = 10$: **`0.0 %`**; $L = 15$: **`2.0 %`** en corpus BH `1.09e-6`) y para formatos bicromáticos (`UR118~UR119`, excluido del filtro de $\ge 3$ colores en Cohorte A y con $p_B = 2.06\times 10^{-4}$, $q_{\text{BH}} = 1.0$ en Cohorte B), la búsqueda ciega sobre 46 023–67 161 pares con nulos de bloques **carece de potencia**.
   - Con una potencia estimada de **`56–80 %`** en $L = 20\text{–}30$ (`5/9 = 55.6 %`, IC 95 % `[0.21, 0.86]` en $L=20$; `8/10 = 80.0 %` en $L=30$, respaldados por Gumbel `N2` con `59.6 %` y `79.8 %` en $n=99$), cero detecciones hacen **improbable, aunque no imposible**, la existencia de copias **cromáticamente exactas (100 %)** de $\ge 20\text{–}30$ colgantes policromáticos **dentro de cada registrador**. Tres límites críticos de esa cota: *(i)* Cohorte A no compara color entre registradores distintos; *(ii)* el control real `UR064~UR068` (50 alineados, 60 % color exacto) **no** se recupera ($p_{\text{par}} = 0.006$), así que para copias cromáticas imperfectas la potencia no está medida; y *(iii)* la calibración exacta de la cola a $10^{-6}$ queda sin verificar directamente (B6 se corrió a $m = 3\,600$, cola $\sim 10^{-5}$).
3. **Control negativo señuelo (`B6`):** En 20 corpus señuelo `UR` vs. `AS` (`3 600` pares/corpus, $L = 2\times 10^5$), 3 corpus tuvieron falsos positivos (`[0,0,0,0,1,2,0,…,1,…]`), dando FWER empírica = FDR bajo nulo global = `3/20 = 0.150` (IC 95 % `[0.03, 0.38]`, $P(X \ge 3 \mid 0.05) = 0.075$). La regla congelada dispara `DESCALIBRADO`, aunque la evidencia de descalibración es débil y corresponde a la escala de $10^{-5}$ (los 4 pares FP no se extrajeron en la corrida original; ver §3.2).
4. **Exploratorio (seleccionado del top global, sin familia intra-archivo predefinida ni BH intra-archivo):** Cuando se relaja el umbral al orden intra-archivo post-hoc ($p \le 10^{-3}$), la potencia sembrada sube a **`67.0 %` en $L = 15$**, **`90.9 %` en $L = 20$** y **`98.0 %` en $L = 30$**. En el top 10 de Cohorte A, **6 de 10** pares pertenecen al mismo archivo/lote (consistente con `22_formularios`), y emergen candidatos consistentes con plantillas intra-archivo de valores distintos:
   - **`KH0283/UR053A ~ KH0285/UR053C`** (lote `ATE 3517`): `43` colgantes, **`88.4 %` color exacto**, **`0.0 %` valor exacto**, $\rho = +0.613$ ($p_{\text{estrat}} = 0.001$), $p_{\text{par}} = 5.0\times 10^{-6}$, $q_{\text{BH}} = 0.115$.
   - **`KH0505/UR268 ~ KH0514/UR275`** (Incahuasi, Cohorte B): `26` grupos alineados ($p_B = 1.96\times 10^{-4}$, $q_{\text{BH}} = 1.0$), partición cromática conservada (`NMI = 0.271`, $p_{\text{NMI}} = 0.0005$), **`0.0 %` valor exacto**, `n_anudados = 93`, $\rho = +0.839$ ($p_{\text{estrat}} = 0.002$, $p_{\text{cv}} = 0.001$). *(Como contraejemplo del mismo archivo, `UR268 ~ UR273B` da $p_{\text{NMI}} = 0.40$ y $\rho = +0.38$ n.s.)*
   - *(Excluidos como evidencia de plantilla en P07: `HP025~HP026` tiene $p_{\text{par}} = 4.3\times 10^{-3} > 10^{-3}$ y `n_anudados < 8` [`INDETERMINADO_VALORES`]; `UR053C~UR053D` tiene $p_{\text{par}} = 2.5\times 10^{-3} > 10^{-3}$; `UR118~UR119` da $p_{\text{NMI}} = 0.021 \ge 0.01$ y $\rho = +0.09$.)*
   - Estos resultados exploratorios motivan un eventual **`P07b` preregistrado** con archivos/lotes definidos a priori, enumeración completa de pares intra-archivo y BH dentro de cada archivo.

---

## 1. Resultados detallados de Cohorte A y Cohorte B

### 1.1 Cohorte A (alineamiento cromático intra-registrador, $m_A = 46\,023$)

- Quipus elegibles: `513` (`UR`: 238, `AS`: 182, `HP`: 45, `QU`: 20, `MM`: 14, `JC`: 13, `KH`: 1).
- Pares que cumplen el filtro mínimo de tramo ($\ge 10$ alineados, $\ge 3$ colores y $H \ge 1.0$ bit en ambos): `470`.
- Pares `NO_EVALUABLE_N2` ($1/D > 0.05/m_A$ en modo de grupos $g \ge 8$): `266` (excluidos conforme a `B3`).
- Etapa 1 (`B1 = 2 000`): `46` candidatos; Etapa 2 (Besag–Clifford hasta $L = 2\times 10^6, h = 10$): `11` candidatos.
- **Significativos tras BH / BY:** **`0`** (mínimo $q_{\text{BH}} = 0.069$).

*(Nota sobre cotas por poda, A5: en la Etapa 2 se evaluó primero el nulo con mayor $p_{B1}$ y se podó $L_{\text{eff}} = \lceil 10 / p_{\text{floor}} \rceil + 2$ en los demás nulos; esto preserva el valor exacto de $p_{\text{par}} = \max(p_{N1}, p_{N2}, p_{N3})$, pero los $p$ individuales menores que $p_{\text{par}}$ son cotas superiores `≤`, marcadas explícitamente en la tabla.)*

**Top 10 pares de Cohorte A (todos `NO_SIGNIFICATIVO_BH` en búsqueda global):**

| Par (`KH` / `KFG`) | Reg. | Contexto / Inventario | `n_aln` | Color exacto | $p_{N1}$ | $p_{N2}$ | $p_{\text{par}}$ | $q_{\text{BH}}$ | Esp. recíp. | Valor exacto | $\rho_{\text{val}}$ ($p_{\text{estrat}}$) | Lectura diagnóstica |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---:|---:|---|
| `KH0237/UR001` ~ `KH0301/UR064` | UR | Leymebamba vs. Huaquerones | 34 | 67.6 % | `≤5.0e-7` | `1.5e-6` | `1.5e-6` | 0.069 | Sí | 0.0 % | −0.18 (0.38) | No significativo (`q=0.069`); sin relación numérica |
| **`KH0283/UR053A` ~ `KH0285/UR053C`** | UR | **ATE 3517 (mismo lote)** | 43 | **88.4 %** | `≤5.0e-7` | `5.0e-6` | `5.0e-6` | 0.115 | Sí | **0.0 %** | **+0.61 (0.001)** | Candidato exploratorio intra-archivo |
| `KH0040/UR1033F` ~ `AS033` | AS | Mismo `as_id` (`AS033`) | 18 | 100.0 % | `≤5.0e-7` | `≤1.4e-5` | `3.1e-5` | 0.482 | Sí | 100.0 % | +1.00 (0.001) | Posible duplicado en Corpus Maestro |
| `KH0300/UR063` ~ `KH0301/UR064` | UR | Puruchuco / Huaquerones | 27 | 74.1 % | `≤1.3e-4` | `1.3e-3` | `1.3e-3` | 1.000 | No | 25.0 % | +0.74 (0.049) | Hermanos de archivo (sin esp. recíproca) |
| `KH0138/UR1124` ~ `KH0139` | AS | Mismo inv. `VA24371` (`AS124`) | 27 | 96.3 % | `1.4e-3` | `≤2.9e-4` | `1.4e-3` | 1.000 | Sí | 60.0 % | +0.63 (0.012) | Posible duplicado de catálogo (60 % valor exacto) |
| `KH0301/UR064` ~ `KH0304/UR067` | UR | Huaquerones (Puruchuco) | 13 | 76.9 % | `≤3.3e-4` | `≤1.3e-3` | `1.6e-3` | 1.000 | Sí | `n<8` | — | `INDETERMINADO_VALORES` |
| `KH0275/UR045` ~ `KH0316/UR079` | UR | Unknown vs. Huaquerones | 12 | 100.0 % | `1.7e-3` | `≤5.0e-4` | `1.7e-3` | 1.000 | No | 12.5 % | −0.01 (0.51) | No significativo, sin esp. recíproca |
| `KH0285/UR053C` ~ `KH0286/UR053D` | UR | ATE 3517 (mismo lote) | 41 | 92.7 % | `≤2.5e-4` | `≤1.3e-3` | `2.5e-3` | 1.000 | Sí | 2.4 % | +0.51 (0.001) | Mismo lote (`p_par > 1e-3`) |
| `KH0557/HP025` ~ `KH0558/HP026` | HP | Pachacamac (`MSP 1420/1422`) | 17 | 94.1 % | `≤4.3e-4` | `4.3e-3` | `4.3e-3` | 1.000 | Sí | `n<8` | — | `INDETERMINADO_VALORES` (`p_par > 1e-3`) |
| `KH0427/UR189` ~ `KH0455/UR217` | UR | Unknown vs. Ocucaje | 14 | 78.6 % | `5.4e-3` | `≤1.1e-3` | `5.4e-3` | 1.000 | No | 0.0 % | −0.38 (0.80) | No significativo |

### 1.2 Controles positivos en Cohorte A y Cohorte B

| Control positivo | Cohorte A (`p_par`, `q_BH`) | Cohorte B (`p_B`, `q_BH`, `p_NMI`) | Diagnóstico |
|---|---|---|---|
| `UR118 ~ UR119` (Paracas, plantilla paralela) | `pass_filter = 0` (`score = 34.1`, `n_aln = 23`, `< 3` colores) | `score = 49.2`, `38` grupos, `p_B1 ≤ 2.06e-5`, $p_B = 2.06\times 10^{-4}$, $q_{\text{BH}} = 1.0$, $p_{\text{NMI}} = 0.021$ | **No recuperado en BH global** (dispara `SIN_POTENCIA`) |
| `UR064 ~ UR068` (copia de valor, 60 % color) | `n_aln = 50`, `p_N1 = 5.0e-4`, `p_N2 = 6.0e-3`, $q_{\text{BH}} = 1.0$ | — | Copia cromática imperfecta (60 %) no recuperada en BH global |
| `UR066 ~ UR067` (copia de valor, 52 % color) | `n_aln = 10`, $p_{\text{par}} = 0.0225$, $q_{\text{BH}} = 1.0$ | — | Tramo demasiado corto para BH global |
| `UR053B ~ UR053C` (copia de valor) | `pass_filter = 0` (`n_aln = 2`) | — | En `UR053B`, `AB` es subsidiaria, no colgante (`22_formularios`) |
| `UR006 ~ UR009` (copia de valor) | `pass_filter = 0` (`n_aln = 6`) | — | Tramo corto en colgantes |

### 1.3 Cohorte B (estructura de grupos en todo el corpus, $m_B = 67\,161$)

- Quipus elegibles: `367`; filtro mínimo ($\ge 5$ grupos, $\ge 2$ tamaños): `5 540`; `B1 = 2 000`: `854`; Besag–Clifford: `127`.
- **Significativos tras BH / BY:** **`0`** (mínimo $q_{\text{BH}} = 0.101$).
- Los 3 primeros pares por $p_B$ alinean el quipu gigante `AS069` (Lluta Valley) contra `UR118`, `UR119` y `UR149` sin conservación cromática (`NMI = 0.03–0.06`, $p_{\text{NMI}} = 0.08\text{–}0.95$).
- Destaca en el top 10 exploratorio el par de Incahuasi `KH0505/UR268 ~ KH0514/UR275` (`26` grupos, `p_B1 ≤ 1.5e-5`, $p_B = 1.96\times 10^{-4}$, `NMI = 0.271`, $p_{\text{NMI}} = 0.0005$, `0.0 %` valor exacto, `n_anudados = 93`, $\rho = +0.839$, $p_{\text{estrat}} = 0.002$, $p_{\text{cv}} = 0.001$), mientras otro par del mismo archivo (`UR268 ~ UR273B`) resulta negativo ($p_{\text{NMI}} = 0.40$, $\rho = +0.38$ n.s.).

---

## 2. Controles obligatorios: Señuelos (B6) y Potencia Sembrada (B7)

### 2.1 Control negativo no tautológico (B6: 20 corpus señuelo `UR` vs. `AS`)

- **Diseño ejecutado:** 20 corpus señuelo de `60 UR × 60 AS` (`~3 600` pares/corpus, excluyendo pares conocidos), con reetiquetado por bandas de rango de tamaño 4 (`bij[c_as] = ur_pool[rank % len(ur_pool)]`) y Besag–Clifford hasta $L = 2\times 10^5$ ($p_{\min} = 5\times 10^{-6}$ frente a umbral BH rango 1 $= 1.4\times 10^{-5}$).
- **Resultado:** FP por corpus = `[0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]` → **FWER empírica = FDR bajo nulo global = `3/20 = 0.150`** (IC 95 % `[0.03, 0.38]`; binomial $P(X \ge 3 \mid 0.05) = 0.075$).
- **Interpretación estricta:** La regla congelada (`> 0.05`) dispara `DESCALIBRADO`, pero la evidencia es estadísticamente débil ($p = 0.075$) y evalúa la cola a $\sim 10^{-5}$ (`m = 3 600`), no a la cola real de `1.09e-6` (`m = 46 023`).

### 2.2 Benchmark de potencia sembrada (B7: longitudes $L \in \{10, 15, 20, 30\}$)

Pool de quipus típicos `UR`/`AS` (`35 <= n <= 200` colgantes, $\ge 4$ colores; **`172` quipus**; en el pool sin tope de largo, $L = 10$ dio igualmente `0/99 = 0.0 %`):

| Longitud sembrada $L$ | Pasa filtro tramo | Potencia **corpus BH** (`1.09e-6`, exacto `950k`, `h_stop=1`) | Potencia **corpus BH** (Gumbel `N2`, 500 réplicas, no validado en señuelos) | Potencia **nivel archivo** (umbral post-hoc `p <= 1e-3`) |
|---:|---:|---:|---:|---:|
| **10** | 92 / 100 | **0.0 %** (`0/100`) | — | **28.0 %** (`28/100`) |
| **15** | 97 / 100 | **2.0 %** (`2/100`) | — | **67.0 %** (`67/100`) |
| **20** | 99 / 99 | **55.6 %** (`5/9`, IC 95 % `[0.21, 0.86]`) | **59.6 %** (`59/99`) | **90.9 %** (`90/99`) |
| **30** | 99 / 99 | **80.0 %** (`8/10`, IC 95 % `[0.44, 0.97]`) | **79.8 %** (`79/99`) | **98.0 %** (`97/99`) |

---

## 3. Desviaciones declaradas y subproductos de catálogo

### 3.1 Desviaciones declaradas respecto a `P07 v1.1` (revisión exhaustiva tras red-team Claude Opus)

1. **Consolidación por etapas y trazabilidad (`A1`):** Debido al tiempo de cómputo, Cohorte A, Cohorte B + B6, B7 (`L = 10, 15`) y B7 (`L = 20, 30`) se ejecutaron en corridas separadas con la misma semilla `20261202` y sus trazas literales quedaron archivadas en `analisis/40_copias_plantilla/trazas/` (`01_` a `04_*.log`); `02_completar_P07_potencia_y_resumen.py` lee los CSV generados y consolida las cifras de `L = 10, 15` y B6 a partir de esas trazas.
2. **Aceleración `float32` + `fastmath` en Besag–Clifford (`A4`):** Verificado directamente contra `float64` sobre la permutación identidad de los 11 candidatos de Cohorte A: $\max |\Delta| = 7.80 \times 10^{-6} < 10^{-4}$ en todos los casos (`verificacion_float32_A4` en `resultados_P07.json`).
3. **Poda de unión-intersección (`A5`):** Exacta para $p_{\text{par}}$, pero convierte los $p$ individuales no limitantes en cotas superiores (`≤` en tablas).
4. **Aproximaciones en el benchmark de potencia B7 (`A2`, `A3`):**
   - Pool restringido a `35 <= n <= 200` (`172` quipus `UR`/`AS`) para evitar ensayos bloqueantes con `AS069` ($n = 1\,650$).
   - Prueba exacta de `L = 10, 15` (`n = 100`) y `L = 20, 30` (`n = 9` y `n = 10`) realizada con `h_stop = 1`, `L = 950 000` (ligeramente distinta en el borde respecto a `h = 10`, `L = 2\times 10^6`, sin pasar por `B0`/`B1` ni `NO_EVALUABLE_N2`).
   - El respaldo Gumbel de `02` usó `500` réplicas de `N2` (no `2 000`) y piso $\beta \ge 1/\ln 2$, y no se validó su tasa de falsos positivos en señuelos (`gumbel_p_lt_001_en_senuelo` no se volcó al JSON final).
   - El umbral de archivo `p <= 1e-3` es un diagnóstico post-hoc fuera del preregistro.
5. **Escala y detalles de implementación en B6 (`A6`):** B6 corrió `3 600` pares/corpus con `L = 200 000` (cola $\sim 10^{-5}$, no `1.09e-6`), usó bandas de rango de tamaño 4 (que permiten ~25 % de auto-asignación en colores frecuentes y dejan de ser biyección estricta si `AS` tiene más códigos de color que `UR`), y no volcó la lista de los 4 pares FP (por lo que no puede descartarse que alguno sea un duplicado de catálogo `UR`/`AS` sin `as_id`).
6. **Precedencia de veredicto:** Se aplicó el orden exacto congelado en `P07 v1.1 §4` (`SIN_POTENCIA` precede a `DESCALIBRADO`, declarando ambas banderas).

### 3.2 Subproducto de higiene del Corpus Maestro

Dos pares detectados puramente por color en el top 5 de Cohorte A son **posibles duplicados de catálogo** dentro de `maestro_quipus.csv` (comparten `as_id` o número de inventario):
- `KH0040 (UR1033F / AS033F)` ~ `AS033`: `18` cuerdas alineadas, `100 %` color exacto, `100 %` valor exacto, $\rho = 1.00$.
- `KH0138 (UR1124 / AS124, VA24371)` ~ `KH0139 (AS124, VA24371)`: `27` cuerdas alineadas, `96.3 %` color exacto, `60.0 %` valor exacto, $\rho = 0.63$.
