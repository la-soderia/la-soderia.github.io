#!/usr/bin/env python3
"""Pedido de un carrusel desde el sitio (botón "Crear carrusel" de cada idea, 29/12/2026).

El botón abre un issue ya escrito en el repo, con una línea "pedido: <edición>/<tema>". El workflow pedido.yml
corre este script, que arma data/pedidos/<edición>-p<número de issue>.json, una edición especial con esa sola idea.
De ahí en más sigue el camino de siempre: fotos y borrador, verificador independiente y aviso por mail.

Uso:
  ISSUE_CUERPO="pedido: 2026-12-29-11/tema-tal" python3 scripts/pedido.py <número de issue>
Imprime la ruta del pedido. Sale con código 1 y el motivo en stderr si el pedido no se entiende, y con
código 2 si ese mismo carrusel ya está pedido y en marcha.
"""
import copy
import json
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LINEA = re.compile(r"^pedido: (\d{4}-\d{2}-\d{2}-\d{2}[a-z]?)/([a-z0-9][a-z0-9-]{2,120})\s*$", re.M)


def armar(cuerpo, numero, raiz=RAIZ):
    m = LINEA.search((cuerpo or "").replace("\r", ""))
    if not m:
        raise ValueError("el pedido no trae la línea «pedido: edición/tema»")
    eid, tid = m.groups()
    arch = raiz / "data" / "ediciones" / f"{eid}.json"
    if not arch.exists():
        raise ValueError(f"no existe la edición {eid}")
    ed = json.loads(arch.read_text(encoding="utf-8"))
    tema = next((t for t in ed.get("temas") or [] if t.get("id") == tid), None)
    if not tema or not isinstance(tema.get("idea_carrusel"), dict) or not tema["idea_carrusel"].get("portada"):
        raise ValueError(f"la edición {eid} no tiene una idea de carrusel para {tid}")
    tema = copy.deepcopy(tema)
    portada = re.sub(r"\s+", " ", tema["idea_carrusel"]["portada"].replace("*", "").replace("|", " ")).strip()
    return {"id": f"{eid}-p{int(numero)}", "tipo": "especial", "pedido": {"issue": int(numero), "edicion": eid, "tema": tid},
            "titulo_aviso": f"Carrusel pedido · {portada}", "generado": ed.get("generado", ""), "claves": [], "temas": [tema]}


def en_curso(ped, raiz=RAIZ):
    """Número del pedido anterior del mismo tema que todavía no tiene verificación, o None."""
    for p in sorted((raiz / "data" / "pedidos").glob("*.json")):
        otro = json.loads(p.read_text(encoding="utf-8"))
        a, b = otro.get("pedido") or {}, ped["pedido"]
        if (a.get("edicion"), a.get("tema")) == (b["edicion"], b["tema"]) and a.get("issue") != b["issue"] \
                and not (raiz / "data" / "verificacion" / p.name).exists():
            return a.get("issue")
    return None


def main(a):
    try:
        ped = armar(os.environ.get("ISSUE_CUERPO", ""), a[0])
        previo = en_curso(ped)
        if previo:
            print(f"ese carrusel ya está pedido y en marcha (#{previo}); llega un solo mail", file=sys.stderr)
            return 2
    except (ValueError, IndexError) as ex:
        print(str(ex), file=sys.stderr)
        return 1
    ruta = RAIZ / "data" / "pedidos" / f"{ped['id']}.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(ped, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(ruta.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
