# Ficha de inspección §8 — `KH0513/UR274B` ~ `KH0608/JC001` (B, PROC, CONTRASTE_DE_UR268~UR273B)

## 1. Metadatos de catálogo y verificación de no-duplicación

| Campo | Quipu A | Quipu B |
|---|---|---|
| `kfg_id` | `UR274B` | `JC001` |
| `okr_num` | `KH0513` | `KH0608` |
| `as_id` | `nan` | `nan` |
| `ur_id` | `UR274B` | `nan` |
| `museo` | `Proyecto Incahuasi` | `Proyecto Incahuasi` |
| `procedencia` | `Incahuasi` | `Incahuasi` |
| `region` | `Unknown` | `Unknown` |
| `n_inventario` | `13832-2014` | `PAI-001-2016` |
| `fuente_primaria` | `okr_preferente` | `kfg` |
| `created_by` | `julia` | `jclindaniel` |
| `en_kfg` | `1` | `1` |
| `en_okr` | `1` | `1` |
| `en_databook` | `0` | `0` |
| `reconstruido_kfg` | `0` | `0` |
| `n_colgantes` | `95` | `36` |
| `n_superiores` | `0` | `0` |
| `n_marcadoras` | `6` | `0` |

## 2. Estadísticos `P07b` e indicadores objetivos (`B13`)

- **Rol / Clasificación §5.5:** `CONTRASTE_DE_UR268~UR273B` | `SOLO_ESTRUCTURA_SIN_PARTICION_CROMATICA` | Novedad: `NUEVO_EN_ARCHIVO_VISTO` | Especificidad: `nan`
- **Archivos compartidos:** `procedencia:incahuasi`
- **Alineamiento:** cohorte `B`, variante `B`, sentido `directo`, `T = 1.078`, `p_real = 1.569e-01` (`B0`, límite `B1`), `q_BH_w = 1.0000`.
- **Partición cromática (B):** `NMI = nan`, `p_NMI = nan`.
- **Valores en tramo:** `n_anudados = nan`, `tasa_exacta = nan`, `exceso_exacto = nan`, `tasa_tol(>=10) = nan`, `rho_val = nan` (`p_estrat = nan`), `cv_ratio = nan` (`p = nan`).
- **Sumas cruzadas automáticas (`B13`):** `Σ(A) = 49698`, `Σ(B) = 732`, cociente `67.893`

## 3. Alineamiento detallado

| Pos | A grp_idx | A n_colg (n_sub) | B grp_idx | B n_colg (n_sub) | Δ tamaño |
|---:|---:|---|---:|---|---|
| 1 | 2 | 4 (0) | 2 | 4 (0) | +0 |
| 2 | 3 | 5 (0) | 3 | 5 (0) | +0 |
| 3 | 4 | 6 (0) | 4 | 5 (0) | +1 |
| 4 | 5 | 5 (0) | 5 | 5 (0) | +0 |
| 5 | 6 | 5 (0) | 6 | 5 (0) | +0 |
| 6 | 7 | 3 (0) | 7 | 4 (0) | -1 |

## 4. Contraste con análisis previos del repositorio (§8.4)

- **`22_formularios/formularios.csv`:** 1 entradas comparten ambos quipus. Ejemplos: `[{'archivo': 'procedencia:Incahuasi', 'fam': 'P', 'clave': 'P4', 'nivel': 'apoyado-indeterminado'}]`
- **`13_sistema_incahuasi/agregados_hallazgos.csv`:** 0 sumas cruzadas entre ambos quipus.
- **`14_copias/pares_resumen.csv`:** 0 coincidencias.
- **`41_auditoria_equal_sums`:** Equal Sums observados (A=0, B=1).
