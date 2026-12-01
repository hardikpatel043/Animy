"""RAMA - tall, lean, blue-skinned exiled prince; matted top-knot, bark cloth, giant bow."""
import math

from ..ink import INK, Pen, ellipse_pts, blob, rng, fill, fmt, jitter_closed
from .. import texture as tx
from ..face import Head, expr, uid
from ..hands import hand, fist
from ..rig import Part, Character
from ..palette import BLUE_SKIN, GOLD, RED, CREAM, BARK, SAFFRON, MADDER, CREAMS
from .common import make_arm, limb_outline, HAIR, HAIR_HI, fold_lines

SK = BLUE_SKIN


def _tilak(pen, head, e):
    s = head.spec
    y = s["brow_y"] - 4 + min(0, e["brow_in"]) * 0.3
    o = pen.stroke([(-7, y - 30), (-6, y - 8), (0, y + 2), (6, y - 8), (7, y - 30)], 3.6, s["seed"] + 900, color=CREAM)
    o += pen.stroke([(0, y - 34), (0, y - 4)], 4.0, s["seed"] + 901, color=MADDER, taper=4, taper_end=3)
    return o


def _hair_back(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 950
    # matted mass behind the head, and the top-knot bun
    mass = [(-W * 1.04, 10), (-W * 1.1, -60), (-W * 0.8, s["top"] - 10), (0, s["top"] - 22), (W * 0.8, s["top"] - 10),
            (W * 1.1, -60), (W * 1.04, 10), (W * 0.9, 60), (-W * 0.9, 60)]
    o = pen.shape(mass, HAIR, 4.2, sd)
    bun = blob(0, s["top"] - 52, 46, 40, sd + 1, 0.1, 12)
    o += pen.shape(bun, HAIR, 4.2, sd + 1)
    # coils on the bun
    for k in range(5):
        a = -0.6 + k * 0.32
        o += pen.stroke([(math.cos(a + 3.6) * 34, s["top"] - 52 + math.sin(a + 3.6) * 28),
                         (math.cos(a + 4.4) * 20, s["top"] - 64 + math.sin(a + 4.4) * 16),
                         (math.cos(a + 5.4) * 30, s["top"] - 52 + math.sin(a + 5.4) * 26)], 2.2, sd + 10 + k, color=HAIR_HI)
    # tie band
    o += pen.shape([(-30, s["top"] - 22), (30, s["top"] - 22), (26, s["top"] - 10), (-26, s["top"] - 10)], BARK["light"], 3.2, sd + 3)
    return o


def _hair_front(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 970
    t = s["top"]
    cap = [(-W * 1.0, -34), (-W * 0.98, -70), (-W * 0.7, t + 12), (0, t - 4), (W * 0.7, t + 12), (W * 0.98, -70), (W * 1.0, -34),
           (W * 0.86, -48), (W * 0.62, -76), (W * 0.3, -86), (0, -80), (-W * 0.3, -86), (-W * 0.62, -76), (-W * 0.86, -48)]
    o = pen.shape(cap, HAIR, 4.2, sd)
    for k in range(9):
        x = -W * 0.8 + k * W * 0.2
        o += pen.stroke([(x * 0.7, t + 10), (x * 0.9, -70 - abs(x) * 0.05)], 2.0, sd + 5 + k, color=HAIR_HI)
    return o


def _earring(pen, head, e):
    s = head.spec
    o = ""
    for side in (-1, 1):
        x, y = side * s["W"] * 1.04, s["eye_y"] + s["ear_y"] + 30
        o += pen.shape(ellipse_pts(x, y, 7, 9, 10), GOLD["base"], 2.6, s["seed"] + 990 + side)
        o += pen.dot(x - 2, y - 3, 1.6, GOLD["light"], 1, s["seed"] + 993)
    return o


HEAD = Head(W=96, top=-126, chin=100, chin_w=30, jaw_w=80, cheek_y=20, jowl=0, lump=0.035, double_chin=0,
            eye_y=-6, eye_dx=27, eye_rx=15.5, eye_ry=9.2, bags=0, nose_y=30, nose_w=12, nose_bulb=0.85, nose_len=1.0,
            mouth_y=62, mouth_hw=19, lip=1.05, brow_y=-24, brow_style="stroke", brow_w=6.5, brow_color=HAIR,
            age=0.0, folds=0.0, pores=5, stubble=0, skin=SK, tilak=_tilak, hair_back=_hair_back, hair_front=_hair_front,
            earring=_earring, seed=41, lash_w=5.6, ink_w=4.1)


def draw_head(pen, var):
    p = Pen(pen.s * 1.3, pen.ox, pen.oy - 118 * pen.s)
    p.ws = pen.ws
    return HEAD.draw(p, expr(var or "calm"))


TORSO = [(-58, -372), (-122, -352), (-136, -300), (-122, -200), (-84, -110), (-74, -36), (74, -36), (84, -110), (122, -200),
         (136, -300), (122, -352), (58, -372)]


def draw_body(pen, var):
    sd = 4000
    o = []
    # legs
    stride = var == "stride"
    for side in (-1, 1):
        if stride:
            cl = [(side * 40, 100), (side * 80, 220), (side * 130, 330)] if side > 0 else [(-40, 100), (-30, 230), (-90, 320)]
            lo, C, N, W = limb_outline(cl, [66, 58, 52, 36, 38])
            o.append(pen.shape(lo, SK["base"] if side < 0 else SK["dark"], 4.0, sd + side))
            fx_, fy_ = cl[-1]
            foot = [(fx_ - 30, fy_ - 10), (fx_ + 30 * side + 10, fy_ - 12), (fx_ + 50 * side, fy_ + 6), (fx_ - 30, fy_ + 14)]
            o.append(pen.shape(foot, SK["base"] if side < 0 else SK["dark"], 4.0, sd + 7 + side))
            continue
        lo, C, N, W = limb_outline([(side * 44, 100), (side * 52, 200), (side * 46, 340)], [66, 58, 52, 36, 38])
        o.append(pen.fill(lo, SK["base"], sd + side))
        if side == 1:
            o.append(pen.fill([(side * 30, 110), (side * 80, 110), (side * 70, 340), (side * 50, 340)], SK["dark"], sd + 2, 0.3))
        o.append(pen.contour(lo, 4.0, sd + 3 + side))
        o.append(pen.fine([(side * 36, 236), (side * 48, 244), (side * 60, 236)], 2.2, sd + 5 + side))
        foot = [(side * 26, 332), (side * 70, 330), (side * 98, 346), (side * 96, 362), (side * 26, 362)]
        o.append(pen.shape(foot, SK["base"] if side < 0 else SK["dark"], 4.0, sd + 7 + side))
        for k in range(3):
            o.append(pen.fine([(side * (70 + k * 8), 350), (side * (72 + k * 8), 362)], 1.8, sd + 9 + k + side * 3))
    # torso
    o.append(pen.fill(TORSO, SK["base"], sd + 20))
    cid = uid("rt")
    P = pen.p(TORSO)
    inner = [pen.fill([(30, -400), (200, -400), (200, -20), (56, -20), (20, -200)], SK["dark"], sd + 21, 0.3),
             pen.fill(blob(-62, -290, 40, 26, sd + 22, 0.1, 10, rot=0.2), SK["light"], sd + 22),
             pen.fill(blob(-40, -170, 22, 30, sd + 23, 0.1, 10), SK["light"], sd + 23)]
    o.append(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath><g clip-path="url(#{cid})">{"".join(inner)}</g>')
    o.append(pen.contour(TORSO, 4.2, sd + 24))
    # pecs, abdomen, navel
    o.append(pen.stroke([(-96, -268), (-56, -246), (-8, -258)], 3.0, sd + 25, taper_end=6))
    o.append(pen.stroke([(8, -258), (56, -246), (96, -268)], 3.0, sd + 26, taper_end=6))
    o.append(pen.fine([(0, -240), (2, -180), (0, -120)], 2.2, sd + 27))
    o.append(pen.fine([(-40, -190), (-34, -150)], 2.0, sd + 28))
    o.append(pen.fine([(40, -190), (34, -150)], 2.0, sd + 29))
    o.append(pen.fill(ellipse_pts(0, -78, 4, 6, 8), SK["dark"], sd + 30))
    o.append(pen.fine([(-4, -82), (0, -74), (4, -82)], 1.8, sd + 31))
    # sacred thread
    th = [(-100, -352), (-50, -260), (10, -160), (66, -50)]
    o.append(pen.stroke(th, 6.2, sd + 32, color=INK, taper=2, taper_end=2))
    o.append(pen.stroke(th, 3.0, sd + 33, color=CREAM, taper=2, taper_end=2, wobble=0.1))
    # rudraksha beads
    for i in range(13):
        a = 0.3 + (math.pi - 0.6) * i / 12
        x, y = 62 * math.cos(a), -370 + 70 * math.sin(a)
        o.append(pen.shape(ellipse_pts(x, y, 5.6, 5.6, 8), BARK["dark"], 2.0, sd + 40 + i, jitter=0.1))
        o.append(pen.dot(x - 1.5, y - 1.5, 1.2, BARK["light"], 1, sd + 60 + i))
    # bark-cloth dhoti
    dh = [(-84, -60), (84, -60), (100, 40), (104, 150), (60, 166), (18, 120), (-18, 120), (-60, 166), (-104, 150), (-100, 40)]
    o.append(pen.fill(dh, BARK["base"], sd + 70))
    cid = uid("rd")
    P = pen.p(dh)
    inner = [pen.fill([(10, -80), (140, -80), (140, 180), (40, 180)], BARK["dark"], sd + 71, 0.3),
             tx.fur(P, 70, sd + 72, field=lambda x, y: 1.5 + 0.1 * math.sin(x * 0.03), ln=pen.l(10), w=pen.w(2.0), red=True),
             fold_lines(pen, [[(-60, -20), (-70, 60), (-80, 140)], [(50, -10), (64, 80), (76, 150)], [(0, 0), (-2, 60), (0, 110)]], sd + 73)]
    o.append(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath><g clip-path="url(#{cid})">{"".join(inner)}</g>')
    o.append(pen.contour(dh, 4.2, sd + 74))
    # saffron cord belt + knot
    belt = [(-88, -66), (88, -66), (88, -48), (-88, -48)]
    o.append(pen.shape(belt, SAFFRON, 3.6, sd + 75))
    o.append(tx.dash_row(pen.pt(-80, -57), pen.pt(80, -57), 12, sd + 76, w=pen.w(1.8)))
    o.append(pen.shape([(-20, -52), (-6, -20), (-14, 30), (-28, -12)], SAFFRON, 3.2, sd + 77))
    o.append(pen.shape([(8, -52), (22, -14), (20, 26), (2, -16)], SAFFRON, 3.2, sd + 78))
    return "".join(o)


def draw_neck(pen, var):
    pts = [(-40, 10), (-38, -70), (38, -70), (40, 10)]
    o = pen.fill(pts, SK["base"], 4100)
    o += pen.fill([(6, -70), (38, -70), (40, 10), (14, 10)], SK["dark"], 4101, 0.2)
    o += pen.fill([(-38, -66), (38, -66), (24, -46), (-24, -46)], SK["dark"], 4102, 0.2)
    o += pen.stroke([(-38, -60), (-40, 6)], 3.6, 4103)
    o += pen.stroke([(38, -60), (40, 6)], 3.6, 4104)
    return o


def draw_quiver(pen, var):
    q = [(-24, 0), (24, 0), (20, 250), (-20, 250)]
    o = ""
    for k in range(5):
        x = -14 + k * 7
        o += pen.stroke([(x, 10), (x + 1, -60)], 3.0, 4200 + k)
        f = [(x, -60), (x - 7, -78), (x - 2, -100), (x + 3, -100), (x + 7, -78)]
        o += pen.shape(f, RED["base"] if k % 2 else CREAM, 2.4, 4210 + k)
    o += pen.shape(q, BARK["base"], 4.0, 4220)
    o += pen.fill([(4, 0), (24, 0), (20, 250), (4, 250)], BARK["dark"], 4221, 0.2)
    o += tx.wood_grain(*pen.pt(-20, 10), *pen.pt(20, 240), 4222, n=14, w=pen.w(1.8), vertical=True)
    for y in (16, 230):
        o += pen.shape([(-26, y - 8), (26, y - 8), (26, y + 8), (-26, y + 8)], GOLD["base"], 3.0, 4230 + y)
    return o


def draw_bow(pen, var):
    """Giant bow held at its grip (origin)."""
    o = ""
    lim = [(0, -330), (-34, -260), (-52, -120), (-28, -10), (-28, 10), (-52, 120), (-34, 260), (0, 330)]
    # string
    o += pen.fine([(0, -330), (10 if var == "drawn" else 2, 0), (0, 330)], 2.0, 4300)
    lo, C, N, W = limb_outline(lim, [7, 14, 18, 22, 18, 14, 7])
    o += pen.shape(lo, GOLD["base"], 4.0, 4301)
    o += pen.fill([tuple(C[i] + N[i] * W[i][0] * 0.2) for i in range(0, len(C), 4)] +
                  [tuple(C[i] + N[i] * W[i][0]) for i in range(len(C) - 1, 0, -4)], GOLD["dark"], 4302, 0.2)
    o += pen.shape([(-40, -24), (-16, -24), (-16, 24), (-40, 24)], RED["base"], 3.0, 4303)
    o += tx.dash_row(pen.pt(-38, -14), pen.pt(-18, 14), 4, 4304, w=pen.w(2))
    for y in (-250, 250):
        o += pen.shape(ellipse_pts(-30 if abs(y) < 300 else 0, y, 10, 10, 8), GOLD["light"], 2.6, 4305 + y)
    o += tx.sparkle(*pen.pt(-46, -150), pen.l(9), 4310)
    return o


arm_kw = dict(skin=SK, ink_w=4.1, band=True, bangles=0, muscle=4, light=-1)
L_ARM, L_ATT = make_arm(118, 112, [60, 54, 44, 40, 32], seed=4400, **arm_kw)
R_ARM, R_ATT = make_arm(118, 112, [60, 54, 44, 40, 32], seed=4500, **arm_kw)


def hand_draw(side, lit):
    def d(pen, var):
        v = var or "relaxed"
        if v in ("fist", "grip"):
            return fist(pen, lit, SK, side, 4600 + side, scale=1.12)
        if v == "point":
            return fist(pen, lit, SK, side, 4600 + side, scale=1.12, point=True)
        return hand(pen, v, lit, SK, side, 4600 + side, scale=1.12)
    return d


def build():
    parts = [
        Part("quiver", draw_quiver, (-40, -120, 40, 260), parent="body", attach=(70, -330), z=-5),
        Part("body", draw_body, (-150, -400, 150, 370), z=0),
        Part("neck", draw_neck, (-50, -80, 50, 16), parent="body", attach=(0, -362), z=-1),
        Part("head", draw_head, (-190, -420, 190, 60), parent="neck", attach=(0, -36), z=5),
        Part("arm_l", L_ARM, (-180, -50, 180, 260), parent="body", attach=(-118, -340), z=2),
        Part("arm_r", R_ARM, (-180, -50, 180, 260), parent="body", attach=(118, -340), z=2),
        Part("bow", draw_bow, (-70, -340, 30, 340), parent="hand_l", attach=(0, 28), z=2.5),
        Part("hand_l", hand_draw(-1, True), (-70, -20, 70, 110), parent="arm_l", attach_fn=L_ATT, z=3),
        Part("hand_r", hand_draw(1, False), (-70, -20, 70, 110), parent="arm_r", attach_fn=R_ATT, z=3),
    ]
    pose = {"rot": {"arm_l": 18, "arm_r": -8, "bow": -58}, "var": {"arm_l": -40, "arm_r": 10, "head": "calm",
                                                                  "hand_l": "grip", "hand_r": "relaxed"}}
    return Character("Rama", parts, pose)
