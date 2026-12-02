#!/usr/bin/env python3
"""Arte automático de los carruseles (estilo de Soda "vertigo") para las ideas que no lo traen.

Uso: python3 scripts/arte_auto.py [edicion.json]

La curaduría de las 11 y las 15 corre en un entorno sin acceso a los sitios de los medios, así que no
puede bajar fotos. Este paso corre en GitHub (con internet) antes de armar las placas:
  - baja las fotos de todas las notas fuente del tema hasta juntar una por placa: og:image, ImageObject del
    JSON-LD e <img> grandes del cuerpo (con su epígrafe), en la mayor resolución que dé el medio
    (Infobae y los demás sitios en Arc: el original del "resizer");
  - solo guarda las que pasan control_arte (lado corto de 1080 px o más, sin forma de frame de video);
  - arma las 5 slides con los textos de idea_carrusel (portada, placas y cierre);
  - lo guarda en data/fotos/<id>.json con "auto": true. Si no alcanzan las fotos, NO rellena con placas sin foto:
    control_arte.py marca el carrusel como frenado.
No toca el arte que ya existe en estilo "vertigo".
"""
import hashlib
import json
import shutil
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placas import tam_imagen  # noqa: E402
from control_arte import problema_foto, MIN_LADO  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
CRIMEN = re.compile(r"femicid|asesin|homicid|crimen|mataron|matar|muert[oa]s?\b|violaci|abuso sexual", re.I)


MAX_BANCO = 20  # fotos del banco por tema, como tope


def bajar(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def _imagenes_ld(nodo, salida):
    """ImageObject y campos image/thumbnailUrl de cualquier nivel del JSON-LD (incluido @graph)."""
    if isinstance(nodo, list):
        for x in nodo:
            _imagenes_ld(x, salida)
    elif isinstance(nodo, dict):
        tipo = str(nodo.get("@type", ""))
        if "ImageObject" in tipo and (nodo.get("url") or nodo.get("contentUrl")):
            salida.append((nodo.get("contentUrl") or nodo.get("url"), limpiar(nodo.get("caption") or nodo.get("description"))))
        for k, v in nodo.items():
            if k == "image" and not isinstance(v, (dict, list)) and v:
                salida.append((v, ""))
            elif k == "image" and isinstance(v, (dict, list)) and "Article" in tipo:
                for im in (v if isinstance(v, list) else [v]):
                    if isinstance(im, str):
                        salida.append((im, ""))
            if isinstance(v, (dict, list)):
                _imagenes_ld(v, salida)


def _imagenes_cuerpo(h):
    """<img> grandes del cuerpo de la nota (con el epígrafe de su <figure>); se pide el srcset más grande."""
    salida = []
    for fig in re.findall(r"<figure\b.*?</figure>", h, re.S | re.I):
        cap = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", fig, re.S | re.I)
        cap = limpiar(re.sub(r"<[^>]+>", " ", cap.group(1))) if cap else ""
        for tag in re.findall(r"<img\b[^>]*>", fig, re.I):
            u = _url_img(tag)
            if u:
                salida.append((u, cap))
    for tag in re.findall(r"<img\b[^>]*>", h, re.I):  # <img> sueltos con tamaño declarado grande
        w = re.search(r'\bwidth=["\']?(\d+)', tag)
        if w and int(w.group(1)) >= 600:
            u = _url_img(tag)
            if u:
                salida.append((u, ""))
    return salida


def _url_img(tag):
    mejor, ancho = None, -1
    for attr in ("srcset", "data-srcset"):
        m = re.search(attr + r'=["\']([^"\']+)', tag)
        if m:
            for parte in m.group(1).split(","):
                trozos = parte.strip().split()
                if not trozos:
                    continue
                w = int(re.sub(r"\D", "", trozos[1])) if len(trozos) > 1 and re.sub(r"\D", "", trozos[1]) else 0
                if w > ancho:
                    mejor, ancho = trozos[0], w
    if not mejor:
        for attr in ("data-src", "data-lazy-src", "data-original", "src"):
            m = re.search(r'(?<![\w-])' + attr + r'=["\']([^"\']+)', tag)
            if m and not m.group(1).startswith("data:"):
                mejor = m.group(1)
                break
    if mejor and re.search(r"\.(svg|gif)(\?|$)|logo|avatar|icon|sprite|pixel|banner|publicidad|/ads?/", mejor, re.I):
        return None
    return mejor


def imagenes_de(url_nota):
    """Fotos de la nota: lista de (candidatas, epígrafe); cada grupo es una foto, de la versión más grande a la más chica.
    Primero las que el medio declara (og:image, ImageObject del JSON-LD) y después las <img> grandes del cuerpo."""
    try:
        html, final = bajar(url_nota)
    except Exception as e:
        print(f"  no pude abrir {url_nota[:80]}: {e}")
        return []
    return imagenes_de_html(html.decode("utf-8", "ignore"), final)


def imagenes_de_html(h, final):
    """Lo mismo que imagenes_de pero sobre un HTML ya bajado (lo usa también notas.py)."""
    urls = []
    for m in re.findall(r"<meta[^>]+>", h):
        if re.search(r'(?:property|name)=["\'](?:og:image|twitter:image)(?::src)?["\']', m):
            c = re.search(r'content=["\']([^"\']+)', m)
            if c:
                urls.append((c.group(1), ""))
    for blk in re.findall(r"<script[^>]+ld\+json[^>]*>(.*?)</script>", h, re.S):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        _imagenes_ld(d, urls)
    urls += _imagenes_cuerpo(h)
    grupos, ids = [], set()
    for u, cap in urls:
        if not u or not isinstance(u, str):
            continue
        u = urllib.parse.urljoin(final, html_unescape(u))
        clave = re.sub(r"[?#].*$", "", u)
        if clave in ids or re.search(r"logo|placeholder|default", clave, re.I):
            continue
        ids.add(clave)
        grupos.append((list(dict.fromkeys(mejores(u) + [u])), cap))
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
    """Baja la candidata más grande que sea una imagen de verdad y que pase el control de fotos
    (lado corto >= MIN_LADO, sin forma de frame de video, sin compresión sospechosa). Devuelve (ancho, alto) o None."""
    mejor = None
    for u in cands[:5]:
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
        motivo = problema_foto(tmp) if t else "ilegible"
        tmp.unlink(missing_ok=True)
        if t and not motivo and (not mejor or t[0] * t[1] > mejor[1][0] * mejor[1][1]):
            mejor = (b, t)
    if not mejor:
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
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:5]
    cambios = 0
    for t in temas:
        viejo = arte.get(t["id"])
        if isinstance(viejo, dict) and viejo.get("estilo") == "vertigo" and viejo.get("slides"):
            # el arte hecho a mano no se toca; el automático frenado se reintenta (puede haber más fotos disponibles)
            if not (viejo.get("auto") and viejo.get("frenado")):
                continue
        ic = t["idea_carrusel"]
        carpeta = RAIZ / "carruseles" / "fotos" / eid
        carpeta.mkdir(parents=True, exist_ok=True)
        necesarias = len(slides_de(ic, 99))  # una foto distinta por placa
        # Banco de fotos: TODAS las utilizables (lado corto >= 1080, sin forma de frame de video) de todas las notas fuente.
        # De ahí salen las de las placas, y el verificador puede cambiar una eligiendo otra del banco.
        banco_dir = carpeta / "banco" / t["id"]
        shutil.rmtree(banco_dir, ignore_errors=True)
        banco_dir.mkdir(parents=True)
        banco, vistas, huellas = [], set(), set()
        for fu in t.get("fuentes") or []:
            u = fu.get("url", "")
            if not u or "news.google.com" in u or len(banco) >= MAX_BANCO:
                continue
            for cands, epigrafe in imagenes_de(u):
                if len(banco) >= MAX_BANCO:
                    break
                if cands[-1] in vistas:
                    continue
                vistas.update(cands)
                dest = banco_dir / f"{len(banco) + 1:02d}.jpg"
                tam = guardar_foto(cands, dest)
                if not tam:
                    continue
                h = hashlib.sha1(dest.read_bytes()).hexdigest()
                if h in huellas:  # la misma foto bajada desde otra nota
                    dest.unlink()
                    continue
                huellas.add(h)
                banco.append({"archivo": str(dest.relative_to(RAIZ)), "medio": fu.get("medio", ""), "fecha": (fu.get("fecha") or "")[:10],
                              "nota_url": u, "tam": list(tam), "epigrafe": epigrafe[:300]})
                print(f"  {t['id']}: banco {tam[0]}x{tam[1]} de {fu.get('medio')}")
        fotos = []
        for b in banco[:necesarias]:  # las placas usan las primeras del banco, cada una una sola vez
            dest = carpeta / f"{t['id']}-{len(fotos) + 1}.jpg"
            shutil.copy(RAIZ / b["archivo"], dest)
            que = f"Foto de la nota ({b['tam'][0]}x{b['tam'][1]} px; automática, revisar que sea del hecho)"
            if b["epigrafe"]:
                que = f"{b['epigrafe'][:160]} ({b['tam'][0]}x{b['tam'][1]} px; automática, revisar que sea del hecho)"
            fotos.append({"archivo": str(dest.relative_to(RAIZ)), "medio": b["medio"], "fecha": b["fecha"], "que_muestra": que,
                          "nota_url": b["nota_url"], "foco": [0.5, 0.4], "color": True, "tam": b["tam"]})
        for sobra in carpeta.glob(f"{t['id']}-*.jpg"):  # restos de una corrida anterior (solo de este tema)
            if re.fullmatch(re.escape(t["id"]) + r"-\d+\.jpg", sobra.name) and str(sobra.relative_to(RAIZ)) not in {f["archivo"] for f in fotos}:
                sobra.unlink()
        texto_tema = " ".join([t.get("titulo", ""), t.get("resumen", "")])
        nuevo = {"estilo": "vertigo", "auto": True, "etiqueta": ic.get("etiqueta") or t.get("seccion", ""),
                 "fotos": fotos, "banco": banco, "slides": slides_de(ic, len(fotos))}
        if CRIMEN.search(texto_tema):
            nuevo["fondo"] = "negro"
        arte[t["id"]] = nuevo
        cambios += 1
        print(f"{t['id']}: arte automático con {len(fotos)} fotos ({len(banco)} en el banco) y {len(nuevo['slides'])} placas")
    if cambios:
        fj.parent.mkdir(parents=True, exist_ok=True)
        fj.write_text(json.dumps(arte, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{eid}: {cambios} carruseles con arte automático")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
