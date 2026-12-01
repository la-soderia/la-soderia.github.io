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


def main(a):
    ed_path, tema_id, salida = Path(a[0]), a[1], Path(a[2])
    originales = Path(a[a.index("--originales") + 1]) if "--originales" in a else None
    ed = json.loads(ed_path.read_text(encoding="utf-8"))
    eid = ed.get("id") or ed_path.stem
    arte = json.loads((RAIZ / "data" / "fotos" / f"{eid}.json").read_text(encoding="utf-8"))[tema_id]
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
        shutil.copy(lg, salida / "logos" / lg.name)
    ref_dir = RAIZ / "carruseles" / eid
    placas = []
    for i, s in enumerate(arte["slides"], 1):
        ref = next(iter(sorted(ref_dir.glob(f"*-placa-{i}.png"))), None)
        if ref:
            shutil.copy(ref, salida / "referencia" / f"placa-{i}.png")
        entra = i > 1 and bool(s.get("foto") is not None)
        placas.append(dict(referencia=f"placa-{i}.png", elementos=elementos(s, pal, fotos, arte.get("seccion", "Soda"), entra)))
    nombre_ai = f"Carrusel Soda - {ed['temas'][0]['titulo'][:60] if ed.get('temas') else eid}.ai".replace("/", "-")
    datos = dict(salida=nombre_ai, placas=placas)
    runtime = (RAIZ / "plantillas" / "illustrator" / "runtime.jsx").read_text(encoding="utf-8")
    jsx = "﻿// Datos del carrusel (generados por el motor de Soda)\nvar DATOS = " + json.dumps(datos, ensure_ascii=False, indent=1) + ";\n\n" + runtime
    (salida / "EJECUTAR ESTE SCRIPT - Carrusel Soda.jsx").write_text(jsx, encoding="utf-8")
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
        "Las fotos de la carpeta imagenes/ son los originales en la mayor resolución disponible.\n"
        "En FOTOS.txt está de dónde sale cada una.\n", encoding="utf-8")
    print(f"Paquete listo en {salida}")


if __name__ == "__main__":
    main(sys.argv[1:])
