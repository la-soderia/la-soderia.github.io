#!/usr/bin/env python3
"""Prepara el aviso de carruseles de una edición, sin credenciales.

Copia los PNG de salida/carruseles/<id>/ a carruseles/<id>/ (quedan en el repo)
y escribe salida/aviso_titulo.txt y salida/aviso_cuerpo.md. El workflow los
publica como issue con el token propio de Actions, y GitHub manda el mail de aviso.

El aviso solo sale cuando existe la verificación independiente (data/verificacion/<id>.json, ver
verificacion.py). Van las placas de los carruseles con estado "ok" que además no frenó control_arte.py; los
demás se nombran al principio con su motivo ("No salió: faltan 3 fotos en alta"). Si no queda ninguno, el aviso lo dice
así y no lleva placas. Si todavía no hay verificación dice "No salió nada: falta la verificación independiente",
sin placas y sin registrar la edición como enviada (cuando llegue la verificación, el aviso sale normal).

Uso: python3 scripts/aviso_carruseles.py [edicion.json] [--forzar] [--borrador]
  --borrador  solo copia las placas dibujadas a carruseles/<id>/borrador/ para que las mire el verificador; sin aviso.
Sale con código 0 e imprime "NADA" si la edición ya se avisó.
"""
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enviar_carruseles import DIAS, fecha_hora, limpiar, slug  # noqa: E402
from verificacion import leer as leer_verificacion  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "data" / "carruseles_enviados.json"
SALEN = 3  # carruseles que salen en el aviso (de las 5 ideas, los 3 primeros ok)
RAW = "https://raw.githubusercontent.com/la-soderia/la-soderia.github.io/main/carruseles"


def vista(png, jpg):
    """Versión liviana de la placa para que el mail la muestre rápido; el PNG original queda para bajar."""
    from PIL import Image
    with Image.open(png) as im:
        im = im.convert("RGB")
        im.resize((540, round(im.height * 540 / im.width)), Image.LANCZOS).save(jpg, quality=82)


def borrador(ed, eid):
    """Copia las placas de salida/carruseles/<id>/ a carruseles/<id>/borrador/ (con nombre c<n>-placa<k>.png)."""
    origen = RAIZ / "salida" / "carruseles" / eid
    destino = RAIZ / "carruseles" / eid / "borrador"
    shutil.rmtree(destino, ignore_errors=True)
    n = 0
    for p in sorted(origen.glob("c*-placa*.png")):
        destino.mkdir(parents=True, exist_ok=True)
        shutil.copy(p, destino / p.name)
        n += 1
    print(f"BORRADOR {eid}: {n} placas en carruseles/{eid}/borrador/")
    return 0


def main(args):
    forzar = "--forzar" in args
    pos = [a for a in args if not a.startswith("--")]
    archivo = Path(pos[0]) if pos else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    if "--borrador" in args:
        return borrador(ed, eid)
    enviados = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else []
    if eid in enviados and not forzar:
        print("NADA")
        return 0
    fj = RAIZ / "data" / "fotos" / f"{eid}.json"
    fotos_ed = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
    origen = RAIZ / "salida" / "carruseles" / eid
    destino = RAIZ / "carruseles" / eid
    destino.mkdir(parents=True, exist_ok=True)
    for viejo in list(destino.glob("*.png")) + list(destino.glob("*.jpg")) + list(destino.glob("*.zip")):
        viejo.unlink()  # sin restos de una corrida anterior
    dia, hora = fecha_hora(ed)
    titulo = os.environ.get("AVISO_TITULO") or ed.get("titulo_aviso") or f"Carruseles de las {hora} h · {DIAS[dia.weekday()]} {dia.day}/{dia.month}"
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:5]
    ver = leer_verificacion(eid)
    veredictos = (ver or {}).get("carruseles") or {}
    # Hay hasta 5 ideas por prioridad; salen las 3 primeras con estado "ok" y sin frenos (fotos o control de precisión).
    ok, motivos_de = [], {}
    for n, t in enumerate(temas, 1):
        arte = fotos_ed.get(t.get("id"))
        motivos = list((arte.get("frenado") or []) if isinstance(arte, dict) else [])
        motivos += list((ed.get("frenados_control") or {}).get(t.get("id"), []))
        v = veredictos.get(t.get("id")) if ver else None
        if ver and not isinstance(v, dict):
            motivos.append("el verificador no dio veredicto sobre este carrusel")
        elif isinstance(v, dict) and v.get("estado") != "ok":
            motivos += [limpiar(m) for m in v.get("motivos") or []] or ["el verificador lo frenó"]
        motivos_de[t.get("id")] = motivos
        if ver and not motivos:
            ok.append(t)
    sale = ok[:SALEN]
    esperados = min(SALEN, len(temas)) if ed.get("pedido") else SALEN  # un pedido del sitio trae un solo carrusel
    descartadas = len(temas) - len(sale)
    md = []
    if not ver:
        titulo += " · No salió nada"
        md.append(f"@la-soderia, **No salió nada: falta la verificación independiente.** La edición `{eid}` tiene los carruseles armados pero todavía no los chequeó el verificador, "
                  "así que no se mandan placas. Cuando llegue la verificación, el aviso sale solo.\n")
        temas, descartadas = [], 0
    else:
        if not sale:
            titulo += " · No salió ninguno"
            md.append(f"@la-soderia, **No salió ningún carrusel de la edición `{eid}`.** Ninguno pasó el control. Sin placas.\n")
        else:
            md.append(f"@la-soderia, placas de la edición `{eid}`. Para bajar un PNG, tocalo y guardalo.\n")
        if len(sale) < esperados:  # solo acá se explica por qué faltan
            md.append("**El motivo.**\n" if ed.get("pedido") else f"**Faltan {SALEN - len(sale)} carruseles para llegar a {SALEN}.** Se frenaron estos:\n")
            for t in temas:
                if t not in sale and motivos_de[t.get("id")]:
                    md.append(f"- **No salió: {limpiar(t.get('titulo', ''))}.** " + "; ".join(m.rstrip(".") for m in motivos_de[t.get("id")]) + ".")
            md.append("")
        for x in ed.get("correcciones_no_aplicadas") or []:
            md.append(f"Ojo, una corrección del verificador no se pudo aplicar ({x}); revisar esa placa.\n")
        temas = sale
    total = 0
    for t in temas:
        n = 1 + [x.get("id") for x in ed.get("temas", []) if (x.get("idea_carrusel") or {}).get("portada")][:5].index(t.get("id"))
        ic = t["idea_carrusel"]
        tit = t.get("titulo", f"Tema {n}")
        s = slug(tit)
        pngs = sorted(origen.glob(f"c{n}-placa*.png"), key=lambda p: int(re.search(r"placa(\d+)", p.name).group(1)))
        md.append(f"\n---\n## {n}. {tit}\n")
        imgs = []
        for p in pngs:
            m = re.search(r"placa(\d+)", p.name).group(1)
            nombre = f"{n}-{s}-placa-{m}.png"
            shutil.copy(p, destino / nombre)
            v = int(time.time())  # evita que GitHub muestre una versión vieja guardada en caché
            mini = nombre[:-4] + ".jpg"
            vista(p, destino / mini)
            imgs.append(f'<a href="{RAW}/{eid}/{nombre}?v={v}"><img src="{RAW}/{eid}/{mini}?v={v}" width="270" alt="Placa {m}"></a>')
            total += 1
        md.append(" ".join(imgs) + "\n")
        paq = origen / f"c{n}-illustrator.zip"
        if paq.exists():  # paquete para Illustrator (estilo de Soda): script .jsx, fotos originales y logos
            znombre = f"{n}-{s}-illustrator.zip"
            shutil.copy(paq, destino / znombre)
            md.append(f"**[⬇ Paquete para Illustrator (.zip)]({RAW}/{eid}/{znombre}?v={int(time.time())})**\n")
        md.append(f"**Enfoque.** {limpiar(ic.get('enfoque', ''))}\n")
        cand = sorted((c for c in ic.get("portadas_candidatas") or [] if isinstance(c, dict) and c.get("texto")),
                      key=lambda c: -float(c.get("puntaje") or 0))
        elegida = re.sub(r"\s+", " ", str(ic.get("portada", "")).replace("*", "").replace("|", " ")).strip().lower()
        otras = [c for c in cand if re.sub(r"\s+", " ", str(c["texto"]).replace("*", "").replace("|", " ")).strip().lower() != elegida][:3]
        if otras:  # las que siguieron en el puntaje, por si la redacción prefiere otra
            md.append("**Otras portadas que quedaron cerca**\n\n" + "\n".join(
                f"- {limpiar(str(c['texto']).replace('*', '').replace('|', ' '))} ({str(round(float(c.get('puntaje') or 0), 1)).replace('.0', '').replace('.', ',')}/10)" for c in otras) + "\n")
        md.append(f"**Copy para el posteo (listo para pegar)**\n\n```\n{limpiar(ic.get('copy', ''))}\n```\n")
        chq = ic.get("a_chequear") or []
        if chq:
            md.append("**A chequear antes de publicar**\n\n" + "\n".join(f"- {limpiar(c)}" for c in chq) + "\n")
        fotos = fotos_ed.get(t.get("id"), [])
        fotos = fotos.get("fotos", []) if isinstance(fotos, dict) else fotos
        if fotos:
            md.append("**Fotos**\n\n" + "\n".join(
                f"- {f.get('que_muestra', '')}. {f.get('medio', '')}, {f.get('fecha', '')}. {f.get('nota_url', '')}" for f in fotos) + "\n")
        fu = t.get("fuentes") or []
        if fu:
            md.append("**Fuentes**\n\n" + "\n".join(f"- {f.get('medio', '')}: {f.get('url', '')}" for f in fu) + "\n")
    if total:
        import zipfile
        zname = f"Soda-carruseles-{eid}.zip"
        with zipfile.ZipFile(destino / zname, "w", zipfile.ZIP_STORED) as z:
            for f in sorted(destino.glob("*.png")):
                z.write(f, f.name)  # solo las placas; los paquetes de Illustrator van aparte
        md.insert(1, f"\n### [⬇ Descargar todas las placas juntas (.zip)]({RAW}/{eid}/{zname}?v={int(time.time())})\n")
        iconos = []
        for t in temas:
            a = fotos_ed.get(t.get("id"), {})
            for c in (a.get("chiches", []) if isinstance(a, dict) else []):
                if c.get("buscar"):
                    clave = re.sub(r"[^a-z0-9]+", "-", c["buscar"].lower()).strip("-") + f"-{c.get('n', 0)}"
                    mj = RAIZ / "carruseles" / "iconos" / f"{clave}.json"
                    if mj.exists():
                        d = json.loads(mj.read_text())
                        iconos.append(f"- {c['buscar']}: {d.get('autor') or 'autor sin dato'}, The Noun Project, {d.get('url')}")
        if iconos:
            md.append("\n---\n**Íconos (The Noun Project, piden atribución)**\n\n" + "\n".join(dict.fromkeys(iconos)) + "\n")
    if ver and sale and descartadas > 0:
        md.append(f"\n---\nSe descartaron {descartadas} ideas.\n")
    (RAIZ / "salida").mkdir(exist_ok=True)
    (RAIZ / "salida" / "aviso_titulo.txt").write_text(titulo)
    (RAIZ / "salida" / "aviso_cuerpo.md").write_text("\n".join(md))
    if ver and eid not in enviados:  # sin verificación no se registra: cuando llegue, el aviso sale normal
        enviados.append(eid)
        REGISTRO.write_text(json.dumps(enviados, ensure_ascii=False, indent=1) + "\n")
    print(f"LISTO {titulo} ({total} placas)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
