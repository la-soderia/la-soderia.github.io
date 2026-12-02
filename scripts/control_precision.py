#!/usr/bin/env python3
"""Control de precisión de Soda: las reglas de la redacción, convertidas en código.

Revisa el texto redactado de una edición (títulos, resúmenes, "por qué importa",
claves e ideas de carrusel) y sale con código 1 si encuentra una falla. La
curaduría no publica hasta que este control da 0 fallas.

Uso:
    python3 scripts/control_precision.py                      # data/edicion.json
    python3 scripts/control_precision.py data/ediciones/X.json
    python3 scripts/control_precision.py --todas              # todas las ediciones (solo informa)

Reglas (ver CURADURIA.md y CRITERIO-SODA.md):
  1. Nunca "según [medio]".
  2. Jamás "un/una" para algo identificable (un juez, una fiscalía, un informe...).
  3. Siglas desarrolladas la primera vez: "Instituto ... (INDEC)".
  4. Estilo: sin "no es X, sino Y", sin dos puntos, sin "en resumen" o "en definitiva".
  5. 5 temas con idea de carrusel completa (portada y 3 placas o más), ordenados por prioridad: salen los 3 primeros que pasen la verificación.
  6. A las 15, carruseles distintos de los de las 11.
  7. Portada gancho: hasta 8 palabras sin contar un remate entre paréntesis; no explica
     la noticia y da ganas de entrar (la noticia va en la placa 2). Con cifras (la placa
     de estadística de los internacionales) el tope es 14.
  8. Las portadas (y cada golpe de la portada en dos golpes) van sin punto final.
  9. El arte no lleva la fecha como elemento gráfico (el arte "vertigo" lo completa arte_auto.py en GitHub).
 10. Las placas no llevan notas internas ("Pendiente", "cuando se confirme"...).
 12. La portada no califica a un acusado o condenado ("el otro femicida"): lo nombra; el rol jurídico va en la volanta.
 11. La fecha va dentro de la oración, en texto normal: ninguna placa empieza con una fecha ("El martes 1 de
     diciembre", "Desde el 1 de enero", "Hoy", "Ayer"...) ni lleva una fecha entre *asteriscos* (negrita).
Las excepciones legítimas se agregan en data/control_excepciones.json.
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"

GENERICOS = (
    "juez|jueza|fiscal|fiscala|fiscalía|juzgado|tribunal|camarista|"
    "informe|encuesta|estudio|relevamiento|consultora|"
    "funcionario|funcionaria|ministro|ministra|ministerio|secretario|secretaria|"
    "diputado|diputada|senador|senadora|legislador|legisladora|"
    "intendente|intendenta|gobernador|gobernadora|vocero|vocera|"
    "organismo|dependencia"
)
RE_GENERICO = re.compile(rf"\b(un|una)\s+({GENERICOS})\b", re.I)
RE_SINO = re.compile(r"\bno\s+(es|son|era|fue|se\s+trata\s+de)\b[^.;]{1,80}?,?\s+sino\b", re.I)
RE_CIERRE = re.compile(r"\b(en\s+resumen|en\s+definitiva|en\s+síntesis)\b", re.I)
RE_SIGLA = re.compile(r"(?<![\w(])([A-ZÁÉÍÓÚÑ]{3,}[0-9]?)(?![\w)])")
MAX_PALABRAS_PORTADA = 8
MAX_PALABRAS_ESTADISTICA = 14
RE_DOS_PUNTOS = re.compile(r":(?!\d)")  # deja pasar horas (11:30)

MEDIOS_BASE = [
    "La Nación", "Clarín", "Página/12", "Página 12", "Infobae", "Perfil", "Ámbito",
    "El Cronista", "elDiarioAR", "Letra P", "La Política Online", "LPO", "TN", "A24",
    "C5N", "Crónica", "MDZ", "Minuto Uno", "El Destape", "Chequeado", "Revista Crisis",
    "Revista Cítrica", "Tiempo Argentino", "La Izquierda Diario", "Noticias Argentinas",
    "Télam", "Reuters", "AFP", "EFE", "Bloomberg", "El País", "Río Negro", "Parlamentario",
]


DIAS_SEM = "lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo"
MESES = "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre"
_FECHA = (rf"(?:(?:{DIAS_SEM})(?:\s+\d{{1,2}}(?:\s+de\s+(?:{MESES}))?)?|\d{{1,2}}\s+de\s+(?:{MESES})(?:\s+de\s+\d{{4}})?"
          rf"|\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?)")
RE_FECHA = re.compile(rf"\b{_FECHA}\b", re.I)
RE_ABRE_CON_FECHA = re.compile(
    rf"^[\W_]*(?:(?:hoy|ayer|anoche|anteayer|antes\s+de\s+ayer|esta\s+(?:mañana|tarde|noche))\b"
    rf"|(?:(?:el|este|desde\s+el|desde|hasta\s+el|a\s+partir\s+del|para\s+el|durante\s+el)\s+)(?:pasado\s+)?{_FECHA}\b"
    rf"|(?:en|desde|durante)\s+(?:{MESES})\b)", re.I)


CALIFICATIVO = re.compile(r"\b(femicidas?|asesin[oa]s?|violador(es)?|homicidas?|monstruos?|bestias?|depravad[oa]s?|degenerad[oa]s?)\b", re.I)


def falla_fecha(texto):
    """Regla 11: motivo si la placa abre con una fecha o lleva una fecha en negrita; None si está bien."""
    for parte in str(texto).split("|"):
        if RE_ABRE_CON_FECHA.match(parte.strip()):
            return "la placa abre con una fecha (va primero el sujeto y el hecho; la fecha, dentro de la oración)"
    segs = str(texto).split("*")
    for seg in segs[1::2]:
        if RE_FECHA.search(seg):
            return "fecha en negrita (la fecha va en texto normal, dentro de la oración)"
    return None


def cargar_json(p, defecto):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def medios():
    nombres = set(MEDIOS_BASE)
    f = cargar_json(DATA / "fuentes.json", {})
    for item in (f.get("medios", []) if isinstance(f, dict) else f) or []:
        if isinstance(item, dict) and item.get("nombre"):
            nombres.add(item["nombre"])
    return sorted(nombres, key=len, reverse=True)


def texto_placa(p):
    """Todo el texto de una placa, sea un string o una placa con diseño (dict)."""
    if isinstance(p, dict):
        partes = [p.get(c, "") for c in ("titulo", "rotulo", "texto", "cita", "cita_rotulo")]
        for h in p.get("hitos") or []:
            partes += [h.get("fecha", ""), h.get("texto", ""), h.get("nombre", "")]
        for sec in p.get("secciones") or []:
            partes += [sec.get("titulo", ""), sec.get("rotulo", ""), sec.get("texto", "")]
        return " ".join(str(x) for x in partes if x)
    return str(p or "")


def textos(ed):
    """(ruta, texto) de todo lo redactado por la curaduría, en orden de lectura."""
    for i, c in enumerate(ed.get("claves", []) or []):
        if isinstance(c, dict) and c.get("texto"):
            yield f"claves[{i}]", c["texto"]
    for i, t in enumerate(ed.get("temas", []) or []):
        tid = t.get("id", i)
        for campo in ("titulo", "resumen", "por_que_importa"):
            if t.get(campo):
                yield f"{tid}.{campo}", t[campo]
        ic = t.get("idea_carrusel") or {}
        for campo in ("enfoque", "portada", "copy"):
            if ic.get(campo):
                yield f"{tid}.carrusel.{campo}", ic[campo]
        for j, pl in enumerate(ic.get("placas", []) or []):
            yield f"{tid}.carrusel.placa{j + 1}", texto_placa(pl)


def controlar(ed, exc):
    fallas = []
    lista_medios = medios()
    re_segun = re.compile(
        r"\bsegún\s+(?:el\s+diario\s+|la\s+agencia\s+|el\s+portal\s+|la\s+revista\s+)?("
        + "|".join(re.escape(m) for m in lista_medios) + r")\b", re.I)
    siglas_ok = set(exc.get("siglas", []))
    frases_ok = [s.lower() for s in exc.get("frases", [])]
    vistas = set()

    for ruta, txt in textos(ed):
        plano = txt.replace("*", "")
        bajo = plano.lower()
        def marcar(regla, m):
            frag = plano[max(0, m.start() - 35): m.end() + 35].replace("\n", " ")
            if any(f in bajo for f in frases_ok if f in frag.lower()):
                return
            fallas.append((ruta, regla, frag.strip()))
        for m in re_segun.finditer(plano):
            marcar('"según [medio]"', m)
        for m in RE_GENERICO.finditer(plano):
            marcar(f'genérico "{m.group(0)}" (decir cuál o quién)', m)
        for m in RE_SINO.finditer(plano):
            marcar('"no es X, sino Y"', m)
        for m in RE_CIERRE.finditer(plano):
            marcar("cierre de resumen", m)
        if ".carrusel." not in ruta or ruta.endswith(".copy"):
            for m in RE_DOS_PUNTOS.finditer(plano):
                marcar("dos puntos", m)
        # Siglas: la primera aparición en la edición tiene que estar entre paréntesis
        for m in re.finditer(r"\(([A-ZÁÉÍÓÚÑ]{2,}[0-9]?)\)", plano):
            vistas.add(m.group(1))
        for m in RE_SIGLA.finditer(plano):
            s = m.group(1)
            if s in vistas or s in siglas_ok or re.fullmatch(r"[IVXLCDM]+", s):
                continue
            # Palabras en mayúsculas pegadas a otras en mayúsculas = texto destacado, no sigla
            antes = re.search(r"([A-ZÁÉÍÓÚÑ]+)[\s,.–-]+$", plano[:m.start()])
            despues = re.match(r"[\s,.–-]+([A-ZÁÉÍÓÚÑ]+)\b", plano[m.end():])
            if antes or despues:
                continue
            vistas.add(s)
            marcar(f'sigla "{s}" sin desarrollar la primera vez', m)
    # Regla 5: tienen que ser 3 ideas de carrusel completas (se convierten solas en placas)
    completas = 0
    for t in ed.get("temas", []) or []:
        ic = t.get("idea_carrusel") or {}
        placas = [texto_placa(p) for p in (ic.get("placas") or []) if texto_placa(p).strip()]
        for k, p in enumerate(placas, 1):  # Regla 10: nada de notas internas en lo que se publica
            if re.search(r"pendiente|cuando se confirme|completar|\bTODO\b", str(p), re.I):
                fallas.append((f"{t.get('id')}.carrusel.placa{k}", "nota interna en una placa", str(p)[:80]))
        if str(ic.get("portada") or "").strip() and len(placas) >= 3:
            completas += 1
    if completas < 5:
        fallas.append(("carruseles", "faltan ideas de carrusel",
                       f"hay {completas} con portada y 3 placas o más; tienen que ser 5, ordenadas por prioridad (salen los 3 primeros que verifique el verificador)"))
    # Regla 6: la edición de las 15 propone 3 carruseles DISTINTOS de los de las 11 (la redacción quiere 6 por día)
    eid = str(ed.get("id", ""))
    if eid.endswith("-15"):
        manana = cargar_json(DATA / "ediciones" / f"{eid[:-3]}-11.json", {})
        def ids(e):
            return [t.get("id") for t in (e.get("temas") or []) if (t.get("idea_carrusel") or {}).get("portada")][:5]
        repetidos = set(ids(ed)) & set(ids(manana))
        if repetidos:
            fallas.append(("carruseles", "carrusel repetido de las 11",
                           "a las 15 van temas nuevos; se repiten " + ", ".join(sorted(repetidos))))
    # Regla 7: portada gancho, como Vértigo. Corta, no explica, da ganas de entrar (J, 2/12/2026).
    for t in ed.get("temas", []) or []:
        port = str((t.get("idea_carrusel") or {}).get("portada") or "")
        plano = port.replace("*", "").replace("|", " ")
        # El remate entre paréntesis es parte del gancho ("Delitos graves… (y cómo lidiar con ellos)")
        n = len(re.sub(r"\([^)]*\)", " ", plano).split())
        # La placa de estadística de los internacionales lleva cifras y necesita más lugar
        tope = MAX_PALABRAS_ESTADISTICA if re.search(r"\d", plano) else MAX_PALABRAS_PORTADA
        # Regla 8: las portadas no llevan punto final (pedido de J, 2/12/2026)
        for parte in [x.strip() for x in port.replace("*", "").split("|")]:
            if parte.endswith(".") and not parte.endswith("..."):
                fallas.append((f"{t.get('id')}.carrusel.portada", "portada con punto final", parte[-60:]))
        # Regla 12: en la portada se nombra al acusado o condenado con su rol jurídico, nunca un calificativo
        # ("Perpetua para el otro femicida" se publicó como "Perpetua para Néstor Pavón", J, 2/12/2026)
        m = CALIFICATIVO.search(plano)
        if m:
            fallas.append((f"{t.get('id')}.carrusel.portada", "calificativo en la portada",
                           f"«{m.group(0)}»: va el nombre de la persona y, en la volanta, su rol jurídico (condenado, coautor, imputado)"))
        if n > tope:
            fallas.append((f"{t.get('id')}.carrusel.portada", "portada que explica de más",
                           f"{n} palabras (hasta {tope}); la portada engancha y la noticia va en la placa 2: \"{plano.strip()[:80]}\""))
    arte = cargar_json(DATA / "fotos" / f"{ed.get('id', '')}.json", {})
    # Regla 11: la fecha no abre la placa ni va en negrita (salvo ediciones ya aprobadas, en "fecha_ediciones" de las excepciones)
    for t in ([] if str(ed.get("id", "")) in exc.get("fecha_ediciones", []) else ed.get("temas", []) or []):
        ic = t.get("idea_carrusel") or {}
        for j, pl in enumerate(ic.get("placas", []) or []):
            if isinstance(pl, dict):  # en la cronología la fecha va como rótulo de cada hito (así se publicó Micaela)
                pl = texto_placa(dict(pl, hitos=[dict(h, fecha="") for h in pl.get("hitos") or []]))
            m = falla_fecha(pl)
            if m:
                fallas.append((f"{t.get('id')}.carrusel.placa{j + 1}", "fecha mal puesta", f"{m}: «{str(pl)[:70]}»"))
        a = arte.get(t.get("id")) if isinstance(arte, dict) else None
        for k, sl in enumerate((a or {}).get("slides") or [] if isinstance(a, dict) else [], 1):
            for campo in ("titulo", "texto"):
                m = falla_fecha(sl.get(campo, "")) if sl.get(campo) else None
                if m:
                    fallas.append((f"{t.get('id')}.arte.placa{k}", "fecha mal puesta", f"{m}: «{str(sl[campo])[:70]}»"))
    # Regla 9: el arte del estilo de Soda lo completa GitHub (arte_auto.py); si la curaduría lo escribe, va sin fecha
    for tid, a in (arte.items() if isinstance(arte, dict) else []):
        if isinstance(a, dict) and "fecha" in a:
            fallas.append((f"{tid}.arte", "fecha en las placas", "nunca va la fecha como elemento gráfico"))
    for tid, a in (arte.items() if isinstance(arte, dict) else []):
        port = str((a or {}).get("portada") or "") if isinstance(a, dict) else ""
        for parte in [x.strip() for x in port.replace("*", "").split("|")]:
            if parte.endswith(".") and not parte.endswith("..."):
                fallas.append((f"{tid}.arte.portada", "portada con punto final", parte[-60:]))
    return fallas


def main(args):
    exc = cargar_json(DATA / "control_excepciones.json", {})
    if args and args[0] == "--todas":
        archivos = sorted((DATA / "ediciones").glob("*.json"))
        total = 0
        for a in archivos:
            f = controlar(cargar_json(a, {}), exc)
            total += len(f)
            print(f"{a.name}: {len(f)} fallas")
            for ruta, regla, frag in f:
                print(f"   - {ruta} · {regla} · «{frag}»")
        print(f"\nTotal: {total} fallas en {len(archivos)} ediciones.")
        return 0
    archivo = Path(args[0]) if args else DATA / "edicion.json"
    fallas = controlar(cargar_json(archivo, {}), exc)
    if not fallas:
        print(f"OK · {archivo.name} pasa el control de precisión.")
        return 0
    print(f"FRENADO · {archivo.name} tiene {len(fallas)} fallas. Corregir y volver a correr:")
    for ruta, regla, frag in fallas:
        print(f"  - {ruta} · {regla} · «{frag}»")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
