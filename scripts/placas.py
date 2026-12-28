#!/usr/bin/env python3
"""Arma las placas PNG de las ideas de carrusel con la plantilla 01 de Soda.

Uso:
    python3 scripts/placas.py [edicion.json] [--solo-html]

- Fondo: las mesas de "Soda Carrousel Plantilla 01" convertidas a SVG (plantillas/p01-mesaN.svg),
  sin los textos de ejemplo. Placa 1 = mesa 1 (portada), última = mesa 5 (cierre), el medio
  rota las mesas 2, 3 y 4.
- Texto: en el lugar, la fuente y el tamaño de la plantilla (Right Grotesk, en salida/fuentes/).
  Lo que va entre *asteriscos* sale en RightGrotesk-CompactBlack en mayúsculas.
- Fotos: data/fotos/<id-edicion>.json → {tema_id: [{archivo, medio, fecha, que_muestra, nota_url, foco:[x,y]}]}.
  Cada foto va a una forma roja, en orden. Las formas que cruzan de una placa a la otra comparten la foto,
  como en la plantilla. En la portada la foto se funde con el rojo (multiplicar); en el resto va en blanco y negro.

Salida: salida/carruseles/<id-edicion>/c<N>-placa<M>.png
"""
import html
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PLANT = RAIZ / "plantillas"
FUENTES_DIR = RAIZ / "salida" / "fuentes"
MAX_CARRUSELES = 5
W, H = 1080, 1350

# Cajas de texto medidas sobre la plantilla 01 (px desde arriba a la izquierda).
CAJAS = {
    # tam = tamaño de arranque; el ajuste lo achica hasta que entra (así el texto llena la caja, como en lo publicado)
    1: dict(x=60, y=470, w=900, h=680, alin="center", v="center", tam=210, inter=0.9, clase="portada"),
    2: dict(x=325, y=150, w=710, h=1000, alin="left", v="center", tam=68, inter=1.2, clase="interior"),
    3: dict(x=70, y=90, w=940, h=500, alin="center", v="center", tam=68, inter=1.2, clase="interior"),
    4: dict(x=500, y=120, w=545, h=1000, alin="left", v="center", tam=68, inter=1.2, clase="interior"),
    5: dict(x=60, y=680, w=960, h=380, alin="center", v="center", tam=110, inter=1.0, clase="cierre"),
}


def css_fuentes():
    reglas = []
    for nombre in ("Medium", "CompactBlack", "TightMedium", "SpatialBlack"):
        f = FUENTES_DIR / f"RightGrotesk-{nombre}.otf"
        if f.exists():
            reglas.append(f"@font-face{{font-family:'RG {nombre}';src:url('{f.as_uri()}')}}")
    if not reglas:  # sin Right Grotesk: reemplazos gratuitos de Google Fonts
        return ""  # sin Right Grotesk: se usan los reemplazos de Google Fonts (ver GOOGLE)
    return "\n".join(reglas)


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden;background:#F9B233}
svg.fondo{position:absolute;left:0;top:0}
.puntos{position:absolute;inset:0;pointer-events:none;opacity:.13;
  background-image:radial-gradient(circle,#000 1.3px,transparent 1.6px);background-size:8px 8px}
.caja{position:absolute;display:flex;flex-direction:column}
.t{width:100%;font-kerning:normal;color:#fff;text-shadow:0 3px 12px rgba(0,0,0,.35)}
.interior .t{font-family:'RG Medium','Archivo Narrow',sans-serif;font-weight:500}
.interior .t b{font-family:'RG CompactBlack','Archivo Black',sans-serif;font-weight:400}
.portada .t{font-family:'RG TightMedium','Barlow Condensed',sans-serif;font-weight:500;text-transform:uppercase}
.portada .t b{font-family:'RG CompactBlack','Archivo Black',sans-serif;font-weight:400;color:#F9B233}
.capa{position:absolute;left:0;top:0;width:1080px;height:1350px}
.icono{position:absolute;filter:drop-shadow(0 4px 6px rgba(0,0,0,.25))}
.icono.np{filter:drop-shadow(3px 0 0 #fff) drop-shadow(-3px 0 0 #fff) drop-shadow(0 3px 0 #fff) drop-shadow(0 -3px 0 #fff) drop-shadow(0 5px 8px rgba(0,0,0,.3))}
.sello{position:absolute;padding:6px 22px 2px;border:7px solid #D8230B;border-radius:10px;color:#D8230B;
  font-family:'RG CompactBlack','Archivo Black',sans-serif;text-transform:uppercase;line-height:1.05;opacity:.93;
  box-shadow:inset 0 0 0 4px rgba(249,178,51,.6);background:rgba(249,178,51,.25)}
.cierre .t{font-family:'RG SpatialBlack','Archivo Black',sans-serif}
.cierre .t b{font-family:'RG CompactBlack','Archivo Black',sans-serif;font-weight:400;color:#D8230B;text-shadow:none;font-size:1.25em}
"""

GOOGLE = ("https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo+Narrow:wght@500;700"
          "&family=Barlow+Condensed:wght@500;600&display=block")

AJUSTE = """
<script>
window.addEventListener('load',async()=>{
  const fams=['500 60px "RG Medium"','60px "RG CompactBlack"','60px "RG TightMedium"','60px "RG SpatialBlack"',
    '500 60px "Archivo Narrow"','400 60px "Archivo Black"','500 60px "Barlow Condensed"'];
  await Promise.all(fams.map(f=>document.fonts.load(f).catch(()=>null)));
  await document.fonts.ready;
  document.querySelectorAll('.caja').forEach(c=>{
    const t=c.querySelector('.t'); let s=parseFloat(t.style.fontSize);
    const ancho=()=>t.scrollWidth>c.clientWidth+1;
    while((t.scrollHeight>c.clientHeight||ancho())&&s>18){s-=1;t.style.fontSize=s+'px';}
  });
  document.body.setAttribute('data-listo','1');
});
</script>
"""


def destacado(txt):
    partes = str(txt).split("*")
    out = []
    for i, p in enumerate(partes):
        palabras = [f'<span class="p">{html.escape(w)}</span>' for w in p.split(" ")]
        frag = " ".join(palabras)
        out.append(f"<b>{frag}</b>" if i % 2 else frag)
    return "".join(out)


# --- formas rojas de la plantilla ---------------------------------------------------------

def mat(a, b):
    # compone a∘b (primero b, después a), en notación SVG matrix(a b c d e f)
    return [a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3],
            a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5]]


def bbox(path_d, transform):
    ms = [list(map(float, m.split())) for m in re.findall(r'matrix\(([^)]*)\)', transform)]
    M = [1, 0, 0, 1, 0, 0]
    for m in ms:
        M = mat(M, m)
    pts, x, y = [], 0.0, 0.0
    for cmd, nums in re.findall(r'([MLCHVhvZ])([^MLCHVhvZ]*)', path_d):
        n = [float(v) for v in re.findall(r'-?[\d.]+(?:e-?\d+)?', nums)]
        if cmd in 'MLC':
            for i in range(0, len(n), 2):
                x, y = n[i], n[i+1]; pts.append((x, y))
        elif cmd == 'h':
            x += n[0]; pts.append((x, y))
        elif cmd == 'v':
            y += n[0]; pts.append((x, y))
    tp = [(M[0]*a+M[2]*b+M[4], M[1]*a+M[3]*b+M[5]) for a, b in pts]
    xs, ys = [p[0] for p in tp], [p[1] for p in tp]
    return min(xs), min(ys), max(xs), max(ys)


def cargar_mesa(n):
    svg = (PLANT / f"p01-mesa{n}.svg").read_text()
    paths = re.findall(r'<path[^>]*/>', svg)
    rojos = []
    for i, p in enumerate(paths):
        if 'class="rojo"' in p:
            d = re.search(r' d="([^"]*)"', p).group(1)
            tr = re.search(r'transform="([^"]*)"', p).group(1)
            rojos.append(dict(idx=i, d=d, tr=tr, bb=bbox(d, tr)))
    return paths, rojos


def agrupar_formas(mesas):
    """Une las formas rojas que cruzan de una placa a la siguiente. Devuelve grupos con su caja panorámica."""
    grupos, de = [], {}
    for k, (paths, rojos) in enumerate(mesas):
        for r in rojos:
            x0, y0, x1, y1 = r["bb"]
            g = None
            if x0 <= 1 and k > 0:
                for r2 in mesas[k-1][1]:
                    a0, b0, a1, b1 = r2["bb"]
                    if a1 >= W - 1 and min(y1, b1) - max(y0, b0) > 50:
                        g = de[(k-1, r2["idx"])]
            if g is None:
                g = dict(partes=[], primera=k)
                grupos.append(g)
            g["partes"].append((k, r))
            de[(k, r["idx"])] = g
    for g in grupos:
        xs0 = [k*W + max(r["bb"][0], 0) for k, r in g["partes"]]
        xs1 = [k*W + min(r["bb"][2], W) for k, r in g["partes"]]
        ys0 = [max(r["bb"][1], 0) for _, r in g["partes"]]
        ys1 = [min(r["bb"][3], H) for _, r in g["partes"]]
        g["caja"] = (min(xs0), min(ys0), max(xs1), max(ys1))
    # orden: primero la portada, después de izquierda a derecha, por tamaño
    grupos.sort(key=lambda g: (g["primera"] != 0, -(g["caja"][2]-g["caja"][0])*(g["caja"][3]-g["caja"][1]) if g["primera"] == 0 else g["caja"][0]))
    return grupos


def tam_imagen(p):
    t = _tam_bytes(Path(p))
    if t:
        return t
    try:  # webp, JPEG con marcadores raros: que lo mida Pillow
        from PIL import Image
        with Image.open(p) as im:
            return im.size
    except Exception:
        return None


def _tam_bytes(p):
    b = p.read_bytes()
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', b[16:24])
    i = 2
    while i < len(b):
        if b[i] != 0xFF:
            i += 1; continue
        m = b[i+1]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', b[i+5:i+9]); return w, h
        i += 2 + struct.unpack('>H', b[i+2:i+4])[0]
    return None


def colocar(foto, caja):
    """Devuelve x, y, w, h de la foto cubriendo la caja (coordenadas panorámicas), con punto de foco."""
    iw, ih = foto["tam"]
    x0, y0, x1, y1 = caja
    cw, ch = x1 - x0, y1 - y0
    k = max(cw/iw, ch/ih)
    w, h = iw*k, ih*k
    fx, fy = foto.get("foco", [0.5, 0.5])
    x = x0 + cw/2 - fx*w
    y = y0 + ch/2 - fy*h
    x = min(x0, max(x1 - w, x)); y = min(y0, max(y1 - h, y))
    return x, y, w, h


def _fila(c, k=1.25, o=-0.06):
    return " ".join(f"{c*k*v:.4f}" for v in (0.2126, 0.7152, 0.0722)) + f" 0 {c*o:.4f}"


# Foto en blanco y negro "multiplicada" sobre el rojo de la plantilla (como la portada de España)
ROJIZO = ('<filter id="rojizo" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="'
          + "  ".join([_fila(0.847), _fila(0.137), _fila(0.043), "0 0 0 1 0"]) + '"/></filter>')


def armar_svg(k, mesa_paths, mesa_rojos, grupos, fotos_por_grupo):
    defs, cuerpo = [], []
    rojos_idx = {r["idx"]: r for r in mesa_rojos}
    for i, p in enumerate(mesa_paths):
        cuerpo.append(p)
        if i in rojos_idx:
            r = rojos_idx[i]
            g = next((g for g in grupos if any(kk == k and rr["idx"] == i for kk, rr in g["partes"])), None)
            foto = fotos_por_grupo.get(id(g)) if g else None
            if foto:
                cid = f"c{k}_{i}"
                defs.append(f'<clipPath id="{cid}"><path transform="{r["tr"]}" d="{r["d"]}"/></clipPath>')
                x, y, w, h = colocar(foto, g["caja"])
                if g["primera"] == 0:
                    estilo = "filter:url(#rojizo)"
                else:
                    estilo = "" if foto.get("color") else "filter:grayscale(1) contrast(1.15)"
                cuerpo.append(f'<g clip-path="url(#{cid})"><image href="{foto["uri"]}" x="{x - k*W:.1f}" y="{y:.1f}" '
                              f'width="{w:.1f}" height="{h:.1f}" preserveAspectRatio="none" '
                              f'style="{estilo}"/></g>')
    return (f'<svg class="fondo" xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{ROJIZO}{"".join(defs)}</defs>{"".join(cuerpo)}</svg>')


ROJO_TXT = "#D8230B"
ICONOS = {
    # dibujos simples de trazo negro y relleno blanco, como los íconos del carrusel de España (viewBox 0 0 100 100)
    "urna": '<rect x="12" y="38" width="76" height="54" rx="3"/><path d="M30 46h40"/>'
            '<rect x="34" y="8" width="32" height="34" transform="rotate(8 50 25)"/>'
            '<path d="M42 16l16 16M58 16l-16 16" stroke="#D8230B" stroke-width="6"/>',
    "lapida": '<path d="M18 92V40a32 32 0 0 1 64 0v52Z"/><path d="M10 92h80"/>'
              '<text x="50" y="58" text-anchor="middle" font-size="13" font-family="Archivo Black,sans-serif" fill="#000" stroke="none">Q.E.P.D.</text>',
    "birrete": '<path d="M6 40L50 22l44 18-44 18Z"/><path d="M26 50v20c14 10 34 10 48 0V50"/><path d="M86 44v28"/>'
               '<circle cx="86" cy="76" r="5" fill="#D8230B"/>',
    "llama": '<path d="M50 8c8 18 30 28 30 52a30 30 0 0 1-60 0c0-14 8-22 14-28 0 10 4 16 10 18-2-16 2-30 6-42Z"/>'
             '<path d="M50 62c4 6 12 10 12 18a12 12 0 0 1-24 0c0-6 6-10 12-18Z" fill="#D8230B"/>',
    "pregunta": '<circle cx="50" cy="50" r="42"/><text x="50" y="70" text-anchor="middle" font-size="58" '
                'font-family="Archivo Black,sans-serif" fill="#D8230B" stroke="none">?</text>',
}


ICONOS_DIR = RAIZ / "carruseles" / "iconos"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"}


def icono_noun(buscar, n=0):
    """Baja (una sola vez) el ícono n.º n de la búsqueda en The Noun Project, en PNG de 512 px con fondo
    transparente, y guarda la atribución. Devuelve (ruta, datos) o (None, None)."""
    import urllib.parse
    import urllib.request
    ICONOS_DIR.mkdir(parents=True, exist_ok=True)
    clave = re.sub(r"[^a-z0-9]+", "-", buscar.lower()).strip("-") + f"-{n}"
    png, meta = ICONOS_DIR / f"{clave}.png", ICONOS_DIR / f"{clave}.json"
    if png.exists() and meta.exists():
        return png, json.loads(meta.read_text())
    try:
        url = "https://thenounproject.com/search/icons/?q=" + urllib.parse.quote(buscar)
        t = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf8", "ignore")
        ids = list(dict.fromkeys(re.findall(r"static\.thenounproject\.com/png/(\d+)-200\.png", t)))
        iid = ids[n]
        datos = {"id": iid, "buscar": buscar, "autor": "", "titulo": "",
                 "url": f"https://thenounproject.com/icon/{iid}/"}
        for m in re.finditer(iid, t):
            seg = t[max(0, m.start()-700):m.start()+700]
            a = re.search(r'"attribution":"([^"]{0,120})"', seg)
            nom = re.search(r'"name":"([^"]{0,60})"', seg)
            ter = re.search(r'"term":"([^"]{0,60})"', seg)
            if a or nom:
                datos["autor"] = nom.group(1) if nom else ""
                datos["titulo"] = ter.group(1) if ter else ""
                break
        b = urllib.request.urlopen(urllib.request.Request(f"https://static.thenounproject.com/png/{iid}-512.png", headers=UA), timeout=30).read()
        png.write_bytes(b)
        meta.write_text(json.dumps(datos, ensure_ascii=False))
        return png, datos
    except Exception as e:
        print(f"AVISO: no pude bajar el ícono '{buscar}' de The Noun Project: {e}")
        return None, None


def chiches_html(chiches):
    out = []
    for c in chiches:
        tipo = c.get("tipo")
        if tipo == "sello":
            x, y = c.get("x", 120), c.get("y", 1080)
            out.append(f'<div class="sello" style="left:{x}px;top:{y}px;font-size:{c.get("tam", 58)}px;'
                       f'transform:rotate({c.get("rot", -8)}deg)">{html.escape(str(c.get("texto", "")))}</div>')
        elif tipo == "flecha":
            (x0, y0), (x1, y1) = c.get("desde", [700, 300]), c.get("hasta", [600, 520])
            k = c.get("curva", 0.35)
            mx, my = (x0+x1)/2 - (y1-y0)*k, (y0+y1)/2 + (x1-x0)*k
            import math
            ang = math.atan2(y1-my, x1-mx)
            pts = [(x1 - 46*math.cos(ang + d), y1 - 46*math.sin(ang + d)) for d in (0.5, -0.5)]
            out.append(f'<svg class="capa" viewBox="0 0 {W} {H}"><path d="M{x0} {y0}Q{mx:.0f} {my:.0f} {x1} {y1}'
                       f'M{pts[0][0]:.0f} {pts[0][1]:.0f}L{x1} {y1}L{pts[1][0]:.0f} {pts[1][1]:.0f}" fill="none" '
                       f'stroke="{ROJO_TXT}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        elif tipo == "icono" and c.get("buscar"):
            png, _ = icono_noun(c["buscar"], c.get("n", 0))
            if png:
                t = c.get("tam", 240)
                out.append(f'<img class="icono np" src="{png.resolve().as_uri()}" style="left:{c.get("x", 430)}px;'
                           f'top:{c.get("y", 80)}px;width:{t}px;height:{t}px;transform:rotate({c.get("rot", 0)}deg)">')
        elif tipo == "icono" and c.get("nombre") in ICONOS:
            t = c.get("tam", 220)
            out.append(f'<svg class="icono" viewBox="0 0 100 100" style="left:{c.get("x", 430)}px;top:{c.get("y", 80)}px;'
                       f'width:{t}px;height:{t}px;transform:rotate({c.get("rot", 0)}deg)" fill="#fff" stroke="#000" '
                       f'stroke-width="4" stroke-linejoin="round" stroke-linecap="round">{ICONOS[c["nombre"]]}</svg>')
    return "".join(out)


def caja_html(c, texto):
    just = {"center": "center", "start": "flex-start", "end": "flex-end"}[c["v"]]
    return (f'<div class="caja {c["clase"]}" style="left:{c["x"]}px;top:{c["y"]}px;width:{c["w"]}px;height:{c["h"]}px;'
            f'justify-content:{just}"><div class="t" style="font-size:{c["tam"]}px;line-height:{c["inter"]};'
            f'text-align:{c["alin"]}">{destacado(texto)}</div></div>')


def pagina(svg, mesa, texto, chiches=()):
    if mesa == 1 and "|" in texto:
        # portada en dos golpes: arriba el título, abajo el remate grande (como "Y FUERTE.")
        arriba, abajo = [p.strip() for p in texto.split("|", 1)]
        cajas = (caja_html(dict(CAJAS[1], y=70, h=420, tam=170, v="start"), arriba)
                 + caja_html(dict(CAJAS[1], y=820, h=340, tam=260, v="end"), abajo))
    else:
        c = dict(CAJAS[mesa])
        # si un ícono va arriba del texto, la caja empieza debajo del ícono (no se pisan)
        tope = max([ch.get("y", 80) + ch.get("tam", 220) + 30 for ch in chiches
                    if ch.get("tipo") == "icono" and ch.get("y", 80) < 500] or [0])
        if tope > c["y"]:
            c["h"] = c["h"] - (tope - c["y"]); c["y"] = tope
        cajas = caja_html(c, texto.replace("|", " "))
    return (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{GOOGLE}"><style>{css_fuentes()}{CSS}</style></head>'
            f'<body>{svg}<div class="puntos"></div>{cajas}{chiches_html(chiches)}{AJUSTE}</body></html>')


def normal(s):
    return re.sub(r'[^a-z0-9áéíóúñü]', '', str(s).replace("*", "").lower())


def secuencia(n):
    if n <= 1:
        return [1]
    medio = [(2, 3, 4)[i % 3] for i in range(n - 2)]
    return [1] + medio + [5]


def capturar(chrome, h, png):
    r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
                        f"--screenshot={png}", "--window-size=1080,1350", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--allow-file-access-from-files",
                        "--virtual-time-budget=8000", h.as_uri()],
                       capture_output=True, text=True, timeout=120)
    if not png.exists():
        raise RuntimeError(f"Falló {png.name}: {r.stderr[-300:]}")
    return 1


def buscar_chrome():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        r = shutil.which(n)
        if r:
            return r
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    return mac if Path(mac).exists() else None


def main(args):
    solo_html = "--solo-html" in args
    args = [a for a in args if not a.startswith("--")]
    archivo = Path(args[0]) if args else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:MAX_CARRUSELES]
    if not temas:
        print("Sin ideas de carrusel en la edición; nada para generar.")
        return 0
    if not FUENTES_DIR.exists():
        print("AVISO: no están las fuentes Right Grotesk en salida/fuentes/; se usan reemplazos.")
    fotos_json = RAIZ / "data" / "fotos" / f"{eid}.json"
    fotos_ed = json.loads(fotos_json.read_text(encoding="utf-8")) if fotos_json.exists() else {}
    chrome = None if solo_html else buscar_chrome()
    if not solo_html and not chrome:
        print("No encontré Chrome. Usá --solo-html o instalalo.")
        return 1
    out = RAIZ / "salida" / "carruseles" / eid
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    n_png = 0
    for n, t in enumerate(temas, 1):
        ic = t["idea_carrusel"]
        placas = [p for p in ic.get("placas", []) if str(p).strip()]
        if placas and normal(placas[0]) == normal(ic["portada"]).rstrip("."):
            placas = placas[1:]
        if placas and normal(placas[0]).startswith(normal(ic["portada"])):
            placas = placas[1:]
        arte = fotos_ed.get(t.get("id"), [])
        if isinstance(arte, list):
            arte = {"fotos": arte}
        if arte.get("frenado"):  # control_arte.py lo frenó (faltan fotos en alta, etc.): no se dibuja
            print(f"c{n} {t.get('id')}: FRENADO, no se dibuja. " + "; ".join(arte["frenado"]))
            continue
        if arte.get("estilo") == "vertigo" and arte.get("slides"):
            # Estilo de Soda desde el 2/12/2026: el mismo dibujo que arma Illustrator, más su paquete
            import zipfile
            import exportar_illustrator
            import vista_previa
            paq = RAIZ / "salida" / "illustrator" / eid / f"c{n}"
            exportar_illustrator.main([str(archivo), t["id"], str(paq)])
            datos = json.loads((paq / "referencia" / "datos.json").read_text(encoding="utf-8"))
            # data/edicion.json solo se dibuja para el borrador; lo que se manda sale de salida/edicion_verificada.json
            hechos = vista_previa.png_chrome(datos, paq, out, chrome, FUENTES_DIR, f"c{n}-placa",
                                             estricto=archivo.resolve() != (RAIZ / "data" / "edicion.json").resolve())
            n_png += hechos
            for f in (paq / "referencia").glob("placa-*.png"):
                f.unlink()
            for i in range(1, hechos + 1):
                shutil.copy(out / f"c{n}-placa{i}.png", paq / "referencia" / f"placa-{i}.png")
            with zipfile.ZipFile(out / f"c{n}-illustrator.zip", "w", zipfile.ZIP_DEFLATED) as z:
                for f in sorted(paq.rglob("*")):
                    if f.is_file():
                        z.write(f, Path(f"Soda carrusel {n} para Illustrator") / f.relative_to(paq))
            continue
        if arte.get("estilo") == "editorial" and arte.get("slides"):
            fotos = []
            for f in arte.get("fotos", []):
                p = RAIZ / f["archivo"]
                fotos.append(dict(f, uri=p.resolve().as_uri()) if p.exists() else None)
            import placas_soda
            n_png += placas_soda.armar(arte, fotos, out, n, chrome)
            continue
        textos = [arte.get("portada") or ic["portada"]] + placas
        seq = secuencia(len(textos))
        mesas = [cargar_mesa(m) for m in seq]
        grupos = agrupar_formas(mesas)
        fotos = []
        for f in arte.get("fotos", []):
            p = RAIZ / f["archivo"]
            if p.exists() and tam_imagen(p):
                fotos.append(dict(f, uri=p.resolve().as_uri(), tam=tam_imagen(p)))
            else:
                print(f"AVISO: falta o no se lee la foto {f.get('archivo')}")
        con_foto = [g for g in grupos if g["caja"][2] - g["caja"][0] >= 120]
        fotos_por_grupo = {id(g): fotos[i] for i, g in enumerate(con_foto) if i < len(fotos)}
        for m, (txt, mesa) in enumerate(zip(textos, seq), 1):
            paths, rojos = mesas[m-1]
            svg = armar_svg(m-1, paths, rojos, grupos, fotos_por_grupo)
            h = out / f"c{n}-placa{m}.html"
            chs = [c for c in arte.get("chiches", []) if c.get("placa") == m]
            h.write_text(pagina(svg, mesa, txt, chs), encoding="utf-8")
            if chrome:
                png = out / f"c{n}-placa{m}.png"
                r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
                                    f"--screenshot={png}", "--window-size=1080,1350", "--hide-scrollbars",
                                    "--force-device-scale-factor=1", "--allow-file-access-from-files",
                                    "--virtual-time-budget=8000", h.as_uri()],
                                   capture_output=True, text=True, timeout=120)
                if not png.exists():
                    print(f"Falló {png.name}: {r.stderr[-300:]}")
                    return 1
                n_png += 1
    print(f"{eid}: {len(temas)} carruseles, {n_png} PNG en {out}" if chrome else f"{eid}: HTML en {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
