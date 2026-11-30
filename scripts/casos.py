#!/usr/bin/env python3
"""Casos en desarrollo: junta notas de cada caso activo de data/casos/casos.json.

Para cada caso con estado "activo":
  - corre sus "busquedas" en Google Noticias (when:7d, es-419, AR),
  - filtra data/crudo.json por "palabras"/"excluir",
  - aplica "palabras"/"excluir" también a lo de Google (descarta homónimos),
  - marca "seria" si el dominio está en data/fuentes.json,
  - deduplica por url y por título normalizado y fusiona con lo ya guardado (máx. 300).
Salida: data/casos/notas/<id>.json. Nunca rompe el workflow: sale siempre con 0.
Variable opcional SODA_CASOS_DIR para apuntar a otra carpeta de casos (pruebas).

Uso: python3 scripts/casos.py
"""
import json, os, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rastrillo import descargar, items_de, resuelve_google, ahora, iso, dominio_coincide  # noqa: E402
from prefiltro import norm  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
CARPETA = Path(os.environ.get("SODA_CASOS_DIR") or BASE / "data/casos")
GNEWS = "https://news.google.com/rss/search?q={q}&hl=es-419&gl=AR&ceid=AR:es-419"
MAX_NOTAS = 300


def matchea(titulo, caso):
    t = norm(titulo)
    if any(norm(x) in t for x in caso.get("excluir") or [] if norm(x)):
        return False
    grupos = [[norm(p) for p in g if norm(p)] for g in caso.get("palabras") or []]
    grupos = [g for g in grupos if g]
    if not grupos:
        return True  # sin palabras definidas no se filtra
    return any(all(p in t for p in g) for g in grupos)


def de_google(consulta, fuentes):
    q = urllib.parse.quote_plus(consulta + " when:7d")
    out = []
    for it in items_de(descargar(GNEWS.format(q=q))):
        if not it["titulo"] or not it["link"]:
            continue
        medio, dom = it["medio_src"], it["dominio_src"]
        titulo = it["titulo"]
        if medio and titulo.endswith(" - " + medio):
            titulo = titulo[: -len(medio) - 3].strip()
        f = next((x for x in fuentes if dominio_coincide(dom, x["dominio"])), None)
        out.append({"titulo": titulo, "url": resuelve_google(it["link"]) or it["link"],
                    "medio": (f["nombre"] if f else medio) or dom, "dominio": dom,
                    "fecha": iso(it["fecha"]) if it["fecha"] else None})
    return out


def procesar(caso, fuentes, crudo, inicio):
    cid = caso["id"]
    nuevas = []

    def una(q):
        try:
            return de_google(q, fuentes)
        except Exception as ex:
            print(f"  aviso {cid} | {q}: {str(ex)[:100]}", file=sys.stderr)
            return []

    with ThreadPoolExecutor(max_workers=3) as ex:
        for lote in ex.map(una, caso.get("busquedas") or []):
            nuevas += [n for n in lote if matchea(n["titulo"], caso)]
    for n in crudo:
        if matchea(n["titulo"], caso):
            nuevas.append({"titulo": n["titulo"], "url": n["url"], "medio": n.get("medio"),
                           "dominio": n.get("dominio", ""), "fecha": n.get("fecha")})
    ruta = CARPETA / "notas" / f"{cid}.json"
    previas = []
    if ruta.exists():
        try:
            previas = json.loads(ruta.read_text()).get("notas", [])
        except Exception:
            previas = []
    por_url, por_tit, out = set(), set(), []
    for n in nuevas + previas:  # lo nuevo primero: pisa lo viejo si se repite
        t = norm(n["titulo"])
        if n["url"] in por_url or t in por_tit:
            continue
        por_url.add(n["url"]); por_tit.add(t)
        dom = n.get("dominio") or ""
        out.append({"titulo": n["titulo"], "url": n["url"], "medio": n.get("medio"),
                    "fecha": n.get("fecha") or iso(inicio),
                    "seria": any(dominio_coincide(dom, f["dominio"]) for f in fuentes) if dom else bool(n.get("seria"))})
    out.sort(key=lambda n: n["fecha"], reverse=True)
    out = out[:MAX_NOTAS]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"id": cid, "generado": iso(inicio), "notas": out}, ensure_ascii=False, indent=1))
    print(f"caso {cid}: {len(nuevas)} halladas, {len(out)} guardadas")


def main():
    try:
        casos = json.loads((CARPETA / "casos.json").read_text()).get("casos") or []
    except Exception as ex:
        print("sin casos.json legible:", str(ex)[:100])
        return
    activos = [c for c in casos if c.get("estado", "activo") == "activo" and c.get("id")]
    if not activos:
        print("sin casos activos")
        return
    inicio = ahora()
    fuentes = json.loads((BASE / "data/fuentes.json").read_text())
    try:
        crudo = json.loads((BASE / "data/crudo.json").read_text()).get("notas", [])
    except Exception:
        crudo = []
    for caso in activos:
        try:
            procesar(caso, fuentes, crudo, inicio)
        except Exception as ex:
            print(f"ERROR caso {caso.get('id')}: {str(ex)[:150]}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print("casos.py falló:", str(ex)[:150], file=sys.stderr)
    sys.exit(0)
