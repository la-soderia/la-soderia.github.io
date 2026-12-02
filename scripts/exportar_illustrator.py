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
V = dict(hueso="#F3F0EA", celeste="#0A7DC8", palido="#BCE3F9", tinta="#141414", blanco="#FFFFFF", negro="#0B0B0B")
LOGO_BLANCO, LOGO_NEGRO = "logo-sobre-negro.svg", "logo-sobre-blanco.svg"


def flechas_svg(color):
    m2 = (RAIZ / "plantillas" / "p01-mesa2.svg").read_text(encoding="utf-8")
    import re
    ps = [x for x in re.findall(r'<path transform="[^"]*" d="[^"]*"', m2) if "class=" not in x][1:]
    cuerpo = "".join(f'{x} fill="{color}"/>' for x in ps)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="884 1186 134 112">{cuerpo}</svg>'


def elementos_v(s, fotos, arte):
    L = s.get("layout", "texto")
    # Fondo de las placas de texto: celeste Soda, o negro para crímenes y femicidios (J, 2/12/2026)
    fondo = V["negro"] if arte.get("fondo") == "negro" else V["celeste"]
    ids = s["foto"] if isinstance(s.get("foto"), list) else [s.get("foto")]
    fs = [fotos[k] for k in ids if isinstance(k, int) and k < len(fotos)]
    out = []
    logo_alto = 58
    if not fs and L in ("portada", "titular", "cierre", "cifra"):  # sin foto: placa lisa del color de fondo
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=fondo))
    if L == "portada":
        alto_foto = s.get("foto_alto")  # foto solo arriba y el título sobre el fondo (para que no tape nada de la foto)
        if alto_foto:
            out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=fondo))
        if fs:
            out.append(foto(fs[0], 0, 0, W, alto_foto or H))
        if not alto_foto:
            out.append(dict(tipo="degrade", desde=35, opacidad=82))
        # logo blanco, o negro si la foto es clara arriba ("logo": "negro"); nunca de color
        out.append(dict(tipo="logo", archivo=LOGO_NEGRO if s.get("logo") == "negro" else LOGO_BLANCO, x=70, y=70, h=logo_alto))
        # Sin fecha en las placas (pedido de J, 2/12/2026): nunca se pone.
        y_et = (alto_foto + 50) if alto_foto else 880
        if arte.get("etiqueta"):
            out.append(dict(tipo="pastilla", texto=arte["etiqueta"], x=84, y=y_et, tam=30, color=V["blanco"], fondo=V["celeste"]))
        out.append(txt(70, y_et + 70, 800, H - (y_et + 70) - 50, S.sin_punto(s.get("titulo", "")), 118, V["blanco"], V["palido"], negra=True, mayus=True, inter=0.95))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=892, y=1192, h=100))
    elif L == "texto":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=fondo))
        lineas = [x.strip() for x in str(s.get("titulo", "")).split("|") if x.strip()]
        arriba = bool(s.get("foto_arriba") and fs)
        if arriba:  # foto a lo ancho arriba y el texto abajo (para textos largos)
            out.append(foto(fs[0], 0, 0, W, 470))
        y_tit = 530 if arriba else 90
        if lineas:
            out.append(txt(70, y_tit, 940, 96 * len(lineas) + 20, "\r".join(lineas), 96, V["palido"], V["palido"], negra=True, mayus=True, inter=0.96))
        y_txt = y_tit + 96 * len(lineas) + 50
        alto = (1170 if arriba or not fs else 720) - y_txt
        if not fs:  # sin foto: el texto más grande y centrado en la placa, sin hueco abajo
            out.append(txt(70, y_txt, 940, 1150 - y_txt, s.get("texto", ""), 60, V["blanco"], V["blanco"], v="center", inter=1.2, resaltado_negrita=True))
        else:
            out.append(txt(70, y_txt, 940, alto, s.get("texto", ""), 46, V["blanco"], V["blanco"], inter=1.22, resaltado_negrita=True))
        if fs and not arriba:
            out.append(foto(fs[0], 70, 740, 940, 430))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1250, h=48, centrado=True))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=892, y=1192, h=100))
    elif L == "cronologia":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=fondo))
        out.append(txt(70, 80, 940, 110, s.get("titulo", ""), 96, V["palido"], V["palido"], negra=True, mayus=True, inter=0.96))
        hitos = s.get("hitos", [])
        y0, alto = 230, (1170 - 230) // max(len(hitos), 1)
        for hi in hitos:
            con_ficha = hi.get("ficha") is not None and hi["ficha"] < len(fotos)
            ancho = 650 if con_ficha else 940
            out.append(txt(70, y0, ancho, 40, hi.get("fecha", ""), 30, V["palido"], V["palido"], negra=True, mayus=True))
            out.append(txt(70, y0 + 46, ancho, alto - 66, hi.get("texto", ""), 34, V["blanco"], V["blanco"], inter=1.2, resaltado_negrita=True))
            if con_ficha:
                f = foto(fotos[hi["ficha"]], 760, y0, 250, alto - 70); f["bn"] = True; out.append(f)
                out.append(txt(760, y0 + alto - 62, 250, 40, hi.get("nombre", ""), 28, V["palido"], V["palido"], negra=True, mayus=True))
            y0 += alto
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=892, y=1192, h=100))
    elif L == "titular":
        if fs:
            out.append(foto(fs[0], 0, 0, W, H))
        out.append(dict(tipo="degrade", desde=30, opacidad=88))
        out.append(txt(70, 820, 940, 420, s.get("titulo", ""), 100, V["blanco"], V["palido"], v="end", negra=True, mayus=True, inter=0.95))
        out.append(dict(tipo="flechas", archivo="flechas-blancas.svg", x=892, y=1192, h=100))
    elif L == "cifra":
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["celeste"]))
        if fs:
            f = foto(fs[0], 0, 0, W, H); f.update(multiplicar=True, bn=True); out.append(f)
        out.append(txt(40, 520, 1000, 300, s.get("titulo", ""), 250, V["blanco"], V["blanco"], v="end", negra=True, alin="center", inter=0.9))
        out.append(txt(90, 850, 900, 180, s.get("texto", ""), 44, V["blanco"], V["blanco"], alin="center", inter=1.2, resaltado_negrita=True))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1232, h=48, centrado=True))
    elif L == "cierre":
        if fs:
            out.append(foto(fs[0], 0, 0, W, H))
        if s.get("cita"):  # frase textual sobre la foto, sin caja
            out.append(dict(tipo="velo", color="#000000", opacidad=60))
            out.append(txt(80, 380, 920, 360, s.get("titulo", ""), 84, V["blanco"], V["palido"], v="end", negra=True, alin="center", inter=1.0))
            if s.get("texto"):
                out.append(txt(110, 770, 860, 260, s["texto"], 40, V["blanco"], V["palido"], alin="center", inter=1.22, resaltado_negrita=True))
            out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1160, h=80, centrado=True))
            return out
        if fs:
            out.append(dict(tipo="velo", color="#000000", opacidad=45))
        out.append(dict(tipo="rect", capa="TEXTOS", x=120, y=520, w=840, h=290, color=V["palido"], nombre="caja pregunta"))
        out.append(txt(150, 555, 780, 150, S.sin_punto(s.get("titulo", "")) if not str(s.get("titulo", "")).endswith("?") else s.get("titulo", ""),
                       50, V["tinta"], V["tinta"], v="center", negra=True, mayus=True, alin="center", inter=1.05))
        if s.get("texto"):
            out.append(txt(150, 715, 780, 70, "*" + S.sin_punto(s["texto"]).replace("*", "") + "*", 40, V["celeste"], V["celeste"],
                           v="center", alin="center", resaltado_negrita=True))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1160, h=80, centrado=True))
    return out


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
    ref_dir = RAIZ / "carruseles" / eid
    placas = []
    for i, s in enumerate(arte["slides"], 1):
        ref = next(iter(sorted(ref_dir.glob(f"*-placa-{i}.png"))), None)
        if "--referencias" in a:  # placas de referencia propias (por ejemplo, la maqueta del estilo nuevo)
            ref = next(iter(sorted(Path(a[a.index("--referencias") + 1]).glob(f"{i}-*.png"))), None)
        if ref:
            shutil.copy(ref, salida / "referencia" / f"placa-{i}.png")
        entra = i > 1 and bool(s.get("foto") is not None)
        els = elementos_v(s, fotos, arte) if vertigo else elementos(s, pal, fotos, arte.get("seccion", "Soda"), entra)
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
        "Las fotos de la carpeta imagenes/ son los originales en la mayor resolución disponible.\n"
        "En FOTOS.txt está de dónde sale cada una.\n", encoding="utf-8")
    print(f"Paquete listo en {salida}")


if __name__ == "__main__":
    main(sys.argv[1:])
