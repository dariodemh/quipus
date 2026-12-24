"""Corrección de diciembre de 2026: ¿omite UR1084 (París) 8 de las 14 cuerdas 222 de HP055 (Lima)?

`copias.py` quita las cuerdas sin nudos antes de alinear, así que contaba como omitida una cuerda
que en el otro quipu está registrada como perdida («Missing»). Aquí se mira qué hay en ese sitio.
Uso: python verificacion_222.py > verificacion_222_salida.txt
"""
from pathlib import Path

import pandas as pd
from scipy import stats

AQUI = Path(__file__).resolve().parent
F = pd.read_csv(AQUI / "filas_alineadas.csv")
F = F[(F.A == "HP055") & (F.B == "UR1084")].reset_index(drop=True)
C = pd.read_csv(AQUI.parent / "36_corpus_maestro/maestro_cuerdas.csv", low_memory=False)
P = C[(C.kh_id == "KH0097") & (C.nivel == 0)].reset_index(drop=True)
pos = {c: i for i, c in enumerate(P.cuerda)}


def hueco(i):
    """Cuerdas de UR1084 sin valor entre las dos vecinas alineadas de la fila i."""
    ant = F.cuerda_B[:i].dropna().iloc[-1]
    sig = F.cuerda_B[i + 1:].dropna().iloc[0]
    z = P.iloc[pos[ant] + 1:pos[sig]]
    return z[z.valor.fillna(0) == 0]


print("Cuerdas 222 de HP055 sin pareja en UR1084:")
perdidas = 0
for i, d in F[(F.clase == "solo_A") & (F.valor_A == 222)].iterrows():
    z = hueco(i)
    falta = z[z.notas == "Missing"].cuerda.tolist()
    perdidas += bool(falta)
    print(f"  {d.cuerda_A:5s} -> " + (f"{', '.join(falta)}: «Missing» en la base" if falta else "ninguna cuerda registrada"))
print(f"Con cuerda perdida en ese sitio: {perdidas} de 8. Sin registro: {8 - perdidas} de 8.")
assert perdidas == 6

solas = F[F.clase == "solo_A"]
libres = solas[[len(hueco(i)) == 0 for i in solas.index]]
span = F[F.valor_A.notna()]
N, T = len(span), int((span.valor_A == 222).sum())
k = int((libres.valor_A == 222).sum())
print(f"Cuerdas de HP055 sin pareja: {len(solas)}; sin ninguna cuerda vacía enfrente: {len(libres)} ({', '.join(libres.cuerda_A)}).")
print(f"De esas, 222: {k} de {T}; hipergeométrica p = {stats.hypergeom.sf(k - 1, N, T, len(libres)):.3f} (sin corregir). Antes: 8 de 14, p = 1e-5.")

m = F[(F.largo_A > 0) & (F.largo_B > 0) & F.valor_A.notna() & F.valor_B.notna()]
d = m[m.clase != "exacta"]
for nombre, x in (("todas las alineadas", m), ("solo las discordantes", d)):
    print(f"Largos, {nombre}: n = {len(x)}, rho = {stats.spearmanr(x.largo_A, x.largo_B)[0]:.2f}, "
          f"diferencia absoluta mediana = {(x.largo_A - x.largo_B).abs().median():.1f} cm")
