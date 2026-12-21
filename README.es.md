# Quipus: análisis computacional del corpus digital

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24579814.svg)](https://doi.org/10.5281/zenodo.24579814)

*English version: [README.md](README.md).*

**Abierto a revisión especializada.** Nada de lo que hay aquí ha pasado todavía por revisión de pares, e invitamos a especialistas en quipus, en historia andina y en estadística a revisarlo. Las objeciones, las correcciones y las relecturas de los objetos son bienvenidas como [issues](https://github.com/dariodemh/quipus/issues).

**Idiomas.** Los informes de cada carpeta y la bitácora están en español. El paquete de revisión tiene versión en inglés en [`analisis/paquete_revision/en/`](analisis/paquete_revision/en/), y la guía del lector, en [`lector/README.md`](lector/README.md).

## Qué es

Este repositorio reúne los análisis, los datos derivados y un **lector** reproducible que da la ficha de lectura de cualquier quipu del corpus. Cada afirmación de la ficha lleva su nivel de evidencia y la ruta del código que la sostiene.

**Por dónde empezar:**

1. [`analisis/paquete_revision/resumen_para_especialista.md`](analisis/paquete_revision/resumen_para_especialista.md): resumen de datos, métodos y hallazgos, por nivel de evidencia.
2. [`analisis/paquete_revision/tabla_hallazgos.csv`](analisis/paquete_revision/tabla_hallazgos.csv): cada hallazgo con su estadístico, su p o q, su archivo fuente, si es nuevo o ya estaba publicado, y si se corrigió.
3. [`analisis/paquete_revision/predicciones_verificables.md`](analisis/paquete_revision/predicciones_verificables.md): predicciones para comprobar en museos y archivos (versión corta de campo: [`protocolo_museo_5_nudos.md`](analisis/paquete_revision/protocolo_museo_5_nudos.md), y erratas para OKR/KFG en [`reporte_erratas_okr_kfg.md`](analisis/paquete_revision/reporte_erratas_okr_kfg.md)).
4. [`analisis/paquete_revision/antecedentes.md`](analisis/paquete_revision/antecedentes.md): qué estaba publicado antes.
5. [`lector/LEEME.md`](lector/LEEME.md): uso del lector (y su edición interactiva en navegador: [`articulo/lector.es.html`](articulo/lector.es.html)).
6. [`analisis/paquete_revision/verificacion_2026-11/`](analisis/paquete_revision/verificacion_2026-11/LEEME.md): verificación del ensayo afirmación por afirmación (noviembre de 2026), con la prueba de cada una y lo que se corrigió.
7. [`articulo/preprint_es.md`](articulo/preprint_es.md) y [`articulo/preprint_en.md`](articulo/preprint_en.md): manuscrito preprint citable, junto con los módulos fuera de muestra ([`analisis/35_huacones_virgenes/`](analisis/35_huacones_virgenes/informe.md)), estemática bayesiana ([`analisis/36_estematica_bayesiana/`](analisis/36_estematica_bayesiana/informe.md)) y fuentes adicionales/fotogrametría CIELAB ([`analisis/37_vision_y_extra/`](analisis/37_vision_y_extra/informe.md)).

## Cómo se hizo: asistencia de IA

El análisis lo hicieron agentes de IA (**Gemini de Google**, **Claude Opus y Sonnet de Anthropic**, y **DeepSeek Flash**), coordinados y dirigidos por una persona. En la primera ronda Claude y DeepSeek analizaron Inkawasi y el corpus base de 650 quipus; en la versión 2.0 Gemini construyó el Corpus Maestro de 689 quipus (`analisis/36_corpus_maestro/`), ejecutó los seis primeros protocolos congelados con SHA-256 (`P01`–`P06`), armó el registro unificado de pruebas (`articulo/registro_pruebas.html`), calibró la tasa de falsos positivos del lector y generó las nuevas figuras y el resumen visual (`articulo/overview.es.html`), mientras Claude Opus realizó las revisiones críticas antes y después de correr el código. La versión 2.1 añade siete protocolos más (`P07`–`P11`, con `P07b` y `P08b`), que llevan el registro a 132 pruebas, y una revisión en diciembre de 2026 en la que Claude cotejó el ensayo, los preprints y las huellas, y corrigió lo que el ensayo enumera en “Lo que corregimos en el camino”. Los agentes:

- escribieron y corrieron los scripts;
- se revisaron entre sí, con un “equipo rojo” que intentaba romper cada resultado.

Por eso el repositorio insiste en lo que se puede verificar sin confiar en nosotros: cada número sale de un script que se puede volver a correr, y los verificadores de abajo fallan si un resultado clave cambia. Los errores que encontramos y corregimos quedan anotados en la columna `corregido_si_no` de la tabla de hallazgos y en los informes de cada carpeta.

**Ningún agente vio los objetos.** Todo sale de las transcripciones publicadas y de la literatura citada.

## Hallazgos principales

| Id | Hallazgo | Nivel |
|---|---|---|
| I01 | UR270 → UR278: colgante + 1.ª subsidiaria = celdas de la tabla de 9 columnas | indicio fuerte |
| I02 | Totales de fila de UR278 = cabeceras de UR266 y totales de UR275, en orden | indicio fuerte |
| I03 | UR273A + UR273B = las mismas cabeceras por una segunda vía | indicio |
| I09–I10 | Las 9 columnas son las mismas 9 unidades en UR270 y UR278, con una planitud excepcional | indicio |
| C01 | El 74 % de quipus con sumas no es informativo como prevalencia frente a un nulo quipu por quipu (precisión metodológica, no refutación) | indicio |
| C06, C18 | El color es una clave local, sin léxico compartido; los quipus son registros de datos, no texto | indicio / indicio (negativos) |
| C24, K05 | Copias entre museos (en parte ya publicadas por Chirinos 2010; las copias dentro de un archivo, por Urton 2005); la copia es un rasgo de archivo (OR 17.9) | indicio / indicio |
| C27 | El método reproduce la jerarquía publicada de Puruchuco (control positivo) | indicio fuerte |
| K01 | KH0049 (AS38) es una tabla de tres niveles ya descrita en el Databook de los Ascher (1978); su copia UR122 está en Chirinos (2010); lo nuestro: la prueba con nulo y la discrepancia compartida | indicio (nuestra parte) |
| K02 | Tablas de dos columnas en alternancia de colores (UR040, UR167) | indicio |
| K03 | UR1104 extrae las cabeceras de 9 registros de UR234 y conserva una cabecera rota | indicio |
| K11 | Unidad de Incahuasi: carga precolombina (~8 kg de maní en vaina, ~470 t en UR278; hasta ~950 t como cota superior en fanega colonial de ~16 kg) | conjetura |

La lista completa (I01–I22, C01–C29, K01–K11) está en la tabla de hallazgos.

**Escala de evidencia:**
- **Indicio fuerte:** sobrevive al nulo y a la corrección, y un segundo análisis hecho por separado sobre los mismos datos llegó a lo mismo. No es una réplica independiente, que exigiría una relectura de los objetos.
- **Indicio:** significativo con corrección, sin ese segundo análisis.
- **Conjetura:** compatible con los datos, sin prueba que la distinga de las alternativas.
- **Especulativo:** sin prueba.

En la tabla de hallazgos, los informes y las fichas del lector estos niveles conservan sus nombres anteriores: indicio fuerte = “bien apoyado”, indicio = “apoyado”, conjetura = “propuesto”.

## El ensayo

[`articulo/index.es.html`](articulo/index.es.html) es el ensayo *Lo que suman los quipus*, para un lector general, con figuras interactivas. La versión en inglés, que es la que abre por defecto, es [`articulo/index.html`](articulo/index.html); cada una enlaza a la otra.

## Reproducir

Requiere Python 3.10 o superior; se probó con 3.13.

```bash
git clone --recurse-submodules https://github.com/dariodemh/quipus.git
cd quipus
pip install -r requirements.txt

python analisis/paquete_revision/verificar.py   # cifras del paquete de revisión
python lector/verificar.py                      # resultados conocidos del lector
python analisis/35_preregistros/verificar_manifiesto.py   # protocolos congelados: huellas SHA-256
python lector/lector.py UR278                   # ficha de lectura de un quipu
python lector/lector.py --todos                 # todo el corpus (~3 min)

python articulo/fuente/extraer.py . articulo/fuente/datos.json   # datos de las figuras del ensayo
python articulo/fuente/construir.py             # articulo/index.html (inglés) e index.es.html (español)
python articulo/fuente/construir_lector.py      # articulo/lector.html y lector.es.html (682 quipus en navegador)
python articulo/fuente/comprobar.py             # lo que dice el texto de cada figura cuadra con sus datos
python articulo/fuente/comprobar_idioma.py articulo/index.es.html es   # no queda inglés en la página en español (requiere playwright)
```

**Primera ejecución.** Compila numba (~1 min); después cada ficha tarda entre 4 y 20 s.

**Cómo se abre OKR.** Su base se abre siempre en solo lectura, desde el submódulo: `data/external/open-khipu-repository/data/khipu.db`.

**Scripts de `analisis/`.** Se corren desde la raíz del repo (`python analisis/NN_tema/script.py`): las rutas son relativas a ella. Algunos scripts de `analisis/` escriben archivos intermedios (`.pkl`, imágenes) que no se suben porque se regeneran al correrlos. Si un script lee uno de esos intermedios, hay que correr antes el script que lo genera, en el orden de numeración de las carpetas.

## Estructura

```
analisis/            un directorio por pregunta, numerado en el orden en que se abordó
  datos/             cuerdas.csv: tabla única de cuerdas derivada de KFG
  paquete_revision/  resumen, tabla de hallazgos, predicciones, antecedentes y verificador
  ds/                rondas de agentes (cada carpeta con su informe.md)
  NN_tema/           informe.md + scripts de cada análisis
lector/              lector reproducible (lector.py, detectores.py, verificar.py)
articulo/            el ensayo: index.html (inglés), index.es.html (español)
  fuente/            plantillas (plantilla.en.html, plantilla.html), figuras.js, datos.json y los scripts que lo arman
docs/fichas/         fichas de lectura de la literatura
scripts/             construcción de la tabla de cuerdas
data/external/       submódulos: Open Khipu Repository y datos de Medrano y Khosla 2024
```

## Qué no está y por qué

- **Textos y PDFs con derechos de autor.** Cotejamos libros y artículos publicados. Aquí solo quedan las citas breves y las referencias, no los textos.
- **Imágenes y fotografías.** Algunas fuentes prohíben reproducirlas. Ninguna imagen se incluye.
- **Fuentes locales.** Algunos scripts e informes citan rutas de `analisis/fuentes_txt/` (extractos de texto de las publicaciones citadas, usados para cotejar) o de `encontrado/` (archivos fuente, como PDFs y hojas de cálculo). Esas carpetas no se distribuyen; las publicaciones están citadas en los informes.
- **Notas de la búsqueda de antecedentes.** Algunas filas de la tabla de hallazgos citan `analisis/ds/ant_*` (por ejemplo, `ant_incahuasi/novedad.csv` y `ant_resto/informe.md`). Esas carpetas no se distribuyen porque contienen textos con derechos; las obras están citadas en `analisis/paquete_revision/antecedentes.md`.
- **Archivos intermedios regenerables y los scripts de lanzamiento de agentes.** La bitácora de trabajo (`analisis/SINTESIS.md`) sí está, sin notas administrativas. Las entradas que se corrigieron después llevan una nota que remite a la corrección.

## Datos y licencias

- **Open Khipu Repository (OKR)**, v2.1.0. DOI [10.5281/zenodo.18025748](https://doi.org/10.5281/zenodo.18025748). Licencia MIT.
- **Khipu Field Guide (KFG)**, que edita y mantiene Ashok Khosla. Usamos la versión del paquete de datos que acompaña a Medrano, M. y Khosla, A. (2024), *How can data science contribute to understanding the khipu code?*, *Latin American Antiquity*. Repositorio v2.1.0, DOI [10.5281/zenodo.10472429](https://doi.org/10.5281/zenodo.10472429). Licencia MIT.

`analisis/datos/cuerdas.csv` se deriva de KFG. Las erratas que encontramos en ambas bases se describen en el hallazgo C26.

El mapa del ensayo usa los contornos de **Natural Earth** (1:50m, dominio público), a través del paquete `world-atlas` (v2.0.2). Las imágenes del ensayo son de dominio público (Museo de Arte de Cleveland; Locke 1912; Guamán Poma, hacia 1615).

**Licencia de este repositorio.** El código y los datos derivados van bajo MIT ([`LICENSE`](LICENSE)), y los textos bajo CC BY 4.0 ([`LICENSE-texts.md`](LICENSE-texts.md)).

## Limitaciones

- **No hemos visto ningún objeto.** En Inkawasi, KFG y OKR son dos codificaciones de la misma lectura (hallazgo K10), así que no contamos con una relectura independiente.
- **Varios hallazgos son post hoc:** K01, K03 y K04. Están marcados como tales y necesitan confirmación con datos nuevos.
- **Los negativos tienen potencia limitada.** Se leen como “no detectable con esta potencia”, no como “no existe”.
- **La búsqueda de antecedentes es incompleta** en varios hallazgos marcados como “nuevo”; la columna `nuevo_o_publicado` lo indica.

## Cómo citar

> dariodemh (2026). *Quipus: análisis computacional del corpus digital (v2.1.0)* [repositorio de código y datos]. Zenodo. https://doi.org/10.5281/zenodo.24579814 · https://github.com/dariodemh/quipus

Si usan los datos, citen también OKR y Medrano y Khosla (2024).
