#!/usr/bin/env python3
"""Arma el paquete para Illustrator de un carrusel editorial (estilo zócalo de Soda).

Uso: python3 scripts/exportar_illustrator.py <edicion.json> <tema_id> <carpeta_salida> [--originales DIR]

Deja en <carpeta_salida>:
  EJECUTAR ESTE SCRIPT - Carrusel Soda.jsx   (arma el .ai editable, con capas)
  imagenes/      fotos originales en su resolución completa (las usa el script)
  logos/         logos vectoriales del manual de marca
  referencia/    las placas PNG que hizo el motor (capa oculta en el .ai)
  FOTOS.txt      de dónde sale cada foto
  LEEME.txt
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import placas_soda as S  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
W, H = 1080, 1350


def partes(t):
    t = S.sin_punto(t)
    return [[p, bool(i % 2)] for i, p in enumerate(str(t).split("*")) if p]


def txt(x, y, w, h, t, tam, color, hl, v="start", negra=False, mayus=False, inter=1.22, alin="left", **extra):
    e = dict(tipo="texto", x=x, y=y, w=w, h=h, partes=partes(t), tam=tam, color=color, color_resaltado=hl,
             v=v, negra=negra, mayus=mayus, interlineado=inter, alin=alin)
    e.update(extra)
    return e


def foto(f, x, y, w, h):
    e = dict(tipo="foto", archivo=Path(f["archivo"]).name, x=x, y=y, w=w, h=h, foco=f.get("foco", [0.5, 0.5]),
             bn=not f.get("color", True))
    if f.get("recorte"):
        iw, ih = S.P.tam_imagen(RAIZ / f["archivo"])
        e.update(recorte=f["recorte"], orig=[iw, ih])
    return e


def fotos_area(fs, x, y, w, h, filete, entra=False):
    # entra: la primera foto arranca S.PUENTE px antes y cruza a la mesa anterior (las mesas van pegadas)
    e = S.PUENTE if entra else 0
    if len(fs) >= 2:
        m = w // 2
        return [foto(fs[0], x - e, y, m - 4 + e, h), foto(fs[1], x + m + 4, y, w - m - 4, h),
                dict(tipo="rect", x=x + m - 4, y=y, w=8, h=h, color=filete, nombre="filete")]
    return [foto(fs[0], x - e, y, w + e, h)] if fs else []


def elementos(s, pal, fotos, seccion, entra=False):
    L = s.get("layout", "texto")
    ids = s["foto"] if isinstance(s.get("foto"), list) else [s.get("foto")]
    fs = [fotos[k] for k in ids if isinstance(k, int) and k < len(fotos)]
    tit, tx, nota = s.get("titulo", ""), s.get("texto", ""), s.get("nota", "")
    out = []
    zoc = dict(negra=True, mayus=True, inter=1.12)
    if L == "portada":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["fondo"]))
        out += fotos_area(fs, 0, 0, W, 900, pal["fondo"], entra)
        p = [x.strip() for x in tit.split("|")]
        out.append(txt(56, 990, 900, 200, p[-1], 88, pal["fondo"], pal["acento"], barra=pal["claro"],
                       bajada=p[0] if len(p) > 1 else seccion, **zoc))
        if tx:
            out.append(txt(56, 1206, 640, 100, tx, 30, "#FFFFFF", pal["marca"], v="center"))
        out.append(dict(tipo="logo", archivo=Path(S.logo(pal["fondo"])).name, x=W - 56 - 260, y=H - 52 - 92, h=92))
    elif L == "foto_arriba":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["fondo"]))
        out += fotos_area(fs, 0, 0, W, 700, pal["fondo"], entra)
        out.append(txt(56, 560, 900, 270, tit, 76, pal["fondo"], pal["acento"], v="end", barra=pal["claro"], bajada=seccion, **zoc))
        out.append(txt(56, 870, 900, 410, tx, 46, "#FFFFFF", pal["marca"], v="center"))
    elif L == "texto":
        dy = 150 if len(fs) >= 2 else 0
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["fondo"]))
        out += fotos_area(fs, 0, 0, W, 540 + dy, pal["fondo"], entra)
        out.append(txt(56, 420 + dy, 900, 240, tit, 100 if dy else 110, pal["fondo"], pal["acento"], v="end",
                       barra=pal["claro"], bajada=seccion, **zoc))
        out.append(txt(56, 690 + dy, 900, 230 - dy // 2, tx, 44 if dy else 46, "#FFFFFF", pal["marca"], v="center"))
        if nota:
            out.append(txt(84, 990 + dy // 2, 912, 240, nota, 40, "#0D0D0D", pal["fondo"], caja_fondo="#FFFFFF"))
    elif L == "foto_abajo":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["claro"]))
        out.append(txt(56, 120, 900, 270, tit, 92, "#FFFFFF", pal["marca"], v="end", barra=pal["fondo"], bajada=seccion, **zoc))
        out.append(txt(56, 410, 900, 300, tx, 46, "#0D0D0D", pal["fondo"], v="center"))
        out += fotos_area(fs, 0, 740, W, H - 740, pal["claro"], entra)
        if nota:
            out.append(txt(84, H - 64 - 150, 650, 130, nota, 38, "#0D0D0D", pal["fondo"], caja_fondo="#FFFFFF"))
    elif L == "titular":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["fondo"]))
        out += fotos_area(fs, 0, 0, W, 880, pal["fondo"], entra)
        out.append(txt(56, 990, 900, 300, tit, 104, pal["fondo"], pal["acento"], barra=pal["claro"], bajada=seccion, **zoc))
    elif L == "cronologia":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["fondo"]))
        out.append(txt(56, 120, 900, 110, tit, 72, pal["fondo"], pal["acento"], v="end", barra=pal["claro"], bajada=seccion, **zoc))
        hitos = s.get("hitos", [])
        y0, alto = 270, (1290 - 270) // max(len(hitos), 1)
        for hi in hitos:
            con_ficha = hi.get("ficha") is not None and hi["ficha"] < len(fotos)
            ancho = 640 if con_ficha else 900
            out.append(txt(70, y0 + 8, 500, 40, hi.get("fecha", ""), 29, pal["marca_tx"], pal["marca_tx"],
                           barra=pal["marca"], negra=True))
            out.append(txt(56, y0 + 70, ancho, alto - 100, hi.get("texto", ""), 36, "#FFFFFF", pal["marca"], v="start"))
            if con_ficha:
                fy = y0 + (alto - 24 - 300) // 2
                out.append(dict(tipo="rect", x=744 + 8, y=fy + 8, w=280, h=300, color="#0D0D0D", nombre="sombra ficha"))
                out.append(dict(tipo="rect", x=744, y=fy, w=280, h=300, color="#FFFFFF", nombre="ficha"))
                out.append(foto(fotos[hi["ficha"]], 744, fy, 280, 250))
                out.append(txt(756, fy + 254, 260, 42, hi.get("nombre", ""), 30, "#0D0D0D", "#0D0D0D", negra=True, mayus=True))
            y0 += alto
    elif L == "cierre":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=pal["suave"]))
        out += fotos_area(fs, 0, 0, W, 560, pal["suave"], entra)
        out.append(txt(56, 600, 900, 300, tit, 110, "#FFFFFF", pal["marca"], barra=pal["fondo"], **zoc))
        if tx:
            out.append(txt(56, 900, 900, 160, tx, 50, pal["fondo"], pal["fondo"]))
        out.append(dict(tipo="rect", x=0, y=1080, w=W, h=H - 1080, color=pal["fondo"]))
        out.append(dict(tipo="logo", archivo=Path(S.logo(pal["fondo"])).name, x=0, y=H - 70 - 120, h=120, centrado=True))
    return out


# ---------------------------------------------------------------------------
# Estilo "vertigo": la estructura de los posteos de Vértigo con el manual de marca de Soda
# (pedido de J, 2/12/2026). Celeste Soda 0A7DC8, celeste pálido BCE3F9, hueso F3F0EA,
# Right Grotesk, logo siempre blanco o negro. Portadas sin punto final.
V = dict(hueso="#F3F0EA", celeste="#0A7DC8", palido="#BCE3F9", tinta="#0D0D0D", blanco="#FFFFFF", negro="#0B0B0B", azul="#144488",
         poder="#0C2B66")  # azul profundo del diseño "poder" (todo lo que no es luto)
FRANJA = 620  # alto de la foto en franja de las placas de texto (la mide también control_arte.py)
CAJA_FICHA = (340, 300)  # fichas de la cronología (las mide también control_arte.py)
TRAMA = 22  # opacidad de la trama de semitono sobre las fotos
LOGO_BLANCO, LOGO_NEGRO = "logo-sobre-negro.svg", "logo-sobre-blanco.svg"


def flechas_svg(color):
    m2 = (RAIZ / "plantillas" / "p01-mesa2.svg").read_text(encoding="utf-8")
    import re
    ps = [x for x in re.findall(r'<path transform="[^"]*" d="[^"]*"', m2) if "class=" not in x][1:]
    cuerpo = "".join(f'{x} fill="{color}"/>' for x in ps)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="884 1186 134 112">{cuerpo}</svg>'


def es_luto(arte):
    """El diseño a sangre en blanco y negro (velo negro, polvo, trama) es SOLO para asesinatos y luto (J, 2/12/2026).
    Todo lo demás va con el diseño "poder": fotos en color y azul profundo."""
    return arte.get("fondo") == "negro"


# --- Caras: el texto nunca va encima de una cara (J, 2/12/2026: "jamás lo hubiera puesto un humano ahí") ----------
_CARAS = {}


def caras_imagen(ruta):
    """Caras de la foto (OpenCV, gratis), en proporciones 0-1 de la imagen. [] si no hay OpenCV."""
    ruta = str(ruta)
    if ruta in _CARAS:
        return _CARAS[ruta]
    cajas = []
    try:
        import cv2
        img = cv2.imread(ruta)
        if img is not None:
            ih, iw = img.shape[:2]
            modelo = RAIZ / "plantillas" / "modelos" / "face_detection_yunet_2023mar.onnx"
            if modelo.exists() and hasattr(cv2, "FaceDetectorYN"):
                # YuNet (OpenCV Zoo, gratis): ve caras de frente, de perfil, chicas y en sombra
                k = min(1.0, 1600 / max(iw, ih))
                chica = cv2.resize(img, (int(iw * k), int(ih * k))) if k < 1 else img
                det = cv2.FaceDetectorYN.create(str(modelo), "", (chica.shape[1], chica.shape[0]), 0.6, 0.3, 5000)
                _, caras = det.detect(chica)
                for c in (caras if caras is not None else []):
                    x, y, w, h = c[:4] / k
                    cajas.append((x / iw, y / ih, (x + w) / iw, (y + h) / ih))
            else:
                gris = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
                minimo = max(24, int(min(iw, ih) * 0.04))
                for nombre in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml"):
                    cc = cv2.CascadeClassifier(cv2.data.haarcascades + nombre)
                    for (x, y, w, h) in cc.detectMultiScale(gris, scaleFactor=1.1, minNeighbors=6, minSize=(minimo, minimo)):
                        cajas.append((x / iw, y / ih, (x + w) / iw, (y + h) / ih))
    except ImportError:
        print("Sin OpenCV: no se pueden ubicar las caras")
    _CARAS[ruta] = cajas
    return cajas


def caras_en_placa(fd, x, y, w, h, foco=None):
    """Cajas de las caras (con margen) en coordenadas de la placa, para la foto fd puesta a sangre en (x, y, w, h)."""
    ruta = RAIZ / fd["archivo"]
    cajas = caras_imagen(ruta)
    if not cajas:
        return []
    iw, ih = S.P.tam_imagen(ruta)
    if fd.get("recorte"):
        x0, y0, x1, y1 = fd["recorte"]
        k = max(w / (x1 - x0), h / (y1 - y0))
        ox = x - x0 * k + (w - (x1 - x0) * k) / 2
        oy = y - y0 * k + (h - (y1 - y0) * k) / 2
    else:
        fx, fy = foco or fd.get("foco", [0.5, 0.5])
        k = max(w / iw, h / ih)
        dw, dh = iw * k, ih * k
        ox = x + (0 if fx < 0.34 else (w - dw if fx > 0.66 else (w - dw) / 2))
        oy = y + (0 if fy < 0.34 else (h - dh if fy > 0.66 else (h - dh) / 2))
    out = []
    for (a, b, c, d) in cajas:
        cx0, cy0, cx1, cy1 = ox + a * iw * k, oy + b * ih * k, ox + c * iw * k, oy + d * ih * k
        mx, my = (cx1 - cx0) * 0.25, (cy1 - cy0) * 0.35  # margen: frente, pelo y mentón
        cx0, cy0, cx1, cy1 = max(x, cx0 - mx), max(y, cy0 - my), min(x + w, cx1 + mx), min(y + h, cy1 + my)
        if cx1 > cx0 and cy1 > cy0:
            out.append((cx0, cy0, cx1, cy1))
    return out


def libre(cajas, y0, y1, x0=60, x1=W - 60):
    return not any(c[1] < y1 and c[3] > y0 and c[0] < x1 and c[2] > x0 for c in cajas)


def ubicar(fd, zonas, x=0, y=0, w=W, h=H):
    """Elige el encuadre (foco) y la zona del texto para que no tape ninguna cara. zonas: [(nombre, y0, y1), ...]
    en orden de preferencia. Devuelve (foco, nombre) o (None, None) si no hay forma."""
    if not fd:
        return None, zonas[0][0]
    fx, fy = fd.get("foco", [0.5, 0.5])
    for foco in ([fx, fy], [fx, 0.0], [fx, 1.0]):
        cajas = caras_en_placa(fd, x, y, w, h, foco)
        for nombre, y0, y1 in zonas:
            if libre(cajas, y0, y1):
                return foco, nombre
    return None, None


def foto_v(fd, x, y, w, h, luto, s, foco=None):
    f = foto(fd, x, y, w, h)
    if foco:
        f["foco"] = foco
    f["bn"] = luto and not s.get("color")  # en "poder" las fotos van en color
    return f


def degrade_azul(hacia, desde, opacidad=92, lleno=100):
    """Degradé del azul de poder: opaco del lado del texto ("abajo" o "arriba") y transparente hacia la foto.
    desde y lleno van en % medidos desde el lado transparente: hasta "desde" no hay azul y desde "lleno" es pleno."""
    return dict(tipo="degrade", color=V["poder"], hacia=hacia, desde=desde, lleno=lleno, opacidad=opacidad)


def texturas(x, y, w, h, portada=False):
    """Las texturas del carrusel de Micaela tal como se publicó (sacadas del .ai de la redacción, 2/12/2026):
    polvo y rayones de película en Oscurecer y, encima, la trama en Superponer (tela en la portada, semitono
    diagonal fino en las demás)."""
    if portada:
        return [dict(tipo="textura", archivo="polvo.jpg", x=x, y=y, w=w, h=h, modo="darken", opacidad=45),
                dict(tipo="textura", archivo="tela.jpg", x=x, y=y, w=w, h=h, modo="overlay", opacidad=51)]
    return [dict(tipo="textura", archivo="polvo.jpg", x=x, y=y, w=w, h=h, modo="darken", opacidad=100),
            dict(tipo="textura", archivo="semitono.jpg", x=x, y=y, w=w, h=h, modo="overlay", opacidad=21)]


def fondo_foto(out, fs, arte, s, opacidad=None, degrade=False, foco=None):
    """Luto: foto a sangre en blanco y negro, con trama de semitono y velo oscuro (como se publicó Micaela, 2/12/2026).
    Poder (todo lo demás): foto en color con velo azul profundo, sin texturas."""
    crimen = es_luto(arte)
    if not crimen:
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["poder"]))
        if fs:
            out.append(foto_v(fs[0], 0, 0, W, H, False, s, foco))
        if degrade:
            out.append(degrade_azul("abajo", 30, 90))
        else:
            out.append(dict(tipo="velo", color=V["poder"], opacidad=opacidad or 55))
        return
    out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"]))
    if fs:
        out.append(foto_v(fs[0], 0, 0, W, H, True, s, foco))
    if degrade:
        out.append(dict(tipo="degrade", desde=30, opacidad=88))
    else:  # en el .ai la foto va al 46 % sobre negro: es un velo negro del 54 %
        out.append(dict(tipo="velo", color="#000000", opacidad=opacidad or (60 if crimen else 54)))
    if fs:
        out.extend(texturas(0, 0, W, H))


def fondo_sin_caras(out, fs, arte, s, y_fin, opacidad=70):
    """Para las placas con mucho texto (promesa, chequeo): la foto a sangre con un encuadre que deje libres las caras
    entre y=80 y y_fin; si no hay forma, la foto va en franja debajo del texto (el texto nunca va sobre una cara)."""
    if not fs:
        return fondo_foto(out, fs, arte, s, opacidad=opacidad)
    foco, zona = ubicar(fs[0], [("texto", 80, y_fin + 20)])
    if zona and not s.get("foto_franja"):  # "foto_franja": la foto debajo del texto aunque no haya caras (un cartel que tiene que leerse)
        return fondo_foto(out, fs, arte, s, opacidad=opacidad, foco=foco)
    luto = es_luto(arte)
    yf = min(int(y_fin) + 50, H - 300)
    out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"] if luto else V["poder"]))
    out.append(foto_v(fs[0], 0, yf, W, H - yf, luto, s, [fs[0].get("foco", [0.5, 0.5])[0], 0.0]))  # encuadre desde arriba: que se vea la cabeza
    if luto:
        out.extend(texturas(0, yf, W, H - yf))
    out.append(dict(tipo="degrade", color=V["negro"] if luto else V["poder"], hacia="arriba", desde=0, opacidad=100, x=0, y=yf, w=W, h=90))
    out.append(degrade_azul("abajo", 80, 75) if not luto else dict(tipo="degrade", desde=80, opacidad=75))


def rotulo(x, y, texto, tam, color, fondo, sombra, negra=False, w=None, alin="left", nombre="rótulo"):
    """Rótulo rectangular con sombra desplazada (volantas, fechas de cronología, títulos en caja).
    Los renglones se separan con |. Si no se da w, el ancho sigue al texto."""
    return dict(tipo="rotulo", x=x, y=y, texto=str(texto).replace("*", ""), tam=tam, color=color, fondo=fondo,
                sombra=sombra, negra=negra, w=w, alin=alin, nombre=nombre)


def alto_rotulo(texto, tam):
    return int((str(texto).count("|") + 1) * tam * 1.12 + tam * 0.7)


def renglones(t, tam, ancho, negra=True):
    """Renglones estimados de un texto en un ancho (para apilar bloques)."""
    por = max(1, int(ancho / (tam * (0.47 if negra else 0.5))))
    return sum(max(1, -(-len(par.replace("*", "")) // por)) for par in str(t).replace("\r", "|").replace("\n", "|").split("|"))  # cada salto de línea es un renglón más


_NEGRA = {}


def ancho_negra(t, tam):
    """Ancho en px de un texto en mayúsculas con la fuente negra de los títulos (la real en GitHub); si no está, una estimación."""
    if tam not in _NEGRA:
        _NEGRA[tam] = None
        try:
            from PIL import ImageFont
            f = S.P.FUENTES_DIR / "RightGrotesk-CompactBlack.otf"
            if f.exists():
                _NEGRA[tam] = ImageFont.truetype(str(f), tam)
        except (ImportError, OSError):
            pass
    t = str(t).replace("*", "").upper()
    return _NEGRA[tam].getlength(t) if _NEGRA[tam] else len(t) * tam * 0.47


def renglones_por_palabra(t, tam, ancho):
    """Renglones de un texto en la fuente negra, cortando entre palabras. Si una palabra sola no entra, devuelve 99."""
    n, linea = 1, ""
    for palabra in str(t).replace("*", "").split():
        if ancho_negra(palabra, tam) > ancho * 0.985:
            return 99
        junta = (linea + " " + palabra).strip()
        if linea and ancho_negra(junta, tam) > ancho * 0.985:
            n, linea = n + 1, palabra
        else:
            linea = junta
    return n


# --- Punteos (pedido de J, 27/12/2026): cada oración del texto va en su propio punteo, sin puntos y seguido -----------
SANGRIA, AIRE_PUNTEO = 42, 20  # px entre el margen y el texto del punteo, y entre un punteo y el siguiente
ABREVIATURAS = ("art.", "arts.", "dr.", "dra.", "sr.", "sra.", "gral.", "ing.", "lic.", "prof.", "nro.", "núm.", "av.", "vs.", "ee.", "aprox.", "pág.", "inc.")
_LETRAS = {}


def oraciones(t):
    """Parte el texto en oraciones y conserva los *resaltados*. No corta dentro de comillas o paréntesis ni en
    abreviaturas, iniciales o números (8.70)."""
    t = " ".join(str(t or "").split())
    out, act, negrita, dentro = [], "", False, 0
    for i, c in enumerate(t):
        if c == "*":
            negrita = not negrita
        elif c in "“«(":
            dentro += 1
        elif c in "”»)":
            dentro = max(0, dentro - 1)
        elif c == " " and not dentro:
            previo = act.replace("*", "")
            resto = t[i + 1:].lstrip("*“«(¿¡\"")
            ult = previo.split(" ")[-1].lower().lstrip("(“«")
            inicial = len(ult) == 2 and ult[0].isalpha() and ult[1] == "."
            if (previo.rstrip("”»)\"")[-1:] in (".", "!", "?") and resto[:1] and (resto[0].isupper() or resto[0].isdigit())
                    and ult not in ABREVIATURAS and not inicial):
                out.append(act + ("*" if negrita else ""))
                act = "*" if negrita else ""
                continue
        act += c
    out.append(act)
    return [o for o in (S.sin_punto(x) for x in out) if o.replace("*", "").strip()]


def ancho_texto(palabra, tam, negrita):
    """Ancho en px con la Right Grotesk real si está (en GitHub); si no, una estimación."""
    clave = (tam, negrita)
    if clave not in _LETRAS:
        _LETRAS[clave] = None
        try:
            from PIL import ImageFont
            for n in (("Bold", "CompactBlack") if negrita else ("Medium",)):
                f = S.P.FUENTES_DIR / f"RightGrotesk-{n}.otf"
                if f.exists():
                    _LETRAS[clave] = ImageFont.truetype(str(f), tam)
                    break
        except (ImportError, OSError):
            pass
    letra = _LETRAS[clave]
    return letra.getlength(palabra) if letra else len(palabra) * tam * 0.47


def renglones_medidos(t, tam, ancho):
    n, x, negrita = 1, 0, False
    for palabra in str(t).split(" "):
        w = 0
        for k, trozo in enumerate(palabra.split("*")):
            negrita = negrita != bool(k)
            w += ancho_texto(trozo, tam, negrita)
        esp = ancho_texto(" ", tam, negrita)
        if x and x + esp + w > ancho * 0.985:  # un margen chico, para no quedarse corto
            n, x = n + 1, w
        else:
            x += (esp if x else 0) + w
    return n


def punteado(x, y, w, t, tam, inter=1.3):
    """Texto en punteos: un cuadrado celeste pálido por oración. Con una sola oración va corrido, sin punteo.
    Devuelve (elementos, alto)."""
    ors = oraciones(t)
    if len(ors) < 2:
        alto = int(tam * inter * renglones(t, tam, w, negra=False)) + 20
        return ([txt(x, y, w, alto, t, tam, V["blanco"], V["blanco"], inter=inter, resaltado_negrita=True)] if ors else []), alto
    els, y0, lado = [], y, round(tam * 0.36)
    for o in ors:
        h = int(tam * inter * renglones_medidos(o, tam, w - SANGRIA))
        els.append(dict(tipo="rect", capa="TEXTOS", x=x, y=round(y + tam * inter / 2 - lado / 2), w=lado, h=lado, color=V["palido"], nombre="punteo"))
        # la caja lleva un renglón de más: no se ve, y evita que se achique o se corte la letra
        els.append(txt(x + SANGRIA, y, w - SANGRIA, h + int(tam * inter), o, tam, V["blanco"], V["blanco"], inter=inter, resaltado_negrita=True))
        y += h + AIRE_PUNTEO
    return els, y - AIRE_PUNTEO - y0 + 20


def elementos_v(s, fotos, arte):
    """Diseño de Soda desde el 2/12/2026, aprendido del carrusel de Micaela García tal como lo publicó la redacción:
    todas las placas con la foto a sangre en blanco y negro, trama de semitono y velo oscuro; el texto encima;
    rótulos rectangulares con sombra celeste desplazada; línea de tiempo que sigue de una placa a la otra;
    fichas grandes con el apellido en un cartel; citas en mayúsculas con la parte clave en celeste pálido."""
    L = s.get("layout", "texto")
    ids = s["foto"] if isinstance(s.get("foto"), list) else [s.get("foto")]
    fs = [fotos[k] for k in ids if isinstance(k, int) and k < len(fotos)]
    out = []
    luto = es_luto(arte)
    if L == "portada":
        alto_foto = s.get("foto_alto")  # foto arriba y el título sobre un fondo liso, para que no tape la cara
        foco = None
        alto_tit = (85 if arte.get("etiqueta") else 0) + 131 * 0.95 * max(2, renglones(s.get("titulo", ""), 131, 820)) + 60
        if alto_foto:  # que el título entre entero debajo de la foto (Ficha Limpia, 3/12/2026: "LIMPIA" quedó cortado)
            alto_foto = int(min(alto_foto, H - alto_tit - 120))
        if fs and not alto_foto:
            foco, _ = ubicar(fs[0], [("abajo", H - 60 - alto_tit - 40, H)])
            if foco is None:  # ningún encuadre deja libre el título: la foto arriba y el título abajo, sobre el fondo
                alto_foto = int(H - alto_tit - 120)
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"] if luto else V["poder"]))
        if fs:
            out.append(foto_v(fs[0], 0, 0, W, alto_foto or H, luto, s, foco))
            if luto:
                out.extend(texturas(0, 0, W, alto_foto or H, portada=True))
        if not alto_foto:
            out.append(dict(tipo="degrade", desde=35, opacidad=86) if luto else degrade_azul("abajo", 40, 94))
        out.append(dict(tipo="logo", archivo=LOGO_NEGRO if s.get("logo") == "negro" else LOGO_BLANCO, x=80, y=95, h=62))
        y_et = (alto_foto + 60) if alto_foto else 840
        if arte.get("etiqueta"):
            out.append(rotulo(71, y_et, arte["etiqueta"], 25, V["blanco"], V["celeste"], V["palido"]))
            y_et += 85
        titulo = "\r".join(x.strip() for x in S.sin_punto(s.get("titulo", "")).split("|"))
        out.append(txt(67, y_et, 820, H - y_et - 40, titulo, 131, V["blanco"], V["palido"], negra=True, mayus=True, inter=0.95))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "texto":
        lineas = [x.strip() for x in str(s.get("titulo", "")).split("|") if x.strip()]
        n_tit = sum(renglones(x, 96, 900) for x in lineas)
        alto = (96 * n_tit + 45 if lineas else 0) + (alto_rotulo(s["rotulo"], 36) + 45 if s.get("rotulo") else 0) \
            + punteado(85, 0, 910, s.get("texto", ""), 40)[1] + 10
        franja = bool(s.get("foto_franja") and fs)
        foco, zona = None, "arriba"
        if fs and not franja:
            foco, zona = ubicar(fs[0], [("arriba", 80, 110 + alto + 20), ("abajo", 1170 - alto - 20, 1190)])
            if zona is None:  # el texto taparía una cara en cualquier lado: la foto va en franja abajo
                franja, zona = True, "arriba"
        alto_franja = FRANJA
        if franja:  # la foto va abajo, a todo el ancho, desde donde termina el texto (sin hueco), y el texto sobre el fondo liso
            alto_franja = max(FRANJA, min(H - 300, H - (110 + alto + 30)))
            yf = H - alto_franja
            out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"] if luto else V["poder"]))
            out.append(foto_v(fs[0], 0, yf, W, alto_franja, luto, s))
            if luto:
                out.append(dict(tipo="velo", color="#000000", opacidad=25, x=0, y=yf, w=W, h=alto_franja))
                out.extend(texturas(0, yf, W, alto_franja))
            else:  # la foto se funde con el azul en su borde de arriba
                out.append(dict(tipo="degrade", color=V["poder"], hacia="arriba", desde=0, opacidad=100, x=0, y=yf, w=W, h=140))
        elif luto:
            fondo_foto(out, fs, arte, s, foco=foco)
        else:
            out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["poder"]))
            if fs:
                out.append(foto_v(fs[0], 0, 0, W, H, False, s, foco))
            # azul pleno detrás de todo el texto, que se abre hacia la foto (si no, sobre una foto clara no se lee)
            if zona == "arriba":
                fin_t = 110 + alto
                out.append(degrade_azul("arriba", max(0, 100 * (H - fin_t - 280) / H), 95, 100 * (H - fin_t - 30) / H))
                out.append(degrade_azul("abajo", 80, 75))  # base azul para que se lean el logo y las flechas
            else:
                ini_t = 1170 - alto
                out.append(degrade_azul("abajo", max(0, 100 * (ini_t - 280) / H), 95, 100 * (ini_t - 30) / H))
        y = 110 if zona == "arriba" else 1170 - alto
        if lineas:
            out.append(txt(85, y, 910, 96 * n_tit + 20, "\r".join(lineas), 96, V["palido"], V["palido"], negra=True, mayus=True, inter=0.95))
            y += 96 * n_tit + 45
        if s.get("rotulo"):
            out.append(rotulo(85, y, s["rotulo"], 36, V["blanco"], V["celeste"], V["azul"]))
            y += alto_rotulo(s["rotulo"], 36) + 45
        out += punteado(85, y, 910, s.get("texto", ""), 40)[0]
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1255, h=50, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "preguntas":
        # "¿Qué cambió en este juicio?" / "¿Por qué importa este fallo?": hasta dos preguntas con su respuesta
        fondo_foto(out, fs, arte, s)
        y = 95
        for sec in (s.get("secciones") or [])[:2]:
            tit = [x.strip() for x in str(sec.get("titulo", "")).split("|") if x.strip()]
            n = sum(renglones(x, 88, 900) for x in tit)
            out.append(txt(85, y, 910, 88 * n + 10, "\r".join(tit), 88, V["palido"], V["palido"], negra=True, mayus=True, inter=0.95))
            y += 88 * n + 30
            if sec.get("rotulo"):
                out.append(rotulo(85, y, sec["rotulo"], 34, V["blanco"], V["celeste"], V["azul"]))
                y += alto_rotulo(sec["rotulo"], 34) + 35
            els, alto = punteado(85, y, 910, sec.get("texto", ""), 34)
            out += els
            y += alto + 35
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1255, h=50, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "cronologia":
        # Línea de tiempo horizontal. "viene": la línea entra desde la placa anterior; "sigue": continúa en la próxima.
        fondo_foto(out, fs, arte, s, opacidad=58)
        y_linea = 268
        if s.get("titulo"):
            out.append(rotulo(85, 107, s["titulo"], 69, V["azul"], V["blanco"], V["azul"], negra=True, nombre="título"))
        hitos = (s.get("hitos") or [])[:3]
        n = max(len(hitos), 1)
        colw = (W - 85 - 50 - 40 * (n - 1)) // n
        xs = [85 + k * (colw + 40) for k in range(len(hitos))]
        x0 = 0 if s.get("viene") else xs[0] + 25 if xs else 100
        x1 = W if s.get("sigue") else (xs[-1] + 25 if xs else W - 100)
        out.append(dict(tipo="rect", capa="TEXTOS", x=x0, y=y_linea - 3, w=x1 - x0, h=6, color=V["blanco"], nombre="línea de tiempo"))
        for k, x in enumerate(xs):
            grande = (k == 0 and not s.get("viene")) or (k == len(xs) - 1 and not s.get("sigue"))
            out.append(dict(tipo="circulo", cx=x + 25, cy=y_linea, r=20 if grande else 11, color=V["blanco"]))
        y_f = y_linea + 55
        fichas = [h for h in hitos if isinstance(h.get("ficha"), int) and h["ficha"] < len(fotos)]
        cita = s.get("cita") and not fichas
        alto_tx = 330 if (fichas or cita) else 700
        for h, x in zip(hitos, xs):
            out.append(rotulo(x, y_f, h.get("fecha", ""), 39, V["celeste"], V["palido"], V["azul"], negra=True, nombre="fecha"))
            out.append(txt(x, y_f + 62, colw, alto_tx, h.get("texto", ""), 30, V["blanco"], V["blanco"], inter=1.32, resaltado_negrita=True))
        if fichas:
            fw, fh, gap, yf = CAJA_FICHA[0], CAJA_FICHA[1], 117, 770
            xf = (W - (len(fichas[:2]) * fw + (len(fichas[:2]) - 1) * gap)) // 2
            for h in fichas[:2]:
                out.append(dict(tipo="rect", x=xf + 12, y=yf + 12, w=fw, h=fh + 75, color=V["palido"], nombre="sombra ficha"))
                f = foto(fotos[h["ficha"]], xf, yf, fw, fh)
                f["bn"] = True
                out.append(f)
                out.extend(texturas(xf, yf, fw, fh))
                out.append(dict(tipo="rect", capa="TEXTOS", x=xf, y=yf + fh, w=fw, h=75, color=V["blanco"], nombre="cartel nombre"))
                out.append(txt(xf, yf + fh + 6, fw, 66, h.get("nombre", ""), 56, V["tinta"], V["tinta"], v="center", negra=True, mayus=True, alin="center"))
                xf += fw + gap
        elif cita:
            out.append(txt(79, 760, 960, 300, s["cita"], 93, V["blanco"], V["palido"], v="end", negra=True, mayus=True, inter=0.96))
            if s.get("cita_rotulo"):
                out.append(rotulo(86, 1079, s["cita_rotulo"], 26, V["blanco"], V["celeste"], V["palido"]))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "titular":
        fondo_foto(out, fs, arte, s, degrade=True)
        out.append(txt(80, 820, 920, 420, s.get("titulo", ""), 110, V["blanco"], V["palido"], v="end", negra=True, mayus=True, inter=0.95))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "cifra":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["celeste"]))
        if fs:
            f = foto(fs[0], 0, 0, W, H); f.update(multiplicar=True, bn=True); out.append(f)
            out.extend(texturas(0, 0, W, H))
        out.append(txt(40, 520, 1000, 300, s.get("titulo", ""), 250, V["blanco"], V["blanco"], v="end", negra=True, alin="center", inter=0.9))
        out.append(txt(90, 850, 900, 180, s.get("texto", ""), 44, V["blanco"], V["blanco"], alin="center", inter=1.2, resaltado_negrita=True))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1232, h=48, centrado=True))
    elif L == "promesa":
        # Lo prometido contra lo que pasó (aprendido de Corta, resuelto con la marca de Soda, 10/12/2026): la cifra
        # prometida chica y tachada con una barra celeste, y la real enorme debajo. "filas": 1 a 3 [{que, prometido, real}].
        # Los textos se apilan primero y el fondo se elige después, sabiendo dónde termina el texto (sin caras debajo).
        filas = (s.get("filas") or [])[:3]
        sola = len(filas) == 1
        tp, tr = (90, 260) if sola else ((58, 130) if len(filas) == 2 else (50, 108))  # con 3 filas, más chicas: que quede lugar para la foto
        cuerpo = []
        y = 100
        if s.get("titulo"):
            cuerpo.append(rotulo(85, y, s["titulo"], 54, V["azul"], V["blanco"], V["celeste"], negra=True, nombre="título"))
            y += alto_rotulo(s["titulo"], 54) + (54 if sola else 50)
        for fi in filas:
            if fi.get("que"):
                tq = 32 if sola else 28
                cuerpo.append(rotulo(85, y, fi["que"], tq, V["blanco"], V["celeste"], V["azul"], nombre="qué"))
                y += alto_rotulo(fi["que"], tq) + 18
            prom = str(fi.get("prometido", "")).replace("*", "")
            t_prom = min(tp, int(910 / (0.50 * max(1, len(prom)))))  # el dibujo achica lo que no entra en un renglón: acá, para que el tachado coincida
            cuerpo.append(txt(85, y, 910, t_prom * 1.05, prom, t_prom, V["palido"], V["palido"], negra=True, mayus=True, inter=1.0, nombre="prometido"))
            if fi.get("tachar", True):  # "tachar": False cuando lo dicho se cumplió y lo que importa es qué más pasó
                cuerpo.append(dict(tipo="rect", capa="TEXTOS", x=77, y=int(y + t_prom * 0.5), w=min(926, int(ancho_negra(prom, t_prom)) + 16),
                                   h=max(6, t_prom // 12), color=V["celeste"], nombre="tachado"))
            y += int(t_prom * 1.05) + 6
            # un resultado con palabras ("Toda la isla") puede ocupar dos renglones: se achica hasta que entre y corre lo de abajo
            real, t_real = str(fi.get("real", "")), tr
            while sola and t_real > 90 and (renglones_por_palabra(real, t_real, 920) > 2 or renglones_por_palabra(real, t_real, 920) * t_real * 0.95 > 330):
                t_real -= 10
            alto_real = (renglones_por_palabra(real, t_real, 920) if sola else 1) * t_real * 0.95
            cuerpo.append(txt(80, y, 920, alto_real, real, t_real, V["blanco"], V["blanco"], negra=True, mayus=True, inter=0.9, nombre="real"))
            y += int(alto_real) + (50 if sola else (40 if len(filas) == 2 else 26))
        if s.get("texto"):
            els, alto = punteado(85, y, 910, s["texto"], 38)
            cuerpo += els
            y += alto
        fondo_sin_caras(out, fs, arte, s, y, opacidad=72)
        out += cuerpo
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1255, h=50, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "item":
        # Lista numerada, un ítem por placa (estudio de Corta del 14/12/2026: la lista numerada rinde 2 veces la mediana y es
        # el formato que mejor le funciona a un tema de Gobierno). Resuelto con la marca de Soda: el número en un sello
        # blanco con sombra celeste (como el veredicto del chequeo), el título en celeste pálido y el texto en blanco.
        num = str(s.get("numero", "")).strip()
        tit = [x.strip() for x in str(s.get("titulo", "")).split("|") if x.strip()]
        n_tit = sum(renglones(x, 84, 900) if renglones_por_palabra(x, 84, 910) == 99 else renglones_por_palabra(x, 84, 910) for x in tit)
        lado = 230 if len(num) <= 1 else 120 * len(num) + 60
        y = 100
        cuerpo = []
        if num:
            cuerpo.append(dict(tipo="rect", capa="TEXTOS", x=85 + 16, y=y + 16, w=lado, h=230, color=V["celeste"], nombre="sombra número"))
            cuerpo.append(dict(tipo="rect", capa="TEXTOS", x=85, y=y, w=lado, h=230, color=V["blanco"], nombre="sello número"))
            cuerpo.append(txt(85, y + 10, lado, 210, num, 200, V["poder"], V["poder"], v="center", negra=True, alin="center", inter=0.9, nombre="número"))
            y += 230 + 60
        if tit:
            cuerpo.append(txt(85, y, 910, 84 * n_tit + 20, "\r".join(tit), 84, V["palido"], V["palido"], negra=True, mayus=True, inter=0.95, nombre="título ítem"))
            y += int(84 * 0.95 * n_tit) + 50
        if s.get("texto"):
            els, alto = punteado(85, y, 910, s["texto"], 40)
            cuerpo += els
            y += alto
        fondo_sin_caras(out, fs, arte, s, y, opacidad=72)
        out += cuerpo
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1255, h=50, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "chequeo":
        # Desmentida: lo que circuló, el veredicto en un sello y lo que pasó. Sin rojo: todo en la paleta de Soda.
        r1 = renglones(s.get("circulo", ""), 44, 900, negra=False)
        r2 = renglones(s.get("paso", ""), 40, 900, negra=False)
        fin = 100 + alto_rotulo("x", 32) + 28 + int(44 * 1.25 * r1) + 50 + 230 + alto_rotulo("x", 32) + 28 + int(40 * 1.3 * r2) + 20
        fondo_sin_caras(out, fs, arte, s, fin, opacidad=74)
        y = 100
        out.append(rotulo(85, y, s.get("rotulo_circulo") or "Lo que circuló", 32, V["azul"], V["palido"], V["celeste"], negra=True))
        y += alto_rotulo("x", 32) + 28
        r = renglones(s.get("circulo", ""), 44, 900, negra=False)
        out.append(txt(85, y, 910, int(44 * 1.25 * r) + 20, s.get("circulo", ""), 44, V["blanco"], V["palido"], inter=1.25, resaltado_negrita=True))
        y += int(44 * 1.25 * r) + 50
        ver = str(s.get("veredicto") or "Falso")
        out.append(dict(tipo="rect", capa="TEXTOS", x=85 + 14, y=y + 14, w=int(len(ver) * 120 * 0.46) + 80, h=170, color=V["celeste"], nombre="sombra sello"))
        out.append(dict(tipo="rect", capa="TEXTOS", x=85, y=y, w=int(len(ver) * 120 * 0.46) + 80, h=170, color=V["blanco"], nombre="sello"))
        out.append(txt(125, y + 18, int(len(ver) * 120 * 0.46) + 20, 140, ver, 120, V["poder"], V["poder"], v="center", negra=True, mayus=True, inter=0.95, nombre="veredicto"))
        y += 170 + 60
        out.append(rotulo(85, y, s.get("rotulo_paso") or "Lo que pasó", 32, V["azul"], V["palido"], V["celeste"], negra=True))
        y += alto_rotulo("x", 32) + 28
        out.append(txt(85, y, 910, int(40 * 1.3 * r2) + 20, s.get("paso", ""), 40, V["blanco"], V["blanco"], inter=1.3, resaltado_negrita=True))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1255, h=50, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "cita":
        # Cita textual en una placa interior: raya celeste vertical en lugar de comillas, la frase en grande y una
        # pastilla con nombre y cargo completos. El bloque va arriba o abajo, donde no tape una cara.
        cita = str(s.get("titulo", "")).strip()
        if cita and cita[0] not in "“\"«":
            cita = "“" + cita + "”"
        r = renglones_por_palabra(cita, 74, 880)  # medido: con una estimación por letras, el último renglón podía quedar cortado
        r = renglones(cita, 74, 860) if r == 99 else r
        alto = int(74 * 1.0 * r) + 40 + 110
        foco, zona = ubicar(fs[0], [("abajo", 1170 - alto - 20, 1190), ("arriba", 80, 110 + alto + 20)]) if fs else (None, "abajo")
        zona = zona or "abajo"
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"] if luto else V["poder"]))
        if fs:
            out.append(foto_v(fs[0], 0, 0, W, H, luto, s, foco))
            if luto:
                out.extend(texturas(0, 0, W, H))
        out.append(degrade_azul("abajo" if zona == "abajo" else "arriba", 25, 95, 70) if not luto else
                   dict(tipo="degrade", desde=25, opacidad=92, hacia="abajo" if zona == "abajo" else "arriba"))
        y = 1170 - alto if zona == "abajo" else 110
        out.append(dict(tipo="rect", capa="TEXTOS", x=80, y=y, w=14, h=int(74 * 1.0 * r) + 10, color=V["celeste"], nombre="raya cita"))
        out.append(txt(122, y, 880, int(74 * 1.0 * r) + 20, cita, 74, V["blanco"], V["palido"], negra=True, mayus=True, inter=1.0, nombre="cita"))
        y += int(74 * 1.0 * r) + 40
        if s.get("nombre"):
            out.append(rotulo(122, y, s["nombre"], 34, V["blanco"], V["celeste"], V["azul"], negra=True, nombre="quién"))
        if s.get("cargo"):
            out.append(txt(122, y + 66, 880, 44, s["cargo"], 28, V["blanco"], V["blanco"], nombre="cargo"))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1255, h=50, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=880, y=1195, h=100))
    elif L == "servicio":
        # Cierre de servicio: una tarjeta hueso con lo que el lector puede hacer (dónde, cuándo, contacto chequeado).
        items = (s.get("items") or [])[:4]
        tit = s.get("titulo") or "Qué podés hacer"
        alto = 120 + sum(52 + int(36 * 1.25 * renglones(i.get("texto", ""), 36, 760, negra=False)) + 34 for i in items)
        y0 = max(90, 1190 - alto)  # la tarjeta abajo y la foto arriba, limpia: la tarjeta no tapa ninguna cara
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"] if luto else V["poder"]))
        if fs:
            out.append(foto_v(fs[0], 0, 0, W, y0 + 80, luto, s))
            if luto:
                out.extend(texturas(0, 0, W, y0 + 80))
            out.append(dict(tipo="degrade", color=V["negro"] if luto else V["poder"], hacia="abajo", desde=0, opacidad=100,
                            x=0, y=y0 - 120, w=W, h=200))
        out.append(dict(tipo="rect", capa="TEXTOS", x=80 + 16, y=y0 + 16, w=920, h=alto, color=V["celeste"], nombre="sombra tarjeta"))
        out.append(dict(tipo="rect", capa="TEXTOS", x=80, y=y0, w=920, h=alto, color=V["hueso"], nombre="tarjeta"))
        out.append(txt(130, y0 + 40, 820, 70, tit, 56, V["tinta"], V["tinta"], negra=True, mayus=True, inter=1.0, nombre="título servicio"))
        y = y0 + 130
        for it in items:
            out.append(txt(130, y, 820, 46, it.get("rotulo", ""), 30, V["celeste"], V["celeste"], negra=True, mayus=True, nombre="rótulo servicio"))
            y += 52
            hh = int(36 * 1.25 * renglones(it.get("texto", ""), 36, 760, negra=False))
            out.append(txt(130, y, 820, hh + 10, it.get("texto", ""), 36, V["tinta"], V["poder"], inter=1.25, resaltado_negrita=True))
            y += hh + 34
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1220, h=70, centrado=True))
    elif L == "cierre":
        if s.get("cita"):  # la frase textual en grande sobre la foto
            fondo_foto(out, fs, arte, s, opacidad=55)
            out.append(txt(50, 330, 980, 400, s.get("titulo", ""), 100, V["palido"], V["palido"], v="end", negra=True, mayus=True, alin="center", inter=0.95))
            if s.get("texto"):
                out.append(txt(110, 760, 860, 250, s["texto"], 40, V["blanco"], V["palido"], alin="center", inter=1.3, resaltado_negrita=True))
            out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1110, h=150, centrado=True))
            return out
        alto_foto = s.get("foto_alto")
        if alto_foto and fs:  # foto horizontal: arriba, fundida en el fondo, y la pregunta abajo sobre el liso (3/12/2026)
            luto = es_luto(arte)
            out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["negro"] if luto else V["poder"]))
            out.append(foto_v(fs[0], 0, 0, W, alto_foto, luto, s))
            if luto:
                out.extend(texturas(0, 0, W, alto_foto))
            out.append(dict(tipo="degrade", color=V["negro"] if luto else V["poder"], hacia="abajo", desde=0, opacidad=100,
                            x=0, y=alto_foto - 160, w=W, h=160))
            dy = max(0, alto_foto - 150) - 520 + 0
            dy = min(dy, 1140 - 290 - 520)
        else:
            foco, zona = ubicar(fs[0], [("520", 500, 830), ("200", 180, 510), ("830", 810, 1140)]) if fs else (None, "520")
            dy = int(zona or 520) - 520  # la caja de la pregunta donde no tape caras (si no hay lugar, al medio)
            fondo_foto(out, fs, arte, s, opacidad=45, foco=foco)
        out.append(dict(tipo="rect", capa="TEXTOS", x=134, y=534 + dy, w=840, h=290, color=V["celeste"], nombre="sombra pregunta"))
        out.append(dict(tipo="rect", capa="TEXTOS", x=120, y=520 + dy, w=840, h=290, color=V["palido"], nombre="caja pregunta"))
        solo = not s.get("texto")  # sin llamado debajo, la pregunta va más grande y al medio de la caja
        out.append(txt(150, (545 if solo else 555) + dy, 780, 240 if solo else 150, S.sin_punto(s.get("titulo", "")) if not str(s.get("titulo", "")).endswith("?") else s.get("titulo", ""),
                       66 if solo else 50, V["tinta"], V["tinta"], v="center", negra=True, mayus=True, alin="center", inter=1.05))
        if s.get("texto"):
            out.append(txt(150, 715 + dy, 780, 70, "*" + S.sin_punto(s["texto"]).replace("*", "") + "*", 40, V["celeste"], V["celeste"],
                           v="center", alin="center", resaltado_negrita=True))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1160, h=80, centrado=True))
    return out


def fuente_v(s):
    """La fuente del dato, al pie de la placa, a la izquierda y en celeste pálido, como en Corta (J, 17/12/2026: "no
    pongas más las fuentes al costado sino abajo"; antes iba en vertical sobre el borde derecho). Va en la franja de
    abajo, entre el final del texto (y 1170) y el logo (y 1255), a la izquierda de las flechas (x 880), en dos renglones
    como mucho; un degradé azul abajo la deja leer sobre la foto."""
    f = str(s.get("fuente") or "").replace("*", "").strip()
    if not f or s.get("layout") in ("portada", "cierre", "servicio"):
        return []
    return [degrade_azul("abajo", 70, 92, 88),
            txt(85, 1190, 770, 56, "*Fuente* " + f, 22, V["palido"], V["blanco"], v="start", alin="left", inter=1.1, nombre="fuente")]


def con_fuente(els, s):
    """Mete la fuente del pie antes del logo y las flechas, para que el degradé no los tape."""
    fu = fuente_v(s)
    if not fu:
        return els
    k = next((i for i, e in enumerate(els) if e.get("tipo") in ("logo", "flechas")), len(els))
    return els[:k] + fu + els[k:]


def trama_png(destino, paso=7, radio=1.6):
    """Trama de semitono (puntos negros sobre transparente, 1080x1350) en PNG, con la librería estándar."""
    import struct
    import zlib
    filas = []
    for y in range(paso):
        fila = bytearray()
        for x in range(W):
            dx, dy = (x % paso) - paso / 2 + 0.5, y - paso / 2 + 0.5
            d = (dx * dx + dy * dy) ** 0.5
            a = max(0.0, min(1.0, radio + 0.5 - d))
            fila += bytes((0, 0, 0, int(a * 255)))
        filas.append(b"\x00" + bytes(fila))
    crudo = b"".join(filas[y % paso] for y in range(H))

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
           + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b""))
    Path(destino).write_bytes(png)


def main(a):
    ed_path, tema_id, salida = Path(a[0]), a[1], Path(a[2])
    originales = Path(a[a.index("--originales") + 1]) if "--originales" in a else None
    ed = json.loads(ed_path.read_text(encoding="utf-8"))
    eid = ed.get("id") or ed_path.stem
    arte_path = Path(a[a.index("--arte") + 1]) if "--arte" in a else RAIZ / "data" / "fotos" / f"{eid}.json"
    arte = json.loads(arte_path.read_text(encoding="utf-8"))[tema_id]
    vertigo = arte.get("estilo") == "vertigo"
    pal = S.PALETAS.get(arte.get("paleta", "serio"), S.PALETAS["serio"])
    fotos = arte["fotos"]
    shutil.rmtree(salida, ignore_errors=True)
    for d in ("imagenes", "logos", "referencia"):
        (salida / d).mkdir(parents=True)
    usadas = set()
    for s in arte["slides"]:
        ids = s["foto"] if isinstance(s.get("foto"), list) else [s.get("foto")]
        usadas |= {k for k in ids if isinstance(k, int)}
        usadas |= {h["ficha"] for h in s.get("hitos", []) if isinstance(h.get("ficha"), int)}
    lineas = []
    for k in sorted(usadas):
        f = fotos[k]
        nombre = Path(f["archivo"]).name
        src = (originales / nombre) if originales and (originales / nombre).exists() else RAIZ / f["archivo"]
        shutil.copy(src, salida / "imagenes" / nombre)
        lineas.append(f"{nombre}\n  {f.get('que_muestra', '')}\n  {f.get('medio', '')}, {f.get('fecha', '')}\n  {f.get('nota_url', '')}\n")
    for lg in (S.LOGOS).glob("*.svg"):
        if vertigo and lg.name not in (LOGO_BLANCO, LOGO_NEGRO):
            continue  # en el estilo nuevo el logo va siempre blanco o negro
        shutil.copy(lg, salida / "logos" / lg.name)
    (salida / "logos" / "flechas-blancas.svg").write_text(flechas_svg("#FFFFFF"), encoding="utf-8")
    (salida / "logos" / "flechas-negras.svg").write_text(flechas_svg(V["tinta"]), encoding="utf-8")
    if vertigo:
        for t in ("polvo.jpg", "tela.jpg", "semitono.jpg"):
            shutil.copy(RAIZ / "plantillas" / "texturas" / t, salida / "logos" / t)
    ref_dir = RAIZ / "carruseles" / eid
    placas = []
    for i, s in enumerate(arte["slides"], 1):
        ref = next(iter(sorted(ref_dir.glob(f"*-placa-{i}.png"))), None)
        if "--referencias" in a:  # placas de referencia propias (por ejemplo, la maqueta del estilo nuevo)
            ref = next(iter(sorted(Path(a[a.index("--referencias") + 1]).glob(f"{i}-*.png"))), None)
        if ref:
            shutil.copy(ref, salida / "referencia" / f"placa-{i}.png")
        entra = i > 1 and bool(s.get("foto") is not None)
        els = con_fuente(elementos_v(s, fotos, arte), s) if vertigo else elementos(s, pal, fotos, arte.get("seccion", "Soda"), entra)
        if i == len(arte["slides"]):  # la última placa no lleva flechas de "seguí deslizando" (J, 4/12/2026)
            els = [e for e in els if e.get("tipo") != "flechas"]
        placas.append(dict(referencia=f"placa-{i}.png", elementos=els))
    tema = next((t for t in ed.get("temas") or [] if t.get("id") == tema_id), None)
    base = S.sin_punto(arte["slides"][0].get("titulo", "")).replace("*", "").replace("|", " ") if vertigo else (tema or {}).get("titulo", tema_id)
    nombre_ai = f"Carrusel Soda - {' '.join(base.split())[:60]}.ai".replace("/", "-")
    datos = dict(salida=nombre_ai, placas=placas)
    runtime = (RAIZ / "plantillas" / "illustrator" / "runtime.jsx").read_text(encoding="utf-8")
    jsx = "﻿// Datos del carrusel (generados por el motor de Soda)\nvar DATOS = " + json.dumps(datos, ensure_ascii=False, indent=1) + ";\n\n" + runtime
    (salida / "EJECUTAR ESTE SCRIPT - Carrusel Soda.jsx").write_text(jsx, encoding="utf-8")
    (salida / "referencia" / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    (salida / "FOTOS.txt").write_text("Fotos usadas (originales en resolución completa)\n\n" + "\n".join(lineas), encoding="utf-8")
    (salida / "LEEME.txt").write_text(
        "Carrusel de Soda para Illustrator\n\n"
        "1. Descomprimí el .zip (en Windows, clic derecho > Extraer todo).\n"
        "2. Instalá Right Grotesk si no la tenés (CompactBlack y Medium).\n"
        "3. En Illustrator: Archivo > Secuencias de comandos > Otra secuencia de comandos...\n"
        "   y elegí \"EJECUTAR ESTE SCRIPT - Carrusel Soda.jsx\".\n"
        "4. Se crea un .ai en esta misma carpeta, con una mesa por placa y capas:\n"
        "   FONDOS, FOTOS (con máscara: doble clic para reencuadrar), TEXTOS, LOGO y\n"
        "   REFERENCIA (las placas como las armó el motor; está oculta, prendela para comparar).\n\n"
        + ("Estilo nuevo (celeste Soda, estructura Vértigo). En el cierre la foto va con un velo oscuro;\n"
           "si querés el desenfoque, seleccioná la foto y aplicá Efecto > Desenfocar > Desenfoque gaussiano.\n"
           "La foto de la cifra va en blanco y negro: Edición > Editar colores > Convertir a escala de grises.\n\n" if vertigo else "") +
        ("Las fotos van en blanco y negro con un velo oscuro y las texturas del carrusel de Micaela (polvo en Oscurecer y trama en Superponer, en logos/).\n\n" if vertigo else "") +
        "Las fotos de la carpeta imagenes/ son los originales en la mayor resolución disponible.\n"
        "En FOTOS.txt está de dónde sale cada una.\n", encoding="utf-8")
    print(f"Paquete listo en {salida}")


if __name__ == "__main__":
    main(sys.argv[1:])
