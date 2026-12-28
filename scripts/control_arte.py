#!/usr/bin/env python3
"""Control de fotos de los carruseles de Soda (las reglas de la redacción, en código).

Corre en el workflow después de arte_auto.py y antes de placas.py, sobre data/fotos/<id>.json.
Por cada carrusel en estilo "vertigo" lo FRENA si:
  1. alguna placa (incluidas portada y cierre) no tiene foto real (la cronología cuenta con las fichas de sus protagonistas);
  2. alguna foto se agrandaría en su lugar de la placa: recortada al recuadro con "cover" (como la dibuja
     exportar_illustrator.py) la escala necesaria pasa de 1.1 ("la foto de la placa 2 se agrandaría 1.3 veces");
  3. alguna foto tiene proporción de frame de video o miniatura (más ancha que 1.9:1, como 1024x512)
     o pesa sospechosamente poco para su tamaño (imagen reescalada o muy comprimida);
  4. la misma foto se repite en dos placas, salvo una sola repetición con otro encuadre (foco distinto),
     y en todo el carrusel hay como mucho UNA placa que repite (3/12/2026: Ficha Limpia salió con dos escenas en
     cinco placas). "Misma foto" = misma escena aunque cambie el archivo, el tamaño o el recorte (huella_foto.py);
  6. el texto final de una placa (después del verificador) tiene notas internas o aclaraciones sobre las fotos
     ("Las fotos de Frigerio son de archivo", 3/12/2026) o un insulto (insultos.py, línea editorial de Soda);
  5. el carrusel tiene menos de 5 placas (portada, 3 interiores y cierre);
  7. más de la mitad de las placas muestran el mismo plano aunque sean fotos distintas (el mismo acto en otro segundo, o el
     funcionario en el atril en varias placas). Lo mide clasificar_fotos.planos con CLIP; sin CLIP esta regla no corre.
     Estudio de Corta del 14/12/2026: esos carruseles rinden 0,2 veces la mediana.
La portada sin cara o con el funcionario en el atril no frena: arte_auto.py ya elige otra si hay y, si no, la marca en
"que_muestra" ("PORTADA SIN CARA", "PORTADA CON EL FUNCIONARIO EN EL ATRIL") para que el verificador la cambie del banco.
Un carrusel frenado queda marcado en el json con "frenado": [motivos legibles para un periodista];
placas.py no lo dibuja y el aviso lo nombra con su motivo. Si en una corrida posterior pasa, se saca la marca.

Recuadros (medidas de elementos_v en exportar_illustrator.py, placa de 1080x1350; diseño del 2/12/2026, aprendido
del carrusel de Micaela tal como se publicó): todas las fotos van a sangre (1080x1350, o 1080 x foto_alto en la portada; en las placas de texto, si la foto no da,
va en una franja de 1080x620 abajo con "foto_franja");
fichas de la cronología 400x360. Escala máxima 1,1 donde la foto se ve limpia (portada, titular, cifra, cierre) y 1,5
donde va de fondo bajo velo oscuro y trama (texto, preguntas, cronología, cierre con cita) y en las fichas (que pueden
repetir la foto de la portada, como la ficha del condenado). Se leen .jpg, .png y .webp.

Uso:
    python3 scripts/control_arte.py [edicion.json]
    python3 scripts/control_arte.py --arte arte.json    # solo revisa un arte suelto y lo informa, sin escribir
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placas import tam_imagen as _tam_imagen  # noqa: E402
import struct  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ESCALA_MAX = 1.1         # una foto no puede agrandarse más que esto en su recuadro
ESCALA_FONDO = 1.5       # la foto de fondo de una placa de texto (velo oscuro y trama encima) y las fichas en blanco y negro
W, H = 1080, 1350        # la placa
CAJA_MIN = (940, 430)    # el recuadro más chico donde va una foto (texto con foto)
MAX_PROPORCION = 1.9     # más ancha que esto es un frame de video o una miniatura
MIN_BYTES_POR_PX = 0.05  # por debajo, la foto está reescalada o aplastada por compresión
PLACAS = 5


def tam_webp(b):
    """(ancho, alto) de un .webp leyendo la cabecera (VP8, VP8L o VP8X); None si no es un webp."""
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return None
    t = b[12:16]
    if t == b"VP8 ":
        w, h = struct.unpack("<HH", b[26:30])
        return w & 0x3FFF, h & 0x3FFF
    if t == b"VP8L":
        bits = int.from_bytes(b[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if t == b"VP8X":
        return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    return None


def tam_imagen(p):
    """(ancho, alto) de un .jpg, .png o .webp."""
    p = Path(p)
    t = tam_webp(p.read_bytes()[:40])
    return t or _tam_imagen(p)


def es_webp(b):
    return b[:4] == b"RIFF" and b[8:12] == b"WEBP"


def escala(tam, caja):
    """Cuánto hay que agrandar la foto (tam) para cubrir (cover) un recuadro (w, h)."""
    return max(caja[0] / tam[0], caja[1] / tam[1])


def caja_de(slide):
    """Recuadro (w, h) de la foto principal de una placa, según su layout (diseño del 2/12/2026: todo a sangre)."""
    L = slide.get("layout", "texto")
    if L in ("portada", "cierre"):
        return (W, slide.get("foto_alto") or H)
    if L in ("texto", "item", "promesa") and slide.get("foto_franja"):
        return (W, FRANJA)
    return (W, H)


def limite_de(slide):
    """Cuánto puede agrandarse la foto principal: 1,1 si se ve limpia (portada, titular, cifra, cierre);
    1,5 si va de fondo bajo el velo oscuro y la trama (texto, preguntas, cronología)."""
    L = slide.get("layout", "texto")
    if L in ("texto", "item", "promesa") and slide.get("foto_franja"):
        return ESCALA_MAX
    return ESCALA_FONDO if L in ("texto", "preguntas", "cronologia", "promesa", "chequeo", "servicio", "item") or (L == "cierre" and slide.get("cita")) else ESCALA_MAX


FRANJA = 620             # foto en franja de las placas de texto que no pueden ir a sangre
CAJA_FICHA = (340, 300)  # fichas de la cronología (las mismas de exportar_illustrator.py)


def cabe_en_alguna(tam):
    return escala(tam, (W, FRANJA)) <= ESCALA_MAX or escala(tam, (W, H)) <= ESCALA_FONDO


def plana(ruta):
    """Fracción de la imagen que es lisa (sin textura de foto). Las capturas de tuits y documentos y los logos dan 0,5 o
    más; las fotos reales, 0,4 o menos (medido con las fotos del 3/12/2026). None si no hay Pillow."""
    try:
        from PIL import Image, ImageFilter
        with Image.open(ruta) as im:
            g = im.convert("L")
            g.thumbnail((240, 240))
        mx, mn = list(g.filter(ImageFilter.MaxFilter(3)).getdata()), list(g.filter(ImageFilter.MinFilter(3)).getdata())
        lisa = sum(1 for a, b in zip(mx, mn) if a - b <= 3) / len(mx)
        # captura de un tuit con una foto adentro (3/12/2026, 15 h): 0,46 lisa pero 62% de blanco puro; las fotos reales
        # no pasan de 20% de blanco puro
        blanco = sum(1 for v in g.getdata() if v > 235) / len(mx)
        return max(lisa, MAX_PLANA) if (blanco >= 0.4 and lisa >= 0.3) else lisa
    except Exception:
        return None


MAX_PLANA = 0.55  # fotos reales con fondo liso llegan a 0,48 (Pettovello, 3/12); las capturas blancas las agarra el blanco puro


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
    if not ficha and not cabe_en_alguna((w, h)):
        return f"es demasiado chica ({w}x{h} px) para cualquier recuadro de las placas"
    lisa = plana(p)
    if lisa is not None and lisa >= MAX_PLANA:
        return "es una captura, un documento o un gráfico, no una foto (J: nada de capturas)"
    minimo = MIN_BYTES_POR_PX * (0.7 if p.suffix == ".webp" else 1)  # el webp comprime mejor
    if p.stat().st_size / (w * h) < minimo:
        return f"pesa muy poco para su tamaño ({w}x{h} px, {p.stat().st_size // 1024} KB): parece reescalada o muy comprimida"
    return None


NOTA_INTERNA = re.compile(r"pendiente|cuando se confirme|completar|\bTODO\b|fotos? (\w+ ){0,4}(es|son) de archivo|"
                          r"\((?:de|del) (?:la |el |los |las )?[A-ZÁÉÍÓÚ][\w ]+\)|en la foto de archivo", re.I)


def corregir_textos(arte):
    """Arregla en el lugar lo que tiene arreglo sin criterio (J: los controles corrigen, no solo frenan):
    "Capital Humano (de la Nación)" pasa a "Capital Humano de la Nación" y se borran las oraciones que aclaran fotos
    ("Las fotos de Frigerio son de archivo."). Devuelve True si cambió algo."""
    cambio = False
    for s in arte.get("slides") or []:
        for c in ("titulo", "texto", "volanta"):
            v = s.get(c)
            if not isinstance(v, str):
                continue
            n = re.sub(r" \(((?:de|del) (?:la |el |los |las )?[A-ZÁÉÍÓÚ][^()]{1,40})\)", r" \1", v)
            n = re.sub(r"\s*[^.]*\b(fotos?|im[aá]gen(es)?)\b[^.]*\bde archivo\b[^.]*\.?", "", n, flags=re.I).strip()
            if n != v:
                s[c] = n
                cambio = True
    return cambio


def _escenas(fotos, raiz):
    """Número de escena de cada foto del carrusel (la misma toma bajada de dos medios cuenta como una)."""
    from huella_foto import escenas
    return escenas([raiz / f.get("archivo", "") for f in fotos])


def usos(slide):
    """[(índice de foto, es_ficha, recuadro, escala máxima)] que usa una placa."""
    u = []
    if isinstance(slide.get("foto"), int):
        u.append((slide["foto"], False, caja_de(slide), limite_de(slide)))
    for h in slide.get("hitos") or []:
        if isinstance(h.get("ficha"), int):
            u.append((h["ficha"], True, CAJA_FICHA, ESCALA_FONDO))
    return u


def revisar(arte, raiz=RAIZ):
    """Lista de motivos por los que el carrusel (un dict de data/fotos) no puede salir. Vacía si pasa."""
    fotos = arte.get("fotos") or []
    slides = arte.get("slides") or []
    motivos = []
    sin_foto, vistas = [], {}
    escena = _escenas(fotos, raiz)
    repetidas = 0
    if len(slides) < PLACAS:
        motivos.append(f"Tiene solo {len(slides)} placas y hacen falta {PLACAS}")
    for n, s in enumerate(slides, 1):
        validas = [(k, f, c, lim) for k, f, c, lim in usos(s) if 0 <= k < len(fotos)]
        if not validas:
            sin_foto.append(n)
            continue
        for k, ficha, caja, lim in validas:
            ruta = raiz / fotos[k].get("archivo", "")
            m = problema_foto(ruta, ficha)
            if m:
                motivos.append(f"La foto de la placa {n} {m}")
            else:
                try:
                    t = tam_imagen(ruta)
                    e = escala(t, caja)
                    if e > lim:
                        motivos.append(f"La foto de la placa {n} se agrandaría {e:.1f} veces ({t[0]}x{t[1]} px en un recuadro de {caja[0]}x{caja[1]})".replace(".", ","))
                except Exception:
                    pass
            if ficha:  # la ficha del condenado puede repetir la foto de la portada (así se publicó Micaela)
                continue
            h = escena[k]
            foco = fotos[k].get("foco") or [0.5, 0.5]
            previos = vistas.setdefault(h, [])
            if previos and previos[-1][0] != n:
                # Se admite repetir una foto una sola vez y con otro encuadre (foco distinto)
                distinto = abs(previos[0][1][0] - foco[0]) >= 0.2 or abs(previos[0][1][1] - foco[1]) >= 0.2
                if len(previos) >= 2 or not distinto:
                    motivos.append(f"Las placas {previos[0][0]} y {n} usan la misma foto" + ("" if len(previos) < 2 else " (más de dos veces)")
                                   + ("" if distinto else " con el mismo encuadre"))
            if previos and previos[-1][0] != n:
                repetidas += 1
                if n - previos[-1][0] == 1:  # la chica de la curita en las placas 4 y 5 de vacunas (3/12/2026)
                    motivos.append(f"Las placas {previos[-1][0]} y {n}, seguidas, usan la misma foto")
            if not previos or previos[-1][0] != n:
                previos.append((n, foco))
    from insultos import buscar as insulto
    for n, s in enumerate(slides, 1):
        txt = " ".join(str(s.get(c) or "") for c in ("titulo", "texto", "volanta"))
        m = NOTA_INTERNA.search(txt)
        if m:
            motivos.append(f"La placa {n} tiene una nota interna («{m.group(0)}»): lo que no va publicado no va en la placa")
        m = insulto(txt)
        if m:
            motivos.append(f"La placa {n} tiene un insulto («{m}»): se informa y se deja mal parado con hechos, nunca se insulta")
    if repetidas > max(1, len(slides) // 5):  # una repetición cada 5 placas (la lista numerada larga, 14/12/2026)
        distintas = len({escena[k] for s_ in slides for k, f, _, _ in usos(s_) if 0 <= k < len(fotos) and not f})
        motivos.append(f"El carrusel tiene {distintas} fotos distintas para {len(slides)} placas: "
                       f"se admite repetir {'una sola vez' if len(slides) < 10 else f'{len(slides) // 5} veces'} (la misma toma de otro medio o con otro recorte cuenta como repetida)")
    # 7. Más de la mitad de las placas con el mismo plano, aunque sean fotos distintas (estudio de Corta, 14/12/2026: el mismo
    #    plano de Milei o de Adorni en el atril en todas las placas rinde 0,2 veces la mediana; nadie pasa de la segunda).
    usadas_k = [k for s_ in slides for k, f, _, _ in usos(s_)[:1] if 0 <= k < len(fotos) and not f]
    if len(usadas_k) >= 3:
        try:
            import clasificar_fotos
            pl = clasificar_fotos.planos([raiz / fotos[k].get("archivo", "") for k in usadas_k])
        except Exception:
            pl = None
        if pl:
            from collections import Counter
            plano, n_mismo = Counter(pl).most_common(1)[0]
            if n_mismo * 2 > len(slides):
                atril = any((clasificar_fotos.puntaje_atril(raiz / fotos[usadas_k[i]].get("archivo", "")) or 0) >= clasificar_fotos.ATRIL
                            for i, x in enumerate(pl) if x == plano)
                motivos.append(f"{n_mismo} de {len(slides)} placas muestran el mismo plano" + (" (la misma persona en el atril)" if atril else "")
                               + ": hacen falta fotos de otras escenas (la gente afectada, el lugar, el documento)")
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
            cambio |= corregir_textos(a)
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
