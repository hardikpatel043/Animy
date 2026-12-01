"""Hands: padded finger chains with knuckle bumps, crease ticks and short dark nails.

Local frame: wrist at (0,0), the hand hangs toward +y.  `side` = -1 for a left
hand (thumb on +x when palm faces viewer) and +1 for a right hand.
"""
import math
import numpy as np

from .ink import INK, rng, catmull_rom, ellipse_pts, blob
from .palette import GOLD

NAIL = "#3e1712"

POSES = {
    #          finger curls (per joint) for index, middle, ring, little ; thumb
    "open":    ([(0.05, 0.08, 0.06), (0.0, 0.06, 0.05), (0.03, 0.08, 0.06), (0.08, 0.1, 0.08)], (0.25, 0.15), 0.16),
    "spread":  ([(-0.05, 0.03, 0.02), (0.0, 0.03, 0.02), (0.05, 0.03, 0.02), (0.1, 0.05, 0.03)], (0.5, 0.1), 0.34),
    "relaxed": ([(0.25, 0.4, 0.3), (0.3, 0.45, 0.3), (0.35, 0.5, 0.35), (0.4, 0.55, 0.4)], (0.2, 0.25), 0.1),
    "claw":    ([(0.15, 0.35, 0.3), (0.12, 0.35, 0.3), (0.15, 0.35, 0.3), (0.2, 0.4, 0.3)], (0.45, 0.3), 0.3),
}


def _chain(base, ang, lens, curls, widths):
    pts = [np.array(base, float)]
    a = ang
    for L, c in zip(lens, curls):
        a += c
        pts.append(pts[-1] + L * np.array([math.cos(a), math.sin(a)]))
    return pts, a


def _finger_outline(joints, widths, tip_ang):
    """joints: 4 points base..tip ; widths at base, k1, k2, tip-ish."""
    J = np.array(joints)
    # densify with pads between joints and bulges at joints
    centre = []
    wid = []
    for i in range(len(J) - 1):
        for t in (0.0, 0.5):
            p = J[i] * (1 - t) + J[i + 1] * t
            centre.append(p)
            w = widths[i] * (1 - t) + widths[i + 1] * t
            wid.append(w * (1.06 if t == 0.0 and i > 0 else 0.97))
    centre.append(J[-1])
    wid.append(widths[-1] * 0.9)
    C = np.array(centre)
    T = np.gradient(C, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    W = np.array(wid)[:, None] / 2
    left = C + N * W
    right = C - N * W
    tip = J[-1] + np.array([math.cos(tip_ang), math.sin(tip_ang)]) * widths[-1] * 0.5
    return [tuple(p) for p in left] + [tuple(tip)] + [tuple(p) for p in right[::-1]], C, N, W


def hand(pen, pose="open", lit=True, skin=None, side=1, seed=0, ring=False, scale=1.0, nails=True,
         ink_w=3.6, back=False):
    """Returns svg for a hand.  back=True shows the back of the hand (knuckles, nails)."""
    r = rng(seed)
    fc, thumb_c, spread = POSES[pose]
    tone = skin["base"] if lit else skin["dark"]
    hi = skin["light"] if lit else skin["base"]
    s = scale
    out = []
    palm_w, palm_h = 39 * s, 36 * s
    # palm
    palm = [(-palm_w * 0.42, 0), (palm_w * 0.42, 0), (palm_w * 0.55, palm_h * 0.55), (palm_w * 0.5, palm_h),
            (0, palm_h * 1.06), (-palm_w * 0.5, palm_h), (-palm_w * 0.55, palm_h * 0.55)]
    fsh = 0.72 if pose == "relaxed" else 1.0
    lens = [(12 * fsh, 8 * fsh, 7), (13.5 * fsh, 8.5 * fsh, 7.5), (12.5 * fsh, 8 * fsh, 7), (9.5 * fsh, 6.5 * fsh, 6)]
    wids = [(11.2, 10.6, 9.8, 8.8), (11.6, 11.0, 10.2, 9.2), (11.0, 10.4, 9.6, 8.6), (9.8, 9.2, 8.6, 7.8)]
    xs = [-0.36, -0.12, 0.12, 0.35]
    fingers = []
    for i in range(4):
        fx = xs[i] * palm_w * (-side)
        base = (fx, palm_h * (0.98 if i in (1, 2) else 0.92))
        ang = math.pi / 2 + (-side) * spread * (xs[i] / 0.36) * 0.9
        curls = [c * (-side) * -1 for c in fc[i]]  # curl toward palm (toward -x for right hand)
        curls = [c * side for c in fc[i]]
        joints, a = _chain(base, ang, [l * s for l in lens[i]], curls, None)
        fingers.append((joints, a, [w * s for w in wids[i]]))
    # thumb
    tb = (side * palm_w * 0.48, palm_h * 0.3)
    ta = math.pi / 2 - side * (0.9 - thumb_c[0])
    tj, tang = _chain(tb, ta, [13 * s, 10 * s, 9 * s], [side * thumb_c[1] * 0.5, side * thumb_c[1], side * thumb_c[1] * 0.6], None)
    tw = [11.5 * s, 10.2 * s, 9.2 * s, 8.2 * s]

    curled = pose in ("grip", "point")

    def draw_finger(joints, a, w, k):
        poly, C, N, W = _finger_outline(joints, w, a)
        o = pen.shape(poly, tone, ink_w, seed + 10 + k, jitter=0.3)
        # lit edge highlight strip on the lit side
        hl = [tuple(C[j] + N[j] * W[j] * 0.15) for j in range(1, len(C) - 1)]
        if len(hl) > 2:
            o += pen.stroke(hl, 3.2 * s, seed + 20 + k, color=hi, wobble=0.1)
        # crease ticks at the two knuckle joints
        for j in (1, 2):
            p = np.array(joints[j])
            d = np.array(joints[j + 1]) - np.array(joints[j - 1])
            d /= max(np.linalg.norm(d), 1e-6)
            n = np.array([-d[1], d[0]])
            ww = w[j] * 0.32
            o += pen.fine([tuple(p - n * ww), tuple(p + d * 1.2 + n * 0), tuple(p + n * ww)], 1.7, seed + 30 + k * 3 + j)
        # nail: short and dark, ends at the fingertip
        if nails:
            tip = np.array(joints[-1])
            d = np.array(joints[-1]) - np.array(joints[-2])
            d /= max(np.linalg.norm(d), 1e-6)
            n = np.array([-d[1], d[0]])
            nw = w[-1] * 0.3
            base = tip - d * w[-1] * 0.62
            npts = [tuple(base + n * nw), tuple(tip + n * nw * 0.9 + d * 1.2), tuple(tip + d * 2.8),
                    tuple(tip - n * nw * 0.9 + d * 1.2), tuple(base - n * nw)]
            o += pen.fill(npts, NAIL, seed + 40 + k, 0.1)
        return o

    # back fingers first when curled (they sit behind palm edge)
    order = [3, 2, 1, 0] if side > 0 else [0, 1, 2, 3]
    out.append(pen.shape(palm, tone, ink_w, seed, jitter=0.4))
    out.append(pen.fill(blob(-side * palm_w * 0.1, palm_h * 0.45, palm_w * 0.25, palm_h * 0.2, seed + 1, 0.15, 9), hi, seed + 1))
    if not back:
        # palm creases
        out.append(pen.fine([(-palm_w * 0.4, palm_h * 0.62), (0, palm_h * 0.55), (palm_w * 0.38, palm_h * 0.68)], 1.8, seed + 2))
        out.append(pen.fine([(side * palm_w * 0.35, palm_h * 0.2), (side * palm_w * 0.05, palm_h * 0.5), (-side * palm_w * 0.1, palm_h * 0.85)], 1.8, seed + 3))
    for k in order:
        joints, a, w = fingers[k]
        out.append(draw_finger(joints, a, w, k))
        if ring and k == 2:
            p0 = np.array(joints[0]) * 0.45 + np.array(joints[1]) * 0.55
            out.append(pen.shape(ellipse_pts(p0[0], p0[1], w[1] * 0.62, 3.0 * s, 10,
                                             rot=math.atan2(joints[1][1] - joints[0][1], joints[1][0] - joints[0][0]) + math.pi / 2),
                                 GOLD["base"], 2.2, seed + 77))
    if back:
        for k in range(4):
            jx, jy = fingers[k][0][0]
            out.append(pen.stroke([(jx - 4 * s, jy - 2 * s), (jx, jy - 4.5 * s), (jx + 4 * s, jy - 2 * s)], 2.4, seed + 50 + k))
    out.append(draw_finger(tj, tang, tw, 9))
    # wrist crease
    out.append(pen.fine([(-palm_w * 0.3, 3 * s), (0, 5 * s), (palm_w * 0.3, 3 * s)], 1.7, seed + 60))
    return "".join(out)


def fist(pen, lit=True, skin=None, side=1, seed=0, ring=False, scale=1.0, ink_w=3.6, raised=False,
         point=False, grip=False):
    """A clenched fist seen from the knuckle side.  point=True extends the
    index finger; grip=True leaves a channel for a held shaft."""
    s = scale
    tone = skin["base"] if lit else skin["dark"]
    hi = skin["light"] if lit else skin["base"]
    out = []
    if grip:
        pass
    body = [(-18 * s, 0), (18 * s, 0), (24 * s, 18 * s), (25 * s, 38 * s), (12 * s, 46 * s), (-14 * s, 46 * s),
            (-25 * s, 36 * s), (-23 * s, 14 * s)]
    out.append(pen.shape(body, tone, ink_w, seed))
    out.append(pen.fill(blob(-6 * side * s, 16 * s, 12 * s, 8 * s, seed + 1, 0.2, 9), hi, seed + 1))
    # four finger rolls across the front
    for i in range(4):
        x = (-17 + i * 11.5) * s * (-side)
        if point and i == 0:
            joints = [(x, 32 * s), (x - side * 1 * s, 52 * s), (x - side * 1.5 * s, 66 * s), (x - side * 1.5 * s, 77 * s)]
            fo = _finger_outline(joints, [11.0 * s, 10.4 * s, 9.6 * s, 8.8 * s], math.pi / 2)[0]
            out.append(pen.shape(fo, tone, ink_w * 0.9, seed + 70))
            for j in (1, 2):
                jx, jy = joints[j]
                out.append(pen.fine([(jx - 3.5 * s, jy), (jx, jy + 1.2 * s), (jx + 3.5 * s, jy)], 1.6, seed + 71 + j))
            tx_, ty_ = joints[-1]
            out.append(pen.fill([(tx_ - 2.6 * s, ty_ - 4 * s), (tx_ + 2.6 * s, ty_ - 4 * s), (tx_ + 2 * s, ty_ + 3.5 * s),
                                 (tx_ - 2 * s, ty_ + 3.5 * s)], NAIL, seed + 74, 0.1))
            continue
        roll = [(x - 5.8 * s, 30 * s), (x + 5.8 * s, 30 * s), (x + 6.2 * s, 41 * s), (x + 3 * s, 47.5 * s),
                (x - 3 * s, 47.5 * s), (x - 6.2 * s, 41 * s)]
        out.append(pen.shape(roll, tone, ink_w * 0.85, seed + 10 + i, jitter=0.2))
        out.append(pen.fine([(x - 4 * s, 38 * s), (x, 39.5 * s), (x + 4 * s, 38 * s)], 1.6, seed + 20 + i))
        out.append(pen.stroke([(x - 4.5 * s, 29 * s), (x, 26 * s), (x + 4.5 * s, 29 * s)], 2.4, seed + 25 + i))
        out.append(pen.fill([(x - 2.2 * s, 43.5 * s), (x + 2.2 * s, 43.5 * s), (x + 1.8 * s, 47 * s), (x - 1.8 * s, 47 * s)], NAIL, seed + 30 + i, 0.1))
        if ring and i == 2:
            out.append(pen.shape([(x - 6.5 * s, 32 * s), (x + 6.5 * s, 32 * s), (x + 6.5 * s, 35 * s), (x - 6.5 * s, 35 * s)],
                                 GOLD["base"], 2.0, seed + 40))
    # thumb across
    th = [(side * 22 * s, 14 * s), (side * 26 * s, 26 * s), (side * 6 * s, 31 * s), (-side * 6 * s, 30 * s),
          (-side * 4 * s, 25 * s), (side * 12 * s, 21 * s)]
    out.append(pen.shape(th, tone, ink_w * 0.9, seed + 50))
    out.append(pen.fill([(-side * 5 * s, 26 * s), (-side * 1 * s, 25.5 * s), (-side * 1.5 * s, 29.5 * s), (-side * 5 * s, 29.5 * s)], NAIL, seed + 51, 0.1))
    out.append(pen.fine([(side * 10 * s, 23 * s), (side * 11 * s, 28 * s)], 1.6, seed + 52))
    return "".join(out)
