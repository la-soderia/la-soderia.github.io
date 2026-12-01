#!/usr/bin/env python3
"""Manda por mail las placas de carrusel de una edición.

Uso:
    python3 scripts/enviar_carruseles.py [edicion.json] [--seco] [--forzar]

Variables de entorno: SMTP_USER, SMTP_PASS (Gmail, smtp.gmail.com:465),
MAIL_TO (default juan.mango@quierosoda.com). Sin credenciales avisa y sale 0.
Registro anti-duplicado en data/carruseles_enviados.json.
"""
import html
import json
import mimetypes
import os
import re
import smtplib
import sys
import unicodedata
from email.message import EmailMessage
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "data" / "carruseles_enviados.json"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def slug(txt, largo=30):
    s = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:largo].strip("-") or "tema"


def fecha_hora(ed):
    import datetime
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})-(\d{2})", str(ed.get("id", "")))
    if m:
        a, mes, d, h = map(int, m.groups())
    else:
        g = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2})", str(ed.get("generado", "")))
        a, mes, d, h = map(int, g.groups())
    return datetime.date(a, mes, d), h


def limpiar(t):
    return str(t).replace("*", "")


def armar(ed, carpeta):
    dia, hora = fecha_hora(ed)
    asunto = f"Soda · Carruseles de las {hora} h · {DIAS[dia.weekday()]} {dia.day}/{dia.month}"
    temas = [t for t in ed.get("temas", []) if (t.get("idea_carrusel") or {}).get("portada")][:3]
    txt, htm, adjuntos = [], [], []
    for n, t in enumerate(temas, 1):
        ic = t["idea_carrusel"]
        titulo = t.get("titulo", f"Tema {n}")
        s = slug(titulo)
        txt.append(f"CARRUSEL {n} · {titulo}\nEnfoque: {limpiar(ic.get('enfoque', ''))}\n\nCopy:\n{limpiar(ic.get('copy', ''))}\n")
        htm.append(f"<h2 style='margin:28px 0 6px;color:#D6261C'>{n}. {html.escape(titulo)}</h2>"
                   f"<p><b>Enfoque.</b> {html.escape(limpiar(ic.get('enfoque', '')))}</p>"
                   f"<p><b>Copy para el posteo</b><br>{html.escape(limpiar(ic.get('copy', ''))).replace(chr(10), '<br>')}</p>")
        chq = ic.get("a_chequear") or []
        if chq:
            txt.append("A chequear:\n" + "\n".join(f"- {limpiar(c)}" for c in chq) + "\n")
            htm.append("<p><b>A chequear antes de publicar</b></p><ul>" +
                       "".join(f"<li>{html.escape(limpiar(c))}</li>" for c in chq) + "</ul>")
        fu = t.get("fuentes") or []
        if fu:
            txt.append("Fuentes:\n" + "\n".join(f"- {f.get('medio', '')}: {f.get('url', '')}" for f in fu) + "\n")
            htm.append("<p><b>Fuentes</b></p><ul>" + "".join(
                f"<li>{html.escape(f.get('medio', ''))}: <a href='{html.escape(f.get('url', ''), quote=True)}'>{html.escape(f.get('url', ''))}</a></li>"
                for f in fu) + "</ul>")
        pngs = sorted(carpeta.glob(f"c{n}-placa*.png"), key=lambda p: int(re.search(r"placa(\d+)", p.name).group(1)))
        for p in pngs:
            m = re.search(r"placa(\d+)", p.name).group(1)
            adjuntos.append((p, f"{n}-{s}-placa-{m}.png"))
        txt.append(f"({len(pngs)} placas adjuntas)\n" + "-" * 40 + "\n")
    cuerpo_txt = f"{asunto}\n\n" + "\n".join(txt)
    cuerpo_htm = (f"<div style='font-family:Arial,sans-serif;max-width:680px'><h1>{html.escape(asunto)}</h1>"
                  + "".join(htm) + "<p style='color:#777'>Las placas están adjuntas. Sin fotos reales todavía.</p></div>")
    return asunto, cuerpo_txt, cuerpo_htm, adjuntos


def main(args):
    seco, forzar = "--seco" in args, "--forzar" in args
    pos = [a for a in args if not a.startswith("--")]
    archivo = Path(pos[0]) if pos else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    enviados = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else []
    if eid in enviados and not forzar:
        print(f"La edición {eid} ya se envió; no se reenvía (usar --forzar).")
        return 0
    carpeta = RAIZ / "salida" / "carruseles" / eid
    asunto, ctxt, chtm, adj = armar(ed, carpeta)
    if seco:
        print(f"[MODO SECO] Para: {os.environ.get('MAIL_TO', 'juan.mango@quierosoda.com')}\nAsunto: {asunto}\n")
        print(ctxt)
        print("Adjuntos:", *[f"{n} ({p.name}{'' if p.exists() else ' - no existe'})" for p, n in adj], sep="\n  ")
        return 0
    user, pw = os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASS")
    if not user or not pw:
        print("AVISO: faltan SMTP_USER / SMTP_PASS. No se envía el mail (las placas siguen en el artifact).")
        return 0
    if not adj:
        print("AVISO: no hay PNG para adjuntar; no se envía.")
        return 0
    msg = EmailMessage()
    msg["Subject"], msg["From"] = asunto, user
    msg["To"] = os.environ.get("MAIL_TO") or "juan.mango@quierosoda.com"
    msg.set_content(ctxt)
    msg.add_alternative(chtm, subtype="html")
    for p, nombre in adj:
        mt = mimetypes.guess_type(nombre)[0] or "image/png"
        msg.add_attachment(p.read_bytes(), maintype=mt.split("/")[0], subtype=mt.split("/")[1], filename=nombre)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as s:
            s.login(user, pw)
            s.send_message(msg)
    except Exception as e:
        print(f"ERROR enviando el mail: {e}")
        return 1
    if eid not in enviados:
        enviados.append(eid)
        REGISTRO.write_text(json.dumps(enviados, ensure_ascii=False, indent=1) + "\n")
    print(f"Mail enviado: {asunto} ({len(adj)} adjuntos)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
