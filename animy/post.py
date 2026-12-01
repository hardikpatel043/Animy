"""Film finish for a composed frame (applied before captions)."""
import numpy as np
from scipy import ndimage as ndi

_noise_cache = {}


def _lowfreq(h, w, seed, scale=180):
    key = (h, w, seed, scale)
    if key not in _noise_cache:
        r = np.random.default_rng(seed)
        small = r.standard_normal((h // scale + 3, w // scale + 3))
        big = ndi.zoom(small, scale, order=3)
        _noise_cache[key] = big
    return _noise_cache[key]


def finish(img, t=0.0, seed=7, grain=3.2):
    """img: HxWx3 uint8 RGB.  t: seconds (drives mottling drift + grain)."""
    a = img.astype(np.float32) / 255.0
    h, w, _ = a.shape
    # 1. soften the ink ~1px
    a = ndi.gaussian_filter(a, sigma=(0.75, 0.75, 0))
    # 2. unsharp at radius 5, 60% -> faint pale rim around ink
    blur5 = ndi.gaussian_filter(a, sigma=(5, 5, 0))
    a = np.clip(a + 0.6 * (a - blur5), 0, 1)
    # 3. chroma blurred more than luma
    Y = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    Cb = a[..., 2] - Y
    Cr = a[..., 0] - Y
    Cb = ndi.gaussian_filter(Cb, 2.2)
    Cr = ndi.gaussian_filter(Cr, 2.2)
    # 4. subtle slowly drifting mottling (luma multiply)
    big = _lowfreq(h + 400, w + 400, seed)
    ox = int(200 + 120 * np.sin(t * 0.21))
    oy = int(200 + 120 * np.cos(t * 0.17))
    mot = big[oy:oy + h, ox:ox + w]
    Y = Y * (1 + 0.028 * mot)
    R = Y + Cr
    B = Y + Cb
    G = (Y - 0.299 * R - 0.114 * B) / 0.587
    a = np.stack([R, G, B], -1)
    # 5. channel offset ~2px total
    a[..., 0] = np.roll(a[..., 0], 1, axis=1)
    a[..., 2] = np.roll(a[..., 2], -1, axis=1)
    # 6. gentle bloom
    lum = a.mean(-1, keepdims=True)
    bright = np.clip(lum - 0.72, 0, 1) * a
    a = a + 0.35 * ndi.gaussian_filter(bright, sigma=(14, 14, 0))
    # 7. warmth
    a[..., 0] *= 1.025
    a[..., 2] *= 0.965
    # 8. lifted deep-brown blacks
    brown = np.array([0.16, 0.10, 0.08], np.float32)
    lum = a.mean(-1, keepdims=True)
    lift = np.clip(0.11 - lum, 0, 0.11) / 0.11
    a = a * (1 - 0.55 * lift) + brown * 0.55 * lift
    a = a * 0.97 + brown * 0.03
    # 9. light vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((xx - w / 2) / (w * 0.62)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2
    a *= (1 - 0.16 * np.clip(d, 0, 1.5) ** 1.3)[..., None]
    # 10. fine luminance-only grain
    r = np.random.default_rng(int(t * 30) + seed * 1000)
    g = r.standard_normal((h, w)).astype(np.float32) * (grain / 255.0)
    g = ndi.gaussian_filter(g, 0.5)
    a += g[..., None]
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
