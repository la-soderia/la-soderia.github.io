#!/usr/bin/env python3
"""Prepara el aviso de carruseles de una edición, sin credenciales.

Copia los PNG de salida/carruseles/<id>/ a carruseles/<id>/ (quedan en el repo)
y escribe salida/aviso_titulo.txt y salida/aviso_cuerpo.md. El workflow los
publica como issue con el token propio de Actions, y GitHub manda el mail de aviso.

Uso: python3 scripts/aviso_carruseles.py [edicion.json] [--forzar]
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

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "data" / "carruseles_enviados.json"
RAW = "https://raw.githubusercontent.com/la-soderia/la-soderia.github.io/main/carruseles"


def main(args):
    forzar = "--forzar" in args
    pos = [a for a in args if not a.startswith("--")]
    archivo = Path(pos[0]) if pos else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    enviados = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else []
    if eid in enviados and not forzar:
        print("NADA")
        return 0
    fj = RAIZ / "data" / "fotos" / f"{eid}.json"
    fotos_ed = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
    origen = RAIZ / "salida" / "carruseles" / eid
    destino = RAIZ / "carruseles" / eid
    destino.mkdir(parents=True, exist_ok=True)
    for viejo in list(destino.glob("*.png")) + list(destino.glob("*.zip")):
        viejo.unlink()  # sin restos de una corrida anterior
    dia, hora = fecha_hora(ed)
    titulo = os.environ.get("AVISO_TITULO") or ed.get("titulo_aviso") or f"Carruseles de las {hora} h · {DIAS[dia.weekday()]} {dia.day}/{dia.month}"
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:3]
    md = [f"@la-soderia, placas de la edición `{eid}`. Para bajar un PNG, tocalo y guardalo.\n"]
    total = 0
    for n, t in enumerate(temas, 1):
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
            imgs.append(f'<a href="{RAW}/{eid}/{nombre}?v={v}"><img src="{RAW}/{eid}/{nombre}?v={v}" width="270" alt="Placa {m}"></a>')
            total += 1
        md.append(" ".join(imgs) + "\n")
        paq = origen / f"c{n}-illustrator.zip"
        if paq.exists():  # paquete para Illustrator (estilo de Soda): script .jsx, fotos originales y logos
            znombre = f"{n}-{s}-illustrator.zip"
            shutil.copy(paq, destino / znombre)
            md.append(f"**[⬇ Paquete para Illustrator (.zip)]({RAW}/{eid}/{znombre}?v={int(time.time())})**\n")
        md.append(f"**Enfoque.** {limpiar(ic.get('enfoque', ''))}\n")
        md.append(f"**Copy para el posteo**\n\n> {limpiar(ic.get('copy', ''))}\n")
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
    if not total:
        print("NADA")
        return 0
    (RAIZ / "salida").mkdir(exist_ok=True)
    (RAIZ / "salida" / "aviso_titulo.txt").write_text(titulo)
    (RAIZ / "salida" / "aviso_cuerpo.md").write_text("\n".join(md))
    if eid not in enviados:
        enviados.append(eid)
        REGISTRO.write_text(json.dumps(enviados, ensure_ascii=False, indent=1) + "\n")
    print(f"LISTO {titulo} ({total} placas)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
