# Ficha de inspección §8 — `KH0491/UR255` ~ `KH0503/UR267A` (B, PROC, CONTRASTE_DE_UR267B~UR269)

## 1. Metadatos de catálogo y verificación de no-duplicación

| Campo | Quipu A | Quipu B |
|---|---|---|
| `kfg_id` | `UR255` | `UR267A` |
| `okr_num` | `KH0491` | `KH0503` |
| `as_id` | `nan` | `nan` |
| `ur_id` | `UR255` | `UR267A` |
| `museo` | `Projecto Incahuasi` | `Proyecto Incahuasi` |
| `procedencia` | `Incahuasi` | `Incahuasi` |
| `region` | `Unknown` | `Unknown` |
| `n_inventario` | `9228-13` | `13092` |
| `fuente_primaria` | `okr_preferente` | `okr_preferente` |
| `created_by` | `julia` | `julia` |
| `en_kfg` | `1` | `1` |
| `en_okr` | `1` | `1` |
| `en_databook` | `0` | `0` |
| `reconstruido_kfg` | `0` | `0` |
| `n_colgantes` | `85` | `79` |
| `n_superiores` | `1` | `0` |
| `n_marcadoras` | `0` | `3` |

## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)

- **Rol / Clasificación §5.5:** `CONTRASTE_DE_UR267B~UR269` | `COPIA_DE_VALOR_CONOCIDA_O_ALTA` | Novedad: `NUEVO_EN_ARCHIVO_VISTO` | Especificidad: `FORMULARIO_GENERICO_DEL_CORPUS`
- **Archivos compartidos:** `procedencia:incahuasi`
- **Alineamiento:** cohorte `B`, variante `B`, sentido `directo`, `T = -0.359`, `p_real = 5.686e-01` (`B0`, límite `B2`), `q_BH_w = 1.0000`.
- **Partición cromática (B):** `NMI = nan`, `p_NMI = nan`.
- **Valores en tramo:** `n_anudados = 47.0`, `tasa_exacta = 0.0`, `exceso_exacto = -0.0857447`, `tasa_tol(>=10) = 0.0`, `rho_val = -0.00352384` (`p_estrat = 0.56044`), `cv_ratio = 1.17335` (`p = 0.411588`).
- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = 4886`, `Σ(B) = 6412`, cociente `0.762`

## 3. Alineamiento detallado

| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |
|---:|---:|---|---:|---|---|
| 1 | 6 | 3 (0) | 2 | 3 (0) | +0 |
| 2 | 7 | 3 (0) | 3 | 3 (0) | +0 |
| 3 | 8 | 3 (0) | 4 | 3 (0) | +0 |
| 4 | 9 | 3 (0) | 5 | 3 (0) | +0 |
| 5 | 10 | 3 (0) | 6 | 3 (0) | +0 |
| 6 | 11 | 3 (0) | 7 | 3 (0) | +0 |
| 7 | 12 | 3 (0) | 8 | 3 (0) | +0 |
| 8 | 13 | 4 (0) | 9 | 3 (0) | +1 |
| 9 | 14 | 4 (0) | 10 | 4 (6) | +0 |
| 10 | 15 | 3 (0) | 11 | 3 (0) | +0 |
| 11 | 16 | 3 (0) | 12 | 3 (0) | +0 |
| 12 | 17 | 3 (0) | 13 | 3 (0) | +0 |
| 13 | 18 | 3 (0) | 14 | 3 (0) | +0 |
| 14 | 19 | 1 (0) | 15 | 3 (0) | -2 |
| 15 | 20 | 3 (0) | 16 | 3 (0) | +0 |
| 16 | 21 | 3 (0) | 17 | 3 (0) | +0 |
| 17 | 22 | 4 (0) | 18 | 3 (0) | +1 |
| 18 | 23 | 3 (0) | 19 | 3 (0) | +0 |
| 19 | 24 | 4 (4) | 20 | 3 (0) | +1 |
| 20 | 25 | 3 (0) | 21 | 3 (0) | +0 |
| 21 | 26 | 3 (0) | 22 | 3 (0) | +0 |

## 4. Contraste con análisis previos del repositorio (§8.4)

- **`22_formularios/formularios.csv`:** 1 entradas comparten ambos quipus. Ejemplos: `[{'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P3', 'nivel': 'apoyado-indeterminado'}]`
- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** 0 sumas cruzadas entre ambos quipus.
- **`14_copias/pares_resumen.csv`:** 1 coincidencias.
- **`41_auditoria_equal_sums`:** Equal Sums observados (A=0, B=0).
