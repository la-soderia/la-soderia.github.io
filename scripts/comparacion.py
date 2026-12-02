#!/usr/bin/env python3
"""Circuito de comparación: el carrusel que armó el motor contra el que publicó la redacción.

Cada vez que J pasa las placas publicadas de un carrusel, se guarda la pareja y un juez que no armó el carrusel
(un agente Opus distinto del autor) anota cada cambio que hizo la redacción, por categoría. Con eso:
  - criterio/comparaciones/<AAAA-MM-DD>-<tema>/ guarda publicado/, motor/ y comparacion.json;
  - criterio/comparaciones/registro.json lleva la cuenta de cambios por carrusel (si con el tiempo baja, el motor aprende);
  - criterio/comparaciones/lecciones.md junta las lecciones: las que se repiten en 2 o más carruseles son "reglas",
    las demás "ejemplos de un caso". La curaduría y el verificador lo leen antes de escribir.

Uso:
  python3 scripts/comparacion.py nuevo <AAAA-MM-DD> <tema_id> <carpeta con las placas publicadas> [<carpeta con las del motor>]
      arma la carpeta y deja comparacion.json para que lo complete el juez
  python3 scripts/comparacion.py resumen
      recalcula registro.json y lecciones.md a partir de todas las comparacion.json

comparacion.json:
{"fecha": "2026-12-02", "tema": "micaela-garcia-pavon", "titulo_publicado": "...", "juez": "Claude Opus, ...",
 "cambios": [{"categoria": "etica|narrativa|escritura|datos|fotos|diseno", "antes": "...", "despues": "...",
              "leccion": "regla general en una línea", "clave": "slug-corto-que-identifica-la-leccion"}],
 "nota": "comentario libre"}
"""
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR = RAIZ / "criterio" / "comparaciones"
CATEGORIAS = {"etica": "Ética", "narrativa": "Narrativa", "escritura": "Escritura", "datos": "Datos",
              "fotos": "Fotos", "diseno": "Diseño"}
IMG = {".png", ".jpg", ".jpeg", ".webp"}


def nuevo(fecha, tema, publicadas, motor=None):
    d = DIR / f"{fecha}-{tema}"
    for sub, origen in (("publicado", publicadas), ("motor", motor)):
        if not origen:
            continue
        (d / sub).mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(sorted(p for p in Path(origen).iterdir() if p.suffix.lower() in IMG), 1):
            shutil.copy(f, d / sub / f"placa-{i}{f.suffix.lower()}")
    c = d / "comparacion.json"
    if not c.exists():
        c.write_text(json.dumps({"fecha": fecha, "tema": tema, "titulo_publicado": "", "juez": "", "cambios": [], "nota": ""},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Listo {d}. Falta que el juez complete {c.relative_to(RAIZ)} y correr 'resumen'.")


def resumen():
    comps = []
    for c in sorted(DIR.glob("*/comparacion.json")):
        try:
            comps.append(json.loads(c.read_text(encoding="utf-8")))
        except json.JSONDecodeError as e:
            print(f"AVISO: {c} no se lee ({e})")
    registro = []
    por_clave = defaultdict(list)
    for x in comps:
        cuenta = defaultdict(int)
        for ch in x.get("cambios", []):
            cuenta[ch.get("categoria", "otro")] += 1
            por_clave[ch.get("clave") or ch.get("leccion", "")[:40]].append((x, ch))
        registro.append({"fecha": x.get("fecha"), "tema": x.get("tema"), "total": sum(cuenta.values()), "por_categoria": dict(cuenta)})
    (DIR / "registro.json").write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")

    reglas, ejemplos = [], []
    for clave, usos in por_clave.items():
        (reglas if len({u[0].get("tema") for u in usos}) >= 2 else ejemplos).append((clave, usos))
    lin = ["# Lecciones de la redacción (comparaciones del motor contra lo publicado)", "",
           "Lo genera `scripts/comparacion.py resumen`. No editar a mano.", "",
           "## Cambios de la redacción por carrusel", "",
           "Si el motor aprende, este número baja.", "", "| Fecha | Tema | Cambios | " + " | ".join(CATEGORIAS.values()) + " |",
           "|---|---|---|" + "---|" * len(CATEGORIAS)]
    for r in registro:
        lin.append(f"| {r['fecha']} | {r['tema']} | {r['total']} | " + " | ".join(str(r["por_categoria"].get(k, 0)) for k in CATEGORIAS) + " |")

    def bloque(titulo, items):
        lin.extend(["", f"## {titulo}", ""])
        for cat, nombre in CATEGORIAS.items():
            del_cat = [(c, u) for c, u in items if u[0][1].get("categoria") == cat]
            if not del_cat:
                continue
            lin.extend([f"### {nombre}", ""])
            for clave, usos in del_cat:
                ch = usos[-1][1]
                temas = ", ".join(sorted({u[0].get("tema", "") for u in usos}))
                lin.append(f"- **{ch.get('leccion', clave)}** ({temas}). Antes: «{ch.get('antes', '')}». Publicado: «{ch.get('despues', '')}».")
            lin.append("")

    bloque("Reglas (se repitieron en 2 carruseles o más)", reglas)
    bloque("Ejemplos de un solo caso (todavía no son regla)", ejemplos)
    (DIR / "lecciones.md").write_text("\n".join(lin) + "\n", encoding="utf-8")
    print(f"{len(comps)} comparaciones, {len(reglas)} reglas y {len(ejemplos)} ejemplos. Último total de cambios: "
          + (str(registro[-1]['total']) if registro else "-"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["nuevo"] and len(a) >= 4:
        nuevo(a[1], a[2], a[3], a[4] if len(a) > 4 else None)
    elif a[:1] == ["resumen"]:
        resumen()
    else:
        print(__doc__)
        sys.exit(1)
