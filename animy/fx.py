"""Effect and prop sprites (draw(pen) -> svg, local box).  Animated ones take a
quantised phase so they cache."""
import math

from .ink import INK, Pen, ellipse_pts, blob, rng, fill, contour, stroke
from . import texture as tx
from .palette import CREAMS, GOLD, SAFFRON, MADDER, COBALT, BLUE, NIGHT, DAY, RED, STONE, SKIN
from .cast import extras as X
from .compositor import Sprite


def Q(v, n=8):
    return round(v * n) / n


def puff(seed, k, size=120, color=None):
    """Smoke/dust puff expanding with phase k 0..1."""
    k = Q(k, 6)
    c = color or CREAMS["light"]

    def d(pen):
        r = rng(seed)
        o = ""
        n = 6
        for i in range(n):
            a = 2 * math.pi * i / n + r.uniform(-0.3, 0.3)
            rr = size * (0.25 + 0.55 * k)
            x, y = math.cos(a) * rr * 0.8, math.sin(a) * rr * 0.6 - size * 0.4 * k
            rad = size * (0.35 + 0.25 * k) * r.uniform(0.7, 1.1) * (1 - 0.5 * k)
            b = blob(x, y, rad, rad * 0.85, seed + i, 0.12, 10)
            o += pen.shape(b, c, 3.4, seed + i)
            o += pen.fine([(x - rad * 0.4, y + rad * 0.2), (x, y + rad * 0.45), (x + rad * 0.4, y + rad * 0.2)], 2, seed + 10 + i)
        return o
    return d, (-size * 1.6, -size * 1.9, size * 1.6, size * 1.2), f"puff{seed}|{k}|{size}|{c}"


def feathers(seed, k, n=7, spread=300):
    k = Q(k, 8)

    def d(pen):
        r = rng(seed)
        o = ""
        for i in range(n):
            a = r.uniform(0, 2 * math.pi)
            dist = spread * (0.2 + 0.8 * k) * r.uniform(0.5, 1.0)
            x, y = math.cos(a) * dist, math.sin(a) * dist * 0.7 + 200 * k * k
            rot = a + k * r.uniform(-4, 4)
            L = r.uniform(50, 80)
            c, s_ = math.cos(rot), math.sin(rot)
            pts = [(x - c * L / 2, y - s_ * L / 2), (x + (-s_) * 9, y + c * 9), (x + c * L / 2, y + s_ * L / 2), (x - (-s_) * 7, y - c * 7)]
            o += pen.shape(pts, "#3b2a3e", 3.0, seed + i)
            o += pen.stroke([(x - c * L / 2, y - s_ * L / 2), (x + c * L / 2, y + s_ * L / 2)], 1.8, seed + 20 + i, color="#6a5878")
        return o
    return d, (-spread - 60, -spread - 60, spread + 60, spread + 300), f"feath{seed}|{k}"


def splash(seed, k, size=120):
    k = Q(k, 6)

    def d(pen):
        o = ""
        r = rng(seed)
        for i in range(7):
            a = -math.pi / 2 + (i - 3) * 0.32
            h = size * (0.4 + 1.2 * math.sin(math.pi * k)) * r.uniform(0.6, 1.0)
            x0 = (i - 3) * size * 0.12
            pts = [(x0 - 10, 0), (x0 + math.cos(a) * h * 0.5, -h * 0.6), (x0 + math.cos(a) * h, -h), (x0 + 10, 0)]
            o += pen.shape(pts, DAY["sea_light"], 3.0, seed + i)
            o += pen.dot(x0 + math.cos(a) * h * 1.15, -h * 1.15, 6, CREAMS["light"], 1, seed + 20 + i)
        e = ellipse_pts(0, 4, size * (0.6 + k), size * 0.18 * (0.6 + k), 16)
        o += pen.stroke(e + [e[0]], 3.4, seed + 40, color=CREAMS["light"])
        return o
    return d, (-size * 2, -size * 2.2, size * 2, size * 0.6), f"splash{seed}|{k}|{size}"


def flame(seed, phase, size=80):
    ph = Q(phase % 1.0, 8)

    def d(pen):
        return X.flame(pen, 0, 0, size, seed, ph * 2 * math.pi / 9 * 9)
    return d, (-size, -size * 2.2, size, size * 0.2), f"flame{seed}|{ph}|{size}"


def smoke(seed, phase, size=160):
    ph = Q(phase % 1.0, 6)

    def d(pen):
        o = ""
        for i in range(4):
            t = (ph + i / 4) % 1.0
            y = -t * size * 3
            rad = size * (0.3 + 0.5 * t)
            b = blob(math.sin(t * 6 + i) * 30, y, rad, rad * 0.8, seed + i, 0.12, 10)
            o += pen.fill(b, "#4a3f6a", seed + i, opacity=0.75 * (1 - t))
            o += pen.contour(b, 2.6, seed + 10 + i, opacity=0.6 * (1 - t))
        return o
    return d, (-size * 1.4, -size * 4, size * 1.4, size), f"smoke{seed}|{ph}|{size}"


def birds(seed, phase, n=4):
    ph = Q(phase % 1.0, 4)

    def d(pen):
        r = rng(seed)
        o = ""
        for i in range(n):
            x, y = r.uniform(-120, 120), r.uniform(-60, 60)
            f = math.sin((ph + i * 0.3) * 2 * math.pi)
            o += pen.stroke([(x - 18, y - 6 * f), (x - 6, y - 2), (x, y + 3), (x + 6, y - 2), (x + 18, y - 6 * f)], 3.2, seed + i)
        return o
    return d, (-160, -100, 160, 100), f"birds{seed}|{ph}"


def speedlines(seed, ang=0.0, n=10, L=500):
    def d(pen):
        r = rng(seed)
        o = ""
        c, s_ = math.cos(ang), math.sin(ang)
        for i in range(n):
            off = r.uniform(-300, 300)
            st = r.uniform(-L, L * 0.3)
            ln = r.uniform(L * 0.3, L)
            x0, y0 = c * st - s_ * off, s_ * st + c * off
            o += pen.stroke([(x0, y0), (x0 + c * ln, y0 + s_ * ln)], 3.0, seed + i, color=CREAMS["light"], taper=40, taper_end=80)
        return o
    return d, (-L * 1.5, -L * 1.5, L * 1.5, L * 1.5), f"speed{seed}|{ang:.2f}|{n}"


def sword(seed=0):
    def d(pen):
        o = ""
        blade = [(0, -10), (12, -10), (40, -180), (60, -330), (30, -360), (20, -200)]
        o += pen.shape(blade, CREAMS["light"], 4.0, seed)
        o += pen.fill([(6, -12), (12, -10), (40, -180), (60, -330), (44, -330), (24, -190)], "#b9b3cf", seed + 1, 0.2)
        o += tx.sparkle(*pen.pt(48, -300), pen.l(18), seed + 2)
        o += pen.shape([(-40, -6), (52, -6), (48, 10), (-36, 10)], GOLD["base"], 3.6, seed + 3)
        o += pen.shape([(-8, 10), (20, 10), (18, 90), (-6, 90)], MADDER, 3.4, seed + 4)
        o += tx.dash_row(pen.pt(6, 20), pen.pt(6, 84), 6, seed + 5, w=pen.w(2.2), red=False)
        o += pen.shape(ellipse_pts(6, 100, 14, 12, 10), GOLD["base"], 3.0, seed + 6)
        return o
    return d, (-60, -380, 80, 130), f"sword{seed}"


def amrita(k):
    """The hidden nectar: a small gold pot glowing in the navel."""
    k = Q(k, 8)

    def d(pen):
        o = ""
        for i in range(12):
            a = 2 * math.pi * i / 12 + k * 0.6
            r0, r1 = 60, 60 + 80 * (0.5 + 0.5 * math.sin(k * 6 + i))
            o += pen.stroke([(math.cos(a) * r0, math.sin(a) * r0), (math.cos(a) * r1, math.sin(a) * r1)], 6, 100 + i,
                            color="#fff0b0", taper=10, taper_end=30)
        o += pen.fill(ellipse_pts(0, 0, 70, 70, 18), "#fff0b0", 1, opacity=0.55)
        pot = [(-28, -10), (-34, 16), (-20, 36), (20, 36), (34, 16), (28, -10), (14, -20), (16, -34), (-16, -34), (-14, -20)]
        o += pen.shape(pot, GOLD["light"], 3.6, 2)
        o += tx.medallion(*pen.pt(0, 12), pen.l(12), 3, GOLD["base"], pen.w(2), 6)
        o += tx.sparkle(*pen.pt(-14, -6), pen.l(14), 4)
        return o
    return d, (-180, -180, 180, 180), f"amrita{k}"


def ripple(seed, k):
    k = Q(k, 6)

    def d(pen):
        o = ""
        for i in range(3):
            t = (k + i / 3) % 1
            e = ellipse_pts(0, 0, 40 + 160 * t, 10 + 40 * t, 18)
            o += pen.stroke(e + [e[0]], 3 * (1 - t) + 0.6, seed + i, color=CREAMS["light"])
        return o
    return d, (-220, -60, 220, 60), f"ripple{seed}|{k}"


def spr(df, x, y, scale=1.0, rot=0.0, z=0.0, depth=1.0, flip=False, alpha=1.0, screen=False):
    d, box, key = df
    return Sprite(key, d, box, x, y, scale, rot, z, depth, flip, 1.0, alpha, screen)


def drawing(key, fn, box, x, y, **kw):
    return Sprite(key, fn, box, x, y, **kw)
