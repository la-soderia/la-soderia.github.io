#!/usr/bin/env python3
"""Fuentes primarias para los temas judiciales.

En Micaela García el motor explicó mal el fallo porque leyó solo las notas de los medios y no el comunicado de la
Justicia. Este paso busca el documento o comunicado oficial y lo guarda para que la curaduría y el verificador lo lean.

Para cada nota completa de data/notas/ que habla de un tema judicial (fallo, sentencia, condena, tribunal, Corte,
Cámara, juez, fiscal, imputación...):
  1. Toma los links a sitios oficiales que aparecen en la nota (scripts/notas.py los guarda en "enlaces_oficiales")
     o que están escritos en su texto (cij.gov.ar, csjn.gov.ar, boletinoficial.gob.ar...).
  2. Busca en los buscadores propios de los sitios que andan sin login: fiscales.gob.ar y mpf.gob.ar (búsqueda
     "?s=" de WordPress) y el listado de noticias de jusentrerios.gov.ar. Los resultados se aceptan solo si el
     título comparte nombres propios con la nota.
  3. Para normas, abre el aviso del Boletín Oficial cuando la nota lo enlaza.

Guarda data/primarias/<hash>.json (url, organismo, titulo, texto, nota_origen) y data/primarias/indice.json.

Qué funciona de verdad (probado desde una máquina de la redacción, 2/12/2026), ver VERIFICACION.md:
  anda     fiscales.gob.ar (búsqueda), mpf.gob.ar (búsqueda), boletinoficial.gob.ar (avisos por link),
           jusentrerios.gov.ar (listado de noticias; la búsqueda se cuelga), justiciacordoba.gob.ar (portada, sin buscador útil)
  no anda  cij.gov.ar y csjn.gov.ar (el certificado TLS no valida: falta el intermedio en el servidor; no se desactiva
           la verificación), jus.mendoza.gov.ar (no resuelve el dominio), juscorrientes.gov.ar (403)
Una fuente que falla se saltea y queda anotada en data/primarias/log.json; nunca rompe el rastrillo.

Uso: python3 scripts/primarias.py
"""
import hashlib
import html as htmllib
import json
import re
import sys
import time
import unicodedata
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notas as N  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DIR = RAIZ / "data" / "primarias"
NOTAS = RAIZ / "data" / "notas"
DIAS_VIDA = 10
MAX_NOTAS = 20
MAX_POR_NOTA = 3
PRESUPUESTO_S = 240
HORAS_ENTRE_CONSULTAS = 12

RE_JUDICIAL = re.compile(r"\b(fallo|sentencia|condena[dr]?[oa]?s?|condenaron|tribunal|corte\s+suprema|c[aá]mara|juez[a]?|"
                         r"jueces|fiscal(?:es|a)?|imputaci[oó]n|imputad[oa]|procesad[oa]|prisi[oó]n\s+perpetua|veredicto|"
                         r"juicio|casaci[oó]n|apelaci[oó]n|querella|fiscal[ií]a)\b", re.I)
DOMINIOS = {  # dominio -> organismo
    "cij.gov.ar": "Centro de Información Judicial",
    "csjn.gov.ar": "Corte Suprema de Justicia de la Nación",
    "mpf.gob.ar": "Ministerio Público Fiscal de la Nación",
    "fiscales.gob.ar": "Ministerio Público Fiscal de la Nación",
    "pjn.gov.ar": "Poder Judicial de la Nación",
    "jusentrerios.gov.ar": "Poder Judicial de Entre Ríos",
    "justiciacordoba.gob.ar": "Poder Judicial de Córdoba",
    "poderjudicial.gob.ar": "Poder Judicial",
    "scba.gov.ar": "Suprema Corte de la Provincia de Buenos Aires",
    "mpba.gov.ar": "Ministerio Público de la Provincia de Buenos Aires",
    "jus.mendoza.gov.ar": "Poder Judicial de Mendoza",
    "juscorrientes.gov.ar": "Poder Judicial de Corrientes",
    "jusbaires.gob.ar": "Consejo de la Magistratura de la Ciudad de Buenos Aires",
    "mpd.gov.ar": "Ministerio Público de la Defensa",
    "boletinoficial.gob.ar": "Boletín Oficial de la República Argentina",
    "infoleg.gob.ar": "Infoleg (Ministerio de Justicia)",
    "argentina.gob.ar": "Gobierno nacional (argentina.gob.ar)",
}
RE_ENLACE = re.compile(r"https?://(?:[\w-]+\.)*(" + "|".join(re.escape(d) for d in DOMINIOS) + r")(?:/[^\s\"'<>)\]]*)?", re.I)
STOP = {"el", "la", "los", "las", "un", "una", "de", "del", "en", "y", "a", "por", "con", "para", "al", "que", "se", "su",
        "sus", "lo", "es", "fue", "tras", "sobre", "como", "ley", "caso"}


def norm(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def organismo(url):
    h = urllib.parse.urlsplit(url).netloc.lower()
    for d, o in DOMINIOS.items():
        if h == d or h.endswith("." + d):
            return o
    return ""


def propios(titulo):
    """Nombres propios (de dos palabras o más) del título de la nota, para buscar y para comparar."""
    res = []
    for m in re.finditer(r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+)+", titulo):
        res.append(m.group(0))
    return res


def es_judicial(nota):
    base = f"{nota.get('titulo', '')} {nota.get('bajada', '')} {(nota.get('texto') or '')[:800]}"
    return len(RE_JUDICIAL.findall(base)) >= 2


def texto_oficial(h, url):
    h2 = re.sub(r"<(script|style|nav|footer|header|aside|form|noscript)\b.*?</\1>", " ", h, flags=re.S | re.I)
    if "boletinoficial.gob.ar" in url:
        t = N.limpiar(h2)
        i = t.find("Ver texto del aviso")
        t = t[i + len("Ver texto del aviso"):] if i >= 0 else t
        j = t.find("Volver")
        return t[:j].strip() if j > 200 else t[:20000].strip()
    ps = N._parrafos(h2)
    if len("\n".join(ps)) < 300:  # páginas sin <article>: todos los párrafos largos
        ps = [N.limpiar(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", h2, re.S | re.I)]
        ps = [p for p in ps if len(p) >= 60]
    return "\n".join(ps)


def bajar_doc(url, origen):
    b, final = N.bajar(url, 2_000_000)
    h = b.decode("utf-8", "ignore") if "charset=windows-1252" not in str(b[:600]).lower() else b.decode("cp1252", "ignore")
    titulo = N._meta(h, "og:title", "twitter:title") or N.limpiar((re.search(r"<title>(.*?)</title>", h, re.S | re.I) or [0, ""])[1])
    if "boletinoficial.gob.ar" in final:
        m = re.search(r"(Resoluci[oó]n|Decreto|Decisi[oó]n|Disposici[oó]n|Ley)\s+[\d./A-Za-z-]+", N.limpiar(h))
        titulo = (m.group(0) if m else titulo) or "Aviso del Boletín Oficial"
    texto = texto_oficial(h, final)
    if len(texto) < 200:
        raise ValueError("sin texto del documento")
    return {"url": final, "organismo": organismo(final), "titulo": titulo, "texto": texto, "nota_origen": origen,
            "bajada_el": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def links_de_nota(nota):
    sal = list(nota.get("enlaces_oficiales") or [])
    sal += [m.group(0).rstrip(".,;") for m in RE_ENLACE.finditer(nota.get("texto") or "")]
    # solo documentos, no portadas
    return [u for u in dict.fromkeys(sal) if len(urllib.parse.urlsplit(u).path.strip("/")) > 3]


def parecidos(titulo_hallado, claves):
    t = norm(titulo_hallado)
    return sum(1 for c in claves if norm(c) in t)


def buscar_wp(base, consulta, claves):
    """Búsqueda ?s= de WordPress (fiscales.gob.ar, mpf.gob.ar). Devuelve [(url, titulo)] que comparten nombres propios."""
    b, _ = N.bajar(f"{base}/?s={urllib.parse.quote_plus(consulta)}", 1_500_000)
    h = b.decode("utf-8", "ignore")
    hallados = []
    for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', h, re.S):
        u, t = m.group(1), N.limpiar(m.group(2))
        if urllib.parse.urlsplit(u).netloc != urllib.parse.urlsplit(base).netloc or len(t) < 25 or "?s=" in u:
            continue
        if parecidos(t, claves) >= min(2, len(claves)) and (u, t) not in hallados and len(urllib.parse.urlsplit(u).path.strip("/")) > 10:
            hallados.append((u, t))
    return hallados


def buscar_jusentrerios(claves):
    b, _ = N.bajar("https://www.jusentrerios.gov.ar/noticias/", 1_500_000)
    h = b.decode("utf-8", "ignore")
    hallados = []
    for m in re.finditer(r'<a[^>]+href="(https://www\.jusentrerios\.gov\.ar/[^"]+)"[^>]*>(.*?)</a>', h, re.S):
        u, t = m.group(1), N.limpiar(m.group(2))
        if len(t) >= 25 and parecidos(t, claves) >= min(2, len(claves)) and (u, t) not in hallados and "/noticias/" not in u.rstrip("/")[-9:]:
            hallados.append((u, t))
    return hallados


def cargar(p, defecto):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    indice = cargar(DIR / "indice.json", {})
    consultas = cargar(DIR / "consultas.json", {})
    log = cargar(DIR / "log.json", {})
    ahora = datetime.now(timezone.utc)
    tope = ahora - timedelta(days=DIAS_VIDA)
    for u, a in list(indice.items()):  # limpieza de viejas
        d = cargar(DIR / a, None)
        try:
            vieja = datetime.fromisoformat(d["bajada_el"]) < tope
        except Exception:
            vieja = d is None
        if vieja:
            (DIR / a).unlink(missing_ok=True)
            del indice[u]
    indice_notas = cargar(NOTAS / "indice.json", {})
    judiciales = []
    for arch in sorted(set(indice_notas.values())):
        n = cargar(NOTAS / arch, None)
        if n and es_judicial(n):
            judiciales.append(n)
    print(f"Primarias: {len(judiciales)} notas judiciales de {len(set(indice_notas.values()))}.")
    inicio, nuevas = time.time(), 0

    def guardar(url, origen):
        nonlocal nuevas
        if url in indice:
            return True
        try:
            d = bajar_doc(url, origen)
        except Exception as e:
            host = urllib.parse.urlsplit(url).netloc
            log[host] = {"cuando": ahora.isoformat(timespec="seconds"), "error": str(e)[:160], "url": url}
            print(f"  no pude bajar {url[:90]}: {e}")
            return False
        a = f"{hashlib.sha1(d['url'].encode()).hexdigest()[:16]}.json"
        (DIR / a).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        indice[url] = indice[d["url"]] = a
        nuevas += 1
        print(f"  ok {d['organismo']} · {d['titulo'][:70]} ({len(d['texto'])} caracteres)")
        return True

    for n in judiciales[:MAX_NOTAS]:
        if time.time() - inicio > PRESUPUESTO_S:
            break
        origen = n.get("url", "")
        for u in links_de_nota(n)[:MAX_POR_NOTA]:
            guardar(u, origen)
        claves = propios(n.get("titulo", ""))[:3]
        if not claves:
            continue
        consulta = " ".join(claves[:2])
        clave_c = norm(consulta)
        ult = consultas.get(clave_c)
        if ult and datetime.fromisoformat(ult) > ahora - timedelta(hours=HORAS_ENTRE_CONSULTAS):
            continue
        consultas[clave_c] = ahora.isoformat(timespec="seconds")
        buscadores = [("fiscales.gob.ar", lambda: buscar_wp("https://www.fiscales.gob.ar", consulta, claves)),
                      ("mpf.gob.ar", lambda: buscar_wp("https://www.mpf.gob.ar", consulta, claves)),
                      ("jusentrerios.gov.ar", lambda: buscar_jusentrerios(claves))]
        for nombre, f in buscadores:
            try:
                for u, t in f()[:MAX_POR_NOTA]:
                    guardar(u, origen)
            except Exception as e:
                log[nombre] = {"cuando": ahora.isoformat(timespec="seconds"), "error": f"búsqueda: {str(e)[:140]}"}
                print(f"  búsqueda en {nombre} falló: {e}")
    (DIR / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    (DIR / "consultas.json").write_text(json.dumps(consultas, ensure_ascii=False, indent=1), encoding="utf-8")
    (DIR / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Primarias: {nuevas} nuevas, {len(set(indice.values()))} en el índice.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # nunca romper el rastrillo
        print(f"primarias.py falló: {e}")
        sys.exit(0)
