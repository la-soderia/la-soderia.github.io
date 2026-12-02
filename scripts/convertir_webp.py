#!/usr/bin/env python3
"""Convierte a .jpg las fotos .webp de una edición (data/fotos/<id>.json: fotos y banco), para que
exportar_illustrator.py las pueda empaquetar (Illustrator no abre webp). Chrome dibuja las placas con webp sin problema,
así que si no hay conversor disponible (dwebp, ImageMagick) se deja todo como está y se avisa.

Uso: python3 scripts/convertir_webp.py [edicion.json]
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def convertir(origen, destino):
    if shutil.which("dwebp"):
        cmd = ["dwebp", str(origen), "-o", str(destino.with_suffix(".png"))]
        if subprocess.run(cmd, capture_output=True).returncode == 0 and shutil.which("convert"):
            r = subprocess.run(["convert", str(destino.with_suffix(".png")), "-quality", "95", str(destino)], capture_output=True)
            destino.with_suffix(".png").unlink(missing_ok=True)
            return r.returncode == 0 and destino.exists()
        destino.with_suffix(".png").unlink(missing_ok=True)
    for exe in ("magick", "convert"):
        if shutil.which(exe):
            if subprocess.run([exe, str(origen), "-quality", "95", str(destino)], capture_output=True).returncode == 0 and destino.exists():
                return True
    if shutil.which("ffmpeg"):
        return subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(origen), "-q:v", "2", str(destino)], capture_output=True).returncode == 0
    return False


def main(args):
    archivo = Path(args[0]) if args else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    fj = RAIZ / "data" / "fotos" / f"{eid}.json"
    if not fj.exists():
        return 0
    arte = json.loads(fj.read_text(encoding="utf-8"))
    hechas = sin = 0
    for a in arte.values():
        if not isinstance(a, dict):
            continue
        for f in (a.get("fotos") or []) + (a.get("banco") or []):
            if str(f.get("archivo", "")).endswith(".webp"):
                o = RAIZ / f["archivo"]
                d = o.with_suffix(".jpg")
                if o.exists() and (d.exists() or convertir(o, d)):
                    f["archivo"] = str(d.relative_to(RAIZ))
                    hechas += 1
                else:
                    sin += 1
    if hechas:
        fj.write_text(json.dumps(arte, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"webp -> jpg: {hechas} convertidas" + (f", {sin} sin conversor (quedan en webp; Chrome las dibuja)" if sin else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
