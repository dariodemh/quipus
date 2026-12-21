"""Comprueba que cada archivo de MANIFEST_SHA256.csv conserva la huella con la que se selló.
Uso: python analisis/35_preregistros/verificar_manifiesto.py      Sale con código 1 si algo no cuadra.

Si un archivo se selló más de una vez, vale la última entrada; las anteriores se listan como reemplazadas.
Los saltos de línea de los archivos sellados están fijados en .gitattributes."""
import csv, hashlib, sys
from pathlib import Path

DIR = Path(__file__).resolve().parent
filas = list(csv.DictReader(open(DIR / 'MANIFEST_SHA256.csv', encoding='utf-8')))
ultima = {f['archivo']: f['id'] for f in filas}
huella = lambda b: hashlib.sha256(b).hexdigest()

bien, reemplazadas, mal = 0, [], []
for f in filas:
    p = DIR / f['archivo']
    if not p.exists():
        mal.append(f"{f['id']}: no existe {f['archivo']}")
        continue
    b = p.read_bytes()
    if huella(b) == f['sha256']:
        bien += 1
    elif ultima[f['archivo']] != f['id']:
        reemplazadas.append(f"{f['id']}: reemplazada por {ultima[f['archivo']]}")
    else:
        lf = b.replace(b'\r\n', b'\n')
        solo_eol = f['sha256'] in (huella(lf), huella(lf.replace(b'\n', b'\r\n')))
        mal.append(f"{f['id']}: {f['archivo']} " + (
            'solo difiere en los saltos de línea (vuelve a extraerlo con git checkout)' if solo_eol else 'tiene otro contenido'))

print(f'{bien} de {len(filas)} entradas coinciden')
for r in reemplazadas:
    print('  reemplazada ·', r)
for m in mal:
    print('  NO CUADRA ·', m)
sys.exit(1 if mal else 0)
