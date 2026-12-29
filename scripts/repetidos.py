#!/usr/bin/env python3
"""Control de temas repetidos: Soda no manda dos veces el mismo tema (pedido de la redacción, 3/12/2026).

Las PASO salieron el 2/12 a la noche (especial) y otra vez el 3/12 a las 15, y la redacción preguntó
"¿no habíamos hecho esto ya?". Este control compara cada carrusel de una edición con los carruseles que
efectivamente salieron por mail en los últimos DIAS días y frena el que repite tema. El aviso lo saltea y
entra la idea siguiente (la curaduría propone 5 y salen 3).

Qué salió se reconstruye del registro (data/carruseles_enviados.json) y de las placas guardadas en
carruseles/<edición>/ (el número del archivo "3-titulo-placa-1.png" es la posición del tema en la edición).

Las ediciones especiales ("tipo": "especial": pedidos de la redacción y reenvíos corregidos) no se controlan,
porque son a propósito.

Uso:
  python3 scripts/repetidos.py --lista            temas enviados en los últimos días (para la curaduría)
  python3 scripts/repetidos.py <edicion.json>     qué carruseles de esa edición repiten tema
"""
import json
import math
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "data" / "carruseles_enviados.json"
DIAS = 7
UMBRAL = 0.30  # ver parecido()

VACIAS = set("""
a al algo ante antes asi aun bajo cada como con contra cual cuando de del desde donde dos durante el ella ellas
ellos en entre era es esa ese eso esta este esto estos fue fueron ha han hasta hay la las le les lo los mas me
mismo muy ni no nos o otra otro para pero por porque que quien se ser si sin sobre su sus tambien tiene tras un
una uno unos y ya yo
ano anos dia dias semana mes meses hoy ayer manana lunes martes miercoles jueves viernes sabado domingo
enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre
dijo dice segun pidio pide hizo hace tras nuevo nueva nuevos nuevas mil millones millon puntos parte
argentina argentino argentinos argentinas pais nacional nacion gobierno presidente ministro ministra
""".split())


def normal(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def claves(texto):
    """Palabras con contenido, recortadas a 6 letras para juntar singular y plural ("provincias", "provincia")."""
    return {w[:6] for w in normal(texto).split() if len(w) >= 4 and w not in VACIAS and not w.isdigit()}


def texto_tema(t):
    """Dos textos por tema: el título con la portada, y el título con el resumen de la curaduría."""
    ic = t.get("idea_carrusel") or {}
    tit = f"{t.get('titulo', '')} {ic.get('portada', '')}".replace("*", " ").replace("|", " ")
    return (tit, f"{t.get('titulo', '')} {t.get('resumen', '')}")


_IDF = None


def idf():
    """Rareza de cada palabra en todos los temas propuestos hasta ahora: "PASO" o "Famaf" pesan más que "universidad"."""
    global _IDF
    if _IDF is None:
        df, n = {}, 0
        for arch in (RAIZ / "data" / "ediciones").glob("*.json"):
            try:
                temas = json.loads(arch.read_text(encoding="utf-8")).get("temas", [])
            except ValueError:
                continue
            for t in temas:
                n += 1
                for k in claves(" ".join(texto_tema(t))):
                    df[k] = df.get(k, 0) + 1
        _IDF = (df, n)
    df, n = _IDF
    return lambda k: math.log((n + 1) / (df.get(k, 0) + 1))


def _peso(a, b):
    ka, kb = claves(a), claves(b)
    if not ka or not kb:
        return 0.0
    w = idf()
    suma = lambda conj: sum(w(k) for k in conj)
    menor = min(suma(ka), suma(kb))
    return suma(ka & kb) / menor if menor else 0.0


def parecido(ta, tb):
    """Parte de las palabras clave (pesadas por rareza) que comparten dos temas, por título y por resumen.
    Calibrado con las ediciones del 1 al 3/12/2026: las repeticiones reales (PASO, Famaf, Fondo de Asistencia
    Laboral, pobreza de la UCA) dan 0,38 o más; los temas distintos pero vecinos (Ficha Limpia en Entre Ríos
    y la reforma nacional; el veto universitario y el decano de Famaf) dan 0,19 o menos."""
    return max(_peso(ta[0], tb[0]), _peso(ta[1], tb[1]))


def fecha_de(eid):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", eid)
    return date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def enviados(hasta=None, dias=DIAS, salvo=None):
    """Temas que salieron por mail entre `hasta - dias` y `hasta`: lista de {edicion, fecha, id, titulo, texto}."""
    reg = json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else []
    hasta = hasta or date.today()
    out = []
    for eid in reg:
        f = fecha_de(eid)
        if eid == salvo or not f or f > hasta or f < hasta - timedelta(days=dias):
            continue
        arch = RAIZ / "data" / "ediciones" / f"{eid}.json"
        if not arch.exists():
            arch = RAIZ / "data" / "pedidos" / f"{eid}.json"  # carrusel pedido desde el sitio
        if not arch.exists():
            continue
        ed = json.loads(arch.read_text(encoding="utf-8"))
        temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:5]
        nums = sorted({int(p.name.split("-")[0]) for p in (RAIZ / "carruseles" / eid).glob("*-placa-1.png")
                       if p.name.split("-")[0].isdigit()})
        for n in nums:
            if 1 <= n <= len(temas):
                t = temas[n - 1]
                out.append({"edicion": eid, "fecha": f, "id": t.get("id"), "titulo": t.get("titulo", ""), "texto": texto_tema(t)})
    return out


def frenos(ed, eid=None):
    """{tema_id: [motivo]} con los carruseles de la edición que repiten un tema ya enviado."""
    eid = eid or ed.get("id", "")
    if ed.get("tipo") == "especial":
        return {}
    previos = enviados(hasta=fecha_de(eid) or date.today(), salvo=eid)
    out = {}
    for t in ed.get("temas", []):
        if not (t.get("idea_carrusel") or {}).get("portada"):
            continue
        mejor = max(previos, key=lambda p: parecido(texto_tema(t), p["texto"]), default=None)
        if mejor and parecido(texto_tema(t), mejor["texto"]) >= UMBRAL:
            f = mejor["fecha"]
            out[t["id"]] = [f"Soda ya mandó este tema el {f.day}/{f.month} («{mejor['titulo'][:90]}»); "
                            "para volver a mandarlo tiene que pedirlo la redacción como edición especial"]
    return out


def main(args):
    if not args or args[0] == "--lista":
        for p in enviados():
            print(f"{p['fecha'].day}/{p['fecha'].month} · {p['titulo']}")
        return 0
    ed = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    r = frenos(ed, ed.get("id") or Path(args[0]).stem)
    for tid, m in r.items():
        print(f"{tid}: {m[0]}")
    if not r:
        print("Sin temas repetidos.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
