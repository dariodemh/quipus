# Informe P09 v1.1 — Microcodificación física en la base OKR (`khipu.db`)

**Protocolo prerregistrado:** [`P09_microcodificacion_fisica_okr.md`](../35_preregistros/P09_microcodificacion_fisica_okr.md) (SHA-256 sellado en `MANIFEST_SHA256.csv` antes de ejecutar).  
**Código ejecutable:** [`01_ejecutar_P09.py`](01_ejecutar_P09.py) (ejecución confirmatoria congelada) y [`02_anexo_posthoc_P09.py`](02_anexo_posthoc_P09.py) (anexo post-hoc auditable de la revisión adversarial).  
**Resultados JSON:** [`resultados_P09.json`](resultados_P09.json) y [`anexo_posthoc_P09.json`](anexo_posthoc_P09.json).  
**Semilla fija:** `20261209` · **Permutaciones:** `B = 10 000` · **Familia cerrada Holm–Bonferroni:** `m = 5` (`P09.1`–`P09.5`), más descriptivos `D09.6`–`D09.8`.

---

## 1. Veredicto congelado y dictamen de auditoría post-ejecución

- **Veredicto del script congelado (`01_ejecutar_P09.py`):** **`SIN_EVIDENCIA_MICROCODIFICACION_ADICIONAL`** (`0/5` rechazos bajo Holm–Bonferroni en la ejecución hasheada).
- **Hallazgo crítico de la auditoría independiente post-ejecución (Claude Opus 5.5 + `02_anexo_posthoc_P09.py`):**
  1. **Desviación de implementación en `P09.4` (altura de atadura de subsidiarias `ATTACH_POS` frente a magnitud):** el texto congelado de `P09 §1` prescribía *"media entre quipus (promediando primero sobre los estratos de dígitos del mismo quipu) de ρ_s"*, mientras `01_ejecutar_P09.py` agrupó los estratos del mismo quipu en un único Spearman global (`E = −0.0159`, `p = 0.0307`, `p_Holm = 0.1228`). Al evaluar el **estadístico literal del preregistro**, `P09.4` alcanza **`T = +0.1047`**, **`p = 0.0044`**, **`p_Holm = 0.0220` (`< 0.05`)**, con estabilidad total LORO en los 10 registradores (peor caso sin `gurton`: `+0.0708`). Además, en el análisis forense intra-padre (**79 padres mixtos, 289 subsidiarias intactas**; y exactamente los **69 padres mixtos, 269 subsidiarias, 25 quipus** de `sens_intra_padre`), las subsidiarias atadas por encima del primer nudo del padre duplican la mediana de valor de las atadas por debajo (**`10.5` frente a `5.0`**, `Δ log(1+v) = +1.069` en `69` padres / `+0.945` en `79` padres, `p < 10⁻⁴`) y **resisten intactas el control por longitud de cuerda `CORD_LENGTH`** (`β` en efectos fijos por padre: `+0.950` controlado frente a `+0.945` sin controlar; pares de longitud similar `±20 %`: `+0.548`, `p = 0.033`), la exclusión de ceros (`+1.138`, `80 %` de padres positivos) y la retirada de los dos quipus más influyentes (`KH0382`/`KH0383`, `+0.928`, `p = 0.0012`).
  2. **Conservamos intacto el veredicto del script congelado (`NEGATIVO` en `resultados_P09.json`) y reportamos `P09.4` como `APOYADO (AUDITORÍA POST HOC / ESTADÍSTICO LITERAL)`**, sin reescribir ningún archivo ya hasheado.
  3. **Desmontaje mecanístico de `P09.2`:** aunque el p centrado de `P09.2` cae a `0.0002`, la auditoría demuestra que **~78 % de la señal es un artefacto mecánico de la composición de tipos de nudo (`S` vs `L`)** dentro de cada bin de `n_nudos`: al estratificar por firma o composición de tipos `S/L/E`, la señal desaparece por completo (`p_centrado = 0.854` con firma de tipos; `0.659` en cuerdas de tipo único).

---

## 2. Tabla resumen de resultados confirmatorios (familia Holm `m = 5`)

| Prueba | Pregunta | Muestra (`K` quipus) | Estadístico congelado | `p` congelada | `p_Holm` congelada | Auditoría post-hoc (`02_anexo_posthoc_P09.py`) | Etiqueta final |
|---|---|---:|---:|---:|---:|---|---|
| **P09.1** | Dirección de nudo `S/Z` × atadura `R/V` intra-grupo (Urton 2003) | `32` (`88` estratos, `999` cuerdas) | `Δ = +0.0117` | `0.4052` | `0.6347` | Libre intra-quipu infla a `p = 0.0005` (`+0.0414`) por autocorrelación de grupo (`+0.0348` entre grupos); intra-grupo depende de un solo quipu (`KH0240`) y cambia signo sin `katie` (`−0.0267`). | **NEGATIVO** |
| **P09.2** | Dirección residualizada de nudo `S/Z` × `log(1+valor)` (intra-grupo × `n_bin`) | `101` (`5 319` cuerdas intactas) | `T = −0.0570` (`E = +0.0154`) | `0.0134` | `0.0670` | Centrada `p = 0.0002`, pero ~78 % es artefacto mecánico de mezcla `S`/`L`; al estratificar por firma de tipos colapsa (`p = 0.854`; tipo único `p = 0.659`). | **NEGATIVO (ARTEFACTO S/L)** |
| **P09.3** | Dirección residualizada de nudo `S/Z` × luminancia CIE `L*` intra-grupo | `99` (`5 809` cuerdas) | `T = +0.0177` (`E = +0.0006`) | `0.3174` | `0.6347` | Centrada `p = 0.250`; sin blanco `W`: `−0.0254` (`p = 0.244`). | **NEGATIVO** |
| **P09.4** | Altura de subsidiaria (`ATTACH_POS` arriba vs abajo del primer nudo del padre) × `log(1+valor)` | `54` (`1 703` subs intactas) | `T = +0.0828` (`E = −0.0159`) | `0.0307` | `0.1228` | **Estadístico literal P09 §1:** `T = +0.1047`, **`p = 0.0044`, `p_Holm = 0.0220`**, LORO estable (`min = +0.0708`); intra-padre `p = 0.0005`, resiste control de longitud (`FE = +0.950`) y exclusión de ceros (`+1.138`). | **NEGATIVO (CONGELADO) / APOYADO (POST HOC LITERAL)** |
| **P09.5** | Grosor de cuerda (`THICKNESS`) × `log(1+valor)` intra-grupo | `76` (`2 310` cuerdas intactas) | `T = +0.0633` (`E = +0.0357`) | `0.1043` | `0.3129` | Centrada `p = 0.206`, residuos `p = 0.286`, solo positivos `p = 0.424`; incluir rotas infla a `p = 0.0095` (sesgo de preservación). | **NEGATIVO** |

---

## 3. Diagnósticos descriptivos (`D09.6`–`D09.8`) y correcciones forenses

- **`D09.6` (acoplamiento mecánico `TWIST` × `knot.DIRECTION` y diferencia `S − L`):** intra-grupo el contraste `TWIST S` vs `Z` es nulo (`3` quipus elegibles, `p = 0.325`), mientras la diferencia de tasa de giro `Z` entre nudos simples (`S`) y largos (`L`) alcanza **`+0.1755`** de media en `349` quipus (confirmando por qué la residualización por tipo de nudo era indispensable).
- **`D09.7` (cambios de dirección intra-cuerda del mismo tipo de nudo):** confirmados exactamente **`194`** cambios en la base OKR (`128` en `S`, `43` en `L`, `23` en `E`), de los cuales `130` ocurren entre posiciones decimales distintas y `64` dentro del mismo clúster (casi todos en `S`).
- **`D09.8` (corrección del diccionario de fibras OKR `fiber_dc`):** la auditoría detectó que `01_ejecutar_P09.py` mapeó erróneamente el código `V` como camélido cuando en `fiber_dc` `V` significa **fibra vegetal**, `W` lana de oveja colonial, `H` pelo humano y `CL`/`A`/`L` camélido/alpaca/llama. En consecuencia, las `43` cuerdas sin nudos (`0 %` anudadas frente a `27.5 %` en `821` cuerdas de algodón) de `KH0468` (Ica/Pisco) corresponden a **4 grupos completos de fibra vegetal (`V`)**, no camélido.

---

## 4. Conclusión metodológica y sustantiva

1. **Refutación intra-grupo de la hipótesis binaria `S/Z × R/V` (Urton 2003):** el aparente efecto significativo bajo permutación libre intra-quipu (`p = 0.0005`) es un espejismo de autocorrelación entre grupos (paralelo exacto al caso `P05.1`).
2. **Nueva regularidad física panandina en subsidiarias (`P09.4`):** aunque el script hasheado devolvió `p_Holm = 0.1228` por no promediar primero sobre estratos de dígitos como indicaba el texto prerregistrado, el estadístico literal (`p_Holm = 0.0220`) y el análisis forense intra-padre (`79` padres, `289` subsidiarias; `+1.07` en `log(1+v)`, mediana `10.5` vs `5.0`, invariante a longitud de cuerda, ceros, color, tipo de atadura y registrador) identifican una convención física sólida y previamente no cuantificada a escala de corpus: **las subsidiarias atadas por encima del primer nudo del padre portan sistemáticamente magnitudes mayores que las atadas por debajo**.
3. **Ausencia de microcodificación adicional por grosor (`P09.5`), luminancia × giro (`P09.3`) o dirección de nudo × magnitud (`P09.2`)** una vez controladas las roturas y la mezcla mecánica `S`/`L`.
