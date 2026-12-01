"""VIBHISHANA - Ravana's younger brother: a reed-thin, very tall worrier with a pale barbed beard."""
import math

from ..ink import INK, Pen, ellipse_pts, blob, rng, fmt, jitter_closed, fill, contour
from .. import texture as tx
from ..face import Head, expr, uid
from ..hands import hand, fist
from ..rig import Part, Character
from ..palette import SKIN, GOLD, CREAM, CREAMS, COBALT, BLUE, MADDER
from .common import make_arm, limb_outline, fold_lines, crown, HAIR

SK = SKIN
PALE = {"base": "#efe2cf", "dark": "#bfb0c4", "light": "#fff8ea"}


def _beard(pen, head, e, J):
    s = head.spec
    my, ny, mw, chin = s["mouth_y"], s["nose_y"], s["mouth_hw"], s["chin"]
    sd = s["seed"] + 700
    o = ""
    # drooping pale moustache
    for side in (-1, 1):
        pts = [(side * 2, ny + 14), (side * mw * 0.8, ny + 16), (side * (mw + 10), my + 4 + e["corner"] * 0.5),
               (side * (mw + 14), my + 30), (side * (mw + 6), my + 26), (side * (mw * 0.7), my - 2), (side * 2, ny + 22)]
        if side == 1:
            pts = list(reversed(pts))
        bar = tx.barbed(pen.p(pts), sd + side, amp=pen.l(2.6), every=pen.l(5))
        o += fill(bar, PALE["base"], sd + side, 0.3) + contour(bar, pen.w(2.4), sd + 2 + side, breaks=2)
    # long forked beard hangs from the jaw
    bp = J([(-mw - 16, my + 10), (-mw * 0.4, my + 16), (mw * 0.4, my + 16), (mw + 16, my + 10), (mw + 18, chin + 40),
            (24, chin + 120), (8, chin + 150), (0, chin + 112), (-8, chin + 150), (-24, chin + 120), (-mw - 18, chin + 40)])
    bar = tx.barbed(pen.p(bp), sd + 10, amp=pen.l(4), every=pen.l(7))
    o += fill(bar, PALE["base"], sd + 10, 0.3)
    o += pen.fill(J([(6, my + 18), (mw + 16, my + 12), (mw + 18, chin + 40), (24, chin + 120), (8, chin + 140)]), PALE["dark"], sd + 11, 0.3)
    for k in range(8):
        x = -mw + k * mw * 0.28
        o += pen.fine(J([(x, my + 26), (x * 0.8, chin + 30), (x * 0.4, chin + 90)]), 1.8, sd + 12 + k)
    o += contour(bar, pen.w(3.0), sd + 30)
    return o


def _tilak(pen, head, e):
    s = head.spec
    y = s["brow_y"] - 6 + min(0, e["brow_in"]) * 0.3
    o = pen.stroke([(-8, y - 34), (-7, y - 10), (0, y + 2), (7, y - 10), (8, y - 34)], 3.6, s["seed"] + 900, color=CREAM)
    o += pen.stroke([(0, y - 36), (0, y - 6)], 3.6, s["seed"] + 901, color=MADDER)
    return o


def _head_top(pen, head, e):
    s = head.spec
    W = s["W"]
    sd = s["seed"] + 960
    # thin swept-back grey hair + small single-tier crown
    hair = [(-W * 1.0, -40), (-W * 0.9, -110), (0, s["top"] - 6), (W * 0.9, -110), (W * 1.0, -40), (W * 0.8, -96), (0, -120), (-W * 0.8, -96)]
    bar = tx.barbed(pen.p(hair), sd, amp=pen.l(3), every=pen.l(7))
    o = fill(bar, PALE["dark"], sd, 0.3) + contour(bar, pen.w(3), sd + 1)
    o += crown(pen, 0, s["top"] + 26, W * 0.5, 74, sd + 10, tiers=1, gem=COBALT)
    return o


HEAD = Head(W=84, top=-150, chin=116, chin_w=22, jaw_w=60, cheek_y=10, jowl=4, lump=0.07, double_chin=0,
            eye_y=-12, eye_dx=21, eye_rx=11, eye_ry=7.6, bags=2, nose_y=40, nose_w=12, nose_bulb=1.0, nose_len=1.6,
            mouth_y=76, mouth_hw=15, lip=0.9, brow_y=-32, brow_style="solid", brow_w=8, brow_color=PALE["base"],
            age=0.75, folds=1.0, pores=10, stubble=0, ear_pointed=True, fangs=True, skin=SK, facial_hair=_beard,
            tilak=_tilak, headgear=_head_top, seed=101, lash_w=5.0, ink_w=4.0)


def draw_head(pen, var):
    p = Pen(pen.s * 1.25, pen.ox, pen.oy - 132 * pen.s)
    p.ws = pen.ws
    return HEAD.draw(p, expr(var or "grief" if var is None else var))


ROBE = [(-54, -420), (-96, -404), (-104, -340), (-94, -200), (-86, -60), (-96, 120), (-112, 330), (0, 344), (112, 330),
        (96, 120), (86, -60), (94, -200), (104, -340), (96, -404), (54, -420)]


def draw_body(pen, var):
    sd = 7000
    o = []
    if var == "kneel":
        # robe folded over the knees: squash everything below the waist
        P0 = pen
        def sq(pts):
            return [(x, y if y < -60 else -60 + (y + 60) * 0.45) for x, y in pts]
        robe = sq(ROBE)
        robe = [(x * (1.25 if y > -40 else 1.0), y) for x, y in robe]
        o.append(pen.shape(robe, CREAMS["base"], 4.0, sd + 10))
        o.append(pen.fill([(20, -430), (140, -430), (150, 120), (30, 120)], CREAMS["dark"], sd + 11, 0.3))
        o.append(pen.fill([(-130, 70), (130, 70), (130, 110), (-130, 110)], COBALT, sd + 12, 0.2))
        for k in range(4):
            o.append(pen.fine([(-60 + k * 40, -30), (-70 + k * 46, 90)], 2.2, sd + 13 + k))
        shawl = [(-100, -400), (-60, -428), (60, -428), (100, -400), (106, -320), (80, -80), (54, -86), (64, -330), (0, -380),
                 (-64, -330), (-54, -86), (-80, -80), (-106, -320)]
        o.append(pen.shape(shawl, COBALT, 4.0, sd + 40))
        o.append(pen.shape([(-90, -70), (90, -70), (88, -46), (-88, -46)], GOLD["base"], 3.6, sd + 50))
        return "".join(o)
    for side in (-1, 1):
        shoe = [(side * 14, 324), (side * 64, 322), (side * 100, 330), (side * 118, 314), (side * 112, 344), (side * 14, 350)]
        o.append(pen.shape(shoe, COBALT, 3.8, sd + side))
    o.append(pen.fill(ROBE, CREAMS["base"], sd + 10))
    cid = uid("vr")
    P = pen.p(ROBE)
    inner = [pen.fill([(20, -440), (140, -440), (140, 360), (30, 360), (10, -100)], CREAMS["dark"], sd + 11, 0.3)]
    for k in range(4):
        x = -50 + k * 30
        inner.append(pen.fine([(x, -140), (x * 1.1, 100), (x * 1.3, 330)], 2.2, sd + 12 + k))
    inner.append(pen.fill([(-120, 300), (120, 300), (120, 360), (-120, 360)], COBALT, sd + 20, 0.3))
    for k in range(7):
        inner.append(tx.medallion(*pen.pt(-90 + k * 30, 322), pen.l(9), sd + 21 + k, BLUE["light"], pen.w(1.6), 6))
    o.append(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath><g clip-path="url(#{cid})">{"".join(inner)}</g>')
    o.append(pen.contour(ROBE, 4.0, sd + 30))
    # cobalt shawl over shoulders, ends hanging
    shawl = [(-100, -400), (-60, -428), (60, -428), (100, -400), (106, -320), (80, -80), (54, -86), (64, -330), (0, -380),
             (-64, -330), (-54, -86), (-80, -80), (-106, -320)]
    o.append(pen.shape(shawl, COBALT, 4.0, sd + 40))
    o.append(pen.fill([(40, -428), (100, -400), (106, -320), (80, -80), (54, -86), (64, -330)], BLUE["dark"], sd + 41, 0.3))
    o.append(tx.dash_row(pen.pt(-90, -390), pen.pt(-70, -100), 12, sd + 42, w=pen.w(2), red=False))
    o.append(tx.dash_row(pen.pt(90, -390), pen.pt(70, -100), 12, sd + 43, w=pen.w(2), red=False))
    for x in (-67, 67):
        o.append(tx.dash_row(pen.pt(x - 14, -72), pen.pt(x + 14, -72), 6, sd + 44 + x, w=pen.w(2.4), red=False))
    # sash
    o.append(pen.shape([(-90, -70), (90, -70), (88, -46), (-88, -46)], GOLD["base"], 3.6, sd + 50))
    return "".join(o)


def draw_neck(pen, var):
    pts = [(-22, 10), (-20, -90), (20, -90), (22, 10)]
    o = pen.fill(pts, SK["base"], 7100)
    o += pen.fill([(4, -90), (20, -90), (22, 10), (8, 10)], SK["dark"], 7101, 0.2)
    o += pen.stroke([(-20, -80), (-22, 6)], 3.2, 7102)
    o += pen.stroke([(20, -80), (22, 6)], 3.2, 7103)
    o += pen.fine([(-6, -70), (-2, -30)], 2.0, 7104)
    return o


def sleeve(pen, bend, elbow, wrist):
    return ""


arm_kw = dict(ink_w=3.9, band=False, bangles=0, muscle=0)
L_ARM, L_ATT = make_arm(124, 116, [40, 36, 30, 28, 26], skin=PALE, seed=7300, light=-1, **arm_kw)
R_ARM, R_ATT = make_arm(124, 116, [40, 36, 30, 28, 26], skin=PALE, seed=7400, light=-1, **arm_kw)


def hand_draw(side, lit):
    def d(pen, var):
        v = var or "relaxed"
        if v == "fist":
            return fist(pen, lit, SK, side, 7500 + side, scale=0.9)
        if v == "point":
            return fist(pen, lit, SK, side, 7500 + side, scale=0.9, point=True)
        return hand(pen, v, lit, SK, side, 7500 + side, scale=0.92)
    return d


def build():
    parts = [
        Part("body", draw_body, (-140, -440, 140, 360), z=0),
        Part("neck", draw_neck, (-30, -100, 30, 16), parent="body", attach=(0, -410), z=-1),
        Part("head", draw_head, (-170, -440, 170, 220), parent="neck", attach=(0, -56), z=5),
        Part("arm_l", L_ARM, (-180, -40, 180, 260), parent="body", attach=(-92, -380), z=2),
        Part("arm_r", R_ARM, (-180, -40, 180, 260), parent="body", attach=(92, -380), z=2),
        Part("hand_l", hand_draw(-1, True), (-60, -20, 60, 90), parent="arm_l", attach_fn=L_ATT, z=3),
        Part("hand_r", hand_draw(1, False), (-60, -20, 60, 90), parent="arm_r", attach_fn=R_ATT, z=3),
    ]
    pose = {"rot": {"arm_l": 8, "arm_r": -8}, "var": {"arm_l": -110, "arm_r": 110, "head": "grief",
                                                     "hand_l": "open", "hand_r": "open"}}
    return Character("Vibhishana", parts, pose)
