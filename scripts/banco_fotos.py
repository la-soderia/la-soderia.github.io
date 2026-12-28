#!/usr/bin/env python3
"""Fuentes de fotos para el banco de cada tema (las usa arte_auto.py). Todo gratis y sin credenciales.

  - notas_del_tema: las notas de OTROS medios de la lista seria que hablan del mismo tema (mismo grupo del prefiltro
    en data/candidatos.json o coincidencia fuerte de palabras del título en data/crudo.json), además de las `fuentes`;
  - arc_originales: la versión original de una foto de Arc en cloudfront-us-east-1.images.arcpublishing.com/<medio>/<ID>.jpg;
  - wikimedia: Wikimedia Commons por su API pública (retratos, edificios, lugares) con el nombre propio central del tema;
  - notas_buscador: más notas del mismo hecho en Bing Noticias (RSS público, links directos a cada medio, también
    regionales). Cada nota trae en general UNA foto buena (la principal) y el resto son miniaturas de otras noticias, así
    que hacen falta 6 a 10 medios distintos para llegar a 5 fotos distintas (3/12/2026: 4 de 5 carruseles se frenaron
    con bancos de 2 o 3 fotos). Estas fotos van marcadas "buscador": el verificador revisa que sean del hecho;
  - oficiales: noticias de casarosada.gob.ar y argentina.gob.ar si el tema es del Gobierno nacional;
  - fotos de archivo de un caso con historia (casos_del_tema, notas_de_archivo, wikimedia_archivo): si el tema corresponde a
    un caso de data/casos/casos.json (o las notas mencionan hechos de hace años), se suman fotos de notas viejas del caso
    (cronología del caso, "archivo.notas" y notas viejas que juntó casos.py) y de Wikimedia Commons con coincidencia estricta
    del nombre. Van marcadas "es_archivo": true, con año y epígrafe.
"""
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA_API = "SodaMotorFotos/1.0 (https://github.com/la-soderia/la-soderia.github.io; medio periodistico argentino; banco de fotos para carruseles)"
MAX_NOTAS_TEMA = 14
STOP = set("""de la el los las un una unos unas y o e en a al del por para con sin que se su sus es lo como mas ya no si sobre tras ante entre
hasta desde hoy este esta estos estas fue son ser ha han hay cuando donde quien ademas tambien segun sera tiene tienen hace hacer
dijo dice dicen anos año dias dia mil cada todos todas otro otra otros otras nuevo nueva ahora asi""".split())
GOBIERNO = re.compile(r"\b(milei|gobierno nacional|casa rosada|adorni|caputo|bullrich|petri|poder ejecutivo|boletin oficial|decreto|jefatura de gabinete|ministerio de (capital humano|economia|seguridad|salud|justicia|defensa)|anses|indec|banco central|bcra|senasa|ministro|ministra)\b", re.I)
PROVINCIAL = re.compile(r"\.(gob|gov)\.ar$", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def claves(texto):
    return {w for w in re.findall(r"[a-z0-9]{4,}", norm(texto)) if w not in STOP}


def cargar(p, defecto):
    try:
        return json.loads((RAIZ / p).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def notas_del_tema(t, maximo=MAX_NOTAS_TEMA):
    """Notas (sin las de Google Noticias, que no abren) del mismo tema, de medios de la lista seria o de sitios
    oficiales de provincias, ordenadas por cuánto coinciden con el tema. Lista de {url, medio, fecha}."""
    base = {f.get("url") for f in t.get("fuentes") or [] if f.get("url")}
    base_tit = " ".join([t.get("titulo", "")] + [f.get("titulo", "") for f in t.get("fuentes") or []])
    kw = claves(base_tit)
    puntaje = {}
    # 1) el mismo grupo del prefiltro (cualquier grupo que contenga una fuente del tema)
    for g in cargar("data/candidatos.json", {}).get("candidatos", []):
        notas = g.get("notas") or []
        if base & {n.get("url") for n in notas}:
            for n in notas:
                puntaje[n.get("url")] = (n, 100)
    # 2) coincidencia fuerte de palabras clave del título en el crudo
    desde = (datetime.now(timezone.utc) - timedelta(days=3)).strftime("%Y-%m-%d")
    for n in cargar("data/crudo.json", {}).get("notas", []):
        if (n.get("fecha") or "")[:10] < desde:
            continue
        u = n.get("url") or ""
        if u in puntaje:
            continue
        kn = claves(n.get("titulo", ""))
        comunes = len(kw & kn)
        if comunes >= 3 and comunes >= 0.45 * min(len(kw), len(kn)):
            puntaje[u] = (n, comunes)
    salida = []
    for u, (n, p) in sorted(puntaje.items(), key=lambda x: -x[1][1]):
        if not u or u in base or "news.google.com" in u:
            continue
        if n.get("lista_seria") or PROVINCIAL.search(n.get("dominio", "")):
            salida.append({"url": u, "medio": n.get("medio", ""), "fecha": n.get("fecha", "")})
        if len(salida) >= maximo:
            break
    return salida


def arc_originales(u):
    """Originales de una foto de Arc: cloudfront-us-east-1.images.arcpublishing.com/<medio>/<ID>.jpg (se prueban nombres de medio)."""
    p = urllib.parse.urlsplit(u)
    if "/resizer/" not in p.path:
        return []
    m = re.search(r"([A-Z0-9]{26})(?:\.[A-Za-z]+)?$", p.path)
    if not m:
        return []
    base = p.netloc.replace("www.", "").split(".")[0]
    nombres = list(dict.fromkeys([base, base + "ar", base + "-ar", {"lanacion": "gruponacion"}.get(base, base)]))
    return [f"https://cloudfront-us-east-1.images.arcpublishing.com/{n}/{m.group(1)}.jpg" for n in nombres]


def nombres_propios(t):
    """Nombres propios centrales del tema (personas, instituciones, lugares)."""
    texto = t.get("titulo", "")
    cands = re.findall(r"[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+(?:\s+(?:de\s+(?:la\s+)?|del\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)+", texto)
    unicos = [c for c in dict.fromkeys(cands) if len(c.split()) <= 4]
    return unicos[:2]  # solo nombres de dos palabras o más: un nombre suelto ("Palermo") trae fotos de cualquier otro lugar


NO_PERSONA = re.compile(r"\b(naciones|unidas|ministerio|consejo|gobierno|universidad(es)?|nacional(es)?|c[aá]mara|senado|"
                        r"legislatura|fondo|banco|calendario|ciudad|provincia|avenida|corte|justicia|capital|humano|"
                        r"federaci[oó]n|asociaci[oó]n|instituto|secretar[ií]a|direcci[oó]n|oficina|programa|plan|ley|"
                        r"diputados|entre|r[ií]os|buenos|aires|argentina|estados|observatorio|monitor|econ[oó]mico|social|"
                        r"rep[uú]blica|congreso|partido|frente|libertad|avanza|casa|rosada|tribunal|polic[ií]a|fuerza)\b", re.I)


def es_persona(nombre):
    """True si el nombre propio parece de una persona ("Sandra Pettovello"), no de una institución o un lugar. Wikimedia
    con "Naciones Unidas" trajo la avenida Naciones Unidas de Quito y una negociación en Ecuador (3/12/2026)."""
    n = RE_ANIO.sub(" ", nombre).strip() if "RE_ANIO" in globals() else nombre
    palabras = n.split()
    return 2 <= len(palabras) <= 4 and not NO_PERSONA.search(n) and all(p[0].isupper() for p in palabras if len(p) > 3)


def wikimedia(nombre, lado_min=1080, limite=12, filtro=""):
    """Fotos de Wikimedia Commons (archivos) para `nombre`: lista de dicts con url, tam, licencia y descripción.
    `filtro` agrega condiciones del buscador de Commons (SOLO_FOTOS), para que los primeros resultados no sean PDF ni fotos chicas."""
    q = urllib.parse.urlencode({
        "action": "query", "generator": "search", "gsrsearch": (nombre + " " + filtro).strip(), "gsrnamespace": 6, "gsrlimit": limite,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1920, "format": "json"})
    req = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers={"User-Agent": UA_API})
    with urllib.request.urlopen(req, timeout=25) as r:
        d = json.loads(r.read().decode("utf-8"))
    salida = []
    for pag in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 99)):
        ii = (pag.get("imageinfo") or [{}])[0]
        w, h = ii.get("width", 0), ii.get("height", 0)
        if ii.get("mime") != "image/jpeg" or min(w, h) < lado_min:
            continue
        em = ii.get("extmetadata") or {}

        def val(k):
            return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (em.get(k) or {}).get("value", ""))).strip()
        salida.append({"url": ((ii.get("thumburl") if w > 1920 else None) or ii["url"]).split("?")[0], "tam": [w, h], "licencia": val("LicenseShortName"),
                       "titulo": pag.get("title", ""), "fecha": val("DateTimeOriginal") or val("DateTime"),
                       "descripcion": val("ImageDescription") or val("ObjectName") or pag.get("title", ""),
                       "autor": val("Artist")[:80], "pagina": ii.get("descriptionurl", "")})
    return salida


MAX_NOTAS_BUSCADOR = 14
DIAS_BUSCADOR = 4


def _consultas(t):
    """Consultas para el buscador: el título con sus palabras fuertes y los nombres propios con dos palabras del tema."""
    tit = t.get("titulo", "")
    palabras = [w for w in re.findall(r"[\wáéíóúñÁÉÍÓÚÑ%$,.]+", tit) if norm(w).strip(".,") not in STOP and len(w) > 2]
    qs = [" ".join(palabras[:8]), " ".join(palabras[:4])]
    fuertes = [w for w in palabras if not w[0].isupper()][:2]
    qs += [f"{n} {' '.join(fuertes)}" for n in nombres_propios(t)]
    # informes y datos ("Cuatro de cada diez chicos..."): siglas y nombres del título más las palabras más largas
    siglas = re.findall(r"\(([A-ZÁÉÍÓÚ]{3,})\)|\b([A-Z]{3,})\b", tit + " " + t.get("resumen", "")[:200])
    siglas = list(dict.fromkeys(a or b for a, b in siglas))[:2]
    largas = sorted({w for w in palabras if not w[0].isupper() and not re.search(r"\d", w)}, key=len, reverse=True)[:3]
    if siglas or largas:
        qs.append(" ".join(siglas + largas))
    return [q for q in dict.fromkeys(q.strip() for q in qs) if q]


def notas_buscador(t, bajar, ya=(), maximo=MAX_NOTAS_BUSCADOR):
    """Notas del mismo hecho en Bing Noticias (RSS, sin clave): lista de {url, medio, fecha}, una por medio, de los
    últimos días y que comparten palabras fuertes con el título del tema."""
    import email.utils
    import html as H
    kw = claves(t.get("titulo", "") + " " + " ".join(f.get("titulo", "") for f in t.get("fuentes") or []))
    kw_tit = claves(t.get("titulo", ""))
    dominios = {urllib.parse.urlsplit(u).netloc.replace("www.", "") for u in ya}
    limite = datetime.now(timezone.utc) - timedelta(days=DIAS_BUSCADOR)
    salida = []
    for q in _consultas(t):
        url = "https://www.bing.com/news/search?" + urllib.parse.urlencode({"q": q, "format": "rss", "cc": "AR", "setlang": "es"})
        try:
            x = bajar(url)[0].decode("utf-8", "ignore")
        except Exception as e:
            print(f"  Bing Noticias no respondió ({q}): {e}")
            continue
        for it in re.findall(r"<item>(.*?)</item>", x, re.S):
            def campo(n):
                m = re.search(rf"<{n}>(.*?)</{n}>", it, re.S)
                return H.unescape(m.group(1)).strip() if m else ""
            link = campo("link")
            m = re.search(r"[?&]url=([^&]+)", link)
            u = urllib.parse.unquote(m.group(1)) if m else link
            dom = urllib.parse.urlsplit(u).netloc.replace("www.", "")
            if not u.startswith("http") or dom in dominios:
                continue
            try:
                f = email.utils.parsedate_to_datetime(campo("pubDate"))
                if f.tzinfo is None:
                    f = f.replace(tzinfo=timezone.utc)
                if f < limite:
                    continue
                fecha = f.strftime("%Y-%m-%d")
            except Exception:
                fecha = ""
            titulo = campo("title")
            comunes = len(kw & claves(titulo))
            if comunes < 2 or len(kw_tit & claves(titulo)) < 2:
                continue  # otro hecho
            dominios.add(dom)
            salida.append({"url": u, "medio": campo("News:Source") or dom, "fecha": fecha, "titulo": titulo, "buscador": True})
            if len(salida) >= maximo:
                return salida
    return salida


def _enlaces(html, base):
    for href, txt in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.S | re.I):
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt)).strip()
        if len(txt) > 25:
            yield urllib.parse.urljoin(base, href), txt


def oficiales(t, bajar, maximo=3):
    """Noticias oficiales (Casa Rosada, argentina.gob.ar) cuyo título coincide con el tema, si es del Gobierno nacional."""
    if not GOBIERNO.search(t.get("titulo", "") + " " + t.get("resumen", "")):
        return []
    kw = claves(t.get("titulo", ""))
    hallados = []
    for portada in ("https://www.casarosada.gob.ar/informacion/actividad-oficial", "https://www.argentina.gob.ar/noticias"):
        try:
            html, final = bajar(portada)
        except Exception:
            continue
        for u, txt in _enlaces(html.decode("utf-8", "ignore"), final):
            if len(kw & claves(txt)) >= 2 and ("casarosada.gob.ar" in u or "argentina.gob.ar/noticias" in u):
                hallados.append((len(kw & claves(txt)), u))
    hallados.sort(reverse=True)
    return [{"url": u, "medio": "Casa Rosada" if "casarosada" in u else "argentina.gob.ar", "fecha": ""} for _, u in hallados[:maximo]]


# --- Fotos de archivo de un caso con historia ---------------------------------------------------------------------

DIAS_ARCHIVO = 45          # una nota de hace más de esto ya es "de archivo" frente al hecho nuevo
MAX_NOTAS_ARCHIVO = 8
ANIO_HOY = datetime.now(timezone.utc).year
RE_ANIO = re.compile(r"\b(19[5-9]\d|20[0-4]\d)\b")


def anio_de(texto, tope=None):
    """Primer año (1950-2049) que aparece en el texto y no es posterior a `tope` (por defecto, el actual); None si no hay."""
    for m in RE_ANIO.finditer(str(texto or "")):
        if int(m.group(1)) <= (tope or ANIO_HOY):
            return int(m.group(1))
    return None


def epigrafe_de_archivo(epigrafe, fecha_nota=""):
    """(es_archivo, año) a partir del epígrafe de una foto de una nota: dice "archivo" o nombra un año anterior al de la nota."""
    e = norm(epigrafe)
    a_nota = anio_de(fecha_nota) or ANIO_HOY
    anio = anio_de(epigrafe, a_nota)
    if re.search(r"\b(de archivo|archivo|foto de epoca|imagen de archivo|ficha policial)\b", e) or (anio and anio < a_nota):
        return True, anio
    return False, anio


def _texto_tema(t):
    return norm(" ".join([t.get("titulo", ""), t.get("resumen", "")] + [f.get("titulo", "") for f in t.get("fuentes") or []]))


def casos_del_tema(t):
    """Casos de data/casos/casos.json (activos o cerrados) a los que corresponde el tema: coincide un grupo completo de
    "palabras" (como en casos.py, sin las de "excluir") o aparece el nombre completo de un protagonista."""
    texto = _texto_tema(t)
    hallados = []
    for c in cargar("data/casos/casos.json", {}).get("casos", []):
        if any(norm(x) in texto for x in c.get("excluir") or [] if norm(x)):
            continue
        grupos = [[norm(p) for p in g if norm(p)] for g in c.get("palabras") or []]
        if any(g and all(p in texto for p in g) for g in grupos) or any(norm(p.get("nombre", "")) in texto for p in c.get("protagonistas") or [] if len(p.get("nombre", "").split()) >= 2):
            hallados.append(c)
    return hallados


def anios_de_historia(t):
    """Años de historia que mencionan el tema y sus notas (por ejemplo 2017 en un fallo de 2026): lista ordenada de años
    anteriores en 3 o más al actual. Vacía si el tema es de hoy."""
    anios = {int(m.group(1)) for m in RE_ANIO.finditer(" ".join([t.get("titulo", ""), t.get("resumen", "")]))}
    return sorted(a for a in anios if a <= ANIO_HOY - 3)


def notas_de_archivo(t, casos, maximo=MAX_NOTAS_ARCHIVO):
    """Notas viejas de los casos del tema donde buscar fotos de archivo: lista de {url, medio, fecha, anio, epigrafe, caso}.
    Salen de "archivo.notas" del caso (a mano), de las fuentes de su cronología y de las notas que juntó casos.py con
    más de DIAS_ARCHIVO días. Se reparten entre años (la más vieja de cada año primero) y no incluyen las fuentes del tema."""
    base = {f.get("url") for f in t.get("fuentes") or []}
    limite = (datetime.now(timezone.utc) - timedelta(days=DIAS_ARCHIVO)).strftime("%Y-%m-%d")
    cands = {}
    for c in casos:
        cid = c.get("id", "")
        for n in (c.get("archivo") or {}).get("notas") or []:
            cands.setdefault(n.get("url"), dict(n, caso=cid, fecha=n.get("fecha") or str(n.get("anio") or "")))
        for h in c.get("cronologia") or []:
            if (h.get("fecha") or "9999")[:10] >= limite:
                continue
            for f in h.get("fuentes") or []:
                cands.setdefault(f.get("url"), {"url": f.get("url"), "medio": f.get("medio", ""), "fecha": h.get("fecha", ""), "caso": cid})
        for n in cargar(f"data/casos/notas/{cid}.json", {}).get("notas", []):
            if (n.get("fecha") or "9999")[:10] < limite:
                cands.setdefault(n.get("url"), {"url": n.get("url"), "medio": n.get("medio", ""), "fecha": n.get("fecha", ""), "caso": cid})
    utiles = [n for u, n in cands.items() if u and u not in base and "news.google.com" not in u]
    for n in utiles:
        n["anio"] = n.get("anio") or anio_de(n.get("fecha"))
        n.setdefault("epigrafe", "")
    por_anio = {}
    for n in sorted(utiles, key=lambda n: n.get("fecha") or ""):
        por_anio.setdefault(n["anio"], []).append(n)
    salida = []
    while por_anio and len(salida) < maximo:
        for a in sorted(por_anio, key=lambda a: a or 0):
            if por_anio[a] and len(salida) < maximo:
                salida.append(por_anio[a].pop(0))
        por_anio = {a: v for a, v in por_anio.items() if v}
    return salida


def consultas_wikimedia_archivo(t, casos):
    """Consultas de Wikimedia para fotos de archivo: las del caso ("archivo.wikimedia") o, si no hay caso pero las notas
    hablan de hechos de hace años, los nombres propios del tema. Lista de (consulta, año o None)."""
    q = []
    for c in casos:
        for x in (c.get("archivo") or {}).get("wikimedia") or []:
            q.append((x, anio_de(x)))
    if not q and anios_de_historia(t):
        q = [(n, None) for n in nombres_propios(t)]
    return list(dict.fromkeys(q))


SOLO_FOTOS = "filemime:jpeg filew:>1079 fileh:>1079"


def wikimedia_archivo(consulta, limite=12, filtro=""):
    """Wikimedia Commons con coincidencia estricta: solo las fotos cuyo título o descripción contienen la frase de la consulta tal cual
    (sin el año), así "Micaela García" no trae a "García" con otra Micaela de fotógrafa en los créditos. Suma "anio" (de la fecha o del título)."""
    frase = " ".join(re.findall(r"[a-z0-9]+", norm(RE_ANIO.sub(" ", consulta))))
    anio = anio_de(consulta)
    salida = []
    for w in wikimedia(consulta, limite=limite, filtro=filtro):
        texto = " ".join(re.findall(r"[a-z0-9]+", norm(w["titulo"] + " " + w["descripcion"])))
        if not frase or frase not in texto:
            continue
        if anio and (anio_de(w["fecha"] + " " + w["titulo"] + " " + w["descripcion"]) or anio) != anio:
            continue
        w["anio"] = anio_de(w["fecha"] + " " + w["titulo"]) or anio
        salida.append(w)
    return salida
