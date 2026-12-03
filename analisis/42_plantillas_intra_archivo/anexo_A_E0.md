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
