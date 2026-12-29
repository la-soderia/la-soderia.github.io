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
from huella_foto import misma_escena
import clasificar_fotos
import json
import shutil
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banco_fotos  # noqa: E402
from control_arte import problema_foto, tam_imagen, es_webp, escala, caja_de, limite_de, ESCALA_MAX  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
CRIMEN = re.compile(r"femicid|asesin|homicid|crimen|mataron|matar|muert[oa]s?\b|violaci|abuso sexual", re.I)
# Una ley, un proyecto o una política sobre delitos no es un luto: va en azul "poder" (3/12/2026, Ficha Limpia
# salió en blanco y negro porque su resumen nombraba homicidio y femicidio). El luto es para el hecho mismo.
NO_LUTO = re.compile(r"\bley\b|proyecto|legislatura|senado|diputados|sancion|decreto|reforma|c[oó]digo|ficha limpia|presupuesto", re.I)


STOCK = re.compile(r"shutterstock|getty\s*images|istock|freepik|depositphotos|adobe\s*stock|stock\.adobe|dreamstime|123rf|pexels|unsplash|pixabay|ilustrativa", re.I)
SIN_FOTOS = re.compile(r"derechadiario\.com", re.I)  # sus fotos de portada son montajes (Milei con el escudo, 3/12/2026)
MAX_BANCO = 40       # fotos del banco por tema, como tope
MAX_POR_NOTA = 6     # fotos que se toman de cada nota, para repartir entre medios
MAX_POR_NOMBRE_WIKI = 6
MAX_ARCHIVO = 12     # fotos de archivo del caso que pueden sumarse por encima del tope del banco
MAX_POR_NOTA_ARCHIVO = 3
MAX_ITEMS = 10       # placas interiores de una lista numerada (diseño "item")
FOCO_1, FOCO_2 = [0.5, 0.4], [0.2, 0.3]  # encuadre normal y encuadre distinto para repetir una foto una vez


ESPERA_WIKI = [300]  # segundos que se pueden esperar en total cuando Wikimedia pide bajar el ritmo (429)


def bajar(url, timeout=25):
    cab = UA
    wiki = urllib.parse.urlsplit(url).netloc.endswith("wikimedia.org")
    if wiki:  # Wikimedia pide identificarse y no apurarse (28/12/2026: 429)
        cab = {"User-Agent": banco_fotos.UA_API}
        time.sleep(1.5)
    req = urllib.request.Request(url, headers=cab)
    while True:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.geturl()
        except urllib.error.HTTPError as e:
            if not wiki:
                raise
            pide = str(e.headers.get("Retry-After") or "")
            espera = max(5, int(pide)) if pide.isdigit() else 30
            print(f"  Wikimedia respondió {e.code} (pide esperar {pide or 'sin dato'}): {url[-70:]}")
            if e.code != 429 or espera > ESPERA_WIKI[0]:
                raise
            ESPERA_WIKI[0] -= espera
            time.sleep(espera)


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
                salida.append((u, cap or _alt(tag)))
    for tag in re.findall(r"<img\b[^>]*>", h, re.I):  # <img> sueltos con tamaño declarado grande
        w = re.search(r'\bwidth=["\']?(\d+)', tag)
        if w and int(w.group(1)) >= 600:
            u = _url_img(tag)
            if u:
                salida.append((u, _alt(tag)))
    return salida


def _alt(tag):
    m = re.search(r'\balt=["\']([^"\']*)', tag)
    return limpiar(html_unescape(m.group(1))) if m else ""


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


def imagenes_de(url_nota, kw=None):
    """Fotos de la nota: lista de (candidatas, epígrafe); cada grupo es una foto, de la versión más grande a la más chica.
    Primero las que el medio declara (og:image, ImageObject del JSON-LD) y después las <img> grandes del cuerpo."""
    try:
        html, final = bajar(url_nota)
    except Exception as e:
        print(f"  no pude abrir {url_nota[:80]}: {e}")
        return []
    return imagenes_de_html(html.decode("utf-8", "ignore"), final, kw)


def imagenes_de_html(h, final, kw=None):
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
    # Las <img> del cuerpo incluyen las de "otras noticias" (un playero de YPF en una nota de Megatone, 3/12/2026):
    # con kw (palabras del tema) solo entran si su epígrafe o su texto alternativo hablan del tema.
    urls += [(u, c) for u, c in _imagenes_cuerpo(h) if kw is None or banco_fotos.claves(c) & kw]
    grupos, ids = [], set()
    for u, cap in urls:
        # una foto con epígrafe que no habla del tema es de otra noticia (Elonce mete en sus datos las fotos de otras notas:
        # "la remontada de la Selección", "una moto ploteada de Boca" en una nota de YPF, 3/12/2026)
        if kw is not None and cap and len(banco_fotos.claves(html_unescape_todo(cap))) >= 3 \
                and not banco_fotos.claves(html_unescape_todo(cap)) & kw:
            continue
        # foto de banco de imágenes o "ilustrativa": el crédito suele estar en el epígrafe o al lado de la imagen
        clave_u = re.sub(r"[?#].*$", "", str(u or ""))
        pos = h.find(clave_u.rsplit("/", 1)[-1][:40]) if clave_u else -1
        cerca = (h[max(0, pos - 600):pos + 900] if pos >= 0 else "") + " " + str(cap or "")
        if STOCK.search(cerca) or STOCK.search(clave_u):
            continue
        if not u or not isinstance(u, str):
            continue
        u = urllib.parse.urljoin(final, html_unescape(u))
        clave = re.sub(r"[?#].*$", "", u)
        if clave in ids or re.search(r"logo|placeholder|default", clave, re.I):
            continue
        ids.add(clave)
        grupos.append((list(dict.fromkeys(mejores(u) + [u])), cap))
    return grupos


def html_unescape_todo(s):
    import html as _h
    return _h.unescape(str(s or ""))


def html_unescape(s):
    return s.replace("&amp;", "&")


def mejores(u):
    """Versiones en más resolución de la misma foto (sin los parámetros de achicado)."""
    p = urllib.parse.urlsplit(u)
    q = urllib.parse.parse_qsl(p.query)
    cands = []
    if "/resizer/" in p.path:  # Arc (Infobae, La Nación, Clarín...): el original sin parámetros
        cands.extend(banco_fotos.arc_originales(u))  # y el original de cloudfront.images.arcpublishing.com
        cands.append(urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", "")))
        sin_tam = [(k, v) for k, v in q if k not in ("width", "height", "smart", "quality", "w", "h")]
        cands.append(urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(sin_tam), "")))
    else:
        sin_tam = [(k, v) for k, v in q if k.lower() not in ("width", "height", "w", "h", "resize", "fit")]
        if len(sin_tam) != len(q):
            cands.append(urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(sin_tam), "")))
    return cands


def guardar_foto(cands, destino):
    """Baja la candidata más grande que sea una imagen de verdad (jpg, png o webp) y que pase el control de fotos
    (cabe en algún recuadro de las placas, sin forma de frame de video, sin compresión sospechosa).
    Devuelve (ancho, alto, ruta final) o None; el webp se guarda con su extensión."""
    mejor = None
    for u in cands[:8]:
        try:
            b, _ = bajar(u)
        except Exception:
            continue
        webp = es_webp(b[:16])
        if not (webp or b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n"):
            continue
        tmp = destino.with_suffix(".tmpw.webp" if webp else ".tmp.jpg")
        tmp.write_bytes(b)
        try:
            t = tam_imagen(tmp)
        except Exception:
            t = None
        motivo = problema_foto(tmp) if t else "ilegible"
        tmp.unlink(missing_ok=True)
        if t and not motivo and (not mejor or t[0] * t[1] > mejor[1][0] * mejor[1][1]):
            mejor = (b, t, webp)
    if not mejor:
        return None
    destino = destino.with_suffix(".webp") if mejor[2] else destino
    destino.write_bytes(mejor[0])
    return mejor[1][0], mejor[1][1], destino


def asignar_fotos(slides, banco):
    """Reparte las fotos del banco entre las placas según su tamaño, sin agrandar ninguna en su recuadro (escala <= ESCALA_MAX):
    primero las placas a sangre (cierre y portada, que piden las más grandes) y después los recuadros chicos, cada vez con la
    foto más chica que alcance. Prefiere las de las notas a las de archivo. Si la portada no puede ir a sangre, se pone
    "foto_alto" (la foto arriba y el título sobre el fondo). Si faltan fotos, una puede repetirse UNA vez con otro foco.
    La portada elige primero y prefiere una foto con cara y sin el funcionario en el atril; ninguna placa repite un plano
    ya usado mientras haya otro (clasificar_fotos.planos, estudio de Corta del 14/12/2026).
    Modifica slides[i]["foto"] y devuelve la lista `fotos` que va en data/fotos/<id>.json."""
    usadas, fotos, donde = {}, [], {}
    planos_usados = set()

    def servir(i, caja, foco):
        portada = slides[i]["layout"] == "portada"
        # Estudio de Corta (14/12/2026): la portada con una cara rinde 1,31 contra 0,82 sin cara, y el funcionario en el atril
        # hunde el carrusel. La portada prefiere una foto con cara y sin atril; todas las placas, un plano que no se haya usado.
        cands = [(b.get("plano") in planos_usados,
                  portada and b.get("atril", 0) >= clasificar_fotos.ATRIL, portada and not b.get("cara", True),
                  b.get("stock", 0) >= clasificar_fotos.SOSPECHA, b["es_archivo"], b["tam"][0] * b["tam"][1], k) for k, b in enumerate(banco)
                 if escala(b["tam"], caja) <= limite_de(slides[i]) and usadas.get(k, 0) == (0 if foco == FOCO_1 else 1)
                 and not any(abs(j - i) == 1 for j in donde.get(k, []))]  # nunca la misma foto en placas seguidas
        if not cands:
            return False
        k = min(cands)[-1]
        usadas[k] = usadas.get(k, 0) + 1
        donde.setdefault(k, []).append(i)
        if banco[k].get("plano") is not None:
            planos_usados.add(banco[k]["plano"])
        b = banco[k]
        dest = RAIZ / b["archivo"]
        fotos.append({"banco": k, "foco": foco, "tam": b["tam"]})
        slides[i]["foto"] = len(fotos) - 1
        return True

    orden = sorted(range(len(slides)), key=lambda i: {"portada": 0, "cierre": 1}.get(slides[i]["layout"], 2))  # la portada elige primero
    for pasada in (FOCO_1, FOCO_2):
        for i in orden:
            if slides[i].get("foto") is not None:
                continue
            sl = slides[i]
            if servir(i, caja_de(sl), pasada):
                continue
            if sl["layout"] in ("portada", "cierre") and not sl.get("cita"):  # sin foto a sangre: la foto arriba
                for alto in ((900, 820, 700) if sl["layout"] == "portada" else (820, 720, 640)):
                    sl["foto_alto"] = alto
                    if servir(i, caja_de(sl), pasada):
                        break
                else:
                    sl.pop("foto_alto", None)
            elif sl["layout"] == "texto":  # la placa de texto que no puede ir a sangre, con la foto en franja abajo
                sl["foto_franja"] = True
                if not servir(i, caja_de(sl), pasada):
                    sl.pop("foto_franja", None)
    return fotos


CARA_MIN = 0.004  # una cara de al menos 0,4% de la foto (en las portadas de Corta hasta una cara chica sube el rendimiento)


def cara_visible(ruta):
    """True si la foto tiene al menos una cara que se ve (YuNet, como el exportador); True si no hay OpenCV, para no castigar."""
    try:
        from exportar_illustrator import caras_imagen
        import cv2  # noqa: F401
    except Exception:
        return True
    return any((x1 - x0) * (y1 - y0) >= CARA_MIN for x0, y0, x1, y1 in caras_imagen(ruta))


def limpiar(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def normal(t):
    return re.sub(r"[^a-z0-9áéíóúñü]+", "", limpiar(t).replace("*", "").lower())


DISENOS = ("texto", "cronologia", "preguntas", "cifra", "titular", "cierre", "promesa", "chequeo", "cita", "servicio", "item")


def texto_placa(p):
    """Todo el texto de una placa, sea un string o una placa con diseño (dict)."""
    if isinstance(p, dict):
        partes = [p.get(c, "") for c in ("titulo", "rotulo", "texto", "cita", "cita_rotulo", "circulo", "veredicto", "paso",
                                          "nombre", "cargo")]
        for f in p.get("filas") or []:  # promesa
            partes += [f.get("que", ""), f.get("prometido", ""), f.get("real", "")]
        for it in p.get("items") or []:  # servicio
            partes += [it.get("rotulo", ""), it.get("texto", "")]
        for h in p.get("hitos") or []:
            partes += [h.get("fecha", ""), h.get("texto", ""), h.get("nombre", "")]
        for sec in p.get("secciones") or []:
            partes += [sec.get("titulo", ""), sec.get("rotulo", ""), sec.get("texto", "")]
        return " ".join(str(x) for x in partes if x)
    return str(p or "")


def slides_de(ic, n_fotos=0):
    """Las placas del arte a partir de la idea (5, o hasta 12 si es una lista numerada de "item"). Cada placa de `idea_carrusel.placas` puede ser un texto
    ("Título|texto con *negrita*") o una placa con diseño, un objeto con "layout" (cronologia, preguntas, cifra,
    titular, cierre con "cita": true...) y sus campos, como en data/fotos. Las fotos se reparten después."""
    portada = limpiar(ic.get("portada"))
    placas = [p for p in ic.get("placas") or [] if (isinstance(p, dict) and p.get("layout") in DISENOS) or limpiar(texto_placa(p))]
    placas = [p if isinstance(p, dict) else limpiar(p) for p in placas]
    # la primera placa suele repetir la portada
    if placas and isinstance(placas[0], str) and (normal(placas[0]).startswith(normal(portada)) or normal(portada).startswith(normal(placas[0].split("|")[0]))):
        placas = placas[1:]
    # notas internas de la curaduría que nunca pueden salir publicadas
    placas = [p for p in placas if not re.search(r"pendiente|a chequear|cuando se confirme|completar|\bTODO\b", texto_placa(p), re.I)]
    sl = [{"layout": "portada", "foto": None, "titulo": portada}]
    ultima = placas[-1] if placas else None
    cierre = None
    if isinstance(ultima, dict) and ultima.get("layout") in ("cierre", "servicio"):  # servicio: cierre con lo que el lector puede hacer
        cierre = dict(placas.pop(), foto=None)
    elif isinstance(ultima, str) and "?" in ultima:
        preg, _, resto = placas.pop().replace("*", "").partition("?")
        cierre = {"layout": "cierre", "foto": None, "titulo": limpiar(preg) + "?", "texto": limpiar(resto) or "Contanos en comentarios"}
    # Lista numerada: hasta 10 ítems, uno por placa (J, 14/12/2026; en Corta los carruseles de 11 a 20 placas de un ítem
    # por placa rinden 1,9 veces la mediana). El resto sigue con 3 placas interiores, la regla de la redacción.
    tope = MAX_ITEMS if ic.get("largo") or (placas and all(isinstance(p, dict) and p.get("layout") == "item" for p in placas)) else 3  # "largo": pedido de la redacción con más desarrollo
    for p in placas[:tope]:
        if isinstance(p, dict):
            sl.append(dict(p, foto=None))
            continue
        tit, _, tx = p.partition("|") if "|" in p else ("", "", p)
        sl.append({"layout": "texto", "foto": None, "titulo": limpiar(tit).replace("*", ""), "texto": limpiar(tx)})
    if cierre:
        sl.append(cierre)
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
            # y el de un pedido del sitio se rehace si el verificador sumó consultas de fotos ("wikimedia")
            mas_fotos = bool(ed.get("pedido")) and t.get("wikimedia") != viejo.get("wikimedia")
            if not (viejo.get("auto") and (viejo.get("frenado") or mas_fotos)):
                continue
        ic = t["idea_carrusel"]
        carpeta = RAIZ / "carruseles" / "fotos" / eid
        carpeta.mkdir(parents=True, exist_ok=True)
        # Banco de fotos: TODAS las utilizables (lado corto >= 1080, sin forma de frame de video) de todas las notas fuente.
        # De ahí salen las de las placas, y el verificador puede cambiar una eligiendo otra del banco.
        banco_dir = carpeta / "banco" / t["id"]
        shutil.rmtree(banco_dir, ignore_errors=True)
        banco_dir.mkdir(parents=True)
        banco, vistas, huellas = [], set(), set()

        def al_banco(cands, medio, fecha, nota_url, epigrafe="", archivo=False, extra=None, tope=MAX_BANCO):
            """Baja una foto candidata al banco si pasa el control. Devuelve True si entró. Una foto de una nota cuyo epígrafe
            dice que es de archivo o de un año anterior al de la nota también se marca "es_archivo", con su año."""
            if len(banco) >= tope or cands[-1] in vistas:
                return False
            vistas.update(cands)
            dest = banco_dir / f"{len(banco) + 1:02d}.jpg"
            hecho = guardar_foto(cands, dest)
            if not hecho:
                return False
            tam, dest = hecho[:2], hecho[2]
            # la misma foto bajada desde otra nota, aunque venga en otro tamaño, formato o recorte (huella_foto.py)
            if any(misma_escena(RAIZ / b["archivo"], dest) for b in banco):
                dest.unlink()
                return False
            e = {"archivo": str(dest.relative_to(RAIZ)), "medio": medio, "fecha": fecha, "nota_url": nota_url,
                 "tam": list(tam), "epigrafe": epigrafe[:300], "es_archivo": archivo}
            if not archivo:
                e["es_archivo"], anio_ep = banco_fotos.epigrafe_de_archivo(epigrafe, fecha)
                if e["es_archivo"] and anio_ep:
                    e["anio"] = anio_ep
            e.update(extra or {})
            banco.append(e)
            print(f"  {t['id']}: banco {tam[0]}x{tam[1]} de {medio}{' (archivo)' if archivo else ''}")
            return True

        # Fotos históricas que pide la edición ("wikimedia": lista de consultas): primero, para que no las deje afuera el tope
        pedidas = t.get("wikimedia")
        for consulta in pedidas or []:
            if consulta.startswith("File:"):  # un archivo puntual de Commons, ya elegido por su nombre exacto
                nombre = urllib.parse.quote(consulta[5:].strip().replace(" ", "_"))
                base, pag = f"https://commons.wikimedia.org/wiki/Special:FilePath/{nombre}", f"https://commons.wikimedia.org/wiki/File:{nombre}"
                ok = any(al_banco([u], "Wikimedia Commons", "", pag, consulta[5:].rsplit(".", 1)[0], archivo=True) for u in (base + "?width=1920", base))
                print(f"  Wikimedia, {consulta}: {'al banco' if ok else 'no se pudo bajar'}")
                continue
            try:
                hallazgos = banco_fotos.wikimedia_archivo(consulta, limite=50)  # coincidencia estricta de la frase
            except Exception as e:
                print(f"  Wikimedia no respondió para {consulta}: {e}")
                continue
            n = sum(al_banco([w["url"]], "Wikimedia Commons", w.get("fecha", "")[:10], w["pagina"], w["descripcion"], archivo=True,
                             extra={"licencia": w["licencia"], "autor": w["autor"], "busqueda": consulta, "anio": w.get("anio")}) for w in hallazgos[:4])
            print(f"  Wikimedia, {consulta}: {len(hallazgos)} encontradas, {n} al banco")

        # notas fuente, otras notas del mismo tema (medios serios y sitios oficiales de provincias) y fotos oficiales del Gobierno
        notas = [{"url": f.get("url", ""), "medio": f.get("medio", ""), "fecha": (f.get("fecha") or "")[:10]} for f in t.get("fuentes") or []]
        urls_vistas = {n["url"] for n in notas}
        extra_notas = banco_fotos.notas_del_tema(t) + banco_fotos.oficiales(t, bajar)
        notas += [dict(n, fecha=(n.get("fecha") or "")[:10]) for n in extra_notas if n["url"] not in urls_vistas]
        urls_vistas |= {n["url"] for n in notas}
        notas += [n for n in banco_fotos.notas_buscador(t, bajar, ya=urls_vistas) if n["url"] not in urls_vistas]
        kw_tema = banco_fotos.claves(t.get("titulo", "") + " " + t.get("resumen", ""))
        for fu in notas:
            u = fu["url"]
            if not u or "news.google.com" in u or len(banco) >= MAX_BANCO or SIN_FOTOS.search(u):
                continue
            nuevas = 0
            for cands, epigrafe in imagenes_de(u, kw_tema):
                if nuevas >= MAX_POR_NOTA:
                    break
                nuevas += al_banco(cands, fu["medio"], fu["fecha"], u, epigrafe,
                                   extra={"buscador": True, "titulo_nota": fu.get("titulo", "")} if fu.get("buscador") else None)
        # Wikimedia Commons con el nombre propio central del tema: retratos, edificios, lugares (de archivo, a criterio del verificador)
        for nombre in [n for n in banco_fotos.nombres_propios(t) if banco_fotos.es_persona(n) and pedidas is None]:
            try:
                hallazgos = banco_fotos.wikimedia_archivo(nombre)  # coincidencia estricta del nombre
            except Exception as e:
                print(f"  Wikimedia no respondió para {nombre}: {e}")
                continue
            for w in hallazgos[:MAX_POR_NOMBRE_WIKI]:
                al_banco([w["url"]], "Wikimedia Commons", "", w["pagina"], w["descripcion"], archivo=True,
                         extra={"licencia": w["licencia"], "autor": w["autor"], "busqueda": nombre})
        # Fotos de archivo del caso (si el tema es de un caso de data/casos o habla de hechos de hace años): notas viejas del
        # mismo caso y Wikimedia con coincidencia estricta del nombre. Entran por encima del tope del banco.
        casos = banco_fotos.casos_del_tema(t)
        if casos:
            print(f"  {t['id']}: caso(s) {', '.join(c['id'] for c in casos)}; busco fotos de archivo")
        if casos or (pedidas is None and banco_fotos.anios_de_historia(t)):
            for fu in banco_fotos.notas_de_archivo(t, casos):
                nuevas = 0
                for cands, epigrafe in imagenes_de(fu["url"]):
                    if nuevas >= MAX_POR_NOTA_ARCHIVO:
                        break
                    nuevas += al_banco(cands, fu.get("medio", ""), (fu.get("fecha") or "")[:10], fu["url"], fu.get("epigrafe") or epigrafe,
                                       archivo=True, extra={"anio": fu.get("anio"), "caso": fu.get("caso", "")}, tope=MAX_BANCO + MAX_ARCHIVO)
            for consulta, anio in [c for c in banco_fotos.consultas_wikimedia_archivo(t, casos) if banco_fotos.es_persona(c[0])]:
                try:
                    hallazgos = banco_fotos.wikimedia_archivo(consulta)
                except Exception as e:
                    print(f"  Wikimedia no respondió para {consulta}: {e}")
                    continue
                for w in hallazgos[:MAX_POR_NOMBRE_WIKI]:
                    al_banco([w["url"]], "Wikimedia Commons", w.get("fecha", "")[:10], w["pagina"], w["descripcion"], archivo=True,
                             extra={"licencia": w["licencia"], "autor": w["autor"], "busqueda": consulta, "anio": w.get("anio"),
                                    "caso": casos[0]["id"] if casos else ""}, tope=MAX_BANCO + MAX_ARCHIVO)
        # Fotos de banco de imágenes sin crédito (clasificar_fotos.py): las casi seguras afuera, las dudosas al final y marcadas
        limpio = []
        for b in banco:
            sc = clasificar_fotos.puntaje_stock(RAIZ / b["archivo"])
            if sc is not None:
                b["stock"] = sc
            if sc is not None and sc >= clasificar_fotos.DESCARTE:
                print(f"  {t['id']}: descarto {Path(b['archivo']).name} de {b['medio']} (foto de banco de imágenes, {sc})")
                (RAIZ / b["archivo"]).unlink(missing_ok=True)
                continue
            limpio.append(b)
        banco[:] = limpio
        # la misma escena en cadena (A como B y B como C) se cuela en la comparación de a pares: una por escena
        from huella_foto import escenas
        vistas_esc, unico = set(), []
        for b, e in zip(banco, escenas([RAIZ / b["archivo"] for b in banco])):
            if e not in vistas_esc:
                vistas_esc.add(e)
                unico.append(b)
        banco[:] = unico
        # Cara, atril y plano de cada foto del banco, para elegir la portada y no repetir el mismo plano (sin CLIP, solo la cara)
        rutas_banco = [RAIZ / b["archivo"] for b in banco]
        planos = clasificar_fotos.planos(rutas_banco)
        for k, b in enumerate(banco):
            atr = clasificar_fotos.puntaje_atril(rutas_banco[k]) if planos is not None else None
            if atr is not None:
                b["atril"] = atr
            if planos is not None:
                b["plano"] = planos[k]
            b["cara"] = cara_visible(rutas_banco[k])
        # Reparto por tamaño: las más grandes a las placas a sangre, las medianas a los recuadros; sin agrandar ninguna
        slides = slides_de(ic)
        usadas = asignar_fotos(slides, banco)
        fotos = []
        for u in usadas:
            b = banco[u["banco"]]
            dest = carpeta / f"{t['id']}-{len(fotos) + 1}{Path(b['archivo']).suffix}"
            shutil.copy(RAIZ / b["archivo"], dest)
            que = f"Foto de la nota ({b['tam'][0]}x{b['tam'][1]} px; automática, revisar que sea del hecho)"
            if b["es_archivo"]:
                anio = f" de {b['anio']}" if b.get("anio") else ""
                lic = f", {b['licencia']}" if b.get("licencia") else ""
                que = f"Foto de archivo{anio} ({b['medio']}{lic}; {b['tam'][0]}x{b['tam'][1]} px). No va donde se pueda confundir con el hecho nuevo (una votación vieja junto a una votación de hoy); las placas nunca aclaran las fotos en el texto"
            if b["epigrafe"]:
                que = f"{b['epigrafe'][:160]}. " + que
            if len(fotos) == slides[0].get("foto"):  # la de la portada
                if b.get("atril", 0) >= clasificar_fotos.ATRIL:
                    que = "PORTADA CON EL FUNCIONARIO EN EL ATRIL: cambiarla por una foto con la cara de la persona afectada o de quien protagoniza el hecho, si hay. " + que
                elif not b.get("cara", True):
                    que = "PORTADA SIN CARA: cambiarla por una foto con una cara reconocible del hecho, si hay. " + que
            if b.get("stock", 0) >= clasificar_fotos.SOSPECHA:
                que = f"POSIBLE FOTO DE BANCO DE IMÁGENES ({b['stock']}): revisar que sea del hecho y cambiarla si no lo es. " + que
            fotos.append({"archivo": str(dest.relative_to(RAIZ)), "medio": b["medio"], "fecha": b["fecha"], "que_muestra": que,
                          "nota_url": b["nota_url"], "foco": u["foco"], "color": True, "tam": b["tam"],
                          **({"es_archivo": True, "anio": b.get("anio")} if b["es_archivo"] else {})})
        for sobra in list(carpeta.glob(f"{t['id']}-*.jpg")) + list(carpeta.glob(f"{t['id']}-*.webp")):  # restos de una corrida anterior (solo de este tema)
            if re.fullmatch(re.escape(t["id"]) + r"-\d+\.(jpg|webp)", sobra.name) and str(sobra.relative_to(RAIZ)) not in {f["archivo"] for f in fotos}:
                sobra.unlink()
        texto_tema = " ".join([t.get("titulo", ""), t.get("resumen", "")])
        nuevo = {"estilo": "vertigo", "auto": True, "etiqueta": ic.get("etiqueta") or t.get("seccion", ""),
                 "fotos": fotos, "banco": banco, "slides": slides}
        if pedidas is not None:
            nuevo["wikimedia"] = pedidas
        if ic.get("luto") is True or (ic.get("luto") is None and CRIMEN.search(t.get("titulo", ""))
                                       and not NO_LUTO.search(texto_tema)):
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
