# Ficha de inspección §8 — `KH0492/UR256` ~ `KH0505/UR268` (B, PROC, CONTRASTE_DE_UR267B~UR269)

## 1. Metadatos de catálogo y verificación de no-duplicación

| Campo | Quipu A | Quipu B |
|---|---|---|
| `kfg_id` | `UR256` | `UR268` |
| `okr_num` | `KH0492` | `KH0505` |
| `as_id` | `nan` | `nan` |
| `ur_id` | `UR256` | `UR268` |
| `museo` | `Proyecto Incahuasi` | `Proyecto Incahuasi` |
| `procedencia` | `Incahuasi` | `Incahuasi` |
| `region` | `Unknown` | `Unknown` |
| `n_inventario` | `9228-13` | `13835` |
| `fuente_primaria` | `okr_preferente` | `okr_preferente` |
| `created_by` | `julia` | `julia` |
| `en_kfg` | `1` | `1` |
| `en_okr` | `1` | `1` |
| `en_databook` | `0` | `0` |
| `reconstruido_kfg` | `0` | `0` |
| `n_colgantes` | `118` | `128` |
| `n_superiores` | `0` | `0` |
| `n_marcadoras` | `0` | `3` |

## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)

- **Rol / Clasificación §5.5:** `CONTRASTE_DE_UR267B~UR269` | `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` | Novedad: `NUEVO_EN_ARCHIVO_VISTO` | Especificidad: `nan`
- **Archivos compartidos:** `procedencia:incahuasi`
- **Alineamiento:** cohorte `B`, variante `B`, sentido `directo`, `T = 0.116`, `p_real = 4.706e-01` (`B0`, límite `B1`), `q_BH_w = 1.0000`.
- **Partición cromática (B):** `NMI = nan`, `p_NMI = nan`.
- **Valores en tramo:** `n_anudados = nan`, `tasa_exacta = nan`, `exceso_exacto = nan`, `tasa_tol(>=10) = nan`, `rho_val = nan` (`p_estrat = nan`), `cv_ratio = nan` (`p = nan`).
- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = 24438`, `Σ(B) = 556242`, cociente `0.044`

## 3. Alineamiento detallado

| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |
|---:|---:|---|---:|---|---|
| 1 | 3 | 6 (0) | 13 | 7 (0) | -1 |
| 2 | 4 | 6 (0) | 14 | 6 (0) | +0 |
| 3 | 5 | 5 (0) | 15 | 5 (0) | +0 |
| 4 | 6 | 6 (0) | 16 | 6 (0) | +0 |
| 5 | 8 | 4 (0) | 17 | 4 (0) | +0 |
| 6 | 9 | 3 (0) | 18 | 3 (0) | +0 |
| 7 | 10 | 4 (0) | 19 | 3 (0) | +1 |
| 8 | 11 | 4 (0) | 20 | 3 (0) | +1 |
| 9 | 12 | 5 (0) | 21 | 3 (0) | +2 |
| 10 | 13 | 3 (0) | 22 | 3 (0) | +0 |
| 11 | 14 | 3 (0) | 23 | 3 (0) | +0 |
| 12 | 15 | 3 (0) | 24 | 3 (0) | +0 |
| 13 | 16 | 1 (0) | 25 | 3 (0) | -2 |
| 14 | 17 | 3 (0) | 26 | 3 (0) | +0 |
| 15 | 18 | 3 (0) | 27 | 3 (0) | +0 |
| 16 | 19 | 3 (0) | 28 | 3 (0) | +0 |
| 17 | 20 | 3 (0) | 29 | 3 (0) | +0 |

## 4. Contraste con análisis previos del repositorio (§8.4)

- **`22_formularios/formularios.csv`:** 3 entradas comparten ambos quipus. Ejemplos: `[{'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P3', 'nivel': 'apoyado-indeterminado'}, {'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P4', 'nivel': 'apoyado-indeterminado'}, {'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P6', 'nivel': 'no confirmado'}]`
- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** 0 sumas cruzadas entre ambos quipus.
- **`14_copias/pares_resumen.csv`:** 0 coincidencias.
- **`41_auditoria_equal_sums`:** Equal Sums observados (A=2, B=0).
