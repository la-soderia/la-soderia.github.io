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
        # Fondo celeste Soda pleno (J, 2/12/2026), para despegarse del gris claro de Vértigo
        out.append(dict(tipo="rect", x=0, y=0, w=W, h=H, color=V["celeste"]))
        lineas = [x.strip() for x in str(s.get("titulo", "")).split("|") if x.strip()]
        if lineas:
            out.append(txt(70, 90, 940, 96 * len(lineas) + 20, "\n".join(lineas), 96, V["palido"], V["palido"], negra=True, mayus=True, inter=0.96))
        y_txt = 90 + 96 * len(lineas) + 60
        alto = (720 if fs else 1180) - y_txt
        out.append(txt(70, y_txt, 940, alto, s.get("texto", ""), 46, V["blanco"], V["blanco"], inter=1.22, resaltado_negrita=True))
        if fs:
            out.append(foto(fs[0], 70, 740, 940, 430))
        out.append(dict(tipo="logo", archivo=LOGO_BLANCO, x=0, y=1250, h=48, centrado=True))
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
