"""Extrae de los datos del repo quipus lo que necesitan las figuras del artículo. Salida: datos.json"""
import json, re, sys, os
import pandas as pd

R = sys.argv[1]            # raíz del repo quipus
OUT = sys.argv[2]
SCR = os.path.dirname(os.path.abspath(OUT))
d = pd.read_csv(f'{R}/analisis/datos/cuerdas.csv', low_memory=False)
d['color'] = d['color'].fillna('').astype(str).map(lambda s: re.sub(r'\([^)]*\)', '', s))
Q = lambda k: d[d.kfg == k]
D = {}

def knots(s):
    """'4S(4.5,Z),400;...' -> [[n, tipo, pos_cm, valor], ...]"""
    out = []
    if not isinstance(s, str): return out
    for m in re.finditer(r'(\d+)([SLE])\(([\d.]+|nan)?,?([SZU]?)\),(\d+)', s):
        n, t, pos, _, v = m.groups()
        out.append([int(n), t, float(pos) if pos and pos != 'nan' else None, int(v)])
    return out

def cord(r):
    return dict(c=r.cuerda, v=None if pd.isna(r.valor) else int(r.valor), col=r.color, k=knots(r.nudos),
                l=None if pd.isna(r.largo) else float(r.largo))

# --- cuerda de ejemplo y p180
w = Q('UR278')
D['ej415'] = cord(w[w.cuerda == 'p1'].iloc[0])
D['p180'] = cord(w[w.cuerda == 'p180'].iloc[0])

# --- UR278: filas de 9
filas = []
for g, x in w[w.nivel == 0].groupby('grupo'):
    if len(x) != 9: continue
    filas.append(dict(g=int(g), cel=[cord(r) for r in x.itertuples()]))
D['ur278'] = filas

# --- UR270: P y S1 por grupo de 9; emparejar con UR278
u = Q('UR270')
grupos = []
for g, x in u[u.nivel == 0].groupby('grupo'):
    if len(x) != 9: continue
    cel = []
    for r in x.itertuples():
        s = u[(u.padre == r.cuerda) & (u.nivel == 1)]
        s1 = s.iloc[0] if len(s) else None
        cel.append(dict(P=cord(r), S=cord(s1) if s1 is not None else None))
    suma = [(c['P']['v'] or 0) + ((c['S'] or {}).get('v') or 0) for c in cel]
    best, bg = -1, None
    for f in filas:
        vals = [c['v'] for c in f['cel']]
        n = sum(a == b for a, b in zip(suma, vals))
        if n > best: best, bg = n, f['g']
    grupos.append(dict(g=int(g), cel=cel, suma=suma, destino=bg if best >= 6 else None, exactas=best))
D['ur270'] = grupos

# --- mini-quipus reales del archivo del maní para Figura 5b (entrega 1653 y muestras representativas)
def _grupo_cuerdas(kfg, g, max_n=None, con_subs=False):
    sub = Q(kfg)
    p = sub[(sub.nivel == 0) & (sub.grupo == g)]
    if max_n is not None:
        p = p.iloc[:max_n]
    out = []
    for r in p.itertuples():
        item = cord(r)
        if con_subs:
            s = sub[(sub.padre == r.cuerda) & (sub.nivel == 1)]
            if len(s):
                item['s'] = cord(s.iloc[0])
        out.append(item)
    return out

D['archivo_quipus'] = {
    'UR270':  dict(g=0,  c=_grupo_cuerdas('UR270',  0, None, True)),
    'UR278':  dict(g=21, c=_grupo_cuerdas('UR278', 21, None, False)),
    'UR273B': dict(g=9,  c=_grupo_cuerdas('UR273B', 9, None, False)),
    'UR273A': dict(g=9,  c=_grupo_cuerdas('UR273A', 9, None, False)),
    'UR275':  dict(g=16, c=_grupo_cuerdas('UR275', 16, None, False)),
    'UR266':  dict(g=25, c=_grupo_cuerdas('UR266', 25, None, False)),
    'UR269':  dict(g=5,  c=_grupo_cuerdas('UR269',  5, 5,    True)),
    'UR268':  dict(g=1,  c=_grupo_cuerdas('UR268',  1, 6,    True)),
    'UR272':  dict(g=1,  c=_grupo_cuerdas('UR272',  1, 5,    True)),
    'UR277':  dict(g=2,  c=_grupo_cuerdas('UR277',  2, 5,    True)),
    'UR276':  dict(g=0,  c=_grupo_cuerdas('UR276',  0, 5,    True)),
    'UR279':  dict(g=0,  c=_grupo_cuerdas('UR279',  0, 5,    True)),
}

# --- totales de fila de UR278 y destino en el libro (tabla traducida)
t = pd.read_csv(f'{R}/analisis/29_lectura_incahuasi/tabla_traducida.csv')
tot = t[(t.quipu == 'UR278') & t.rol.str.contains('total del registro')]
D['totales'] = [dict(g=int(r.grupo), v=int(r.valor), enlace=r.enlace) for r in tot.itertuples()]

# --- UR273A + UR273B por número de grupo
# la prueba original (13_sistema_incahuasi/04_componentes.py) compara 18 registros; en g6 la primera cuerda de UR273A
# es la cuota fija de 30, que 29_lectura ya no llama cabecera, pero el registro entra en la cuenta de 8/18
cab = t[t.quipu.isin(['UR273A', 'UR273B']) & t.rol.str.contains('cabecera del componente|cuota fija del componente')]
A = cab[cab.quipu == 'UR273A'].groupby('grupo').valor.first()
B = cab[cab.quipu == 'UR273B'].groupby('grupo').valor.first()
ocho = {2950, 1653, 1737, 1827, 1780, 2247, 1765, 1506}
D['ab'] = [dict(g=int(g), a=int(A[g]), b=int(B[g]), s=int(A[g] + B[g]), hit=int(A[g] + B[g]) in ocho)
           for g in sorted(set(A.index) & set(B.index))]
assert len(D['ab']) == 18 and sum(r['hit'] for r in D['ab']) == 8, D['ab']

# --- perfil de columnas
comp = [[c['v'] for c in f['cel']] for f in filas if all(c['v'] for c in f['cel'])]
D['perfil'] = dict(filas=comp, bambamarca=[104, 75, 78, 68, 49, 75, 67, 30, 27])

# --- KH0049 y UR122 en bloques de 18
def bloques(k):
    v = [None if pd.isna(x) else int(x) for x in Q(k)[Q(k).nivel == 0].valor]
    return [v[i:i + 18] for i in range(0, len(v), 18)]
D['kh0049'] = bloques('KH0049'); D['ur122'] = bloques('UR122')

# --- UR040
x = Q('UR040'); D['ur040'] = [dict(col=r.color, v=None if pd.isna(r.valor) else int(r.valor)) for r in x[x.nivel == 0].itertuples()]

# --- UR1107 / UR237: mismas cuerdas, etiquetas de color
v = pd.read_csv(f'{R}/analisis/14_copias/verificacion_UR1107_UR237.csv')
D['ur1107'] = [dict(a=r.color_A, b=r.color_B, va=r.valor_A, vb=r.valor_B) for r in v.itertuples()]

# --- un cero real: MM018 p29 = 1202 (millar, centena, hueco, unidades)
r = Q('MM018'); D['cero'] = dict(kfg='MM018', **cord(r[r.cuerda == 'p29'].iloc[0]))

# --- red de copias
p = pd.read_csv(f'{R}/analisis/33_estematica/pares_copia.csv')
p = p[p.nivel.str.match(r'^(bien apoyado|apoyado|propuesto)')]
D['copias'] = [dict(a=r.kfg_a, b=r.kfg_b, ma=r.museo_A, mb=r.museo_B, pa=r.procedencia_A, pb=r.procedencia_B,
                    ex=int(r.exactas), al=int(r.alineadas), nivel=r.nivel) for r in p.itertuples()]

# --- atlas
a = pd.read_csv(f'{R}/analisis/28_atlas_generos/atlas.csv')
e = pd.read_csv(f'{R}/analisis/28_atlas_generos/enmiendas.csv')
gen = dict(zip(a.kfg, zip(a.genero, a.confianza)))
for r in e.itertuples(): gen[r.kfg] = (r.genero_nuevo, r.confianza)
D['atlas'] = [dict(k=k, g=g, c=c, p=str(pr)) for (k, (g, c)), pr in zip(gen.items(), a.procedencia)]

# --- fichas del lector (líneas con etiqueta, por sección); las .en.txt son traducciones a mano de la salida del lector
for clave, suf in [('fichas', ''), ('fichas_en', '.en')]:
    fich = {}
    for k in ['UR278', 'KH0049', 'UR040', 'UR1104']:
        sec, out = None, []
        for line in open(f'{SCR}/ficha_{k}{suf}.txt', encoding='utf-8'):
            if line.startswith('## '): sec = line[3:].strip()
            m = re.match(r'- \[([A-ZÁ ]+)\] (.*?)\s*$', line)
            if m and sec: out.append([sec, m.group(1), m.group(2)])
        fich[k] = out
    D[clave] = fich
assert [len(v) for v in D['fichas'].values()] == [len(v) for v in D['fichas_en'].values()], 'las fichas .en no cuadran con las originales'

# --- mapa
# --- mapa: Natural Earth 1:50m (dominio público), vía el paquete world-atlas 2.0.2 (TopoJSON)
topo = json.load(open(f'{SCR}/descargas/countries-50m.json'))
(sx, sy), (tx0, ty0) = topo['transform']['scale'], topo['transform']['translate']
def arco(i):
    pts, x, y = [], 0, 0
    for dx, dy in topo['arcs'][i if i >= 0 else ~i]:
        x, y = x + dx, y + dy
        pts.append((x * sx + tx0, y * sy + ty0))
    return pts if i >= 0 else pts[::-1]
def anillo(idx, caja=(-86, -62, -23, 4)):
    """une los arcos y recorta a la caja (las partes de fuera quedan pegadas al borde, fuera de la vista)"""
    out = []
    for i in idx:
        out += arco(i)[1 if out else 0:]
    if not any(caja[0] < x < caja[1] and caja[2] < y < caja[3] for x, y in out):
        return []
    out = [(round(min(max(x, caja[0]), caja[1]), 2), round(min(max(y, caja[2]), caja[3]), 2)) for x, y in out]
    # ponytail: decimación simple (salta puntos a menos de 0,06° del anterior); basta a la escala del mapa
    keep = [out[0]]
    for x, y in out[1:]:
        if abs(x - keep[-1][0]) + abs(y - keep[-1][1]) > .06:
            keep.append((x, y))
    return [list(p) for p in keep]
paises = {}
for geo in topo['objects']['countries']['geometries']:
    nombre = geo['properties']['name']
    if nombre in ('Peru', 'Ecuador', 'Colombia', 'Brazil', 'Bolivia', 'Chile'):
        polis = geo['arcs'] if geo['type'] == 'MultiPolygon' else [geo['arcs']]
        paises[nombre] = [a for a in (anillo(p[0]) for p in polis) if len(a) > 3]
D['peru'] = paises.pop('Peru')
D['vecinos'] = [a for v in paises.values() for a in v]

# --- v2: datos verificados de Bloques A-D (P01-P06) para las figuras interactivas 23-27
p1 = json.load(open(f'{R}/analisis/36_corpus_maestro/resultados_P01.json', encoding='utf-8'))
p2 = json.load(open(f'{R}/analisis/37_bloque_B/resultados_P02.json', encoding='utf-8'))
p3 = json.load(open(f'{R}/analisis/37_bloque_B/resultados_P03.json', encoding='utf-8'))
p4 = json.load(open(f'{R}/analisis/38_bloque_C/resultados_P04.json', encoding='utf-8'))
p5 = json.load(open(f'{R}/analisis/38_bloque_C/resultados_P05.json', encoding='utf-8'))
p6 = json.load(open(f'{R}/analisis/39_bloque_D/resultados_P06.json', encoding='utf-8'))
by_id = lambda doc, tid: next(x for x in doc['familia_holm'] if x['test_id'] == tid)

p11, p13b, p14 = by_id(p1, 'P01.1'), by_id(p1, 'P01.3b'), by_id(p1, 'P01.4')
p34 = by_id(p3, 'P03.4')
tlim = json.load(open(f'{R}/analisis/43_totalizacion_singleton/anexo_posthoc_T_P08b.json', encoding='utf-8'))['P08b1_estratificado']['solo_TOP_CORD_T_estricto']
D['v2_oos'] = [
    dict(id='P01.1', obs=round(p11['obs_tasa'] * 100, 1), exp=round(p11['exp_tasa'] * 100, 1),
         frac=f"{p11['obs_aciertos']}/{p11['n_grupos']}", ph='0.017'),
    # recuento sin duplicados y en ambos sentidos (P08b §6.2); el congelado, 53/174, tenía >= 19 auto-igualaciones
    dict(id='P01.3b', obs=round(100 * tlim['T_obs'] / tlim['N'], 1), exp=round(100 * tlim['E_M_grp'] / tlim['N'], 1),
         frac=f"{tlim['T_obs']}/{tlim['N']}", ph=str(tlim['p_prim']), posthoc=True),
    dict(id='P01.4', obs=round(100 * p14['n_sig_p001'] / p14['n_quipus'], 1),
         exp=round(100 * p14['exp_p001'] / p14['n_quipus'], 1),
         frac=f"{p14['n_sig_p001']}/{p14['n_quipus']}", ph='<1e-4'),
    dict(id='P03.4', obs=round(100 * p34['solo_colgantes']['obs'] / p34['n_grupos'], 1),
         exp=round(100 * p34['solo_colgantes']['nulo_medio'] / p34['n_grupos'], 1),
         frac=f"{p34['solo_colgantes']['obs']}/{p34['n_grupos']}", ph='0.002'),
]
D['qu005'] = p3['post_hoc_E03_6_QU005']['bloques']

p42, p43 = by_id(p4, 'P04.2'), by_id(p4, 'P04.3')
D['v2_fisica'] = dict(
    lum_con_w=p42['con_W']['med_rho_global'],
    lum_sin_w=p42['sin_W']['med_rho_global'],
    lum_sin_w_tr=[dict(tr=k, n=v['n'], rho=v['med_rho']) for k, v in p42['sin_W']['por_transcriptor'].items() if v['n'] >= 10],
    seg_obs=p43['n_sig_p005'], seg_n=p43['n_quipus_elegibles'], seg_exp=p43['exp_p005'],
    perm=dict(museo=p4['descriptivo_D04_5']['R2_museo'],
              capturista=p4['descriptivo_D04_5']['R2_created_by'],
              sitio=p4['descriptivo_D04_5']['R2_sitio']),
)

p51, p52, p54, p55, p56 = by_id(p5, 'P05.1'), by_id(p5, 'P05.2'), by_id(p5, 'P05.4'), by_id(p5, 'P05.5'), by_id(p5, 'P05.6')
D['v2_audit26'] = dict(
    rv=[p51['cohorte_completa_sin_top100']['q_fy_lt005'], p51['cohorte_completa_sin_top100']['q_runs_lt005'], p51['cohorte_completa_sin_top100']['n']],
    ml=[p52['f1_estratificado_sin_U'], p52['f1_agrupado_por_sitio_sin_U']],
    kcat_r2=[round(p54['R2_clave_local_intra_quipu'] * 100, 1), round(p54['R2_etiqueta_global_obs'] * 100, 2)],
    zenil=[p56['rewiring_b1_quipu_fibra_torsion']['z'], p56['rewiring_b2_quipu_grupo_magnitud']['z']],
    kcat_sum=[round(p55['tasa_obs'] * 100, 2), round(p55['tasa_nula'] * 100, 2)],
)

p61, p63, p64 = by_id(p6, 'P06.1'), by_id(p6, 'P06.3'), by_id(p6, 'P06.4')
D['v2_col'] = dict(
    lodo=round(p61['balanced_acc_LODO'] * 100, 1),
    loso=round(p61['balanced_acc_LOSO'] * 100, 1),
    fpr=round(p63['FPR_sinteticos_1000'] * 100, 1),
    listas=[dict(id=x['doc_id'].replace('PAR1992_', 'Pärssinen ').replace('CHI_3_1a_Chucuito_1567_Poblacion', 'Chucuito 1567'),
                 n=x['n'], rho=x['rho'], cv=x['cv']) for x in p64['listas']],
)

json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print({k: (len(v) if hasattr(v, '__len__') else v) for k, v in D.items()})
print('cero', D.get('cero')); print('ur270 destinos', [(x['g'], x['destino'], x['exactas']) for x in grupos])
print('ab', D['ab']); print('copias', len(D['copias']))
