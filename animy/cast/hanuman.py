"""HANUMAN - broad, barrel-chested monkey hero; swollen heroic jaw, saffron fur, gold mace, long tail."""
import math

from ..ink import INK, Pen, ellipse_pts, blob, rng, fmt, jitter_closed
from .. import texture as tx
from ..face import Head, expr, uid
from ..hands import hand, fist
from ..rig import Part, Character
from ..palette import SKIN, GOLD, RED, CREAM, SAFFRON, MADDER
from .common import make_arm, limb_outline, fold_lines, crown, hoop, necklace

SK = SKIN
FUR = {"base": "#e39a2c", "dark": "#b0651f", "light": "#f6c45a"}   # saffron pushed toward bark


def _radial(cx, cy):
    return lambda x, y: math.atan2(y - cy, x - cx)


def _hair_back(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 950
    ruff = blob(0, 6, W * 1.3, (s["chin"] - s["top"]) * 0.62, sd, 0.06, 22)
    bar = tx.barbed(pen.p(ruff), sd, amp=pen.l(7), every=pen.l(12))
    from ..ink import fill, contour
    o = fill(bar, FUR["base"], sd, 0.3)
    o += pen.fill([(W * 0.3, -200), (W * 1.6, -200), (W * 1.6, 200), (W * 0.6, 200)], FUR["dark"], sd + 1, 0.2) if False else ""
    o += tx.fur(bar, 70, sd + 2, field=_radial(*pen.pt(0, 6)), ln=pen.l(12), w=pen.w(2.4), red=True, margin=pen.l(3))
    o += contour(bar, pen.w(3.6), sd + 3)
    return o


def _face_fur(pen, head, e):
    """Fur cap over the brow, framing the bare face."""
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 960
    t = s["top"]
    cap = [(-W * 1.02, 30), (-W * 1.04, -60), (-W * 0.7, t + 6), (0, t - 6), (W * 0.7, t + 6), (W * 1.04, -60), (W * 1.02, 30),
           (W * 0.86, 20), (W * 0.82, -30), (W * 0.5, -46), (W * 0.2, -40), (0, -52), (-W * 0.2, -40), (-W * 0.5, -46),
           (-W * 0.82, -30), (-W * 0.86, 20)]
    from ..ink import fill, contour
    bar = tx.barbed(pen.p(cap), sd, amp=pen.l(4), every=pen.l(9))
    o = fill(bar, FUR["base"], sd, 0.3)
    o += tx.fur(bar, 50, sd + 1, field=_radial(*pen.pt(0, 40)), ln=pen.l(10), w=pen.w(2.2), red=True, margin=pen.l(2))
    o += contour(bar, pen.w(3.8), sd + 2)
    o += crown(pen, 0, t + 36, W * 0.62, 96, sd + 10, tiers=2)
    return o


def _earring(pen, head, e):
    s = head.spec
    y = s["eye_y"] + s["ear_y"] + 34
    return hoop(pen, -s["W"] * 1.08, y, 12, s["seed"] + 990) + hoop(pen, s["W"] * 1.08, y, 12, s["seed"] + 992)


HEAD = Head(W=104, top=-124, chin=124, chin_w=50, jaw_w=96, cheek_y=26, jowl=6, lump=0.05, double_chin=0,
            eye_y=-14, eye_dx=27, eye_rx=12, eye_ry=8.6, bags=1, nose_y=22, nose_w=10, nose_bulb=0.7, nose_len=0.45,
            mouth_y=72, mouth_hw=32, lip=1.2, brow_y=-34, brow_style="solid", brow_w=11, brow_color=FUR["dark"],
            age=0.25, folds=0.0, pores=6, muzzle=62, skin=SK, hair_back=_hair_back, headgear=_face_fur,
            earring=_earring, seed=81, lash_w=5.4, ink_w=4.2, ears=True, ear_y=6)


def draw_head(pen, var):
    p = Pen(pen.s * 1.18, pen.ox, pen.oy - 130 * pen.s)
    p.ws = pen.ws
    return HEAD.draw(p, expr(var or "joy"))


TORSO = [(-66, -380), (-150, -356), (-168, -290), (-150, -190), (-100, -110), (-84, -40), (84, -40), (100, -110),
         (150, -190), (168, -290), (150, -356), (66, -380)]


def draw_body(pen, var):
    sd = 6000
    o = []
    # legs (fur) and monkey feet
    leap = var == "leap"
    for side in (-1, 1):
        if leap:
            cl = [(side * 50, 60), (side * 60 + 90 * (side > 0), 160 - 60 * (side < 0)), (side * 40 + 200 * (side > 0) - 40, 230 - 140 * (side < 0))]
            lo, C, N, W = limb_outline(cl, [84, 76, 60, 44, 44])
            o.append(pen.shape(lo, FUR["base"] if side < 0 else FUR["dark"], 4.2, sd + side))
            fx_, fy_ = cl[-1]
            o.append(pen.shape(blob(fx_ + 10, fy_ + 20, 40, 20, sd + 7 + side, 0.1, 9), SK["base"], 4.0, sd + 7 + side))
            continue
        lo, C, N, W = limb_outline([(side * 50, 60), (side * 66, 190), (side * 54, 320)], [84, 76, 60, 44, 44])
        o.append(pen.fill(lo, FUR["base"], sd + side))
        if side == 1:
            o.append(pen.fill([(side * 40, 80), (side * 110, 80), (side * 86, 330), (side * 58, 330)], FUR["dark"], sd + 2, 0.3))
        o.append(tx.fur(pen.p(lo), 40, sd + 3 + side, field=lambda x, y: 1.4, ln=pen.l(10), w=pen.w(2), red=True))
        o.append(pen.contour(lo, 4.2, sd + 5 + side))
        foot = [(side * 26, 312), (side * 80, 308), (side * 112, 324), (side * 118, 344), (side * 26, 346)]
        o.append(pen.shape(foot, SK["base"] if side < 0 else SK["dark"], 4.0, sd + 7 + side))
        for k in range(4):
            o.append(pen.fine([(side * (78 + k * 9), 332), (side * (80 + k * 9), 346)], 1.8, sd + 9 + k + side * 4))
    # torso fur
    o.append(pen.fill(TORSO, FUR["base"], sd + 20))
    cid = uid("ht")
    P = pen.p(TORSO)
    chest = blob(-6, -250, 104, 92, sd + 21, 0.05, 14)
    inner = [pen.fill(chest, FUR["light"], sd + 21),
             pen.fill([(40, -420), (220, -420), (220, -20), (70, -20), (30, -200)], FUR["dark"], sd + 22, 0.3),
             tx.fur(P, 90, sd + 23, field=lambda x, y: 1.5 + 0.004 * (x - pen.ox), ln=pen.l(11), w=pen.w(2.1), red=True)]
    o.append(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath><g clip-path="url(#{cid})">{"".join(inner)}</g>')
    o.append(pen.contour(TORSO, 4.4, sd + 24))
    o.append(pen.stroke([(-130, -290), (-70, -250), (-8, -270)], 3.4, sd + 25, taper_end=8))
    o.append(pen.stroke([(8, -270), (70, -250), (130, -290)], 3.4, sd + 26, taper_end=8))
    for k in range(3):
        y = -200 + k * 36
        o.append(pen.fine([(-36, y), (-4, y + 5)], 2.2, sd + 27 + k))
        o.append(pen.fine([(36, y), (4, y + 5)], 2.2, sd + 30 + k))
    # madder langot with gold belt
    dh = [(-92, -54), (92, -54), (104, 40), (90, 110), (30, 96), (0, 70), (-30, 96), (-90, 110), (-104, 40)]
    o.append(pen.shape(dh, RED["base"], 4.2, sd + 40))
    o.append(pen.fill([(20, -54), (92, -54), (104, 40), (90, 110), (30, 96)], RED["dark"], sd + 41, 0.3))
    o.append(fold_lines(pen, [[(-60, -20), (-64, 60)], [(50, -10), (60, 70)]], sd + 42))
    belt = [(-96, -64), (96, -64), (96, -38), (-96, -38)]
    o.append(pen.shape(belt, GOLD["base"], 4.0, sd + 43))
    for k in range(5):
        o.append(tx.medallion(*pen.pt(-64 + k * 32, -51), pen.l(9), sd + 44 + k, GOLD["light"], pen.w(1.8), 6))
    o.append(necklace(pen, 0, -380, 64, 50, sd + 60, beads=15))
    return "".join(o)


def draw_neck(pen, var):
    pts = [(-62, 16), (-58, -60), (58, -60), (62, 16)]
    o = pen.fill(pts, FUR["base"], 6100)
    o += pen.fill([(10, -60), (58, -60), (62, 16), (20, 16)], FUR["dark"], 6101, 0.2)
    return o


def draw_tail(pen, var):
    sway = var if isinstance(var, (int, float)) else 0
    pts = [(0, 0), (90, 30), (150, -40), (130 + sway * 0.4, -190), (180 + sway, -300), (240 + sway, -320)]
    lo, C, N, W = limb_outline(pts, [30, 26, 24, 22, 20, 16, 14], cap_start=False)
    o = pen.fill(lo, FUR["base"], 6200)
    o += tx.fur(pen.p(lo), 40, 6201, field=lambda x, y: 0.8, ln=pen.l(9), w=pen.w(2), red=True, margin=pen.l(2))
    o += pen.contour(lo, 4.0, 6202)
    tip = blob(240 + sway, -324, 26, 22, 6203, 0.15, 12)
    bar = tx.barbed(pen.p(tip), 6204, amp=pen.l(5), every=pen.l(7))
    from ..ink import fill, contour
    o += fill(bar, FUR["dark"], 6205, 0.3) + contour(bar, pen.w(3.4), 6206)
    return o


def draw_mace(pen, var):
    o = ""
    shaft = [(-9, -60), (9, -60), (9, 250), (-9, 250)]
    o += pen.shape(shaft, GOLD["dark"], 4.0, 6300)
    o += tx.dash_row(pen.pt(0, -40), pen.pt(0, 230), 12, 6301, w=pen.w(2), red=False)
    head = ellipse_pts(0, -120, 58, 66, 18)
    o += pen.shape(head, GOLD["base"], 4.4, 6302)
    o += pen.fill([(10, -186), (58, -150), (58, -90), (20, -56), (40, -120)], GOLD["dark"], 6303, 0.3)
    for k in range(3):
        y = -160 + k * 40
        o += pen.stroke([(-54, y), (0, y + 8), (54, y)], 3.0, 6304 + k)
    for k in range(4):
        o += tx.medallion(*pen.pt(-30 + k * 20, -120 + (k % 2) * 20), pen.l(7), 6310 + k, GOLD["light"], pen.w(1.6), 6)
    o += pen.shape([(-6, -186), (6, -186), (0, -216)], GOLD["light"], 3.0, 6320)
    o += tx.sparkle(*pen.pt(-24, -152), pen.l(12), 6321)
    o += pen.shape([(-16, 250), (16, 250), (12, 270), (-12, 270)], GOLD["base"], 3.0, 6322)
    return o


arm_kw = dict(skin=FUR, ink_w=4.3, band=True, bangles=2, muscle=16, fur=(26,))
L_ARM, L_ATT = make_arm(128, 120, [90, 86, 66, 62, 46], seed=6400, light=-1, **arm_kw)
R_ARM, R_ATT = make_arm(128, 120, [90, 86, 66, 62, 46], seed=6500, light=-1, **arm_kw)


def hand_draw(side, lit):
    def d(pen, var):
        v = var or "fist"
        if v in ("fist", "grip"):
            return fist(pen, lit, SK, side, 6600 + side, scale=1.45)
        if v == "point":
            return fist(pen, lit, SK, side, 6600 + side, scale=1.45, point=True)
        return hand(pen, v, lit, SK, side, 6600 + side, scale=1.45)
    return d


def build():
    parts = [
        Part("tail", draw_tail, (-40, -380, 320, 80), parent="body", attach=(60, 20), z=-6),
        Part("body", draw_body, (-190, -400, 190, 360), z=0),
        Part("neck", draw_neck, (-70, -70, 70, 20), parent="body", attach=(0, -372), z=-1),
        Part("head", draw_head, (-220, -430, 220, 60), parent="neck", attach=(0, -30), z=5),
        Part("arm_l", L_ARM, (-220, -60, 220, 300), parent="body", attach=(-150, -340), z=2),
        Part("arm_r", R_ARM, (-220, -60, 220, 300), parent="body", attach=(150, -340), z=2),
        Part("mace", draw_mace, (-70, -230, 70, 280), parent="hand_r", attach=(0, 36), z=3.5),
        Part("hand_l", hand_draw(-1, True), (-90, -20, 90, 150), parent="arm_l", attach_fn=L_ATT, z=3),
        Part("hand_r", hand_draw(1, False), (-90, -20, 90, 150), parent="arm_r", attach_fn=R_ATT, z=4),
    ]
    pose = {"rot": {"arm_l": 22, "arm_r": -20, "mace": 140}, "var": {"arm_l": -30, "arm_r": 120, "head": "joy",
                                                                  "hand_l": "fist", "hand_r": "fist", "tail": 0}}
    return Character("Hanuman", parts, pose)
