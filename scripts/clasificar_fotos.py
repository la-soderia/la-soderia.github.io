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


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(puntaje_stock(p), p)
