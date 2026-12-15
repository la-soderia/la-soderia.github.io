#!/usr/bin/env python3
"""Gate de verificación independiente de los carruseles.

Otro agente (no el que redactó) escribe data/verificacion/<id-edicion>.json:
  {"edicion": id, "hora": ISO, "carruseles": {tema_id: {"estado": "ok"|"frenar", "motivos": [..],
                                                         "correcciones": [{"placa": n, "antes": "..", "despues": ".."}]}}}

Este script, antes de dibujar el aviso:
  - aplica las correcciones (reemplazo de texto) en las placas de data/fotos/<id>.json (slides, en el lugar)
    y en la idea_carrusel de una copia de la edición, salida/edicion_verificada.json (la edición original no se toca);
  - además de las correcciones de texto, cada carrusel puede traer "fotos": {numero_de_placa: "ruta/del/banco.jpg"}
    (cambia la foto de esa placa por una del banco de fotos, data/fotos/<id>.json -> "banco"; "3.2" pone la ficha
    del hito 2 de la cronología de la placa 3), "placas_nuevas":
    lista completa de textos que reemplaza idea_carrusel.placas (las placas del arte automático se rearman con los
    textos nuevos y conservan sus fotos) y "copy" nuevo para el posteo;
  - vuelve a correr control_arte y control_precision sobre el resultado: un carrusel que no pasa queda en
    "frenados_control" de la edición copiada (y el aviso no lo manda; entra el siguiente que esté ok);
  - frena también los temas que Soda ya mandó en los últimos 7 días (scripts/repetidos.py);
  - imprime "VERIFICADA <ruta>" si existe la verificación, o "SIN_VERIFICACION" si todavía no está.
`placa` es el número de placa del carrusel (1 = portada). El `antes` se busca primero en esa placa y, si no está
ahí, en cualquier placa y en la idea_carrusel; tolera que el texto tenga asteriscos de negrita que el verificador no puso.
Una corrección que no se encuentra no se aplica y queda avisada en el campo "correcciones_no_aplicadas".

Uso: python3 scripts/verificacion.py [edicion.json]
"""
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arte_auto  # noqa: E402
import control_arte  # noqa: E402
import control_precision  # noqa: E402
import repetidos  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CAMPOS_SLIDE = ("titulo", "texto", "rotulo", "cita", "cita_rotulo")


def ruta_verificacion(eid):
    return RAIZ / "data" / "verificacion" / f"{eid}.json"


def leer(eid):
    p = ruta_verificacion(eid)
    if not p.exists():
        return None
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    return v if isinstance(v, dict) else None


def _patron(antes):
    return re.compile(r"\*?".join(re.escape(c) for c in antes.replace("*", "")))


def reemplazar(texto, antes, despues):
    """Reemplaza `antes` en `texto` aunque el texto lleve asteriscos en el medio. Devuelve (texto, cambió)."""
    if not isinstance(texto, str) or not antes:
        return texto, False
    if antes in texto:
        return texto.replace(antes, despues), True
    nuevo, n = _patron(antes).subn(lambda m: despues, texto, count=1)
    return nuevo, bool(n)


def _en_slide(s, antes, despues):
    hecho = False
    for c in CAMPOS_SLIDE:
        if c in s:
            s[c], h = reemplazar(s[c], antes, despues)
            hecho = hecho or h
    for hito in s.get("hitos") or []:
        for c in ("texto", "fecha", "nombre"):
            if c in hito:
                hito[c], h = reemplazar(hito.get(c), antes, despues)
                hecho = hecho or h
    for sec in s.get("secciones") or []:
        for c in ("titulo", "rotulo", "texto"):
            if c in sec:
                sec[c], h = reemplazar(sec.get(c), antes, despues)
                hecho = hecho or h
    return hecho


def _en_idea(ic, antes, despues):
    hecho = False
    for c in ("portada", "enfoque", "copy"):
        if c in ic:
            ic[c], h = reemplazar(ic[c], antes, despues)
            hecho = hecho or h
    placas = ic.get("placas") or []
    for i, p in enumerate(placas):
        if isinstance(p, dict):
            h = _en_slide(p, antes, despues)
        else:
            placas[i], h = reemplazar(p, antes, despues)
        hecho = hecho or h
    return hecho


def aplicar(archivo):
    ed = json.loads(Path(archivo).read_text(encoding="utf-8"))
    eid = ed.get("id") or Path(archivo).stem
    ver = leer(eid)
    if ver is None:
        return None
    ed2 = copy.deepcopy(ed)
    fj = RAIZ / "data" / "fotos" / f"{eid}.json"
    arte = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
    no_aplicadas = []
    for tid, v in (ver.get("carruseles") or {}).items():
        if not isinstance(v, dict) or v.get("estado") != "ok":
            continue
        tema = next((t for t in ed2.get("temas", []) if t.get("id") == tid), None)
        a = arte.get(tid) if isinstance(arte.get(tid), dict) else None
        ic = (tema or {}).get("idea_carrusel") or {}
        # textos nuevos: reemplazan las placas de la idea y rearman el texto de las placas del arte automático
        if isinstance(v.get("placas_nuevas"), list) and v["placas_nuevas"] and tema:
            ic["placas"] = [x if isinstance(x, dict) else str(x) for x in v["placas_nuevas"]]
            if a and a.get("auto"):
                viejas = a.get("slides") or []
                nuevas = arte_auto.slides_de(ic)
                for i, sl in enumerate(nuevas):
                    sl["foto"] = viejas[i].get("foto") if i < len(viejas) else None
                    for k, h in enumerate(sl.get("hitos") or []):  # las fichas ya elegidas se conservan
                        vh = (viejas[i].get("hitos") or []) if i < len(viejas) else []
                        if "ficha" not in h and k < len(vh) and isinstance(vh[k].get("ficha"), int):
                            h["ficha"] = vh[k]["ficha"]
                    if i < len(viejas) and viejas[i].get("foto_alto") and sl["layout"] == "portada":
                        sl["foto_alto"] = viejas[i]["foto_alto"]
                    if i < len(viejas) and viejas[i].get("foto_franja") and sl["layout"] == "texto":
                        sl["foto_franja"] = True
                a["slides"] = nuevas
            else:
                no_aplicadas.append(f"{tid}: placas_nuevas cambió la idea pero el arte es hecho a mano; revisar las placas del arte")
        if v.get("copy") and tema:
            ic["copy"] = str(v["copy"])
        for k, ruta in (v.get("fotos") or {}).items():
            hito = None  # "3.2": la ficha del hito 2 de la placa 3 (cronología)
            try:
                n, _, hh = str(k).partition(".")
                n, hito = int(n), (int(hh) if hh else None)
            except ValueError:
                n = 0
            slides = (a or {}).get("slides") or []
            if not (a and 1 <= n <= len(slides)):
                no_aplicadas.append(f"{tid}, placa {k}: no existe esa placa para cambiar la foto")
                continue
            ruta = str(ruta).replace("\\", "/")
            if not (RAIZ / ruta).exists():
                no_aplicadas.append(f"{tid}, placa {n}: la foto {ruta} no existe")
                continue
            idx = next((i for i, f in enumerate(a.get("fotos") or []) if f.get("archivo") == ruta), None)
            if idx is None:
                b = next((x for x in a.get("banco") or [] if x.get("archivo") == ruta), {})
                a.setdefault("fotos", []).append({
                    "archivo": ruta, "medio": b.get("medio", ""), "fecha": b.get("fecha", ""), "nota_url": b.get("nota_url", ""),
                    "que_muestra": (b.get("epigrafe") or "Foto elegida del banco") + " (elegida por el verificador)",
                    "foco": [0.5, 0.4], "color": True, "tam": b.get("tam")})
                idx = len(a["fotos"]) - 1
            if hito is None:
                slides[n - 1]["foto"] = idx
                sl = slides[n - 1]
                if sl.get("layout") == "texto":  # si la foto nueva no da para ir a sangre, va en franja (y al revés)
                    sl.pop("foto_franja", None)
                    try:
                        t = control_arte.tam_imagen(RAIZ / ruta)
                        if control_arte.escala(t, control_arte.caja_de(sl)) > control_arte.limite_de(sl):
                            sl["foto_franja"] = True
                    except Exception:
                        pass
            elif 1 <= hito <= len(slides[n - 1].get("hitos") or []):
                slides[n - 1]["hitos"][hito - 1]["ficha"] = idx
                slides[n - 1]["hitos"][hito - 1]["color"] = False
            else:
                no_aplicadas.append(f"{tid}, placa {n}: no tiene el hito {hito} para poner la ficha")
        for c in v.get("correcciones") or []:
            antes, despues, n = c.get("antes", ""), c.get("despues", ""), c.get("placa")
            hecho = False
            slides = (a or {}).get("slides") or []
            if isinstance(n, int) and 1 <= n <= len(slides):
                hecho = _en_slide(slides[n - 1], antes, despues)
            if not hecho:  # no estaba en esa placa: se busca en todas
                for s in slides:
                    hecho = _en_slide(s, antes, despues) or hecho
            if tema and _en_idea(tema.get("idea_carrusel") or {}, antes, despues):
                hecho = True
            if not hecho:
                no_aplicadas.append(f"{tid}, placa {n}: no se encontró «{antes[:60]}»")
    if no_aplicadas:
        for x in no_aplicadas:
            print("AVISO corrección no aplicada: " + x, file=sys.stderr)
    ed2["correcciones_no_aplicadas"] = no_aplicadas
    ed2["verificada"] = True  # el verificador puede cambiar la portada (regla 23 solo mira a la curaduría)
    if arte:
        fj.write_text(json.dumps(arte, ensure_ascii=False, indent=1), encoding="utf-8")
    salida = RAIZ / "salida"
    salida.mkdir(exist_ok=True)
    destino = salida / "edicion_verificada.json"
    destino.write_text(json.dumps(ed2, ensure_ascii=False, indent=1), encoding="utf-8")
    # Los controles de la ley vuelven a correr sobre lo ya corregido
    control_arte.main([str(destino)])
    exc = control_precision.cargar_json(RAIZ / "data" / "control_excepciones.json", {})
    frenados = {}
    for ruta, regla, frag in control_precision.controlar(ed2, exc):
        tid = next((t["id"] for t in ed2.get("temas", []) if ruta.startswith(t.get("id", "\0") + ".")), None)
        if tid and (".carrusel." in ruta or ".arte" in ruta):
            m = re.search(r"(placa\d+|portada)$", ruta)
            donde = {"portada": "la portada"}.get(m.group(1), f"la placa {m.group(1)[5:]}") if m else "el carrusel"
            txt = f"En {donde}: {regla}"
            if txt not in frenados.setdefault(tid, []):
                frenados[tid].append(txt)
    # Un tema que Soda ya mandó en los últimos días no vuelve a salir (pedido de la redacción, 3/12/2026)
    for tid, motivos in repetidos.frenos(ed2, eid).items():
        frenados.setdefault(tid, []).extend(motivos)
    ed2["frenados_control"] = frenados
    destino.write_text(json.dumps(ed2, ensure_ascii=False, indent=1), encoding="utf-8")
    return destino


def main(args):
    archivo = Path(args[0]) if args else RAIZ / "data" / "edicion.json"
    d = aplicar(archivo)
    if d is None:
        print("SIN_VERIFICACION")
        return 0
    print(f"VERIFICADA {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
