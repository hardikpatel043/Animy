"""Core dip-pen ink engine.

Every drawn line in the film goes through `stroke()` (open) or `contour()`
(closed).  Each converts a point list into a filled, variable-width polygon:
centripetal Catmull-Rom smoothing -> pressure swell -> tapered ends -> slight
wobble.  No SVG stroke is ever used.
"""
import math
import numpy as np

INK = "#170b08"      # warm sepia-black, main ink
FINE = "#4d140a"     # translucent dark red, finest marks
FINE_OP = 0.72


# ----------------------------------------------------------------- utilities
def rng(seed):
    return np.random.default_rng(abs(int(seed)) % (2 ** 32))


def catmull_rom(pts, closed=False, spacing=1.6):
    """Centripetal Catmull-Rom through pts, sampled roughly every `spacing`."""
    P = np.asarray(pts, float)
    if len(P) < 2:
        return P
    if len(P) == 2 and not closed:
        n = max(2, int(np.linalg.norm(P[1] - P[0]) / spacing))
        t = np.linspace(0, 1, n)[:, None]
        return P[0] * (1 - t) + P[1] * t
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        d = np.linalg.norm(p2 - p1)
        if d < 1e-6:
            continue
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-4) ** 0.5
        t2 = t1 + max(d, 1e-4) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-4) ** 0.5
        n = max(2, int(math.ceil(d / spacing)))
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        C = (t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2
        out.append(C)
    if not out:
        return P[1:-1]
    C = np.vstack(out)
    if closed:
        C = np.vstack([C, C[:1]])
    else:
        C = np.vstack([C, P[-2]])
    return C


def arclen(C):
    seg = np.linalg.norm(np.diff(C, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(seg)])


def normals(C):
    T = np.gradient(C, axis=0)
    n = np.linalg.norm(T, axis=1, keepdims=True)
    n[n < 1e-9] = 1.0
    T = T / n
    return np.stack([-T[:, 1], T[:, 0]], axis=1)


def smooth_noise(s, r, scale=40.0, octaves=3):
    """Band-limited noise over arc length s (sum of random sines)."""
    out = np.zeros_like(s)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        f = (1.0 / scale) * (2 ** o) * r.uniform(0.7, 1.3)
        out += amp * np.sin(2 * math.pi * f * s + r.uniform(0, 2 * math.pi))
        tot += amp
        amp *= 0.5
    return out / tot


def fmt(poly):
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in poly) + "Z"


# ------------------------------------------------------------- ink strokes
def stroke_poly(C, w=4.0, seed=0, taper=None, taper_end=None, press=0.35,
                wobble=0.55, swell=0.25, min_frac=0.0, blunt_start=False):
    """Dense centreline C -> variable width polygon (list of xy)."""
    C = np.asarray(C, float)
    if len(C) < 2:
        return None
    r = rng(seed)
    s = arclen(C)
    L = s[-1]
    if L < 0.5:
        return None
    N = normals(C)
    # wobble the contour slightly
    C = C + N * (wobble * smooth_noise(s, r, scale=55.0))[:, None]
    N = normals(C)
    t = s / L
    ta = taper if taper is not None else min(0.42 * L, 5.5 * w + 4)
    tb = taper_end if taper_end is not None else min(0.42 * L, 6.5 * w + 4)
    a = np.clip(s / max(ta, 1e-3), 0, 1)
    b = np.clip((L - s) / max(tb, 1e-3), 0, 1)
    if blunt_start:
        a = np.ones_like(a) * 0.85 + 0.15 * a
    tp = np.sin(a * math.pi / 2) ** 0.75 * np.sin(b * math.pi / 2) ** 0.9
    tp = min_frac + (1 - min_frac) * tp
    pr = 1.0 + press * smooth_noise(s, r, scale=70.0, octaves=2)
    sw = 1.0 + swell * (np.sin(math.pi * t) - 0.5)
    hw = 0.5 * w * tp * pr * sw
    hw = np.maximum(hw, 0.0)
    left = C + N * hw[:, None]
    right = C - N * hw[:, None]
    poly = np.vstack([left, right[::-1]])
    return poly


def stroke(pts, w=4.0, seed=0, closed=False, color=INK, opacity=1.0,
           spacing=1.4, dense=False, **kw):
    C = np.asarray(pts, float) if dense else catmull_rom(pts, closed, spacing)
    poly = stroke_poly(C, w, seed, **kw)
    if poly is None:
        return ""
    op = f' fill-opacity="{opacity:.2f}"' if opacity < 1 else ""
    return f'<path d="{fmt(poly)}" fill="{color}"{op}/>'


def fine(pts, w=2.0, seed=0, **kw):
    """Finest marks: translucent dark red."""
    return stroke(pts, w=w, seed=seed, color=FINE, opacity=FINE_OP, **kw)


def contour(pts, w=4.0, seed=0, breaks=None, color=INK, opacity=1.0,
            spacing=1.4, **kw):
    """Ink a closed shape as 2-3 overlapping tapered strokes."""
    r = rng(seed + 9173)
    C = catmull_rom(pts, True, spacing)
    s = arclen(C)
    L = s[-1]
    if breaks is None:
        breaks = 1 if L < 90 else (2 if L < 420 else 3)
    start = r.uniform(0, L)
    out = []
    for k in range(breaks):
        a = start + k * L / breaks - r.uniform(0.02, 0.05) * L / breaks
        b = start + (k + 1) * L / breaks + r.uniform(0.03, 0.07) * L / breaks
        ss = np.linspace(a, b, max(8, int((b - a) / spacing)))
        ss = np.mod(ss, L)
        xs = np.interp(ss, s, C[:, 0])
        ys = np.interp(ss, s, C[:, 1])
        out.append(stroke(np.stack([xs, ys], 1), w, seed + 31 * k, dense=True,
                          color=color, opacity=opacity, **kw))
    return "".join(out)


# ----------------------------------------------------------------- fills
def jitter_closed(pts, seed=0, amt=0.6, spacing=2.0):
    C = catmull_rom(pts, True, spacing)
    r = rng(seed + 55)
    s = arclen(C)
    N = normals(C)
    C = C + N * (amt * smooth_noise(s, r, scale=18.0, octaves=2))[:, None]
    return C


def fill(pts, color, seed=0, jitter=0.6, opacity=1.0, smooth=True):
    if smooth:
        C = jitter_closed(pts, seed, jitter)
    else:
        C = np.asarray(pts, float)
    op = f' fill-opacity="{opacity:.2f}"' if opacity < 1 else ""
    return f'<path d="{fmt(C)}" fill="{color}"{op}/>'


def shape(pts, color, w=4.0, seed=0, ink=True, jitter=0.6, **kw):
    """Flat fill + ink contour."""
    s = fill(pts, color, seed, jitter)
    if ink and w > 0:
        s += contour(pts, w, seed, **kw)
    return s


def polygon_raw(poly, color, opacity=1.0):
    op = f' fill-opacity="{opacity:.2f}"' if opacity < 1 else ""
    return f'<path d="{fmt(poly)}" fill="{color}"{op}/>'


def blob(cx, cy, rx, ry, seed=0, lump=0.07, n=14, rot=0.0):
    """Lumpy ellipse control points."""
    r = rng(seed)
    out = []
    ph = r.uniform(0, 2 * math.pi, 4)
    for i in range(n):
        th = 2 * math.pi * i / n
        k = 1 + lump * (0.6 * math.sin(2 * th + ph[0]) + 0.5 * math.sin(3 * th + ph[1])
                        + 0.35 * math.sin(5 * th + ph[2])) + r.uniform(-lump, lump) * 0.4
        x, y = rx * k * math.cos(th), ry * k * math.sin(th)
        c, s_ = math.cos(rot), math.sin(rot)
        out.append((cx + x * c - y * s_, cy + x * s_ + y * c))
    return out


def ellipse_pts(cx, cy, rx, ry, n=16, rot=0.0, a0=0.0, a1=2 * math.pi):
    out = []
    c, s_ = math.cos(rot), math.sin(rot)
    closed = abs(a1 - a0 - 2 * math.pi) < 1e-6
    for i in range(n):
        th = a0 + (a1 - a0) * i / (n if closed else n - 1)
        x, y = rx * math.cos(th), ry * math.sin(th)
        out.append((cx + x * c - y * s_, cy + x * s_ + y * c))
    return out


def dot(x, y, r_, color=INK, opacity=1.0, seed=0):
    pts = ellipse_pts(x, y, r_, r_ * 0.9, n=7, rot=seed * 0.7)
    return fill(pts, color, seed, jitter=r_ * 0.12, opacity=opacity)


def xf(pts, dx=0, dy=0, sx=1, sy=None, rot=0.0, ox=0, oy=0):
    """Transform point list: scale & rotate about (ox,oy) then translate."""
    sy = sx if sy is None else sy
    c, s_ = math.cos(rot), math.sin(rot)
    out = []
    for x, y in pts:
        x, y = (x - ox) * sx, (y - oy) * sy
        out.append((ox + x * c - y * s_ + dx, oy + x * s_ + y * c + dy))
    return out


def mirror(pts, cx=0.0):
    return [(2 * cx - x, y) for x, y in pts]


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def svg_doc(body, w, h, vb=None):
    vb = vb or (0, 0, w, h)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="{vb[0]} {vb[1]} {vb[2]} {vb[3]}">{body}</svg>')


def group(body, tx=0, ty=0, sc=1.0, rot_deg=0.0, opacity=1.0):
    op = f' opacity="{opacity:.3f}"' if opacity < 1 else ""
    return (f'<g transform="translate({tx:.2f},{ty:.2f}) rotate({rot_deg:.2f}) '
            f'scale({sc:.4f})"{op}>{body}</g>')


def clip(body, clip_pts, cid, seed=0):
    C = jitter_closed(clip_pts, seed, 0.3)
    return (f'<clipPath id="{cid}"><path d="{fmt(C)}"/></clipPath>'
            f'<g clip-path="url(#{cid})">{body}</g>')


class Pen:
    """Maps local design units to output pixels.  Ink width grows only weakly
    with scale so the pen stays a 3-5 px dip pen in every shot size."""

    def __init__(self, scale=1.0, ox=0.0, oy=0.0, wpow=0.22):
        self.s = scale
        self.ox = ox
        self.oy = oy
        self.ws = scale ** wpow

    def p(self, pts):
        return [(self.ox + x * self.s, self.oy + y * self.s) for x, y in pts]

    def pt(self, x, y):
        return (self.ox + x * self.s, self.oy + y * self.s)

    def w(self, w):
        return w * self.ws

    def l(self, v):
        return v * self.s

    # convenience wrappers ------------------------------------------------
    def shape(self, pts, color, w=4.0, seed=0, ink=True, jitter=0.6, **kw):
        return shape(self.p(pts), color, self.w(w), seed, ink, jitter * self.ws, **kw)

    def fill(self, pts, color, seed=0, jitter=0.6, opacity=1.0):
        return fill(self.p(pts), color, seed, jitter * self.ws, opacity)

    def stroke(self, pts, w=4.0, seed=0, **kw):
        if "taper" in kw and kw["taper"] is not None:
            kw["taper"] = kw["taper"] * self.s
        if "taper_end" in kw and kw["taper_end"] is not None:
            kw["taper_end"] = kw["taper_end"] * self.s
        return stroke(self.p(pts), self.w(w), seed, **kw)

    def fine(self, pts, w=2.0, seed=0, **kw):
        return fine(self.p(pts), self.w(w), seed, **kw)

    def contour(self, pts, w=4.0, seed=0, **kw):
        return contour(self.p(pts), self.w(w), seed, **kw)

    def dot(self, x, y, r_, color=INK, opacity=1.0, seed=0):
        X, Y = self.pt(x, y)
        return dot(X, Y, r_ * self.s, color, opacity, seed)
