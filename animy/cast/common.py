"""Shared body-building helpers: arms, limbs, cloth folds, jewellery, crowns."""
import math
import numpy as np

from ..ink import INK, rng, ellipse_pts, blob, catmull_rom, fill, contour, stroke
from .. import texture as tx
from ..palette import GOLD, CREAM, SAFFRON

HAIR = "#2a1611"
HAIR_HI = "#4a2a22"


def limb_outline(centre, widths, cap_start=True):
    """Centre polyline + widths -> closed outline (list of pts)."""
    C = catmull_rom(centre, False, 4.0)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    t = s / s[-1]
    tk = np.linspace(0, 1, len(widths))
    W = np.interp(t, tk, widths)[:, None] / 2
    T = np.gradient(C, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    L = C + N * W
    R = C - N * W
    step = max(1, len(C) // 14)
    left = [tuple(p) for p in L[::step]] + [tuple(L[-1])]
    right = [tuple(p) for p in R[::step]] + [tuple(R[-1])]
    out = left + list(reversed(right))
    if cap_start:
        a = C[0] - T[0] * widths[0] * 0.45
        out.append(tuple(a))
    return out, C, N, W


def arm_geom(L_up, L_fore, bend_deg):
    b = math.radians(bend_deg)
    elbow = (0.0, L_up)
    wrist = (L_fore * math.sin(b), L_up + L_fore * math.cos(b))
    return elbow, wrist, -b


def make_arm(L_up, L_fore, widths, skin, ink_w=4.2, seed=0, band=None, bangles=0, sleeve=None,
             muscle=0.0, fur=None, light=-1):
    """Returns draw(pen, bend) and attach_fn(bend) for the hand."""

    def draw(pen, var):
        bend = var if isinstance(var, (int, float)) else 0
        elbow, wrist, _ = arm_geom(L_up, L_fore, bend)
        mid_up = (0 + muscle * 0.15 * (1 if bend >= 0 else -1), L_up * 0.5)
        b = math.radians(bend)
        mid_fore = (elbow[0] + (wrist[0] - elbow[0]) * 0.45, elbow[1] + (wrist[1] - elbow[1]) * 0.45)
        centre = [(0, -widths[0] * 0.1), mid_up, elbow, mid_fore, wrist]
        w0, w1, w2, w3, w4 = widths
        ws = [w0, w1 * (1 + muscle * 0.012), w2, w3 * (1 + muscle * 0.006), w4]
        out_pts, C, N, W = limb_outline(centre, ws)
        o = [pen.fill(out_pts, skin["base"], seed, 0.4)]
        # shadow strip along one side, hard edge
        sh = [tuple(C[i] - light * N[i] * W[i][0] * 1.05) for i in range(0, len(C), max(1, len(C) // 12))]
        sh2 = [tuple(C[i] - light * N[i] * W[i][0] * 0.25) for i in range(0, len(C), max(1, len(C) // 12))]
        o.append(pen.fill(sh + list(reversed(sh2)), skin["dark"], seed + 1, 0.3))
        hl = [tuple(C[i] + light * N[i] * W[i][0] * 0.55) for i in range(len(C) // 8, len(C) // 2, max(1, len(C) // 16))]
        if len(hl) > 2:
            o.append(pen.stroke(hl, 6.0, seed + 2, color=skin["light"], wobble=0.2))
        if fur:
            o.append(tx.fur(pen.p(out_pts), fur[0], seed + 3,
                            field=lambda x, y: math.atan2(1, 0.15), ln=pen.l(9), w=pen.w(2.0), red=True, margin=pen.l(4)))
        o.append(pen.contour(out_pts, ink_w, seed + 4))
        # elbow crease
        o.append(pen.fine([(elbow[0] - w2 * 0.2, elbow[1] - 4), (elbow[0] + w2 * 0.05, elbow[1] + 3)], 2.2, seed + 5))
        if muscle > 0:
            o.append(pen.fine([(-w1 * 0.1, L_up * 0.32), (w1 * 0.18, L_up * 0.55), (-w1 * 0.05, L_up * 0.78)], 2.2, seed + 6))
        if band:
            y = L_up * 0.28
            hw = w1 * 0.56
            bp = [(-hw, y - 8), (hw, y - 8), (hw * 1.04, y + 8), (-hw * 1.04, y + 8)]
            o.append(pen.shape(bp, GOLD["base"], 3.2, seed + 7))
            o.append(tx.medallion(*pen.pt(0, y), pen.l(6.5), seed + 8, GOLD["light"], pen.w(2)))
            o.append(pen.fill([(hw * 0.4, y - 7), (hw, y - 7), (hw, y + 7), (hw * 0.55, y + 7)], GOLD["dark"], seed + 9, 0.2))
        if bangles:
            ang = math.atan2(wrist[0] - elbow[0], wrist[1] - elbow[1])
            for k in range(bangles):
                t = 0.86 - k * 0.05
                p = (elbow[0] + (wrist[0] - elbow[0]) * t, elbow[1] + (wrist[1] - elbow[1]) * t)
                e = ellipse_pts(p[0], p[1], w4 * 0.62, 4.2, 12, rot=-ang)
                o.append(pen.shape(e, GOLD["base"], 2.4, seed + 20 + k))
        if sleeve:
            o.append(sleeve(pen, bend, elbow, wrist))
        return "".join(o)

    def attach(var):
        bend = var if isinstance(var, (int, float)) else 0
        _, wrist, a = arm_geom(L_up, L_fore, bend)
        return (wrist[0], wrist[1], a)

    return draw, attach


def necklace(pen, cx, cy, rx, ry, seed, beads=14, pendant=True, color=None):
    color = color or GOLD
    o = []
    pts = ellipse_pts(cx, cy, rx, ry, 24, a0=0.15, a1=math.pi - 0.15)
    o.append(pen.stroke(pts, 4.2, seed, color=INK))
    o.append(pen.stroke(pts, 2.4, seed + 1, color=color["base"], wobble=0.1))
    for i in range(beads):
        th = 0.25 + (math.pi - 0.5) * i / (beads - 1)
        x, y = cx + rx * math.cos(th), cy + ry * math.sin(th)
        o.append(pen.shape(ellipse_pts(x, y, 3.4, 3.4, 7), color["base"], 1.8, seed + 2 + i, jitter=0.1))
    if pendant:
        x, y = cx, cy + ry + 6
        o.append(pen.shape([(x, y - 6), (x + 8, y + 4), (x, y + 14), (x - 8, y + 4)], color["base"], 2.6, seed + 40))
        o.append(pen.dot(x, y + 4, 2.6, "#a8282b", 1, seed + 41))
    return "".join(o)


def hoop(pen, x, y, r, seed, color=None):
    color = color or GOLD
    pts = ellipse_pts(x, y + r, r * 0.8, r, 14)
    return (pen.stroke(pts + [pts[0], pts[1]], 5.0, seed, color=INK) +
            pen.stroke(pts + [pts[0], pts[1]], 2.6, seed + 1, color=color["base"], wobble=0.1))


def fold_lines(pen, lines, seed, w=2.2):
    return "".join(pen.fine(l, w, seed + i) for i, l in enumerate(lines))


def crown(pen, cx, base_y, hw, h, seed, tiers=3, gem="#a8282b", tall=True):
    """Tall gold mukut with medallions, scroll work and a gem sparkle."""
    o = []
    G = GOLD
    # band
    band = [(cx - hw, base_y), (cx + hw, base_y), (cx + hw * 0.96, base_y - h * 0.18), (cx - hw * 0.96, base_y - h * 0.18)]
    # spire
    spire = [(cx - hw * 0.92, base_y - h * 0.16), (cx - hw * 0.7, base_y - h * 0.55), (cx - hw * 0.35, base_y - h * 0.8),
             (cx, base_y - h), (cx + hw * 0.35, base_y - h * 0.8), (cx + hw * 0.7, base_y - h * 0.55),
             (cx + hw * 0.92, base_y - h * 0.16)]
    o.append(pen.shape(spire, G["base"], 4.2, seed))
    o.append(pen.fill([(cx + hw * 0.15, base_y - h * 0.9), (cx + hw * 0.35, base_y - h * 0.8), (cx + hw * 0.7, base_y - h * 0.55),
                       (cx + hw * 0.92, base_y - h * 0.16), (cx + hw * 0.45, base_y - h * 0.16)], G["dark"], seed + 1, 0.3))
    for t in range(1, tiers):
        y = base_y - h * (0.16 + 0.22 * t)
        w = hw * (0.93 - 0.2 * t)
        o.append(pen.stroke([(cx - w, y + 4), (cx, y - 3), (cx + w, y + 4)], 3.0, seed + 10 + t))
        for k in range(-1, 2):
            o.append(tx.scroll(*pen.pt(cx + k * w * 0.55, y + h * 0.1), pen.l(h * 0.055), seed + 20 + t * 5 + k,
                               w=pen.w(2.0), flip=1 if k >= 0 else -1))
    o.append(pen.shape(band, G["base"], 4.0, seed + 2))
    for k in range(5):
        x = cx - hw * 0.75 + k * hw * 0.375
        o.append(tx.medallion(*pen.pt(x, base_y - h * 0.09), pen.l(h * 0.06), seed + 30 + k, G["light"], pen.w(2.0), 6))
    gp = (cx, base_y - h * 0.5)
    o.append(pen.shape(ellipse_pts(gp[0], gp[1], h * 0.07, h * 0.09, 10), gem, 3.0, seed + 40))
    o.append(tx.sparkle(*pen.pt(gp[0] - h * 0.02, gp[1] - h * 0.03), pen.l(h * 0.06), seed + 41))
    # finial
    o.append(pen.shape(ellipse_pts(cx, base_y - h - 6, 7, 9, 8), G["light"], 3.0, seed + 42))
    return "".join(o)


def braid(pen, pts, w, seed, color=HAIR):
    """A plait: outline + chevron segments."""
    out_pts, C, N, W = limb_outline(pts, [w, w * 0.95, w * 0.8, w * 0.55, w * 0.3], cap_start=False)
    o = [pen.shape(out_pts, color, 4.0, seed)]
    n = 12
    for i in range(1, n):
        k = int(len(C) * i / n)
        p, nn, ww = C[k], N[k], W[k][0]
        d = C[min(k + 3, len(C) - 1)] - C[k]
        d /= max(np.linalg.norm(d), 1e-6)
        o.append(pen.stroke([tuple(p + nn * ww * 0.9), tuple(p + d * ww * 0.6), tuple(p - nn * ww * 0.9)], 2.4, seed + i, color=HAIR_HI))
    return "".join(o)
