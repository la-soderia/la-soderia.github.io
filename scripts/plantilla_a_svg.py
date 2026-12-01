#!/usr/bin/env python3
"""Convierte una plantilla de carrusel de Soda (.ai con PDF compatible) en un SVG por mesa,
sin los textos de ejemplo. Las formas rojas quedan con class="rojo" (ahí van las fotos).

Uso: python3 scripts/plantilla_a_svg.py "Soda Carrousel Plantilla 01.ai" plantillas/p01
Deja p01-mesa1.svg ... p01-mesaN.svg y p01-textos.json (posición, fuente y tamaño de cada texto).
"""
import json
import re
import sys
import zlib
from pathlib import Path

ROJO = (0.847, 0.137, 0.043)


def objetos(d):
    out = {}
    for m in re.finditer(rb'(\d+) 0 obj(.*?)endobj', d, re.S):
        out[int(m.group(1))] = m.group(2)
    return out


def stream(o):
    m = re.search(rb'stream\r?\n(.*?)\r?\nendstream', o, re.S)
    s = m.group(1)
    return zlib.decompressobj().decompress(s) if b'FlateDecode' in o.split(b'stream')[0] else s


def fuentes_pagina(o, objs):
    res = {}
    m = re.search(rb'/Font<<([^>]*)>>', o)
    if m:
        for k, n in re.findall(rb'/(T1_\d+)\s+(\d+) 0 R', m.group(1)):
            bf = re.search(rb'/BaseFont/[A-Z]+\+([^/\s>]+)', objs.get(int(n), b''))
            res[k.decode()] = bf.group(1).decode() if bf else k.decode()
    return res


def mult(a, b):
    return [a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3], a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3],
            a[4]*b[0]+a[5]*b[2]+b[4], a[4]*b[1]+a[5]*b[3]+b[5]]


def convertir(contenido, fuentes, H=1350):
    toks = re.findall(rb'\((?:\\.|[^\\)])*\)|\[[^\]]*\]|/[^\s/\[\]()<>]+|[^\s\[\]()<>/]+', contenido)
    pila, ctm, color = [], [1, 0, 0, 1, 0, 0], (0, 0, 0)
    args, path, elems, textos = [], [], [], []
    en_texto, tf, tm, tlm = False, None, None, None
    for t in toks:
        s = t.decode('latin-1')
        if re.fullmatch(r'-?[\d.]+', s):
            args.append(float(s)); continue
        if s.startswith('/') or s.startswith('(') or s.startswith('['):
            args.append(s); continue
        op = s
        if op == 'BT':
            en_texto = True; tm = tlm = [1, 0, 0, 1, 0, 0]
        elif op == 'ET':
            en_texto = False
        elif op in ('scn', 'sc', 'rg', 'g'):
            nums = [a for a in args if isinstance(a, float)]
            color = tuple(nums * 3) if len(nums) == 1 else tuple(nums[:3])
        elif en_texto:
            if op == 'Tf':
                tf = fuentes.get(args[0][1:], args[0])
            elif op == 'Tm':
                tm = tlm = args[:6]
            elif op == 'Td':
                tlm = [tlm[0], tlm[1], tlm[2], tlm[3], tlm[0]*args[0]+tlm[2]*args[1]+tlm[4], tlm[1]*args[0]+tlm[3]*args[1]+tlm[5]]
                tm = tlm
            elif op in ('TJ', 'Tj'):
                txt = ''.join(re.findall(r'\(((?:\\.|[^\\)])*)\)', args[0]))
                txt = re.sub(r'\\(\d{3})', lambda m: chr(int(m.group(1), 8)), txt).replace('\\(', '(').replace('\\)', ')')
                textos.append({'texto': txt, 'fuente': tf, 'tam': round(tm[3], 2), 'ancho': round(tm[0], 2),
                               'x': round(tm[4], 1), 'y_arriba': round(H - tm[5], 1),
                               'color': [round(c, 3) for c in color]})
        elif op == 'q':
            pila.append(ctm[:])
        elif op == 'Q':
            ctm = pila.pop() if pila else [1, 0, 0, 1, 0, 0]
        elif op == 'cm':
            ctm = mult(args[:6], ctm)
        elif op == 'm':
            path.append(f'M{args[0]:g} {args[1]:g}')
        elif op == 'l':
            path.append(f'L{args[0]:g} {args[1]:g}')
        elif op == 'c':
            path.append('C' + ' '.join(f'{a:g}' for a in args[:6]))
        elif op == 'v':
            path.append('V_')  # no aparece en estas plantillas
        elif op == 'h':
            path.append('Z')
        elif op == 're':
            x, y, w, h = args[:4]
            path.append(f'M{x:g} {y:g}h{w:g}v{h:g}h{-w:g}Z')
        elif op in ('f', 'f*', 'F', 'B', 'b'):
            rgb = '#%02x%02x%02x' % tuple(round(c*255) for c in color)
            es_rojo = all(abs(a-b) < 0.01 for a, b in zip(color, ROJO))
            m = ctm
            # PDF (y hacia arriba) → SVG (y hacia abajo): y' = H - y
            tr = f'matrix(1 0 0 -1 0 {H}) matrix({m[0]:g} {m[1]:g} {m[2]:g} {m[3]:g} {m[4]:g} {m[5]:g})'
            regla = ' fill-rule="evenodd"' if op == 'f*' else ''
            clase = ' class="rojo"' if es_rojo else ''
            elems.append(f'<path{clase} transform="{tr}" d="{"".join(path)}" fill="{rgb}"{regla}/>')
            path = []
        elif op == 'n':
            path = []
        args = []
    return elems, textos


def main(a):
    src, dest = Path(a[0]), Path(a[1])
    dest.parent.mkdir(parents=True, exist_ok=True)
    d = src.read_bytes()
    objs = objetos(d)
    paginas = sorted(n for n, o in objs.items() if re.search(rb'/Type\s*/Page[^s]', o))
    todos = {}
    for i, p in enumerate(paginas, 1):
        o = objs[p]
        c = int(re.search(rb'/Contents\s+(\d+) 0 R', o).group(1))
        elems, textos = convertir(stream(objs[c]), fuentes_pagina(o, objs))
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350">\n'
               + '\n'.join(elems) + '\n</svg>\n')
        Path(f'{dest}-mesa{i}.svg').write_text(svg)
        todos[f'mesa{i}'] = textos
        print(f'mesa{i}: {len(elems)} formas, {len(textos)} renglones de texto')
    Path(f'{dest}-textos.json').write_text(json.dumps(todos, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
