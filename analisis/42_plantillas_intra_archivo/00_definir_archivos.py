"""P07b v1.1 — Etapa E0: definición a priori de archivos, deduplicación, etiquetas P07 y denominadores.

Lee exclusivamente metadatos del Corpus Maestro, secuencias de color de `maestro_cuerdas.csv` (solo para
contar permutaciones distintas de N2, filtro B8), listas de copias conocidas e identificadores/rangos de los
resultados de P07 (sin ejecutar ningún alineamiento).
Produce:
  - analisis/42_plantillas_intra_archivo/archivos_P07b.csv
  - analisis/42_plantillas_intra_archivo/pares_P07b.csv
  - analisis/42_plantillas_intra_archivo/duplicados_excluidos_P07b.csv
  - analisis/42_plantillas_intra_archivo/pares_no_rechazables_N2_P07b.csv
  - analisis/42_plantillas_intra_archivo/denominadores_P07b.json
  - analisis/42_plantillas_intra_archivo/anexo_A_E0.md

Cambios v1.0 -> v1.1 (equipo rojo): [E5] B1, R2 sinónimos de museo, B2 (D1–D4 solo entre fuentes distintas,
autoprueba y deduplicación también inter-archivo), B3 (R3.6–R3.9 y clave por conjunto de componentes),
B4 (unidades de archivo), B5 (ablación de denominadores), B6 (`p_forzado_1`), B8 (filtro de Tarone N2),
R1 (regla de w_LOTE), R4, R7 ([E3] > 8) y R9 (diferencias [E1]).
"""
import hashlib
import itertools
import json
import math
import pathlib
import re
import sqlite3
import unicodedata
from collections import Counter

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = pathlib.Path(__file__).resolve().parent
OUT_DIR.mkdir(parents=True, exist_ok=True)
(OUT_DIR / "trazas").mkdir(parents=True, exist_ok=True)

INPUT_HASHES = {
    "analisis/36_corpus_maestro/maestro_quipus.csv": "39941d3e6382cf48bb7ea2b2d2e91ecda35e48fc515489d587eae14f429b16f0",
    "analisis/36_corpus_maestro/maestro_cuerdas.csv": "52e308dfd510f20cc2b8ad6e12a68e81ed05d9fab031d0faa3685353e2c41a4f",
    "analisis/04_concordancias/resultados/pares_significativos.csv": "c293329951ba15861a9f53e72ddc578fe0ff04133fae0223905dee42f57fed6d",
    "analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json": "0a711570bea3f05f0da36a5754a1169921e1da286122b3f5e9bf25c84b56a407",
    "analisis/14_copias/pares_resumen.csv": "25c6ccafd3339a72f69c726940e20f786d64a598729445e004a5c7db5d0459e8",
    "analisis/22_formularios/archivos.py": "cf6a6664111de8180d0b8a2789a423f4a06ad0b4abbc1e61e296af62e66f725a",
    "analisis/22_formularios/formularios.csv": "73fcde2f63e8c74bac0e26c4c0e322071bdde2b90e44060d348cda9398cfb6e0",
    "analisis/40_copias_plantilla/cohorte_A_resultados.csv": "132d6ab7b59beff3bc7a67796817549954b2133c92ff2ec1cef6d81d20a6debb",
    "analisis/40_copias_plantilla/cohorte_B_resultados.csv": "f29732ab12237d5d55d9f236e480fe33b4f18a11de692a42d5c7f6d517a8fc9d",
    "analisis/35_preregistros/P07_copias_plantilla.md": "ac13f52d8806e85bcc710839004f5c02a4601b8a5517d1b2eb36de8e9b9fa9a0",
    "data/external/open-khipu-repository/data/khipu.db": "607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db",
}

ALPHA_F2 = 0.05           # alfa del filtro de Tarone (B8) y del caso más liberal de Holm
ALPHAS_HOLM = (0.05 / 3.0, 0.025, 0.05)
W_LOTE_NOMINAL = 5.0      # R1
FRAC_LOTE_MIN, FRAC_LOTE_MAX = 0.15, 0.50
D_CAP = 10**12
E3_UMBRAL = 8             # R7
E5_MIN_VALOR = 50         # B1
E5_FRAC = 0.50

# Referencias medidas de §1.5 v1.0 (archivos.py sobre metadatos) y valores E0 de v1.0, para B5.
REFERENCIA_V10 = {"mA_LOTE": 323, "mA_PROC": 2002, "mA": 2325, "mB_LOTE": 216, "mB_PROC": 2181, "mB": 2397, "m_F2": 4722}
E0_V10 = {"mA_LOTE": 341, "mA_PROC": 1638, "mA": 1979, "mB_LOTE": 172, "mB_PROC": 2043, "mB": 2215, "m_F2": 4194}


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_inputs() -> None:
    for rel, expected in INPUT_HASHES.items():
        got = sha256_file(ROOT / rel)
        if got != expected:
            raise RuntimeError(f"PROTOCOLO_INVALIDO: SHA-256 mismatch en {rel}: got={got}, expected={expected}")


def s_(x) -> str:
    return str(x).strip() if pd.notna(x) else ""


def fold(s: object) -> str:
    """Sin acentos, casefold, solo [a-z0-9#: ] con espacios colapsados."""
    t = unicodedata.normalize("NFKD", str(s))
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).casefold()
    t = re.sub(r"[^a-z0-9#:]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def get_reg(row) -> str:
    as_id, ur_id, kfg_id = s_(row["as_id"]), s_(row["ur_id"]), s_(row["kfg_id"])
    if as_id != "" or (ur_id.startswith("UR1") and len(ur_id) >= 6):
        return "AS"
    m = re.match(r"^([A-Z]+)", kfg_id)
    return m.group(1) if m else "UNK"


# ----------------------------------------------------------------------------------------------
# R2: museo canónico (sinónimos y erratas evidentes; tabla congelada, ver Anexo A.1.2)
# ----------------------------------------------------------------------------------------------
MUSEO_SINONIMOS = {
    "ethnologisches museum berlin": [
        "Museum für Völkerkunde, Berlin", "Ethnologisches Museum, Berlin, Germany", "Ethnologisches Museum",
    ],
    "mnaahp pueblo libre": [
        "Museo Nacional de Arqueología, Antropología e Historia del Perú",
        "Museo Nacional de Arqueología, Antropología e Historia de Perú",
        "Museo Nacional de Arqueología, Antropología, e Historia del Perú",
        "Museo Nacional de Arqueologia, Antropologia e Historia del Peru",
        "Museo Nacional de Arqueologia, Anthropologia e Historia del Peru",
        "Museo Nacional de Arqueologia, Anthropologia e Histora del Peru",
        "Museo Nacional de Arqueologia, Antropologia e Historia Nacional del Peru",
        "Museo Nacion de Arqueologia, Anthropologia e Historia del Peru",
        "Museo Nacional de Historia, Archaeología y Antropología de Perú",
        "Museo Nac., Pueblo Libre",
    ],
    "proyecto incahuasi": [
        "Proyecto Incahuasi", "Projecto Incahuasi", "Proyecto Inahuasi", "Proyecto Incahausi",
        "Projecto Arqueologico Incahuasi",
    ],
    "musee du quai branly": [
        "Musee Quai Branly", "Musee Quai Branly, Paris, France", "Musee de l Homme, Paris, France",
    ],
    "banco central de reserva del peru": [
        "Banco Central de la Reserva", "Banco Central de la Reserva del Peru", "Museo Central - Banco Central de Reserva",
    ],
    "british museum": ["British Museum", "The British Museum"],
    "museo amano": ["Museo Amano", "Museo Amano, Lima, Peru"],
    "landesmuseum hannover": ["Landesmuseum Hannover", "Niedersächsische Landesmuseum, Hanover, West Germany"],
    "markk hamburg": [
        "Museum Fur Volkerkunde, Hamburg, Germany",
        "Museum am Rothenbaum, Kulturen und Kunste der Welt (MARKK), Hamburg. Formerly Museum fur Volkerkunde",
    ],
    "phoebe hearst museum berkeley": ["Lowie Museum, University of California, Berkeley", "Phoebe Hearst Museum of Anthropology"],
    "coleccion privada anna maria soldi": ["Private Collection: Anna Maria Soldi", "owner Ana Maria Soldi, Lima, Peru"],
}
MUSEO_NO_FUSIONADOS = {
    "Museo Nacional, Lima, Peru": "ambiguo (puede ser el antiguo Museo Nacional o el MNAAHP); numeración `17/5xx` propia",
    "Museo de Ica, Ica, Peru": "ambiguo frente a `Museo Regional de Ica`; numeración ordinal distinta",
    "On loan to Ica Museum": "préstamo; institución depositaria no identificable con certeza",
    "Museum Fur Volkerkunde, Munich, W. Germany": "institución distinta (Múnich)",
    "Museum fur Volkerkunde, Leipzig": "institución distinta (Leipzig)",
    "Museum fur Volkerkunde, Vienna": "institución distinta (Viena)",
}
_MUSEO_MAP = {fold(v): canon for canon, vs in MUSEO_SINONIMOS.items() for v in vs}
MUSEO_VACIO = {"", "unknown", "nan"}

# R3.9: sede (distrito) de museos depositarios no de sitio. Solo distritos: Lima/Ica ya caen en R3.7.
MUSEO_SEDE = {
    "museo larco": {"pueblo libre"},
    "mnaahp pueblo libre": {"pueblo libre"},
    "museo amano": {"miraflores"},
    "museo de la nacion lima peru": {"san borja"},
    "banco central de reserva del peru": {"cercado de lima"},
}


def canon_museo(m: object) -> str:
    if pd.isna(m):
        return ""
    f = fold(m)
    return _MUSEO_MAP.get(f, f)


# ----------------------------------------------------------------------------------------------
# Inventarios: [E2] y [E5]
# ----------------------------------------------------------------------------------------------
def parse_inv_e2(s: object):
    """Normalización de inventario §1.2 con protección [E2] para números compuestos."""
    if pd.isna(s):
        return None
    raw = str(s).strip()
    if not raw or raw.lower() in {"nan", "unknown", "none", "?", "-", "n/a"}:
        return None
    m = re.match(r"^\s*([A-Za-z.# ]*?)\s*(\d+)", raw)
    if not m:
        return None
    pref = m.group(1).upper().strip()
    rest = raw[m.start(2):]
    if re.search(r"\d+\s*[./-]\s*\d+", rest):
        m_comp = re.match(r"^(\d+(?:\s*[./-]\s*\d+)+)", rest)
        if m_comp:
            nums = tuple(int(x) for x in re.findall(r"\d+", m_comp.group(1)))
            return (pref, nums)
    return (pref, (int(m.group(2)),))


def parse_inv_ref(s: object):
    """`invn` de archivos.py (sin [E2]); solo para la ablación B5."""
    m = re.match(r"^\s*([A-Za-z.# ]*?)\s*(\d+)", str(s))
    return (m.group(1).upper().strip(), (int(m.group(2)),)) if m else None


def inv_consecutive(na, nb) -> bool:
    if na[0] != nb[0]:
        return False
    ta, tb = na[1], nb[1]
    if len(ta) != len(tb) or ta[:-1] != tb[:-1]:
        return False
    return abs(ta[-1] - tb[-1]) <= 1


def sin_prefijo(pref: str) -> bool:
    """[E5] `#` y `No.` son marcas de número, no prefijos de serie."""
    return re.sub(r"[#.\s]", "", pref) in {"", "NO"}


# ----------------------------------------------------------------------------------------------
# R3: procedencia concreta (v1.1)
# ----------------------------------------------------------------------------------------------
MALAS_EXACT = {"unknown", "peru", "nan", "", "desconocido", "desconocida", "n/a", "none"}
RE_PROX = re.compile(r"(?i)\bnear\b|\bcerca de\b|\balrededores\b")
RE_COSTA = re.compile(
    r"(?i)^\s*(the\s+)?(peru(vian)?\s+)?((north|south|central|northern|southern|central)\s+)?"
    r"(coast|costa|highlands?|sierra)(\s+of\s+peru|\s+peruana|\s+del\s+per[uú])?\s*$"
)
RE_MULTI = re.compile(r"\bbetween\b|\bentre\b|/|\bor\b|\bo\b")                      # R3.6 (sobre fold + '/')
RE_COLECCION = re.compile(r"gaffron|estate|collection|coleccion|sammlung")           # R3.8 (sobre fold)
GENERICO = {
    "costa", "coast", "sur", "south", "norte", "north", "central", "centro", "region", "valle", "valley",
    "sierra", "highlands", "highland", "peru", "southern", "northern",
}
VACIAS = {"de", "del", "la", "las", "los", "el", "the", "of", "and", "y", "en", "in", "a", "an"}
DEPARTAMENTOS = [
    "amazonas", "ancash", "apurimac", "arequipa", "ayacucho", "cajamarca", "callao", "cusco", "cuzco",
    "huancavelica", "huanuco", "ica", "junin", "la libertad", "lambayeque", "lima", "loreto", "madre de dios",
    "moquegua", "pasco", "piura", "puno", "san martin", "tacna", "tumbes", "ucayali",
]
PAISES = ["peru", "chile", "bolivia", "ecuador", "argentina", "colombia"]
PROC_ERRATAS = {r"\bpachacmac\b": "pachacamac"}
RE_ETIQUETA = re.compile(r"^\s*fundort\s*:\s*")


def toponimos(texto_fold: str) -> list[str]:
    t = texto_fold
    for ph in sorted(DEPARTAMENTOS + PAISES, key=len, reverse=True):
        t = re.sub(rf"\b{ph}\b", " ", t)
    toks = re.findall(r"[a-z0-9]+", t)
    return [w for w in toks if w not in GENERICO and w not in VACIAS and not w.isdigit() and len(w) >= 2]


def norm_componente(c: str) -> str:
    f = fold(c)
    for pat, rep in PROC_ERRATAS.items():
        f = re.sub(pat, rep, f)
    f = RE_ETIQUETA.sub("", f)
    return f.replace(":", " ").strip()


def clave_procedencia(p: str) -> str:
    comps = {norm_componente(c) for c in p.split(",")}
    comps = {c for c in comps if c and toponimos(c)}
    return " | ".join(sorted(comps))


def classify_procedencia_v11(proc_raw: object):
    """Devuelve (ok, regla, clave). R3.9 se aplica luego por quipu (depende del museo)."""
    if pd.isna(proc_raw):
        return False, "R3.1_NaN", ""
    p = str(proc_raw).strip()
    f = fold(p)
    if f in MALAS_EXACT or p.casefold() in {"perú"}:
        return False, "R3.1_MALAS_EXACT", ""
    if "?" in p:
        return False, "R3.5_INCIERTA_?", ""
    if RE_PROX.search(p):
        return False, "R3.2_PROXIMIDAD", ""
    if "/" in p or RE_MULTI.search(f):
        return False, "R3.6_MULTI_LOCUS", ""
    if RE_COLECCION.search(f):
        return False, "R3.8_COLECCIONISTA", ""
    if RE_COSTA.match(p):
        return False, "R3.3_REGION_GENERICA", ""
    if f in DEPARTAMENTOS or f in PAISES:
        return False, "R3.4_DEPTO_PAIS", ""
    clave = clave_procedencia(p)
    if not clave:
        return False, "R3.7_MACRO_REGION", ""
    return True, "INCLUIDA", clave


def classify_procedencia_v10(proc_raw: object, exclude_depts: set[str]):
    """Reglas de v1.0 (solo para la ablación B5)."""
    if pd.isna(proc_raw):
        return False, "MALAS_EXACT (NaN)"
    p = str(proc_raw).strip()
    pl = p.casefold()
    if pl in MALAS_EXACT | {"perú"}:
        return False, "R3.1_MALAS_EXACT"
    if "?" in p:
        return False, "R3.5_INCIERTA_?"
    if RE_PROX.search(p):
        return False, "R3.2_PROXIMIDAD"
    if RE_COSTA.match(p):
        return False, "R3.3_REGION_GENERICA"
    if pl in exclude_depts:
        return False, "R3.4_DEPTO_PAIS"
    return True, "INCLUIDA"


def canon_pair(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a < b else (b, a)


def distinct_block_perms(blocks) -> int:
    """Permutaciones distintas de una lista de bloques (idéntico a P07, tope 10**12)."""
    n = len(blocks)
    if n <= 1:
        return 1
    counts = Counter(blocks)
    if n > 20:
        if len(counts) == 1:
            return 1
        log_val = math.lgamma(n + 1) - sum(math.lgamma(c + 1) for c in counts.values())
        if log_val > math.log(1e12):
            return D_CAP
        return min(D_CAP, int(round(math.exp(log_val))))
    num = math.factorial(n)
    den = 1
    for c in counts.values():
        den *= math.factorial(c)
    return min(D_CAP, num // den)


def pesos_R1(m_LOTE: int, m_PROC: int):
    """R1: w_LOTE = 5 si 5 m_LOTE/m_F2 ∈ [0.15, 0.50]; si no, borde más cercano. Peso medio exacto = 1."""
    m_F2 = m_LOTE + m_PROC
    frac = W_LOTE_NOMINAL * m_LOTE / m_F2
    if frac < FRAC_LOTE_MIN:
        w_L = FRAC_LOTE_MIN * m_F2 / m_LOTE
    elif frac > FRAC_LOTE_MAX:
        w_L = FRAC_LOTE_MAX * m_F2 / m_LOTE
    else:
        w_L = W_LOTE_NOMINAL
    w_P = (m_F2 - w_L * m_LOTE) / m_PROC
    return w_L, w_P, frac


def main():
    verify_inputs()
    q = pd.read_csv(ROOT / "analisis/36_corpus_maestro/maestro_quipus.csv")
    c = pd.read_csv(
        ROOT / "analisis/36_corpus_maestro/maestro_cuerdas.csv",
        usecols=["kh_id", "nivel", "tipo", "color", "grupo", "orden"],
    )
    q["reg"] = q.apply(get_reg, axis=1)
    q["museo_canon"] = q["museo"].map(canon_museo)
    kh_to_row = q.set_index("kh_id").to_dict("index")
    KH = list(q["kh_id"])

    id_to_kh = {}
    for _, r in q.iterrows():
        kh = str(r["kh_id"]).strip()
        id_to_kh[kh] = kh
        for col in ("kfg_id", "as_id", "ur_id", "okr_num"):
            v = s_(r[col])
            if v and v not in id_to_kh:
                id_to_kh[v] = kh

    # ------------------------------------------------------------------ [E1] / R9
    kdb_path = ROOT / "data/external/open-khipu-repository/data/khipu.db"
    con = sqlite3.connect(f"file:{kdb_path.as_posix()}?mode=ro", uri=True)
    inv_db = pd.read_sql("SELECT OKR_NUM, MUSEUM_NUM FROM khipu_main", con).drop_duplicates("OKR_NUM")
    con.close()
    m_db = q.merge(inv_db, left_on="okr_num", right_on="OKR_NUM", how="inner")
    e1_compared = len(m_db)
    s1 = m_db["n_inventario"].fillna("").astype(str).str.strip()
    s2 = m_db["MUSEUM_NUM"].fillna("").astype(str).str.strip()
    e1_rows = m_db[s1 != s2][["kh_id", "kfg_id", "museo", "n_inventario", "MUSEUM_NUM"]]
    e1_diffs = [{k: (None if pd.isna(v) else str(v)) for k, v in r.items()} for r in e1_rows.to_dict("records")]

    # ------------------------------------------------------------------ elegibilidad A / B
    p = c[(c["nivel"] == 0) & (c["tipo"] == "p")].copy()
    col_ok = p["color"].notna() & (p["color"].astype(str).str.strip() != "") & (p["color"].astype(str).str.lower() != "nan")
    p_col = p[col_ok]
    elA = set(p_col.groupby("kh_id")["color"].agg(lambda s: len(s) >= 10 and s.nunique() >= 2).pipe(lambda s: s[s].index))
    elA = {k for k in elA if kh_to_row[k]["reg"] != "UNK"}
    p_g = p[p["grupo"].notna()]
    gsz = p_g.groupby(["kh_id", "grupo"]).size()
    elB = set(gsz.groupby("kh_id").agg(lambda s: len(s) >= 5 and s.nunique() >= 2).pipe(lambda s: s[s].index))

    # ------------------------------------------------------------------ B8: D de N2 por quipu (como P07 B3)
    D_quipu, g_quipu = {}, {}
    p_sorted = p_col.sort_values(["kh_id", "orden"])
    for kh, d in p_sorted.groupby("kh_id", sort=False):
        if kh not in elA:
            continue
        cols = d["color"].astype(str).tolist()
        gvals = d["grupo"].fillna(-999999).tolist()
        gs = [0] + [i for i in range(1, len(cols)) if gvals[i] != gvals[i - 1]] + [len(cols)]
        n_grp = len(gs) - 1
        g_quipu[kh] = n_grp
        D_quipu[kh] = distinct_block_perms([tuple(cols[gs[t]:gs[t + 1]]) for t in range(n_grp)]) if n_grp >= 8 else D_CAP

    # ------------------------------------------------------------------ [E5]: museos con inventario ordinal
    inv_by_museo = {}
    for _, r in q.iterrows():
        mu = r["museo_canon"]
        if mu in MUSEO_VACIO:
            continue
        ip = parse_inv_e2(r["n_inventario"])
        if ip is not None:
            inv_by_museo.setdefault(mu, []).append((r["kh_id"], ip))
    e5_tabla = {}
    for mu, lst in inv_by_museo.items():
        n_M = len(lst)
        tope = max(E5_MIN_VALOR, 2 * n_M)
        n_ord = sum(1 for _, (pref, nums) in lst if sin_prefijo(pref) and len(nums) == 1 and nums[0] <= tope)
        e5_tabla[mu] = {"n_M": n_M, "n_ordinal": n_ord, "frac": n_ord / n_M, "tope": tope,
                        "activa": n_ord / n_M >= E5_FRAC and n_M >= 2}
    E5_MUSEOS = {mu for mu, t in e5_tabla.items() if t["activa"]}

    # ------------------------------------------------------------------ R3 v1.1 por quipu
    proc_q = {}
    for _, r in q.iterrows():
        ok, regla, clave = classify_procedencia_v11(r["procedencia"])
        if ok and r["museo_canon"] in MUSEO_SEDE and set(clave.split(" | ")) <= MUSEO_SEDE[r["museo_canon"]]:
            ok, regla, clave = False, "R3.9_SEDE_MUSEO", ""
        proc_q[r["kh_id"]] = (ok, regla, clave)

    # ------------------------------------------------------------------ constructor de archivos (también para la ablación B5)
    def build_archives(e2=True, canon=True, e5=True, r3="v11"):
        A1 = {}
        for _, r in q.iterrows():
            m = re.match(r"^([A-Z]+\d+)", s_(r["kfg_id"]))
            if m:
                A1.setdefault("conjunto:" + m.group(1), set()).add(r["kh_id"])
        A1 = {a: s for a, s in A1.items() if len(s) >= 2}

        iv = []
        for _, r in q.iterrows():
            mu = r["museo_canon"] if canon else (s_(r["museo"]).casefold())
            if mu in MUSEO_VACIO:
                continue
            if e5 and mu in E5_MUSEOS:
                continue
            ip = parse_inv_e2(r["n_inventario"]) if e2 else parse_inv_ref(r["n_inventario"])
            if ip is not None:
                iv.append((r["kh_id"], mu, ip))
        parent = {k: k for k, _, _ in iv}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for (a, ma, na), (b, mb, nb) in itertools.combinations(iv, 2):
            if ma == mb and inv_consecutive(na, nb):
                parent[find(a)] = find(b)
        comp = {}
        for k, _, _ in iv:
            comp.setdefault(find(k), set()).add(k)
        A2 = {"museo_consecutivo:" + "+".join(sorted(s))[:55]: s for s in comp.values() if len(s) >= 2}

        A3 = {}
        if r3 == "v11":
            for kh, (ok, _, clave) in proc_q.items():
                if ok:
                    A3.setdefault("procedencia:" + clave, set()).add(kh)
        elif r3 == "v10":
            depts = {}
            for _, r in q.iterrows():
                d = s_(r["procedencia"]).casefold()
                if d in {"lima", "ica", "chile", "bolivia", "arequipa"}:
                    depts.setdefault(d, set()).add(s_(r["museo"]) or "Unknown")
            excl = {d for d, ms in depts.items() if d in {"chile", "bolivia"} or len(ms) >= 3}
            for _, r in q.iterrows():
                ok, _ = classify_procedencia_v10(r["procedencia"], excl)
                if ok:
                    A3.setdefault("procedencia:" + s_(r["procedencia"]), set()).add(r["kh_id"])
        else:  # ref: archivos.py
            for _, r in q.iterrows():
                pr = str(r["procedencia"])
                if pr.strip().lower() not in {"unknown", "peru", "nan", ""}:
                    A3.setdefault("procedencia:" + pr.strip(), set()).add(r["kh_id"])
        A3 = {a: s for a, s in A3.items() if len(s) >= 2}
        return A1, A2, A3

    ARCH_R1, ARCH_R2, ARCH_R3 = build_archives()
    ARCH_LOTE = {**ARCH_R1, **ARCH_R2}
    ARCH_PROC = dict(ARCH_R3)
    ARCH_ALL = {**ARCH_LOTE, **ARCH_PROC}

    def pair_maps(A_lote, A_proc):
        lm, pm = {}, {}
        for aname, members in A_lote.items():
            for u, v in itertools.combinations(sorted(members), 2):
                lm.setdefault((u, v), []).append(aname)
        for aname, members in A_proc.items():
            for u, v in itertools.combinations(sorted(members), 2):
                pm.setdefault((u, v), []).append(aname)
        return lm, pm

    lote_pairs_map, proc_pairs_map = pair_maps(ARCH_LOTE, ARCH_PROC)

    # ------------------------------------------------------------------ B4: unidades de archivo
    by_members = {}
    for aname, members in ARCH_ALL.items():
        by_members.setdefault(frozenset(members), []).append(aname)
    unidad_de = {}
    unidades = {}
    for members, names in by_members.items():
        label = " = ".join(sorted(names))
        unidades[label] = {"miembros": set(members), "archivos": sorted(names),
                           "nivel": "LOTE" if any(n in ARCH_LOTE for n in names) else "PROC"}
        for n in names:
            unidad_de[n] = label
    unidades_fusionadas = {k: v for k, v in unidades.items() if len(v["archivos"]) > 1}
    anidadas = []
    ulabels = sorted(unidades)
    for a, b in itertools.permutations(ulabels, 2):
        if unidades[a]["miembros"] < unidades[b]["miembros"]:
            anidadas.append((a, b))

    # ------------------------------------------------------------------ listas externas
    known_val_pairs, known_dup_pairs = set(), set()
    df04 = pd.read_csv(ROOT / "analisis/04_concordancias/resultados/pares_significativos.csv", usecols=["A", "B", "kh_A", "kh_B", "clase"])
    for _, r in df04.iterrows():
        ka = str(r["kh_A"]).strip() if pd.notna(r["kh_A"]) else id_to_kh.get(str(r["A"]).strip())
        kb = str(r["kh_B"]).strip() if pd.notna(r["kh_B"]) else id_to_kh.get(str(r["B"]).strip())
        if ka in kh_to_row and kb in kh_to_row and ka != kb:
            known_val_pairs.add(canon_pair(ka, kb))
    iss2 = json.loads((ROOT / "analisis/40_copias_plantilla/insumos/issue2_tabla_compartida_20261202.json").read_text(encoding="utf-8"))
    for row in iss2:
        ka = id_to_kh.get(str(row[1]).strip()) or id_to_kh.get(str(row[3]).strip())
        kb = id_to_kh.get(str(row[2]).strip()) or id_to_kh.get(str(row[4]).strip())
        if ka in kh_to_row and kb in kh_to_row and ka != kb:
            known_val_pairs.add(canon_pair(ka, kb))
    df14 = pd.read_csv(ROOT / "analisis/14_copias/pares_resumen.csv", usecols=["A", "B", "tipo"])
    for _, r in df14.iterrows():
        ka, kb = id_to_kh.get(str(r["A"]).strip()), id_to_kh.get(str(r["B"]).strip())
        if ka in kh_to_row and kb in kh_to_row and ka != kb:
            pr = canon_pair(ka, kb)
            known_val_pairs.add(pr)
            tstr = str(r["tipo"]).lower()
            if "duplic" in tstr or "doble" in tstr or "mismo" in tstr:
                known_dup_pairs.add(pr)
    for a_id, b_id in [("KH0121", "KH0473"), ("KH0140", "KH0483")]:
        if a_id in kh_to_row and b_id in kh_to_row:
            known_dup_pairs.add(canon_pair(a_id, b_id))

    ctrl_raw = [("UR118", "UR119"), ("UR064", "UR068"), ("UR066", "UR067"), ("UR053B", "UR053C"), ("UR006", "UR009")]
    ctrl_pairs = {canon_pair(id_to_kh[a], id_to_kh[b]) for a, b in ctrl_raw if a in id_to_kh and b in id_to_kh}

    p7a = pd.read_csv(ROOT / "analisis/40_copias_plantilla/cohorte_A_resultados.csv", usecols=["kh_A", "kh_B", "p_par", "score"])
    p7b = pd.read_csv(ROOT / "analisis/40_copias_plantilla/cohorte_B_resultados.csv", usecols=["kh_A", "kh_B", "p_B", "score"])
    p7a_sorted = p7a.sort_values(["p_par", "score", "kh_A", "kh_B"], ascending=[True, False, True, True])
    p7b_sorted = p7b.sort_values(["p_B", "score", "kh_A", "kh_B"], ascending=[True, False, True, True])
    visto_pairs = set()
    for _, r in p7a_sorted.head(10).iterrows():
        visto_pairs.add(canon_pair(str(r["kh_A"]), str(r["kh_B"])))
    for _, r in p7b_sorted.head(10).iterrows():
        visto_pairs.add(canon_pair(str(r["kh_A"]), str(r["kh_B"])))
    named_p07 = [
        ("UR053A", "UR053C"), ("UR053C", "UR053D"), ("UR268", "UR275"), ("UR268", "UR273B"),
        ("UR063", "UR064"), ("UR001", "UR064"), ("UR064", "UR067"), ("UR045", "UR079"),
        ("UR189", "UR217"), ("HP025", "HP026"),
        ("AS069", "UR118"), ("AS069", "UR119"), ("AS069", "UR149"),
        ("KH0040", "AS033"), ("KH0138", "KH0139"),
    ]
    for a, b in named_p07:
        if a in id_to_kh and b in id_to_kh:
            visto_pairs.add(canon_pair(id_to_kh[a], id_to_kh[b]))
    expuesto_pairs = set(visto_pairs)
    for _, r in p7a[p7a["p_par"] <= 1e-3].iterrows():
        expuesto_pairs.add(canon_pair(str(r["kh_A"]), str(r["kh_B"])))
    for _, r in p7b[p7b["p_B"] <= 1e-3].iterrows():
        expuesto_pairs.add(canon_pair(str(r["kh_A"]), str(r["kh_B"])))

    # ------------------------------------------------------------------ deduplicación (B2)
    def as_root(x):
        m = re.match(r"^AS(\d+)([A-Za-z]*)$", x)
        return (m.group(1), m.group(2)) if m else None

    def es_espejo(ur):
        return re.match(r"^UR1\d{3}[A-Za-z]*$", ur) is not None

    def as_de_espejo(as_id, ur):
        m = re.match(r"^UR1(\d{3}[A-Za-z]*)$", ur)
        return bool(m) and as_id == "AS" + m.group(1)

    def kfg_base_suf(k):
        m = re.match(r"^([A-Z]+\d+)([A-Za-z]*)", k)
        return (m.group(1), m.group(2)) if m else None

    def fuente_los_distingue(ra, rb) -> str:
        """B2: la propia fuente registra objetos distintos -> nunca DUPLICADO_DE_CATALOGO por D1–D4."""
        ura, urb = s_(ra["ur_id"]), s_(rb["ur_id"])
        if ura and urb and ura != urb and not es_espejo(ura) and not es_espejo(urb):
            return "UR_ID_DISTINTOS"
        asa, asb = s_(ra["as_id"]), s_(rb["as_id"])
        if asa and asb and asa != asb and not as_de_espejo(asa, ura) and not as_de_espejo(asb, urb):
            return "AS_ID_DISTINTOS"
        ka_, kb_ = kfg_base_suf(s_(ra["kfg_id"])), kfg_base_suf(s_(rb["kfg_id"]))
        if ka_ and kb_ and ka_[0] == kb_[0] and ka_[1] != kb_[1]:
            return "KFG_MISMA_BASE_SUFIJO_DISTINTO"
        return ""

    def dup_rule(ka: str, kb: str) -> str:
        ra, rb = kh_to_row[ka], kh_to_row[kb]
        if canon_pair(ka, kb) in known_dup_pairs:
            return "D5_DOBLE_REGISTRO_CONOCIDO"
        if fuente_los_distingue(ra, rb):
            return ""
        asa, asb = s_(ra["as_id"]), s_(rb["as_id"])
        if asa and asb and asa == asb:
            return "D1_MISMO_AS_ID"
        cand_a = [x for x in (asa, ka, s_(ra["kfg_id"])) if as_root(x)]
        cand_b = [x for x in (asb, kb, s_(rb["kfg_id"])) if as_root(x)]
        for xa in cand_a:
            for xb in cand_b:
                (r1, s1), (r2, s2) = as_root(xa), as_root(xb)
                if r1 == r2 and (s1 == "" or s2 == ""):
                    return "D2_RAIZ_AS_SIN_SUFIJO"
        for u_cands, other in (((s_(ra["ur_id"]), s_(ra["kfg_id"])), cand_b), ((s_(rb["ur_id"]), s_(rb["kfg_id"])), cand_a)):
            for u_cand in u_cands:
                m = re.match(r"^UR1(\d{3})([A-Za-z]*)$", u_cand)
                if m:
                    num, suf = m.group(1), m.group(2)
                    for xo in other:
                        r2, s2 = as_root(xo)
                        if r2 == num and (suf == "" or s2 == "" or suf == s2):
                            return "D3_ESPEJO_UR1_AS"
        ma, mb = ra["museo_canon"], rb["museo_canon"]
        ia, ib = fold(s_(ra["n_inventario"])), fold(s_(rb["n_inventario"]))
        if ma and ma == mb and ma not in MUSEO_VACIO and ia and ia == ib and ia not in {"unknown", "nan", "s n"}:
            na_, nb_ = ra["n_colgantes"], rb["n_colgantes"]
            if pd.notna(na_) and pd.notna(nb_) and abs(int(na_) - int(nb_)) <= 2:
                return "D4_MISMO_INV_Y_LARGO"
        return ""

    # Autoprueba obligatoria B2
    def kh(x):
        return id_to_kh[x]
    deben = [("KH0040", "AS033"), ("KH0138", "KH0139")]
    no_deben = [("UR053D", "UR053E"), ("UR117A", "UR117B"), ("AS063", "AS063B")]
    autoprueba = []
    for a, b in deben:
        rule = dup_rule(*canon_pair(kh(a), kh(b)))
        autoprueba.append({"par": f"{a}~{b}", "esperado": "MARCADO", "regla": rule})
        assert rule, f"B2 autoprueba: {a}~{b} debería ser DUPLICADO_DE_CATALOGO"
    for a, b in no_deben:
        rule = dup_rule(*canon_pair(kh(a), kh(b)))
        prot = fuente_los_distingue(kh_to_row[kh(a)], kh_to_row[kh(b)])
        autoprueba.append({"par": f"{a}~{b}", "esperado": "NO_MARCADO", "regla": rule or "—", "proteccion": prot})
        assert not rule, f"B2 autoprueba: {a}~{b} NO debería ser duplicado (regla={rule})"

    # ------------------------------------------------------------------ todos los pares elegibles (intra e inter)
    all_intra = set(lote_pairs_map) | set(proc_pairs_map)
    pair_rows, dup_rows = [], []
    inter_A = inter_B = 0
    elA_s, elB_s = sorted(elA), sorted(elB)

    def row_for(pr, cohorte, nivel, drule):
        return {
            "kh_A": pr[0], "kfg_A": kh_to_row[pr[0]]["kfg_id"],
            "kh_B": pr[1], "kfg_B": kh_to_row[pr[1]]["kfg_id"],
            "cohorte": cohorte, "nivel": nivel,
            "reg_A": kh_to_row[pr[0]]["reg"], "reg_B": kh_to_row[pr[1]]["reg"],
            "archivos": "|".join(sorted(lote_pairs_map.get(pr, []) + proc_pairs_map.get(pr, []))),
            "unidades_archivo": "|".join(sorted({unidad_de[a] for a in lote_pairs_map.get(pr, []) + proc_pairs_map.get(pr, [])})),
            "duplicado_regla": drule,
            "visto_en_p07": int(pr in visto_pairs),
            "expuesto_p07": int(pr in expuesto_pairs),
            "control_positivo": int(pr in ctrl_pairs),
            "copia_valor_conocida": int(pr in known_val_pairs),
        }

    for cohorte, el in (("A", elA_s), ("B", elB_s)):
        for u, v in itertools.combinations(el, 2):
            if cohorte == "A" and kh_to_row[u]["reg"] != kh_to_row[v]["reg"]:
                continue
            pr = (u, v)
            nivel = "LOTE" if pr in lote_pairs_map else ("PROC" if pr in proc_pairs_map else "INTER")
            drule = dup_rule(u, v)
            if drule:
                dup_rows.append(row_for(pr, cohorte, nivel, drule))
                continue
            if nivel == "INTER":
                if cohorte == "A":
                    inter_A += 1
                else:
                    inter_B += 1
                continue
            pair_rows.append(row_for(pr, cohorte, nivel, ""))
    df_all = pd.DataFrame(pair_rows)
    df_all["p_forzado_1"] = ((df_all["visto_en_p07"] + df_all["control_positivo"] + df_all["copia_valor_conocida"]) > 0).astype(int)
    df_all["D_quipu"] = [
        min(D_quipu[a] * D_quipu[b], D_CAP) if coh == "A" else -1
        for a, b, coh in zip(df_all["kh_A"], df_all["kh_B"], df_all["cohorte"])
    ]
    df_all["g_A"] = [g_quipu.get(a, -1) if coh == "A" else -1 for a, coh in zip(df_all["kh_A"], df_all["cohorte"])]
    df_all["g_B"] = [g_quipu.get(b, -1) if coh == "A" else -1 for b, coh in zip(df_all["kh_B"], df_all["cohorte"])]
    df_dups = pd.DataFrame(dup_rows)

    # Las autopruebas marcadas deben figurar en duplicados si son elegibles
    for a, b in deben:
        pr = canon_pair(kh(a), kh(b))
        if (pr[0] in elA and pr[1] in elA and kh_to_row[pr[0]]["reg"] == kh_to_row[pr[1]]["reg"]) or (pr[0] in elB and pr[1] in elB):
            assert ((df_dups["kh_A"] == pr[0]) & (df_dups["kh_B"] == pr[1])).any(), f"{a}~{b} elegible pero no listado"
    for a, b in no_deben:
        pr = canon_pair(kh(a), kh(b))
        assert not (len(df_dups) and ((df_dups["kh_A"] == pr[0]) & (df_dups["kh_B"] == pr[1])).any())

    # ------------------------------------------------------------------ B8 + R1: punto fijo
    isA = df_all["cohorte"] == "A"
    invD = 1.0 / df_all["D_quipu"].where(isA, D_CAP).astype(float)
    excl = pd.Series(False, index=df_all.index)
    historia = []
    for it in range(1, 101):
        keep = ~excl
        m_L = int((keep & (df_all["nivel"] == "LOTE")).sum())
        m_P = int((keep & (df_all["nivel"] == "PROC")).sum())
        w_L, w_P, frac = pesos_R1(m_L, m_P)
        m_F2 = m_L + m_P
        thr = df_all["nivel"].map({"LOTE": ALPHA_F2 * w_L / m_F2, "PROC": ALPHA_F2 * w_P / m_F2})
        new = isA & (invD > thr)
        historia.append({"iter": it, "m_F2": m_F2, "m_LOTE": m_L, "m_PROC": m_P, "w_LOTE": w_L, "w_PROC": w_P,
                         "n_no_rechazables": int(new.sum())})
        if new.equals(excl):
            break
        excl = new
    else:
        raise RuntimeError("B8: el punto fijo no converge en 100 iteraciones")
    df_nr = df_all[excl].copy()
    df_nr["umbral_rango1_alpha005"] = thr[excl]
    df_nr["inv_D"] = invD[excl]
    df_pairs = df_all[~excl].reset_index(drop=True)

    # ------------------------------------------------------------------ denominadores finales
    def cnt(df, coh, niv):
        return int(((df["cohorte"] == coh) & (df["nivel"] == niv)).sum())

    mA_L, mA_P = cnt(df_pairs, "A", "LOTE"), cnt(df_pairs, "A", "PROC")
    mB_L, mB_P = cnt(df_pairs, "B", "LOTE"), cnt(df_pairs, "B", "PROC")
    mA, mB = mA_L + mA_P, mB_L + mB_P
    m_LOTE, m_PROC = mA_L + mB_L, mA_P + mB_P
    m_F2 = mA + mB
    w_LOTE, w_PROC, frac_LOTE = pesos_R1(m_LOTE, m_PROC)
    assert abs((w_LOTE * m_LOTE + w_PROC * m_PROC) / m_F2 - 1.0) < 1e-12
    thresholds = {f"{a:.4f}": {"alpha_F2": a, "LOTE_rank1": a * w_LOTE / m_F2, "PROC_rank1": a * w_PROC / m_F2} for a in ALPHAS_HOLM}
    # Ningún par retenido en A queda por debajo de su resolución N2 a alfa = 0.05
    thr_fin = df_pairs["nivel"].map({"LOTE": ALPHA_F2 * w_LOTE / m_F2, "PROC": ALPHA_F2 * w_PROC / m_F2})
    assert not ((df_pairs["cohorte"] == "A") & (1.0 / df_pairs["D_quipu"].where(df_pairs["cohorte"] == "A", D_CAP) > thr_fin)).any()

    df_pairs.to_csv(OUT_DIR / "pares_P07b.csv", index=False)
    df_dups.to_csv(OUT_DIR / "duplicados_excluidos_P07b.csv", index=False)
    df_nr.to_csv(OUT_DIR / "pares_no_rechazables_N2_P07b.csv", index=False)

    # ------------------------------------------------------------------ archivos_P07b.csv
    arch_rows = []
    for aname, members in sorted(ARCH_ALL.items()):
        nivel = "LOTE" if aname in ARCH_LOTE else "PROC"
        regla = "R1" if aname.startswith("conjunto:") else ("R2" if aname.startswith("museo_consecutivo:") else "R3")
        for k in sorted(members):
            rr = kh_to_row[k]
            arch_rows.append({
                "archivo": aname, "unidad_archivo": unidad_de[aname],
                "n_archivos_en_unidad": len(unidades[unidad_de[aname]]["archivos"]),
                "nivel": nivel, "regla": regla, "n_miembros": len(members),
                "kh_id": k, "kfg_id": rr["kfg_id"], "reg": rr["reg"], "museo": rr["museo"],
                "museo_canon": rr["museo_canon"], "procedencia": rr["procedencia"],
                "n_inventario": rr["n_inventario"], "n_colgantes": rr["n_colgantes"],
                "elig_A": int(k in elA), "elig_B": int(k in elB),
            })
    pd.DataFrame(arch_rows).to_csv(OUT_DIR / "archivos_P07b.csv", index=False)

    # ------------------------------------------------------------------ B5: ablación de denominadores intra (sin B8)
    def count_intra(A1, A2, A3, dupf):
        lm, pm = pair_maps({**A1, **A2}, A3)
        out = {"mA_LOTE": 0, "mA_PROC": 0, "mB_LOTE": 0, "mB_PROC": 0}
        for pr in set(lm) | set(pm):
            u, v = pr
            niv = "LOTE" if pr in lm else "PROC"
            if dupf is not None and dupf(u, v):
                continue
            if u in elA and v in elA and kh_to_row[u]["reg"] == kh_to_row[v]["reg"]:
                out["mA_" + niv] += 1
            if u in elB and v in elB:
                out["mB_" + niv] += 1
        out["mA"] = out["mA_LOTE"] + out["mA_PROC"]
        out["mB"] = out["mB_LOTE"] + out["mB_PROC"]
        out["m_F2"] = out["mA"] + out["mB"]
        return out

    def dup_rule_v10(ka, kb):
        ra, rb = kh_to_row[ka], kh_to_row[kb]
        asa, asb = s_(ra["as_id"]), s_(rb["as_id"])
        if asa and asb and asa == asb:
            return "D1"
        cand_a = [x for x in (asa, ka, s_(ra["kfg_id"])) if as_root(x)]
        cand_b = [x for x in (asb, kb, s_(rb["kfg_id"])) if as_root(x)]
        for xa in cand_a:
            for xb in cand_b:
                (r1, s1), (r2, s2) = as_root(xa), as_root(xb)
                if r1 == r2 and (s1 == "" or s2 == ""):
                    return "D2"
        for u_cands, other in (((s_(ra["ur_id"]), s_(ra["kfg_id"])), cand_b), ((s_(rb["ur_id"]), s_(rb["kfg_id"])), cand_a)):
            for u_cand in u_cands:
                m = re.match(r"^UR1(\d{3})([A-Za-z]*)$", u_cand)
                if m:
                    for xo in other:
                        r2, s2 = as_root(xo)
                        if r2 == m.group(1) and (m.group(2) == "" or s2 == "" or m.group(2) == s2):
                            return "D3"
        ma, mb = s_(ra["museo"]).casefold(), s_(rb["museo"]).casefold()
        ia, ib = s_(ra["n_inventario"]).casefold(), s_(rb["n_inventario"]).casefold()
        if ma and ma == mb and ma not in MUSEO_VACIO and ia and ia == ib and ia not in {"unknown", "nan", "?", "-"}:
            if abs(int(ra["n_colgantes"]) - int(rb["n_colgantes"])) <= 2:
                return "D4"
        return "D5" if canon_pair(ka, kb) in known_dup_pairs else ""

    ablacion = []
    pasos = [
        ("0 `archivos.py` (sin [E2], sin [E4], sin dedup.)", dict(e2=False, canon=False, e5=False, r3="ref"), None),
        ("1 + [E2] números compuestos", dict(e2=True, canon=False, e5=False, r3="ref"), None),
        ("2 + [E4] exclusiones R3 de v1.0", dict(e2=True, canon=False, e5=False, r3="v10"), None),
        ("3 + deduplicación v1.0 (= E0 v1.0)", dict(e2=True, canon=False, e5=False, r3="v10"), dup_rule_v10),
        ("4 + R2 museo canónico (R2 rec.)", dict(e2=True, canon=True, e5=False, r3="v10"), dup_rule_v10),
        ("5 + [E5] inventario ordinal (B1)", dict(e2=True, canon=True, e5=True, r3="v10"), dup_rule_v10),
        ("6 + R3 v1.1 (B3: R3.6–R3.9, clave por componentes)", dict(e2=True, canon=True, e5=True, r3="v11"), dup_rule_v10),
        ("7 + deduplicación v1.1 (B2)", dict(e2=True, canon=True, e5=True, r3="v11"), dup_rule),
    ]
    for nombre, cfg, dupf in pasos:
        A1, A2, A3 = build_archives(**cfg)
        res = count_intra(A1, A2, A3, dupf)
        res["paso"] = nombre
        res["n_R2"] = len(A2)
        res["n_R3"] = len(A3)
        ablacion.append(res)
    ablacion.append({"paso": "8 + filtro de Tarone N2 (B8) = vinculante v1.1", "mA_LOTE": mA_L, "mA_PROC": mA_P, "mA": mA,
                     "mB_LOTE": mB_L, "mB_PROC": mB_P, "mB": mB, "m_F2": m_F2, "n_R2": len(ARCH_R2), "n_R3": len(ARCH_R3)})
    assert all(ablacion[3][k] == E0_V10[k] for k in E0_V10), f"La ablación no reproduce E0 v1.0: {ablacion[3]}"

    # [E5]: pares que cambian de nivel (configuración final con/sin [E5])
    A1x, A2x, A3x = build_archives(e5=False)
    lmx, pmx = pair_maps({**A1x, **A2x}, A3x)
    e5_cambios = Counter()
    e5_lotes_disueltos = sorted({a for a, s in A2x.items() if any(kh_to_row[k]["museo_canon"] in E5_MUSEOS for k in s)})
    for pr in set(lmx) - set(lote_pairs_map):
        u, v = pr
        nuevo = "PROC" if pr in proc_pairs_map else "INTER"
        if dup_rule(u, v):
            continue
        if u in elA and v in elA and kh_to_row[u]["reg"] == kh_to_row[v]["reg"]:
            e5_cambios[("A", nuevo)] += 1
        if u in elB and v in elB:
            e5_cambios[("B", nuevo)] += 1
    e5_por_museo = {}
    for mu in sorted(E5_MUSEOS):
        e5_por_museo[mu] = {**e5_tabla[mu], "lotes_R2_disueltos": [a for a in e5_lotes_disueltos
                                                                   if all(kh_to_row[k]["museo_canon"] == mu for k in A2x[a])]}

    # ------------------------------------------------------------------ alarmas [E3] (R7), controles, R4
    alarmas = []
    for aname, members in sorted(ARCH_R2.items(), key=lambda x: (-len(x[1]), x[0])):
        if len(members) > E3_UMBRAL:
            alarmas.append({"archivo": aname, "n": len(members),
                            "museos": sorted({str(kh_to_row[k]["museo"]) for k in members}),
                            "inventarios": [f"{k}:{kh_to_row[k]['n_inventario']}" for k in sorted(members)]})

    ctrl_status = []
    for a, b in ctrl_raw:
        pr = canon_pair(id_to_kh[a], id_to_kh[b])
        sub = df_pairs[(df_pairs["kh_A"] == pr[0]) & (df_pairs["kh_B"] == pr[1])]
        subnr = df_nr[(df_nr["kh_A"] == pr[0]) & (df_nr["kh_B"] == pr[1])]
        if len(sub):
            niv = sub["nivel"].iloc[0]
        elif len(subnr):
            niv = subnr["nivel"].iloc[0] + " (NO_RECHAZABLE_N2)"
        else:
            niv = "INTER_ARCHIVO"
        ctrl_status.append({"pair": f"{a}~{b}", "kh_pair": f"{pr[0]}~{pr[1]}",
                            "in_A": bool((sub["cohorte"] == "A").any()), "in_B": bool((sub["cohorte"] == "B").any()),
                            "nr_N2_A": bool(len(subnr)), "nivel": niv,
                            "archivos": (sub["archivos"].iloc[0] if len(sub) else (subnr["archivos"].iloc[0] if len(subnr) else ""))})

    proc_rows = df_pairs[df_pairs["nivel"] == "PROC"]
    r4 = {}
    for etiqueta in ("procedencia:pachacamac", "procedencia:incahuasi"):
        n = int(proc_rows["archivos"].str.split("|").apply(lambda xs: etiqueta in xs).sum())
        r4[etiqueta] = {"n_hipotesis_PROC": n, "frac_m_PROC": n / m_PROC,
                        "n_miembros": len(ARCH_PROC.get(etiqueta, set()))}

    # ------------------------------------------------------------------ JSON
    out_hashes = {k: sha256_file(OUT_DIR / k) for k in (
        "archivos_P07b.csv", "pares_P07b.csv", "duplicados_excluidos_P07b.csv", "pares_no_rechazables_N2_P07b.csv")}
    dup_unicos = df_dups.drop_duplicates(["kh_A", "kh_B"]) if len(df_dups) else df_dups
    denom = {
        "version": "P07b v1.1 post-equipo-rojo",
        "n_quipus": int(len(q)), "n_elig_A": len(elA), "n_elig_B": len(elB),
        "n_arch_R1": len(ARCH_R1), "n_arch_R2": len(ARCH_R2), "n_arch_R3": len(ARCH_R3),
        "n_arch_LOTE": len(ARCH_LOTE), "n_arch_PROC": len(ARCH_PROC), "n_arch_ALL": len(ARCH_ALL),
        "n_unidades_archivo": len(unidades), "n_unidades_fusionadas": len(unidades_fusionadas),
        "n_pares_unidades_anidadas": len(anidadas),
        "e1_khipudb_compared": e1_compared, "e1_khipudb_diff_inv": len(e1_diffs), "e1_diferencias": e1_diffs,
        "e5_museos": e5_por_museo,
        "e5_pares_cambian_nivel": {f"{k[0]}->{k[1]}": v for k, v in sorted(e5_cambios.items())},
        "mA_LOTE": mA_L, "mA_PROC": mA_P, "mA": mA, "mB_LOTE": mB_L, "mB_PROC": mB_P, "mB": mB,
        "m_LOTE": m_LOTE, "m_PROC": m_PROC, "m_F2": m_F2, "inter_A": inter_A, "inter_B": inter_B,
        "w_LOTE": w_LOTE, "w_PROC": w_PROC, "frac_alfa_LOTE": w_LOTE * m_LOTE / m_F2, "frac_nominal_LOTE_w5": frac_LOTE,
        "thresholds": thresholds,
        "B8_no_rechazables_N2": int(len(df_nr)), "B8_iteraciones": historia,
        "B8_no_rechazables_por_nivel": {k: int(v) for k, v in df_nr["nivel"].value_counts().items()},
        "n_dup_filas": int(len(df_dups)), "n_dup_pares_unicos": int(len(dup_unicos)),
        "n_dup_por_regla": {k: int(v) for k, v in dup_unicos["duplicado_regla"].value_counts().items()} if len(df_dups) else {},
        "autoprueba_B2": autoprueba,
        "n_visto_in_F2": int(df_pairs["visto_en_p07"].sum()),
        "n_expuesto_in_F2": int(df_pairs["expuesto_p07"].sum()),
        "n_ctrl_in_F2": int(df_pairs["control_positivo"].sum()),
        "n_known_val_in_F2": int(df_pairs["copia_valor_conocida"].sum()),
        "n_p_forzado_1": int(df_pairs["p_forzado_1"].sum()),
        "R4_procedencias_grandes": r4,
        "alarmas_E3_gt8": alarmas,
        "controles_positivos": ctrl_status,
        "ablacion_B5": ablacion,
        "input_hashes": INPUT_HASHES,
        "output_hashes": out_hashes,
    }
    denom_path = OUT_DIR / "denominadores_P07b.json"
    denom_path.write_text(json.dumps(denom, indent=2, ensure_ascii=False), encoding="utf-8")
    hash_json = sha256_file(denom_path)

    # ------------------------------------------------------------------ Anexo A (Markdown)
    L = []
    fmt = lambda n: f"{n:,}"  # noqa: E731

    L.append("### A.0 Ablación de denominadores (B5): referencia → E0 v1.0 → v1.1\n")
    L.append("Cada fila añade un cambio a la anterior (pares intra-archivo elegibles; la fila 3 reproduce exactamente E0 v1.0, comprobado con `assert`).\n")
    L.append("| Paso | $m_A^{\\text{LOTE}}$ | $m_A^{\\text{PROC}}$ | $m_A$ | $m_B^{\\text{LOTE}}$ | $m_B^{\\text{PROC}}$ | $m_B$ | $m_{F2}$ | lotes R2 | proc. R3 |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    L.append(f"| Referencia §1.5 v1.0 (≈) | {fmt(323)} | {fmt(2002)} | {fmt(2325)} | {fmt(216)} | {fmt(2181)} | {fmt(2397)} | {fmt(4722)} | ≈101 lotes | ≈39 |")
    for r in ablacion:
        L.append(f"| {r['paso']} | {fmt(r['mA_LOTE'])} | {fmt(r['mA_PROC'])} | {fmt(r['mA'])} | {fmt(r['mB_LOTE'])} | {fmt(r['mB_PROC'])} | {fmt(r['mB'])} | {fmt(r['m_F2'])} | {r['n_R2']} | {r['n_R3']} |")
    L.append("\nLa referencia de v1.0 se midió con `MUSEUM_NUM` de `khipu.db` y sobre el subconjunto de `archivos.py`; el paso 0 usa `n_inventario` sobre los 689 quipus ([E1]), por eso no coincide exactamente con ella.")

    L.append("\n### A.1 Lotes `ARCH_LOTE` (R1 + R2)\n")
    L.append(f"- Total `ARCH_LOTE`: **{len(ARCH_LOTE)}** (`R1 conjunto`: {len(ARCH_R1)}; `R2 museo_consecutivo`: {len(ARCH_R2)}).")
    L.append("\n#### A.1.1 Diferencias `[E1]` (`n_inventario` frente a `khipu.db MUSEUM_NUM`, R9)\n")
    L.append(f"{len(e1_diffs)} diferencias sobre {e1_compared} quipus emparejados por `okr_num`:\n")
    L.append("| `kh_id` | `kfg_id` | museo | `n_inventario` (usado) | `MUSEUM_NUM` |")
    L.append("|---|---|---|---|---|")
    for d in e1_diffs:
        L.append(f"| {d['kh_id']} | {d['kfg_id']} | {d['museo']} | `{d['n_inventario']}` | `{d['MUSEUM_NUM']}` |")
    L.append("\n#### A.1.2 Museo canónico (R2): sinónimos fusionados y no fusionados\n")
    cnt_m = q["museo"].value_counts()
    for canon, vs in MUSEO_SINONIMOS.items():
        L.append(f"- `{canon}` ← " + "; ".join(f"`{v}` ({int(cnt_m.get(v, 0))})" for v in vs))
    L.append("- **No fusionados (declarado):** " + "; ".join(f"`{k}` ({v})" for k, v in MUSEO_NO_FUSIONADOS.items()))
    L.append("\n#### A.1.3 Regla `[E5]` — inventario ordinal de colección (B1)\n")
    L.append(f"Inventario ordinal: sin prefijo (`#` y `No.` no cuentan como prefijo), un solo componente numérico y valor ≤ max({E5_MIN_VALOR}, 2·n_M). "
             f"Si ≥ {E5_FRAC:.0%} de los inventarios parseables del museo son ordinales, R2 no se aplica al museo.\n")
    L.append("| Museo canónico | n_M parseables | ordinales | fracción | tope | `[E5]` |")
    L.append("|---|---:|---:|---:|---:|---|")
    for mu, t in sorted(e5_tabla.items(), key=lambda x: (-x[1]["frac"], x[0])):
        if t["n_ordinal"] > 0:
            L.append(f"| `{mu}` | {t['n_M']} | {t['n_ordinal']} | {t['frac']:.2f} | {t['tope']} | {'**ACTIVA**' if t['activa'] else 'no'} |")
    L.append("\n(Se listan solo los museos con al menos un inventario ordinal; los demás tienen fracción 0.)\n")
    L.append("Lotes R2 disueltos por `[E5]` (sin `[E5]` existirían):")
    for mu, t in e5_por_museo.items():
        for a in t["lotes_R2_disueltos"]:
            L.append(f"- `{mu}`: `{a}` (n={len(A2x[a])}): " + ", ".join(f"{k}/{kh_to_row[k]['kfg_id']}:{kh_to_row[k]['n_inventario']}" for k in sorted(A2x[a])))
    L.append("\nPares elegibles (no duplicados) que cambian de nivel por `[E5]`: " +
             ", ".join(f"cohorte {k[0]} LOTE→{k[1]}: **{v}**" for k, v in sorted(e5_cambios.items())) + ".")
    L.append(f"\n#### A.1.4 Alarmas `[E3]` (lotes R2 con > {E3_UMBRAL} miembros, R7)\n")
    if alarmas:
        for al in alarmas:
            L.append(f"- `{al['archivo']}` (n={al['n']}): museos={al['museos']}; inventarios: " + ", ".join(f"`{x}`" for x in al["inventarios"]))
    else:
        L.append(f"- Ninguna: ningún lote R2 supera {E3_UMBRAL} miembros.")
    L.append("\n#### A.1.5 Lista literal de lotes (miembros `kh_id/kfg_id: n_inventario`)\n")
    for aname, members in sorted(ARCH_LOTE.items(), key=lambda x: (-len(x[1]), x[0])):
        mus = sorted({kh_to_row[k]["museo_canon"] or "—" for k in members})
        L.append(f"- `{aname}` (n={len(members)}; museo: {', '.join(mus)}): " +
                 ", ".join(f"{k}/{kh_to_row[k]['kfg_id']}: {kh_to_row[k]['n_inventario']}" for k in sorted(members)))

    L.append("\n### A.2 Procedencias `R3` incluidas y excluidas (B3)\n")
    etiquetas = {}
    for _, r in q.iterrows():
        lab = s_(r["procedencia"]) or "NaN"
        ok, regla, clave = proc_q[r["kh_id"]]
        etiquetas.setdefault((lab, regla, clave), 0)
        etiquetas[(lab, regla, clave)] += 1
    claves_ok = {a[len("procedencia:"):]: s for a, s in ARCH_R3.items()}
    L.append(f"**Incluidas ({len(ARCH_R3)} archivos de procedencia, clave = conjunto de componentes con topónimo):**\n")
    for clave, s in sorted(claves_ok.items(), key=lambda x: (-len(x[1]), x[0])):
        labs = sorted({lab for (lab, regla, cl), n in etiquetas.items() if cl == clave and regla == "INCLUIDA"})
        L.append(f"- `{clave}` (n={len(s)}) ← " + "; ".join(f"`{x}`" for x in labs))
    L.append("\n**Excluidas o sin archivo (cada etiqueta literal, n quipus, regla):**\n")
    sing = {cl for (lab, regla, cl), n in etiquetas.items() if regla == "INCLUIDA" and cl not in claves_ok}
    for (lab, regla, cl), n in sorted(etiquetas.items(), key=lambda x: (x[0][1], -x[1], x[0][0])):
        if regla != "INCLUIDA":
            L.append(f"- `{lab}` ({n}, {regla})")
        elif cl in sing:
            L.append(f"- `{lab}` ({n}, SINGLETON_N1 con clave `{cl}`)")

    L.append("\n### A.3 Nombres de país/departamento (§1.3.4)\n")
    L.append("Sustituida por R3.4 (etiqueta formada solo por un departamento o país) y R3.7 (no queda topónimo tras quitar vocabulario genérico, "
             "los 24 departamentos + Callao y los países). Ya no se usa el criterio «≥ 3 museos» de v1.0. Etiquetas afectadas: " +
             ", ".join(sorted({f"`{lab}` ({regla})" for (lab, regla, cl) in etiquetas if regla in {"R3.4_DEPTO_PAIS", "R3.7_MACRO_REGION"}})) + ".")

    L.append("\n### A.4 Pares `DUPLICADO_DE_CATALOGO` (intra e inter-archivo, B2)\n")
    L.append("Autoprueba obligatoria (`assert` en `00_definir_archivos.py`):\n")
    for t in autoprueba:
        L.append(f"- `{t['par']}`: esperado {t['esperado']}; regla = `{t['regla']}`" + (f"; protección B2 = `{t['proteccion']}`" if t.get("proteccion") else ""))
    L.append(f"\nPares únicos excluidos: **{len(dup_unicos)}** ({len(df_dups)} filas par×cohorte).\n")
    for _, r in dup_unicos.sort_values(["duplicado_regla", "kh_A", "kh_B"]).iterrows():
        cohs = "+".join(sorted(df_dups[(df_dups["kh_A"] == r["kh_A"]) & (df_dups["kh_B"] == r["kh_B"])]["cohorte"]))
        L.append(f"- `{r['kh_A']}/{r['kfg_A']} ~ {r['kh_B']}/{r['kfg_B']}` ({r['duplicado_regla']}; nivel {r['nivel']}; cohorte {cohs}; archivos: {r['archivos'] or '—'})")

    L.append("\n### A.4b Unidades de archivo para F1a (B4)\n")
    L.append(f"- {len(ARCH_ALL)} archivos → **{len(unidades)} unidades** de archivo con conjuntos de miembros únicos ({len(unidades_fusionadas)} fusiones):")
    for lab, u in sorted(unidades_fusionadas.items()):
        L.append(f"  - `{lab}` (n={len(u['miembros'])}, nivel {u['nivel']})")
    L.append(f"- Pares de unidades anidadas (una contenida estrictamente en otra; se mantienen): **{len(anidadas)}**.")
    for a, b in anidadas:
        L.append(f"  - `{a}` ⊂ `{b}`")

    L.append("\n### A.5 Etiquetas anti-circularidad, controles positivos y procedencias grandes\n")
    L.append(f"- `VISTO_EN_P07` en F2: **{denom['n_visto_in_F2']}** filas; `EXPUESTO_P07`: **{denom['n_expuesto_in_F2']}**; "
             f"`CONTROL_POSITIVO`: **{denom['n_ctrl_in_F2']}**; `COPIA_DE_VALOR_CONOCIDA`: **{denom['n_known_val_in_F2']}**.")
    L.append(f"- `p_forzado_1` (B6: $p := 1$ en Simes y BH, se quedan en $m$): **{denom['n_p_forzado_1']}** filas.")
    fv = df_pairs[df_pairs["p_forzado_1"] == 1]
    for _, r in fv.sort_values(["cohorte", "kh_A", "kh_B"]).iterrows():
        tags = [t for t, col in (("VISTO", "visto_en_p07"), ("CONTROL", "control_positivo"), ("COPIA", "copia_valor_conocida")) if r[col]]
        L.append(f"  - `{r['kh_A']}/{r['kfg_A']} ~ {r['kh_B']}/{r['kfg_B']}` (cohorte {r['cohorte']}, {r['nivel']}; {'+'.join(tags)})")
    L.append("- Controles positivos:")
    for cs in ctrl_status:
        L.append(f"  - `{cs['pair']}` (`{cs['kh_pair']}`): nivel=`{cs['nivel']}`, en A={cs['in_A']}, en B={cs['in_B']} ({cs['archivos'] or '—'})")
    L.append("- R4, peso de las procedencias grandes en $m^{\\text{PROC}}$:")
    for k, v in r4.items():
        L.append(f"  - `{k}` ({v['n_miembros']} quipus): {v['n_hipotesis_PROC']} hipótesis = **{v['frac_m_PROC']:.1%}** de $m^{{\\text{{PROC}}}} = {m_PROC}$")

    L.append("\n### A.6 Filtro de Tarone N2 (B8), denominadores vinculantes, pesos y umbrales\n")
    L.append(f"- Punto fijo en {len(historia)} iteraciones: " + "; ".join(
        f"it{h['iter']}: $m_{{F2}}$={h['m_F2']}, $w_L$={h['w_LOTE']:.4f}, excluidos={h['n_no_rechazables']}" for h in historia) + ".")
    L.append(f"- `NO_RECHAZABLE_N2` (cohorte A, $1/D_{{\\text{{quipu}}}} > 0.05\\,w_{{\\text{{nivel}}}}/m_{{F2}}$): **{len(df_nr)}** pares "
             f"({', '.join(f'{k}: {v}' for k, v in denom['B8_no_rechazables_por_nivel'].items())}); lista en `pares_no_rechazables_N2_P07b.csv`.")
    L.append(f"- $m_A^{{\\text{{LOTE}}}} = {mA_L}$, $m_A^{{\\text{{PROC}}}} = {mA_P}$, $m_A = {mA}$ (inter-archivo A: {inter_A})")
    L.append(f"- $m_B^{{\\text{{LOTE}}}} = {mB_L}$, $m_B^{{\\text{{PROC}}}} = {mB_P}$, $m_B = {mB}$ (inter-archivo B: {inter_B})")
    L.append(f"- $m_{{F2}} = {m_F2}$ ($m^{{\\text{{LOTE}}}} = {m_LOTE}$, $m^{{\\text{{PROC}}}} = {m_PROC}$)")
    L.append(f"- R1: $5\\,m^{{\\text{{LOTE}}}}/m_{{F2}} = {frac_LOTE:.4f}$ → $w_{{\\text{{LOTE}}}} = {w_LOTE:.6f}$, $w_{{\\text{{PROC}}}} = {w_PROC:.6f}$ "
             f"(fracción de alfa en LOTE = {w_LOTE * m_LOTE / m_F2:.4f}; peso medio exacto = 1)")
    for k, th in thresholds.items():
        L.append(f"- $\\alpha_{{F2}} = {th['alpha_F2']:.4f}$: `LOTE` rango 1 = `{th['LOTE_rank1']:.3e}`, `PROC` rango 1 = `{th['PROC_rank1']:.3e}`")

    L.append("\n### A.7 SHA-256 de insumos y salidas de E0\n")
    for k, h in sorted(INPUT_HASHES.items()):
        L.append(f"- insumo `{k}`: `{h}`")
    for k, h in sorted(out_hashes.items()):
        L.append(f"- salida `{k}`: `{h}`")
    L.append(f"- salida `denominadores_P07b.json`: `{hash_json}`")
    L.append(f"- script `analisis/42_plantillas_intra_archivo/00_definir_archivos.py`: `{sha256_file(pathlib.Path(__file__).resolve())}`")

    (OUT_DIR / "anexo_A_E0.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({k: denom[k] for k in [
        "n_arch_R1", "n_arch_R2", "n_arch_R3", "n_unidades_archivo", "mA_LOTE", "mA_PROC", "mA", "mB_LOTE", "mB_PROC", "mB",
        "m_F2", "inter_A", "inter_B", "w_LOTE", "w_PROC", "B8_no_rechazables_N2", "n_dup_pares_unicos", "n_dup_por_regla",
        "n_p_forzado_1", "e5_pares_cambian_nivel", "R4_procedencias_grandes", "controles_positivos"]}, indent=2, ensure_ascii=False))
    print("e5_museos:", sorted(E5_MUSEOS))
    print("denominadores_P07b.json sha256:", hash_json)


if __name__ == "__main__":
    main()
