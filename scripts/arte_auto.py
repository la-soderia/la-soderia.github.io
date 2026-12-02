#!/usr/bin/env python3
"""Arte automático de los carruseles (estilo de Soda "vertigo") para las ideas que no lo traen.

Uso: python3 scripts/arte_auto.py [edicion.json]

La curaduría de las 11 y las 15 corre en un entorno sin acceso a los sitios de los medios, así que no
puede bajar fotos. Este paso corre en GitHub (con internet) antes de armar las placas:
  - baja la foto principal de cada nota fuente, en la mayor resolución que dé el medio
    (Infobae y los demás sitios en Arc: el original del "resizer"; si no, la og:image);
  - arma las 5 slides con los textos de idea_carrusel (portada, placas y cierre);
  - lo guarda en data/fotos/<id>.json con "auto": true, para que el aviso diga que hay que revisar las fotos.
No toca el arte que ya existe en estilo "vertigo".
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placas import tam_imagen  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
CRIMEN = re.compile(r"femicid|asesin|homicid|crimen|mataron|matar|muert[oa]s?\b|violaci|abuso sexual", re.I)
MIN_LADO = 500   # lado corto mínimo; por debajo de 1000 se avisa como baja resolución


def bajar(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def imagenes_de(url_nota):
    """Fotos de la nota: grupos de candidatas (cada grupo es una foto, de la versión más grande a la más chica).
    Solo las que el medio declara como de la nota (og:image y las ImageObject del NewsArticle), no las de notas relacionadas."""
    try:
        html, final = bajar(url_nota)
    except Exception as e:
        print(f"  no pude abrir {url_nota[:80]}: {e}")
        return []
    h = html.decode("utf-8", "ignore")
    urls = []
    for m in re.findall(r"<meta[^>]+>", h):
        if re.search(r'(?:property|name)=["\'](?:og:image|twitter:image)(?::src)?["\']', m):
            c = re.search(r'content=["\']([^"\']+)', m)
            if c:
                urls.append(c.group(1))
    for blk in re.findall(r"<script[^>]+ld\+json[^>]*>(.*?)</script>", h, re.S):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        for x in (d if isinstance(d, list) else [d]):
            if isinstance(x, dict) and "Article" in str(x.get("@type", "")):
                ims = x.get("image") or []
                for im in (ims if isinstance(ims, list) else [ims]):
                    urls.append(im.get("url") if isinstance(im, dict) else im)
    grupos, ids = [], set()
    for u in urls:
        if not u:
            continue
        u = urllib.parse.urljoin(final, html_unescape(u))
        clave = re.sub(r"[?#].*$", "", u)
        if clave in ids or re.search(r"logo|placeholder|default", clave, re.I):
            continue
        ids.add(clave)
        grupos.append(list(dict.fromkeys(mejores(u) + [u])))
    return grupos


def html_unescape(s):
    return s.replace("&amp;", "&")


def mejores(u):
    """Versiones en más resolución de la misma foto (sin los parámetros de achicado)."""
    p = urllib.parse.urlsplit(u)
    q = urllib.parse.parse_qsl(p.query)
    cands = []
    if "/resizer/" in p.path:  # Arc (Infobae, La Nación, Clarín...): el original sin parámetros
        cands.append(urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", "")))
        sin_tam = [(k, v) for k, v in q if k not in ("width", "height", "smart", "quality", "w", "h")]
        cands.append(urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(sin_tam), "")))
    else:
        sin_tam = [(k, v) for k, v in q if k.lower() not in ("width", "height", "w", "h", "resize", "fit")]
        if len(sin_tam) != len(q):
            cands.append(urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(sin_tam), "")))
    return cands


def guardar_foto(cands, destino):
    """Baja la candidata más grande que sea una imagen de verdad. Devuelve (ancho, alto) o None."""
    mejor = None
    for u in cands[:4]:
        try:
            b, _ = bajar(u)
        except Exception:
            continue
        if not (b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n"):
            continue
        tmp = destino.with_suffix(".tmp")
        tmp.write_bytes(b)
        try:
            t = tam_imagen(tmp)
        except Exception:
            t = None
        if t and (not mejor or t[0] * t[1] > mejor[1][0] * mejor[1][1]):
            mejor = (b, t)
        tmp.unlink(missing_ok=True)
    if not mejor or min(mejor[1]) < MIN_LADO:
        return None
    destino.write_bytes(mejor[0])
    return mejor[1]


def limpiar(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def normal(t):
    return re.sub(r"[^a-z0-9áéíóúñü]+", "", limpiar(t).replace("*", "").lower())


def slides_de(ic, n_fotos):
    portada = limpiar(ic.get("portada"))
    placas = [limpiar(p) for p in ic.get("placas") or [] if limpiar(p)]
    # la primera placa suele repetir la portada
    if placas and (normal(placas[0]).startswith(normal(portada)) or normal(portada).startswith(normal(placas[0].split("|")[0]))):
        placas = placas[1:]
    # notas internas de la curaduría que nunca pueden salir publicadas
    placas = [p for p in placas if not re.search(r"pendiente|a chequear|cuando se confirme|completar|\bTODO\b", p, re.I)]
    foto = iter(range(1, 99))
    def f():  # cada foto una sola vez; si no alcanzan, la placa va sin foto
        k = next(foto)
        return k if k < n_fotos else None
    sl = [{"layout": "portada", "foto": 0 if n_fotos else None, "titulo": portada}]
    cierre = placas.pop() if placas and "?" in placas[-1] else None
    for p in placas[:3]:
        tit, _, tx = p.partition("|") if "|" in p else ("", "", p)
        sl.append({"layout": "texto", "foto": f(), "titulo": limpiar(tit).replace("*", ""), "texto": limpiar(tx)})
    if cierre:
        preg, _, resto = cierre.replace("*", "").partition("?")
        sl.append({"layout": "cierre", "foto": f(), "titulo": limpiar(preg) + "?", "texto": limpiar(resto) or "Contanos en comentarios"})
    return sl


def main(a):
    archivo = Path(a[0]) if a else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    fj = RAIZ / "data" / "fotos" / f"{eid}.json"
    arte = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:3]
    cambios = 0
    for t in temas:
        viejo = arte.get(t["id"])
        if isinstance(viejo, dict) and viejo.get("estilo") == "vertigo" and viejo.get("slides"):
            continue
        ic = t["idea_carrusel"]
        carpeta = RAIZ / "carruseles" / "fotos" / eid
        carpeta.mkdir(parents=True, exist_ok=True)
        fotos, vistas = [], set()
        for fu in t.get("fuentes") or []:
            u = fu.get("url", "")
            if not u or "news.google.com" in u or len(fotos) >= 4:
                continue
            for cands in imagenes_de(u):
                if len(fotos) >= 4 or cands[-1] in vistas:
                    continue
                vistas.update(cands)
                dest = carpeta / f"{t['id']}-{len(fotos) + 1}.jpg"
                tam = guardar_foto(cands, dest)
                if tam:
                    baja = " BAJA RESOLUCIÓN, buscar una mejor" if min(tam) < 1000 else ""
                    fotos.append({"archivo": str(dest.relative_to(RAIZ)), "medio": fu.get("medio", ""), "fecha": (fu.get("fecha") or "")[:10],
                                  "que_muestra": f"Foto de la nota ({tam[0]}x{tam[1]} px; automática, revisar que sea del hecho){baja}",
                                  "nota_url": u, "foco": [0.5, 0.4], "color": True, "tam": list(tam)})
                    print(f"  {t['id']}: foto {tam[0]}x{tam[1]} de {fu.get('medio')}")
        texto_tema = " ".join([t.get("titulo", ""), t.get("resumen", "")])
        nuevo = {"estilo": "vertigo", "auto": True, "etiqueta": ic.get("etiqueta") or t.get("seccion", ""),
                 "fotos": fotos, "slides": slides_de(ic, len(fotos))}
        if CRIMEN.search(texto_tema):
            nuevo["fondo"] = "negro"
        arte[t["id"]] = nuevo
        cambios += 1
        print(f"{t['id']}: arte automático con {len(fotos)} fotos y {len(nuevo['slides'])} placas")
    if cambios:
        fj.parent.mkdir(parents=True, exist_ok=True)
        fj.write_text(json.dumps(arte, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{eid}: {cambios} carruseles con arte automático")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
