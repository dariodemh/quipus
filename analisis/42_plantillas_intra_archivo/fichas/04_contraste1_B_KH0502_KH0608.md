# Ficha de inspección §8 — `KH0502/UR266` ~ `KH0608/JC001` (B, PROC, CONTRASTE_DE_UR268~UR275)

## 1. Metadatos de catálogo y verificación de no-duplicación

| Campo | Quipu A | Quipu B |
|---|---|---|
| `kfg_id` | `UR266` | `JC001` |
| `okr_num` | `KH0502` | `KH0608` |
| `as_id` | `nan` | `nan` |
| `ur_id` | `UR266` | `nan` |
| `museo` | `Proyecto Incahuasi` | `Proyecto Incahuasi` |
| `procedencia` | `Incahuasi` | `Incahuasi` |
| `region` | `Unknown` | `Unknown` |
| `n_inventario` | `13829` | `PAI-001-2016` |
| `fuente_primaria` | `okr_preferente` | `kfg` |
| `created_by` | `julia` | `jclindaniel` |
| `en_kfg` | `1` | `1` |
| `en_okr` | `1` | `1` |
| `en_databook` | `0` | `0` |
| `reconstruido_kfg` | `0` | `0` |
| `n_colgantes` | `129` | `36` |
| `n_superiores` | `0` | `0` |
| `n_marcadoras` | `3` | `0` |

## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)

- **Rol / Clasificación §5.5:** `CONTRASTE_DE_UR268~UR275` | `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` | Novedad: `NUEVO_EN_ARCHIVO_VISTO` | Especificidad: `nan`
- **Archivos compartidos:** `procedencia:incahuasi`
- **Alineamiento:** cohorte `B`, variante `B`, sentido `directo`, `T = 2.167`, `p_real = 7.843e-02` (`B0`, límite `B1`), `q_BH_w = 1.0000`.
- **Partición cromática (B):** `NMI = nan`, `p_NMI = nan`.
- **Valores en tramo:** `n_anudados = nan`, `tasa_exacta = nan`, `exceso_exacto = nan`, `tasa_tol(>=10) = nan`, `rho_val = nan` (`p_estrat = nan`), `cv_ratio = nan` (`p = nan`).
- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = 93841`, `Σ(B) = 732`, cociente `128.198`

## 3. Alineamiento detallado

| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |
|---:|---:|---|---:|---|---|
| 1 | 15 | 4 (0) | 0 | 4 (0) | +0 |
| 2 | 16 | 4 (0) | 1 | 4 (0) | +0 |
| 3 | 17 | 4 (0) | 2 | 4 (0) | +0 |
| 4 | 18 | 4 (0) | 3 | 5 (0) | -1 |
| 5 | 19 | 5 (0) | 4 | 5 (0) | +0 |
| 6 | 20 | 5 (0) | 5 | 5 (0) | +0 |
| 7 | 21 | 5 (0) | 6 | 5 (0) | +0 |
| 8 | 22 | 4 (0) | 7 | 4 (0) | +0 |

## 4. Contraste con análisis previos del repositorio (§8.4)

- **`22_formularios/formularios.csv`:** 1 entradas comparten ambos quipus. Ejemplos: `[{'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P4', 'nivel': 'apoyado-indeterminado'}]`
- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** 0 sumas cruzadas entre ambos quipus.
- **`14_copias/pares_resumen.csv`:** 0 coincidencias.
- **`41_auditoria_equal_sums`:** Equal Sums observados (A=0, B=1).
