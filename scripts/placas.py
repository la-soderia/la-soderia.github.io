#!/usr/bin/env python3
"""Convierte las ideas de carrusel de una edición en placas PNG de 1080x1350.

Uso:
    python3 scripts/placas.py                         # data/edicion.json
    python3 scripts/placas.py data/ediciones/X.json
    python3 scripts/placas.py --solo-html             # deja solo los HTML (sin Chrome)

Salida: salida/carruseles/<id-edicion>/c<N>-placa<M>.html y .png
"""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MAX_CARRUSELES = 3

FUENTES = ("https://fonts.googleapis.com/css2?family=Archivo+Black"
           "&family=Barlow+Condensed:wght@600;800&display=swap")

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{position:relative;font-family:'Barlow Condensed','Arial Narrow',sans-serif;font-weight:600;color:#fff;background:var(--bg)}
.rojo{--bg:#D6261C}.negro{--bg:#141414}.amarillo{--bg:#F7B02E}
.deco{position:absolute}
.logo{position:absolute;top:56px;left:80px;height:64px}
.texto{position:absolute;left:80px;right:80px;overflow:hidden;line-height:1.08;display:flex;align-items:center}
.texto>div{width:100%}
.texto b{font-weight:800;color:#F7B02E}
.portada .texto{font-family:'Archivo Black','Impact',sans-serif;font-weight:400;text-transform:uppercase;line-height:1.02;letter-spacing:-.5px}
.portada .texto b{font-weight:400}
.amarillo .texto,.amarillo .texto b{color:#141414}
.amarillo .texto b{color:#D6261C}
.sig{position:absolute;right:70px;bottom:44px;font-family:'Archivo Black',sans-serif;font-size:130px;line-height:1;color:#F7B02E}
.sug{position:absolute;left:80px;bottom:60px;max-width:700px;padding:12px 18px;border:2px solid rgba(255,255,255,.55);
 font-size:26px;line-height:1.2;color:rgba(255,255,255,.85);font-weight:600}
.sug span{color:#F7B02E;font-weight:800;text-transform:uppercase;letter-spacing:1px}
.amarillo .num,.num.numneg{color:#141414}
.num{position:absolute;top:62px;right:80px;font-family:'Archivo Black',sans-serif;font-size:34px;color:rgba(255,255,255,.7)}
"""

# (clase de fondo, decoración HTML) rotando entre placas interiores
VARIANTES = [
    ("rojo", '<div class="deco" style="left:0;top:0;width:100%;height:18px;background:#F7B02E"></div>'),
    ("negro", '<div class="deco" style="left:0;top:0;width:44px;height:100%;background:#D6261C"></div>'
              '<div class="deco" style="left:0;bottom:0;width:100%;height:150px;background:#D6261C;z-index:0"></div>'),
    ("rojo", '<div class="deco" style="right:0;top:0;width:300px;height:210px;background:#F7B02E"></div>'),
    ("negro", '<div class="deco" style="left:0;top:0;width:100%;height:24px;background:#D6261C"></div>'
              '<div class="deco" style="left:80px;top:170px;width:140px;height:12px;background:#F7B02E"></div>'),
    ("rojo", '<div class="deco" style="left:0;bottom:0;width:100%;height:210px;background:#141414"></div>'),
]

JS = """
async function ajustar(){
  try{await document.fonts.ready}catch(e){}
  const caja=document.querySelector('.texto'),int=caja.firstElementChild;
  let t=%d;
  const max=caja.clientHeight;
  int.style.fontSize=t+'px';
  while(t>18&&(int.scrollHeight>max||int.scrollWidth>caja.clientWidth)){t-=2;int.style.fontSize=t+'px'}
  document.title='listo';
}
window.addEventListener('load',ajustar);
"""


def esc_destacado(txt):
    """Escapa HTML y convierte *destacado* en <b>."""
    partes = re.split(r"\*(.+?)\*", str(txt), flags=re.S)
    out = []
    for i, p in enumerate(partes):
        e = html.escape(p.strip() if False else p)
        out.append(f"<b>{e}</b>" if i % 2 else e)
    return "".join(out).replace("\n", "<br>")


def pagina(texto, indice, total, es_portada, sugerida=None):
    ultima = indice == total - 1
    if es_portada:
        clase, deco = "rojo portada", ('<div class="deco" style="left:0;bottom:0;width:100%;height:36px;background:#F7B02E"></div>'
                                       '<div class="deco" style="left:80px;top:150px;width:200px;height:14px;background:#F7B02E"></div>')
        tam, top, bot = 150, 200, (330 if sugerida else 200)
    elif ultima:
        clase, deco = "amarillo", '<div class="deco" style="left:0;top:0;width:100%;height:260px;background:#141414"></div>'
        tam, top, bot = 120, 330, 160
    else:
        clase, deco = VARIANTES[(indice - 1) % len(VARIANTES)]
        tam, top, bot = 96, 230, 220
    sug = ""
    if es_portada and sugerida:
        sug = f'<div class="sug"><span>Foto sugerida</span> {html.escape(str(sugerida))}</div>'
    sig = "" if ultima else '<div class="sig">&raquo;</div>'
    cn = "num numneg" if "right:0;top:0;width:300px" in deco else "num"
    num = "" if es_portada else f'<div class="{cn}">{indice}/{total - 1}</div>'
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FUENTES}">
<title>placa</title>
<style>{CSS}</style></head>
<body class="{clase}">
{deco}
<img class="logo" src="{LOGO}" alt="" style="z-index:2">
{num}
<div class="texto" style="top:{top}px;bottom:{bot}px;font-size:{tam}px;z-index:2"><div>{esc_destacado(texto)}</div></div>
{sug}{sig}
<script>{JS % tam}</script>
</body></html>"""


LOGO = (RAIZ / "img" / "logo-blanco.png").as_uri()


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
        textos = [ic["portada"]] + [p for p in ic.get("placas", []) if str(p).strip()]
        sugerida = (ic.get("audiovisual") or [None])[0]
        for m, txt in enumerate(textos, 1):
            h = out / f"c{n}-placa{m}.html"
            h.write_text(pagina(txt, m - 1, len(textos), m == 1, sugerida if m == 1 else None), encoding="utf-8")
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
