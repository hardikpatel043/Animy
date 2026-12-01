"""Film finish for a composed frame (applied before captions).

1 px ink softening, unsharp (r5, 60%) for a faint pale rim, chroma blurred more
than luma, ~2 px channel offset, slow drifting mottling, gentle bloom, warmth,
lifted deep-brown blacks, light vignette, fine luminance-only grain.
Fills stay smooth.
"""
import numpy as np
from PIL import Image, ImageFilter, ImageChops

_cache = {}


def _vignette(h, w):
    k = ("vig", h, w)
    if k not in _cache:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = ((xx - w / 2) / (w * 0.62)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2
        _cache[k] = (1 - 0.16 * np.clip(d, 0, 1.5) ** 1.3)[..., None].astype(np.float32)
    return _cache[k]


def _mottle(h, w, seed):
    k = ("mot", h, w, seed)
    if k not in _cache:
        r = np.random.default_rng(seed)
        small = (r.standard_normal(((h + 400) // 90 + 2, (w + 400) // 90 + 2)) * 127 + 128).clip(0, 255).astype(np.uint8)
        big = Image.fromarray(small).resize(((w + 400), (h + 400)), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
        a = (np.asarray(big).astype(np.float32) - 128) / 64.0
        _cache[k] = a
    return _cache[k]


def _grain(h, w, i, seed):
    k = ("grain", h, w, i % 12, seed)
    if k not in _cache:
        r = np.random.default_rng(seed * 100 + i % 12)
        g = r.standard_normal((h, w)).astype(np.float32)
        g = np.asarray(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)),
                       np.float32) - 128
        _cache[k] = g / 40.0
    return _cache[k]


def finish(img, t=0.0, seed=7, grain=3.0):
    """img: HxWx3 uint8 RGB (array or PIL).  t: seconds (drives drift + grain)."""
    im = img if isinstance(img, Image.Image) else Image.fromarray(img)
    w, h = im.size
    # 1. soften ink ~1 px, 2. unsharp r5 60% -> faint pale rim
    im = im.filter(ImageFilter.GaussianBlur(0.75))
    im = im.filter(ImageFilter.UnsharpMask(radius=5, percent=60, threshold=0))
    # 3. chroma blurred more than luma
    Y, Cb, Cr = im.convert("YCbCr").split()
    Cb = Cb.filter(ImageFilter.GaussianBlur(2.2))
    Cr = Cr.filter(ImageFilter.GaussianBlur(2.2))
    im = Image.merge("YCbCr", (Y, Cb, Cr)).convert("RGB")
    # 5. channel offset (~2 px total)
    R, G, B = im.split()
    R = ImageChops.offset(R, 1, 0)
    B = ImageChops.offset(B, -1, 0)
    im = Image.merge("RGB", (R, G, B))
    # 6. gentle bloom from the brights (computed at quarter res)
    small = im.resize((w // 4, h // 4), Image.BILINEAR)
    sa = np.asarray(small).astype(np.float32) / 255.0
    bright = np.clip(sa.mean(-1, keepdims=True) - 0.72, 0, 1) * sa
    bl = Image.fromarray((bright * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3.5)).resize((w, h), Image.BILINEAR)
    a = np.asarray(im).astype(np.float32) / 255.0
    a += 0.35 * np.asarray(bl, np.float32) / 255.0
    # 4. slow drifting mottling (luma multiply)
    big = _mottle(h, w, seed)
    ox = int(200 + 120 * np.sin(t * 0.21))
    oy = int(200 + 120 * np.cos(t * 0.17))
    a *= (1 + 0.028 * big[oy:oy + h, ox:ox + w])[..., None]
    # 7. warmth
    a[..., 0] *= 1.025
    a[..., 2] *= 0.965
    # 8. lifted deep-brown blacks
    brown = np.array([0.16, 0.10, 0.08], np.float32)
    lum = a.mean(-1, keepdims=True)
    lift = np.clip(0.11 - lum, 0, 0.11) * (0.55 / 0.11)
    a = a * (1 - lift) + brown * lift
    a = a * 0.97 + brown * 0.03
    # 9. light vignette
    a *= _vignette(h, w)
    # 10. fine luminance-only grain
    a += (_grain(h, w, int(t * 30), seed) * (grain / 255.0))[..., None]
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
