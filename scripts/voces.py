#!/usr/bin/env python3
"""Voces: citas textuales de las notas completas, con quién las dijo y su rol.

La redacción usó en Micaela García la frase de la abuela y el motor no la encontró. Este paso lee las notas de
data/notas/ (las baja scripts/notas.py) y extrae las citas textuales (entre “ ”, « » o " ", de 6 palabras o más)
con su atribución: busca en la misma oración, en la siguiente y en la anterior un verbo de decir (dijo, afirmó,
sostuvo, expresó...) junto a un nombre propio o a un rol ("la abuela de", "el abogado de", "el fiscal").

Salida:
  data/voces/<hash_nota>.json  citas de esa nota (todas, con "atribuida": true/false)
  data/voces/indice.json       lista de las citas de todas las notas: nota_url, medio, cita, quien, rol, atribuida, contexto
                               (las que no tienen atribución clara van con "atribuida": false: hay que leer el contexto)

Se descartan las citas que son títulos de otros medios o nombres de leyes y programas. Se borran las voces de
notas que ya no existen. Solo biblioteca estándar.

Uso: python3 scripts/voces.py
"""
import json
import re
import sys
import unicodedata
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOTAS = RAIZ / "data" / "notas"
VOCES = RAIZ / "data" / "voces"
MIN_PALABRAS = 6

VERBOS = (r"dij[oe]ron|dijo|dice[n]?|afirm(?:ó|aron|a|an)|sostuv(?:o|ieron)|sostiene[n]?|expres(?:ó|aron)|"
          r"señal(?:ó|aron|a|an)|declar(?:ó|aron)|asegur(?:ó|aron|a|an)|remarc(?:ó|aron)|"
          r"explic(?:ó|aron|a|an)|cont(?:ó|aron)|agreg(?:ó|aron)|reclam(?:ó|aron)|manifest(?:ó|aron)|"
          r"destac(?:ó|aron)|subray(?:ó|aron)|advirt(?:ió|ieron)|cuestion(?:ó|aron)|sentenci(?:ó|aron)|"
          r"pidi(?:ó|eron)|aclar(?:ó|aron)|lament(?:ó|aron)|recordó|recordaron|celebr(?:ó|aron)|"
          r"cerr(?:ó|aron)|apunt(?:ó|aron)|opin(?:ó|aron)|enfatiz(?:ó|aron)|reiter(?:ó|aron)|"
          r"escribi(?:ó|eron)|publicó|posteó|compartió|indic(?:ó|aron)|plante(?:ó|aron)|"
          r"respondi(?:ó|eron)|ironiz(?:ó|aron)|denunci(?:ó|aron)|resalt(?:ó|aron)|admiti(?:ó|eron)|"
          r"reconoci(?:ó|eron)|insisti(?:ó|eron)|anunci(?:ó|aron)|sumó|añadió|precisó|"
          r"transmiti(?:ó|eron)|comentó|argument(?:ó|aron)|detall(?:ó|aron)|consider(?:ó|aron)|"
          r"fundament(?:ó|aron)|resolvi(?:ó|eron)|escribe[n]?")
RE_VERBO = re.compile(rf"\b({VERBOS})\b", re.I)
RE_SEGUN = re.compile(r"\b(?:seg[uú]n|en\s+palabras\s+de|palabras\s+de)\s+", re.I)

PAL = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+"
NOMBRE = rf"(?-i:(?:De(?:l|\s+la)?\s+)?{PAL}(?:\s+(?:(?i:de|del|de\s+la|da|van|von|di|dos|bin)\s+)?{PAL}){{0,4}})"
ROLES = (r"abuel[oa]|madre|padre|papá|mamá|hij[oa]|hermano|hermana|familiar(?:es)?|tí[oa]|"
         r"abogad[oa]|defensor[a]?|querellante|fiscal(?:a)?|juez[a]?|camarista|jueces|vocal|"
         r"presidente|presidenta|ministr[oa]|secretari[oa]|gobernador[a]?|intendente|intendenta|"
         r"diputad[oa]|senador[a]?|vocero|vocera|titular|director[a]?|referente|dirigente|"
         r"portavoz|especialista|investigador[a]?|economista|analista|testigo|sobreviviente|"
         r"víctima|vecin[oa]|compañer[oa]|amig[oa]|estudiante|docente|rector[a]?|decano|decana|"
         r"candidat[oa]|vicepresident[ea]|embajador[a]?|canciller|jefe|jefa|comisari[oa]|"
         r"policía|médic[oa]|psicólog[oa]|sociólog[oa]|autor[a]?|periodista|vicegobernador[a]?")
ROL = (rf"(?:el|la|los|las|su|un|una)\s+(?:{ROLES})"
       rf"(?:\s+(?:de\s+la|del|de|general|ante|en|a\s+cargo\s+de|de\s+los|de\s+las)\s+[^,.;:“”«»\"()]{{1,70}}?)?"
       rf"(?=\s*[,.;:)]|\s*$|\s+y\s|\s+(?:{VERBOS})\b)")
RE_ROL = re.compile(rf"\b({ROL})", re.I)
INICIOS_NO_NOMBRE = {
    "además", "luego", "tras", "también", "pero", "sin", "para", "como", "cuando", "mientras", "entonces", "ahora",
    "después", "antes", "así", "aunque", "por", "con", "desde", "hasta", "sobre", "ante", "según", "este", "esta",
    "ese", "esa", "el", "la", "los", "las", "un", "una", "en", "de", "del", "al", "lo", "y", "o", "que", "se", "no",
    "si", "sí", "ayer", "hoy", "anoche", "durante", "incluso", "ya", "dijo", "afirmó", "sostuvo", "señaló",
    "anteanoche", "consultado", "consultada", "tanto", "otro", "otra", "todos", "todas", "cada", "mucho", "muchos",
}
RE_LEY = re.compile(r"^(?:la\s+|el\s+|los\s+|las\s+)?(?:ley|decreto|resoluci[oó]n|dnu|programa|plan|proyecto|ordenanza|c[oó]digo|"
                    r"constituci[oó]n|convenci[oó]n|fallo|caso|operativo|operaci[oó]n)\b", re.I)
RE_ANTES_TITULO = re.compile(r"(?:titulad[oa]|t[ií]tulo|titular|titul[oó]|bajo\s+el\s+(?:t[ií]tulo|lema|nombre)|"
                             r"nota\s+(?:de|en)|libro|película|serie|canción|documental|programa|hashtag|"
                             r"campaña|lema|consigna|slogan|eslogan|llamad[oa]|denominad[oa]|conocid[oa]\s+como|"
                             r"bautizad[oa]|apodad[oa]|rotul[oó]|publicó|publicaba|encabezaba|encabezado)\W*$", re.I)
RE_CITA = re.compile(r"“([^“”]+)”|«([^«»]+)»")


def palabras(t):
    return re.findall(r"[\wáéíóúñü]+", t, re.I)


def norm(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return re.sub(r"[^a-z0-9 ]+", "", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def spans_citas(texto):
    """[(inicio, fin, interior)] de las citas, con comillas tipográficas, angulares o rectas (rectas: por párrafo)."""
    sp = [(m.start(), m.end(), m.group(1) or m.group(2)) for m in RE_CITA.finditer(texto)]
    off = 0
    for par in texto.split("\n"):
        pos = [i for i, c in enumerate(par) if c == '"']
        for a, b in zip(pos[0::2], pos[1::2]):
            sp.append((off + a, off + b + 1, par[a + 1:b]))
        off += len(par) + 1
    sp.sort()
    sal, ult = [], -1
    for s in sp:  # sin solapes
        if s[0] >= ult:
            sal.append(s)
            ult = s[1]
    return sal


def limites_oraciones(texto, spans):
    """Posiciones donde empieza cada oración (los cortes dentro de una cita no cuentan)."""
    cortes = [0]
    for m in re.finditer(r"(?<=[.!?…])[”»\"]?\s+(?=[A-ZÁÉÍÓÚÑ¿¡“«\"])|\n+", texto):
        p = m.end()
        if any(a < p - 1 < b - 1 for a, b, _ in spans):
            continue
        cortes.append(p)
    return sorted(set(cortes))


def _nombre_valido(n):
    p = n.split()
    return bool(p) and p[0].lower() not in INICIOS_NO_NOMBRE


def _limpiar_nombre(n):
    p = n.split()
    while p and p[0].lower() in INICIOS_NO_NOMBRE and not (p[0] in ("De", "Del") and len(p) > 1):
        p = p[1:]
    return " ".join(p)


def buscar_quien(fuera):
    """(quien, rol) en un tramo de texto sin la cita; ("","") si no hay verbo de decir con sujeto reconocible."""
    marcador = "§"
    t = fuera.replace(marcador, " ")
    for mv in RE_VERBO.finditer(fuera):
        antes = fuera[max(0, mv.start() - 160):mv.start()]
        despues = fuera[mv.end():mv.end() + 160]
        antes_c = antes.replace(marcador, " ")
        # sujeto antes del verbo: "Néstor García, el papá de Micaela, dijo" / "la abuela de Micaela dijo"
        quien = rol = ""
        m = re.search(rf"({NOMBRE})(?:\s*,\s*({ROL})[^,]*)?,?\s*$", antes_c.rstrip(" ,:—-"))
        if m and _limpiar_nombre(m.group(1)):
            quien = _limpiar_nombre(m.group(1))
            rol = (m.group(2) or "").strip()
        mr = re.search(rf"({ROL})(?:\s*,\s*({NOMBRE}))?,?\s*$", antes_c.rstrip(" ,:—-"), re.I)
        if mr and (not quien or mr.start() > (m.start() if m else -1) or True):
            if not quien or (m and mr.start() >= m.start()):
                rol = rol or mr.group(1).strip()
                if mr.group(2) and _limpiar_nombre(mr.group(2)):
                    quien = _limpiar_nombre(mr.group(2))
        if not quien and not rol:
            # sujeto después del verbo: "dijo Néstor García" / "afirmó la fiscal Fulana"
            m2 = re.match(rf"\s*,?\s*(?:({ROL})\s*,?\s*)?(?:(?i:el|la|los|las)\s+)?({NOMBRE})?", despues, re.I)
            if m2 and (m2.group(1) or m2.group(2)):
                rol = (m2.group(1) or "").strip()
                if m2.group(2) and _limpiar_nombre(m2.group(2)):
                    quien = _limpiar_nombre(m2.group(2))
        # el rol puede venir después del nombre: "Néstor García, papá de Micaela"
        if quien and not rol:
            mr2 = re.search(re.escape(quien) + rf"\s*,\s*((?:{ROLES})(?:\s+(?:de|del|de\s+la)\s+[^,.;:“”«»\"]{{1,60}})?)", t, re.I)
            if mr2:
                rol = mr2.group(1).strip()
        if quien and re.fullmatch(rf"(?:{ROLES}|Jefe de Estado)", quien, re.I):
            quien, rol = "", rol or quien  # "Presidente" o "Jefe de Estado" es un cargo, no un nombre
        if quien or rol:
            return quien, rol
    m = RE_SEGUN.search(fuera)
    if m:
        resto = fuera[m.end():m.end() + 120]
        mn = re.match(rf"(?:({ROL})\s*,?\s*)?({NOMBRE})?", resto, re.I)
        if mn and (mn.group(1) or mn.group(2)):
            return _limpiar_nombre(mn.group(2) or ""), (mn.group(1) or "").strip()
    return "", ""


def extraer_citas(texto):
    texto = texto.replace('\\"', '"')
    spans = spans_citas(texto)
    cortes = limites_oraciones(texto, spans)

    def oracion(i):
        a = cortes[i]
        b = cortes[i + 1] if i + 1 < len(cortes) else len(texto)
        return a, b

    def indice_oracion(pos):
        k = 0
        for j, c in enumerate(cortes):
            if c <= pos:
                k = j
        return k

    salida = []
    for a, b, interior in spans:
        interior = interior.strip()
        if len(palabras(interior)) < MIN_PALABRAS or re.match(r"[,.;:)\-–—]", interior):
            continue  # corta o con comillas mal emparejadas
        previo = texto[max(0, a - 60):a]
        if RE_LEY.match(interior.strip()) and len(palabras(interior)) < 10:
            continue
        if RE_ANTES_TITULO.search(previo):
            continue
        i0, i1 = indice_oracion(a), indice_oracion(b - 1)
        ini = oracion(max(0, i0 - 1))[0]
        fin = oracion(min(len(cortes) - 1, i1 + 1))[1]
        # contexto: oración de la cita (y la anterior y siguiente para atribuir)
        ctx_propio = texto[oracion(i0)[0]:oracion(i1)[1]].strip()
        # texto sin ninguna cita, con marcadores
        def sin_citas(desde, hasta):
            out, pos = [], desde
            for sa, sb, _ in spans:
                if sb <= desde or sa >= hasta:
                    continue
                out.append(texto[pos:max(pos, sa)])
                out.append("§")
                pos = max(pos, sb)
            out.append(texto[pos:hasta])
            return "".join(out)
        quien = rol = ""
        # 1) misma oración, 2) siguiente, 3) anterior
        tramos = [sin_citas(*oracion(i0)) if i0 == i1 else sin_citas(oracion(i0)[0], oracion(i1)[1])]
        if i1 + 1 < len(cortes):
            tramos.append(sin_citas(*oracion(i1 + 1)))
        if i0 - 1 >= 0:
            tramos.append(sin_citas(*oracion(i0 - 1)))
        for tr in tramos:
            quien, rol = buscar_quien(tr)
            if quien or rol:
                break
        ctx = re.sub(r"\s+", " ", texto[ini:fin]).strip()
        if len(ctx) > 600:
            ctx = re.sub(r"\s+", " ", ctx_propio)[:600]
        salida.append({"cita": re.sub(r"\s+", " ", interior), "quien": quien, "rol": rol,
                       "atribuida": bool(quien or rol), "contexto": ctx})
    return salida


def titulos_conocidos():
    """Títulos de todas las notas, para descartar citas que son títulos de otros medios."""
    ts = set()
    for f in NOTAS.glob("*.json"):
        if f.name == "indice.json":
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for c in ("titulo", "bajada"):
            if d.get(c):
                ts.add(norm(d[c]))
    return ts


def medio_de(url):
    h = urllib.parse.urlsplit(url).netloc.lower()
    return re.sub(r"^(www|m|amp)\.", "", h)


def main():
    VOCES.mkdir(parents=True, exist_ok=True)
    try:
        indice_notas = json.loads((NOTAS / "indice.json").read_text(encoding="utf-8"))
    except Exception:
        print("sin data/notas/indice.json")
        return 0
    titulos = titulos_conocidos()
    existentes, todas, con_cita, total, atrib = set(), [], 0, 0, 0
    for arch in sorted(set(indice_notas.values())):
        p = NOTAS / arch
        if not p.exists():
            continue
        try:
            nota = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        existentes.add(p.stem)
        url = nota.get("url") or ""
        citas = [c for c in extraer_citas(nota.get("texto") or "")
                 if norm(c["cita"]) not in titulos and not any(norm(c["cita"]) in t for t in titulos if len(t) > 20)]
        for c in citas:
            c.update(nota_url=url, medio=medio_de(url))
        (VOCES / arch).write_text(json.dumps({"nota_url": url, "medio": medio_de(url), "titulo": nota.get("titulo", ""),
                                              "citas": citas}, ensure_ascii=False, indent=1), encoding="utf-8")
        if citas:
            con_cita += 1
        total += len(citas)
        for c in citas:
            atrib += c["atribuida"]
            if True:
                todas.append({"nota_url": url, "medio": c["medio"], "cita": c["cita"], "quien": c["quien"],
                              "rol": c["rol"], "atribuida": c["atribuida"], "contexto": c["contexto"]})
    for f in VOCES.glob("*.json"):  # voces de notas que ya no existen
        if f.name != "indice.json" and f.stem not in existentes:
            f.unlink()
    (VOCES / "indice.json").write_text(json.dumps(todas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Voces: {total} citas ({atrib} con atribución) en {con_cita} de {len(existentes)} notas.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # nunca romper el rastrillo
        print(f"voces.py falló: {e}")
        sys.exit(0)
