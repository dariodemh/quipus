# Ficha de inspección §8 — `KH0499/UR263` ~ `KH0514/UR275` (B, PROC, CONTRASTE_DE_UR264~UR273B)

## 1. Metadatos de catálogo y verificación de no-duplicación

| Campo | Quipu A | Quipu B |
|---|---|---|
| `kfg_id` | `UR263` | `UR275` |
| `okr_num` | `KH0499` | `KH0514` |
| `as_id` | `nan` | `nan` |
| `ur_id` | `UR263` | `UR275` |
| `museo` | `Proyecto Incahuasi` | `Proyecto Incahuasi` |
| `procedencia` | `Incahuasi` | `Incahuasi` |
| `region` | `Unknown` | `Unknown` |
| `n_inventario` | `12704-2014` | `13836-2014` |
| `fuente_primaria` | `okr_preferente` | `okr_preferente` |
| `created_by` | `julia` | `julia` |
| `en_kfg` | `1` | `1` |
| `en_okr` | `1` | `1` |
| `en_databook` | `0` | `0` |
| `reconstruido_kfg` | `0` | `0` |
| `n_colgantes` | `236` | `112` |
| `n_superiores` | `0` | `0` |
| `n_marcadoras` | `0` | `0` |

## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)

- **Rol / Clasificación §5.5:** `CONTRASTE_DE_UR264~UR273B` | `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` | Novedad: `NUEVO_EN_ARCHIVO_VISTO` | Especificidad: `nan`
- **Archivos compartidos:** `procedencia:incahuasi`
- **Alineamiento:** cohorte `B`, variante `B`, sentido `directo`, `T = -0.491`, `p_real = 6.471e-01` (`B0`, límite `B1`), `q_BH_w = 1.0000`.
- **Partición cromática (B):** `NMI = nan`, `p_NMI = nan`.
- **Valores en tramo:** `n_anudados = nan`, `tasa_exacta = nan`, `exceso_exacto = nan`, `tasa_tol(>=10) = nan`, `rho_val = nan` (`p_estrat = nan`), `cv_ratio = nan` (`p = nan`).
- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = 448`, `Σ(B) = 110776`, cociente `0.004`

## 3. Alineamiento detallado

| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |
|---:|---:|---|---:|---|---|
| 1 | 1 | 3 (0) | 17 | 3 (0) | +0 |
| 2 | 2 | 3 (0) | 18 | 3 (0) | +0 |
| 3 | 3 | 3 (0) | 19 | 3 (0) | +0 |
| 4 | 4 | 3 (0) | 20 | 3 (0) | +0 |
| 5 | 5 | 3 (0) | 21 | 3 (0) | +0 |
| 6 | 6 | 3 (0) | 22 | 3 (0) | +0 |
| 7 | 7 | 3 (0) | 23 | 3 (0) | +0 |
| 8 | 8 | 3 (0) | 24 | 3 (0) | +0 |
| 9 | 9 | 4 (0) | 25 | 4 (0) | +0 |

## 4. Contraste con análisis previos del repositorio (§8.4)

- **`22_formularios/formularios.csv`:** 2 entradas comparten ambos quipus. Ejemplos: `[{'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P3', 'nivel': 'apoyado-indeterminado'}, {'archivo': 'procedencia:Incahuasi', 'fam': 'Cg', 'clave': 'W|N', 'nivel': 'apoyado-indeterminado'}]`
- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** 0 sumas cruzadas entre ambos quipus.
- **`14_copias/pares_resumen.csv`:** 0 coincidencias.
- **`41_auditoria_equal_sums`:** Equal Sums observados (A=17, B=0).
