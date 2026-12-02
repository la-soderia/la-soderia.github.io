#!/usr/bin/env python3
"""Notas completas para la curaduría.

La curaduría en la nube no abre los sitios de los medios pero sí lee el repo. Este paso corre en el rastrillo
(cada hora, en GitHub, que tiene internet): para los candidatos mejor rankeados de data/candidatos.json (hasta
MAX_POR_CORRIDA por corrida, saltando las ya bajadas) baja el texto completo de la nota y lo guarda en
data/notas/<hash-url>.json con título, bajada, autor, fecha, el texto (articleBody del JSON-LD o, si no, los <p>
del cuerpo) y las fotos con su epígrafe y tamaño. data/notas/indice.json mapea url -> archivo. Se borran las de
más de 3 días. Una nota que falla no rompe nada: se saltea.

Uso: python3 scripts/notas.py
"""
import hashlib
import html as htmllib
import json
import re
import ssl
import struct
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arte_auto  # noqa: E402
import control_arte  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DIR = RAIZ / "data" / "notas"
MAX_POR_CORRIDA = 40
MAX_NOTAS_POR_CANDIDATO = 3
MAX_FOTOS = 8
DIAS_VIDA = 3
TIMEOUT = 15
PRESUPUESTO_S = 600  # tope de tiempo de toda la corrida, para no demorar el rastrillo
UA = arte_auto.UA["User-Agent"]
CTX = ssl.create_default_context()


def bajar(url, limite=3_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-AR,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=CTX) as r:
        return r.read(limite), r.geturl()


def clave(url):
    return hashlib.sha1(url.encode()).hexdigest()[:16]


def limpiar(t):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", str(t or "")))).strip()


def resolver_google(url):
    """URL real de una nota de Google Noticias, o None si no se puede."""
    m = re.search(r"/articles/([A-Za-z0-9_-]+)", url)
    if m:
        try:
            raw = __import__("base64").urlsafe_b64decode(m.group(1) + "=" * (-len(m.group(1)) % 4))
            u = re.search(rb"https?://[\x21-\x7e]+", raw)
            if u:
                return u.group(0).decode()
        except Exception:
            pass
    try:
        b, final = bajar(url, 400_000)
        if "news.google.com" not in final and "google.com" not in urllib.parse.urlsplit(final).netloc:
            return final
        h = b.decode("utf-8", "ignore")
        m = re.search(r'data-n-au="([^"]+)"', h) or re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', h)
        if m and "google.com" not in urllib.parse.urlsplit(htmllib.unescape(m.group(1))).netloc:
            return htmllib.unescape(m.group(1))
    except Exception:
        pass
    return None


def _nodos(d):
    if isinstance(d, list):
        for x in d:
            yield from _nodos(x)
    elif isinstance(d, dict):
        yield d
        for v in d.values():
            if isinstance(v, (dict, list)):
                yield from _nodos(v)


def _autor(a):
    if isinstance(a, list):
        return ", ".join(x for x in (_autor(i) for i in a) if x)
    if isinstance(a, dict):
        return limpiar(a.get("name"))
    return limpiar(a)


def _meta(h, *nombres):
    for m in re.findall(r"<meta[^>]+>", h):
        for n in nombres:
            if re.search(rf'(?:property|name)=["\']{re.escape(n)}["\']', m):
                c = re.search(r'content=["\']([^"\']*)', m)
                if c and c.group(1).strip():
                    return limpiar(c.group(1))
    return ""


def _parrafos(h):
    cuerpo = re.search(r"<article\b.*?</article>", h, re.S | re.I)
    zona = cuerpo.group(0) if cuerpo else h
    zona = re.sub(r"<(script|style|nav|footer|aside|form)\b.*?</\1>", " ", zona, flags=re.S | re.I)
    ps = [limpiar(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", zona, re.S | re.I)]
    return [p for p in ps if len(p) >= 50 and not re.search(r"suscrib|newsletter|cookies|todos los derechos|seguinos en", p, re.I)]


def tam_bytes(b):
    w = control_arte.tam_webp(b[:40])
    if w:
        return list(w)
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return list(struct.unpack(">II", b[16:24]))
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return [w, h]
        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def extraer(url):
    b, final = bajar(url)
    h = b.decode("utf-8", "ignore")
    titulo = bajada = autor = fecha = texto = ""
    for blk in re.findall(r"<script[^>]+ld\+json[^>]*>(.*?)</script>", h, re.S | re.I):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        for x in _nodos(d):
            if "Article" in str(x.get("@type", "")):
                titulo = titulo or limpiar(x.get("headline"))
                bajada = bajada or limpiar(x.get("description"))
                autor = autor or _autor(x.get("author"))
                fecha = fecha or str(x.get("datePublished") or "")
                if len(str(x.get("articleBody") or "")) > len(texto):
                    texto = limpiar(x["articleBody"])
    if len(texto) < 400:  # el JSON-LD no trae el cuerpo (o viene cortado): se juntan los <p>
        ps = _parrafos(h)
        if len("\n".join(ps)) > len(texto):
            texto = "\n".join(ps)
    titulo = titulo or _meta(h, "og:title", "twitter:title") or limpiar((re.search(r"<title>(.*?)</title>", h, re.S | re.I) or [0, ""])[1])
    bajada = bajada or _meta(h, "og:description", "description")
    autor = autor or _meta(h, "author", "article:author")
    fecha = fecha or _meta(h, "article:published_time", "date")
    if len(texto) < 300:
        raise ValueError("sin texto de la nota")
    fotos = []
    for cands, epi in arte_auto.imagenes_de_html(h, final)[:MAX_FOTOS * 2]:
        if len(fotos) >= MAX_FOTOS:
            break
        for u in cands:  # de la versión más grande a la más chica; algunos originales piden firma y dan 403
            try:
                bb, _ = bajar(u, 400_000)
                t = tam_bytes(bb)
            except Exception:
                t = None
            if t:
                fotos.append({"url": u, "epigrafe": epi, "tam": t})
                break
    # la foto más grande de la nota y si sirve de portada (a sangre en 1080x1350 sin agrandarse más de 1.1 veces)
    mayor = max(fotos, key=lambda f: f["tam"][0] * f["tam"][1], default=None)
    foto_mayor = None
    if mayor:
        e = control_arte.escala(mayor["tam"], (control_arte.W, control_arte.H))
        foto_mayor = dict(mayor, portada_a_sangre=e <= control_arte.ESCALA_MAX,
                          portada_con_foto_arriba=control_arte.escala(mayor["tam"], (control_arte.W, 820)) <= control_arte.ESCALA_MAX)
    # links a documentos oficiales (Justicia, Boletín Oficial...) que cita la nota: los lee scripts/primarias.py
    oficiales = []
    for u in re.findall(r'href=["\'](https?://[^"\']+)', h):
        u = htmllib.unescape(u)
        if re.search(r"(?:^|\.)(cij\.gov\.ar|csjn\.gov\.ar|mpf\.gob\.ar|fiscales\.gob\.ar|pjn\.gov\.ar|boletinoficial\.gob\.ar|"
                     r"jusentrerios\.gov\.ar|justiciacordoba\.gob\.ar|scba\.gov\.ar|mpba\.gov\.ar|jus\.mendoza\.gov\.ar|"
                     r"infoleg\.gob\.ar|argentina\.gob\.ar|jusbaires\.gob\.ar|mpd\.gov\.ar)$", urllib.parse.urlsplit(u).netloc.lower()) \
                and len(urllib.parse.urlsplit(u).path.strip("/")) > 3 and u not in oficiales:
            oficiales.append(u)
    return {"url": url, "url_final": final, "titulo": titulo, "bajada": bajada, "autor": autor, "fecha": fecha,
            "enlaces_oficiales": oficiales[:10], "texto": texto, "foto_mayor": foto_mayor, "fotos": fotos, "bajada_el": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def urls_para_bajar(cands, indice):
    vistas, salida = set(), []
    for c in cands:  # candidatos.json viene ordenado por prioridad
        for n in sorted(c.get("notas") or [], key=lambda n: not n.get("lista_seria"))[:MAX_NOTAS_POR_CANDIDATO]:
            u = n.get("url") or ""
            if u and u not in vistas and u not in indice:
                vistas.add(u)
                salida.append(u)
    return salida


def limpiar_viejas(indice):
    tope = datetime.now(timezone.utc) - timedelta(days=DIAS_VIDA)
    for f in list(DIR.glob("*.json")):
        if f.name == "indice.json":
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            cuando = datetime.fromisoformat(d["bajada_el"])
        except Exception:
            cuando = datetime.fromtimestamp(f.stat().st_mtime, timezone.utc)
        if cuando < tope:
            f.unlink()
    for u, a in list(indice.items()):
        if not (DIR / a).exists():
            del indice[u]


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    ip = DIR / "indice.json"
    try:
        indice = json.loads(ip.read_text(encoding="utf-8"))
    except Exception:
        indice = {}
    limpiar_viejas(indice)
    try:
        cands = json.loads((RAIZ / "data" / "candidatos.json").read_text(encoding="utf-8")).get("candidatos", [])
    except Exception as e:
        print(f"sin candidatos: {e}")
        return 0
    inicio, ok, fallas = time.time(), 0, 0
    for u in urls_para_bajar(cands, indice):
        if ok + fallas >= MAX_POR_CORRIDA or time.time() - inicio > PRESUPUESTO_S:
            break
        try:
            real = u
            if "news.google.com" in u:
                real = resolver_google(u)
                if not real:
                    continue
                if real in indice:
                    indice[u] = indice[real]
                    continue
            nota = extraer(real)
            nota["url"] = real
            arch = f"{clave(real)}.json"
            (DIR / arch).write_text(json.dumps(nota, ensure_ascii=False, indent=1), encoding="utf-8")
            indice[real] = arch
            if u != real:
                indice[u] = arch
            ok += 1
            print(f"  ok {real[:90]} ({len(nota['texto'])} caracteres, {len(nota['fotos'])} fotos)")
        except Exception as e:
            fallas += 1
            print(f"  no pude bajar {u[:90]}: {e}")
    ip.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Notas: {ok} nuevas, {fallas} con error, {len(indice)} en el índice.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # nunca romper el rastrillo
        print(f"notas.py falló: {e}")
        sys.exit(0)
