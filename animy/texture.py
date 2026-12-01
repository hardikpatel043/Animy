"""Reusable texture marks.  Everything routes through ink.stroke/fill."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon

from .ink import (INK, FINE, FINE_OP, stroke, fine, fill, dot, rng, catmull_rom,
                  ellipse_pts, contour, arclen)


def _poly(pts):
    P = catmull_rom(pts, True, 3.0)
    g = Polygon(P)
    if not g.is_valid:
        g = g.buffer(0)
    return g


def scatter_in(pts, n, seed, margin=0.0):
    """n quasi-random points inside closed control polygon pts."""
    g = _poly(pts)
    if margin:
        g = g.buffer(-margin)
    if g.is_empty:
        return []
    r = rng(seed)
    x0, y0, x1, y1 = g.bounds
    out = []
    tries = 0
    while len(out) < n and tries < n * 30:
        tries += 1
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if shapely.contains_xy(g, x, y):
            # mild blue-noise rejection
            if all((x - a) ** 2 + (y - b) ** 2 > ((x1 - x0) * (y1 - y0) / (n * 6.0)) for a, b in out[-40:]):
                out.append((x, y))
    return out


def tick(x, y, ang, ln, w=2.2, seed=0, red=False, curve=0.0):
    dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
    nx, ny = -dy * curve, dx * curve
    pts = [(x - dx / 2, y - dy / 2), (x + nx, y + ny), (x + dx / 2, y + dy / 2)]
    if red:
        return fine(pts, w=w, seed=seed, taper=ln * 0.45, taper_end=ln * 0.45, wobble=0.15)
    return stroke(pts, w=w, seed=seed, taper=ln * 0.45, taper_end=ln * 0.45, wobble=0.15)


def ticks_in(pts, n, seed, ang=-0.6, ang_jit=0.35, ln=7, w=2.0, red=True, field=None, margin=2):
    r = rng(seed + 1)
    out = []
    for i, (x, y) in enumerate(scatter_in(pts, n, seed, margin)):
        a = field(x, y) if field else ang
        a += r.uniform(-ang_jit, ang_jit)
        out.append(tick(x, y, a, ln * r.uniform(0.7, 1.25), w * r.uniform(0.8, 1.1),
                        seed + 7 * i, red=red, curve=r.uniform(-0.15, 0.15)))
    return "".join(out)


def dots_in(pts, n, seed, rad=1.3, red=True, margin=3):
    r = rng(seed + 3)
    out = []
    for i, (x, y) in enumerate(scatter_in(pts, n, seed, margin)):
        out.append(dot(x, y, rad * r.uniform(0.7, 1.2), FINE if red else INK,
                       FINE_OP if red else 1.0, seed + i))
    return "".join(out)


def dash_row(p0, p1, n, seed, dash=0.55, w=2.0, red=True, sag=0.0):
    """Row of short dashes from p0 to p1 (dash = fraction of each cell)."""
    r = rng(seed)
    out = []
    for i in range(n):
        t0 = (i + r.uniform(0, 1 - dash)) / n
        t1 = t0 + dash / n * r.uniform(0.7, 1.0)
        a = (p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0 + sag * math.sin(math.pi * t0))
        b = (p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1 + sag * math.sin(math.pi * t1))
        f = fine if red else stroke
        out.append(f([a, b], w=w, seed=seed + i, wobble=0.1))
    return "".join(out)


def fur(pts, n, seed, field, ln=12, w=2.4, red=False, margin=3):
    """Directional fur / knit ticks inside a region following field(x,y)->angle."""
    return ticks_in(pts, n, seed, ln=ln, w=w, red=red, field=field, ang_jit=0.18, margin=margin)


def crack(x, y, ang, ln, seed, w=2.4, depth=2):
    r = rng(seed)
    pts = [(x, y)]
    a = ang
    seg = ln / 5
    out = []
    for i in range(5):
        a += r.uniform(-0.6, 0.6)
        x += math.cos(a) * seg
        y += math.sin(a) * seg
        pts.append((x, y))
        if depth > 0 and r.random() < 0.35:
            out.append(crack(x, y, a + r.choice([-1, 1]) * r.uniform(0.5, 1.1),
                             ln * 0.45, seed + 17 * i + 1, w * 0.75, depth - 1))
    out.insert(0, stroke(pts, w=w, seed=seed, taper=w * 1.5, taper_end=ln * 0.5, press=0.5))
    return "".join(out)


def masonry(x0, y0, x1, y1, course, seed, w=2.4, block=(1.4, 2.6), gaps=0.22, red=False,
            light_side=None):
    """Broken course lines + staggered joints over a rectangle."""
    r = rng(seed)
    out = []
    y = y0 + course * r.uniform(0.3, 1.0)
    row = 0
    f = fine if red else stroke
    while y < y1:
        # course line in broken pieces
        x = x0
        while x < x1:
            ln = course * r.uniform(1.5, 4.5)
            if r.random() > gaps:
                yy = y + r.uniform(-1.5, 1.5)
                out.append(f([(x, yy), ((x + min(x + ln, x1)) / 2, yy + r.uniform(-1.2, 1.2)),
                              (min(x + ln, x1), yy + r.uniform(-1.5, 1.5))],
                             w=w, seed=seed + row * 101 + int(x)))
            x += ln + course * r.uniform(0.1, 0.5)
        # joints
        x = x0 + (row % 2) * course * 0.8 + course * r.uniform(0, 1)
        while x < x1:
            if r.random() > gaps:
                out.append(f([(x, y - course + 2), (x + r.uniform(-1.5, 1.5), y - 2)],
                             w=w * 0.85, seed=seed + row * 37 + int(x) * 3))
            x += course * r.uniform(*block)
        y += course * r.uniform(0.85, 1.15)
        row += 1
    return "".join(out)


def wood_grain(x0, y0, x1, y1, seed, n=10, w=1.8, vertical=False, seams=0):
    r = rng(seed)
    out = []
    for i in range(n):
        if vertical:
            x = r.uniform(x0, x1)
            ya = r.uniform(y0, y1)
            ln = r.uniform(8, 22)
            out.append(fine([(x, ya), (x + r.uniform(-1, 1), ya + ln)], w=w, seed=seed + i))
        else:
            y = r.uniform(y0, y1)
            xa = r.uniform(x0, x1)
            ln = r.uniform(8, 22)
            out.append(fine([(xa, y), (xa + ln, y + r.uniform(-1, 1))], w=w, seed=seed + i))
    for k in range(seams):
        if vertical:
            x = x0 + (x1 - x0) * (k + 1) / (seams + 1)
            out.append(stroke([(x, y0), (x + r.uniform(-2, 2), (y0 + y1) / 2), (x, y1)], w=2.6, seed=seed + 500 + k))
        else:
            y = y0 + (y1 - y0) * (k + 1) / (seams + 1)
            out.append(stroke([(x0, y), ((x0 + x1) / 2, y + r.uniform(-2, 2)), (x1, y)], w=2.6, seed=seed + 500 + k))
    return "".join(out)


def scroll(cx, cy, rad, seed, turns=1.6, w=2.4, flip=1, color=INK):
    pts = []
    n = 22
    for i in range(n):
        t = i / (n - 1)
        th = flip * t * turns * 2 * math.pi
        rr = rad * (1 - 0.82 * t)
        pts.append((cx + rr * math.cos(th), cy + rr * math.sin(th)))
    out = stroke(pts, w=w, seed=seed, color=color, taper=rad * 0.6, taper_end=rad * 0.3)
    # leaf tick off the outer end
    out += stroke([(cx + rad, cy), (cx + rad * 1.5, cy - flip * rad * 0.5)], w=w * 0.8, seed=seed + 1, color=color)
    return out


def medallion(cx, cy, rad, seed, fill_c=None, ink_w=2.4, petals=8):
    out = ""
    if fill_c:
        out += fill(ellipse_pts(cx, cy, rad, rad, 14), fill_c, seed)
    out += contour(ellipse_pts(cx, cy, rad, rad, 14), ink_w, seed)
    for i in range(petals):
        a = 2 * math.pi * i / petals
        p0 = (cx + math.cos(a) * rad * 0.3, cy + math.sin(a) * rad * 0.3)
        p1 = (cx + math.cos(a + 0.25) * rad * 0.72, cy + math.sin(a + 0.25) * rad * 0.72)
        p2 = (cx + math.cos(a) * rad * 0.85, cy + math.sin(a) * rad * 0.85)
        out += fine([p0, p1, p2], w=ink_w * 0.8, seed=seed + i)
    out += dot(cx, cy, rad * 0.16, INK, 1.0, seed)
    return out


def floral(cx, cy, rad, seed, petal_c, center_c, w=2.0):
    out = ""
    for i in range(5):
        a = 2 * math.pi * i / 5 + seed * 0.3
        px, py = cx + math.cos(a) * rad * 0.55, cy + math.sin(a) * rad * 0.55
        pts = ellipse_pts(px, py, rad * 0.5, rad * 0.3, 8, rot=a)
        out += fill(pts, petal_c, seed + i, 0.3)
        out += contour(pts, w * 0.8, seed + i, breaks=1)
    out += dot(cx, cy, rad * 0.25, center_c, 1, seed)
    return out


def sparkle(x, y, size, seed=0, color="#fff8e0"):
    """Single four-point glint."""
    s = size
    pts = [(x, y - s), (x + s * 0.16, y - s * 0.16), (x + s, y), (x + s * 0.16, y + s * 0.16),
           (x, y + s), (x - s * 0.16, y + s * 0.16), (x - s, y), (x - s * 0.16, y - s * 0.16)]
    return fill(pts, color, seed, 0.0, smooth=False) + dot(x, y, s * 0.12, "#ffffff", 1, seed)


def barbed(pts, seed, amp=4.0, every=9.0, closed=True):
    """Return a closed outline with small barbs along it (for facial hair)."""
    C = catmull_rom(pts, closed, 2.0)
    s = arclen(C)
    L = s[-1]
    r = rng(seed)
    n = max(6, int(L / every))
    ss = np.linspace(0, L, n * 2 + 1)
    xs = np.interp(ss, s, C[:, 0])
    ys = np.interp(ss, s, C[:, 1])
    P = np.stack([xs, ys], 1)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6)
    N = np.stack([T[:, 1], -T[:, 0]], 1)
    cen = P.mean(axis=0)
    sgn = np.sign(np.sum(N * (P - cen), axis=1))
    sgn[sgn == 0] = 1
    N = N * sgn[:, None]
    out = []
    for i in range(len(P)):
        k = amp * r.uniform(0.6, 1.3) if i % 2 == 1 else -amp * 0.15
        out.append(P[i] + N[i] * k + T[i] * (amp * 0.5 if i % 2 == 1 else 0))
    return out
