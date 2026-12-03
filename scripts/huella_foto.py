#!/usr/bin/env python3
"""Huella visual de una foto, para saber si dos archivos son la misma imagen.

El 3/12/2026 salió un carrusel (Ficha Limpia) con dos imágenes en cinco placas: la misma foto de Frigerio
bajada de Infobae y de Ámbito (archivos distintos, otro tamaño y otra compresión) y la misma foto de la nota
repetida. La huella por bytes (sha1) no las veía iguales. Esta huella mira la imagen achicada (dHash 16x16
en escala de grises): dos fotos son la misma si sus huellas difieren en pocos bits, aunque cambien el tamaño,
el formato (jpg/webp) o la compresión. Sin Pillow cae a sha1 de los bytes.
"""
import hashlib
from pathlib import Path

LADO = 16
UMBRAL = 40  # bits distintos (de 256) por debajo de los cuales dos fotos se consideran la misma


def huella(ruta):
    p = Path(ruta)
    if not p.exists():
        return str(ruta)
    try:
        from PIL import Image
        with Image.open(p) as im:
            g = im.convert("L").resize((LADO + 1, LADO), Image.LANCZOS)
            px = list(g.getdata())
        bits = 0
        for y in range(LADO):
            fila = px[y * (LADO + 1):(y + 1) * (LADO + 1)]
            for x in range(LADO):
                bits = (bits << 1) | (fila[x] > fila[x + 1])
        return bits
    except Exception:
        return hashlib.sha1(p.read_bytes()).hexdigest()


def misma(h1, h2):
    if isinstance(h1, int) and isinstance(h2, int):
        return bin(h1 ^ h2).count("1") < UMBRAL
    return h1 == h2


def buscar(h, conocidas):
    """La huella de `conocidas` que es la misma foto que h, o None."""
    for c in conocidas:
        if misma(h, c):
            return c
    return None


# ── Misma escena aunque esté recortada distinto ──────────────────────────────
# La huella de arriba no ve iguales la foto de Frigerio en el atril de Ámbito (16:9) y la de El Cronista
# (vertical, más cerrada): es la misma toma con otro recorte. Con OpenCV se comparan puntos característicos
# (ORB) y, si muchos coinciden en posición coherente (homografía), es la misma foto. Sin OpenCV, solo la huella.
MIN_COINCIDENCIAS = 25
_orb_cache = {}
COBERTURA = 0.3  # fracción de la foto que tienen que cubrir los puntos coincidentes
_tams = {}


def _tam(ruta):
    return _tams[str(ruta)]


def _puntos(ruta):
    ruta = str(ruta)
    if ruta not in _orb_cache:
        import cv2
        im = cv2.imread(ruta, cv2.IMREAD_GRAYSCALE)
        if im is None:
            _orb_cache[ruta] = (None, None)
        else:
            s = 800 / max(im.shape)
            im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            _tams[ruta] = im.shape[:2]
            _orb_cache[ruta] = cv2.ORB_create(1500).detectAndCompute(im, None)
    return _orb_cache[ruta]


def misma_escena(ruta1, ruta2):
    """True si las dos fotos son la misma toma (aunque cambien tamaño, formato o recorte)."""
    if misma(huella(ruta1), huella(ruta2)):
        return True
    try:
        import cv2
        import numpy as np
    except Exception:
        return False
    k1, d1 = _puntos(ruta1)
    k2, d2 = _puntos(ruta2)
    if d1 is None or d2 is None or len(k1) < 10 or len(k2) < 10:
        return False
    pares = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d1, d2, k=2)
    buenos = [p[0] for p in pares if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
    if len(buenos) < MIN_COINCIDENCIAS:
        return False
    a = np.float32([k1[m.queryIdx].pt for m in buenos])
    b = np.float32([k2[m.trainIdx].pt for m in buenos])
    _, mask = cv2.findHomography(a, b, cv2.RANSAC, 8.0)
    if mask is None or int(mask.sum()) < MIN_COINCIDENCIAS:
        return False
    # Que coincida un logo o un cartel no alcanza (dos fachadas distintas de Megatone): los puntos que coinciden
    # tienen que cubrir buena parte de la foto más chica de las dos.
    ok = mask.ravel() == 1
    cob = []
    for pts, ruta in ((a[ok], ruta1), (b[ok], ruta2)):
        h, w = _tam(ruta)
        cob.append(cv2.contourArea(cv2.convexHull(pts)) / float(w * h))
    return max(cob) >= COBERTURA


def escenas(rutas):
    """Agrupa rutas por escena (si A se parece a B y B a C, las tres son la misma): el número de escena de cada ruta."""
    padre = list(range(len(rutas)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    for i in range(len(rutas)):
        for j in range(i + 1, len(rutas)):
            if raiz(i) != raiz(j) and misma_escena(rutas[i], rutas[j]):
                padre[raiz(j)] = raiz(i)
    nums = {}
    return [nums.setdefault(raiz(i), len(nums)) for i in range(len(rutas))]
