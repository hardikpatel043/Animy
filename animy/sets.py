"""Locations, each in four parallax layers: sky, back, mid, fore.

World size is SW x SH local units (output px at zoom 1); the 1080x1920
frame sees a window of it, so the camera can push, drift and orbit.
"""
import math

from .ink import INK, Pen, ellipse_pts, blob, rng, fill, contour, stroke, fmt, jitter_closed
from . import texture as tx
from .palette import (DAY, NIGHT, COBALT, SALMON, CREAM, SAFFRON, MADDER, GOLD, RED, CREAMS, BLUE, LEAF, BARK, STONE, LILAC)

SW, SH = 1440, 2400


def D(pts, step=36.0, closed=True):
    """Densify straight edges so Catmull-Rom smoothing keeps them straight."""
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(L / step))
        for j in range(k):
            t = j / k
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if not closed:
        out.append(pts[-1])
    return out


def rect(x0, y0, x1, y1):
    return D([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def flat(x0, y0, x1, y1, c):
    return f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="{c}"/>'


def cloud(pen, x, y, w, seed, c=None, shade=None):
    c = c or CREAMS["light"]
    shade = shade or "#d6dcec"
    r = rng(seed)
    n = 5
    base_l, base_r = x - w / 2, x + w / 2
    top = []
    xs = [base_l] + sorted(r.uniform(base_l + w * 0.1, base_r - w * 0.1, n - 1)) + [base_r]
    for k in range(n):
        a, b = xs[k], xs[k + 1]
        cx = (a + b) / 2
        rad = (b - a) / 2 * 1.15
        hump = w * 0.08 * math.sin(math.pi * (k + 0.5) / n) + rad * 0.3
        for j in range(5):
            th = math.pi - math.pi * j / 4
            top.append((cx + rad * math.cos(th) * 0.95, y - hump - rad * 0.8 * math.sin(th)))
    body = top + [(base_r + w * 0.02, y + w * 0.05), (x, y + w * 0.08), (base_l - w * 0.02, y + w * 0.05)]
    o = pen.fill(body, c, seed, 0.4)
    o += pen.fill([(base_l, y + w * 0.05), (x, y + w * 0.08), (base_r, y + w * 0.05), (base_r - w * 0.05, y - w * 0.03),
                   (x, y - w * 0.0), (base_l + w * 0.05, y - w * 0.03)], shade, seed + 1, 0.3)
    o += pen.contour(body, 3.6, seed + 2)
    # puff seams
    for k in range(1, n):
        o += pen.fine([(xs[k], y - w * 0.02), (xs[k] + w * 0.03, y - w * 0.09)], 2.0, seed + 10 + k)
    return o


def hills(pen, y, amp, seed, color, shade, x0=-100, x1=SW + 100, n=7, ink=True):
    r = rng(seed)
    pts = [(x0, SH + 50)]
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        pts.append((x, y - amp * r.uniform(0.3, 1.0)))
    pts.append((x1, SH + 50))
    o = pen.fill(pts[1:-1] + D([(x1, SH + 50), (x0, SH + 50)], closed=False)[:-1] + [pts[0]] if False else D([pts[-1], pts[0]], closed=False)[:-1] + pts[:-1], color, seed, 0.6) if False else pen.fill(pts[1:-1] + [(x1, SH + 50)] + D([(x1, SH + 50), (x0, SH + 50)], 60, closed=False)[1:], color, seed, 0.6)
    # hard diagonal shadow faces
    for k in range(1, n):
        px, py = pts[k + 1]
        o += pen.fill(D([(px, py), (px + (x1 - x0) / n * 0.45, y + amp * 0.3), (px + (x1 - x0) / n * 0.25, SH + 50), (px - 10, SH + 50)]), shade, seed + k, 0.4)
    if ink:
        o += pen.stroke(pts[1:-1], 3.6, seed + 99)
    return o


def tree(pen, x, y, h, seed, leaf=LEAF, bark=BARK, flowers=None, night=False):
    r = rng(seed)
    o = ""
    tr = [(x - h * 0.05, y), (x - h * 0.03, y - h * 0.55), (x + h * 0.03, y - h * 0.55), (x + h * 0.06, y)]
    o += pen.shape(tr, bark["base"], 4.0, seed)
    o += pen.fill([(x + h * 0.005, y - h * 0.55), (x + h * 0.03, y - h * 0.55), (x + h * 0.06, y), (x + h * 0.02, y)], bark["dark"], seed + 1, 0.2)
    o += tx.wood_grain(*pen.pt(x - h * 0.04, y - h * 0.5), *pen.pt(x + h * 0.04, y), seed + 2, n=8, w=pen.w(1.8), vertical=True)
    for k in range(5):
        cx = x + r.uniform(-0.3, 0.3) * h
        cy = y - h * (0.6 + r.uniform(0, 0.35))
        b = blob(cx, cy, h * r.uniform(0.18, 0.28), h * r.uniform(0.13, 0.2), seed + 10 + k, 0.15, 12)
        o += pen.shape(b, leaf["base"], 3.8, seed + 10 + k)
        o += pen.fill([(cx, cy - h * 0.3), (cx + h * 0.4, cy - h * 0.3), (cx + h * 0.4, cy + h * 0.3), (cx + h * 0.08, cy + h * 0.3)],
                      leaf["dark"], seed + 20 + k, 0.3) if False else ""
        o += tx.ticks_in(pen.p(b), 10, seed + 30 + k, ang=-0.9, ln=pen.l(9), w=pen.w(2.0), red=False if night else True)
        if flowers:
            for j in range(4):
                fx, fy = cx + r.uniform(-1, 1) * h * 0.14, cy + r.uniform(-1, 1) * h * 0.1
                o += tx.floral(*pen.pt(fx, fy), pen.l(h * 0.03), seed + 40 + k * 5 + j, flowers, SAFFRON, pen.w(1.6))
    return o


def leaf_shadow(pen, x, y, h, seed, color):
    return pen.fill(blob(x + h * 0.3, y + 10, h * 0.45, h * 0.06, seed, 0.2, 10), color, seed, 0.4)


def waves(pen, y0, y1, seed, rows=10, color=None):
    color = color or CREAMS["light"]
    r = rng(seed)
    o = ""
    for k in range(rows):
        t = k / max(rows - 1, 1)
        y = y0 + (y1 - y0) * t ** 1.4
        n = int(6 + 10 * t)
        for j in range(n):
            x = r.uniform(-50, SW + 50)
            ln = 20 + 70 * t
            o += pen.stroke([(x, y), (x + ln * 0.5, y - 4 - 6 * t), (x + ln, y)], 2.4 + 2 * t, seed + k * 50 + j, color=color, wobble=0.2)
    return o


def moon(pen, x, y, r_, seed):
    o = pen.fill(ellipse_pts(x, y, r_ * 2.1, r_ * 2.1, 24), NIGHT["halo"], seed, 0.6, opacity=0.35)
    o += pen.fill(ellipse_pts(x, y, r_ * 1.5, r_ * 1.5, 24), NIGHT["halo"], seed + 1, 0.6, opacity=0.45)
    disc = ellipse_pts(x, y, r_, r_, 20)
    o += pen.fill(disc, NIGHT["moon"], seed + 2)
    o += pen.fill(blob(x + r_ * 0.3, y + r_ * 0.2, r_ * 0.25, r_ * 0.18, seed + 3, 0.2, 8), "#e9dcc6", seed + 3)
    o += pen.fill(blob(x - r_ * 0.35, y - r_ * 0.3, r_ * 0.15, r_ * 0.12, seed + 4, 0.2, 8), "#e9dcc6", seed + 4)
    o += pen.contour(disc, 3.2, seed + 5)
    return o


def stars(pen, n, seed, y1=1200):
    r = rng(seed)
    o = ""
    for k in range(n):
        x, y = r.uniform(0, SW), r.uniform(0, y1)
        if r.random() < 0.15:
            o += tx.sparkle(*pen.pt(x, y), pen.l(r.uniform(5, 9)), seed + k, NIGHT["moon"])
        else:
            o += pen.dot(x, y, r.uniform(1.2, 2.4), NIGHT["moon"], 0.8, seed + k)
    return o


def tower(pen, x, base, w, h, seed, lit, shade, dome=True, night=True):
    """Lanka tower: masonry body, gold dome, windows (lit salmon at night)."""
    o = ""
    body = rect(x - w / 2, base - h, x + w / 2, base)
    o += pen.fill(body, lit, seed)
    o += pen.fill(D([(x + w * 0.05, base - h), (x + w / 2, base - h), (x + w / 2, base), (x + w * 0.2, base)], 30), shade, seed + 1, 0.3)
    o += tx.masonry(*pen.pt(x - w / 2 + 3, base - h + 6), *pen.pt(x + w / 2 - 3, base - 4), pen.l(max(w * 0.12, 14)), seed + 2,
                    w=pen.w(1.9), red=True)
    for k in range(int(h // 90)):
        wy = base - h + 40 + k * 90
        win = [(x - w * 0.12, wy + 40), (x - w * 0.12, wy + 12), (x, wy), (x + w * 0.12, wy + 12), (x + w * 0.12, wy + 40)]
        o += pen.shape(win, NIGHT["fire_hot"] if night and k % 2 == 0 else INK, 3.0, seed + 10 + k)
    o += pen.contour(body, 4.0, seed + 3)
    if dome:
        d = [(x - w * 0.6, base - h), (x - w * 0.55, base - h - w * 0.4), (x - w * 0.2, base - h - w * 0.75), (x, base - h - w * 1.1),
             (x + w * 0.2, base - h - w * 0.75), (x + w * 0.55, base - h - w * 0.4), (x + w * 0.6, base - h)]
        o += pen.shape(d, GOLD["base"], 4.0, seed + 4)
        o += pen.fill([(x + w * 0.1, base - h - w * 0.9), (x + w * 0.2, base - h - w * 0.75), (x + w * 0.55, base - h - w * 0.4),
                       (x + w * 0.6, base - h), (x + w * 0.15, base - h)], GOLD["dark"], seed + 5, 0.3)
        o += pen.stroke([(x, base - h - w * 1.1), (x, base - h - w * 1.4)], 4, seed + 6)
        o += tx.sparkle(*pen.pt(x - w * 0.25, base - h - w * 0.55), pen.l(w * 0.1), seed + 7)
    return o


def pillar(pen, x, y0, y1, w, seed, c, shade):
    o = pen.fill(rect(x - w / 2, y0, x + w / 2, y1), c, seed)
    o += pen.fill(rect(x + w * 0.1, y0, x + w / 2, y1), shade, seed + 1)
    for k in range(int((y1 - y0) // 160)):
        y = y0 + 80 + k * 160
        o += tx.scroll(*pen.pt(x - w * 0.15, y), pen.l(w * 0.16), seed + 10 + k, w=pen.w(2.0), color=INK)
        o += tx.scroll(*pen.pt(x + w * 0.15, y + 30), pen.l(w * 0.16), seed + 30 + k, w=pen.w(2.0), flip=-1, color=INK)
    o += pen.shape(rect(x - w * 0.65, y0 - 20, x + w * 0.65, y0 + 16), GOLD["base"], 3.8, seed + 2)
    o += pen.shape(rect(x - w * 0.65, y1 - 16, x + w * 0.65, y1 + 20), GOLD["base"], 3.8, seed + 3)
    o += pen.stroke([(x - w / 2, y0 + 16), (x - w / 2, y1 - 16)], 4, seed + 4)
    o += pen.stroke([(x + w / 2, y0 + 16), (x + w / 2, y1 - 16)], 4, seed + 5)
    return o


# =================================================================== sets
def set_sky(t=0.0):
    """The abduction: day sky over the forest."""
    p = Pen(1.0)
    sky = flat(0, 0, SW, SH, DAY["sky"]) + flat(0, 1300, SW, SH, "#d6e1f1")
    sky += p.fill(ellipse_pts(1100, 380, 90, 90, 18), DAY["sun"], 2) + p.contour(ellipse_pts(1100, 380, 90, 90, 18), 3.4, 3)
    back = ""
    for k, (x, y, w) in enumerate([(300, 600, 420), (1000, 900, 520), (500, 1150, 380), (1200, 1400, 460)]):
        back += cloud(p, x + 40 * math.sin(t * 0.3 + k), y, w, 100 + k)
    back += hills(p, 1900, 160, 200, "#8ea6d8", "#6f80c4")
    mid = ""
    for k in range(9):
        x = -40 + k * 190
        mid += tree(p, x, 2250, 520, 300 + k)
    fore = ""
    for k, (x, y, w) in enumerate([(-60, 2000, 700), (1400, 1750, 600)]):
        fore += cloud(p, x, y, w, 400 + k)
    return dict(sky=sky, back=back, mid=mid, fore=fore)


def set_hermitage(t=0.0):
    p = Pen(1.0)
    sky = flat(0, 0, SW, SH, DAY["sky"]) + p.fill(rect(-20, 900, SW + 20, SH + 20), DAY["sky_low"], 1)
    sky += cloud(p, 400, 500, 500, 11) + cloud(p, 1150, 700, 360, 12)
    back = hills(p, 1150, 220, 20, "#8ea6d8", "#6f80c4") + hills(p, 1350, 120, 21, LEAF["light"], "#6f8a8a")
    # river band
    back += p.fill(D([(-20, 1420), (SW + 20, 1380), (SW + 20, 1500), (-20, 1540)]), DAY["sea_light"], 22)
    back += waves(p, 1400, 1510, 23, rows=4, color=CREAMS["light"])
    back += p.fill(rect(-20, 1480, SW + 20, SH + 20), "#b9c48a", 24)
    mid = ""
    # thatched hut
    hx, hy = 860, 1900
    walls = rect(hx - 230, hy - 300, hx + 230, hy)
    mid += p.fill(walls, BARK["light"], 30)
    mid += p.fill([(hx + 40, hy - 300), (hx + 230, hy - 300), (hx + 230, hy), (hx + 120, hy)], DAY["shadow"], 31, 0.3)
    mid += tx.wood_grain(*p.pt(hx - 225, hy - 290), *p.pt(hx + 225, hy - 5), 32, n=40, w=p.w(1.8), vertical=True, seams=7)
    mid += p.contour(walls, 4.2, 33)
    door = [(hx - 70, hy), (hx - 70, hy - 190), (hx, hy - 230), (hx + 70, hy - 190), (hx + 70, hy)]
    mid += p.shape(door, "#3a2a40", 4.0, 34)
    roof = [(hx - 320, hy - 280), (hx, hy - 560), (hx + 320, hy - 280), (hx + 280, hy - 250), (hx - 280, hy - 250)]
    mid += p.fill(roof, GOLD["light"], 35)
    mid += p.fill([(hx, hy - 560), (hx + 320, hy - 280), (hx + 280, hy - 250), (hx + 20, hy - 250)], GOLD["dark"], 36, 0.3)
    mid += tx.ticks_in(p.p(roof), 90, 37, ang=1.2, ang_jit=0.2, ln=26, w=2.2, red=True)
    mid += p.contour(roof, 4.4, 38)
    for k in range(4):
        mid += tree(p, [120, 380, 1260, 1380][k], [2050, 1800, 1750, 2120][k], [620, 480, 520, 700][k], 40 + k, flowers=CREAMS["light"] if k == 1 else None)
    mid += p.fill(rect(-20, 2100, SW + 20, SH + 20), "#a8b47a", 50)
    fore = ""
    r = rng(60)
    for k in range(40):
        x = r.uniform(0, SW)
        y = r.uniform(2140, 2390)
        for j in range(4):
            a = -math.pi / 2 + (j - 1.5) * 0.3
            fore += p.stroke([(x, y), (x + math.cos(a) * 30, y + math.sin(a) * 40)], 3, 61 + k * 5 + j)
    for k in range(10):
        fore += tx.floral(*p.pt(r.uniform(0, SW), r.uniform(2160, 2380)), 14, 70 + k, SALMON, SAFFRON, 2)
    return dict(sky=sky, back=back, mid=mid, fore=fore)


def set_shore(t=0.0):
    p = Pen(1.0)
    sky = flat(0, 0, SW, SH, DAY["sky"]) + p.fill(rect(-20, 700, SW + 20, SH + 20), "#f2d9b8", 1)
    sky += p.fill(ellipse_pts(300, 780, 110, 110, 20), DAY["sun"], 2) + p.contour(ellipse_pts(300, 780, 110, 110, 20), 3.4, 3)
    sky += cloud(p, 900, 420, 520, 4) + cloud(p, 350, 560, 300, 5)
    back = p.fill(rect(-20, 1000, SW + 20, SH + 20), DAY["sea"], 10)
    # Lanka on the horizon: a gold glint of towers on a cliff
    back += p.shape([(820, 1004), (900, 940), (980, 930), (1080, 950), (1180, 1004), (1000, 1010)], "#8a7d9c", 3.4, 11)
    for k in range(6):
        x = 900 + k * 45
        back += p.shape(rect(x - 10, 950 - 30 - 25 * (k % 3), x + 10, 950), GOLD["base"], 2.6, 12 + k)
        back += p.shape([(x - 12, 920 - 25 * (k % 3)), (x, 890 - 25 * (k % 3)), (x + 12, 920 - 25 * (k % 3))], GOLD["light"], 2.4, 20 + k)
    back += tx.sparkle(*p.pt(980, 880), 18, 30)
    back += waves(p, 1020, 1700, 31, rows=12)
    back += p.fill(D([(-20, 1700), (SW + 20, 1650), (SW + 20, 1760), (-20, 1800)]), DAY["sea_light"], 32, 0.8)
    mid = p.fill(D([(-20, 1760), (SW + 20, 1700), (SW + 20, SH + 20), (-20, SH + 20)]), "#ead2a4", 40)
    mid += p.fill(D([(700, 1720), (SW + 20, 1700), (SW + 20, SH + 20), (1100, SH + 20)]), DAY["shadow"], 41, 0.6, opacity=0.45)
    mid += tx.dots_in(p.p([(0, 1800), (SW, 1760), (SW, SH), (0, SH)]), 160, 42, rad=1.6)
    fore = ""
    from .cast import extras as X
    fore += X.stone(Pen(1.6, 160, 2250), 50, 160, 100) + X.stone(Pen(1.2, 1300, 2300), 51, 140, 90)
    return dict(sky=sky, back=back, mid=mid, fore=fore)


def set_lanka(t=0.0, burning=False, parapet=True):
    p = Pen(1.0)
    sky = flat(0, 0, SW, SH, NIGHT["sky"]) + p.fill(rect(-20, 1100, SW + 20, SH + 20), NIGHT["sky_low"], 1)
    sky += stars(p, 70, 2)
    sky += moon(p, 1080, 420, 90, 3)
    if burning:
        sky += p.fill(D([(-20, 1000), (SW + 20, 900), (SW + 20, SH + 20), (-20, SH + 20)]), "#c0503e", 4, 0.8, opacity=0.65)
    back = ""
    for k in range(9):
        x = -40 + k * 180
        h = 500 + 260 * ((k * 37) % 5) / 4
        back += tower(p, x, 1800, 120 + (k % 3) * 20, h, 100 + k * 20, "#8f86c4", "#5a5aa8", night=True)
    mid = ""
    for k in range(4):
        x = 120 + k * 400
        h = 700 + 160 * (k % 2)
        mid += tower(p, x, 2100, 220, h, 300 + k * 30, NIGHT["light"], NIGHT["shadow"], night=True)
    mid += p.fill(rect(-20, 2080, SW + 20, SH + 20), "#3a3f92", 400)
    mid += tx.masonry(0, 2090, SW, SH, 40, 401, w=2.4, red=False)
    fore = ""
    if not parapet:
        # open battleground: trampled earth in front of the walls
        mid += p.fill(D([(-20, 2020), (SW + 20, 1990), (SW + 20, SH + 20), (-20, SH + 20)]), "#7a5a6a", 450)
        mid += p.fill(D([(700, 2000), (SW + 20, 1990), (SW + 20, SH + 20), (1000, SH + 20)]), "#4a3f7a", 451, opacity=0.6)
        mid += tx.dots_in(p.p(D([(0, 2040), (SW, 2010), (SW, SH), (0, SH)])), 140, 452, rad=1.8)
        mid += p.stroke([(-20, 2020), (SW / 2, 2004), (SW + 20, 1990)], 4.0, 453)
        if burning:
            from .cast.extras import flame
            r = rng(600)
            for k in range(10):
                fore += flame(p, r.uniform(0, SW), r.uniform(1300, 1900), r.uniform(60, 120), 600 + k, t)
        return dict(sky=sky, back=back, mid=mid, fore=fore)
    # parapet wall with merlons across the foreground
    par = D([(-20, 2400), (-20, 2190)], 40, closed=False)
    for k in range(9):
        x = -20 + k * 180
        par += [(x, 2190), (x + 20, 2190), (x + 20, 2120), (x + 110, 2120), (x + 110, 2190)]
    par += D([(SW + 20, 2190), (SW + 20, 2400)], 40, closed=False)
    fore += p.fill(par, "#2b3f9c", 500, 0.3)
    fore += tx.masonry(0, 2130, SW, 2400, 38, 501, w=2.2, red=False)
    fore += p.contour(par, 4.2, 502)
    from .cast.extras import torch
    for k, x in enumerate((240, 1200)):
        fore += torch(Pen(1.3, x, 2010), 510 + k, t)
    if burning:
        from .cast.extras import flame
        r = rng(600)
        for k in range(14):
            fore += flame(p, r.uniform(0, SW), r.uniform(1300, 2100), r.uniform(60, 140), 600 + k, t)
    return dict(sky=sky, back=back, mid=mid, fore=fore)


def set_garden(t=0.0):
    p = Pen(1.0)
    sky = flat(0, 0, SW, SH, NIGHT["sky"]) + stars(p, 50, 2) + moon(p, 360, 380, 80, 3)
    back = p.fill(rect(-20, 1300, SW + 20, 1700), "#6a5aa8", 10)
    back += tx.masonry(0, 1310, SW, 1690, 46, 11, w=2.4, red=False)
    back += p.stroke([(-20, 1300), (SW + 20, 1300)], 4.4, 12)
    for k in range(5):
        x = 80 + k * 320
        back += p.shape([(x - 30, 1300), (x, 1220), (x + 30, 1300)], GOLD["base"], 3.4, 13 + k)
    back += tower(p, 1150, 1300, 160, 380, 20, "#8f86c4", "#5a5aa8")
    mid = p.fill(rect(-20, 1690, SW + 20, SH + 20), "#3d4f8c", 30)
    mid += tree(p, 520, 2050, 1300, 31, leaf={"base": "#3f6f78", "dark": "#24406a", "light": "#6a9a8a"}, flowers=MADDER, night=True)
    mid += p.fill(blob(900, 2070, 520, 40, 32, 0.1, 14), "#2b3f78", 32, 0.5)
    fore = ""
    r = rng(40)
    for k in range(18):
        x, y = r.uniform(0, SW), r.uniform(2200, 2400)
        fore += tx.floral(*p.pt(x, y), 18, 41 + k, RED["light"], SAFFRON, 2)
    for k in range(30):
        x, y = r.uniform(0, SW), r.uniform(1900, 2350)
        fore += p.stroke([(x, y), (x + 8, y - 26)], 2.4, 80 + k, color="#7a8acc")
    return dict(sky=sky, back=back, mid=mid, fore=fore)


def set_hall(t=0.0):
    """Ravana's throne hall: cool room, one warm shaft from a high window."""
    p = Pen(1.0)
    cool, cool_d = "#5b5aa6", "#3d3f8a"
    sky = flat(0, 0, SW, SH, cool)
    sky += tx.masonry(0, 0, SW, 1800, 60, 1, w=2.2, red=False)
    # window high left
    win = D([(200, 700), (200, 420)], 30, closed=False) + [(300, 320)] + D([(400, 420), (400, 700), (200, 700)], 30, closed=False)[:-1]
    sky += p.shape(win, DAY["sun"], 4.2, 2)
    sky += p.stroke([(300, 330), (300, 700)], 6, 3) + p.stroke([(200, 520), (400, 520)], 6, 4)
    back = ""
    for k in range(4):
        back += pillar(p, 140 + k * 390, 300, 1850, 120, 10 + k * 20, "#7a72b8", cool_d)
    # throne
    th = D([(560, 1850), (560, 1300)], 40, closed=False) + [(620, 1180), (720, 1120), (820, 1180)] + D([(880, 1300), (880, 1850), (560, 1850)], 40, closed=False)[:-1]
    back += p.shape(th, GOLD["base"], 4.4, 100)
    back += p.fill(D([(720, 1120), (820, 1180), (880, 1300), (880, 1850), (740, 1850)]), GOLD["dark"], 101, 0.3)
    back += p.shape(rect(600, 1500, 840, 1600), MADDER, 4, 102)
    for k in range(3):
        back += tx.medallion(*p.pt(720, 1240 + k * 80), 22, 103 + k, GOLD["light"], 2.4)
    back += tx.sparkle(*p.pt(700, 1200), 16, 110)
    mid = p.fill(rect(-20, 1850, SW + 20, SH + 20), cool_d, 200)
    # floor tiles in perspective
    for k in range(12):
        x = -400 + k * 200
        mid += p.fine([(720 + (x - 720) * 0.4, 1850), (x * 1.4 - 300, SH)], 2.4, 201 + k)
    for k in range(5):
        y = 1850 + (SH - 1850) * (k / 5) ** 1.6
        mid += p.fine([(-20, y), (SW + 20, y)], 2.2, 220 + k)
    fore = ""
    # the warm shaft: hard-edged diagonal across the cool room
    shaft = D([(220, 520), (400, 560), (1300, SH), (420, SH)])
    fore += p.fill(shaft, DAY["sun"], 300, 0.3, opacity=0.38)
    r = rng(310)
    for k in range(40):
        x = r.uniform(400, 1100)
        y = r.uniform(900, 2300)
        fore += p.dot(x, y, 1.8, CREAMS["light"], 0.7, 311 + k)
    return dict(sky=sky, back=back, mid=mid, fore=fore)


def set_bridge(t=0.0):
    p = Pen(1.0)
    sky = flat(0, 0, SW, SH, "#f0bfa4") + flat(0, 0, SW, 600, "#c9a6c8")
    sky += p.fill(ellipse_pts(1100, 900, 120, 120, 20), DAY["sun"], 2) + p.contour(ellipse_pts(1100, 900, 120, 120, 20), 3.4, 3)
    sky += cloud(p, 400, 500, 520, 4, c="#f6d6c6", shade="#d6a6b8")
    back = p.fill(rect(-20, 1100, SW + 20, SH + 20), DAY["sea"], 10)
    back += waves(p, 1120, 2300, 11, rows=14, color="#f6d6c6")
    back += p.shape([(980, 1104), (1060, 1040), (1200, 1030), (1300, 1104)], "#8a7d9c", 3.2, 12)
    mid = ""
    # bridge of stones receding to Lanka
    from .cast import extras as X
    r = rng(20)
    for k in range(26):
        tt = k / 25
        y = 2350 - 1240 * tt ** 0.7
        x = 380 + 620 * tt ** 0.9 + r.uniform(-20, 20)
        sc = 1.25 * (1 - tt) + 0.12
        mid += X.stone(Pen(sc, x - 120 * sc, y), 100 + k, 120, 60) + X.stone(Pen(sc, x + 130 * sc, y + 10 * sc), 200 + k, 110, 56)
    fore = ""
    for k in range(2):
        fx = 90 + k * 1180
        fore += p.shape(D([(fx - 8, 2400), (fx + 8, 2400), (fx + 8, 1300), (fx - 8, 1300)], 40), BARK["base"], 3.4, 300 + k)
        wv = 26 * math.sin(t * 4 + k)
        fl = D([(fx + 8, 1700), (fx + 240, 1700 + wv)], 30, closed=False) + [(fx + 190, 1760 + wv * 0.6)] + \
            D([(fx + 240, 1820 + wv), (fx + 8, 1820), (fx + 8, 1700)], 30, closed=False)[:-1]
        fore += p.shape(fl, SAFFRON, 3.8, 310 + k)
        fore += tx.dash_row(p.pt(fx + 20, 1712), p.pt(fx + 220, 1712 + wv), 10, 320 + k, w=2)
    return dict(sky=sky, back=back, mid=mid, fore=fore)


SETS = {
    "sky": set_sky, "hermitage": set_hermitage, "shore": set_shore, "lanka": set_lanka,
    "garden": set_garden, "hall": set_hall, "bridge": set_bridge,
}
