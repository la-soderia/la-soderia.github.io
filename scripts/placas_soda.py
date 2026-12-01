#!/usr/bin/env python3
"""Placas con estilo propio de Soda: zócalos de TV (barras apiladas con sombra dura, como el zócalo
del manual de marca y las placas de noticieros), paleta seria del manual, Right Grotesk y datos en
letra monoespaciada. Referencias de la redacción: A1000 (orden editorial) y Channel 5 (zócalos).

Se usa cuando el arte del carrusel (data/fotos/<id>.json) trae "estilo": "editorial" y "slides".
Cada slide: {"layout": portada|foto_arriba|foto_abajo|texto|cierre, "titulo", "texto", "nota", "foto": n}
*asteriscos* = resaltado. "|" en el título de portada separa bajada y título. Sin puntos finales.
Regla de diseño: cada bloque tiene su zona propia; nada se superpone a un texto.
"""
import html
import re

import placas as P

LOGOS = P.RAIZ / "plantillas" / "logos"
W, H = P.W, P.H

# Paletas del manual de marca. "serio" es la de base.
PALETAS = {
    "serio": dict(fondo="#144488", txt="#FFFFFF", claro="#FFFFFF", suave="#BCE3F9", gris="#4D5B59",
                  acento="#D8230B", marca="#BCE3F9", marca_tx="#144488", rayas=("#05B2E8", "#BCE3F9")),
    "gris":  dict(fondo="#4D5B59", txt="#FFFFFF", claro="#FFFFFF", suave="#BCE3F9", gris="#144488",
                  acento="#D8230B", marca="#BCE3F9", marca_tx="#144488", rayas=("#BCE3F9", "#FFFFFF")),
    "azul":  dict(fondo="#0A7DC8", txt="#FFFFFF", claro="#FFFFFF", suave="#BCE3F9", gris="#144488",
                  acento="#D8230B", marca="#144488", marca_tx="#FFFFFF", rayas=("#144488", "#BCE3F9")),
}


def sin_punto(t):
    return re.sub(r"(?<!\.)\.(\**)$", r"\1", str(t or "").strip())


def marcado(t):
    partes = str(t).split("*")
    return "".join(f"<mark>{html.escape(p)}</mark>" if i % 2 and p.strip() else html.escape(p)
                   for i, p in enumerate(partes))


def logo(fondo):
    clave = fondo.lower().lstrip("#")
    f = LOGOS / f"logo-sobre-{clave}.svg"
    if not f.exists():
        f = LOGOS / ("logo-sobre-blanco.svg" if clave == "ffffff" else "logo-sobre-negro.svg")
    return f.resolve().as_uri()


MONO = "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@600;700&display=block"

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{position:relative;background:var(--fondo);font-family:'RG Medium','Archivo Narrow',sans-serif;color:var(--tx)}
.foto{position:absolute;background-size:cover;background-repeat:no-repeat}
.bn{filter:grayscale(1) contrast(1.08)}
.panel{position:absolute;left:0;right:0}
.caja{position:absolute;display:flex;flex-direction:column}
.t{width:100%}
.zocalo .t{font-family:'RG CompactBlack','Archivo Black',sans-serif;line-height:1.32;text-transform:uppercase}
.zocalo .t span.barra{background:var(--zb);color:var(--zt);padding:.03em .22em 0;box-shadow:.08em .08em 0 #0D0D0D;
  -webkit-box-decoration-break:clone;box-decoration-break:clone}
.zocalo mark{background:var(--marca);color:var(--marca-tx)}
.bajada{display:inline-block;background:var(--acento);color:#fff;font-family:'RG Medium','Archivo Narrow',sans-serif;
  text-transform:uppercase;font-size:30px;line-height:1.2;letter-spacing:1.5px;padding:7px 16px 4px;box-shadow:5px 5px 0 #0D0D0D;margin-bottom:18px}
.rayas{display:inline-block;margin-left:.25em}
.rayas i{display:inline-block;width:.2em;height:.78em;transform:skewX(-22deg);margin-right:.08em;vertical-align:-.06em}
.txt .t{line-height:1.26}
.txt mark{background:var(--marca);color:var(--marca-tx);font-family:'RG CompactBlack','Archivo Black',sans-serif;
  padding:0 .12em;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.nota{position:absolute;background:#fff;color:#0D0D0D;padding:26px 30px 22px;box-shadow:10px 10px 0 #0D0D0D}
.nota .t{line-height:1.22}
.nota mark{background:var(--marca);color:var(--marca-tx);font-family:'RG CompactBlack','Archivo Black',sans-serif;padding:0 .1em}
.crono .t{line-height:1.2}
.fecha{display:inline-block;font-family:'IBM Plex Mono',monospace;font-weight:700;font-size:.8em;background:var(--marca);
  color:var(--marca-tx);padding:2px 10px;margin-bottom:8px;box-shadow:4px 4px 0 #0D0D0D}
.ficha{position:absolute;width:280px;background:#fff;padding:0;box-shadow:8px 8px 0 #0D0D0D}
.ficha .foto{position:relative;display:block}
.ficha-nombre{font-family:'RG CompactBlack','Archivo Black',sans-serif;text-transform:uppercase;font-size:30px;
  color:#0D0D0D;padding:8px 12px 5px;background:#fff}
.num{position:absolute;right:56px;top:52px;font-family:'IBM Plex Mono',monospace;font-weight:700;font-size:28px;
  background:#0D0D0D;color:#fff;padding:6px 14px}
.logo{position:absolute}
.capa{position:absolute;left:0;top:0;width:1080px;height:1350px}
.icono{position:absolute}
.sello{position:absolute;padding:6px 22px 2px;border:7px solid var(--acento);border-radius:10px;color:var(--acento);
  font-family:'RG CompactBlack','Archivo Black',sans-serif;text-transform:uppercase;line-height:1.05}
"""


def caja(cls, x, y, w, h, tam, contenido, alin="left", v="start"):
    just = {"start": "flex-start", "center": "center", "end": "flex-end"}[v]
    return (f'<div class="caja {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;justify-content:{just}">'
            f'<div class="t" style="font-size:{tam}px;text-align:{alin}">{contenido}</div></div>')


def zocalo(texto, pal, barra=None, txt=None):
    rayas = "".join(f'<i style="background:{c}"></i>' for c in pal["rayas"])
    return f'<span class="barra" style="--zb:{barra or pal["claro"]};--zt:{txt or pal["fondo"]}">{marcado(texto)}</span>'


def foto_div(f, x, y, w, h):
    if not f:
        return ""
    fx, fy = f.get("foco", [0.5, 0.5])
    cls = "foto" + ("" if f.get("color", True) else " bn")
    if f.get("recorte"):  # [x0, y0, x1, y1] en px de la foto original: muestra esa zona y nada más
        x0, y0, x1, y1 = f["recorte"]
        iw, ih = P.tam_imagen(P.RAIZ / f["archivo"])
        k = max(w / (x1 - x0), h / (y1 - y0))
        ox = -x0 * k + (w - (x1 - x0) * k) / 2
        oy = -y0 * k + (h - (y1 - y0) * k) / 2
        return (f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
                f'background-image:url(\'{f["uri"]}\');background-size:{iw*k:.0f}px {ih*k:.0f}px;'
                f'background-position:{ox:.0f}px {oy:.0f}px"></div>')
    return (f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
            f'background-image:url(\'{f["uri"]}\');background-position:{fx*100:.0f}% {fy*100:.0f}%"></div>')


PUENTE = 72  # px de la foto de la placa siguiente que asoman en el borde derecho (como la plantilla 01)
AREAS = {"portada": (0, 800), "foto_arriba": (0, 700), "texto": (0, 540), "foto_abajo": (740, H - 740), "cierre": (0, 560), "titular": (0, 880), "cronologia": (0, 0)}


def area_fotos(s):
    L = s.get("layout", "texto")
    y, h = AREAS.get(L, (0, 0))
    dos = isinstance(s.get("foto"), list) and len(s["foto"]) >= 2
    if L == "texto" and dos:
        h += 150
    return y, h, (W // 2 - 4) if dos else W


def fotos_area(fs, x, y, w, h, filete, entra=False):
    """Una foto o dos lado a lado (con un filete del color de fondo) en la misma zona.
    entra=True: la primera foto empieza PUENTE px antes del borde, porque ese pedazo se ve en la placa anterior."""
    e = PUENTE if entra else 0
    if len(fs) >= 2:
        m = w // 2
        return (foto_div(fs[0], x - e, y, m - 4 + e, h) + foto_div(fs[1], x + m + 4, y, w - m - 4, h)
                + f'<div class="panel" style="top:{y}px;height:{h}px;left:{x + m - 4}px;width:8px;right:auto;background:{filete}"></div>')
    return foto_div(fs[0], x - e, y, w + e, h) if fs else ""


def slide_html(s, i, n, pal, fotos, seccion, entra=False, sale=None):
    L = s.get("layout", "texto")
    fs = [fotos[k] for k in (s["foto"] if isinstance(s.get("foto"), list) else [s.get("foto")])
          if isinstance(k, int) and k < len(fotos) and fotos[k]]
    f = fs[0] if fs else None
    tit, txt, nota = sin_punto(s.get("titulo", "")), sin_punto(s.get("texto", "")), sin_punto(s.get("nota", ""))
    out, fondo, tx, num = [], pal["fondo"], pal["txt"], True
    rayas = '<span class="rayas" style="font-size:44px">' + "".join(f'<i style="background:{c}"></i>' for c in pal["rayas"]) + "</span>"
    bajada = f'<div class="bajada">{html.escape(seccion)}</div>{rayas}<br>'
    if L == "portada":
        # la foto queda entera arriba; el zócalo va en la franja, sin tapar nada de la foto
        if len(fs) >= 2:  # portada doble: dos fotos lado a lado, con un filete del color de la franja
            out.append(foto_div(fs[0], 0, 0, W // 2 - 4, 800))
            out.append(foto_div(fs[1], W // 2 + 4, 0, W // 2 - 4, 800))
            out.append(f'<div class="panel" style="top:0;height:800px;left:{W//2-4}px;width:8px;background:{pal["fondo"]}"></div>')
        else:
            out.append(foto_div(f, 0, 0, W, 800))
        out.append(f'<div class="panel" style="top:800px;bottom:0;background:{pal["fondo"]}"></div>')
        partes = [p.strip() for p in tit.split("|")]
        kick = f'<div class="bajada">{html.escape(partes[0] if len(partes) > 1 else seccion)}</div>{rayas}<br>'
        out.append(caja("zocalo", 56, 830, 900, 350, 96, kick + zocalo(partes[-1], pal), v="start"))
        if txt:
            out.append(caja("txt", 56, 1196, 640, 110, 32, marcado(txt), v="center"))
        out.append(f'<img class="logo" src="{logo(pal["fondo"])}" style="right:56px;bottom:52px;height:92px">')
        num = False
    elif L == "foto_arriba":
        out.append(fotos_area(fs, 0, 0, W, 700, pal["fondo"], entra))
        out.append(caja("zocalo", 56, 470, 900, 360, 76, bajada + zocalo(tit, pal), v="end"))
        out.append(caja("txt", 56, 870, 900, 410, 46, marcado(txt), v="center"))
    elif L == "foto_abajo":
        fondo, tx = pal["claro"], "#0D0D0D"
        out.append(caja("zocalo", 56, 60, 900, 330, 92, bajada + zocalo(tit, pal, barra=pal["fondo"], txt="#fff"), v="end"))
        out.append(caja("txt", 56, 410, 900, 300, 46, marcado(txt), v="center"))
        out.append(foto_div(f, 0, 740, W, H - 740))
        if nota:
            out.append(f'<div class="nota" style="left:56px;bottom:64px;width:700px">'
                       f'<div class="t" style="font-size:38px">{marcado(nota)}</div></div>')
    elif L == "texto":
        dy = 150 if len(fs) >= 2 else 0  # con dos fotos, la zona de fotos es más alta para que entren enteras
        out.append(fotos_area(fs, 0, 0, W, 540 + dy, pal["fondo"], entra))
        out.append(caja("zocalo", 56, 330 + dy, 900, 330, 100 if dy else 110, bajada + zocalo(tit, pal), v="end"))
        out.append(caja("txt", 56, 690 + dy, 900, 230 - dy // 2, 44 if dy else 46, marcado(txt), v="center"))
        if nota:
            out.append(f'<div class="nota" style="left:56px;top:{950 + dy // 2 + 10}px;width:968px">'
                       f'<div class="t" style="font-size:40px">{marcado(nota)}</div></div>')
    elif L == "titular":  # foto grande y el título solo, sin más texto
        out.append(fotos_area(fs, 0, 0, W, 880, pal["fondo"], entra))
        out.append(caja("zocalo", 56, 920, 900, 360, 104, bajada + zocalo(tit, pal), v="start"))
    elif L == "cronologia":
        # la historia en orden: fecha en barra + texto; a la derecha, fichas con la foto de cada uno
        out.append(caja("zocalo", 56, 60, 900, 170, 72, bajada + zocalo(tit, pal), v="end"))
        hitos = s.get("hitos", [])
        y0, alto = 270, (1290 - 270) // max(len(hitos), 1)
        for k, hi in enumerate(hitos):
            yy = y0 + k * alto
            fecha = html.escape(hi.get("fecha", ""))
            cuerpo = (f'<span class="fecha">{fecha}</span><br>{marcado(sin_punto(hi.get("texto", "")))}')
            ancho = 640 if hi.get("ficha") is not None else 900
            out.append(caja("txt crono", 56, yy, ancho, alto - 24, 36, cuerpo, v="center"))
            if hi.get("ficha") is not None and hi["ficha"] < len(fotos) and fotos[hi["ficha"]]:
                fy_ = yy + (alto - 24 - 300) // 2
                out.append(f'<div class="ficha" style="left:744px;top:{fy_}px">'
                           + foto_div(fotos[hi["ficha"]], 0, 0, 280, 250).replace('position:absolute', '')
                           + f'<div class="ficha-nombre">{html.escape(hi.get("nombre", ""))}</div></div>')
    elif L == "cierre":
        fondo, tx = pal["suave"], pal["fondo"]
        out.append(fotos_area(fs, 0, 0, W, 560, pal["suave"], entra))
        out.append(caja("zocalo", 56, 520, 900, 330, 110, zocalo(tit, pal, barra=pal["fondo"], txt="#fff"), v="start"))
        out.append(caja("txt", 56, 870, 900, 170, 50, marcado(txt), v="start"))
        out.append(f'<div class="panel" style="top:1080px;bottom:0;background:{pal["fondo"]}"></div>')
        out.append(f'<img class="logo" src="{logo(pal["fondo"])}" style="left:50%;transform:translateX(-50%);bottom:70px;height:120px">')
        num = False
    if sale:  # pedazo de la foto de la placa siguiente: misma foto, mismo tamaño, corrida una placa
        fs2, y2, h2, w2 = sale
        out.append(foto_div(fs2, W - PUENTE, y2, w2 + PUENTE, h2))
    if num:
        out.append(f'<div class="num" style="right:{56 + (PUENTE if sale else 0)}px">{i:02d}/{n:02d}</div>')
    out.append(P.chiches_html(s.get("chiches", [])))
    var = f"--fondo:{fondo};--tx:{tx};--marca:{pal['marca']};--marca-tx:{pal['marca_tx']};--acento:{pal['acento']}"
    return (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{P.GOOGLE}">'
            f'<link rel="stylesheet" href="{MONO}"><style>{P.css_fuentes()}{CSS}</style></head><body style="{var}">'
            + "".join(out) + P.AJUSTE + "</body></html>")


def armar(arte, fotos, out, n_carr, chrome):
    pal = PALETAS.get(arte.get("paleta", "serio"), PALETAS["serio"])
    slides = arte["slides"]
    seccion = arte.get("seccion", "Soda")
    hechos = 0
    def primera(s):
        ids = s["foto"] if isinstance(s.get("foto"), list) else [s.get("foto")]
        fs = [fotos[k] for k in ids if isinstance(k, int) and k < len(fotos) and fotos[k]]
        return fs[0] if fs else None
    for i, s in enumerate(slides, 1):
        sale = None
        if i < len(slides) and primera(slides[i]) is not None:
            y2, h2, w2 = area_fotos(slides[i])
            sale = (primera(slides[i]), y2, h2, w2)
        entra = i > 1 and primera(s) is not None
        h = out / f"c{n_carr}-placa{i}.html"
        h.write_text(slide_html(s, i, len(slides), pal, fotos, seccion, entra, sale), encoding="utf-8")
        if chrome:
            hechos += P.capturar(chrome, h, out / f"c{n_carr}-placa{i}.png")
    return hechos
