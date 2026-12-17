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
 13. Cifra sin fuente: cada número de las placas (penas, montos, porcentajes, cantidades de personas, normas) tiene
     que estar en el texto de alguna nota completa de las fuentes del tema (data/notas), en data/primarias o en las
     "fuentes" de data/verificacion/<id>.json. No cuentan los años ni los días de fecha ni las horas. Se escriben en
     letras (cinco, treinta y cinco) o en cifras (50.750, 50,7 %, US$50.750 millones) y se comparan por valor.
     Las excepciones van en data/control_excepciones.json ("cifras": [...] o "cifras_temas": {"tema_id": [...]}).
 14. Sin insultos ni agravios (3/12/2026): los hechos se cuentan con dureza, pero nunca se insulta a nadie ni a ningún
     funcionario nacional (scripts/insultos.py). No mira las citas textuales entre comillas.
 11. La fecha va dentro de la oración, en texto normal: ninguna placa empieza con una fecha ("El martes 1 de
     diciembre", "Desde el 1 de enero", "Hoy", "Ayer"...) ni lleva una fecha entre *asteriscos* (negrita).
 15. Afirmación absoluta sin respaldo (8/12/2026, error de senadores: "sin registro", "nadie lo puede probar").
     Las frases de inexistencia ("sin registro", "no hay pruebas", "nadie puede probar") y las absolutas ("nunca",
     "jamás", "nadie", "ningún", "único") solo pasan si una fuente del tema lo dice con esas mismas palabras: notas
     completas, primarias, "fuentes" o "respaldo" de la verificación. No mira las citas textuales entre comillas.
 17. Oraciones de hasta 15 palabras en las placas (10/12/2026, referencia Corta: que no quede un choclo de texto; bajó de 25 a 15 el 17/12/2026, pedido de J).
 20. Ninguna placa interior pasa de 40 palabras (estudio de Corta, 14/12/2026; bajó de 70 a 40 el 17/12/2026, pedido de J: Corta escribe 34 por placa).
 21. Si el carrusel cuenta algo del Gobierno nacional con la voz de otra persona, una placa dice qué dijo o respondió el
     Gobierno ("¿Qué dijo el Gobierno?", "lo niega", "no respondió"), con el dato que lo contradice.
 22. El dato mensual del INDEC no va solo: va contra lo que prometió o dijo el Gobierno (promesa, chequeo o su voz) o con
     la voz de a quién le pasa. Solo, rinde 0,15 veces la mediana en Corta. Las ediciones anteriores a estas reglas van en
     "corta_ediciones" de data/control_excepciones.json.
     Las citas textuales entre comillas no cuentan.
 18. Cada placa interior de texto arranca con una entrada de hasta 6 palabras: "Título|texto" o "titulo" en la placa
     con diseño. Sin entrada solo pasan las placas de menos de 12 palabras.
 19. Una placa con cifras lleva "fuente" (placa con diseño, {"layout": "texto", "titulo", "texto", "fuente"}), que se
     dibuja en vertical sobre el borde derecho. La fuente es el organismo, el informe o el documento, nunca un medio solo.
 16. Respaldo frase por frase y dudas resueltas (8/12/2026, manual UNESCO de periodismo de investigación: "¿cómo
     sabés esto?"). Solo corre cuando ya hay verificación del tema en "ok": cada placa de texto (salvo la portada y la
     pregunta del cierre) tiene que tener en "respaldo" al menos una fuente con la frase textual que la sostiene, y
     ninguna "duda" del verificador puede quedar sin resolver. Un amarillo no se publica.
Las excepciones legítimas se agregan en data/control_excepciones.json.
"""
import json
import re
import sys
import unicodedata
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


SIN_NOTAS = []  # (edición, tema) sin ninguna nota completa que leer: la regla 13 no pudo chequear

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


def solo_medios():
    """Los medios periodísticos (sin los organismos oficiales ni las organizaciones de data/fuentes.json): la regla 19
    no deja poner un medio como fuente de una placa, pero sí el INDEC o el Boletín Oficial (verificador, 10/12/2026)."""
    nombres = set(MEDIOS_BASE)
    f = cargar_json(DATA / "fuentes.json", {})
    for item in (f.get("medios", []) if isinstance(f, dict) else f) or []:
        if isinstance(item, dict) and item.get("nombre") and item.get("tipo", "medio") == "medio":
            nombres.add(item["nombre"])
    return nombres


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
        partes = [p.get(c, "") for c in ("titulo", "rotulo", "texto", "cita", "cita_rotulo", "circulo", "veredicto", "paso",
                                          "nombre", "cargo")]
        for f in p.get("filas") or []:  # promesa
            partes += [f.get("que", ""), f.get("prometido", ""), f.get("real", "")]
        for it in p.get("items") or []:  # servicio
            partes += [it.get("rotulo", ""), it.get("texto", "")]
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


# ---------------------------------------------------------------- Regla 13: cifra sin fuente
UNIDADES = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
            "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "dieciséis": 16, "dieciseis": 16,
            "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintiún": 21,
            "veintidós": 22, "veintidos": 22, "veintitrés": 23, "veintitres": 23, "veinticuatro": 24,
            "veinticinco": 25, "veintiséis": 26, "veintiseis": 26, "veintisiete": 27, "veintiocho": 28,
            "veintinueve": 29, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70,
            "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100, "doscientos": 200, "doscientas": 200,
            "trescientos": 300, "trescientas": 300, "cuatrocientos": 400, "cuatrocientas": 400,
            "quinientos": 500, "quinientas": 500, "seiscientos": 600, "seiscientas": 600, "setecientos": 700,
            "setecientas": 700, "ochocientos": 800, "ochocientas": 800, "novecientos": 900, "novecientas": 900}
ESCALAS = {"mil": 1_000, "millón": 1_000_000, "millon": 1_000_000, "millones": 1_000_000}
_PAL_NUM = "|".join(sorted(list(UNIDADES) + list(ESCALAS), key=len, reverse=True))
RE_NUM_LETRAS = re.compile(rf"(?<![\wáéíóúñ])(?:(?:un\s+)?(?:{_PAL_NUM})(?:\s+y\s+(?:{_PAL_NUM})|\s+(?:{_PAL_NUM}))*)(?![\wáéíóúñ])", re.I)
RE_NUM_CIFRAS = re.compile(r"(?<![\wáéíóúñ.,])(?<![A-Za-z]-)(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)(?![\wáéíóúñ]|[°º]|ª)"
                           r"(?:\s*(mil\s+millones|miles\s+de\s+millones|millones|millón|mil|billones|billón)\b)?", re.I)
RE_FECHAS_FUERA = re.compile(
    rf"\b\d{{1,2}}\s*(?:[°º])?\s+de\s+(?:{MESES})(?:\s+de\s+\d{{4}})?|\b(?:{DIAS_SEM})\s+\d{{1,2}}\b|\b\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?\b"
    rf"|\b\d{{1,2}}:\d{{2}}\b|\b\d{{1,2}}\s*(?:hs|h)\b\.?|\b(?:{MESES})\s+(?:de\s+)?\d{{4}}|\bde\s+\d{{4}}\b", re.I)
SUFIJO_ESCALA = {"mil": 1e3, "millón": 1e6, "millon": 1e6, "millones": 1e6, "mil millones": 1e9, "miles de millones": 1e9,
                 "billón": 1e12, "billon": 1e12, "billones": 1e12}
EDITORIAL = re.compile(r"^\s*(claves?|razones|puntos|cosas|datos|preguntas|motivos|pasos|placas|ideas|tips|mitos|cifras|"
                       r"gestos|maneras|formas|lecciones)\b", re.I)


def _dec(txt):
    """Valor de un número escrito en cifras al modo argentino (50.750 / 50,7 / 1.5)."""
    t = txt.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def _letras(txt):
    """Valor de una secuencia de números en letras ("treinta y cinco", "dos mil", "un millón")."""
    total = actual = 0
    for p in re.findall(r"[a-záéíóúñ]+", txt.lower()):
        if p in UNIDADES:
            actual += UNIDADES[p]
        elif p in ESCALAS:
            mult = ESCALAS[p]
            if mult >= 1_000_000:
                total += (actual or 1) * mult
            else:
                total += (actual or 1) * mult
            actual = 0
    return total + actual


def _con_unidad(crudo, resto):
    """Para el mensaje: «cinco años» en vez de «cinco»."""
    m = re.match(r"\s*(%|[a-záéíóúñ]+(?:\s+de\s+[a-záéíóúñ]+)?)", resto, re.I)
    if m and not re.match(r"(?i)(y|de|en|a|por|con|que|la|el|los|las|del|se|al|e|o|u|para)\b", m.group(1)):
        return f"{crudo} {m.group(1)}".replace(" %", " %")
    return crudo


UNIDADES_ESTRICTAS = {"ano", "mes", "dia", "semana", "%", "peso", "dolar", "persona", "voto", "banca", "hora", "inversor",
                      "imputado", "detenido", "muerto", "victima", "causa", "proyecto", "estudiante", "empleo", "puesto"}


def unidad_de(crudo):
    """Unidad que sigue a una cifra ("años", "%", "personas"), normalizada, o ''."""
    for tok in re.findall(r"%|[a-záéíóúñ]+|[\d.,]+", crudo.lower()):
        if tok == "%":
            return "%"
        if re.fullmatch(r"[\d.,]+", tok) or tok in UNIDADES or tok in ESCALAS or tok in ("y", "un", "una", "uno", "de", "miles", "billon", "billones"):
            continue
        u = "".join(c for c in unicodedata.normalize("NFD", tok) if unicodedata.category(c) != "Mn")
        if u.endswith("es") and u[:-2] in UNIDADES_ESTRICTAS:
            return u[:-2]
        if u.endswith("s") and u[:-1] in UNIDADES_ESTRICTAS:
            return u[:-1]
        return u
    return ""


def cifras_de(texto, quitar_fechas=True, para_fuente=False):
    """[(texto_original, {valores})] de los números de un texto. Las placas excluyen años, días de fecha y horas."""
    t = str(texto).replace("*", "").replace("|", " ")
    t = re.sub(r"(?i)\b(?:u\$s|us\$|u\$d|usd|ars)\s*", "$ ", t).replace("$", " $ ")
    t = re.sub(r"(?<=\d)\s*%", " %", t)
    if quitar_fechas:
        t = RE_FECHAS_FUERA.sub(" ", t)
    sal = []
    ocupado = []
    for m in RE_NUM_CIFRAS.finditer(t):
        v = _dec(m.group(1))
        if v is None:
            continue
        crudo = m.group(1)
        escala = SUFIJO_ESCALA.get(re.sub(r"\s+", " ", (m.group(2) or "").lower()), 1)
        if (not para_fuente) and re.fullmatch(r"(19|20)\d\d", crudo):
            continue  # años
        if (not para_fuente) and EDITORIAL.match(t[m.end():m.end() + 20]):
            continue
        vals = {round(v, 6), round(v * escala, 6)}
        sal.append((_con_unidad(m.group(0).strip(), t[m.end():]), vals, m.span()))
        ocupado.append(m.span())
    for m in RE_NUM_LETRAS.finditer(t):
        if any(a <= m.start() < b for a, b in ocupado):
            continue
        crudo = m.group(0).strip()
        v = _letras(crudo)
        if not v or (re.fullmatch(r"(?i)un\s+(mil)", crudo)):
            continue
        # "mil" o "millones" sueltos ("miles de personas") no son una cifra
        if re.fullmatch(r"(?i)(mil|millón|millon|millones)", crudo):
            continue
        # al leer una cifra en letras, mirar si sigue "mil millones"
        if (not para_fuente) and EDITORIAL.match(t[m.end():m.end() + 20]):
            continue
        sal.append((_con_unidad(crudo, t[m.end():]), {float(v)}, m.span()))
    return [(c, v) for c, v, _ in sorted(sal, key=lambda x: x[2])]


def valores_fuente(texto):
    """(todos los valores, {(valor, unidad)}) de los números de las fuentes."""
    vs, pares = set(), set()
    for crudo, v in cifras_de(texto, quitar_fechas=False, para_fuente=True):
        vs |= v
        u = unidad_de(crudo)
        pares |= {(x, u) for x in v}
    return vs, pares


def textos_fuente_tema(tema, ed_id, cache):
    """Texto de las notas completas, documentos primarios y fuentes de la verificación de un tema; y cuántas notas hubo."""
    if "indice" not in cache:
        cache["indice"] = cargar_json(DATA / "notas" / "indice.json", {})
        cache["prim"] = cargar_json(DATA / "primarias" / "indice.json", {})
        cache["verif"] = cargar_json(DATA / "verificacion" / f"{ed_id}.json", {})
    urls = [f.get("url") for f in (tema.get("fuentes") or []) + (tema.get("otras") or []) if isinstance(f, dict) and f.get("url")]
    prim = tema.get("primaria") or {}
    if isinstance(prim, dict) and prim.get("url"):
        urls.append(prim["url"])
    partes, notas = [], 0
    for f in (tema.get("fuentes") or []) + (tema.get("otras") or []):
        if isinstance(f, dict):
            partes.append(str(f.get("titulo") or ""))
    for u in urls:
        arch = cache["indice"].get(u)
        if arch:
            n = cargar_json(DATA / "notas" / arch, {})
            if n.get("texto"):
                notas += 1
                partes += [n.get("titulo", ""), n.get("bajada", ""), n["texto"]]
    for u, arch in cache["prim"].items():
        d = cargar_json(DATA / "primarias" / arch, {})
        if d.get("nota_origen") in urls or u in urls:
            partes += [d.get("titulo", ""), d.get("texto", "")]
            notas += 1
    v = (cache["verif"].get("carruseles") or {}).get(tema.get("id"), {}) if isinstance(cache["verif"], dict) else {}
    for fu in (v.get("fuentes") or []) if isinstance(v, dict) else []:
        partes.append(str(fu))
    for lista in ((v.get("respaldo") or {}).values() if isinstance(v, dict) and isinstance(v.get("respaldo"), dict) else []):
        for r in lista if isinstance(lista, list) else []:
            if isinstance(r, dict):
                partes.append(str(r.get("cita") or ""))
    return "\n".join(partes), notas


# ---------------------------------------------------------------- Reglas 15 y 16: lo que no se sabe, no se afirma
RE_INEXISTENCIA = re.compile(
    r"\b(?:sin\s+(?:dejar\s+)?(?:ningún\s+)?registro|no\s+(?:hay|hubo|quedó|queda|existe|existen|existió)\s+(?:ningún\s+|ninguna\s+)?"
    r"(?:registro|registros|prueba|pruebas|constancia|acta|documento)|nadie\s+(?:lo\s+|la\s+)?(?:puede|pudo|podrá|podría)\s+"
    r"(?:probar|demostrar|confirmar|saber|desmentir|verificar)|no\s+se\s+(?:puede|pudo|podrá|podría)\s+(?:probar|demostrar|"
    r"confirmar|saber|verificar)|imposible\s+de\s+(?:probar|demostrar|confirmar|saber|verificar))\b", re.I)
RE_ABSOLUTA = re.compile(r"\b(?:nunca|jamás|nadie|ningún|ninguna|ninguno|únic[oa]s?)\b(?:\s+[\wáéíóúñü]+){0,2}", re.I)
RE_ENTRE_COMILLAS = re.compile(r"[\"“”«][^\"“”«»]*[\"“”»]")


def _sin_tildes(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))


def falla_absolutas(tema, ed_id, cache):
    """Regla 15. Frases de inexistencia o absolutas que ninguna fuente del tema dice con esas palabras."""
    ic = tema.get("idea_carrusel") or {}
    piezas = [("portada", str(ic.get("portada") or "")), ("copy", str(ic.get("copy") or ""))]
    piezas += [(f"placa{j}", texto_placa(pl)) for j, pl in enumerate(ic.get("placas") or [], 1)]
    hallazgos = []
    for ruta, txt in piezas:
        plano = RE_ENTRE_COMILLAS.sub(" ", txt.replace("*", ""))
        for m in list(RE_INEXISTENCIA.finditer(plano)) + list(RE_ABSOLUTA.finditer(plano)):
            hallazgos.append((ruta, m.group(0).strip()))
    if not hallazgos:
        return []
    base, _ = textos_fuente_tema(tema, ed_id, cache)
    fuente = _sin_tildes(base)
    fallas, vistas = [], set()
    for ruta, frase in hallazgos:
        clave = _sin_tildes(frase)
        if clave in fuente or any(clave in x for x in vistas):
            continue
        vistas.add(clave)
        fallas.append((f"{tema.get('id')}.carrusel.{ruta}", "afirmación absoluta sin respaldo",
                       f"«{frase}»: ninguna fuente lo dice con esas palabras. Si se sabe, poner la frase textual de la "
                       f"fuente en el respaldo; si no se sabe, se saca"))
    return fallas


def falla_respaldo(tema, ed_id, cache):
    """Regla 16. Con la verificación del tema en "ok": respaldo en cada placa de texto y ninguna duda sin resolver."""
    if "verif" not in cache:
        textos_fuente_tema(tema, ed_id, cache)
    v = (cache["verif"].get("carruseles") or {}).get(tema.get("id")) if isinstance(cache["verif"], dict) else None
    if not isinstance(v, dict) or v.get("estado") != "ok":
        return []
    fallas = []
    for d in v.get("dudas") or []:
        if isinstance(d, dict) and d.get("resuelta") is not True:
            n = d.get("placa")
            donde = f"placa{n - 1}" if isinstance(n, int) and n > 1 else "portada"  # la verificación cuenta la portada como 1
            fallas.append((f"{tema.get('id')}.carrusel.{donde}", "duda del verificador sin resolver",
                           f"«{str(d.get('dato', ''))[:80]}»: se corrige, se confirma con la fuente textual o se saca"))
    resp = v.get("respaldo") if isinstance(v.get("respaldo"), dict) else {}
    placas = v.get("placas_nuevas") or (tema.get("idea_carrusel") or {}).get("placas") or []
    for j, pl in enumerate(placas, 1):
        txt = texto_placa(pl).replace("*", "").strip()
        if not txt or (txt.endswith("?") and not re.search(r"\d", txt) and j == len(placas)):
            continue  # la pregunta del cierre no afirma nada
        slide = str(j + 1)  # en la verificación la placa 1 es la portada
        ok = [r for r in (resp.get(slide) or []) if isinstance(r, dict) and r.get("fuente") and str(r.get("cita") or "").strip()]
        if not ok:
            fallas.append((f"{tema.get('id')}.carrusel.placa{j}", "placa sin respaldo",
                           f"falta en la verificación la fuente y la frase textual que sostienen la placa {slide}"))
    return fallas


def falla_cifras(tema, ed_id, exc, cache):
    """Regla 13. Devuelve (fallas, sin_notas): fallas = [(ruta, motivo, fragmento)]; sin_notas True si no hubo ninguna fuente que leer."""
    ic = tema.get("idea_carrusel") or {}
    piezas = []
    if ic.get("portada"):
        piezas.append(("portada", str(ic["portada"])))
    for j, pl in enumerate(ic.get("placas") or [], 1):
        piezas.append((f"placa{j}", texto_placa(pl)))
    cifras = [(r, c, v) for r, t in piezas for c, v in cifras_de(t)]
    if not cifras:
        return [], False
    permitidas = {norm_cifra(x) for x in exc.get("cifras", [])}
    permitidas |= {norm_cifra(x) for x in (exc.get("cifras_temas") or {}).get(tema.get("id"), [])}
    base, notas = textos_fuente_tema(tema, ed_id, cache)
    if not notas and not base.strip():
        return [], True
    fuente, pares = valores_fuente(base)
    fallas, vistas = [], set()
    for ruta, crudo, vals in cifras:
        if norm_cifra(crudo) in permitidas or any(norm_cifra(str(int(v)) if v == int(v) else str(v)) in permitidas for v in vals):
            continue
        u = unidad_de(crudo)
        # con unidad estricta ("cinco años", "35 %") el número tiene que aparecer con esa misma unidad
        esta = any((x, u) in pares for x in vals) if u in UNIDADES_ESTRICTAS or u == "%" else bool(vals & fuente)
        if esta or norm_cifra(crudo) in vistas:
            continue
        vistas.add(norm_cifra(crudo))
        fallas.append((f"{tema.get('id')}.carrusel.{ruta}", "cifra sin fuente",
                       f"«{crudo}» no aparece en ninguna nota fuente ni documento oficial de este tema; "
                       f"agregar la nota o el documento donde está, o sacar la cifra"))
    return fallas, False


def norm_cifra(t):
    return re.sub(r"\s+", " ", str(t).lower().replace("*", "")).strip()


# ---------------------------------------------------------------- Reglas 17 a 19: placas livianas (10/12/2026)
# Medido sobre 15 carruseles de Corta (criterio/2026-12-referencia-corta/CORTA.md): en total de palabras estamos parecidos,
# pero ellos escriben oraciones de 11 palabras (nosotros 17), casi nunca pasan las 25 y cada placa arranca con una entrada
# que se lee de un vistazo (cifra o título corto). Eso es lo que evita el "choclo de texto" (J, 10/12/2026).
MAX_PALABRAS_ORACION = 15
MAX_PALABRAS_ENTRADA = 6
MIN_PALABRAS_SIN_ENTRADA = 12
RE_CITA_TEXTUAL = re.compile(r"[“\"«][^”\"»]{3,}[”\"»]")


def cuerpos_placa(p):
    """Los textos corridos de una placa (lo que se lee como párrafo), sin títulos ni rótulos."""
    if isinstance(p, dict):
        partes = [p.get("texto", ""), p.get("circulo", ""), p.get("paso", "")]
        partes += [h.get("texto", "") for h in p.get("hitos") or []]
        partes += [x.get("texto", "") for x in p.get("secciones") or []]
        partes += [x.get("texto", "") for x in p.get("items") or []]
        return [str(x) for x in partes if x]
    tit, _, tx = str(p).partition("|") if "|" in str(p) else ("", "", str(p))
    return [tx]


def falla_livianas(t, medios_lista):
    """Regla 17: ninguna oración de más de 15 palabras (las citas textuales no cuentan).
    Regla 18: cada placa interior de texto arranca con una entrada de hasta 6 palabras ("Título|texto" o "titulo").
    Regla 19: la placa con una cifra lleva "fuente" (placa con diseño), y la fuente no es un medio."""
    ic = t.get("idea_carrusel") or {}
    placas = ic.get("placas") or []
    port = re.sub(r"\W+", " ", str(ic.get("portada") or "").replace("*", "").lower()).strip()
    tid = t.get("id")
    out = []
    for j, pl in enumerate(placas):
        ruta = f"{tid}.carrusel.placa{j + 1}"
        plano = texto_placa(pl).replace("*", "")
        if j == 0 and isinstance(pl, str) and port and re.sub(r"\W+", " ", plano.lower()).strip().startswith(port[:30]):
            continue  # la primera placa repite la portada
        ultima = j == len(placas) - 1
        L = pl.get("layout", "texto") if isinstance(pl, dict) else "texto"
        if ultima and (L in ("cierre", "servicio") or (isinstance(pl, str) and "?" in pl and len(plano.split()) <= 20)):
            continue  # la pregunta del cierre y la tarjeta de servicio tienen su propio formato
        for cuerpo in cuerpos_placa(pl):
            for o in re.split(r"(?<=[.!?])\s+", RE_CITA_TEXTUAL.sub(" ", cuerpo.replace("*", ""))):
                n = len(o.split())
                if n > MAX_PALABRAS_ORACION:
                    out.append((ruta, f"oración de {n} palabras (hasta {MAX_PALABRAS_ORACION}): partirla en dos o sacar lo secundario",
                                o.strip()[:90]))
        if L == "texto":
            if isinstance(pl, dict):
                entrada = str(pl.get("titulo") or "")
            else:
                entrada = str(pl).partition("|")[0] if "|" in str(pl) else ""
            entrada = entrada.replace("*", "").replace("|", " ").strip()
            cuerpo_n = sum(len(c.split()) for c in cuerpos_placa(pl))
            if not entrada and cuerpo_n >= MIN_PALABRAS_SIN_ENTRADA:
                out.append((ruta, "placa sin entrada: arrancar con una cifra o un título corto (\"Título|texto\")", plano[:80]))
            elif len(entrada.split()) > MAX_PALABRAS_ENTRADA:
                out.append((ruta, f"entrada de {len(entrada.split())} palabras (hasta {MAX_PALABRAS_ENTRADA})", entrada[:80]))
        if L != "cita":
            sin_citas = RE_CITA_TEXTUAL.sub(" ", plano)
            numeros = [c for c, _ in cifras_de(sin_citas) if re.search(r"\d", c)]
            fuente = str(pl.get("fuente") or "").strip() if isinstance(pl, dict) else ""
            if numeros and not fuente:
                out.append((ruta, "cifra sin fuente en la placa: pasarla a placa con diseño y sumar \"fuente\" (organismo o documento)",
                            ", ".join(numeros[:3])))
            elif fuente and fuente.rstrip(".").lower() in {m.lower() for m in medios_lista}:
                out.append((ruta, "la fuente de la placa es un medio: poner el organismo, el informe o el documento", fuente))
    return out


# ---------------------------------------------------------------- Reglas 20 a 22: estudio de Corta (14/12/2026)
# Sobre los 2.285 carruseles de Corta (criterio/2026-12-referencia-corta/estudio-likes/ESTUDIO.md), medido contra la
# mediana de su mes: con más de 70 palabras por placa rinden 0,69; el dato mensual del INDEC sin ángulo, 0,15 (ninguno de 23
# duplicó su mes) y la economía explicada, 1; el explicador sobre el Gobierno que muestra todas las voces, 1,09.
MAX_PALABRAS_PLACA = 40  # 17/12/2026: J pidió textos como los de Corta (34 palabras por placa, oraciones de 11)
RE_GOBIERNO = re.compile(r"\b(Gobierno nacional|el Gobierno|del Gobierno|al Gobierno|Casa Rosada|Milei|Adorni|Caputo|Bullrich|"
                         r"Pettovello|Sturzenegger|Francos|Santilli|Cúneo Libarona|Petri|Ministerio de|Presidencia)\b")  # el partido votando en el Congreso no cuenta
RE_VOZ_OFICIAL = re.compile(
    r"(?:¿?\s*qu[eé] (?:dice|dijo|respondi[oó]|contest[oó])\s+(?:el|la)\s+(?:Gobierno|Casa Rosada|Ministerio|ministr[oa]|oficialismo))|"
    r"(?:\b(?:Gobierno|Casa Rosada|Ministerio|ministr[oa]|vocer[oa]|Presidente|presidente|Presidencia|jefe de Estado|Milei|Adorni|Caputo|Bullrich|Pettovello|"
    r"Sturzenegger|Francos|Santilli|Cúneo Libarona|Petri|jefe de Gabinete|secretari[oa]|oficialismo|Libertad Avanza|LLA)\b"
    r"[^.]{0,90}?\b(?:dijo|dice|respondi[oó]|sostuvo|sostiene|argument[oó]|argumenta|defendi[oó]|defiende|asegur[oó]|asegura|neg[oó]|niega|"
    r"lo niega|explic[oó]|justific[oó]|justifica|afirm[oó]|afirma|plante[oó]|consider[oó]|anunci[oó]|declar[oó]|prometi[oó]|"
    r"no respondi[oó]|no contest[oó]|no hizo comentarios|no brind[oó]|habl[oó] de|calific[oó]|celebr[oó]|atribuy[oó]|atribuye|aleg[oó]|"
    r"defini[oó]|define|destac[oó]|escribi[oó]|public[oó]|reconoci[oó]|admiti[oó]))", re.I)
RE_INDEC_RUTINA = re.compile(r"\b(inflaci[oó]n|IPC|[ií]ndice de precios|EMAE|actividad econ[oó]mica|canasta b[aá]sica|desocupaci[oó]n|"
                             r"desempleo|pobreza|indigencia|actividad industrial|producci[oó]n industrial|industria manufacturera|"
                             r"construcci[oó]n|ISAC|IPI|balanza comercial)\b", re.I)


RE_ESTADISTICA = re.compile(r"\b(INDEC|IPCBA|Estad[ií]stica y Censos|REM|Relevamiento de Expectativas de Mercado)\b")  # el dato mensual de un organismo


def falla_corta(t):
    """Regla 20: ninguna placa interior pasa de 40 palabras.
    Regla 21: si el carrusel cuenta algo del Gobierno nacional con la voz de otra persona (una cita), una placa dice qué
    dijo o respondió el Gobierno ("¿Qué dijo el Gobierno?", "lo niega", "no respondió"), con el dato que lo contradice.
    Regla 22: el dato mensual del INDEC (inflación, actividad, industria, desempleo, pobreza) no va solo: va contra lo que
    prometió o dijo el Gobierno (diseño promesa o chequeo, o su voz en una placa) o con la voz de la gente a la que le pasa."""
    ic = t.get("idea_carrusel") or {}
    placas = ic.get("placas") or []
    tid = t.get("id")
    out = []
    for j, pl in enumerate(placas):
        L = pl.get("layout", "texto") if isinstance(pl, dict) else "texto"
        if j == len(placas) - 1 and L in ("cierre", "servicio"):
            continue
        n = len(texto_placa(pl).replace("*", "").replace("|", " ").split())
        if n > MAX_PALABRAS_PLACA:
            out.append((f"{tid}.carrusel.placa{j + 1}", f"placa de {n} palabras (hasta {MAX_PALABRAS_PLACA}): sacar lo secundario o partir en dos placas",
                        texto_placa(pl)[:80]))
    todo = " ".join([str(ic.get("portada") or "")] + [texto_placa(p) for p in placas]).replace("*", "")
    layouts = {p.get("layout") for p in placas if isinstance(p, dict)}
    voz_oficial = bool(RE_VOZ_OFICIAL.search(todo)) or bool(layouts & {"promesa", "chequeo"})
    cita = "cita" in layouts or any(isinstance(p, dict) and p.get("cita") for p in placas) or bool(RE_CITA_TEXTUAL.search(todo))
    if RE_GOBIERNO.search(todo) and cita and not voz_oficial:
        out.append((f"{tid}.carrusel", "falta la voz del Gobierno: sumar qué dijo o respondió (\"¿Qué dijo el Gobierno?\", \"lo niega\", \"no respondió\") y el dato que lo contradice",
                    RE_GOBIERNO.search(todo).group(0)))
    base = " ".join([str(ic.get("portada") or "")] + [texto_placa(p) for p in placas[:2]]) + " " + \
        " ".join(str(p.get("fuente") or "") for p in placas if isinstance(p, dict))
    if RE_ESTADISTICA.search(base) and RE_INDEC_RUTINA.search(base) and not voz_oficial and not cita:
        out.append((f"{tid}.carrusel", "dato de rutina del INDEC sin contraste: ponerlo contra lo que prometió o dijo el Gobierno (diseño promesa o su voz en una placa) o con la voz de a quién le pasa",
                    RE_INDEC_RUTINA.search(base).group(0)))
    return out


DESDE_CANDIDATAS = "2026-12-16"
MIN_CANDIDATAS = 15


def _norm_portada(x):
    return re.sub(r"\s+", " ", str(x or "").replace("*", "").replace("|", " ")).strip().lower()


def falla_candidatas(t):
    """Regla 23: al menos 15 portadas candidatas con puntaje, y la elegida es la de mejor puntaje."""
    ic = t.get("idea_carrusel") or {}
    ruta = f"{t.get('id')}.carrusel.portadas_candidatas"
    cand = ic.get("portadas_candidatas") or []
    validas = []
    for c in cand:
        if not isinstance(c, dict) or not str(c.get("texto") or "").strip():
            continue
        try:
            pts = float(c.get("puntaje"))
        except (TypeError, ValueError):
            return [(ruta, "candidata sin puntaje", str(c.get("texto"))[:60])]
        if not 1 <= pts <= 10:
            return [(ruta, "puntaje fuera de 1 a 10", f"{pts} en «{str(c.get('texto'))[:50]}»")]
        validas.append((pts, _norm_portada(c["texto"])))
    if len(validas) < MIN_CANDIDATAS:
        return [(ruta, "faltan portadas candidatas",
                 f"hay {len(validas)}; van al menos {MIN_CANDIDATAS} con texto y puntaje, y se elige la mejor")]
    if len({v[1] for v in validas}) < MIN_CANDIDATAS:
        return [(ruta, "portadas candidatas repetidas", f"tienen que ser {MIN_CANDIDATAS} distintas")]
    elegida = _norm_portada(ic.get("portada"))
    mejor = max(v[0] for v in validas)
    pts_elegida = [v[0] for v in validas if v[1] == elegida]
    if not pts_elegida:
        return [(f"{t.get('id')}.carrusel.portada", "portada fuera de las candidatas",
                 "la portada tiene que ser una de las portadas_candidatas, tal cual")]
    if max(pts_elegida) < mejor:
        return [(f"{t.get('id')}.carrusel.portada", "no va la portada de mejor puntaje",
                 f"la elegida tiene {max(pts_elegida):g} y hay una con {mejor:g}")]
    return []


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
    # una edición especial (un carrusel pedido por la redacción) no tiene que traer 5 ideas: alcanza con las suyas
    if completas < (len(ed.get("temas") or []) or 1 if ed.get("tipo") == "especial" else 5):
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
    # Regla 23: portadas candidatas con juez (idea de un hilo de r/ClaudeAI, OK de J el 15/12/2026).
    # Para cada idea se escriben al menos 15 portadas posibles con puntaje del 1 al 10, y va la de mejor puntaje.
    # Corre desde la edición del 16/12; no aplica a las especiales hechas a mano ni a lo que ya tocó el verificador.
    if eid[:10] >= DESDE_CANDIDATAS and ed.get("tipo") != "especial" and not ed.get("verificada"):
        ideas = [t for t in ed.get("temas") or [] if str((t.get("idea_carrusel") or {}).get("portada") or "").strip()]
        for t in ideas[:5]:
            fallas += falla_candidatas(t)
    # Reglas 17 a 19: placas livianas, cifras con fuente en la placa (Corta, 10/12/2026)
    for t in ed.get("temas", []) or []:
        if (t.get("idea_carrusel") or {}).get("placas"):
            fallas += falla_livianas(t, sorted(solo_medios()))
    # Reglas 20 a 22: palabras por placa, la voz del Gobierno y el dato de rutina (estudio de Corta, 14/12/2026)
    for t in ([] if str(ed.get("id", "")) in exc.get("corta_ediciones", []) else ed.get("temas", []) or []):
        if (t.get("idea_carrusel") or {}).get("placas"):
            fallas += falla_corta(t)
    # Regla 13: cada cifra de las placas tiene que estar en una fuente del tema (notas completas, primarias, verificación)
    cache = {}
    for t in ed.get("temas", []) or []:
        if not (t.get("idea_carrusel") or {}).get("placas"):
            continue
        f13, sin = falla_cifras(t, str(ed.get("id", "")), exc, cache)
        fallas += f13
        fallas += falla_absolutas(t, str(ed.get("id", "")), cache)  # Regla 15
        fallas += falla_respaldo(t, str(ed.get("id", "")), cache)  # Regla 16
        if sin:
            SIN_NOTAS.append((str(ed.get("id", "")), t.get("id")))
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
    # Regla 14: línea editorial, sin insultos en portada, placas, copy ni arte (J, 3/12/2026)
    from insultos import buscar as insulto
    for t in ed.get("temas", []) or []:
        ic = t.get("idea_carrusel") or {}
        partes = [("portada", ic.get("portada")), ("copy", ic.get("copy"))] + \
                 [(f"placa{k}", texto_placa(p)) for k, p in enumerate(ic.get("placas") or [], 1)]
        for donde, txt in partes:
            m = insulto(txt)
            if m:
                fallas.append((f"{t.get('id')}.carrusel.{donde}", "insulto o agravio",
                               f"«{m}»: se cuentan los hechos y se deja mal parado con datos, nunca se insulta"))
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
        if SIN_NOTAS:
            print(f"La regla 13 no pudo chequear cifras en {len(SIN_NOTAS)} temas sin ninguna nota completa en data/notas (las notas se borran a los 3 días).")
        return 0
    archivo = Path(args[0]) if args else DATA / "edicion.json"
    fallas = controlar(cargar_json(archivo, {}), exc)
    for eid, tid in SIN_NOTAS:
        print(f"AVISO · {tid}: sin ninguna nota completa de sus fuentes en data/notas; la regla 13 no pudo chequear las cifras.")
    if not fallas:
        print(f"OK · {archivo.name} pasa el control de precisión.")
        return 0
    print(f"FRENADO · {archivo.name} tiene {len(fallas)} fallas. Corregir y volver a correr:")
    for ruta, regla, frag in fallas:
        print(f"  - {ruta} · {regla} · «{frag}»")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
