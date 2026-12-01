"""SITA - slender, very long braid, madder sari with a saffron brocade border, gold jewels."""
import math

from ..ink import INK, Pen, ellipse_pts, blob, rng, fmt, jitter_closed
from .. import texture as tx
from ..face import Head, expr, uid
from ..hands import hand, fist
from ..rig import Part, Character
from ..palette import SKIN, GOLD, RED, CREAM, SAFFRON, MADDER, LEAF
from .common import make_arm, limb_outline, HAIR, HAIR_HI, fold_lines, necklace, braid

SK = SKIN


def _hair_back(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 950
    mass = [(-W * 1.08, 30), (-W * 1.16, -50), (-W * 0.86, s["top"] - 4), (0, s["top"] - 16), (W * 0.86, s["top"] - 4),
            (W * 1.16, -50), (W * 1.1, 20), (W * 0.62, 70), (-W * 0.62, 70)]
    o = pen.shape(mass, HAIR, 4.2, sd)
    # flower string tucked behind the ear where the plait starts
    for k in range(5):
        o += tx.floral(*pen.pt(-W * 1.0 + k * 6, -30 + k * 16), pen.l(9), sd + 10 + k, CREAM, SAFFRON, pen.w(1.8))
    return o


def _hair_front(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 970
    t = s["top"]
    # centre parting, hair swept to both sides over the ears
    o = ""
    for side in (-1, 1):
        cap = [(side * 3, t - 2), (side * W * 0.62, t + 10), (side * W * 1.0, -66), (side * W * 1.08, 6), (side * W * 0.92, 20),
               (side * W * 0.84, -36), (side * W * 0.6, -78), (side * W * 0.26, -94), (side * 3, -98)]
        o += pen.shape(cap, HAIR, 4.0, sd + side)
        for k in range(5):
            o += pen.stroke([(side * (8 + k * 12), t + 6), (side * (W * 0.5 + k * 10), -60 + k * 10)], 2.0, sd + 5 + k + side * 7,
                            color=HAIR_HI)
    # sindoor in the parting + maang tikka
    o += pen.stroke([(0, t - 2), (0, -96)], 4.0, sd + 30, color=MADDER)
    o += pen.stroke([(0, -96), (0, -74)], 2.4, sd + 31, color=GOLD["dark"])
    o += pen.shape([(0, -76), (9, -64), (0, -50), (-9, -64)], GOLD["base"], 2.6, sd + 32)
    o += pen.dot(0, -64, 3, MADDER, 1, sd + 33)
    # bindi
    o += pen.dot(0, s["brow_y"] - 2, 4.6, MADDER, 1, sd + 34)
    return o


def _jewels(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 990
    o = ""
    # jhumka earrings
    for side in (-1, 1):
        x, y = side * W * 1.04, s["eye_y"] + s["ear_y"] + 30
        o += pen.shape(ellipse_pts(x, y, 6, 6, 8), GOLD["base"], 2.4, sd + side)
        bell = [(x - 11, y + 22), (x - 7, y + 8), (x, y + 4), (x + 7, y + 8), (x + 11, y + 22)]
        o += pen.shape(bell, GOLD["base"], 2.6, sd + 3 + side)
        o += tx.dash_row(pen.pt(x - 10, y + 24), pen.pt(x + 10, y + 24), 5, sd + 5 + side, w=pen.w(2.4), red=False)
    # nose ring, on the lit side nostril
    nx, ny = -s["nose_w"] * 0.7, s["nose_y"] + 8
    pts = ellipse_pts(nx - 3, ny + 5, 6, 7, 14, a0=-0.5, a1=4.6)
    o += pen.stroke(pts, 3.8, sd + 9, color=INK)
    o += pen.stroke(pts, 2.0, sd + 10, color=GOLD["light"], wobble=0.1)
    o += pen.dot(nx - 9, ny + 8, 2.0, MADDER, 1, sd + 11)
    return o


HEAD = Head(W=90, top=-120, chin=96, chin_w=24, jaw_w=70, cheek_y=18, jowl=0, lump=0.03, double_chin=0,
            eye_y=-4, eye_dx=25, eye_rx=15, eye_ry=9.6, bags=0, nose_y=28, nose_w=11, nose_bulb=0.78, nose_len=0.9,
            mouth_y=58, mouth_hw=15, lip=1.4, brow_y=-24, brow_style="stroke", brow_w=5.2, brow_color=HAIR,
            age=0.0, folds=0.0, pores=3, stubble=0, skin=SK, hair_back=_hair_back, hair_front=_hair_front,
            earring=_jewels, seed=61, lash_w=6.0, ink_w=4.0)


def draw_head(pen, var):
    p = Pen(pen.s * 1.3, pen.ox, pen.oy - 112 * pen.s)
    p.ws = pen.ws
    return HEAD.draw(p, expr(var or "calm"))


def draw_braid(pen, var):
    sway = var if isinstance(var, (int, float)) else 0
    pts = [(0, 0), (-14 + sway * 0.2, 120), (-30 + sway * 0.6, 260), (-26 + sway, 400), (-30 + sway * 1.4, 470)]
    o = braid(pen, pts, 40, 5000, HAIR)
    o += pen.shape(blob(-30 + sway * 1.4, 480, 14, 22, 5001, 0.15, 9), GOLD["base"], 3.0, 5001)
    o += tx.dash_row(pen.pt(-38 + sway * 1.4, 500), pen.pt(-22 + sway * 1.4, 500), 4, 5002, w=pen.w(2.6), red=False)
    return o


SKIRT = [(-82, -70), (82, -70), (96, 60), (120, 200), (150, 320), (0, 336), (-150, 320), (-120, 200), (-96, 60)]
TORSO = [(-48, -332), (-100, -316), (-112, -268), (-96, -190), (-70, -120), (-80, -70), (80, -70), (70, -120), (96, -190),
         (112, -268), (100, -316), (48, -332)]


def draw_body(pen, var):
    sd = 5100
    o = []
    # feet + anklets
    for side in (-1, 1):
        foot = [(side * 20, 322), (side * 64, 320), (side * 84, 336), (side * 80, 348), (side * 20, 348)]
        o.append(pen.shape(foot, SK["base"] if side < 0 else SK["dark"], 3.8, sd + side))
        o.append(tx.dash_row(pen.pt(side * 20, 318), pen.pt(side * 62, 318), 6, sd + 3 + side, w=pen.w(2.6), red=False))
    # torso skin + blouse
    o.append(pen.shape(TORSO, SK["base"], 4.0, sd + 10))
    blouse = [(-50, -330), (-102, -314), (-112, -268), (-100, -200), (-60, -186), (60, -186), (100, -200), (112, -268),
              (102, -314), (50, -330), (0, -296)]
    o.append(pen.shape(blouse, SAFFRON, 4.0, sd + 11))
    o.append(pen.fill([(20, -320), (102, -314), (112, -268), (100, -200), (40, -190)], GOLD["dark"], sd + 12, 0.3))
    o.append(tx.dash_row(pen.pt(-96, -204), pen.pt(96, -204), 14, sd + 13, w=pen.w(2)))
    o.append(pen.fill([(10, -186), (70, -186), (70, -120), (80, -70), (14, -70)], SK["dark"], sd + 14, 0.3))
    # skirt with pleats and border
    o.append(pen.fill(SKIRT, RED["base"], sd + 20))
    cid = uid("sk")
    P = pen.p(SKIRT)
    inner = [pen.fill([(20, -90), (200, -90), (200, 360), (60, 360)], RED["dark"], sd + 21, 0.3)]
    for k in range(5):
        x = -36 + k * 18
        inner.append(pen.fine([(x, -40), (x * 1.15 + 2, 120), (x * 1.5, 330)], 2.2, sd + 22 + k))
    r = rng(sd)
    for i in range(18):
        x, y = r.uniform(-120, 120), r.uniform(-40, 260)
        inner.append(tx.floral(*pen.pt(x, y), pen.l(8), sd + 40 + i, GOLD["base"], MADDER, pen.w(1.6)))
    border = [(-160, 286), (0, 300), (160, 286), (170, 360), (-170, 360)]
    inner.append(pen.fill(border, SAFFRON, sd + 60, 0.3))
    inner.append(tx.dash_row(pen.pt(-150, 292), pen.pt(150, 292), 20, sd + 61, w=pen.w(2), sag=pen.l(10)))
    for k in range(9):
        x = -128 + k * 32
        inner.append(tx.medallion(*pen.pt(x, 314 + abs(x) * -0.02), pen.l(10), sd + 62 + k, GOLD["light"], pen.w(1.8), 6))
    o.append(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath><g clip-path="url(#{cid})">{"".join(inner)}</g>')
    o.append(pen.contour(SKIRT, 4.2, sd + 70))
    # pallu over left shoulder, crossing to right hip
    pallu = [(-104, -320), (-60, -336), (-20, -300), (60, -170), (96, -90), (88, -50), (40, -60), (-30, -170), (-100, -250)]
    o.append(pen.fill(pallu, RED["base"], sd + 80))
    o.append(pen.fill([(10, -230), (60, -170), (96, -90), (88, -50), (50, -60)], RED["dark"], sd + 81, 0.3))
    edge = [(-60, -336), (-20, -300), (60, -170), (96, -90)]
    o.append(pen.stroke([(x + 0, y + 0) for x, y in edge], 14, sd + 82, color=SAFFRON, taper=4, taper_end=4, wobble=0.2))
    o.append(tx.dash_row(pen.pt(-50, -326), pen.pt(80, -130), 12, sd + 83, w=pen.w(2)))
    o.append(fold_lines(pen, [[(-80, -280), (-20, -200), (40, -110)], [(-60, -250), (0, -150)]], sd + 84))
    o.append(pen.contour(pallu, 4.0, sd + 85))
    o.append(necklace(pen, 0, -330, 46, 44, sd + 90, beads=13))
    return "".join(o)


def draw_neck(pen, var):
    pts = [(-30, 10), (-28, -66), (28, -66), (30, 10)]
    o = pen.fill(pts, SK["base"], 5200)
    o += pen.fill([(4, -66), (28, -66), (30, 10), (10, 10)], SK["dark"], 5201, 0.2)
    o += pen.fill([(-28, -62), (28, -62), (18, -44), (-18, -44)], SK["dark"], 5202, 0.2)
    o += pen.stroke([(-28, -56), (-30, 6)], 3.4, 5203)
    o += pen.stroke([(28, -56), (30, 6)], 3.4, 5204)
    return o


arm_kw = dict(skin=SK, ink_w=3.9, band=False, bangles=4, muscle=0)
L_ARM, L_ATT = make_arm(108, 100, [42, 38, 30, 28, 24], seed=5300, light=-1, **arm_kw)
R_ARM, R_ATT = make_arm(108, 100, [42, 38, 30, 28, 24], seed=5400, light=-1, **arm_kw)


def hand_draw(side, lit):
    def d(pen, var):
        v = var or "relaxed"
        if v == "fist":
            return fist(pen, lit, SK, side, 5500 + side, scale=0.86, ring=True)
        return hand(pen, v, lit, SK, side, 5500 + side, scale=0.86, ring=True)
    return d


def build():
    parts = [
        Part("braid", draw_braid, (-110, -20, 60, 540), parent="neck", attach=(-62, -24), z=1.5),
        Part("body", draw_body, (-180, -350, 180, 370), z=0),
        Part("neck", draw_neck, (-40, -76, 40, 16), parent="body", attach=(0, -322), z=-1),
        Part("head", draw_head, (-190, -400, 190, 60), parent="neck", attach=(0, -36), z=5),
        Part("arm_l", L_ARM, (-160, -40, 160, 240), parent="body", attach=(-96, -298), z=2),
        Part("arm_r", R_ARM, (-160, -40, 160, 240), parent="body", attach=(96, -298), z=-0.5),
        Part("hand_l", hand_draw(-1, True), (-60, -20, 60, 90), parent="arm_l", attach_fn=L_ATT, z=3),
        Part("hand_r", hand_draw(1, False), (-60, -20, 60, 90), parent="arm_r", attach_fn=R_ATT, z=3),
    ]
    pose = {"rot": {"arm_l": 10, "arm_r": -12, "braid": 0}, "var": {"arm_l": -55, "arm_r": 30, "head": "calm",
                                                                   "hand_l": "open", "hand_r": "relaxed", "braid": 0}}
    return Character("Sita", parts, pose)
