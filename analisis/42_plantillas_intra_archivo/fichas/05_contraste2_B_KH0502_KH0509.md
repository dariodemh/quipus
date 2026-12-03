# Ficha de inspección §8 — `KH0502/UR266` ~ `KH0509/UR272` (B, PROC, CONTRASTE_DE_UR264~UR273B)

## 1. Metadatos de catálogo y verificación de no-duplicación

| Campo | Quipu A | Quipu B |
|---|---|---|
| `kfg_id` | `UR266` | `UR272` |
| `okr_num` | `KH0502` | `KH0509` |
| `as_id` | `nan` | `nan` |
| `ur_id` | `UR266` | `UR272` |
| `museo` | `Proyecto Incahuasi` | `Proyecto Incahuasi` |
| `procedencia` | `Incahuasi` | `Incahuasi` |
| `region` | `Unknown` | `Unknown` |
| `n_inventario` | `13829` | `13839` |
| `fuente_primaria` | `okr_preferente` | `okr_preferente` |
| `created_by` | `julia` | `julia` |
| `en_kfg` | `1` | `1` |
| `en_okr` | `1` | `1` |
| `en_databook` | `0` | `0` |
| `reconstruido_kfg` | `0` | `0` |
| `n_colgantes` | `129` | `173` |
| `n_superiores` | `0` | `0` |
| `n_marcadoras` | `3` | `0` |

## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)

- **Rol / Clasificación §5.5:** `CONTRASTE_DE_UR264~UR273B` | `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` | Novedad: `NUEVO_EN_ARCHIVO_VISTO` | Especificidad: `nan`
- **Archivos compartidos:** `procedencia:incahuasi`
- **Alineamiento:** cohorte `B`, variante `B`, sentido `invertido`, `T = -0.190`, `p_real = 4.902e-01` (`B0`, límite `B1`), `q_BH_w = 1.0000`.
- **Partición cromática (B):** `NMI = nan`, `p_NMI = nan`.
- **Valores en tramo:** `n_anudados = nan`, `tasa_exacta = nan`, `exceso_exacto = nan`, `tasa_tol(>=10) = nan`, `rho_val = nan` (`p_estrat = nan`), `cv_ratio = nan` (`p = nan`).
- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = 93841`, `Σ(B) = 790`, cociente `118.786`

## 3. Alineamiento detallado

| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |
|---:|---:|---|---:|---|---|
| 1 | 0 | 1 (0) | 7 | 1 (0) | +0 |
| 2 | 1 | 5 (0) | 6 | 1 (0) | +4 |
| 3 | 2 | 5 (0) | 5 | 5 (0) | +0 |
| 4 | 3 | 5 (0) | 4 | 1 (0) | +4 |
| 5 | 4 | 4 (0) | 3 | 22 (0) | -18 |

## 4. Contraste con análisis previos del repositorio (§8.4)

- **`22_formularios/formularios.csv`:** 1 entradas comparten ambos quipus. Ejemplos: `[{'archivo': 'museo_consecutivo:UR266+UR268+UR269+UR270+UR272+UR273A+UR273B+UR274B+UR275+UR2', 'fam': 'P', 'clave': 'P5', 'nivel': 'no confirmado'}]`
- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** 0 sumas cruzadas entre ambos quipus.
- **`14_copias/pares_resumen.csv`:** 0 coincidencias.
- **`41_auditoria_equal_sums`:** Equal Sums observados (A=0, B=12).
