#!/usr/bin/env python3
"""Control de fotos de los carruseles de Soda (las reglas de la redacción, en código).

Corre en el workflow después de arte_auto.py y antes de placas.py, sobre data/fotos/<id>.json.
Por cada carrusel en estilo "vertigo" lo FRENA si:
  1. alguna placa (incluidas portada y cierre) no tiene foto real (la cronología cuenta con las fichas de sus protagonistas);
  2. alguna foto usada tiene el lado corto por debajo de 1080 px;
  3. alguna foto tiene proporción de frame de video o miniatura (más ancha que 1.9:1, como 1024x512)
     o pesa sospechosamente poco para su tamaño (imagen reescalada o muy comprimida);
  4. la misma foto se repite en dos placas, salvo una sola repetición con otro encuadre (foco distinto);
  5. el carrusel tiene menos de 5 placas (portada, 3 interiores y cierre).
Un carrusel frenado queda marcado en el json con "frenado": [motivos legibles para un periodista];
placas.py no lo dibuja y el aviso lo nombra con su motivo. Si en una corrida posterior pasa, se saca la marca.

Las fichas de la cronología (retratos chicos de los protagonistas) quedan exentas de la regla de tamaño,
pero no de la de forma ni de la de existencia. El lado corto admite 2 px de tolerancia (los 16:9 de 1920x1080
se guardan a veces como 1920x1079).

Uso:
    python3 scripts/control_arte.py [edicion.json]
    python3 scripts/control_arte.py --arte arte.json    # solo revisa un arte suelto y lo informa, sin escribir
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placas import tam_imagen  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
MIN_LADO = 1080          # lado corto mínimo de una foto usada en una placa
TOLERANCIA = 2           # px
MAX_PROPORCION = 1.9     # más ancha que esto es un frame de video o una miniatura
MIN_BYTES_POR_PX = 0.05  # por debajo, la foto está reescalada o aplastada por compresión
PLACAS = 5


def problema_foto(ruta, ficha=False):
    """Motivo (texto para un periodista) por el que una foto no sirve, o None si sirve."""
    p = Path(ruta)
    if not p.exists():
        return "el archivo de la foto no existe"
    try:
        t = tam_imagen(p)
    except Exception:
        t = None
    if not t:
        return "el archivo no es una imagen legible"
    w, h = t
    if max(w, h) / max(1, min(w, h)) > MAX_PROPORCION:
        return f"tiene forma de frame de video o miniatura ({w}x{h} px)"
    if not ficha and min(w, h) < MIN_LADO - TOLERANCIA:
        return f"es de baja resolución ({w}x{h} px; hacen falta {MIN_LADO} px de lado corto)"
    if p.stat().st_size / (w * h) < MIN_BYTES_POR_PX:
        return f"pesa muy poco para su tamaño ({w}x{h} px, {p.stat().st_size // 1024} KB): parece reescalada o muy comprimida"
    return None


def _huella(ruta):
    p = Path(ruta)
    return hashlib.sha1(p.read_bytes()).hexdigest() if p.exists() else str(ruta)


def usos(slide):
    """[(índice de foto, es_ficha)] que usa una placa."""
    u = []
    if isinstance(slide.get("foto"), int):
        u.append((slide["foto"], False))
    for h in slide.get("hitos") or []:
        if isinstance(h.get("ficha"), int):
            u.append((h["ficha"], True))
    return u


def revisar(arte, raiz=RAIZ):
    """Lista de motivos por los que el carrusel (un dict de data/fotos) no puede salir. Vacía si pasa."""
    fotos = arte.get("fotos") or []
    slides = arte.get("slides") or []
    motivos = []
    sin_foto, vistas = [], {}
    if len(slides) < PLACAS:
        motivos.append(f"Tiene solo {len(slides)} placas y hacen falta {PLACAS}")
    for n, s in enumerate(slides, 1):
        validas = [(k, f) for k, f in usos(s) if 0 <= k < len(fotos)]
        if not validas:
            sin_foto.append(n)
            continue
        for k, ficha in validas:
            ruta = raiz / fotos[k].get("archivo", "")
            m = problema_foto(ruta, ficha)
            if m:
                motivos.append(f"La foto de la placa {n} {m}")
            h = _huella(ruta)
            foco = fotos[k].get("foco") or [0.5, 0.5]
            previos = vistas.setdefault(h, [])
            if previos and previos[-1][0] != n:
                # Se admite repetir una foto una sola vez y con otro encuadre (foco distinto)
                distinto = abs(previos[0][1][0] - foco[0]) >= 0.2 or abs(previos[0][1][1] - foco[1]) >= 0.2
                if len(previos) >= 2 or not distinto:
                    motivos.append(f"Las placas {previos[0][0]} y {n} usan la misma foto" + ("" if len(previos) < 2 else " (más de dos veces)")
                                   + ("" if distinto else " con el mismo encuadre"))
            if not previos or previos[-1][0] != n:
                previos.append((n, foco))
    if sin_foto:
        lista = ", ".join(map(str, sin_foto[:-1])) + (" y " if len(sin_foto) > 1 else "") + str(sin_foto[-1])
        plural = "las placas" if len(sin_foto) > 1 else "la placa"
        motivos.insert(0, f"Faltan {len(sin_foto)} fotos en alta: {plural} {lista} no {'tienen' if len(sin_foto) > 1 else 'tiene'} foto")
    return list(dict.fromkeys(motivos))


def main(args):
    if args and args[0] == "--arte":
        arte = json.loads(Path(args[1]).read_text(encoding="utf-8"))
        for tid, a in arte.items():
            m = revisar(a)
            print(f"{tid}: " + ("OK" if not m else "FRENADO"))
            for x in m:
                print(f"   - {x}")
        return 0
    archivo = Path(args[0]) if args else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    fj = RAIZ / "data" / "fotos" / f"{eid}.json"
    arte = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:5]
    cambio = False
    for t in temas:
        a = arte.get(t["id"])
        if isinstance(a, list) or (isinstance(a, dict) and a.get("estilo") != "vertigo"):
            continue  # otros estilos no pasan por acá
        if not a:
            motivos = ["No se armó el arte del carrusel: no hay fotos"]
            arte[t["id"]] = a = {"estilo": "vertigo", "fotos": [], "slides": []}
        else:
            motivos = revisar(a)
        if motivos:
            if a.get("frenado") != motivos:
                a["frenado"] = motivos
                cambio = True
            print(f"{t['id']}: FRENADO")
            for m in motivos:
                print(f"   - {m}")
        else:
            if "frenado" in a:
                del a["frenado"]
                cambio = True
            print(f"{t['id']}: OK")
    if cambio:
        fj.parent.mkdir(parents=True, exist_ok=True)
        fj.write_text(json.dumps(arte, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
