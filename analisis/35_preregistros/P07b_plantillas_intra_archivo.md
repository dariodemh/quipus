# Preregistro P07b — Búsqueda y evaluación confirmatoria de plantillas administrativas intra-archivo (mismo formato cromático/estructural, valores actualizados o distintos) (v1.1 post-equipo-rojo)

- **ID:** `P07b`
- **Versión:** `v1.1` (post-equipo-rojo; incorpora los bloqueantes `B1`–`B14` y las recomendaciones `R1`–`R10` de la auditoría adversarial previa al hash; lista para sellado SHA-256). Versión anterior: `v1.0` pre-equipo-rojo (no sellada).
- **Fecha de redacción:** 2026-12-02
- **Antecesores:** `P07` (`v1.1`, SHA-256 `ac13f52d8806e85bcc710839004f5c02a4601b8a5517d1b2eb36de8e9b9fa9a0`, veredicto `SIN_POTENCIA` + bandera `DESCALIBRADO`; ver `analisis/40_copias_plantilla/informe.md`) y `analisis/22_formularios/` (reglas de archivo de `archivos.py`, 27 oct 2026, anteriores a `P07`).
- **Semilla fija:** `20261203` (distinta de la de `P07`). **Generador (B11):** RNG basado en contador (splitmix64) con clave `(semilla_tarea, nulo, réplica)`, de modo que cada réplica es reproducible con independencia del hilo de Numba (`prange`) y del orden de iteración. No se usa `np.random` dentro de kernels paralelos.
  - Semilla por par: `sha256("20261203|" + tarea + "|" + min(kh_A,kh_B) + "|" + max(kh_A,kh_B))[:8]` como entero sin signo de 32 bits; el identificador es siempre `kh_id`.
  - Semilla de tareas que no son por par: `sha256("20261203|" + tarea + "|" + etiqueta)[:8]`, con `etiqueta` = índice de corpus, de simulación o de permutación (p. ej. `F1a|perm|0`).
  - `tarea` ∈ {`F1z|N1`, `F1z|N3`, `F2A|std`, `F2B|std`, `F2A`, `F2B`, `NMI`, `VAL`, `F1a|perm`, `F1b|perm`, `F1|boot`, `B6b-D`, `B6b|bank`, `B6b`, `B7b`}.
- **Entorno congelado:** Python `3.13.14`, numpy `2.3.5`, pandas `2.3.3`, numba `0.68.0` (idéntico a `P07`). Se permite `float32` + `fastmath`, y puntajes cuantizados a 1/8 de bit en `int16` (R10), solo si se repite la verificación `A4` de `P07` ($\max|\Delta| < 10^{-4}$ frente a `float64`, y decisiones idénticas en `int16`) sobre los candidatos de la Etapa 2.
- **Directorio de ejecución:** `analisis/42_plantillas_intra_archivo/` (scripts `00_` a `05_`, §9).
- **Objetivo:** Determinar, con una familia de archivos definida *a priori* a partir de metadatos y sin reutilizar evidencia de `P07`, si **dentro de un mismo archivo** (lote de inventario o procedencia arqueológica concreta) existen quipus que comparten un **formato cromático y/o estructural específico** con **valores numéricos distintos** (plantilla reutilizada, posiblemente un censo o cuenta actualizada), tanto **en agregado** (Familia 1) como **par a par** (Familia 2).

### Cambios `v1.0 → v1.1`

| Ref. | Cambio | Dónde |
|---|---|---|
| B1 | Nueva regla `[E5]`: inventario ordinal de colección; R2 no se aplica a 6 museos (Temple Radicati, Puruchuco, Larco, Núñez del Prado, Museo de Ica, col. Dauelsberg) | §1.2, A.1.3 |
| R2 | Museo canónico: sinónimos y erratas evidentes (Berlín, MNAAHP, Incahuasi, Quai Branly/Musée de l'Homme, BCRP, etc.) para R2 y D4 | §1.2, A.1.2 |
| B2 | D1–D4 solo entre fuentes distintas; autoprueba con `assert`; deduplicación también inter-archivo | §1.4, A.4 |
| B3 | R3.6 multi-locus, R3.7 macro-región, R3.8 coleccionista, R3.9 sede del museo; clave = conjunto de componentes; errata `Pachacmac` | §1.3, A.2 |
| B4 | Unidades de archivo (conjuntos de miembros únicos) para F1a | §1.4, §4.1, A.4b |
| B5 | Ablación completa referencia → E0 v1.0 → v1.1; lista literal completa de lotes | §1.5, A.0, A.1.5 |
| B6 | `p_forzado_1`: vistos, controles y copias conocidas reciben $p := 1$ en Simes y BH, y siguen en $m$ | §3, §5.2 |
| B7 | Estratos de F1a: `reg × tercil × region × patrón de elegibilidad`; restricción de lectura | §4.1 |
| B8 | Filtro de Tarone N2: `NO_RECHAZABLE_N2` fuera de $m$ y de los pesos; α de `RESOLUCION_LIMITADA_N2` fijado | §1.5, §2.1, A.6 |
| B9 | F1b: permutación dentro de quipu × tramo × posición × clase de dígitos; filtros de valores reaplicados por réplica; τ estratificado por cohorte; $z$ sin filtro de tramo | §4 |
| B10 | Siembras de `B7b-F1` locales al par (aproximación declarada) | §6.3 |
| B11 | RNG por contador y lista de tareas ampliada | Cabecera |
| B12 | Arquitectura de cálculo: 500 réplicas de estandarización, 400 réplicas compartidas en F1, banco único de señuelos, Besag–Clifford orientado a la decisión, celdas decisivas en `B7b`, escalera congelada | §2, §5.3, §6, §9.1 |
| B13 | Codificación ciega humana sustituida por criterios computacionales congelados | §8.2 |
| B14 | $\mathbb E_{\text{estrat}}[\rho]$ una sola vez; bootstrap sobre unidades fusionadas | §4 |
| R1 | Regla automática de $w_{\text{LOTE}}$ (fracción de alfa en LOTE ∈ [0.15, 0.50]) | §5.1 |
| R3 | Recorte de $z$ a $[-5, 10]$ en F1a | §4.1 |
| R4 | Fracción de $m^{\text{PROC}}$ de Pachacamac (59.3 %) e Incahuasi (20.4 %); robustez «sin Pachacamac» | §4.4, A.5 |
| R5 | Segundo tipo de señuelo A2 (condicionado al diagnóstico) | §6.2 |
| R6 | `UR064~UR068` declarado control fuera de dominio | §6.3 |
| R7 | Alarma `[E3]` a > 8 miembros con museo e inventarios | §1.2, A.1.4 |
| R8 | `B6b-D` se reejecuta entero (B6 de `P07` tardó ≈87 s) | §6.1 |
| R9 | Lista de las 4 diferencias `[E1]` | A.1.1 |
| R10 | Puntaje entero `int16` permitido con verificación `A4` | Cabecera |

---

## 0. Principios, exposición previa e insumos congelados

### 0.1 Declaración de exposición previa (anti-HARKing)

Esta sección enumera con honestidad lo que el equipo ya vio antes de redactar `P07b`:

1. **La hipótesis está motivada por `P07`.** El informe de `P07` (§0.4) observó que 6 de los 10 primeros pares de Cohorte A pertenecían al mismo archivo/lote, y propuso `P07b`. Por tanto, **la hipótesis agregada de F1a no es ciega a `P07`**: es una hipótesis generada por datos que ahora se somete a prueba con datos *no usados para generarla*. La protección consiste en excluir los pares vistos (§3) y usar estadísticos, variantes de puntuación y semillas nuevas.
2. **Pares individuales vistos.** Se vieron los top-10 de Cohorte A (tabla §1.1 de `40_copias_plantilla/informe.md`), los 3 primeros de Cohorte B (`AS069` contra `UR118`, `UR119`, `UR149`), el par de Incahuasi `UR268~UR275` y su contraejemplo `UR268~UR273B`, los controles positivos y los posibles duplicados de catálogo (`KH0040~AS033`, `KH0138~KH0139`).
3. **Exposición potencial no certificable.** Los archivos `cohorte_A_resultados.csv` y `cohorte_B_resultados.csv` de `P07` contienen estadísticos de muchos más pares de los que se leyeron. No puede certificarse ceguera completa sobre ellos. Mitigación: (i) etiqueta ampliada `EXPUESTO_P07` (§3.2) con análisis de sensibilidad obligatorio; (ii) compromiso de **no abrir** filas de esos CSV fuera de lo que lea mecánicamente `00_definir_archivos.py` hasta el sellado.
4. **Archivos motivadores.** El lote `UR053` (`ATE 3517`) y la procedencia Incahuasi motivaron tanto `22_formularios` como `P07b`. Se exige un análisis de robustez «dejando fuera los archivos motivadores» (§4.4).
5. **Ajuste declarado conociendo los controles.** El umbral de conservación de partición cromática en Cohorte B pasa de $p_{\text{NMI}} < 0.01$ (`P07`) a $p_{\text{NMI}} < 0.05$ sabiendo que `UR118~UR119` dio $p_{\text{NMI}} = 0.021$. Se declara como cambio informado por un control; se reporta además la sensibilidad con $0.01$ (§5.3).
6. **Datos de referencia ya medidos sobre metadatos** (sin alinear nada): con las reglas de `archivos.py` sobre `maestro_quipus.csv` se obtuvieron ≈101 lotes, ≈39 procedencias concretas y los denominadores aproximados de §1.5.
7. **Cambios informados por metadatos de E0, sin resultados de alineamiento (v1.1).** El equipo rojo revisó la salida de `E0` de `v1.0` (listas de lotes, procedencias, duplicados y denominadores). Las reglas `[E5]`, R3.6–R3.9, el museo canónico, la protección B2 de D1–D4, las unidades de archivo y el filtro de Tarone se fijaron **después de ver esos metadatos** y **antes** de ejecutar cualquier alineamiento de `P07b`. Todas son reglas generales que se aplican igual a todo el corpus; ninguna se eligió por un umbral ajustado a un caso (p. ej., no se usa un tope de tamaño de lote). El único conocimiento de resultados de alineamiento es el de `P07` declarado en 1–5.

### 0.2 Insumos congelados

| Archivo | SHA-256 | Uso |
|---|---|---|
| `analisis/36_corpus_maestro/maestro_quipus.csv` | `39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0` (idéntico a `P07`) | metadatos, archivos, registrador |
| `analisis/36_corpus_maestro/maestro_cuerdas.csv` | `52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f` (idéntico a `P07`) | secuencias de color, grupos, valores; en `E0` solo para $D_{\text{quipu}}$ (B8) |
| `analisis/04_concordancias/resultados/pares_significativos.csv` | `c293329951ba15861a9f53e72ddc578fe0ff04133fae0223905dee42f57fed6d` | copias de valor conocidas |
| `analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json` | `0a711570bea3f05f0da36a5754a1169921e1da286122b3f5e9bf25c84b56a407` | copias de valor conocidas |
| `analisis/14_copias/pares_resumen.csv` | `25c6ccafd3339a72f69c726940e20f786d64a598729445e004a5c7db5d0459e8` | copias de valor conocidas (`A`, `B`, `tipo`) |
| `analisis/22_formularios/archivos.py` | `cf6a6664111de8180d0b8a2789a423f4a06ad0b4abbc1e61e296af62e66f725a` | reglas de archivo de referencia |
| `analisis/22_formularios/formularios.csv` | `73fcde2f63e8c74bac0e26c4c0e322071bdde2b90e44060d348cda9398cfb6e0` | contraste en la inspección (§8) |
| `analisis/40_copias_plantilla/cohorte_A_resultados.csv` | `132d6ab7b59beff3bc7a67796817549954b2133c92ff2ec1cef6d81d20a6debb` | solo para construir `VISTO_EN_P07` y `EXPUESTO_P07` |
| `analisis/40_copias_plantilla/cohorte_B_resultados.csv` | `f29732ab12237d5d55d9f236e480fe33b4f18a11de692a42d5c7f6d517a8fc9d` | ídem |
| `analisis/35_preregistros/P07_copias_plantilla.md` | `ac13f52d8806e85bcc710839004f5c02a4601b8a5517d1b2eb36de8e9b9fa9a0` | definiciones heredadas |
| `data/external/open-khipu-repository/data/khipu.db` | `607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db` | solo comparación `[E1]` (`MUSEUM_NUM`) |

**Salidas congeladas de `E0`** (generadas por `00_definir_archivos.py`, SHA-256 `819acb370d10d17829c5b7f1f4cc419c75c1274e482c8708270e7161b27f0c57`; dos ejecuciones dieron hashes idénticos):

| Archivo | SHA-256 |
|---|---|
| `archivos_P07b.csv` | `dff878347a06df755ca028d9feb4576519d8767f2352424b542170275345edc6` |
| `pares_P07b.csv` | `29d4c10581eb93ccdf6056ff829d60fa4be71213446a3eecb824ba74fc57792d` |
| `duplicados_excluidos_P07b.csv` | `ded5ea2815a09de9b3ea994ede771cc1370e01bb9c6b3f78443c26d9d75ac8e4` |
| `pares_no_rechazables_N2_P07b.csv` | `5fc6a03af94b5157319d31e0abfe2854b2ff09d889fa8547680fc331818daf35` |
| `denominadores_P07b.json` | `72ab5ecf515f57143064b80f6c788be6ca8f3797f302c5106c879710d7232b0f` |

Si un SHA-256 no coincide al iniciar cualquier script, este aborta sin escribir salidas (`PROTOCOLO_INVALIDO` si ocurre tras el sellado). Los scripts `01_`–`05_` verifican además los hashes de las salidas de `E0`.

### 0.3 Etapas ciegas y orden obligatorio

| Etapa | Script | Lee | Produce | Condición para avanzar |
|---|---|---|---|---|
| **E0 — Metadatos** | `00_definir_archivos.py` | `maestro_quipus.csv`, `maestro_cuerdas.csv` (solo colores y grupos para $D_{\text{quipu}}$), listas de copias, `khipu.db` (`MUSEUM_NUM`) y CSV de `P07` (solo identificadores y rangos) | `archivos_P07b.csv`, `pares_P07b.csv`, `duplicados_excluidos_P07b.csv`, `pares_no_rechazables_N2_P07b.csv`, `denominadores_P07b.json`, Anexo A | Hecho: valores transcritos en §0.2, §1.5, §5.2 y Anexo A. **Siguiente paso:** calcular el SHA-256 de este documento y añadirlo a `MANIFEST_SHA256.csv` |
| **E1 — Calibración y potencia** | `01_B6b_diagnostico_y_senuelos.py`, `02_B7b_potencia.py` | señuelos UR-vs-AS, siembras sintéticas | `B6b.json`, `B6b_falsos_positivos.csv`, `B7b.json` | SHA-256 de salidas añadido al MANIFEST **antes** de E2 |
| **E2 — Datos reales** | `03_ejecutar_F1.py`, `04_ejecutar_F2.py` | pares intra/inter-archivo reales | `F1.json`, `F2_pares.csv` | — |
| **E3 — Clasificación e inspección** | `05_clasificar_e_inspeccionar.py` | sobrevivientes | `clasificacion_P07b.csv`, `fichas/` | — |

Los scripts de E2 verifican al arrancar que `B6b.json` y `B7b.json` están en el MANIFEST; si no lo están, abortan. El calendario real (fechas y commits) de cada etapa se registra en `trazas/`.

---

## 1. Definición *a priori* de archivos y pares

Todas las reglas se aplican sobre `maestro_quipus.csv` (689 quipus) y parten de las tres reglas de `analisis/22_formularios/archivos.py` (líneas 23–48), con los endurecimientos explícitos señalados como **[E]**.

### 1.1 Regla R1 — `conjunto` (prefijo de `kfg_id`)

- Para cada quipu con `kfg_id` no vacío: `base = re.match(r'^[A-Z]+\d+', kfg_id).group(0)` (misma expresión que `archivos.py`, línea 24).
- Conjunto `conjunto:<base>` = quipus con la misma `base`. Se conserva si tiene $\ge 2$ miembros. Resultado: **23** conjuntos.

### 1.2 Regla R2 — `museo_consecutivo` (inventario consecutivo en el mismo museo)

- Normalización de inventario (idéntica a `invn` de `archivos.py`, línea 31): `m = re.match(r'^\s*([A-Za-z.# ]*?)\s*(\d+)', str(n_inventario))` → `(prefijo.upper().strip(), int(número))`.
- **[E1] Desviación de fuente declarada:** `archivos.py` tomaba `MUSEUM_NUM` de `khipu.db` (OKR); `P07b` usa `n_inventario` de `maestro_quipus.csv`. Sobre 599 quipus emparejados hay **4** diferencias, todas de formato (comillas, cadena vacía o el texto `None`), listadas en A.1.1; ninguna cambia un lote.
- **[E2] Números compuestos:** si `n_inventario` contiene un número compuesto (`re.search(r'\d+\s*[./-]\s*\d+', s)`, p. ej. `41.2/6873`), la comparación se hace sobre la tupla numérica completa: «consecutivo» significa todos los componentes iguales salvo el último, que difiere en $\le 1$.
- **Museo canónico (R2 rec.):** el museo se normaliza (sin acentos, `casefold`, solo alfanuméricos) y se mapea con una tabla congelada de sinónimos y erratas evidentes (A.1.2): p. ej. `Museum für Völkerkunde, Berlin`, `Ethnologisches Museum, Berlin, Germany` y `Ethnologisches Museum` → `ethnologisches museum berlin`; las 10 variantes del MNAAHP (incluido `Museo Nac., Pueblo Libre`) → `mnaahp pueblo libre`; `Musee de l Homme` y `Musee Quai Branly` → `musee du quai branly` (misma colección y misma numeración `64.19.1.x`). Los casos ambiguos no se fusionan y se declaran (A.1.2).
- Dos quipus están enlazados si el museo canónico es igual, el prefijo es igual y el número es consecutivo ($|\Delta| \le 1$, incluido $0$). Lote = componente conexa (unión-búsqueda) con $\ge 2$ miembros.
- **[E5] Inventario ordinal de colección (B1):** un inventario es **ordinal** si no tiene prefijo (`#` y `No.` son marcas de número y no cuentan como prefijo), tiene un solo componente numérico y su valor es $\le \max(50, 2 n_M)$, con $n_M$ = número de quipus del museo $M$ con inventario parseable. Si $\ge 50\,\%$ de los inventarios parseables de $M$ son ordinales, **R2 no se aplica a $M$**: sus enlaces consecutivos no crean lotes. Sus pares pasan a `PROC` si comparten procedencia concreta y, si no, a inter-archivo. **Museos que activan `[E5]`:** `museo temple radicati` (24/25 ordinales), `puruchuco museum` (19/21), `o nunez del prado cuzco` (11/11), `museo de ica ica peru` (6/6), `museo larco` (5/5) y `owner percy dauelsberg arica chile` (2/2). Se disuelven 10 lotes R2 (entre ellos el de 24 quipus de Temple Radicati); cambian de nivel 144 pares de A (111 → inter, 33 → `PROC`) y 73 de B (48 → inter, 25 → `PROC`) (A.1.3).
- **[E3] Alarma de tamaño (R7):** todo lote R2 con $> 8$ miembros se lista en el Anexo A con museo e inventarios completos. No se parte ni se descarta. Tras `[E5]` hay 2 alarmas: `Sitio arqueológico Huacones-Vilcahuasi` (11 quipus, inventarios 782–792, sin `ur_id`; coincide exactamente con la procedencia `Huacones-Vilcahuasi, Cañete`) y University of Pennsylvania (10 quipus, `SA4029`–`SA4036`).
- Resultado: **88** lotes R2; `ARCH_LOTE` = **111** archivos.

### 1.3 Regla R3 — `procedencia` concreta

- **Normalización (B3):** sin acentos, `casefold`, erratas evidentes congeladas (`pachacmac` → `pachacamac`) y etiqueta `fundort:` eliminada. La etiqueta se parte por comas; se eliminan los componentes sin topónimo según R3.7; la **clave** es el conjunto ordenado de los componentes restantes. Así `Armatambo, Huaca San Pedro` = `Huaca San Pedro, Armatambo`, `Costa Central, Huacho` = `Huacho` y `Peru, Fundort: Pachacmac` = `Pachacamac`.
- **Exclusiones** (no definen archivo), en este orden:
  1. **R3.1** Igualdad exacta con `MALAS = {'unknown', 'peru', 'nan', '', 'desconocido', 'desconocida', 'perú', 'n/a', 'none'}`.
  2. **R3.5** Procedencias inciertas que contengan `?`.
  3. **R3.2** Proximidad: `(?i)\bnear\b|\bcerca de\b|\balrededores\b`.
  4. **R3.6 multi-locus:** la etiqueta contiene `between|entre|/|\bor\b|\bo\b`.
  5. **R3.8 coleccionista o colección:** contiene `gaffron|estate|collection|colección|sammlung`.
  6. **R3.3** Costa o región genérica: `(?i)^\s*(the\s+)?(peru(vian)?\s+)?((north|south|central|northern|southern|central)\s+)?(coast|costa|highlands?|sierra)(\s+of\s+peru|\s+peruana|\s+del\s+per[uú])?\s*$`.
  7. **R3.4** La etiqueta es solo un departamento del Perú o un país.
  8. **R3.7 macro-región:** tras quitar el vocabulario genérico congelado (`costa, coast, sur, south, norte, north, central, centro, región, region, valle, valley, sierra, highlands, peru, perú, southern, northern` y las palabras vacías), los 24 departamentos del Perú + Callao (`cusco` y `cuzco`) y los países (`peru, chile, bolivia, ecuador, argentina, colombia`), no queda ningún topónimo.
  9. **R3.9 sede del museo** (por quipu): todos los componentes de la clave coinciden con el distrito sede del museo depositario según la tabla congelada `MUSEO_SEDE` (`museo larco` y `mnaahp pueblo libre` → Pueblo Libre; `museo amano` → Miraflores; `museo de la nacion` → San Borja; BCRP → Cercado de Lima). Caso que la activa: `Pueblo Libre, Lima, Peru` (3 quipus del Museo Larco, que está en Pueblo Libre).
- Archivo `procedencia:<clave>` = quipus con la misma clave, conservado si tiene $\ge 2$ miembros. Resultado: **28** procedencias. Sustituye a la decisión «≥ 3 museos» de v1.0 (§1.3.4 antigua), que no figuraba en el texto. Lista literal en A.2.

### 1.4 Niveles de archivo, unidades y deduplicación de catálogo

- **`ARCH_LOTE`** = R1 ∪ R2 (111). **`ARCH_PROC`** = R3 (28). **`ARCH_ALL`** = 139 archivos.
- Un par $\{a,b\}$ es **intra-archivo** de nivel `LOTE` si comparten al menos un archivo de `ARCH_LOTE`; de nivel `PROC` si comparten alguno de `ARCH_PROC` y ninguno de `ARCH_LOTE`.
- **Unidades de archivo (B4):** los archivos con conjuntos de miembros idénticos se fusionan en una sola **unidad** con etiqueta compuesta (`A = B`). Resultado: 139 archivos → **125 unidades** (14 fusiones, p. ej. `conjunto:UR053 = museo_consecutivo:KH0283+…+KH0287`). Los archivos anidados (44 pares de unidades) se mantienen y se reportan (A.4b). F1a y su bootstrap usan unidades, no archivos.
- **Deduplicación (`DUPLICADO_DE_CATALOGO`, excluido del denominador y de F1),** aplicada a **todos** los pares elegibles, intra e inter-archivo (B2):
  - **Protección B2.** D1–D4 solo se aplican entre **fuentes distintas**. Un par **nunca** es duplicado por D1–D4 si: ambos `ur_id` son no vacíos y distintos y ninguno es espejo `UR1xxx`; o ambos `as_id` son no vacíos y distintos y ninguno deriva de un espejo (`as_id = "AS" + ur_id[3:]`); o ambos `kfg_id` tienen la misma base y distinto sufijo alfabético.
  1. **D1** mismo `as_id` no vacío;
  2. **D2** misma raíz AS (`^AS(\d+)`) con al menos uno sin sufijo alfabético (caso `KH0040`/`AS033F` ~ `AS033`);
  3. **D3** espejo UR↔AS: `^UR1(\d{3})` contra `as_id` con raíz `AS\1`;
  4. **D4** mismo museo canónico **y** mismo `n_inventario` normalizado completo **y** número de colgantes $\pm 2$;
  5. **D5** par listado como doble registro en `36_corpus_maestro` o en `14_copias` con `tipo` de duplicado (lista externa; no le afecta la protección).
- **Autoprueba obligatoria** (`assert` en `E0`; superada): `KH0040~AS033` (D2) y `KH0138~KH0139` (D1) quedan marcados; `UR053D~UR053E` y `UR117A~UR117B` (protección por `ur_id` distintos) y `AS063~AS063B` (protección por `as_id` distintos) no. Resultado: **8** pares únicos excluidos (1 D1, 6 D2, 1 D5), de los cuales 1 es intra-archivo y 7 inter-archivo (A.4). Los dos pares D4 de v1.0 (`UR053D~UR053E`, `UR117A~UR117B`) vuelven al denominador.

### 1.5 Elegibilidad por cohorte, filtro de Tarone y denominadores

- **Registrador (`reg`):** regla de `P07` §1 (`AS` si `as_id` no vacío o `ur_id` empieza por `UR1` con longitud $\ge 6$; si no, prefijo de `kfg_id`; se excluye `UNK`).
- **Cohorte A (color):** pares intra-archivo **del mismo `reg`**, ambos con $\ge 10$ colgantes de nivel 0 con color no nulo y $\ge 2$ colores distintos (513 quipus elegibles).
- **Cohorte B (estructura):** pares intra-archivo (cualquier `reg`), ambos con $\ge 5$ grupos no nulos y $\ge 2$ tamaños de grupo distintos (367 quipus elegibles).
- **Pares inter-archivo (solo para F1):** pares elegibles del mismo `reg` (A) o de cualquier `reg` (B) que **no** comparten ningún archivo de `ARCH_ALL` y no son duplicados.
- **Filtro de Tarone para N2 (B8).** Para cada par de Cohorte A, $D_{\text{quipu}} = \min(D_A D_B, 10^{12})$, donde $D_X$ es el número de permutaciones distintas de las secuencias de color de los grupos del quipu $X$ si tiene $g \ge 8$ grupos (como `P07` B3, grupos idénticos intercambiables) y $D_X = 10^{12}$ si $g \le 7$ (caída a bloques $L=5$). $1/D_{\text{quipu}}$ es la cota inferior del $p_{N2}$ exacto del par, y $p_A = \max(p_{N1}, p_{N2}, p_{N3}) \ge 1/D_{\text{quipu}}$. Un par con $1/D_{\text{quipu}} > 0.05\, w_{\text{nivel}}/m_{F2}$ no puede ser descubrimiento ni en el paso más liberal de Holm: se marca `NO_RECHAZABLE_N2`, sale de $m_A$ y de los pesos, y se lista en `pares_no_rechazables_N2_P07b.csv`. Como $m_{F2}$ y $w$ dependen del conjunto excluido, se itera hasta un punto fijo (convergió en 2 iteraciones). Resultado: **4** pares, todos `LOTE` (`UR1033C~UR1033D`, `AS092~AS093`, `AS202~AS203`, `UR257~UR260`).

| Denominador | Referencia v1.0 (≈) | E0 v1.0 | **Vinculante v1.1** |
|---|---:|---:|---:|
| $m_A^{\text{LOTE}}$ | 323 | 341 | **233** |
| $m_A^{\text{PROC}}$ | 2,002 | 1,638 | **1,658** |
| $m_A = m_A^{\text{LOTE}} + m_A^{\text{PROC}}$ | 2,325 | 1,979 | **1,891** |
| $m_B^{\text{LOTE}}$ | 216 | 172 | **117** |
| $m_B^{\text{PROC}}$ | 2,181 | 2,043 | **2,120** |
| $m_B$ | 2,397 | 2,215 | **2,237** |
| $m^{\text{LOTE}} = m_A^{\text{LOTE}} + m_B^{\text{LOTE}}$ | 539 | 513 | **350** |
| $m^{\text{PROC}}$ | 4,183 | 3,681 | **3,778** |
| $m_{F2} = m_A + m_B$ | 4,722 | 4,194 | **4,128** |
| Pares inter-archivo A / B (F1) | ≈43,700 / ≈64,760 | 44,033 / 64,944 | **44,121 / 64,923** |
| `NO_RECHAZABLE_N2` (fuera de $m$) | — | — | **4** |
| Duplicados de catálogo (pares únicos) | — | 2 | **8** |

**Desviaciones respecto de la referencia (B5).** Todas las desviaciones de más del 5 % se explican paso a paso en la ablación del Anexo A.0, que reproduce exactamente E0 v1.0 (comprobado con `assert`). Las causas principales: (i) `[E2]` deshace la fusión de inventarios compuestos (p. ej. los `41.x` del AMNH) y baja $m^{\text{LOTE}}$ (A: 468 → 343; B: 293 → 172); (ii) las exclusiones `[E4]` de v1.0 (sobre todo `Ica`, 48 quipus) bajan $m_A^{\text{PROC}}$ 2,027 → 1,638; (iii) el museo canónico (Berlín, Quai Branly/Musée de l'Homme y demás sinónimos de A.1.2) añade 38 pares a $m_A^{\text{LOTE}}$; (iv) `[E5]` disuelve los lotes ordinales (−144 en $m_A^{\text{LOTE}}$); (v) R3 v1.1 retira Gaffron, multi-locus, macro-regiones y Pueblo Libre, y fusiona etiquetas equivalentes (+51 en $m_B^{\text{PROC}}$); (vi) B2 devuelve 2 pares a A y B8 retira 4. El paso 0 no reproduce exactamente la referencia porque esta se midió con `MUSEUM_NUM` sobre el subconjunto de `archivos.py`.

**Ningún denominador puede cambiar después de sellar.**

### 1.6 Límites conocidos de R2 (declarados, no corregidos en v1.1)

Dos efectos de la expresión de inventario heredada de `archivos.py` quedan tal cual, porque corregirlos exigiría una regla nueva no auditada:
1. Los inventarios con guion tras el prefijo (`RT-16905`, `TC-0142-02`, `PAI-001-2016`, `CMA-628/LC1-257B`) no son parseables y no forman lotes R2. Los 14 quipus `RT-16905` del MNAAHP entran como archivo de **procedencia** (`RT-16905 MNAAHP (decomiso)`), no como lote.
2. Con `[E2]`, los inventarios del tipo `00252-02` (Museo Regional de Ica) se leen como tupla `(252, 2)`; como el componente que varía es el primero, `00252-02`, `00253-02` y `00254-02` no se enlazan.

Ambos efectos solo pueden mover pares de `LOTE` a `PROC` o a inter-archivo (pesos menores o fuera de F2): no crean lotes falsos.

---

## 2. Estadísticos de alineamiento (heredados de `P07` con cambios declarados)

### 2.1 Cohorte A — color intra-registrador con variante tolerante

- **Secuencia:** colgantes `nivel == 0`, `tipo == 'p'`, en `orden`, con `color` no nulo (como `P07` §1).
- **Variante exacta $S_{\text{ex}}$:** matriz, hueco ($g = 4.0$ bits) y alineamiento Smith–Waterman local bidireccional idénticos a `P07` §2.1.
- **Variante tolerante $S_{\text{tol}}$ (nueva):** pensada para copias con ruido cromático, como `UR064~UR068` (60 % de color exacto).
  - coincidencia exacta: $\log_2(0.70/f_{\text{par}}(c))$;
  - coincidencia de `color_base`: $\max(0, \log_2(0.30/f_{\text{base,par}}))$;
  - discordancia: $\min(-0.5, \log_2(0.15/\max(1 - f_{\text{base,par}}, 10^{-3})))$;
  - hueco $g = 3.0$ bits.
- **Estadístico del par:** $T_A = \max(z_{\text{ex}}, z_{\text{tol}})$, con $z_v = (S_v - \mu_v)/\sigma_v$. Las constantes $\mu_v, \sigma_v$ se estiman **por par** con **500 réplicas** del nulo N3 en un flujo aleatorio independiente (`tarea = F2A|std`), se congelan y se aplican idénticas a cada réplica de prueba (B12: la validez del max-T no depende de la precisión de $\mu, \sigma$; cualquier transformación fija por variante e independiente de las réplicas de prueba da un $p$ exacto). Dentro de cada réplica nula se toma el máximo de ambas variantes y de ambas orientaciones (max-T, sin dilución de alfa).
- **Filtro de tramo (relajado para admitir formatos bicromáticos):** $\ge 10$ colgantes alineados, $\ge 2$ colores distintos en el tramo en ambos quipus y entropía $H \ge 0.8$ bits en ambos. Los pares que no lo cumplen reciben $p = 1$ en F2 y **permanecen en el denominador**.
- **Nulos:** N1 (rachas), N2 (bloques de grupo, $g \ge 8$; caída a bloques $L = 5$ si $g \le 7$) y N3 (bloques $L=5$ con fase aleatoria), definidos como en `P07` §2.1; $p_A = \max(p_{N1}, p_{N2}, p_{N3})$.
- **Resolución de N2 (B8):** los pares con $1/D_{\text{quipu}} > 0.05\,w/m_{F2}$ ya se retiraron en `E0` (§1.5). Para los demás, si $D \le 10^5$, $p_{N2}$ se calcula por **enumeración exacta**. Un par retenido con $1/D_{\text{quipu}} > \alpha_{F2}\, w_{\text{nivel}}/m_{F2}$ para el $\alpha_{F2}$ del paso Holm en que se evalúa F2 ($0.0167$ o $0.025$) queda `RESOLUCION_LIMITADA_N2`: sigue en el denominador y no puede ser descubrimiento en ese paso.

### 2.2 Cohorte B — estructura de grupos

- Secuencia de tuplas `(n_colgantes, n_subsidiarias_del_grupo)`, puntaje, nulos `N_B1`/`N_B2` y filtro ($\ge 5$ grupos alineados, $\ge 2$ tamaños) idénticos a `P07` §2.2. Estadístico $T_B$ estandarizado igual que en §2.1 (500 réplicas, `tarea = F2B|std`) y $p_B = \max(p_{B1}, p_{B2})$.
- **Partición cromática (requisito de descubrimiento en B):** NMI de `color_base` sobre las cuerdas de los grupos alineados, emparejadas por posición dentro del grupo, con **10,000** permutaciones de bloques de grupo dentro del tramo y requisito $p_{\text{NMI}} < 0.05$ (cambio declarado en §0.1.5). La NMI no entra en $p_B$: es un filtro posterior a BH y por tanto solo reduce descubrimientos.

### 2.3 Decisión sobre una Cohorte C (alineamiento conjunto grupo+color)

**Decisión congelada:** se mantienen **dos cohortes confirmatorias (A y B)**. La Cohorte C se calcula solo con fines **exploratorios y descriptivos** (puntaje conjunto para los sobrevivientes y para las siembras de `B7b`) y no entra en ningún presupuesto de alfa.

**Justificación:**
1. C es casi una función determinista de la información de A y B. Sus $p$ estarían muy correlacionados con los de A y B, y añadirla sumaría ≈1,900 hipótesis al reservorio BH a cambio de muy pocos descubrimientos únicos.
2. Un puntaje de color entre registradores exigiría una equivalencia de vocabularios cromáticos UR/AS que no existe. Restringido a un mismo `reg`, C quedaría anidada en A.
3. El caso que motivaba C (bicromáticos como `UR118~UR119`) queda cubierto por el filtro relajado de A (§2.1) y por B + NMI (§2.2).
4. `B7b` cuantifica cuánta potencia se pierde por no tener C (§6.4). Si la pérdida es grande, C se preregistrará en un estudio posterior, nunca aquí.

---

## 3. Protocolo anti-circularidad

### 3.1 `VISTO_EN_P07` (obligatoria)

Un par recibe `VISTO_EN_P07` si cumple cualquiera de estas condiciones:
1. está entre los 10 primeros de `cohorte_A_resultados.csv` ordenando por `p_par` ascendente (desempate por puntaje descendente y luego por identificadores);
2. está entre los 10 primeros de `cohorte_B_resultados.csv` por `p_B` con el mismo desempate;
3. se nombra textualmente en `P07_copias_plantilla.md` o en `40_copias_plantilla/informe.md`. Incluye como mínimo `UR053A~UR053C`, `UR053C~UR053D`, `UR268~UR275`, `UR268~UR273B`, `UR063~UR064`, `UR001~UR064`, `UR064~UR067`, `UR045~UR079`, `UR189~UR217`, `HP025~HP026`, `AS069~{UR118, UR119, UR149}`, `KH0040~AS033` y `KH0138~KH0139`.

Los pares `VISTO_EN_P07` **permanecen en los denominadores**, porque excluirlos cambiaría $m$ según resultados vistos, pero **reciben $p := 1$ en Simes y en BH** (`p_forzado_1`, B6). Su replicación se reporta aparte, comparando su $p$ real con el umbral de rango 1 de su nivel. **Nunca cuentan como descubrimientos confirmatorios** y se **excluyen de F1** (§4). En F2 hay 10 filas `VISTO_EN_P07`.

### 3.2 `EXPUESTO_P07` (sensibilidad)

Par con $p_{\text{par}} \le 10^{-3}$ en `cohorte_A_resultados.csv` o $p_B \le 10^{-3}$ en `cohorte_B_resultados.csv`: es el umbral exploratorio usado en el informe de `P07` y, por tanto, el rango potencialmente inspeccionado. Todos los resultados de F1 y F2 se reportan dos veces: (a) con la exclusión primaria `VISTO_EN_P07` y (b) excluyendo además `EXPUESTO_P07`. Un resultado que solo se sostiene en (a) se marca `SENSIBLE_A_EXPOSICION`. En F2 hay 13 filas `EXPUESTO_P07`.

### 3.3 Controles positivos y copias conocidas

- `CONTROL_POSITIVO`: `UR118~UR119`, `UR064~UR068`, `UR066~UR067`, `UR053B~UR053C`, `UR006~UR009` (6 filas en F2).
- `COPIA_DE_VALOR_CONOCIDA`: pares de `04_concordancias`, `issue2_tabla_compartida_20261202.json` o `14_copias/pares_resumen.csv` (14 filas en F2).
- **B6.** Ambos permanecen en $m$ y reciben $p := 1$ en Simes y BH (`p_forzado_1`). Así no abaratan el rechazo de $H_{F2}$ ni el rango BH de los pares nuevos. Su recuperación se evalúa aparte contra el umbral de rango 1 de su nivel (§6.3). Total `p_forzado_1` = **24** filas de F2 (lista en A.5).

### 3.4 Novedad a nivel de quipu y de archivo

Todo descubrimiento F2 que no sea `VISTO_EN_P07` se marca como:
- `NUEVO_ESTRICTO`: ninguno de sus dos quipus aparece en un par `VISTO_EN_P07` ni en un `CONTROL_POSITIVO`;
- `NUEVO_EN_ARCHIVO_VISTO`: el par es nuevo, pero comparte un quipu con un par visto, o pertenece a una unidad de archivo que contiene un par visto (p. ej. `UR053A~UR053E`).

---

## 4. Familia 1 — Desempeño agregado a nivel de archivo

**Conjunto de análisis de F1:** pares intra-archivo e inter-archivo elegibles, **excluyendo** `VISTO_EN_P07`, `CONTROL_POSITIVO`, `COPIA_DE_VALOR_CONOCIDA`, `DUPLICADO_DE_CATALOGO` y todo par con `tasa_exacta_val >= 0.25`. `tasa_exacta_val` se mide sobre el tramo alineado de la variante exacta (A) o sobre las cuerdas de los grupos alineados (B), con $v_A > 0$ y $v_B > 0$. Los pares `NO_RECHAZABLE_N2` sí entran en F1 (B8 solo afecta a F2).
- Las exclusiones por etiqueta (vistos, controles, copias conocidas, duplicados) son listas fijas definidas antes de E2 y se mantienen idénticas en el observado y en todas las réplicas. La exclusión de copias conocidas, al haberse detectado por sus valores, sesga $\tau_{F1b}$ observado hacia abajo: es conservadora y se declara.
- Las exclusiones que **dependen de valores** (`tasa_exacta_val >= 0.25` y los filtros de selección de F1b) se **reaplican en cada réplica** de F1b (B9). En F1a no dependen de la etiqueta de archivo y se mantienen fijas bajo la permutación.

**Puntuación de plantilla por par (B12):** $z_{\text{pair}} = \min(z_{N1}, z_{N3})$ con $T$ igual a $T_A$ o $T_B$ según la cohorte. Para cada par se generan **400 réplicas compartidas**: 200 de N1 (`F1z|N1`) y 200 de N3 (`F1z|N3`), de flujos independientes. Cada conjunto se divide en dos mitades de 100: la primera estima $\mu_v, \sigma_v$ de cada variante (para construir $T$) y la segunda estima $\mu_{N\cdot}, \sigma_{N\cdot}$ de $T$; con ellas $z_{N\cdot} = (T - \mu_{N\cdot})/\sigma_{N\cdot}$. Se calcula para los ≈113k pares (intra + inter), porque cualquier par puede quedar intra bajo la permutación de F1a. N2 se omite en F1 por coste y degeneración. **$z$ se calcula sin filtro de tramo** (B9): el filtro protege solo los descubrimientos de F2. Es un estadístico de **tamaño de efecto**, no un $p$.

### 4.1 `P07b.F1a` — Exceso de plantillas intra-archivo frente a inter-archivo

- **$H_0$:** la pertenencia a un mismo archivo no aumenta la similitud de plantilla por encima de su nulo de bloques, una vez emparejados registrador, longitud, región y patrón de elegibilidad.
- **Estadístico primario (balanceado por unidad de archivo):**
$$T_{F1a} = \Big[\overline{\overline{z}}^{\,A}_{\text{intra}} - \overline{z}^{\,A}_{\text{inter}}\Big] + \Big[\overline{\overline{z}}^{\,B}_{\text{intra}} - \overline{z}^{\,B}_{\text{inter}}\Big],$$
donde $\overline{\overline{z}}_{\text{intra}}$ es la media, entre las **125 unidades de archivo** (B4), de la media de $z$ de sus pares elegibles; un par perteneciente a varias unidades cuenta en cada una. $\overline{z}_{\text{inter}}$ es la media sobre pares inter-archivo. **Antes de promediar, cada $z$ se recorta a $[-5, 10]$** (R3), para que un duplicado no detectado no domine el resultado.
- **Nulo (B7):** estratos = `reg` × tercil de número de colgantes con color dentro de `reg` (A) o de número de grupos (B) × `region` (columna de `maestro_quipus.csv`, valor nulo como categoría propia) × **patrón de elegibilidad** (solo A / solo B / A y B). Se permuta la identidad de los quipus dentro de cada estrato y se aplica la permutación al **grafo de pertenencia a unidades de archivo**. Gracias al patrón de elegibilidad, la permutación conserva exactamente tamaños, solapamientos y número de pares intra de cada cohorte. Se usan $B = 10{,}000$ permutaciones (`F1a|perm`); $p = (1 + \#\{T^{(b)} \ge T_{\text{obs}}\})/(B+1)$, unilateral.
- **Restricción de lectura (B7):** un `F1a+` solo autoriza a hablar de «similitud asociada al archivo». La lectura **administrativa** (formularios de un mismo lote) requiere además el secundario (i), restringido a `LOTE`.
- **Secundarios (secuencia fija, sin alfa adicional, solo si se rechaza la primaria):** (i) el mismo estadístico restringido a unidades `LOTE`; (ii) las componentes A y B por separado; (iii) la versión ponderada por par.
- **Tamaño de efecto:** $T_{F1a}$ con IC 95 % por *bootstrap* de **unidades de archivo ya fusionadas** (2,000 remuestreos, `F1|boot`; B14).

### 4.2 `P07b.F1b` — Firma de «censo actualizado»

- **Conjunto:** pares intra-archivo de `ARCH_ALL` del conjunto F1 con `tasa_exacta_val < 0.15` y `n_anudados_alineados >= 8`.
- **Variables por par:**
  - fuerza de plantilla $z_{\text{pair}}$, ciega a los valores (usa $T_A$ si el par es elegible en A; si no, $T_B$);
  - $\tilde\rho_{\text{val}} = \rho_{\text{val}} - \mathbb{E}_{\text{estrat}}[\rho_{\text{val}}]$, donde $\rho_{\text{val}}$ es la correlación de Spearman de los valores sobre el tramo alineado y $\mathbb{E}_{\text{estrat}}[\rho_{\text{val}}]$ se estima **una sola vez** (B14) con 1,000 permutaciones dentro de *(quipu × tramo × posición-en-grupo × clase-de-dígitos)*.
- **$H_0$:** la fuerza de plantilla no predice correlación numérica por encima de lo que da la estructura del formulario.
- **Estadístico primario (B9):** τ de Kendall **estratificado por cohorte**: $\tau_{F1b} = \sum_c n_c\, \tau_b^{(c)}\big(z_{\text{pair}}, \tilde\rho_{\text{val}}\big) / \sum_c n_c$, con $c \in \{A, B\}$ según la escala de $z$ usada y $n_c$ el número de pares del estrato.
- **Nulo (B9):** 10,000 réplicas (`F1b|perm`); en cada una se permutan los valores dentro de *(quipu × tramo × posición-en-grupo × clase-de-dígitos)*, de modo que $\mathbb E_{\text{estrat}}[\rho]$ es invariante y no se recalcula. Se recalculan $\rho$, `tasa_exacta_val` y `n_anudados_alineados` y **se vuelven a aplicar todos los filtros que dependen de valores** (exclusión `tasa_exacta_val >= 0.25` y selección `< 0.15`, `>= 8`), manteniendo fijos alineamientos y $z_{\text{pair}}$. $p$ unilateral ($\tau > 0$).
- **Comparador secundario:** el mismo $\tau$ en pares inter-archivo y la diferencia $\tau_{\text{intra}} - \tau_{\text{inter}}$, con nulo de permutación de etiquetas como en F1a. Se reporta y no entra en el alfa.

### 4.3 Supuestos que F1 no hace

F1 no presupone que los descubrimientos F2 existan. Un F1a positivo con F2 vacío se interpreta como **exceso difuso** de similitud de formato dentro de los archivos, en continuidad con `22_formularios`, y no como copias par a par.

### 4.4 Robustez obligatoria de F1

1. Repetición dejando fuera los archivos motivadores (unidad `conjunto:UR053 = museo_consecutivo:KH0283+…+KH0287` y la procedencia `incahuasi`).
2. **Repetición sin Pachacamac (R4):** la procedencia `pachacamac` (91 quipus) aporta el 59.3 % de $m^{\text{PROC}}$ e Incahuasi el 20.4 %.
3. Influencia por unidad de archivo: cálculo dejando fuera una unidad cada vez; se reporta el máximo cambio de $p$.
4. Sensibilidad `EXPUESTO_P07` (§3.2).

Si (1), (2) o (4) elevan $p$ por encima del umbral Holm con el que se rechazó, el resultado se reporta con la bandera `DEPENDE_DE_ARCHIVO_MOTIVADOR`, `DEPENDE_DE_PACHACAMAC` o `SENSIBLE_A_EXPOSICION`. La bandera no cambia el veredicto, pero es obligatorio mencionarla en el resumen.

---

## 5. Familia 2 — Detección de pares individuales intra-archivo

### 5.1 Unidad de hipótesis y ponderación

- Una hipótesis por (par, cohorte): $m_{F2} = m_A + m_B = 4{,}128$ (§1.5). Si un par está en ambas cohortes, cuenta como dos hipótesis.
- **BH ponderado (Genovese, Roeder y Wasserman 2006) con pesos congelados por nivel y regla R1:** $w_{\text{LOTE}} = 5$ si la fracción de alfa que recibe `LOTE`, $5\,m^{\text{LOTE}}/m_{F2}$, está en $[0.15, 0.50]$; si no, $w_{\text{LOTE}}$ se fija en el borde más cercano ($0.15\,m_{F2}/m^{\text{LOTE}}$ o $0.50\,m_{F2}/m^{\text{LOTE}}$). $w_{\text{PROC}} = (m_{F2} - w_{\text{LOTE}}\, m^{\text{LOTE}})/m^{\text{PROC}}$, de modo que el peso medio es exactamente 1.
- **Valores vinculantes:** $5 \cdot 350 / 4{,}128 = 0.4239 \in [0.15, 0.50]$ → $w_{\text{LOTE}} = 5$, $w_{\text{PROC}} = 2{,}378/3{,}778 = 0.629434$. `LOTE` recibe el 42.4 % del alfa de F2.
- **Justificación *a priori* de los pesos:** `22_formularios` (anterior a `P07`) encontró que la clave local «bien apoyada» solo se sostiene en archivos pequeños de 2–5 quipus, que son lotes de inventario. Como sensibilidad se reporta el BH sin ponderar.

### 5.2 Presupuesto de alfa

1. **Nivel familia (FWER, Holm, $\alpha = 0.05$) sobre tres hipótesis primarias:**
   - $H_{F1a}$ con $p_{F1a}$ (§4.1);
   - $H_{F1b}$ con $p_{F1b}$ (§4.2);
   - $H_{F2}$ con $p_{F2} = $ **Simes ponderado** de todos los $p$ de F2, con $p := 1$ para las 24 filas `p_forzado_1` (B6): ordenando $r_i = p_i/w_i$, $p_{F2} = \min_k \big(m_{F2}\, r_{(k)}/k\big)$.

   Los umbrales Holm son $0.05/3 = 0.0167$, $0.025$ y $0.05$, por orden.
2. **Dentro de F2 (FDR):** si $H_{F2}$ se rechaza en el paso Holm con nivel $\alpha_{F2} \in \{0.0167, 0.025, 0.05\}$, se aplica BH ponderado a nivel $q = \alpha_{F2}$ sobre los $m_{F2}$ pares (mismas $p := 1$). El BH rechaza algo si y solo si Simes rechaza, así que el procedimiento es coherente y controla la FWER sobre las tres familias y la FDR dentro de F2. Si $H_{F2}$ no se rechaza, F2 no tiene descubrimientos.
3. **Sensibilidad por dependencia:** Benjamini–Yekutieli ponderado en F2. Los descubrimientos que solo pasan BH se marcan `SOLO_BH`.
4. **Secundarios de F1:** secuencia fija bajo la hipótesis padre (§4.1), sin alfa propio.

**Umbrales de rango 1 vinculantes** ($m_{F2} = 4{,}128$, $w_{\text{LOTE}} = 5$, $w_{\text{PROC}} = 0.629434$):

| $\alpha_{F2}$ | Nivel `LOTE` ($\alpha w_{\text{LOTE}}/m_{F2}$) | Nivel `PROC` ($\alpha w_{\text{PROC}}/m_{F2}$) |
|---:|---:|---:|
| 0.0167 | $2.019\times10^{-5}$ | $2.541\times10^{-6}$ |
| 0.025 | $3.028\times10^{-5}$ | $3.812\times10^{-6}$ |
| 0.05 | $6.056\times10^{-5}$ | $7.624\times10^{-6}$ |

### 5.3 Resolución Besag–Clifford orientada a la decisión (B12)

- Etapas como `P07` §2.1: $B_0 = 50$ (todos los nulos) → $B_1 = 2{,}000$ si $\max p \le 0.06$ → secuencial si $\max p \le 0.005$.
- **Parada orientada a la decisión:** en la fase secuencial, un par se detiene cuando el intervalo de Clopper–Pearson al 99.9 % de su $p$ queda entero por encima del umbral BH ponderado vigente de su nivel (no rechazable) o entero por debajo del umbral de rango 1 (rechazable con certeza), o al llegar a $h = 10$ excedencias. El umbral BH vigente se recalcula tras cada ronda de pares; un par detenido como «no rechazable» se reabre si el umbral sube por encima de su intervalo.
- **Techo único $L = 2\times10^6$** para todos los pares: $p_{\min} = 1/(L+1) = 5.0\times10^{-7}$, por debajo del umbral más estricto ($2.541\times10^{-6}$). Certificar el umbral `PROC` a $\alpha = 0.0167$ exige del orden de $10^5$–$10^6$ réplicas y el de `LOTE` del orden de $10^4$–$10^5$, de modo que el techo rara vez se alcanza.
- **`SIN_RESOLUCION_F2`:** si algún par llega al techo con $(h+1)/(L+1)$ mayor que el umbral BH que le correspondería en su rango, salvo que siga sin ser rechazable aun con $p = p_{\min}$.
- Se permite la poda de unión-intersección de `P07` (`A5`); los $p$ no limitantes se reportan como cotas `≤`.
- **Respaldo Gumbel/Karlin–Altschul:** solo descriptivo. Su calibración se mide en `B6b` (fracción de señuelos con $p_{\text{Gumbel}} < 10^{-3}$ y $< 10^{-4}$, volcada al JSON).

### 5.4 Especificidad (para pares con $q < \alpha_{F2}$)

1. **Recíproca frente al corpus (heredada de `B5`):** $S(a,b) > P_{99}\{S(a,X)\}$ y $S(a,b) > P_{99}\{S(b,X)\}$, con $X$ del mismo `reg` y longitud dentro de $\pm30\,\%$ (mínimo 10 comparadores; si no los hay, todo el registrador). En Cohorte B, $X$ son todos los quipus elegibles en B con número de grupos dentro de $\pm30\,\%$. Si falla: `FORMULARIO_GENERICO_DEL_CORPUS`.
2. **Intra-archivo:** $S(a,b) > P_{90}$ de $\{S(a,X), S(b,X)\}$ con $X$ en la misma unidad de archivo y $X \notin \{a,b\}$, si la unidad tiene $\ge 4$ miembros. Si la cumple: `PLANTILLA_DE_PAR`. Si no: `PLANTILLA_DE_ARCHIVO`. Ambas son descubrimientos válidos, con lectura distinta.

### 5.5 Clasificación congelada (orden estricto)

Los indicadores de valores (`tasa_exacta_val`, `exceso_exacto`, `tasa_tol_val`, `rho_val` con nulo estratificado y `cv_ratio`) se calculan exactamente como en `P07` §3.2.

1. `DUPLICADO_DE_CATALOGO` (no debería aparecer: se excluyó en `E0`; si aparece, se registra como fallo de la regla y se reporta).
2. `CONTROL_POSITIVO` (§3.3).
3. `VISTO_EN_P07` → `REPLICACION_P07`.
4. `COPIA_DE_VALOR_CONOCIDA` o `tasa_exacta_val >= 0.40`.
5. `FORMULARIO_GENERICO_DEL_CORPUS`.
6. Solo en Cohorte B: $p_{\text{NMI}} \ge 0.05$ → `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` (se reporta; no cuenta).
7. `ZONA_GRIS_MIXTA` ($0.25 \le$ `tasa_exacta_val` $< 0.40$).
8. `INDETERMINADO_VALORES` (`n_anudados_alineados < 8`).
9. `PLANTILLA_ACTUALIZADA`: `tasa_exacta_val < 0.25`, `exceso_exacto < 0.15` y relación numérica coherente (`rho_val >= 0.50` con $p_{\text{estrat}} < 0.01$, o `cv_ratio` menor que su nulo con $p < 0.01$).
10. `PLANTILLA_INDEPENDIENTE`: el mismo filtro de valores sin relación numérica coherente.

Las categorías 9–10 se subclasifican como `PLANTILLA_DE_PAR` o `PLANTILLA_DE_ARCHIVO` (§5.4) y como `NUEVO_ESTRICTO` o `NUEVO_EN_ARCHIVO_VISTO` (§3.4). Las **familias independientes** son las componentes conexas del grafo de pares rechazados por BH. Una componente es `NUEVO_ESTRICTO` si contiene al menos un par de clase 9–10 con esa marca. (Las clases 2–4 no pueden salir de BH, porque esos pares tienen $p := 1$; se clasifican igualmente con su $p$ real para el informe de replicación.)

---

## 6. Controles obligatorios

### 6.1 `B6b-D` — Diagnóstico previo de los falsos positivos de `P07` (obligatorio y previo a `B6b`)

1. Reejecutar **entero** el `B6` de `P07` (semilla `20261202`, 20 corpus de `60 UR × 60 AS`, bandas de rango de tamaño 4, $L = 2\times10^5$; en `P07` tardó ≈87 s según `40_copias_plantilla/trazas/02_cohorte_B_y_B6_senuelos.log`, R8) con volcado completo de cada falso positivo en `B6b_diagnostico_P07.csv`: identificadores, `museo`, `n_inventario`, `as_id`, longitudes, colores, mapeo aplicado, tramo, $p_{N1}, p_{N2}, p_{N3}$. Hay que reproducir el vector `[0,0,0,0,1,2,0,0,0,0,0,0,0,0,1,0,0,0,0,0]`; si no se reproduce, se documenta la discrepancia.
2. Clasificar cada FP en una de cuatro causas: **(a)** duplicado de catálogo UR/AS oculto (inventario o museo coincidente, espejo `UR1xxx`); **(b)** artefacto del mapeo no biyectivo (auto-asignación en colores frecuentes); **(c)** baja complejidad (rachas largas o $\le 3$ colores efectivos) que los nulos no reproducen; **(d)** sin causa identificable.
3. El resultado del diagnóstico decide qué rama de remediación (§6.2.5) puede aplicarse, pero **no** modifica los nulos de `P07b` antes de correr `B6b`.

### 6.2 `B6b` — Calibración a la escala exacta de `P07b`

1. **Construcción de señuelos (Cohorte A):** pares UR×AS con:
   - ningún `as_id` en el quipu UR, ningún espejo `UR1xxx`, sin coincidencia de museo canónico + `n_inventario` ni de procedencia concreta, y que no sean `DUPLICADO_DE_CATALOGO`;
   - **biyección estricta 1 a 1** de colores AS→UR por rango de frecuencia. Si AS tiene más códigos que UR, los sobrantes se asignan a códigos UR **nuevos y únicos** (`X1`, `X2`, …). Se prohíbe la auto-asignación salvo coincidencia exacta de rango.
2. **Señuelos de Cohorte B:** pares UR×AS sin archivo, museo canónico, procedencia ni `region` compartidos. Si contienen plantillas reales, sus «FP» hacen la prueba **más conservadora**; se declara así.
3. **Banco único (B12):** cada par señuelo distinto se calcula **una sola vez** (`B6b|bank`: estandarización con 500 réplicas, tres nulos y Besag–Clifford con $L = 2\times10^6$). Los corpus se forman **remuestreando** pares del banco:
   - **Escala `ARCHIVO`:** 40 corpus de tamaño $m_A = 1{,}891$ (A) + $m_B = 2{,}237$ (B), con etiquetas de nivel en la misma proporción que en los datos reales ($m^{\text{LOTE}}/m_{F2} = 350/4{,}128$) y pesos $w_{\text{LOTE}} = 5$, $w_{\text{PROC}} = 0.629434$. Simes ponderado con $\alpha = 0.05$ y BH ponderado.
   - **Escala `LOTE`:** 100 corpus de tamaño $m^{\text{LOTE}} = 350$ (233 A + 117 B) con peso único, BH a $\alpha = 0.05$.
   - **Dependencia declarada:** si el banco tiene menos pares distintos que la suma de tamaños de los corpus, los corpus comparten pares y no son independientes; la binomial de $X_{40}$ y $X_{100}$ es entonces aproximada. Se reporta el número de pares distintos del banco y la fracción media de pares compartidos entre corpus.
   - Se vuelca **cada** FP con todos sus campos en `B6b_falsos_positivos.csv`.
4. **Criterios cuantitativos de calibración** (todos deben cumplirse):
   - **FWER empírica `ARCHIVO`:** $X_{40} \le 4$ de 40 corpus con $\ge 1$ FP. Se falla si $X_{40} \ge 5$ ($P(X \ge 5 \mid 0.05) = 0.048$).
   - **FWER empírica `LOTE`:** $X_{100} \le 9$ de 100. Se falla si $X_{100} \ge 10$ ($P(X \ge 10 \mid 0.05) = 0.028$).
   - **Calibración de cola:** sobre todos los $p$ distintos del banco, para cada $t \in \{6.056\times10^{-5}, 7.624\times10^{-6}, 2.541\times10^{-6}\}$ se cuenta $N_t = \#\{p \le t\}$. Se falla si $N_t/(n t) > 2$ **y** $P_{\text{Poisson}}(X \ge N_t \mid n t) < 0.01$.
5. **Plan de remediación congelado (un único ciclo):**
   - Si los FP de `B6b` son de tipo (a) o (b), se trata de un error de construcción del señuelo: se corrige la exclusión o el mapeo y se repite `B6b`. **No consume** el ciclo de remediación. Si el diagnóstico `B6b-D` atribuye los FP de `P07` a la causa (b), se añade además un **segundo tipo de señuelo A2** (R5): pares del mismo `reg`, de museos canónicos, procedencias y regiones distintos, sin mapeo de color; sus criterios son los mismos.
   - Si son de tipo (c) o (d): **calibración empírica de cola**. Se generan 200,000 $p$ de señuelo con una semilla nueva (`20261204`), se define $p_{\text{cal}}(p) = (1 + \#\{p^{\text{señ}} \le p\})/(1 + n^{\text{señ}})$ y se sustituye $p$ por $\max(p, p_{\text{cal}})$. Después se repite `B6b` sobre un **tercer** conjunto independiente (semilla `20261205`). Consecuencia declarada: como $p_{\text{cal},\min} \approx 5\times10^{-6} > 2.541\times10^{-6}$, el nivel `PROC` puede quedar sin resolución con $\alpha_{F2} = 0.0167$; en ese caso se aplica `SIN_RESOLUCION_F2` solo a `PROC`.
   - Si `B6b` vuelve a fallar tras el ciclo: `DESCALIBRADO` para F2.
   - **F1 no depende de `B6b`:** sus $p$ provienen de permutaciones exactas de etiquetas o de valores, válidas por construcción.

### 6.3 `B7b` — Potencia sembrada realista

1. **Receptores:** pares **intra-archivo reales** del nivel correspondiente, excluyendo `p_forzado_1` y `NO_RECHAZABLE_N2`. Las siembras se hacen sobre copias en memoria, nunca sobre los datos de `E2`.
2. **Siembras de Cohorte A (color):** se elige un tramo donante de longitud $L \in \{10, 15, 20, 30\}$ de un quipu ajeno al par, con $\ge 3$ colores en el tramo. Se inserta en ambos receptores sustituyendo colgantes consecutivos, en posiciones aleatorias.
   - **Exacta:** 100 % de los colores copiados.
   - **Con ruido:** en el segundo receptor, el 30 % de las posiciones del tramo (al azar) se sustituye por un color distinto, muestreado según la frecuencia de colores de su `reg`.
   - Valores: los propios de cada receptor (plantilla sin copia de valor).
3. **Siembras de Cohorte B (estructura):** secuencia de $g \in \{5, 8, 12, 20\}$ tamaños de grupo tomada de un donante, en versión exacta y con ruido ($\pm1$ en el 30 % de los grupos con $k \ge 3$). Para controlar NMI se incluye también una variante **bicromática**: dos colores con partición conservada.
4. **Celdas decisivas (B12):** se calculan **exactamente con 100 receptores** solo las celdas que deciden el veredicto: A con ruido $L = 15$ al umbral `LOTE`, A con ruido $L = 20$ al umbral `PROC` (ambas con $\alpha_{F2} = 0.0167$) y los controles reales. El resto de celdas usa **30 receptores**, se evalúa al umbral `LOTE` y es descriptivo.
5. **Umbrales evaluados:** el par sembrado cuenta como detectado si $p \le$ umbral de rango 1 de su nivel (§5.2) con $\alpha_{F2} = 0.0167$ y también con $\alpha_{F2} = 0.05$. En Cohorte B se exige además $p_{\text{NMI}} < 0.05$ cuando la siembra conserva partición. Se usa la regla secuencial orientada a la decisión (§5.3) y el mismo techo $L = 2\times10^6$.
6. **Potencia de F1 (`B7b-F1`):** se siembran plantillas con ruido de $L = 20$ en una fracción $\pi \in \{0.02, 0.05, 0.10\}$ de los pares intra-archivo A y B, en **100** conjuntos simulados por $\pi$, con **1,000** permutaciones de F1a (suficientes para decidir a $0.0167$) y **1,000** réplicas en F1b. Para F1b se siembran «censos actualizados» (plantilla + valores del donante × $\exp(\mathcal{N}(0, 0.3^2))$ redondeados, con `tasa_exacta_val < 0.15`). **Siembra local al par (B10):** cada siembra modifica copias de las dos secuencias usadas solo para ese par, sin alterar los demás pares de esos quipus; es una aproximación declarada.
7. **Controles positivos reales:** `UR118~UR119` (B + NMI; `LOTE`), `UR064~UR068` (A, ambas variantes) y `UR066~UR067` (A; `PROC`). Un control se considera **recuperado** si su $p$ real es $\le$ umbral de rango 1 de su nivel con $\alpha_{F2} = 0.05$. **R6:** `UR064~UR068` es inter-archivo (Puruchuco activa `[E5]`), está fuera del dominio de F2 y se evalúa con el umbral `PROC`; se declara como **control fuera de dominio**. Como `CONTROLES_OK` exige 2 de 3, siempre incluye al menos un control del dominio. `UR053B~UR053C` (`LOTE`) y `UR006~UR009` (`PROC`) se reportan como controles adicionales descriptivos.
8. **Criterios de potencia (congelados):**
   - `POTENCIA_F2_LOTE`: potencia $\ge 0.50$ con ruido y $L = 15$ al umbral `LOTE` con $\alpha_{F2} = 0.0167$.
   - `POTENCIA_F2_ARCHIVO`: potencia $\ge 0.50$ con ruido y $L = 20$ al umbral `PROC` con $\alpha_{F2} = 0.0167$.
   - `POTENCIA_F1`: tasa de rechazo $\ge 0.80$ con $\pi = 0.05$ en F1a.
   - `CONTROLES_OK`: $\ge 2$ de los 3 controles reales recuperados.
   - Se reportan todas las celdas con IC de Wilson al 95 %.

### 6.4 Lo que `B7b` mide de la Cohorte C

En todas las siembras se calcula también el puntaje exploratorio C. Se reporta la fracción de siembras detectadas **solo** por C con un umbral equivalente, como estimación de la potencia sacrificada por la decisión de §2.3.

---

## 7. Árbol de veredicto congelado

**Estados por familia** (calculados antes de combinar):
- `F1+`: $H_{F1a}$ o $H_{F1b}$ rechazada por Holm. Subetiquetas `F1a+` (exceso de plantillas asociado al archivo) y `F1b+` (firma de censo actualizado).
- `F2_VALIDA`: `B6b` calibrada (tras un ciclo de remediación como máximo) y sin `SIN_RESOLUCION_F2` en el nivel considerado.
- `F2_NUEVOS`: $\ge 1$ componente `NUEVO_ESTRICTO` con clase `PLANTILLA_ACTUALIZADA` o `PLANTILLA_INDEPENDIENTE`.
- `F2_EXTENSION`: sin `F2_NUEVOS`, pero $\ge 1$ componente `NUEVO_EN_ARCHIVO_VISTO` de clase 9–10.
- `F2_REPLICA`: no hay rechazos BH de clase 9–10, pero al menos un par `p_forzado_1` (`REPLICACION_P07`, control o copia) alcanza con su $p$ real el umbral de rango 1 de su nivel, o los únicos rechazos son formularios genéricos o pares sin partición cromática.

**Árbol (se aplica el primer nodo que se cumpla):**

1. ¿Hay algún hash discrepante, etapa fuera de orden (§0.3) o apertura de datos reales antes del sellado de `E1`? → **`PROTOCOLO_INVALIDO`**.
2. ¿F2 no es válida por calibración (`DESCALIBRADO` tras el ciclo)?
   - con `F1+` → **`PLANTILLAS_CONFIRMADAS_F1`** + bandera `F2_DESCALIBRADO`;
   - sin `F1+` → **`DESCALIBRADO`**.
3. ¿F2 no es válida por resolución en ambos niveles?
   - con `F1+` → **`PLANTILLAS_CONFIRMADAS_F1`** + bandera `F2_SIN_RESOLUCION`;
   - sin `F1+` → **`SIN_RESOLUCION`**.
4. `F1+` **y** `F2_NUEVOS` → **`PLANTILLAS_CONFIRMADAS_F1_Y_PARES_NUEVOS_F2`**.
5. `F2_NUEVOS` sin `F1+` → **`PLANTILLAS_PARES_NUEVOS_F2`**.
6. `F1+` sin `F2_NUEVOS` → **`PLANTILLAS_CONFIRMADAS_F1`**, con subbandera `F2_EXTENSION`, `F2_REPLICA` o `F2_CERO` según el caso.
7. `F2_EXTENSION` sin `F1+` → **`PLANTILLAS_EXTENSION_ARCHIVO_VISTO_F2`**: confirmación de pares nuevos en archivos ya vistos; evidencia confirmatoria a nivel de par, no independiente a nivel de archivo.
8. `F2_REPLICA` sin `F1+` → **`SOLO_REPLICACION_EXPLORATORIA`**.
9. Ningún rechazo, con `POTENCIA_F1`, `CONTROLES_OK` y al menos uno de `POTENCIA_F2_LOTE` / `POTENCIA_F2_ARCHIVO` → **`NEGATIVO_CON_POTENCIA_VERIFICADA`**. El alcance queda limitado explícitamente a los niveles, longitudes y tipos (exacta / con ruido) con potencia $\ge 0.50$.
10. En otro caso → **`SIN_POTENCIA`**, indicando qué criterio de §6.3.8 falló.

**Reglas de lectura obligatorias:**
- Ninguna potencia insuficiente invalida un positivo calibrado. La potencia solo condiciona los negativos (nodos 9–10).
- `F1a+` solo autoriza «similitud asociada al archivo»; la lectura administrativa exige el secundario (i) en `LOTE` (§4.1).
- `F1b+` es la única vía para afirmar «censo actualizado» **en agregado**. A nivel de par, la afirmación requiere `PLANTILLA_ACTUALIZADA` (§5.5) **y** la inspección (§8).
- Las banderas `SENSIBLE_A_EXPOSICION`, `DEPENDE_DE_ARCHIVO_MOTIVADOR`, `DEPENDE_DE_PACHACAMAC` y `SOLO_BH` acompañan siempre al veredicto en el resumen ejecutivo.

---

## 8. Plan de inspección física y arqueológica de los sobrevivientes

Se aplica a todo par de clase 9–10, a los `REPLICACION_P07` que alcanzan su umbral y a un **conjunto de contraste**: por cada sobreviviente, dos pares intra-archivo no significativos de la misma unidad de archivo con longitud comparable, elegidos con la semilla `20261203`.

1. **Ficha cuerda a cuerda** (`fichas/<par>.md`): tabla alineada con orden, grupo, posición en el grupo, color (`color` y `color_base`), número y colores de subsidiarias, valor, tipo y posición de los nudos (columnas disponibles en `maestro_cuerdas.csv`), cuerdas superiores y marcadoras, huecos del alineamiento y discordancias.
2. **Criterios computacionales congelados (B13; sustituyen a la codificación ciega humana):** para cada sobreviviente y cada contraste se calculan y tabulan, con la misma ficha transparente:
   - fracción de posiciones alineadas con el mismo `color_base`;
   - concordancia de los límites de grupo (fracción de límites del tramo que coinciden tras el alineamiento);
   - número de subsidiarias por cuerda alineada y su concordancia;
   - `tasa_exacta_val`, $\rho_{\text{val}}$ y `cv_ratio`;
   - búsqueda automática de sumas cruzadas (una cuerda o grupo de un quipu igual a la suma de cuerdas del otro);
   - la diferencia de cada indicador entre sobrevivientes y contrastes se reporta con su distribución.
   La codificación humana queda **opcional y exploratoria**, y solo se hará si hay codificadores identificados con nombre; nunca sustituye a estos criterios.
3. **Metadatos de catálogo:** `museo`, `n_inventario`, `fuente_primaria`, `created_by`, `en_kfg`/`en_okr`/`en_databook` y `reconstruido_kfg`. Se busca cualquier indicio de doble transcripción del mismo objeto; si aparece, el par se reclasifica como `DUPLICADO_DE_CATALOGO` y se declara.
4. **Contraste con análisis previos del repositorio:** clave de formulario del archivo en `22_formularios/formularios.csv` (¿la plantilla coincide con un tipo `P`/`Cf`/`Cg` confirmado?), sumas cruzadas en `13_sistema_incahuasi/agregados_hallazgos.csv`, copias en `14_copias` y sumas iguales en `41_auditoria_equal_sums` (si su resultado está sellado).
5. **Literatura:** contraste con los modelos de contabilidad jerárquica de Puruchuco (Urton y Brezine 2005) y del archivo de Incahuasi (Urton y Chu 2015), así como con los antecedentes de copias de Chirinos (2010). Cada cita se verifica contra la copia disponible en `referencias/` o en el repositorio de trabajo **antes** de incluirla en el informe; si no hay fuente a la mano, la cita se elimina, no se matiza.
6. **Inspección física (propuesta, fuera del alcance computacional):** para los pares `NUEVO_ESTRICTO` con clase `PLANTILLA_ACTUALIZADA`, se redactará una solicitud de fotografías o de revisión al museo depositario, que solo se enviará con aprobación explícita del responsable del proyecto. Puntos a verificar: secuencia de colores, ataduras de grupo, torsión y dirección de los nudos, y estado de conservación de las cuerdas con discordancias.

---

## 9. Salidas, reporte y desviaciones

- **Scripts:** `00_definir_archivos.py`, `01_B6b_diagnostico_y_senuelos.py`, `02_B7b_potencia.py`, `03_ejecutar_F1.py`, `04_ejecutar_F2.py` y `05_clasificar_e_inspeccionar.py`, en `analisis/42_plantillas_intra_archivo/`, con trazas literales en `trazas/`.
- **Salidas mínimas:** `pares_P07b.csv` (todos los pares de F2 con etiquetas, `p_forzado_1`, $D_{\text{quipu}}$, nivel, cohorte, $z$, $p$ por nulo, $q$ BH y BY ponderados), `pares_no_rechazables_N2_P07b.csv`, `F1.json` (estadísticos, distribuciones nulas resumidas, robustez), `B6b.json` + `B6b_falsos_positivos.csv`, `B7b.json`, `clasificacion_P07b.csv`, `fichas/` e `informe.md` con el veredicto del árbol §7 en la primera línea del dictamen.
- **Reporte completo:** se publican todos los pares de F2 con $p \le 10^{-3}$, sean o no significativos, separados por etiqueta, además de todos los `p_forzado_1` con sus $p$ reales (replicación).
- **Desviaciones:** toda desviación se declara en `informe.md` con número, motivo, momento (antes o después de ver datos reales) y efecto estimado. Ninguna desviación posterior a `E2` puede cambiar umbrales, pesos, denominadores, nulos ni el árbol §7.

### 9.1 Presupuesto de cómputo y escalera congelada (B12)

- Presupuesto previsto (estimación del equipo rojo con ~3×10³ celdas por alineamiento en A y 1–2×10⁹ celdas/s en 8 núcleos; no medido): ≈10⁹ alineamientos en total, 25–45 min.
- **Antes de E1** se mide el rendimiento con un micro-benchmark de 10⁵ alineamientos reales de Cohorte A (registrado en `trazas/`). Si el tiempo proyectado de E1 + E2 supera 60 min, se aplica **en este orden** y solo hasta quedar por debajo: (1) receptores de las celdas decisivas de `B7b` 100 → 50; (2) réplicas de estandarización de F2, `B6b` y `B7b` 500 → 200. **Nada más puede cambiar.** El escalón aplicado se declara en `informe.md`.

---

## Anexo A — Archivos, procedencias y denominadores congelados (generado por `E0`)

Transcripción literal de `analisis/42_plantillas_intra_archivo/anexo_A_E0.md`, generado por `00_definir_archivos.py` (v1.1). La lista literal y completa de lotes con sus miembros está en A.1.5 y, con todas las columnas, en `archivos_P07b.csv` (hash en §0.2).

### A.0 Ablación de denominadores (B5): referencia → E0 v1.0 → v1.1

Cada fila añade un cambio a la anterior (pares intra-archivo elegibles; la fila 3 reproduce exactamente E0 v1.0, comprobado con `assert`).

| Paso | $m_A^{\text{LOTE}}$ | $m_A^{\text{PROC}}$ | $m_A$ | $m_B^{\text{LOTE}}$ | $m_B^{\text{PROC}}$ | $m_B$ | $m_{F2}$ | lotes R2 | proc. R3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Referencia §1.5 v1.0 (≈) | 323 | 2,002 | 2,325 | 216 | 2,181 | 2,397 | 4,722 | ≈101 lotes | ≈39 |
| 0 `archivos.py` (sin [E2], sin [E4], sin dedup.) | 468 | 1,971 | 2,439 | 293 | 2,153 | 2,446 | 4,885 | 89 | 40 |
| 1 + [E2] números compuestos | 343 | 2,027 | 2,370 | 172 | 2,212 | 2,384 | 4,754 | 93 | 40 |
| 2 + [E4] exclusiones R3 de v1.0 | 343 | 1,638 | 1,981 | 172 | 2,043 | 2,215 | 4,196 | 93 | 37 |
| 3 + deduplicación v1.0 (= E0 v1.0) | 341 | 1,638 | 1,979 | 172 | 2,043 | 2,215 | 4,194 | 93 | 37 |
| 4 + R2 museo canónico (R2 rec.) | 379 | 1,627 | 2,006 | 190 | 2,041 | 2,231 | 4,237 | 98 | 37 |
| 5 + [E5] inventario ordinal (B1) | 235 | 1,663 | 1,898 | 117 | 2,069 | 2,186 | 4,084 | 88 | 37 |
| 6 + R3 v1.1 (B3: R3.6–R3.9, clave por componentes) | 235 | 1,658 | 1,893 | 117 | 2,120 | 2,237 | 4,130 | 88 | 28 |
| 7 + deduplicación v1.1 (B2) | 237 | 1,658 | 1,895 | 117 | 2,120 | 2,237 | 4,132 | 88 | 28 |
| 8 + filtro de Tarone N2 (B8) = vinculante v1.1 | 233 | 1,658 | 1,891 | 117 | 2,120 | 2,237 | 4,128 | 88 | 28 |

La referencia de v1.0 se midió con `MUSEUM_NUM` de `khipu.db` y sobre el subconjunto de `archivos.py`; el paso 0 usa `n_inventario` sobre los 689 quipus ([E1]), por eso no coincide exactamente con ella.

### A.1 Lotes `ARCH_LOTE` (R1 + R2)

- Total `ARCH_LOTE`: **111** (`R1 conjunto`: 23; `R2 museo_consecutivo`: 88).

#### A.1.1 Diferencias `[E1]` (`n_inventario` frente a `khipu.db MUSEUM_NUM`, R9)

4 diferencias sobre 599 quipus emparejados por `okr_num`:

| `kh_id` | `kfg_id` | museo | `n_inventario` (usado) | `MUSEUM_NUM` |
|---|---|---|---|---|
| KH0015 | AS014 | British Museum | `Am1907,0319.286` | `` |
| KH0224 | AS206 | Museum of Culture History, University of California, Los Angeles | `None` | `None` |
| KH0237 | UR001 | Centro Mallqui, Leymebamba, Amazonas | `INC/LDC 108, LC1947.TEQ` | `"INC/LDC 108, LC1947.TEQ"` |
| KH0444 | UR206 | Ethnologisches Museum, Berlin, Germany | `47114 C, c` | `"47114 C, c"` |

#### A.1.2 Museo canónico (R2): sinónimos fusionados y no fusionados

- `ethnologisches museum berlin` ← `Museum für Völkerkunde, Berlin` (96); `Ethnologisches Museum, Berlin, Germany` (58); `Ethnologisches Museum` (1)
- `mnaahp pueblo libre` ← `Museo Nacional de Arqueología, Antropología e Historia del Perú` (21); `Museo Nacional de Arqueología, Antropología e Historia de Perú` (3); `Museo Nacional de Arqueología, Antropología, e Historia del Perú` (2); `Museo Nacional de Arqueologia, Antropologia e Historia del Peru` (5); `Museo Nacional de Arqueologia, Anthropologia e Historia del Peru` (6); `Museo Nacional de Arqueologia, Anthropologia e Histora del Peru` (1); `Museo Nacional de Arqueologia, Antropologia e Historia Nacional del Peru` (1); `Museo Nacion de Arqueologia, Anthropologia e Historia del Peru` (1); `Museo Nacional de Historia, Archaeología y Antropología de Perú` (1); `Museo Nac., Pueblo Libre` (14)
- `proyecto incahuasi` ← `Proyecto Incahuasi` (48); `Projecto Incahuasi` (1); `Proyecto Inahuasi` (1); `Proyecto Incahausi` (1); `Projecto Arqueologico Incahuasi` (1)
- `musee du quai branly` ← `Musee Quai Branly` (1); `Musee Quai Branly, Paris, France` (6); `Musee de l Homme, Paris, France` (9)
- `banco central de reserva del peru` ← `Banco Central de la Reserva` (5); `Banco Central de la Reserva del Peru` (1); `Museo Central - Banco Central de Reserva` (1)
- `british museum` ← `British Museum` (1); `The British Museum` (3)
- `museo amano` ← `Museo Amano` (1); `Museo Amano, Lima, Peru` (4)
- `landesmuseum hannover` ← `Landesmuseum Hannover` (1); `Niedersächsische Landesmuseum, Hanover, West Germany` (4)
- `markk hamburg` ← `Museum Fur Volkerkunde, Hamburg, Germany` (2); `Museum am Rothenbaum, Kulturen und Kunste der Welt (MARKK), Hamburg. Formerly Museum fur Volkerkunde` (1)
- `phoebe hearst museum berkeley` ← `Lowie Museum, University of California, Berkeley` (5); `Phoebe Hearst Museum of Anthropology` (2)
- `coleccion privada anna maria soldi` ← `Private Collection: Anna Maria Soldi` (2); `owner Ana Maria Soldi, Lima, Peru` (1)
- **No fusionados (declarado):** `Museo Nacional, Lima, Peru` (ambiguo (puede ser el antiguo Museo Nacional o el MNAAHP); numeración `17/5xx` propia); `Museo de Ica, Ica, Peru` (ambiguo frente a `Museo Regional de Ica`; numeración ordinal distinta); `On loan to Ica Museum` (préstamo; institución depositaria no identificable con certeza); `Museum Fur Volkerkunde, Munich, W. Germany` (institución distinta (Múnich)); `Museum fur Volkerkunde, Leipzig` (institución distinta (Leipzig)); `Museum fur Volkerkunde, Vienna` (institución distinta (Viena))

#### A.1.3 Regla `[E5]` — inventario ordinal de colección (B1)

Inventario ordinal: sin prefijo (`#` y `No.` no cuentan como prefijo), un solo componente numérico y valor ≤ max(50, 2·n_M). Si ≥ 50% de los inventarios parseables del museo son ordinales, R2 no se aplica al museo.

| Museo canónico | n_M parseables | ordinales | fracción | tope | `[E5]` |
|---|---:|---:|---:|---:|---|
| `coleccion privada anna maria soldi` | 1 | 1 | 1.00 | 50 | no |
| `museo de ica ica peru` | 6 | 6 | 1.00 | 50 | **ACTIVA** |
| `museo larco` | 5 | 5 | 1.00 | 50 | **ACTIVA** |
| `o nunez del prado cuzco` | 11 | 11 | 1.00 | 50 | **ACTIVA** |
| `owner leo j harris st paul minnesota` | 1 | 1 | 1.00 | 50 | no |
| `owner percy dauelsberg arica chile` | 2 | 2 | 1.00 | 50 | **ACTIVA** |
| `museo temple radicati` | 25 | 24 | 0.96 | 50 | **ACTIVA** |
| `puruchuco museum` | 21 | 19 | 0.90 | 50 | **ACTIVA** |
| `museo nacional lima peru` | 7 | 1 | 0.14 | 50 | no |
| `phoebe hearst museum berkeley` | 7 | 1 | 0.14 | 50 | no |
| `museum fur volkerkunde munich w germany` | 12 | 1 | 0.08 | 50 | no |

(Se listan solo los museos con al menos un inventario ordinal; los demás tienen fracción 0.)

Lotes R2 disueltos por `[E5]` (sin `[E5]` existirían):
- `museo de ica ica peru`: `museo_consecutivo:KH0063+KH0068` (n=2): KH0063/UR1052:6, KH0068/UR1057:7
- `museo de ica ica peru`: `museo_consecutivo:KH0064+KH0065+KH0066+KH0069` (n=4): KH0064/UR1053:2, KH0065/AS054:3, KH0066/AS055:4A, KH0069/UR1058:1
- `museo larco`: `museo_consecutivo:KH0275+KH0276+KH0277+KH0278+KH0279` (n=5): KH0275/UR045:#1, KH0276/UR046:#2, KH0277/UR047:#3, KH0278/UR048:#4, KH0279/UR049:#5
- `museo temple radicati`: `museo_consecutivo:KH0322+KH0323+KH0324+KH0325+KH0326+KH0327+KH0328+KH0330` (n=24): KH0322/UR086:12, KH0323/UR087:6, KH0324/UR088:1, KH0325/UR089:5, KH0326/UR090:3, KH0327/UR091:2, KH0328/UR092:4, KH0330/UR094:13, KH0331/UR095:21, KH0332/UR096:11, KH0333/UR097:9, KH0334/UR098:16, KH0335/UR099:17, KH0336/UR100:18, KH0337/UR101:19, KH0338/UR102:7, KH0339/UR103:8, KH0340/UR104:9A, KH0341/UR105:22, KH0342/UR106:20, KH0343/UR107:15, KH0344/UR108:23, KH0345/UR109:14, KH0347/UR111:10
- `o nunez del prado cuzco`: `museo_consecutivo:KH0070+KH0071+KH0072+KH0073+KH0074+KH0075+KH0076+KH0079` (n=8): KH0070/AS059:5B, KH0071/AS060:6B, KH0072/AS061_MA036:8B, KH0073/AS062:4B, KH0074/AS063:7B, KH0075/AS063B:7B, KH0076/AS064:3B, KH0079/AS066:2a
- `o nunez del prado cuzco`: `museo_consecutivo:KH0077+KH0078` (n=2): KH0077/AS065:11B, KH0078/AS065B:10B
- `puruchuco museum`: `museo_consecutivo:KH0297+KH0298+KH0302+KH0303+KH0305+KH0314` (n=6): KH0297/UR060:1 Tex 641 Rt 639, KH0298/UR061:1c Tex 641 Rt 639, KH0302/UR065:3c Tex 639 Rt 637, KH0303/UR066:4a, KH0305/UR068:2, KH0314/UR077:4c
- `puruchuco museum`: `museo_consecutivo:KH0299+KH0309+KH0312+KH0313+KH0316+KH0317+KH0319` (n=7): KH0299/UR062:20, KH0309/UR072:18 Tex 641 Rt 639, KH0312/UR075:19, KH0313/UR076:21, KH0316/UR079:22, KH0317/UR080:23, KH0319/UR082:17
- `puruchuco museum`: `museo_consecutivo:KH0307+KH0308` (n=2): KH0307/UR070:6 Tex 641 Rt 639, KH0308/UR071:7 Tex 641 Rt 639
- `puruchuco museum`: `museo_consecutivo:KH0315+KH0318` (n=2): KH0315/UR078:25, KH0318/UR081:26

Pares elegibles (no duplicados) que cambian de nivel por `[E5]`: cohorte A LOTE→INTER: **111**, cohorte A LOTE→PROC: **33**, cohorte B LOTE→INTER: **48**, cohorte B LOTE→PROC: **25**.

#### A.1.4 Alarmas `[E3]` (lotes R2 con > 8 miembros, R7)

- `museo_consecutivo:KH0653+KH0654+KH0655+KH0656+KH0657+KH0658+KH0659+KH0660` (n=11): museos=['Sitio arqueológico Huacones-Vilcahuasi']; inventarios: `KH0653:789`, `KH0654:788`, `KH0655:792`, `KH0656:785`, `KH0657:787`, `KH0658:791`, `KH0659:783`, `KH0660:790`, `KH0661:786`, `KH0662:784`, `KH0663:782`
- `museo_consecutivo:KH0016+KH0017+KH0018+KH0019+KH0020+KH0021+KH0025+KH0027` (n=10): museos=['University Museum, University of Pennsylvania']; inventarios: `KH0016:SA4035`, `KH0017:SA4032`, `KH0018:SA4029`, `KH0019:SA4034`, `KH0020:SA4033`, `KH0021:SA4034`, `KH0025:SA4036`, `KH0027:SA4030`, `KH0028:SA4030`, `KH0030:SA4031`

#### A.1.5 Lista literal de lotes (miembros `kh_id/kfg_id: n_inventario`)

- `museo_consecutivo:KH0653+KH0654+KH0655+KH0656+KH0657+KH0658+KH0659+KH0660` (n=11; museo: sitio arqueologico huacones vilcahuasi): KH0653/nan: 789, KH0654/nan: 788, KH0655/nan: 792, KH0656/nan: 785, KH0657/nan: 787, KH0658/nan: 791, KH0659/nan: 783, KH0660/nan: 790, KH0661/nan: 786, KH0662/nan: 784, KH0663/nan: 782
- `museo_consecutivo:KH0016+KH0017+KH0018+KH0019+KH0020+KH0021+KH0025+KH0027` (n=10; museo: university museum university of pennsylvania): KH0016/AS015: SA4035, KH0017/AS016: SA4032, KH0018/AS017: SA4029, KH0019/AS018: SA4034, KH0020/AS019: SA4033, KH0021/AS020: SA4034, KH0025/AS024: SA4036, KH0027/AS026A: SA4030, KH0028/AS026B: SA4030, KH0030/AS028: SA4031
- `museo_consecutivo:KH0151+KH0181+KH0441+KH0442+KH0443+KH0458+KH0460+KH0486` (n=8; museo: ethnologisches museum berlin): KH0151/UR1135: VA47115, KH0181/AS164: VA47113, KH0441/UR203: VA47114c(A), KH0442/UR204: VA47114c(B), KH0443/UR205: VA47114c(C), KH0458/UR220: VA47114b, KH0460/UR222: VA 47114 d, KH0486/UR250: VA 47112
- `conjunto:UR1033` (n=7; museo: peabody museum harvard university): KH0035/UR1033A: 41.52.30/293B, KH0036/UR1033B: 41.52.30/293B, KH0037/UR1033C: 41.52.30/293B, KH0038/UR1033D: 41.52.30/293B, KH0039/UR1033E: 41.52.30/293B, KH0040/UR1033F: 41.52.30/293B, KH0041/UR1033G: 41.52.30/293B
- `museo_consecutivo:KH0035+KH0036+KH0037+KH0038+KH0039+KH0040+KH0041` (n=7; museo: peabody museum harvard university): KH0035/UR1033A: 41.52.30/293B, KH0036/UR1033B: 41.52.30/293B, KH0037/UR1033C: 41.52.30/293B, KH0038/UR1033D: 41.52.30/293B, KH0039/UR1033E: 41.52.30/293B, KH0040/UR1033F: 41.52.30/293B, KH0041/UR1033G: 41.52.30/293B
- `museo_consecutivo:KH0087+KH0088+KH0089+KH0090+KH0091+KH0092+KH0093` (n=7; museo: musee du quai branly): KH0087/AS074: 64.19.1.7, KH0088/AS075: 64.19.1.5, KH0089/AS076: 64.19.1.4, KH0090/AS077: 64.19.1.3, KH0091/AS078: 64.19.1.2, KH0092/AS079: 64.19.1.6, KH0093/AS080: 64.19.1.8
- `museo_consecutivo:KH0209+KH0210+KH0211+KH0212+KH0213+KH0214+KH0412` (n=7; museo: american museum of natural history ny): KH0209/AS191: 41.2/6698, KH0210/AS192: 41.2/6701, KH0211/AS193: 41.2/6700, KH0212/AS194: 41.2/6702, KH0213/AS195: 41.2/6703, KH0214/AS196: 41.2/6697, KH0412/UR173: 41.2/6699
- `museo_consecutivo:KH0491+KH0492+KH0493+KH0494+KH0495+KH0496+KH0497` (n=7; museo: proyecto incahuasi): KH0491/UR255: 9228-13, KH0492/UR256: 9228-13, KH0493/UR257: 9228-13, KH0494/UR258: 9228-13, KH0495/UR259: 9228-13A, KH0496/UR260: 9228-13B, KH0497/UR261: 9228-13C
- `museo_consecutivo:KH0537+KH0538+KH0539+KH0540+KH0541+KH0542+KH0543` (n=7; museo: museo de sitio de pachacamac): KH0537/HP005: MSP 1391/RN 43372, KH0538/HP006: MSP 1392/RN 43373, KH0539/HP007: MSP 1393/RN 43374, KH0540/HP008: MSP 1394/RN 43375, KH0541/HP009: MSP 1395/RN 43376, KH0542/HP010: MSP 1396/RN 43377, KH0543/HP011: MSP 1397/RN 43378
- `museo_consecutivo:KH0120+KH0121+KH0138+KH0139+KH0148+KH0149` (n=6; museo: ethnologisches museum berlin): KH0120/UR1106: VA24370(A), KH0121/UR1107: VA24370(B), KH0138/UR1124: VA24371, KH0139/nan: VA24371, KH0148/AS132: VA24369 A, KH0149/AS133: VA24369 B
- `museo_consecutivo:KH0577+KH0578+KH0579+KH0580+KH0581+KH0582` (n=6; museo: mnaahp pueblo libre): KH0577/HP047: MNAAHP 5722, KH0578/HP048: MNAAHP 5723, KH0579/HP049: MNAAHP 5724, KH0580/HP050: MNAAHP 5725, KH0581/HP051_A: MNAAHP 5726 A, KH0582/HP051_B: MNAAHP 5726 B
- `conjunto:UR053` (n=5; museo: banco central de reserva del peru): KH0283/UR053A: ATE 3517, KH0284/UR053B: ATE 3517, KH0285/UR053C: ATE 3517, KH0286/UR053D: ATE 3517, KH0287/UR053E: ATE 3517
- `museo_consecutivo:KH0283+KH0284+KH0285+KH0286+KH0287` (n=5; museo: banco central de reserva del peru): KH0283/UR053A: ATE 3517, KH0284/UR053B: ATE 3517, KH0285/UR053C: ATE 3517, KH0286/UR053D: ATE 3517, KH0287/UR053E: ATE 3517
- `museo_consecutivo:KH0478+KH0479+KH0480+KH0481+KH0482` (n=5; museo: ethnologisches museum berlin): KH0478/UR242: VA42607(A), KH0479/UR243: VA42607(B), KH0480/UR244: VA42607(C), KH0481/UR245: VA42607(D), KH0482/UR246: VA 42607 d
- `museo_consecutivo:KH0525+KH0526+KH0527+KH0528+KH0530` (n=5; museo: mnaahp pueblo libre): KH0525/UR287: 36223A, KH0526/UR288: 36223B, KH0527/UR289: 36225, KH0528/UR290: 36224, KH0530/UR292A: 36226
- `conjunto:UR117` (n=4; museo: museum of worldculture goteborg sweden): KH0354/UR117A: 32.7.3, KH0355/UR117B: 32.7.3, KH0356/UR117C: 32.7.3, KH0357/UR117D: 32.7.3
- `museo_consecutivo:KH0022+KH0024+KH0026+KH0029` (n=4; museo: university museum university of pennsylvania): KH0022/AS021: SA4040, KH0024/AS023: SA4038, KH0026/AS025: SA4041, KH0029/AS027: SA4039
- `museo_consecutivo:KH0043+KH0044+KH0045+KH0046` (n=4; museo: brooklyn museum): KH0043/AS35A: X591a, KH0044/AS35B: X591a, KH0045/AS035C: X591a, KH0046/AS035D: X591a
- `museo_consecutivo:KH0100+KH0105+KH0106+KH0107` (n=4; museo: museum fur volkerkunde munich w germany): KH0100/UR1087: G3304, KH0105/AS092: G3306, KH0106/AS093: G3305A, KH0107/AS094: G3305B
- `museo_consecutivo:KH0117+KH0168+KH0183+KH0461` (n=4; museo: ethnologisches museum berlin): KH0117/UR1103: VA47078, KH0168/UR1152: VA47076, KH0183/UR1166: VA47079, KH0461/UR223: VA 47077
- `museo_consecutivo:KH0130+KH0157+KH0158+KH0196` (n=4; museo: ethnologisches museum berlin): KH0130/UR1116: VA47125, KH0157/UR1141: VA47124A, KH0158/AS142: VA47124B, KH0196/UR1179: VA47123
- `museo_consecutivo:KH0155+KH0174+KH0437+KH0438` (n=4; museo: ethnologisches museum berlin): KH0155/AS139: VA42598, KH0174/AS158: VA42599, KH0437/UR199: VA42597(A), KH0438/UR200: VA42597(B)
- `museo_consecutivo:KH0177+KH0178+KH0179+KH0188` (n=4; museo: ethnologisches museum berlin): KH0177/UR1161: VA47106A, KH0178/UR1162A: VA47106B, KH0179/UR1162B: VA47106B, KH0188/AS171: VA47105
- `museo_consecutivo:KH0219+KH0220+KH0221+KH0222` (n=4; museo: phoebe hearst museum berkeley): KH0219/AS201: TK 4/5419, KH0220/AS202: TK 4/5419, KH0221/AS203: TK 4/5419, KH0222/AS204: TK 4/5418
- `museo_consecutivo:KH0354+KH0355+KH0356+KH0357` (n=4; museo: museum of worldculture goteborg sweden): KH0354/UR117A: 32.7.3, KH0355/UR117B: 32.7.3, KH0356/UR117C: 32.7.3, KH0357/UR117D: 32.7.3
- `museo_consecutivo:KH0410+KH0411+KH0413+KH0414` (n=4; museo: american museum of natural history ny): KH0410/UR171: 41.2/6712, KH0411/UR172: 41.2/6711, KH0413/UR174: 41.2/6709, KH0414/UR175: 41.2/6710
- `museo_consecutivo:KH0545+KH0546+KH0547+KH0548` (n=4; museo: museo de sitio de pachacamac): KH0545/HP013: MSP 1403/RN 43384, KH0546/HP014: MSP 1404/RN 43385, KH0547/HP015: MSP 1405/RN 43386, KH0548/HP016: MSP 1406/RN 43387
- `museo_consecutivo:KH0554+KH0555+KH0556+KH0557` (n=4; museo: museo de sitio de pachacamac): KH0554/HP022: MSP 1417/RN 43398, KH0555/HP023: MSP 1418/RN 43399, KH0556/HP024: MSP 1419/RN 43400, KH0557/HP025: MSP 1420/RN 43401
- `conjunto:AS207` (n=3; museo: museum of science buffalo new york): KH0225/AS207A: C14459, KH0226/AS207B: C14459, KH0227/AS207C: C14459
- `conjunto:UR056` (n=3; museo: rijksmuseum fur volkerkunde leiden holland): KH0290/UR056A: 3344-1, KH0291/UR056B: 3344-1, KH0292/UR056C: 3344-1
- `conjunto:UR131` (n=3; museo: museo chileno de arte precolombino): KH0370/UR131A: 21163, KH0371/UR131B: 21163, KH0372/UR131C: 21163
- `museo_consecutivo:KH0102+KH0108+KH0109` (n=3; museo: museum fur volkerkunde munich w germany): KH0102/AS089: G3301, KH0108/UR1095: G3299, KH0109/UR1096: G3300
- `museo_consecutivo:KH0119+KH0141+KH0159` (n=3; museo: ethnologisches museum berlin): KH0119/UR1105: VA47097, KH0141/UR1126: VA47095, KH0159/UR1143: VA47096
- `museo_consecutivo:KH0127+KH0447+KH0448` (n=3; museo: ethnologisches museum berlin): KH0127/UR1113: VA16140, KH0447/UR209: VA16141(A), KH0448/UR210: VA16141(B)
- `museo_consecutivo:KH0134+KH0137+KH0457` (n=3; museo: ethnologisches museum berlin): KH0134/UR1120: VA47083, KH0137/UR1123: VA47085, KH0457/UR219: VA 47084
- `museo_consecutivo:KH0163+KH0164+KH0165` (n=3; museo: ethnologisches museum berlin): KH0163/UR1147: VA44866A, KH0164/UR1148: VA44866B, KH0165/UR1149: VA44866C
- `museo_consecutivo:KH0189+KH0190+KH0191` (n=3; museo: ethnologisches museum berlin): KH0189/AS172: VA16145(A), KH0190/AS173: VA16145(B), KH0191/AS174: VA16145 B
- `museo_consecutivo:KH0193+KH0194+KH0195` (n=3; museo: ethnologisches museum berlin): KH0193/UR1176: VA37859(A), KH0194/AS177: VA37859(B), KH0195/AS178: VA37859B
- `museo_consecutivo:KH0215+KH0408+KH0425` (n=3; museo: american museum of natural history ny): KH0215/AS197: 41.2/6997, KH0408/UR169: 41.2/6995, KH0425/UR187: 41.2/6996A
- `museo_consecutivo:KH0216+KH0218+KH0422` (n=3; museo: american museum of natural history ny): KH0216/AS198: 41.2/5786, KH0218/AS200: 41.2/5784, KH0422/UR184: 41.2/5785
- `museo_consecutivo:KH0225+KH0226+KH0227` (n=3; museo: museum of science buffalo new york): KH0225/AS207A: C14459, KH0226/AS207B: C14459, KH0227/AS207C: C14459
- `museo_consecutivo:KH0241+KH0243+KH0253` (n=3; museo: centro mallqui leymebamba amazonas): KH0241/UR005: CMA 480/LC1-109.2, KH0243/UR007: CMA 480/LC1-109.4, KH0253/UR017: CMA 480/LC1-109A
- `museo_consecutivo:KH0272+KH0273+KH0274` (n=3; museo: peabody museum harvard university): KH0272/UR040: 32.30.30/54, KH0273/UR041: 32.30.30/53(A), KH0274/UR042: 32.30.30/53a
- `museo_consecutivo:KH0290+KH0291+KH0292` (n=3; museo: rijksmuseum fur volkerkunde leiden holland): KH0290/UR056A: 3344-1, KH0291/UR056B: 3344-1, KH0292/UR056C: 3344-1
- `museo_consecutivo:KH0351+KH0363+KH0364` (n=3; museo: museum of worldculture goteborg sweden): KH0351/KH0350: 16.9.57, KH0363/UR123: 16.9.56, KH0364/UR124: 16.9.58
- `museo_consecutivo:KH0358+KH0359+KH0365` (n=3; museo: museum of worldculture goteborg sweden): KH0358/UR118: 31.37.2.b, KH0359/UR119: 31.37.2.a, KH0365/UR125: 31.37.2.c
- `museo_consecutivo:KH0366+KH0367+KH0368` (n=3; museo: museum of worldculture goteborg sweden): KH0366/UR127: 30.2.16.a, KH0367/UR128: 30.2.16c, KH0368/UR129: 30.2.16e
- `museo_consecutivo:KH0370+KH0371+KH0372` (n=3; museo: museo chileno de arte precolombino): KH0370/UR131A: 21163, KH0371/UR131B: 21163, KH0372/UR131C: 21163
- `museo_consecutivo:KH0405+KH0406+KH0407` (n=3; museo: american museum of natural history ny): KH0405/UR166: 41.0/1550, B/3453A, KH0406/UR167: 41.0/1550, KH0407/UR168: 41.0/1551
- `museo_consecutivo:KH0428+KH0429+KH0430` (n=3; museo: musee du quai branly): KH0428/UR190: 71.1887.9.14, KH0429/UR191: 71.1887.9.16, KH0430/UR192: 71.1887.9.15
- `museo_consecutivo:KH0450+KH0451+KH0452` (n=3; museo: ethnologisches museum berlin): KH0450/UR212: VA42508(A), KH0451/UR213: VA42508(B), KH0452/UR214: VA42508 b*
- `museo_consecutivo:KH0463+KH0464+KH0465` (n=3; museo: ethnologisches museum berlin): KH0463/UR226: VA44677a(A), KH0464/UR227: VA44677a(B), KH0465/UR228: VA 44677 a(b)
- `museo_consecutivo:KH0468+KH0469+KH0470` (n=3; museo: ethnologisches museum berlin): KH0468/UR231: VA63038(A), KH0469/UR232: VA63038(B), KH0470/UR233: VA 63038 b
- `museo_consecutivo:KH0502+KH0506+KH0507` (n=3; museo: proyecto incahuasi): KH0502/UR266: 13829, KH0506/UR269: 13828, KH0507/UR270: 13830
- `museo_consecutivo:KH0520+KH0521+KH0522` (n=3; museo: mnaahp pueblo libre): KH0520/UR282: 35268A, KH0521/UR283: 35268B, KH0522/UR284: 35269
- `museo_consecutivo:KH0551+KH0552+KH0553` (n=3; museo: museo de sitio de pachacamac): KH0551/HP019: MSP 1412/RN 43393, KH0552/HP020: MSP 1413/RN 43394, KH0553/HP021: MSP 1414/RN 43395
- `museo_consecutivo:KH0558+KH0559+KH0560` (n=3; museo: museo de sitio de pachacamac): KH0558/HP026: MSP 1422/RN 43403, KH0559/HP027: MSP 1422/RN 43404, KH0560/HP028: MSP 1423/RN 43404
- `museo_consecutivo:KH0561+KH0562+KH0563` (n=3; museo: museo de sitio de pachacamac): KH0561/HP029: MSP 1425A/RN 43406, KH0562/HP030: MSP 1425B/RN 43406, KH0563/HP031: MSP 1426/RN 43407
- `museo_consecutivo:KH0574+KH0575+KH0576` (n=3; museo: mnaahp pueblo libre): KH0574/HP045: MNAAHP 5719, KH0575/HP046_A: MNAAHP 5720 A, KH0576/HP046_B: MNAAHP 5720 B
- `museo_consecutivo:KH0633+KH0634+KH0635` (n=3; museo: british museum): KH0633/nan: Am1937,0213.84, KH0634/nan: Am1937,0213.84, KH0635/nan: Am1937,0213.84
- `conjunto:AS026` (n=2; museo: university museum university of pennsylvania): KH0027/AS026A: SA4030, KH0028/AS026B: SA4030
- `conjunto:AS035` (n=2; museo: brooklyn museum): KH0045/AS035C: X591a, KH0046/AS035D: X591a
- `conjunto:AS063` (n=2; museo: o nunez del prado cuzco): KH0074/AS063: 7B, KH0075/AS063B: 7B
- `conjunto:AS065` (n=2; museo: o nunez del prado cuzco): KH0077/AS065: 11B, KH0078/AS065B: 10B
- `conjunto:AS101` (n=2; museo: ethnologisches museum berlin): AS101 - Part 1/AS101_Part_1: nan, AS101 - Part 2/AS101_Part_2: nan
- `conjunto:AS182` (n=2; museo: ethnologisches museum berlin): KH0199/AS182: unnumbered, KH0200/AS182B: unnumbered
- `conjunto:AS215` (n=2; museo: hood museum of art dartmouth college hanover new hampshire): KH0235/AS215: 55-32-13302, KH0236/AS215F: 55-32-13302
- `conjunto:AS35` (n=2; museo: brooklyn museum): KH0043/AS35A: X591a, KH0044/AS35B: X591a
- `conjunto:HP046` (n=2; museo: mnaahp pueblo libre): KH0575/HP046_A: MNAAHP 5720 A, KH0576/HP046_B: MNAAHP 5720 B
- `conjunto:HP051` (n=2; museo: mnaahp pueblo libre): KH0581/HP051_A: MNAAHP 5726 A, KH0582/HP051_B: MNAAHP 5726 B
- `conjunto:UR058` (n=2; museo: museo arqueologico san miguel de azapa masma arica chile): KH0294/UR058A: 23284 (A), KH0295/UR058B: 23284 (B)
- `conjunto:UR1124` (n=2; museo: ethnologisches museum berlin): KH0138/UR1124: VA24371, UR1124 Detail 1/UR1124_Detail_1: nan
- `conjunto:UR116` (n=2; museo: museum of worldculture goteborg sweden): KH0352/UR116A: 1929.26.0157a-b, KH0353/UR116B: 1929.26.0157a-b
- `conjunto:UR1162` (n=2; museo: ethnologisches museum berlin): KH0178/UR1162A: VA47106B, KH0179/UR1162B: VA47106B
- `conjunto:UR267` (n=2; museo: proyecto incahuasi): KH0503/UR267A: 13092, KH0504/UR267B: 13092
- `conjunto:UR273` (n=2; museo: proyecto incahuasi): KH0510/UR273A: 13831-2014, KH0511/UR273B: 13831-2014
- `conjunto:UR274` (n=2; museo: proyecto incahuasi): KH0512/UR274A: 13832-2014, KH0513/UR274B: 13832-2014
- `museo_consecutivo:KH0012+KH0014` (n=2; museo: landesmuseum hannover): KH0012/AS011: 10087, KH0014/AS013: 10086
- `museo_consecutivo:KH0047+KH0048` (n=2; museo: museo jijon y caamano pontificia universidad catolica del ecuador quito ecuador): KH0047/AS036: P501A, KH0048/AS037: P501B
- `museo_consecutivo:KH0059+KH0060` (n=2; museo: museo amano): KH0059/AS048: R2700, KH0060/UR1049: R2699
- `museo_consecutivo:KH0094+KH0095` (n=2; museo: musee du quai branly): KH0094/AS081: 64.19.2, KH0095/AS082: 64.19.3
- `museo_consecutivo:KH0110+KH0187` (n=2; museo: ethnologisches museum berlin): KH0110/UR1097: VA42553, KH0187/AS170: VA42554
- `museo_consecutivo:KH0112+KH0118` (n=2; museo: ethnologisches museum berlin): KH0112/UR1099: VA42526, KH0118/UR1104: VA42527
- `museo_consecutivo:KH0113+KH0123` (n=2; museo: ethnologisches museum berlin): KH0113/UR1100: VA47070, KH0123/UR1109: VA47069
- `museo_consecutivo:KH0124+KH0125` (n=2; museo: ethnologisches museum berlin): KH0124/AS110: VA42605 A, KH0125/AS111: VA42605 B
- `museo_consecutivo:KH0142+KH0143` (n=2; museo: ethnologisches museum berlin): KH0142/UR1127: VA63042(A), KH0143/AS128: VA63042(B)
- `museo_consecutivo:KH0152+KH0156` (n=2; museo: ethnologisches museum berlin): KH0152/UR1136: VA16635, KH0156/UR1140: VA16636
- `museo_consecutivo:KH0160+KH0182` (n=2; museo: ethnologisches museum berlin): KH0160/UR1144: VA42564, KH0182/UR1165: VA42563
- `museo_consecutivo:KH0175+KH0176` (n=2; museo: ethnologisches museum berlin): KH0175/AS159: VA16138 A, KH0176/AS160: VA16138 B
- `museo_consecutivo:KH0197+KH0198` (n=2; museo: ethnologisches museum berlin): KH0197/UR1180: VA66832, KH0198/KH0197: VA 66832
- `museo_consecutivo:KH0205+KH0206` (n=2; museo: ethnologisches museum berlin): KH0205/AS187: VA43333A, KH0206/AS188: VA43333B
- `museo_consecutivo:KH0208+KH0409` (n=2; museo: american museum of natural history ny): KH0208/nan: 41.2/6714, KH0409/UR170: 41.2/6715
- `museo_consecutivo:KH0223+KH0265` (n=2; museo: phoebe hearst museum berkeley): KH0223/AS205: TM 4/5446, KH0265/UR032: TM 4/5446
- `museo_consecutivo:KH0235+KH0236` (n=2; museo: hood museum of art dartmouth college hanover new hampshire): KH0235/AS215: 55-32-13302, KH0236/AS215F: 55-32-13302
- `museo_consecutivo:KH0294+KH0295` (n=2; museo: museo arqueologico san miguel de azapa masma arica chile): KH0294/UR058A: 23284 (A), KH0295/UR058B: 23284 (B)
- `museo_consecutivo:KH0352+KH0353` (n=2; museo: museum of worldculture goteborg sweden): KH0352/UR116A: 1929.26.0157a-b, KH0353/UR116B: 1929.26.0157a-b
- `museo_consecutivo:KH0360+KH0362` (n=2; museo: museum of worldculture goteborg sweden): KH0360/UR120: 1938.45.0229, KH0362/UR122: 1938.45.0228
- `museo_consecutivo:KH0433+KH0436` (n=2; museo: ethnologisches museum berlin): KH0433/UR195: 63040, KH0436/UR198: 63039
- `museo_consecutivo:KH0466+KH0474` (n=2; museo: ethnologisches museum berlin): KH0466/UR229: VA 47092, KH0474/UR238: VA 47093
- `museo_consecutivo:KH0484+KH0485` (n=2; museo: ethnologisches museum berlin): KH0484/UR248: VA42578i28, KH0485/UR249: VA 42578
- `museo_consecutivo:KH0500+KH0501` (n=2; museo: proyecto incahuasi): KH0500/UR264: 12703-2014, KH0501/UR265: 12703-2014
- `museo_consecutivo:KH0503+KH0504` (n=2; museo: proyecto incahuasi): KH0503/UR267A: 13092, KH0504/UR267B: 13092
- `museo_consecutivo:KH0510+KH0511` (n=2; museo: proyecto incahuasi): KH0510/UR273A: 13831-2014, KH0511/UR273B: 13831-2014
- `museo_consecutivo:KH0512+KH0513` (n=2; museo: proyecto incahuasi): KH0512/UR274A: 13832-2014, KH0513/UR274B: 13832-2014
- `museo_consecutivo:KH0523+KH0524` (n=2; museo: mnaahp pueblo libre): KH0523/UR285: 36212, KH0524/UR286: 36213
- `museo_consecutivo:KH0531+KH0532` (n=2; museo: mnaahp pueblo libre): KH0531/UR293: 36216, KH0532/UR294: 36217
- `museo_consecutivo:KH0533+KH0534` (n=2; museo: museo de sitio de pachacamac): KH0533/HP001: MSP 1385A/RN 43366, KH0534/HP002: MSP 1385B/RN 43366
- `museo_consecutivo:KH0535+KH0536` (n=2; museo: museo de sitio de pachacamac): KH0535/HP003: MSP 1389/RN 43370, KH0536/HP004: MSP 1389/RN 43367
- `museo_consecutivo:KH0549+KH0550` (n=2; museo: museo de sitio de pachacamac): KH0549/HP017: MSP 1409/RN 43390, KH0550/HP018: MSP 1410/RN 43391
- `museo_consecutivo:KH0567+KH0569` (n=2; museo: mnaahp pueblo libre): KH0567/HP037: MNAAHP 4202, KH0569/HP039: MNAAHP 4203
- `museo_consecutivo:KH0674+KH0675` (n=2; museo: dumbarton oaks): KH0674/nan: PC.WBC.2016.072, KH0675/nan: PC.WBC.2016.071

### A.2 Procedencias `R3` incluidas y excluidas (B3)

**Incluidas (28 archivos de procedencia, clave = conjunto de componentes con topónimo):**

- `pachacamac` (n=91) ← `Pachacamac`; `Peru, Fundort: Pachacmac`
- `incahuasi` (n=52) ← `Incahuasi`
- `leymebamba` (n=22) ← `Leymebamba`
- `huaquerones` (n=19) ← `Huaquerones`
- `rt 16905 mnaahp decomiso` (n=14) ← `RT-16905 MNAAHP (decomiso)`
- `armatambo | huaca san pedro` (n=13) ← `Armatambo, Huaca San Pedro`; `Huaca San Pedro, Armatambo`
- `nazca` (n=13) ← `Nazca`
- `canete | huacones vilcahuasi` (n=11) ← `Huacones-Vilcahuasi, Cañete`
- `valle de ica hacienda callango ocucaje` (n=8) ← `Valle de Ica Hacienda Callango Ocucaje`
- `hacienda ullujalla y callengo` (n=7) ← `Hacienda Ullujalla y Callengo`
- `paracas` (n=7) ← `Paracas`
- `atarco` (n=6) ← `Atarco`
- `huacho` (n=6) ← `Costa Central, Huacho`; `Huacho`
- `marquez` (n=6) ← `Marquez`
- `santa` (n=6) ← `Santa`
- `arica | playa miller #6` (n=5) ← `Playa Miller #6, Arica, Chile`
- `chancay` (n=5) ← `Chancay, Central Coast`
- `cajamarquilla` (n=4) ← `Cajamarquilla`
- `chuquitanta` (n=4) ← `Chuquitanta`
- `lluta valley` (n=4) ← `Lluta Valley`
- `ocucaje` (n=4) ← `Ocucaje`
- `tambo colorado` (n=4) ← `Tambo Colorado`
- `huaca perez | lima a k a hda infantas and tambo inca` (n=3) ← `Huaca Perez, Lima (a.k.a Hda. Infantas and Tambo Inca)`
- `pisco` (n=3) ← `Pisco`
- `cieneguilla | valle de lurin` (n=2) ← `Cieneguilla, Valle de Lurin`
- `ocucaje | ullujaya` (n=2) ← `Ullujaya, Ocucaje, Ica`
- `quillagua | valle de loa` (n=2) ← `Región Sur, Quillagua, Valle de Loa`
- `rancho san juan` (n=2) ← `Rancho San Juan, Ica Valley`

**Excluidas o sin archivo (cada etiqueta literal, n quipus, regla):**

- `Aankoop` (1, SINGLETON_N1 con clave `aankoop`)
- `Acari` (1, SINGLETON_N1 con clave `acari`)
- `Armatambo, Lima, Central Coast` (1, SINGLETON_N1 con clave `armatambo`)
- `Dr Franz Xavier Weizinger, 1921` (1, SINGLETON_N1 con clave `dr franz xavier weizinger`)
- `Hacienda Copara, Nazca` (1, SINGLETON_N1 con clave `hacienda copara | nazca`)
- `Hda. Huando, Chancay` (1, SINGLETON_N1 con clave `chancay | hda huando`)
- `Huari` (1, SINGLETON_N1 con clave `huari`)
- `La Molina` (1, SINGLETON_N1 con clave `la molina`)
- `Maranga, Huaca 1` (1, SINGLETON_N1 con clave `huaca 1 | maranga`)
- `Mollepampa` (1, SINGLETON_N1 con clave `mollepampa`)
- `Monte de Cacatilla, Valle de Nazca` (1, SINGLETON_N1 con clave `monte de cacatilla | valle de nazca`)
- `Rimac Valley` (1, SINGLETON_N1 con clave `rimac valley`)
- `Santa Clara, Nazca` (1, SINGLETON_N1 con clave `nazca | santa clara`)
- `Valle de Pisco` (1, SINGLETON_N1 con clave `valle de pisco`)
- `foothills of Cerro Solar` (1, SINGLETON_N1 con clave `foothills of cerro solar`)
- `probably Central Coast Late Period` (1, SINGLETON_N1 con clave `probably central coast late period`)
- `Unknown` (235, R3.1_MALAS_EXACT)
- `Peru` (5, R3.1_MALAS_EXACT)
- `unknown` (1, R3.1_MALAS_EXACT)
- `NaN` (11, R3.1_NaN)
- `near Lima` (6, R3.2_PROXIMIDAD)
- `Ica Valley, near Callango` (2, R3.2_PROXIMIDAD)
- `Huaura Valley, near Lima, on Santa Rosalia Hacienda` (1, R3.2_PROXIMIDAD)
- `Ica` (48, R3.4_DEPTO_PAIS)
- `Cuzco` (1, R3.4_DEPTO_PAIS)
- `Lima` (1, R3.4_DEPTO_PAIS)
- `Huacho?` (1, R3.5_INCIERTA_?)
- `Between Ica and Pisco` (8, R3.6_MULTI_LOCUS)
- `Ica/Pisco` (3, R3.6_MULTI_LOCUS)
- `La puntilla, between Paracas and Pisco` (2, R3.6_MULTI_LOCUS)
- `Ica or Cajamarquilla` (1, R3.6_MULTI_LOCUS)
- `Costa Sur` (2, R3.7_MACRO_REGION)
- `South Peru` (2, R3.7_MACRO_REGION)
- `Eduard Gaffron` (10, R3.8_COLECCIONISTA)
- `Eduard Gaffron Estate` (2, R3.8_COLECCIONISTA)
- `Donation from the collection Belli` (1, R3.8_COLECCIONISTA)
- `Huando, Chancay, Peru (Gaffron Collection)` (1, R3.8_COLECCIONISTA)
- `Unknown (not from Gaffron collections)` (1, R3.8_COLECCIONISTA)
- `Pueblo Libre, Lima, Peru` (3, R3.9_SEDE_MUSEO)

### A.3 Nombres de país/departamento (§1.3.4)

Sustituida por R3.4 (etiqueta formada solo por un departamento o país) y R3.7 (no queda topónimo tras quitar vocabulario genérico, los 24 departamentos + Callao y los países). Ya no se usa el criterio «≥ 3 museos» de v1.0. Etiquetas afectadas: `Costa Sur` (R3.7_MACRO_REGION), `Cuzco` (R3.4_DEPTO_PAIS), `Ica` (R3.4_DEPTO_PAIS), `Lima` (R3.4_DEPTO_PAIS), `South Peru` (R3.7_MACRO_REGION).

### A.4 Pares `DUPLICADO_DE_CATALOGO` (intra e inter-archivo, B2)

Autoprueba obligatoria (`assert` en `00_definir_archivos.py`):

- `KH0040~AS033`: esperado MARCADO; regla = `D2_RAIZ_AS_SIN_SUFIJO`
- `KH0138~KH0139`: esperado MARCADO; regla = `D1_MISMO_AS_ID`
- `UR053D~UR053E`: esperado NO_MARCADO; regla = `—`; protección B2 = `UR_ID_DISTINTOS`
- `UR117A~UR117B`: esperado NO_MARCADO; regla = `—`; protección B2 = `UR_ID_DISTINTOS`
- `AS063~AS063B`: esperado NO_MARCADO; regla = `—`; protección B2 = `AS_ID_DISTINTOS`

Pares únicos excluidos: **8** (8 filas par×cohorte).

- `KH0138/UR1124 ~ KH0139/nan` (D1_MISMO_AS_ID; nivel LOTE; cohorte A; archivos: museo_consecutivo:KH0120+KH0121+KH0138+KH0139+KH0148+KH0149)
- `AS033/nan ~ KH0035/UR1033A` (D2_RAIZ_AS_SIN_SUFIJO; nivel INTER; cohorte A; archivos: —)
- `AS033/nan ~ KH0036/UR1033B` (D2_RAIZ_AS_SIN_SUFIJO; nivel INTER; cohorte A; archivos: —)
- `AS033/nan ~ KH0037/UR1033C` (D2_RAIZ_AS_SIN_SUFIJO; nivel INTER; cohorte A; archivos: —)
- `AS033/nan ~ KH0038/UR1033D` (D2_RAIZ_AS_SIN_SUFIJO; nivel INTER; cohorte A; archivos: —)
- `AS033/nan ~ KH0040/UR1033F` (D2_RAIZ_AS_SIN_SUFIJO; nivel INTER; cohorte A; archivos: —)
- `AS162/nan ~ KH0178/UR1162A` (D2_RAIZ_AS_SIN_SUFIJO; nivel INTER; cohorte A; archivos: —)
- `KH0121/UR1107 ~ KH0473/UR237` (D5_DOBLE_REGISTRO_CONOCIDO; nivel INTER; cohorte B; archivos: —)

### A.4b Unidades de archivo para F1a (B4)

- 139 archivos → **125 unidades** de archivo con conjuntos de miembros únicos (14 fusiones):
  - `conjunto:AS207 = museo_consecutivo:KH0225+KH0226+KH0227` (n=3, nivel LOTE)
  - `conjunto:AS215 = museo_consecutivo:KH0235+KH0236` (n=2, nivel LOTE)
  - `conjunto:UR053 = museo_consecutivo:KH0283+KH0284+KH0285+KH0286+KH0287` (n=5, nivel LOTE)
  - `conjunto:UR056 = museo_consecutivo:KH0290+KH0291+KH0292` (n=3, nivel LOTE)
  - `conjunto:UR058 = museo_consecutivo:KH0294+KH0295` (n=2, nivel LOTE)
  - `conjunto:UR1033 = museo_consecutivo:KH0035+KH0036+KH0037+KH0038+KH0039+KH0040+KH0041` (n=7, nivel LOTE)
  - `conjunto:UR116 = museo_consecutivo:KH0352+KH0353` (n=2, nivel LOTE)
  - `conjunto:UR117 = museo_consecutivo:KH0354+KH0355+KH0356+KH0357` (n=4, nivel LOTE)
  - `conjunto:UR131 = museo_consecutivo:KH0370+KH0371+KH0372` (n=3, nivel LOTE)
  - `conjunto:UR267 = museo_consecutivo:KH0503+KH0504` (n=2, nivel LOTE)
  - `conjunto:UR273 = museo_consecutivo:KH0510+KH0511` (n=2, nivel LOTE)
  - `conjunto:UR274 = museo_consecutivo:KH0512+KH0513` (n=2, nivel LOTE)
  - `museo_consecutivo:KH0428+KH0429+KH0430 = procedencia:huaca perez | lima a k a hda infantas and tambo inca` (n=3, nivel LOTE)
  - `museo_consecutivo:KH0653+KH0654+KH0655+KH0656+KH0657+KH0658+KH0659+KH0660 = procedencia:canete | huacones vilcahuasi` (n=11, nivel LOTE)
- Pares de unidades anidadas (una contenida estrictamente en otra; se mantienen): **44**.
  - `conjunto:AS026` ⊂ `museo_consecutivo:KH0016+KH0017+KH0018+KH0019+KH0020+KH0021+KH0025+KH0027`
  - `conjunto:AS035` ⊂ `museo_consecutivo:KH0043+KH0044+KH0045+KH0046`
  - `conjunto:AS101` ⊂ `procedencia:pachacamac`
  - `conjunto:AS215 = museo_consecutivo:KH0235+KH0236` ⊂ `procedencia:nazca`
  - `conjunto:AS35` ⊂ `museo_consecutivo:KH0043+KH0044+KH0045+KH0046`
  - `conjunto:HP046` ⊂ `museo_consecutivo:KH0574+KH0575+KH0576`
  - `conjunto:HP051` ⊂ `museo_consecutivo:KH0577+KH0578+KH0579+KH0580+KH0581+KH0582`
  - `conjunto:UR1124` ⊂ `procedencia:marquez`
  - `conjunto:UR1162` ⊂ `museo_consecutivo:KH0177+KH0178+KH0179+KH0188`
  - `conjunto:UR117 = museo_consecutivo:KH0354+KH0355+KH0356+KH0357` ⊂ `procedencia:paracas`
  - `conjunto:UR131 = museo_consecutivo:KH0370+KH0371+KH0372` ⊂ `procedencia:lluta valley`
  - `conjunto:UR267 = museo_consecutivo:KH0503+KH0504` ⊂ `procedencia:incahuasi`
  - `conjunto:UR273 = museo_consecutivo:KH0510+KH0511` ⊂ `procedencia:incahuasi`
  - `conjunto:UR274 = museo_consecutivo:KH0512+KH0513` ⊂ `procedencia:incahuasi`
  - `museo_consecutivo:KH0110+KH0187` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0112+KH0118` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0124+KH0125` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0142+KH0143` ⊂ `procedencia:nazca`
  - `museo_consecutivo:KH0152+KH0156` ⊂ `procedencia:nazca`
  - `museo_consecutivo:KH0155+KH0174+KH0437+KH0438` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0160+KH0182` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0163+KH0164+KH0165` ⊂ `procedencia:ocucaje`
  - `museo_consecutivo:KH0205+KH0206` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0241+KH0243+KH0253` ⊂ `procedencia:leymebamba`
  - `museo_consecutivo:KH0351+KH0363+KH0364` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0358+KH0359+KH0365` ⊂ `procedencia:paracas`
  - `museo_consecutivo:KH0450+KH0451+KH0452` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0484+KH0485` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0491+KH0492+KH0493+KH0494+KH0495+KH0496+KH0497` ⊂ `procedencia:incahuasi`
  - `museo_consecutivo:KH0500+KH0501` ⊂ `procedencia:incahuasi`
  - `museo_consecutivo:KH0502+KH0506+KH0507` ⊂ `procedencia:incahuasi`
  - `museo_consecutivo:KH0520+KH0521+KH0522` ⊂ `procedencia:armatambo | huaca san pedro`
  - `museo_consecutivo:KH0523+KH0524` ⊂ `procedencia:armatambo | huaca san pedro`
  - `museo_consecutivo:KH0525+KH0526+KH0527+KH0528+KH0530` ⊂ `procedencia:armatambo | huaca san pedro`
  - `museo_consecutivo:KH0531+KH0532` ⊂ `procedencia:armatambo | huaca san pedro`
  - `museo_consecutivo:KH0533+KH0534` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0535+KH0536` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0537+KH0538+KH0539+KH0540+KH0541+KH0542+KH0543` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0549+KH0550` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0551+KH0552+KH0553` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0554+KH0555+KH0556+KH0557` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0558+KH0559+KH0560` ⊂ `procedencia:pachacamac`
  - `museo_consecutivo:KH0561+KH0562+KH0563` ⊂ `procedencia:pachacamac`
  - `procedencia:cieneguilla | valle de lurin` ⊂ `museo_consecutivo:KH0545+KH0546+KH0547+KH0548`

### A.5 Etiquetas anti-circularidad, controles positivos y procedencias grandes

- `VISTO_EN_P07` en F2: **10** filas; `EXPUESTO_P07`: **13**; `CONTROL_POSITIVO`: **6**; `COPIA_DE_VALOR_CONOCIDA`: **14**.
- `p_forzado_1` (B6: $p := 1$ en Simes y BH, se quedan en $m$): **24** filas.
  - `KH0242/UR006 ~ KH0245/UR009` (cohorte A, PROC; CONTROL+COPIA)
  - `KH0242/UR006 ~ KH0257/UR021` (cohorte A, PROC; COPIA)
  - `KH0245/UR009 ~ KH0257/UR021` (cohorte A, PROC; COPIA)
  - `KH0283/UR053A ~ KH0285/UR053C` (cohorte A, LOTE; VISTO)
  - `KH0284/UR053B ~ KH0285/UR053C` (cohorte A, LOTE; CONTROL+COPIA)
  - `KH0285/UR053C ~ KH0286/UR053D` (cohorte A, LOTE; VISTO)
  - `KH0301/UR064 ~ KH0304/UR067` (cohorte A, PROC; VISTO)
  - `KH0303/UR066 ~ KH0304/UR067` (cohorte A, PROC; CONTROL+COPIA)
  - `KH0358/UR118 ~ KH0359/UR119` (cohorte A, LOTE; VISTO+CONTROL)
  - `KH0469/UR232 ~ KH0470/UR233` (cohorte A, LOTE; COPIA)
  - `KH0491/UR255 ~ KH0503/UR267A` (cohorte A, PROC; COPIA)
  - `KH0505/UR268 ~ KH0511/UR273B` (cohorte A, PROC; VISTO)
  - `KH0505/UR268 ~ KH0514/UR275` (cohorte A, PROC; VISTO)
  - `KH0557/HP025 ~ KH0558/HP026` (cohorte A, PROC; VISTO)
  - `KH0616/JC009 ~ KH0620/JC013` (cohorte A, PROC; COPIA)
  - `KH0242/UR006 ~ KH0245/UR009` (cohorte B, PROC; CONTROL+COPIA)
  - `KH0242/UR006 ~ KH0257/UR021` (cohorte B, PROC; COPIA)
  - `KH0245/UR009 ~ KH0257/UR021` (cohorte B, PROC; COPIA)
  - `KH0358/UR118 ~ KH0359/UR119` (cohorte B, LOTE; VISTO+CONTROL)
  - `KH0469/UR232 ~ KH0470/UR233` (cohorte B, LOTE; COPIA)
  - `KH0491/UR255 ~ KH0503/UR267A` (cohorte B, PROC; COPIA)
  - `KH0505/UR268 ~ KH0511/UR273B` (cohorte B, PROC; VISTO)
  - `KH0505/UR268 ~ KH0514/UR275` (cohorte B, PROC; VISTO)
  - `KH0616/JC009 ~ KH0620/JC013` (cohorte B, PROC; COPIA)
- Controles positivos:
  - `UR118~UR119` (`KH0358~KH0359`): nivel=`LOTE`, en A=True, en B=True (museo_consecutivo:KH0358+KH0359+KH0365|procedencia:paracas)
  - `UR064~UR068` (`KH0301~KH0305`): nivel=`INTER_ARCHIVO`, en A=False, en B=False (—)
  - `UR066~UR067` (`KH0303~KH0304`): nivel=`PROC`, en A=True, en B=False (procedencia:huaquerones)
  - `UR053B~UR053C` (`KH0284~KH0285`): nivel=`LOTE`, en A=True, en B=False (conjunto:UR053|museo_consecutivo:KH0283+KH0284+KH0285+KH0286+KH0287)
  - `UR006~UR009` (`KH0242~KH0245`): nivel=`PROC`, en A=True, en B=True (procedencia:leymebamba)
- R4, peso de las procedencias grandes en $m^{\text{PROC}}$:
  - `procedencia:pachacamac` (91 quipus): 2241 hipótesis = **59.3%** de $m^{\text{PROC}} = 3778$
  - `procedencia:incahuasi` (52 quipus): 769 hipótesis = **20.4%** de $m^{\text{PROC}} = 3778$

### A.6 Filtro de Tarone N2 (B8), denominadores vinculantes, pesos y umbrales

- Punto fijo en 2 iteraciones: it1: $m_{F2}$=4132, $w_L$=5.0000, excluidos=4; it2: $m_{F2}$=4128, $w_L$=5.0000, excluidos=4.
- `NO_RECHAZABLE_N2` (cohorte A, $1/D_{\text{quipu}} > 0.05\,w_{\text{nivel}}/m_{F2}$): **4** pares (LOTE: 4); lista en `pares_no_rechazables_N2_P07b.csv`.
- $m_A^{\text{LOTE}} = 233$, $m_A^{\text{PROC}} = 1658$, $m_A = 1891$ (inter-archivo A: 44121)
- $m_B^{\text{LOTE}} = 117$, $m_B^{\text{PROC}} = 2120$, $m_B = 2237$ (inter-archivo B: 64923)
- $m_{F2} = 4128$ ($m^{\text{LOTE}} = 350$, $m^{\text{PROC}} = 3778$)
- R1: $5\,m^{\text{LOTE}}/m_{F2} = 0.4239$ → $w_{\text{LOTE}} = 5.000000$, $w_{\text{PROC}} = 0.629434$ (fracción de alfa en LOTE = 0.4239; peso medio exacto = 1)
- $\alpha_{F2} = 0.0167$: `LOTE` rango 1 = `2.019e-05`, `PROC` rango 1 = `2.541e-06`
- $\alpha_{F2} = 0.0250$: `LOTE` rango 1 = `3.028e-05`, `PROC` rango 1 = `3.812e-06`
- $\alpha_{F2} = 0.0500$: `LOTE` rango 1 = `6.056e-05`, `PROC` rango 1 = `7.624e-06`

### A.7 SHA-256 de insumos y salidas de E0

- insumo `analisis/04_concordancias/resultados/pares_significativos.csv`: `c293329951ba15861a9f53e72ddc578fe0ff04133fae0223905dee42f57fed6d`
- insumo `analisis/14_copias/pares_resumen.csv`: `25c6ccafd3339a72f69c726940e20f786d64a598729445e004a5c7db5d0459e8`
- insumo `analisis/22_formularios/archivos.py`: `cf6a6664111de8180d0b8a2789a423f4a06ad0b4abbc1e61e296af62e66f725a`
- insumo `analisis/22_formularios/formularios.csv`: `73fcde2f63e8c74bac0e26c4c0e322071bdde2b90e44060d348cda9398cfb6e0`
- insumo `analisis/35_preregistros/P07_copias_plantilla.md`: `ac13f52d8806e85bcc710839004f5c02a4601b8a5517d1b2eb36de8e9b9fa9a0`
- insumo `analisis/36_corpus_maestro/maestro_cuerdas.csv`: `52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f`
- insumo `analisis/36_corpus_maestro/maestro_quipus.csv`: `39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0`
- insumo `analisis/40_copias_plantilla/cohorte_A_resultados.csv`: `132d6ab7b59beff3bc7a67796817549954b2133c92ff2ec1cef6d81d20a6debb`
- insumo `analisis/40_copias_plantilla/cohorte_B_resultados.csv`: `f29732ab12237d5d55d9f236e480fe33b4f18a11de692a42d5c7f6d517a8fc9d`
- insumo `analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json`: `0a711570bea3f05f0da36a5754a1169921e1da286122b3f5e9bf25c84b56a407`
- insumo `data/external/open-khipu-repository/data/khipu.db`: `607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db`
- salida `archivos_P07b.csv`: `dff878347a06df755ca028d9feb4576519d8767f2352424b542170275345edc6`
- salida `duplicados_excluidos_P07b.csv`: `ded5ea2815a09de9b3ea994ede771cc1370e01bb9c6b3f78443c26d9d75ac8e4`
- salida `pares_P07b.csv`: `29d4c10581eb93ccdf6056ff829d60fa4be71213446a3eecb824ba74fc57792d`
- salida `pares_no_rechazables_N2_P07b.csv`: `5fc6a03af94b5157319d31e0abfe2854b2ff09d889fa8547680fc331818daf35`
- salida `denominadores_P07b.json`: `72ab5ecf515f57143064b80f6c788be6ca8f3797f302c5106c879710d7232b0f`
- script `analisis/42_plantillas_intra_archivo/00_definir_archivos.py`: `819acb370d10d17829c5b7f1f4cc419c75c1274e482c8708270e7161b27f0c57`
