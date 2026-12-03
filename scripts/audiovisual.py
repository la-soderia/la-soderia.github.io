#!/usr/bin/env python3
"""Transcripciones de los videos de las notas fuente (citas que no están en el texto).

Uso: python3 scripts/audiovisual.py [edicion.json]

Para cada uno de los temas de la edición:
  1. abre las notas fuente y busca videos (iframes de YouTube, <video> y <source> con mp4 o m3u8, og:video y
     VideoObject del JSON-LD); descarta los de publicidad;
  2. en YouTube baja primero los subtítulos en español (del canal o los automáticos de Google), del video completo, en segundos;
  3. si no hay, baja SOLO el audio con yt-dlp y lo transcribe completo en español con whisper.cpp (whisper-cli);
     cada tema se guarda y se sube apenas está, así el verificador tiene lo que llegó aunque falten videos largos;
  4. guarda data/transcripciones/<id_edicion>/<tema_id>.json con la url del video, el medio, la duración, el
     texto con marcas de tiempo y una lista de citas candidatas.
Las citas salen de un reconocimiento automático de voz: son candidatas y hay que escucharlas antes de publicarlas.

Nunca rompe el workflow: ante cualquier problema sale con 0 y deja constancia. Tiene un presupuesto de tiempo
total (SODA_AV_PRESUPUESTO_S, 660 s por defecto): lo que no llega se anota como "sin_tiempo".
YouTube bloquea a GitHub, así que los videos de YouTube los baja la Mac de J cuando está prendida (pedido de J, 2/12/2026):
  - SODA_AV_MODO=mac (lo corre ~/Proyectos/motor-soda/mac/vigia.sh): solo YouTube; deja data/transcripciones/<id>/mac/<tema>.json
    y la marca mac/HECHO.json (otro nombre, para no disparar al verificador);
  - SODA_AV_ESPERAR_MAC=<segundos> (en GitHub): no intenta YouTube, transcribe el resto, espera la marca de la Mac hasta
    ese tiempo desde que arrancó y suma lo que trajo la Mac. Si la Mac está apagada, sigue sin YouTube.
Variables: SODA_WHISPER_CLI, SODA_WHISPER_MODEL (rutas), SODA_AV_MAX_VIDEOS (por corrida, 6), SODA_AV_MAX_SEG (600).
"""
import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
PRESUPUESTO_S = int(os.environ.get("SODA_AV_PRESUPUESTO_S", "3300"))
MAX_VIDEOS = int(os.environ.get("SODA_AV_MAX_VIDEOS", "10"))
MAX_POR_TEMA = 2
MAX_SEG = int(os.environ.get("SODA_AV_MAX_SEG", "0"))  # 0 = el video completo (pedido de J, 2/12/2026: nada de cortar a 10 minutos)
CLI = os.environ.get("SODA_WHISPER_CLI") or "whisper-cli"
MODELO = os.environ.get("SODA_WHISPER_MODEL") or str(RAIZ / "salida" / "whisper" / "ggml-base.bin")
# Si hay un solo video para transcribir y existe este modelo (más lento y más preciso), se usa este
MODELO_GRANDE = os.environ.get("SODA_WHISPER_MODEL_GRANDE") or str(Path(MODELO).with_name("ggml-small.bin"))
INICIO = time.time()
MODO_MAC = os.environ.get("SODA_AV_MODO") == "mac"
ESPERAR_MAC = int(os.environ.get("SODA_AV_ESPERAR_MAC", "0") or 0)
PUBLICIDAD = re.compile(r"doubleclick|googlesyndication|adservice|/ads?/|publicidad|vast|imasdk|taboola|outbrain", re.I)


def restante():
    return PRESUPUESTO_S - (time.time() - INICIO)


def limpiar(t):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", str(t or "")))).strip()


def bajar_html(url, limite=3_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-AR,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(limite).decode("utf-8", "ignore"), r.geturl()


def resolver_google(url):
    """Las fuentes de Google Noticias no abren: se intenta sacar la nota real (con el mismo recurso que notas.py)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import notas
        return notas.resolver_google(url)
    except Exception:
        return None


# --- 1. Videos dentro de una nota -------------------------------------------------------------------------------

YT_ID = r"([A-Za-z0-9_-]{11})"


def _youtube(u):
    """Id de YouTube de una url de embed, watch o youtu.be; None si no es."""
    m = re.search(r"(?:youtube(?:-nocookie)?\.com/(?:embed|v|shorts|live)/|youtu\.be/|[?&]v=)" + YT_ID, u)
    return m.group(1) if m else None


def _nodos(d):
    if isinstance(d, list):
        for x in d:
            yield from _nodos(x)
    elif isinstance(d, dict):
        yield d
        for v in d.values():
            if isinstance(v, (dict, list)):
                yield from _nodos(v)


def videos_de_html(h, base):
    """Videos de una nota: lista de dicts {url, titulo, tipo}. YouTube se normaliza a youtube.com/watch?v=ID."""
    crudos = []
    for src in re.findall(r"<iframe\b[^>]*?\b(?:data-)?src=[\"']([^\"']+)", h, re.I):
        crudos.append((src, ""))
    for tag in re.findall(r"<(?:lite-youtube|youtube-video|amp-youtube|div|span)\b[^>]*>", h, re.I):
        m = re.search(r"(?:videoid|data-video-id|data-videoid|data-youtube-id|data-yt-id)=[\"']" + YT_ID + r"[\"']", tag, re.I)
        if m:
            crudos.append(("https://www.youtube.com/watch?v=" + m.group(1), ""))
    for tag in re.findall(r"<(?:video|source)\b[^>]*>", h, re.I):
        for attr in ("src", "data-src"):
            m = re.search(r"(?<![\w-])" + attr + r"=[\"']([^\"']+)", tag)
            if m and re.search(r"\.(mp4|m3u8|webm|mov)(\?|$)", m.group(1), re.I):
                crudos.append((m.group(1), ""))
    for m in re.findall(r"<meta[^>]+>", h):
        if re.search(r'(?:property|name)=["\']og:video(?::(?:url|secure_url))?["\']', m):
            c = re.search(r'content=["\']([^"\']+)', m)
            if c:
                crudos.append((c.group(1), ""))
    for blk in re.findall(r"<script[^>]+ld\+json[^>]*>(.*?)</script>", h, re.S | re.I):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        for n in _nodos(d):
            if "VideoObject" in str(n.get("@type", "")):
                for k in ("contentUrl", "embedUrl", "url"):
                    if isinstance(n.get(k), str) and n[k]:
                        crudos.append((n[k], limpiar(n.get("name"))))
    # YouTube dentro de scripts (algunos medios cargan el player con JS) y enlaces sueltos a watch?v=
    for m in re.findall(r"https?:\\?/\\?/(?:www\.)?youtube(?:-nocookie)?\.com\\?/(?:embed|watch)[^\"'\s<>]*", h):
        crudos.append((m.replace("\\/", "/"), ""))
    salida, vistos = [], set()
    for u, titulo in crudos:
        u = urllib.parse.urljoin(base, htmllib.unescape(u.replace("\\/", "/")))
        if u.startswith("//"):
            u = "https:" + u
        if PUBLICIDAD.search(u):
            continue
        yt = _youtube(u)
        if yt:
            clave, url, tipo = "yt:" + yt, "https://www.youtube.com/watch?v=" + yt, "youtube"
        elif re.search(r"\.(mp4|m3u8|webm|mov)(\?|$)", u, re.I) and u.startswith("http"):
            clave, url, tipo = re.sub(r"[?#].*$", "", u), u, "archivo"
        elif re.search(r"vimeo\.com/(?:video/)?\d+|dailymotion\.com/(?:embed/)?video/", u):
            clave, url, tipo = u.split("?")[0], u, "otro"
        else:
            continue
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append({"url": url, "titulo": titulo, "tipo": tipo})
    return salida


def videos_del_tema(t):
    """Videos de todas las notas fuente del tema: lista de dicts con {url, tipo, titulo, medio, nota_url}."""
    hallados, vistos = [], set()
    for f in t.get("fuentes") or []:
        u = f.get("url") or ""
        if not u:
            continue
        if _youtube(u):  # la fuente es el video mismo
            if u not in vistos:
                vistos.add(u)
                hallados.append({"url": u, "tipo": "youtube", "titulo": f.get("titulo", ""), "medio": f.get("medio", ""), "nota_url": u})
            continue
        try:
            if "news.google.com" in u:
                real = resolver_google(u)
                if not real:
                    print(f"  {t['id']}: no pude resolver {u[:70]}")
                    continue
                u = real
            h, final = bajar_html(u)
        except Exception as e:
            print(f"  {t['id']}: no pude abrir {u[:80]}: {str(e)[:80]}")
            continue
        for v in videos_de_html(h, final):
            if v["url"] in vistos:
                continue
            vistos.add(v["url"])
            hallados.append(dict(v, medio=f.get("medio", ""), nota_url=u))
    hallados.sort(key=lambda v: 0 if v["tipo"] == "youtube" else 1)
    return hallados


# --- 2. Audio ---------------------------------------------------------------------------------------------------

def yt_dlp_cmd():
    exe = shutil.which("yt-dlp")
    return [exe] if exe else [sys.executable, "-m", "yt_dlp"]


def bajar_audio(url, carpeta, timeout):
    """Baja solo el audio (de calidad media: con audio de 50 kbps whisper alucina y con 130 kbps anda bien). Devuelve (ruta, info) o (None, motivo).
    En YouTube, si falla con la configuración por defecto, reintenta con el cliente android_vr (no pide JavaScript)."""
    plantilla = str(Path(carpeta) / "audio.%(ext)s")
    base = yt_dlp_cmd() + ["-f", "bestaudio[abr<=130]/bestaudio[abr<=200]/bestaudio/best", "--no-playlist", "--no-warnings", "-q",
                           "--max-filesize", "400M", "--socket-timeout", "20", "--retries", "2", "-o", plantilla,
                           "--print-json", "--no-simulate"] + os.environ.get("SODA_YTDLP_ARGS", "").split()
    intentos = [[], ["--extractor-args", "youtube:player_client=android_vr"]] if "youtu" in url else [[]]
    motivo = "sin detalle"
    for extra in intentos:
        for viejo in Path(carpeta).glob("audio.*"):
            viejo.unlink()
        try:
            r = subprocess.run(base + extra + [url], capture_output=True, text=True, timeout=max(30, timeout))
        except Exception as e:
            motivo = f"yt-dlp no corrió: {str(e)[:100]}"
            continue
        if r.returncode != 0:
            motivo = "yt-dlp: " + (r.stderr.strip().splitlines() or ["sin detalle"])[-1][:200]
            continue
        try:
            info = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            info = {}
        arch = [a for a in sorted(Path(carpeta).glob("audio.*")) if a.suffix not in (".part", ".json")]
        if arch:
            return arch[0], info
        motivo = "yt-dlp no dejó audio"
    return None, motivo


def subtitulos_youtube(url, carpeta, timeout=90):
    """Subtítulos de YouTube en español, del video completo: los que subió el canal o, si no hay, los automáticos de Google
    (muy buenos en castellano rioplatense, con puntuación). Tardan segundos aunque el video dure horas.
    Devuelve (segmentos [{t, hasta, texto}], info, origen) o (None, motivo, None)."""
    base = yt_dlp_cmd() + ["--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "es,es-419,es-AR,es-orig",
                           "--sub-format", "json3", "--no-playlist", "--no-warnings", "-q", "--socket-timeout", "20",
                           "-o", str(Path(carpeta) / "sub"), "--print-json", "--no-simulate"] + os.environ.get("SODA_YTDLP_ARGS", "").split()
    motivo = "sin subtítulos en español"
    for extra in ([], ["--extractor-args", "youtube:player_client=android_vr"]):
        for viejo in Path(carpeta).glob("sub*"):
            viejo.unlink()
        try:
            r = subprocess.run(base + extra + [url], capture_output=True, text=True, timeout=timeout)
        except Exception as e:
            motivo = f"yt-dlp no corrió: {str(e)[:100]}"
            continue
        try:
            info = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            info = {}
        if r.returncode != 0 and not info:
            motivo = "yt-dlp: " + (r.stderr.strip().splitlines() or ["sin detalle"])[-1][:200]
            continue
        arch = sorted(Path(carpeta).glob("sub*.json3"), key=lambda a: (".es-orig." in a.name, a.name))
        if not arch:
            continue
        manuales = set((info.get("subtitles") or {}).keys())
        lang = arch[0].name.split(".")[-2]
        origen = "subtítulos del canal en YouTube" if lang in manuales else "subtítulos automáticos de YouTube (reconocimiento de voz de Google)"
        try:
            d = json.loads(arch[0].read_text(encoding="utf-8"))
        except Exception:
            continue
        segs = []
        for e in d.get("events") or []:
            tx = limpiar("".join(x.get("utf8", "") for x in e.get("segs") or []))
            if not tx:
                continue
            t = e.get("tStartMs", 0) / 1000
            segs.append({"t": round(t), "hasta": round(t + e.get("dDurationMs", 0) / 1000), "texto": tx})
        if segs:
            return segs, info, origen
    return None, motivo, None


def a_wav(audio, wav, seg):
    """WAV 16 kHz mono de los primeros `seg` segundos. ffmpeg en el runner; afconvert en una Mac sin ffmpeg."""
    if shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(audio)] + (["-t", str(seg)] if seg else []) + ["-vn", "-ac", "1", "-ar", "16000", str(wav)]
    elif shutil.which("afconvert"):
        cmd = ["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(audio), str(wav)]
    else:
        return False
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return r.returncode == 0 and Path(wav).exists()


# --- 3. Transcripción -------------------------------------------------------------------------------------------

def transcribir(wav, seg, timeout, modelo=None):
    """whisper-cli sobre el WAV. Devuelve lista de segmentos [{t, hasta, texto}] (segundos) o None."""
    base = str(Path(wav).with_suffix(""))
    cmd = [CLI, "-m", modelo or MODELO, "-l", "es", "-mc", "0", "-t", str(os.cpu_count() or 4), "-oj", "-of", base, "-f", str(wav)] + (["-d", str(seg * 1000)] if seg else [])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=max(30, timeout))
    except subprocess.TimeoutExpired:
        return None
    if r.returncode != 0 or not Path(base + ".json").exists():
        print("  whisper falló:", r.stderr.strip()[-200:])
        return None
    d = json.loads(Path(base + ".json").read_text(encoding="utf-8", errors="replace"))
    out = []
    for s in d.get("transcription", []):
        tx = limpiar(s.get("text"))
        if tx:
            o = s.get("offsets") or {}
            if out and out[-1]["texto"].lower() == tx.lower():  # bucle típico de whisper: el mismo renglón una y otra vez
                out[-1]["hasta"] = round(o.get("to", 0) / 1000)
                continue
            out.append({"t": round(o.get("from", 0) / 1000), "hasta": round(o.get("to", 0) / 1000), "texto": tx})
    return out


def marca(seg):
    seg = int(seg)
    return f"{seg // 60}:{seg % 60:02d}" if seg < 3600 else f"{seg // 3600}:{seg % 3600 // 60:02d}:{seg % 60:02d}"


RUIDO = re.compile(r"subtitulos|suscrib|amara\.org|gracias por ver|\[musica\]|♪", re.I)
FUERTE = re.compile(r"\b(queremos|exigimos|pedimos|necesitamos|vamos a|tenemos que|no vamos|hoy|justicia|memoria|dolor|nunca|siempre|"
                    r"porque|creo que|lo que|decidimos|denunci|reclam|anunci|confirm|aprob|rechaz|millones|por ciento|%)", re.I)


def citas_candidatas(segs, maximo=12):
    """Frases completas (de punto a punto) con el segundo donde empiezan; se queda con las más sustanciosas."""
    frases, actual, ini = [], "", None
    for s in segs:
        if ini is None:
            ini = s["t"]
        actual = (actual + " " + s["texto"]).strip()
        while True:
            m = re.search(r"[.?!…]+[\"”»)]*(?:\s+|$)", actual)
            if not m:
                break
            frase, actual = actual[:m.end()].strip(), actual[m.end():].strip()
            frases.append((ini, frase))
            ini = s["t"] if actual else None
        if ini is None and actual:
            ini = s["t"]
    if actual:
        frases.append((ini if ini is not None else 0, actual))
    cands = []
    for ini, f in frases:
        palabras = len(f.split())
        if palabras < 8 or palabras > 60 or RUIDO.search(f):
            continue
        puntaje = min(palabras, 35) + 6 * len(FUERTE.findall(f)) + (4 if re.search(r"\d", f) else 0)
        cands.append({"segundo": int(ini), "minuto": marca(ini), "texto": f, "_p": puntaje})
    cands.sort(key=lambda c: -c["_p"])
    elegidas = sorted(cands[:maximo], key=lambda c: c["segundo"])
    for c in elegidas:
        c.pop("_p")
        c["verificar"] = True  # reconocimiento automático: hay que escucharla y confirmar quién la dice
    return elegidas


def procesar_video(v, tema_id, numero, preciso=False):
    """Baja y transcribe un video. Devuelve el dict de salida (con "error" si no se pudo)."""
    res = {"url": v["url"], "medio": v.get("medio", ""), "nota_url": v.get("nota_url", ""), "tipo": v.get("tipo", "")}
    t0 = time.time()
    if _youtube(v["url"]):  # primero los subtítulos de YouTube: el video completo en segundos
        with tempfile.TemporaryDirectory(prefix="av-sub-") as tmp:
            segs, info, origen = subtitulos_youtube(v["url"], tmp)
        if segs:
            res.update({"titulo": info.get("title") or v.get("titulo", ""), "canal": info.get("channel") or info.get("uploader") or "",
                        "duracion_s": info.get("duration"), "fecha_video": info.get("upload_date") or "",
                        "es_vivo": bool(info.get("is_live") or info.get("was_live")), "fuente_texto": origen,
                        "segundos_transcripcion": round(time.time() - t0), "duracion_transcripta_s": info.get("duration") or segs[-1]["hasta"],
                        "texto": [dict(x, minuto=marca(x["t"])) for x in segs], "citas": citas_candidatas(segs)})
            return res
        res["subtitulos"] = info  # motivo por el que no hubo subtítulos; sigue con la transcripción propia
    with tempfile.TemporaryDirectory(prefix="av-") as tmp:
        audio, info = bajar_audio(v["url"], tmp, min(240, restante() - 60))
        if not audio:
            res["error"] = info
            return res
        res.update({"titulo": info.get("title") or v.get("titulo", ""), "canal": info.get("channel") or info.get("uploader") or "",
                    "duracion_s": info.get("duration"), "fecha_video": info.get("upload_date") or "",
                    "es_vivo": bool(info.get("is_live") or info.get("was_live"))})
        res["segundos_descarga"] = round(time.time() - t0)
        wav = Path(tmp) / "audio.wav"
        if not a_wav(audio, wav, MAX_SEG):
            res["error"] = "no pude pasar el audio a WAV (falta ffmpeg)"
            return res
        if restante() < 90:
            res["error"] = "sin_tiempo"
            return res
        t1 = time.time()
        modelo = MODELO_GRANDE if preciso and Path(MODELO_GRANDE).exists() else MODELO
        res["modelo"] = Path(modelo).stem.replace("ggml-", "")
        res["fuente_texto"] = "transcripción propia (whisper.cpp, modelo " + res["modelo"] + ")"
        segs = transcribir(wav, MAX_SEG, restante() - 20, modelo)
        res["segundos_transcripcion"] = round(time.time() - t1)
        if not segs:
            res["error"] = "no se pudo transcribir (o se acabó el tiempo)"
            return res
        if len(re.sub(r"\[[^\]]*\]|\([^)]*\)|[♪\s]", "", " ".join(x["texto"] for x in segs))) < 40:
            res["error"] = "sin voz (solo música o ruido)"
            return res
    dur = info.get("duration") or 0
    res["duracion_transcripta_s"] = (min(MAX_SEG, dur) if MAX_SEG else dur) if dur else segs[-1]["hasta"]
    res["texto"] = [dict(s, minuto=marca(s["t"])) for s in segs]
    res["citas"] = citas_candidatas(segs)
    return res


def main(a):
    archivo = Path(a[0]) if a else RAIZ / "data" / "edicion.json"
    ed = json.loads(archivo.read_text(encoding="utf-8"))
    eid = ed.get("id") or archivo.stem
    temas = (ed.get("temas") or [])[:5]
    salida_dir = RAIZ / "data" / "transcripciones" / eid
    if MODO_MAC:
        salida_dir = salida_dir / "mac"
    salida_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as ex:
        por_tema = list(ex.map(videos_del_tema, temas))
    for t, vs in zip(temas, por_tema):
        print(f"{t['id']}: {len(vs)} videos en las notas" + "".join(f"\n    {v['url']}  ({v['medio']})" for v in vs))
    listos = {t["id"]: [] for t in temas}
    hecho = 0
    cli_ok = shutil.which(CLI) or Path(CLI).exists()
    # el primer video de cada tema primero, después los segundos, para repartir el tiempo entre temas
    cola = [(t, vs[k]) for k in range(MAX_POR_TEMA) for t, vs in zip(temas, por_tema) if len(vs) > k]
    cola.sort(key=lambda tv: 0 if _youtube(tv[1]["url"]) else 1)  # YouTube primero: los subtítulos salen en segundos
    hay_youtube = any(_youtube(v["url"]) for _, v in cola)
    if MODO_MAC:
        cola = [tv for tv in cola if _youtube(tv[1]["url"])]
    elif ESPERAR_MAC:
        cola = [tv for tv in cola if not _youtube(tv[1]["url"])]
    for t, v in cola:
        if hecho >= MAX_VIDEOS:
            break
        if not _youtube(v["url"]) and (not cli_ok or not Path(MODELO).exists()):
            r = {"url": v["url"], "medio": v["medio"], "nota_url": v["nota_url"], "error": "falta whisper-cli o el modelo"}
        elif restante() < 150:
            r = {"url": v["url"], "medio": v["medio"], "nota_url": v["nota_url"], "error": "sin_tiempo"}
        else:
            try:
                r = procesar_video(v, t["id"], hecho, preciso=len(cola) == 1)
            except Exception as e:
                r = {"url": v["url"], "medio": v["medio"], "nota_url": v["nota_url"], "error": f"falló: {str(e)[:150]}"}
            hecho += 1
        print(f"  {t['id']}: {r['url']} -> " + (r["error"] if r.get("error") else
              f"{len(r['texto'])} segmentos, {len(r['citas'])} citas ({r.get('segundos_transcripcion')} s; {r.get('fuente_texto', '')})"))
        listos[t["id"]].append(r)
        if not r.get("error"):  # se guarda apenas está, para que el verificador lo tenga aunque falten videos largos
            escribir(eid, temas, por_tema, listos, salida_dir)
            guardar(eid, f"Audiovisual: {t['id']}")
    if ESPERAR_MAC and not MODO_MAC and hay_youtube:
        sumar_mac(eid, temas, por_tema, listos)
    escribir(eid, temas, por_tema, listos, salida_dir)
    total = sum(len(d) for d in ([r for r in x if not r.get("error")] for x in listos.values()))
    print(f"{eid}: {sum(len(v) for v in por_tema)} videos encontrados, {total} transcriptos, {round(time.time() - INICIO)} s")
    listo(eid, salida_dir, f"{sum(len(v) for v in por_tema)} videos encontrados, {total} transcriptos")
    return 0


def sumar_mac(eid, temas, por_tema, listos):
    """Espera la marca de la Mac (data/transcripciones/<id>/mac/HECHO.json en origin/main) y suma sus videos de YouTube."""
    ruta = f"data/transcripciones/{eid}/mac"
    g = lambda *c: subprocess.run(["git", *c], capture_output=True, text=True, cwd=RAIZ)
    llego = False
    while True:
        g("fetch", "-q", "origin", "main")
        if g("cat-file", "-e", f"origin/main:{ruta}/HECHO.json").returncode == 0:
            llego = True
            break
        if time.time() - INICIO > ESPERAR_MAC:
            break
        print("  esperando los videos de YouTube de la Mac...")
        time.sleep(30)
    for t, vs in zip(temas, por_tema):
        tiene_yt = [v for v in vs[:MAX_POR_TEMA] if _youtube(v["url"])]
        if not tiene_yt:
            continue
        doc = {}
        if llego:
            r = g("show", f"origin/main:{ruta}/{t['id']}.json")
            if r.returncode == 0:
                try:
                    doc = json.loads(r.stdout)
                except ValueError:
                    doc = {}
        traidos = {x["url"] for x in doc.get("videos", [])}
        listos[t["id"]].extend(doc.get("videos", []))
        motivo = "YouTube: la Mac no lo pudo bajar" if llego else "YouTube: la Mac estaba apagada (no llegó a tiempo)"
        listos[t["id"]].extend({"url": v["url"], "medio": v["medio"], "nota_url": v["nota_url"], "error": motivo}
                               for v in tiene_yt if v["url"] not in traidos)
    print("  Mac:", "llegaron sus videos de YouTube" if llego else "no llegó a tiempo, sigo sin YouTube")


def listo(eid, salida_dir, resumen):
    """Marca de que el relevamiento audiovisual de la edición terminó: el verificador la espera antes de empezar."""
    salida_dir.mkdir(parents=True, exist_ok=True)
    (salida_dir / ("HECHO.json" if MODO_MAC else "LISTO.json")).write_text(json.dumps({"edicion": eid, "terminado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                       "resumen": resumen}, ensure_ascii=False, indent=1), encoding="utf-8")
    guardar(eid, f"Audiovisual: edición {eid} terminada")


def guardar(eid, mensaje):
    """Commit y push de las transcripciones de la edición (solo en GitHub, con SODA_AV_GUARDAR=1)."""
    if os.environ.get("SODA_AV_GUARDAR") != "1":
        return
    g = lambda *c: subprocess.run(["git", *c], capture_output=True, text=True, cwd=RAIZ)
    g("add", f"data/transcripciones/{eid}")
    if g("diff", "--cached", "--quiet").returncode == 0:
        return
    g("commit", "-q", "-m", mensaje)
    for _ in range(4):
        if g("pull", "--rebase", "-X", "theirs", "-q").returncode == 0 and g("push", "-q").returncode == 0:
            return
        time.sleep(5)


def escribir(eid, temas, por_tema, listos, salida_dir):
    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for t, vs in zip(temas, por_tema):
        encontrados = {r["url"] for r in listos[t["id"]]}
        sin_procesar = [{"url": v["url"], "medio": v["medio"], "nota_url": v["nota_url"], "error": "no se procesó (tope por tema o por corrida)"}
                        for v in vs if v["url"] not in encontrados]
        doc = {"edicion": eid, "tema_id": t["id"], "generado": ahora, "aviso": "Texto automático (subtítulos de YouTube o whisper.cpp; ver fuente_texto de cada video): puede tener errores. "
               "Escuchar el video antes de usar una cita; se atribuye como una cita escrita, con medio y minuto.",
               "videos_en_notas": len(vs), "videos": [r for r in listos[t["id"]] if not r.get("error")],
               "no_procesados": [r for r in listos[t["id"]] if r.get("error")] + sin_procesar}
        (salida_dir / f"{t['id']}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as ex:
        print("audiovisual.py falló:", str(ex)[:200], file=sys.stderr)
        try:  # igual se marca como terminado, para que el verificador no espere de más
            arch = Path(sys.argv[1]) if sys.argv[1:] else RAIZ / "data" / "edicion.json"
            eid = json.loads(arch.read_text(encoding="utf-8")).get("id") or arch.stem
            listo(eid, RAIZ / "data" / "transcripciones" / eid / ("mac" if MODO_MAC else ""), "falló: " + str(ex)[:150])
        except Exception:
            pass
        sys.exit(0)
