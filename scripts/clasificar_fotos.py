#!/usr/bin/env python3
"""¿Foto de banco de imágenes o foto periodística? Modelo CLIP gratis (open_clip, ViT-B-32 de LAION) que corre en GitHub.

3/12/2026: al juntar fotos de muchos medios entraron fotos de banco sin crédito (un negocio de televisores, una jeringa,
unas llaves). Medido con los bancos de ese día: las de banco dan 0,3 a 1,0; las periodísticas (marchas, funcionarios,
fachadas reales) casi siempre 0,0 a 0,2, con alguna excepción (estudiantes caminando, 0,75). Por eso:
  >= DESCARTE: se descarta del banco (casi seguro banco de imágenes);
  >= SOSPECHA: queda en el banco al final de la fila y marcada para que el verificador la mire.
Sin torch/open_clip devuelve {} y todo sigue como antes.
"""
import sys

DESCARTE = 0.9
SOSPECHA = 0.3
ETIQUETAS = ["a staged stock photo with models posing", "a generic stock image", "a 3d render or illustration",
             "a news photograph of a real event", "a photojournalism picture of people at a protest or a public place",
             "a photo of a politician at an official event", "a photo of a real storefront on a city street"]
_modelo = None


def _cargar():
    global _modelo
    if _modelo is None:
        import open_clip
        import torch
        m, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
        m.eval()
        tok = open_clip.get_tokenizer("ViT-B-32")
        with torch.no_grad():
            t = m.encode_text(tok(ETIQUETAS))
            t /= t.norm(dim=-1, keepdim=True)
        _modelo = (m, pre, t, torch)
    return _modelo


def puntaje_stock(ruta):
    """De 0 (periodística) a 1 (banco de imágenes), o None si no se pudo."""
    try:
        from PIL import Image
        m, pre, t, torch = _cargar()
        with torch.no_grad(), Image.open(ruta) as im:
            i = m.encode_image(pre(im.convert("RGB")).unsqueeze(0))
            i /= i.norm(dim=-1, keepdim=True)
            pr = (100 * i @ t.T).softmax(dim=-1)[0].tolist()
        return round(sum(pr[:3]), 2)
    except Exception as e:
        print(f"  (sin clasificador de fotos de banco: {type(e).__name__})")
        return None


# ── Funcionario en el atril y el mismo plano repetido (estudio de Corta, 14/12/2026) ─────────────────────────────────
# En los 2.285 carruseles de Corta, las placas con el funcionario leyendo en el atril (Milei en la ONU, Adorni en el
# Congreso, Francos por $LIBRA) rinden entre 0,17 y 0,22 veces la mediana de su mes, y la portada sin cara 0,82 contra 1,31
# con cara. Calibrado con sus placas: el atril da 0,72 a 1,00 en esos carruseles y 0,00 en marchas, partidos y retratos.
# Dos fotos del mismo plano (el mismo acto, otro segundo) dan 0,89 o más de parecido; las de un partido o una marcha,
# hasta 0,88. Sin torch/open_clip todo devuelve None y los controles siguen sin estas reglas.
ATRIL = 0.7
MISMO_PLANO = 0.88
ETIQUETAS_ATRIL = ["a politician speaking at a podium or lectern with microphones", "a person giving a speech behind a lectern",
                   "a news photo of people", "a protest in the street", "a football match", "a portrait of a person", "a landscape"]
_textos_atril = None
_vectores = {}


def vector(ruta):
    """Vector CLIP normalizado de la foto (en memoria por corrida), o None."""
    ruta = str(ruta)
    if ruta not in _vectores:
        try:
            from PIL import Image
            m, pre, _, torch = _cargar()
            with torch.no_grad(), Image.open(ruta) as im:
                v = m.encode_image(pre(im.convert("RGB")).unsqueeze(0))
                v /= v.norm(dim=-1, keepdim=True)
            _vectores[ruta] = v[0]
        except Exception as e:
            print(f"  (sin vector CLIP para {ruta}: {type(e).__name__})")
            _vectores[ruta] = None
    return _vectores[ruta]


def puntaje_atril(ruta):
    """De 0 a 1: cuánto parece un funcionario hablando en un atril, o None si no se pudo."""
    global _textos_atril
    v = vector(ruta)
    if v is None:
        return None
    m, _, _, torch = _cargar()
    if _textos_atril is None:
        tok = open_clip_tokenizer()
        with torch.no_grad():
            t = m.encode_text(tok(ETIQUETAS_ATRIL))
            _textos_atril = t / t.norm(dim=-1, keepdim=True)
    pr = (100 * v @ _textos_atril.T).softmax(dim=-1).tolist()
    return round(pr[0] + pr[1], 2)


def open_clip_tokenizer():
    import open_clip
    return open_clip.get_tokenizer("ViT-B-32")


def parecido(r1, r2):
    """Parecido de 0 a 1 entre dos fotos (coseno de sus vectores CLIP), o None."""
    a, b = vector(r1), vector(r2)
    if a is None or b is None:
        return None
    return float(a @ b)


def planos(rutas):
    """Número de plano de cada foto, o None si no hay CLIP. Son el mismo plano dos fotos con parecido >= MISMO_PLANO,
    y todas las del funcionario en el atril (aunque sean de actos distintos, es la misma imagen para el lector)."""
    if not rutas:
        return []
    atr = [puntaje_atril(r) for r in rutas]
    if any(a is None for a in atr):
        return None
    padre = list(range(len(rutas)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    for i in range(len(rutas)):
        for j in range(i + 1, len(rutas)):
            if raiz(i) == raiz(j):
                continue
            if (atr[i] >= ATRIL and atr[j] >= ATRIL) or (parecido(rutas[i], rutas[j]) or 0) >= MISMO_PLANO:
                padre[raiz(j)] = raiz(i)
    nums = {}
    return [nums.setdefault(raiz(i), len(nums)) for i in range(len(rutas))]


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(puntaje_stock(p), puntaje_atril(p), p)
