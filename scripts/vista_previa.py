#!/usr/bin/env python3
"""Vista previa de un paquete de Illustrator: dibuja cada placa a partir de los mismos datos que usa el .jsx.

Uso: python3 scripts/vista_previa.py "<carpeta del paquete>"

Lee referencia/datos.json, imagenes/ y logos/ del paquete y deja "vista previa/placa-N.png"
(en la Mac, con qlmanage). La letra es un reemplazo de Right Grotesk (Helvetica Neue condensada),
así que los cortes de línea pueden variar un poco respecto de Illustrator.
"""
import base64
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

W, H = 1080, 1350
# Con Right Grotesk instalada (en GitHub se descifra en salida/fuentes) se usa la real; si no, reemplazos.
NEGRA = "font-family:'RG CompactBlack',Impact,'Helvetica Neue';font-weight:400"
MEDIA = "font-family:'RG Medium','Helvetica Neue',Arial;font-weight:400"
NEG = "font-family:'RG Bold','RG CompactBlack','Helvetica Neue',Arial;font-weight:700"
ETQ = "font-family:'RG WideMedium','RG Medium','Helvetica Neue',Arial;font-weight:800;letter-spacing:2px"


def css_fuentes(carpeta):
    reglas = []
    for nombre in ("Medium", "CompactBlack", "Bold", "WideMedium"):
        f = Path(carpeta) / f"RightGrotesk-{nombre}.otf"
        if f.exists():
            reglas.append(f"@font-face{{font-family:'RG {nombre}';src:url('{f.resolve().as_uri()}')}}")
    return "".join(reglas)


def img64(p, tmp, lado=1600):
    if not shutil.which("sips"):
        return p.resolve().as_uri()
    chico = tmp / (p.stem + ".jpg")
    if not chico.exists():
        subprocess.run(["sips", "-s", "format", "jpeg", "-Z", str(lado), str(p), "--out", str(chico)], capture_output=True)
    return "data:image/jpeg;base64," + base64.b64encode(chico.read_bytes()).decode()


def svg_archivo(p, x, y, alto, centrado=False):
    src = p.read_text(encoding="utf-8")
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    _, _, vw, vh = map(float, vb.split())
    ancho = alto * vw / vh
    if centrado:
        x = (W - ancho) / 2
    cuerpo = src.split(">", 1)[1].rsplit("</svg>", 1)[0]
    return f'<svg x="{x}" y="{y}" width="{ancho}" height="{alto}" viewBox="{vb}">{cuerpo}</svg>'


def caben(e, tam):
    """Estimación de si el texto entra en la caja con ese tamaño (para achicar como el .jsx)."""
    texto = "".join(p[0] for p in e["partes"])
    ancho_letra = tam * (0.50 if e.get("negra") else 0.52)
    por_linea = max(1, int(e["w"] / ancho_letra))
    lineas = 0
    for par in re.split(r"[\r\n]", texto):
        lineas += max(1, -(-len(par) // por_linea))
    return lineas * tam * e.get("interlineado", 1.2) <= e["h"]


def texto(e):
    tam = e["tam"]
    while not caben(e, tam) and tam > 14:
        tam -= 1
    base = NEGRA if e.get("negra") else MEDIA
    spans = ""
    for t, resaltado in e["partes"]:
        t = html.escape(t).replace("\r", "<br/>").replace("\n", "<br/>")
        if e.get("mayus"):
            t = t.upper().replace("<BR/>", "<br/>")
        if resaltado:
            st = (NEG if e.get("resaltado_negrita") else NEGRA)
            spans += f'<span style="{st};color:{e["color_resaltado"]}">{t}</span>'
        else:
            spans += t
    v = {"start": "flex-start", "center": "center", "end": "flex-end"}[e.get("v", "start")]
    alin = e.get("alin", "left")
    return (f'<foreignObject x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}">'
            f'<div xmlns="http://www.w3.org/1999/xhtml" style="display:flex;flex-direction:column;justify-content:{v};height:{e["h"]}px">'
            f'<div style="{base};font-size:{tam}px;line-height:{e.get("interlineado", 1.2)};color:{e["color"]};text-align:{alin}">{spans}</div></div></foreignObject>')


def foto(e, paq, tmp, n):
    p = paq / "imagenes" / e["archivo"]
    if not p.exists():
        return ""
    src = img64(p, tmp)
    filtro = ' filter="url(#bn)"' if e.get("bn") else ""
    mezcla = "multiply" if e.get("multiplicar") else "normal"
    if e.get("recorte"):
        # recorte en píxeles de la original: se muestra esa zona cubriendo la caja
        ow, oh = e["orig"]
        x0, y0, x1, y1 = e["recorte"]
        k = max(e["w"] / (x1 - x0), e["h"] / (y1 - y0))
        iw, ih = ow * k, oh * k
        ix = e["x"] - x0 * k + (e["w"] - (x1 - x0) * k) / 2
        iy = e["y"] - y0 * k + (e["h"] - (y1 - y0) * k) / 2
        im = f'<image href="{src}" x="{ix}" y="{iy}" width="{iw}" height="{ih}" preserveAspectRatio="none"'
    else:
        fx, fy = e.get("foco", [0.5, 0.5])
        ax = "xMin" if fx < 0.34 else ("xMax" if fx > 0.66 else "xMid")
        ay = "YMin" if fy < 0.34 else ("YMax" if fy > 0.66 else "YMid")
        im = f'<image href="{src}" x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" preserveAspectRatio="{ax}{ay} slice"'
    out = (f'<clipPath id="c{n}"><rect x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}"/></clipPath>'
           f'<g clip-path="url(#c{n})" style="mix-blend-mode:{mezcla}">{im}{filtro}/></g>')
    if e.get("borde"):
        out += f'<rect x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" fill="none" stroke="{e["borde"]}" stroke-width="{e.get("borde_ancho", 4)}"/>'
    return out


def placa(elems, paq, tmp, cuadrado=True):
    capas = {"FONDOS": "", "FOTOS": "", "TEXTOS": "", "LOGO": ""}
    for n, e in enumerate(elems):
        t = e["tipo"]
        if t == "rect":
            capas["TEXTOS" if e.get("capa") == "TEXTOS" else "FONDOS"] += f'<rect x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" fill="{e["color"]}"/>'
        elif t == "foto":
            capas["FOTOS"] += foto(e, paq, tmp, n)
        elif t == "degrade":
            c = e.get("color", "#000")  # "hacia": del lado opaco (abajo, por defecto, o arriba)
            y1, y2 = ("1", "0") if e.get("hacia") == "arriba" else ("0", "1")
            capas["FOTOS"] += (f'<linearGradient id="g{n}" x1="0" y1="{y1}" x2="0" y2="{y2}"><stop offset="{e.get("desde", 35) / 100}" stop-color="{c}" stop-opacity="0"/>'
                               f'<stop offset="{e.get("lleno", 100) / 100}" stop-color="{c}" stop-opacity="{e.get("opacidad", 82) / 100}"/>'
                               f'<stop offset="1" stop-color="{c}" stop-opacity="{e.get("opacidad", 82) / 100}"/></linearGradient>'
                               f'<rect x="{e.get("x", 0)}" y="{e.get("y", 0)}" width="{e.get("w", W)}" height="{e.get("h", H)}" fill="url(#g{n})"/>')
        elif t == "velo":
            capas["FOTOS"] += f'<rect x="{e.get("x", 0)}" y="{e.get("y", 0)}" width="{e.get("w", W)}" height="{e.get("h", H)}" fill="{e.get("color", "#000")}" opacity="{e.get("opacidad", 40) / 100}"/>'
        elif t == "texto":
            if e.get("rotar"):  # la fuente vertical (10/12/2026): la caja se gira sobre su centro
                cx, cy = e["x"] + e["w"] / 2, e["y"] + e["h"] / 2
                capas["TEXTOS"] += f'<g transform="rotate({e["rotar"]} {cx} {cy})">{texto(e)}</g>'
            else:
                capas["TEXTOS"] += texto(e)
        elif t == "pastilla":
            tam = e.get("tam", 30)
            w = len(e["texto"]) * tam * 0.68 + tam * 1.2
            capas["TEXTOS"] += (f'<rect x="{e["x"] - tam * 0.6}" y="{e["y"] - tam * 0.42}" width="{w}" height="{tam * 1.84}" rx="{tam * 0.92}" fill="{e["fondo"]}"/>'
                                f'<text x="{e["x"]}" y="{e["y"] + tam * 0.98}" font-size="{tam}" fill="{e["color"]}" style="{ETQ}">{html.escape(e["texto"].upper())}</text>')
        elif t == "textura":  # polvo (Oscurecer) y trama (Superponer), como en el .ai de la redacción
            tp = paq / "logos" / e["archivo"]
            if tp.exists():
                src = img64(tp, tmp, 1700)
                capas["FOTOS"] += (f'<clipPath id="x{n}"><rect x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}"/></clipPath>'
                                   f'<g clip-path="url(#x{n})" style="mix-blend-mode:{e.get("modo", "normal")}"><image href="{src}" x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" preserveAspectRatio="xMidYMid slice"'
                                   f' opacity="{e.get("opacidad", 100) / 100}"/></g>')  # la mezcla va en el grupo: adentro, se mezclaba con nada y tapaba la foto
        elif t == "trama":  # trama de semitono sobre la foto
            tp = paq / "logos" / e["archivo"]
            if tp.exists():
                src = "data:image/png;base64," + base64.b64encode(tp.read_bytes()).decode()
                capas["FOTOS"] += (f'<clipPath id="t{n}"><rect x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}"/></clipPath>'
                                   f'<image href="{src}" x="0" y="0" width="{W}" height="{H}" clip-path="url(#t{n})" opacity="{e.get("opacidad", 22) / 100}"/>')
        elif t == "circulo":
            capas["TEXTOS"] += f'<circle cx="{e["cx"]}" cy="{e["cy"]}" r="{e["r"]}" fill="{e["color"]}"/>'
        elif t == "rotulo":  # caja rectangular con sombra desplazada; el ancho sigue al texto
            tam = e["tam"]
            fuente = NEGRA if e.get("negra") else MEDIA
            ancho = f"width:{e['w']}px;" if e.get("w") else ""
            lineas = "<br/>".join(html.escape(x.strip().upper()) for x in e["texto"].split("|"))
            sombra = max(6, int(tam * 0.22))
            capas["TEXTOS"] += (f'<foreignObject x="{e["x"]}" y="{e["y"]}" width="{W - e["x"]}" height="{(e["texto"].count("|") + 1) * tam * 1.2 + tam + 40}">'
                                f'<div xmlns="http://www.w3.org/1999/xhtml" style="display:inline-block;white-space:nowrap;{ancho}{fuente};font-size:{tam}px;line-height:1.08;'
                                f'color:{e["color"]};background:{e["fondo"]};padding:{tam * 0.16}px {tam * 0.32}px {tam * 0.12}px;'
                                f'box-shadow:{sombra}px {sombra}px 0 {e["sombra"]};text-align:{e.get("alin", "left")}">{lineas}</div></foreignObject>')
        elif t in ("logo", "flechas"):
            p = paq / "logos" / e["archivo"]
            if p.exists():
                capas["LOGO"] += svg_archivo(p, e.get("x", 0), e["y"], e["h"], e.get("centrado"))
    defs = ('<defs><filter id="bn" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/>'
            '<feComponentTransfer><feFuncR type="linear" slope="1.12" intercept="-0.06"/><feFuncG type="linear" slope="1.12" intercept="-0.06"/>'
            '<feFuncB type="linear" slope="1.12" intercept="-0.06"/></feComponentTransfer></filter></defs>')
    cuerpo = defs + capas["FONDOS"] + capas["FOTOS"] + capas["TEXTOS"] + capas["LOGO"]
    if not cuadrado:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{cuerpo}</svg>'
    # lienzo cuadrado (qlmanage hace miniaturas cuadradas) y después se recorta
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{H}" height="{H}" viewBox="{-(H - W) / 2} 0 {H} {H}">'
            f'<svg x="0" y="0" width="{W}" height="{H}" viewBox="0 0 {W} {H}" overflow="hidden">{cuerpo}</svg></svg>')


def main(a):
    paq = Path(a[0])
    datos = json.loads((paq / "referencia" / "datos.json").read_text(encoding="utf-8"))
    out = paq / "vista previa"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    tmp = Path(tempfile.mkdtemp())
    for i, p in enumerate(datos["placas"], 1):
        s = tmp / f"placa-{i}.svg"
        s.write_text(placa(p["elementos"], paq, tmp), encoding="utf-8")
        subprocess.run(["qlmanage", "-t", "-s", str(H), "-o", str(tmp), str(s)], capture_output=True)
        subprocess.run(["sips", "--cropToHeightWidth", str(H), str(W), str(tmp / f"placa-{i}.svg.png"), "--out", str(out / f"placa-{i}.png")], capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Vista previa en {out}")


def _captura(chrome, html_path, png):
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", f"--screenshot={png}",
                    "--window-size=1080,1350", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files", "--virtual-time-budget=8000", html_path.as_uri()],
                   capture_output=True, text=True, timeout=120)


def fotos_visibles(elems, paq, tmp, css, chrome, png, i, estricto=True):
    """Control en código (2/12/2026, edición de las 21: salieron placas con la foto tapada por la textura).
    Dibuja la placa sin sus fotos y la compara con la final dentro del recuadro de cada foto. Si casi no cambia,
    la foto no se ve: corta todo, para que nunca salga un mail con placas sin foto. En el borrador (estricto=False), que no
    manda nada, solo avisa: si corta, se pierden las fotos bajadas y no hay con qué verificar (28/12/2026)."""
    fotos = [e for e in elems if e["tipo"] == "foto"]
    if not fotos:
        return
    try:
        from PIL import Image, ImageChops, ImageStat
    except ImportError:
        print("Sin Pillow: no se pudo controlar que las fotos se vean")
        return
    h = tmp / f"sinfoto-{i}.html"
    h.write_text(f"<!doctype html><meta charset=utf-8><style>{css}</style>" + placa([e for e in elems if e["tipo"] != "foto"], paq, tmp, False), encoding="utf-8")
    sin = tmp / f"sinfoto-{i}.png"
    _captura(chrome, h, sin)
    if not sin.exists():
        return
    a, b = Image.open(png).convert("L"), Image.open(sin).convert("L")
    for e in fotos:
        caja = (max(0, int(e["x"])), max(0, int(e["y"])), min(W, int(e["x"] + e["w"])), min(H, int(e["y"] + e["h"])))
        dif = ImageStat.Stat(ImageChops.difference(a.crop(caja), b.crop(caja))).mean[0]
        if dif < 6:
            aviso = f"FOTO TAPADA en {png.name}: la foto {e.get('archivo', '')} no se ve (diferencia {dif:.1f})."
            if estricto:
                raise SystemExit(aviso + " No se manda nada.")
            print(aviso + " Borrador: hay que cambiarla en la verificación.")


def png_chrome(datos, paq, out, chrome, fuentes_dir, prefijo, estricto=True):
    """Placas PNG con Chrome (lo usa el workflow de GitHub). Devuelve la cantidad de PNG."""
    tmp = Path(tempfile.mkdtemp())
    css = css_fuentes(fuentes_dir) + "*{margin:0;padding:0}body{width:1080px;height:1350px;overflow:hidden}"
    n = 0
    for i, p in enumerate(datos["placas"], 1):
        h = tmp / f"placa-{i}.html"
        h.write_text(f"<!doctype html><meta charset=utf-8><style>{css}</style>" + placa(p["elementos"], paq, tmp, False), encoding="utf-8")
        png = Path(out) / f"{prefijo}{i}.png"
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", f"--screenshot={png}",
                        "--window-size=1080,1350", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--allow-file-access-from-files", "--virtual-time-budget=8000", h.as_uri()],
                       capture_output=True, text=True, timeout=120)
        if png.exists():
            n += 1
            fotos_visibles(p["elementos"], paq, tmp, css, chrome, png, i, estricto)
        else:
            print(f"Falló {png.name}")
    shutil.rmtree(tmp, ignore_errors=True)
    return n


if __name__ == "__main__":
    main(sys.argv[1:])
