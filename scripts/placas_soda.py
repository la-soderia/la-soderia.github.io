#!/usr/bin/env python3
"""Placas con el estilo editorial pedido por la redacción (referencia: carrusel de A1000)
y la marca Soda (manual de marca: paleta, Right Grotesk y logo según el fondo).

Se usa cuando el arte del carrusel (data/fotos/<id>.json) trae "estilo": "editorial" y una lista
"slides". Cada slide:
  {"layout": portada|foto_arriba|foto_abajo|foto_completa|texto|cierre,
   "titulo": "...", "texto": "...", "globo": "...", "foto": n (índice en "fotos"), "chiches": [...]}
*asteriscos* = resaltado (marcador). Los puntos finales se sacan solos.
"""
import html
import re
from pathlib import Path

import placas as P

LOGOS = P.RAIZ / "plantillas" / "logos"

PALETAS = {
    # fuerte = fondo de las placas de color; marcador = resaltado; oscuro = paneles; claro = paneles claros
    "rojo":     dict(fuerte="#D8230B", txt_fuerte="#FFFFFF", marcador="#F9B233", oscuro="#144488", claro="#FFFFFF"),
    "amarillo": dict(fuerte="#F9B233", txt_fuerte="#144488", marcador="#144488", oscuro="#144488", claro="#FFFFFF"),
    "azul":     dict(fuerte="#0A7DC8", txt_fuerte="#FFFFFF", marcador="#F9B233", oscuro="#144488", claro="#FFFFFF"),
    "naranja":  dict(fuerte="#E65019", txt_fuerte="#FFFFFF", marcador="#F9B233", oscuro="#144488", claro="#FFFFFF"),
    "celeste":  dict(fuerte="#BCE3F9", txt_fuerte="#144488", marcador="#F9B233", oscuro="#0A7DC8", claro="#FFFFFF"),
    "rosa":     dict(fuerte="#F4B2B0", txt_fuerte="#144488", marcador="#D8230B", oscuro="#4D5B59", claro="#FFFFFF"),
}


def sin_punto(t):
    t = str(t or "").strip()
    return re.sub(r"(?<!\.)\.(\**)$", r"\1", t)  # saca el punto final (no los puntos suspensivos)


def marcado(t):
    partes = str(t).split("*")
    out = []
    for i, p in enumerate(partes):
        e = html.escape(p)
        out.append(f'<mark>{e}</mark>' if i % 2 and e.strip() else e)
    return "".join(out)


def logo(fondo):
    clave = {"#000000": "negro", "#1d1d1d": "negro", "#ffffff": "blanco"}.get(fondo.lower(), fondo.lower().lstrip("#"))
    f = LOGOS / f"logo-sobre-{clave}.svg"
    if not f.exists():
        f = LOGOS / "logo-sobre-negro.svg"
    return f.resolve().as_uri()


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{position:relative;background:var(--fondo);font-family:'RG Medium','Archivo Narrow',sans-serif;color:var(--tx)}
.foto{position:absolute;background-size:cover;background-repeat:no-repeat}
.bn{filter:grayscale(1) contrast(1.1)}
.panel{position:absolute;left:0;right:0}
.caja{position:absolute;display:flex;flex-direction:column}
.t{width:100%}
.tit .t{font-family:'RG CompactBlack','Archivo Black',sans-serif;line-height:.98;letter-spacing:-.5px}
.txt .t{line-height:1.22}
.txt .t b,.txt mark{font-family:'RG CompactBlack','Archivo Black',sans-serif}
mark{background:var(--marca);color:var(--marca-tx);padding:0 .14em;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.tit mark{padding:0 .08em}
.tag,.num{position:absolute;bottom:52px;font-family:'RG Medium','Archivo Narrow',sans-serif;font-size:26px;letter-spacing:1px;
  text-transform:uppercase;background:#fff;color:#000;padding:6px 14px 3px;border:2px solid #000}
.tag{left:60px}.num{right:60px}
.globo{position:absolute;background:var(--gl-bg);color:var(--gl-tx);padding:26px 30px}
.globo .t{line-height:1.18}
.cola{position:absolute;width:0;height:0}
.logo{position:absolute;height:92px}
.capa{position:absolute;left:0;top:0;width:1080px;height:1350px}
.icono{position:absolute}
.sello{position:absolute;padding:6px 22px 2px;border:7px solid var(--sello);border-radius:10px;color:var(--sello);
  font-family:'RG CompactBlack','Archivo Black',sans-serif;text-transform:uppercase;line-height:1.05}
"""


def caja(cls, x, y, w, h, tam, contenido, alin="left", v="start", extra=""):
    just = {"start": "flex-start", "center": "center", "end": "flex-end"}[v]
    return (f'<div class="caja {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;justify-content:{just};{extra}">'
            f'<div class="t" style="font-size:{tam}px;text-align:{alin}">{contenido}</div></div>')


def foto_div(f, x, y, w, h, extra=""):
    if not f:
        return ""
    fx, fy = f.get("foco", [0.5, 0.5])
    cls = "foto" + ("" if f.get("color", True) else " bn")
    return (f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
            f'background-image:url(\'{f["uri"]}\');background-position:{fx*100:.0f}% {fy*100:.0f}%;{extra}"></div>')


def cola(x, y, ancho, alto, color, hacia="arriba"):
    # triángulo del globo de diálogo
    if hacia == "arriba":
        pts = f"0 100%, 100% 100%, 15% 0"
    else:
        pts = f"0 0, 100% 0, 15% 100%"
    return (f'<div class="cola" style="left:{x}px;top:{y}px;width:{ancho}px;height:{alto}px;background:{color};'
            f'clip-path:polygon({pts})"></div>')


def slide_html(s, i, n, pal, fotos, seccion):
    L = s.get("layout", "texto")
    f = fotos[s["foto"]] if isinstance(s.get("foto"), int) and s["foto"] < len(fotos) else None
    tit, txt, glo = sin_punto(s.get("titulo", "")), sin_punto(s.get("texto", "")), sin_punto(s.get("globo", ""))
    out, fondo = [], pal["claro"]
    var = {"tx": "#000", "marca": pal["marcador"], "marca-tx": pal["oscuro"] if pal["marcador"] != pal["oscuro"] else "#fff",
           "gl-bg": pal["oscuro"], "gl-tx": "#fff", "sello": "#D8230B"}
    pie = True
    if L == "portada":
        fondo = pal["fuerte"]
        var.update(tx=pal["txt_fuerte"])
        out.append(foto_div(f, 0, 600, W, H - 600))
        out.append('<div class="panel" style="top:1050px;bottom:0;background:linear-gradient(transparent,rgba(0,0,0,.55))"></div>')
        # título: primera línea en caja oscura, el resto sobre el color (como la portada de A1000)
        lineas = tit.split("|")
        top = f'<span style="background:{pal["oscuro"]};color:#fff;padding:0 .12em">{marcado(lineas[0].strip())}</span>'
        resto = ("<br>" + marcado(lineas[1].strip())) if len(lineas) > 1 else ""
        out.append(caja("tit", 60, 60, 960, 520, 150, top + resto, v="end"))
        out.append(f'<img class="logo" src="{logo("#000000")}" style="right:60px;bottom:52px">')
        pie = False
    elif L == "foto_arriba":
        fondo = pal["oscuro"]
        var.update(tx="#fff", marca=pal["marcador"], **{"marca-tx": pal["oscuro"]})
        out.append(foto_div(f, 0, 0, W, 690))
        out.append(cola(120, 600, 150, 92, fondo, "arriba"))
        if tit:
            out.append(caja("tit", 60, 730, 960, 250, 84, marcado(tit), v="end"))
        out.append(caja("txt", 60, 730 + (270 if tit else 0), 960, 470 - (270 if tit else 0), 46, marcado(txt)))
    elif L == "foto_abajo":
        fondo = pal["claro"]
        out.append(foto_div(f, 0, 690, W, H - 690))
        if tit:
            out.append(caja("tit", 60, 70, 960, 250, 110, marcado(tit), v="end"))
        out.append(caja("txt", 60, 70 + (275 if tit else 0), 960, 230, 46, marcado(txt)))
        if glo:
            var.update({"gl-bg": pal["fuerte"], "gl-tx": pal["txt_fuerte"]})
            out.append(cola(760, 700, 120, 90, pal["fuerte"], "abajo"))
            out.append(f'<div class="globo" style="left:470px;top:580px;width:560px">'
                       f'<div class="t" style="font-size:38px">{marcado(glo)}</div></div>')
    elif L == "foto_completa":
        out.append(foto_div(f, 0, 0, W, H))
        if tit:
            var.update(tx=pal["marcador"])
            out.append(caja("tit", 60, 80, 960, 420, 104, marcado(tit), extra="text-shadow:0 4px 18px rgba(0,0,0,.45)"))
        if txt:
            out.append(cola(330, 540, 140, 90, "#fff", "arriba"))
            out.append(f'<div class="globo" style="left:300px;top:625px;width:720px;background:#fff;color:#000;--marca:{pal["marcador"]};--marca-tx:{pal["oscuro"]}">'
                       f'<div class="t" style="font-size:40px">{marcado(txt)}</div></div>')
        fondo = "#000"
    elif L == "texto":
        fondo = pal["fuerte"]
        var.update(tx=pal["txt_fuerte"], marca=pal["oscuro"], **{"marca-tx": pal["fuerte"] if pal["txt_fuerte"] != "#FFFFFF" else "#fff"})
        out.append(caja("tit", 60, 80, 960, 420, 160, marcado(tit)))
        out.append(caja("txt", 300, 520, 720, 340, 48, marcado(txt), alin="right", v="center"))
        if glo:
            out.append(cola(330, 880, 150, 110, pal["oscuro"], "arriba"))
            out.append(f'<div class="globo" style="left:60px;top:985px;width:900px;--marca:{pal["marcador"]};--marca-tx:{pal["oscuro"]}">'
                       f'<div class="t" style="font-size:44px">{marcado(glo)}</div></div>')
    elif L == "cierre":
        fondo = pal["claro"]
        out.append(caja("tit", 60, 90, 960, 640, 160, marcado(tit), v="end"))
        out.append(caja("txt", 300, 790, 720, 190, 50, marcado(txt), alin="right", v="center"))
        out.append(f'<div class="panel" style="top:1010px;bottom:0;background:{pal["oscuro"]}"></div>')
        out.append(cola(150, 1010, 190, 150, fondo, "abajo"))
        out.append(f'<img class="logo" src="{logo(pal["oscuro"])}" style="right:60px;bottom:110px;height:110px">')
        pie = False
    if pie:
        out.append(f'<div class="tag">{html.escape(seccion)}</div><div class="num">{i}-{n}</div>')
    out.append(P.chiches_html(s.get("chiches", [])))
    vars_css = ";".join(f"--{k}:{v}" for k, v in var.items())
    return (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{P.GOOGLE}">'
            f'<style>{P.css_fuentes()}{CSS}</style></head><body style="--fondo:{fondo};{vars_css}">'
            + "".join(out) + P.AJUSTE + "</body></html>")


W, H = P.W, P.H


def armar(arte, fotos, out, n_carr, chrome):
    pal = PALETAS.get(arte.get("paleta", "rojo"), PALETAS["rojo"])
    slides = arte["slides"]
    seccion = arte.get("seccion", "Soda")
    hechos = 0
    for i, s in enumerate(slides, 1):
        h = out / f"c{n_carr}-placa{i}.html"
        h.write_text(slide_html(s, i, len(slides), pal, fotos, seccion), encoding="utf-8")
        if chrome:
            hechos += P.capturar(chrome, h, out / f"c{n_carr}-placa{i}.png")
    return hechos
