"""Extras, creatures and props.  Extras are single drawings (breathing bob only),
inked with the same pen but fewer marks."""
import math

from ..ink import INK, Pen, ellipse_pts, blob, rng, fmt, jitter_closed, fill, contour
from .. import texture as tx
from ..face import Head, expr, uid
from ..hands import hand, fist
from ..palette import SKIN, GOLD, RED, CREAM, CREAMS, SAFFRON, MADDER, COBALT, BLUE, BARK, LEAF, STONE
from .common import limb_outline, HAIR, crown, hoop, fold_lines
from .hanuman import FUR

SK = SKIN
MONKEY_FURS = [FUR, {"base": "#b97a45", "dark": "#7d4a2c", "light": "#d9a46a"}, {"base": "#cfa070", "dark": "#94684a", "light": "#ead0a2"}]


def _ruff(color, seed):
    def f(pen, head, e):
        s = head.spec
        r = blob(0, 4, s["W"] * 1.28, (s["chin"] - s["top"]) * 0.6, seed, 0.08, 18)
        bar = tx.barbed(pen.p(r), seed, amp=pen.l(6), every=pen.l(11))
        return fill(bar, color["base"], seed, 0.3) + tx.fur(bar, 26, seed + 1, field=lambda x, y: math.atan2(y - pen.pt(0, 4)[1], x - pen.pt(0, 4)[0]),
                                                           ln=pen.l(9), w=pen.w(2), red=True) + contour(bar, pen.w(3.4), seed + 2)
    return f


def _cap(color, seed):
    def f(pen, head, e):
        s = head.spec
        W, t = s["W"], s["top"]
        cap = [(-W, 20), (-W * 1.02, -50), (-W * 0.6, t + 4), (0, t - 6), (W * 0.6, t + 4), (W * 1.02, -50), (W, 20), (W * 0.8, -26),
               (W * 0.4, -40), (0, -36), (-W * 0.4, -40), (-W * 0.8, -26)]
        bar = tx.barbed(pen.p(cap), seed, amp=pen.l(3.5), every=pen.l(9))
        return fill(bar, color["base"], seed, 0.3) + contour(bar, pen.w(3.4), seed + 1)
    return f


MONKEY_HEADS = [
    Head(W=78, top=-96, chin=92, chin_w=30, jaw_w=70, eye_dx=20, eye_rx=10, eye_ry=7.5, nose_y=18, nose_w=10, mouth_y=54,
         mouth_hw=20, muzzle=34, brow_style="solid", brow_w=7, brow_color=MONKEY_FURS[0]["dark"], age=0.2, bags=1, folds=0.3,
         pores=4, mark_density=0.5, hair_back=_ruff(MONKEY_FURS[0], 8101), headgear=_cap(MONKEY_FURS[0], 8102), seed=8100, ink_w=4.0),
    Head(W=92, top=-90, chin=100, chin_w=40, jaw_w=88, jowl=14, double_chin=16, eye_dx=19, eye_rx=9, eye_ry=6.5, nose_y=20, nose_w=12,
         mouth_y=58, mouth_hw=22, muzzle=36, brow_style="solid", brow_w=8, brow_color=MONKEY_FURS[1]["dark"], age=0.6, bags=2, folds=0.8,
         pores=6, mark_density=0.5, hair_back=_ruff(MONKEY_FURS[1], 8201), headgear=_cap(MONKEY_FURS[1], 8202), seed=8200, ink_w=4.0),
    Head(W=60, top=-120, chin=96, chin_w=20, jaw_w=52, eye_dx=17, eye_rx=9, eye_ry=7, nose_y=26, nose_w=9, nose_len=1.3, mouth_y=60,
         mouth_hw=15, muzzle=26, brow_style="solid", brow_w=6, brow_color=MONKEY_FURS[2]["dark"], age=0.45, bags=2, folds=0.5,
         pores=4, mark_density=0.5, hair_back=_ruff(MONKEY_FURS[2], 8301), headgear=_cap(MONKEY_FURS[2], 8302), seed=8300, ink_w=3.8),
]
MONKEY_BODY = [  # (torso half width, torso height, leg len, arm len, head scale, head y)
    (64, 150, 90, 120, 0.85, -150), (110, 160, 70, 110, 0.9, -160), (46, 220, 160, 190, 0.9, -220)]


def monkey(pen, k, expr_name="joy", bob=0.0, arm_up=0.0, seed=0):
    """Single-drawing monkey extra.  Origin at feet centre."""
    F = MONKEY_FURS[k]
    tw, th, ll, al, hs, hy = MONKEY_BODY[k]
    sd = 8400 + k * 100 + seed
    o = []
    by = -ll + bob
    # tail
    tl = [(tw * 0.6, by - 20), (tw + 60, by - 10), (tw + 80, by - 90), (tw + 50, by - 150)]
    lo, *_ = limb_outline(tl, [18, 16, 14, 10], cap_start=False)
    o.append(pen.shape(lo, F["base"], 3.6, sd))
    for side in (-1, 1):
        lo, *_ = limb_outline([(side * tw * 0.5, by - 10), (side * tw * 0.6, by + ll * 0.5), (side * tw * 0.55, -6)], [tw * 0.55, tw * 0.45, tw * 0.36])
        o.append(pen.shape(lo, F["base"] if side < 0 else F["dark"], 3.8, sd + 1 + side))
        o.append(pen.shape([(side * tw * 0.3, -12), (side * (tw * 0.75 + 18), -14), (side * (tw * 0.75 + 22), 2), (side * tw * 0.3, 2)],
                           SK["base"], 3.4, sd + 3 + side))
    torso = blob(0, by - th * 0.5, tw, th * 0.55, sd + 5, 0.06, 14)
    o.append(pen.shape(torso, F["base"], 4.0, sd + 5))
    o.append(pen.fill(blob(-tw * 0.1, by - th * 0.45, tw * 0.6, th * 0.38, sd + 6, 0.08, 12), F["light"], sd + 6))
    o.append(tx.fur(pen.p(torso), 22, sd + 7, field=lambda x, y: 1.5, ln=pen.l(9), w=pen.w(2), red=True))
    o.append(pen.shape([(-tw * 0.85, by - 18), (tw * 0.85, by - 18), (tw * 0.8, by + 14), (-tw * 0.8, by + 14)], RED["base"], 3.6, sd + 8))
    for side in (-1, 1):
        up = arm_up if side == 1 else 0
        a = math.radians(-160 * up + 10 * side)
        sh = (side * tw * 0.85, by - th * 0.85)
        el = (sh[0] + side * al * 0.45 * math.cos(0.3) , sh[1] + al * 0.5 * (1 - 2 * up))
        wr = (el[0] + side * 8, el[1] + al * 0.5 * (1 - 2 * up))
        lo, *_ = limb_outline([sh, el, wr], [tw * 0.42, tw * 0.34, tw * 0.3])
        o.append(pen.shape(lo, F["base"], 3.8, sd + 10 + side))
        o.append(fist(Pen(pen.s * 0.9, *pen.pt(wr[0], wr[1] - (10 if up else 0))), True, SK, side, sd + 12 + side, scale=1.0))
    hp = Pen(pen.s * hs, *pen.pt(0, by - th - 80 * hs + 30))
    hp.ws = pen.ws
    o.append(MONKEY_HEADS[k].draw(hp, expr(expr_name)))
    return "".join(o)


# --------------------------------------------------------------- demons
def _horns(seed, big=True):
    def f(pen, head, e):
        s = head.spec
        o = ""
        for side in (-1, 1):
            x = side * s["W"] * 0.6
            pts = [(x - side * 14, s["top"] + 30), (x + side * 16, s["top"] + 26), (x + side * 40, s["top"] - 30),
                   (x + side * 30, s["top"] - (90 if big else 50)), (x + side * 18, s["top"] - 30)]
            o += pen.shape(pts, CREAMS["base"], 3.6, seed + side)
            for k in range(3):
                o += pen.fine([(x + side * (4 + k * 8), s["top"] + 18 - k * 18), (x + side * (18 + k * 8), s["top"] + 12 - k * 18)], 1.8, seed + 5 + k)
        # wild hair tuft
        tuft = [(-s["W"] * 0.5, s["top"] + 24), (-20, s["top"] - 40), (0, s["top"] - 10), (24, s["top"] - 44), (s["W"] * 0.5, s["top"] + 24)]
        bar = tx.barbed(pen.p(tuft), seed + 20, amp=pen.l(5), every=pen.l(8))
        o += fill(bar, HAIR, seed + 20, 0.3)
        return o
    return f


DEMON_HEADS = [
    Head(W=100, top=-100, chin=110, chin_w=40, jaw_w=96, jowl=20, double_chin=24, eye_dx=22, eye_rx=11, eye_ry=7, nose_y=26, nose_w=20,
         nose_bulb=1.4, mouth_y=66, mouth_hw=30, fangs=True, brow_style="solid", brow_w=10, age=0.7, bags=2, folds=1.2, pores=10,
         stubble=40, mark_density=0.6, headgear=_horns(8601), seed=8600, ear_pointed=True, ink_w=4.2),
    Head(W=66, top=-140, chin=110, chin_w=18, jaw_w=54, eye_dx=18, eye_rx=10, eye_ry=7, nose_y=36, nose_w=10, nose_len=1.8,
         mouth_y=72, mouth_hw=18, fangs=True, brow_style="solid", brow_w=7, age=0.5, bags=1, folds=0.8, pores=6, mark_density=0.6,
         headgear=_horns(8701, False), seed=8700, ear_pointed=True, ink_w=4.0),
]


def demon(pen, k, expr_name="anger", bob=0.0, seed=0):
    """Single-drawing rakshasa guard with spear.  Origin at feet centre."""
    sd = 8800 + k * 100 + seed
    o = []
    if k == 0:
        tw, th, ll = 140, 220, 110
    else:
        tw, th, ll = 60, 300, 200
    by = -ll + bob
    # spear behind
    sx = tw + 30
    o.append(pen.shape([(sx - 6, by - th - 260), (sx + 6, by - th - 260), (sx + 6, 0), (sx - 6, 0)], BARK["base"], 3.4, sd))
    o.append(pen.shape([(sx, by - th - 340), (sx + 20, by - th - 270), (sx, by - th - 250), (sx - 20, by - th - 270)], CREAMS["light"], 3.6, sd + 1))
    o.append(tx.sparkle(*pen.pt(sx - 6, by - th - 300), pen.l(9), sd + 2))
    for side in (-1, 1):
        lo, *_ = limb_outline([(side * tw * 0.45, by), (side * tw * 0.5, by + ll * 0.5), (side * tw * 0.45, -8)], [tw * 0.5, tw * 0.44, tw * 0.36])
        o.append(pen.shape(lo, SK["base"] if side < 0 else SK["dark"], 4.0, sd + 3 + side))
        o.append(pen.shape([(side * tw * 0.2, -14), (side * (tw * 0.7 + 10), -16), (side * (tw * 0.7 + 14), 4), (side * tw * 0.2, 4)], INK, 3, sd + 5 + side))
    torso = blob(0, by - th * 0.5, tw, th * 0.55, sd + 7, 0.06, 14)
    o.append(pen.shape(torso, SK["base"], 4.2, sd + 7))
    o.append(pen.fill([(tw * 0.2, by - th * 1.2), (tw * 1.4, by - th * 1.2), (tw * 1.4, by + 30), (tw * 0.4, by + 30)], SK["dark"], sd + 8, 0.3)
             if False else "")
    o.append(pen.shape([(-tw * 0.95, by - th * 0.75), (tw * 0.95, by - th * 0.75), (tw * 0.9, by - th * 0.45), (-tw * 0.9, by - th * 0.45)],
                       GOLD["dark"], 3.8, sd + 9))
    o.append(tx.dash_row(pen.pt(-tw * 0.85, by - th * 0.6), pen.pt(tw * 0.85, by - th * 0.6), 10, sd + 10, w=pen.w(2)))
    kilt = [(-tw * 0.95, by - 40), (tw * 0.95, by - 40), (tw, by + 40), (-tw, by + 40)]
    o.append(pen.shape(kilt, COBALT, 3.8, sd + 11))
    o.append(tx.masonry(*pen.pt(-tw * 0.9, by - 36), *pen.pt(tw * 0.9, by + 36), pen.l(18), sd + 12, w=pen.w(1.8), red=True))
    for side in (-1, 1):
        sh = (side * tw * 0.9, by - th * 0.85)
        lo, *_ = limb_outline([sh, (side * tw * 1.15, by - th * 0.45), (side * tw * 1.05 if side < 0 else sx - 8, by - th * 0.15)],
                              [tw * 0.42, tw * 0.36, tw * 0.3])
        o.append(pen.shape(lo, SK["base"], 3.8, sd + 13 + side))
        wx = side * tw * 1.05 if side < 0 else sx - 8
        o.append(fist(Pen(pen.s * (1.2 if k == 0 else 0.9), *pen.pt(wx, by - th * 0.18)), side < 0, SK, side, sd + 15 + side))
    hp = Pen(pen.s * 0.95, *pen.pt(0, by - th - 70))
    hp.ws = pen.ws
    o.append(DEMON_HEADS[k].draw(hp, expr(expr_name)))
    return "".join(o)


# --------------------------------------------------------------- JATAYU
JAT_HEAD = Head(W=58, top=-86, chin=60, chin_w=16, jaw_w=40, eye_dx=16, eye_rx=10, eye_ry=7, nose_y=10, nose_w=0.1, mouth_y=40,
                mouth_hw=10, brow_style="solid", brow_w=7, brow_color=CREAMS["light"], age=0.95, bags=3, folds=0, pores=16,
                ears=False, seed=8900, ink_w=4.0, mark_density=1.0)


def jatayu(pen, wings=0.0, expr_name="anger", seed=0):
    """Old vulture king. wings: 0 folded..1 spread.  Origin at feet."""
    sd = 9000 + seed
    o = []
    DARK = {"base": "#3b2a3e", "dark": "#1f1626", "light": "#6a5878"}  # ink + cobalt + madder feathers
    for side in (-1, 1):
        span = 140 + 360 * wings
        root = (side * 50, -300)
        tip = (side * span, -300 - 260 * wings + 80 * (1 - wings))
        mid = (side * (50 + span) * 0.55, -380 - 120 * wings)
        wing = [root, mid, tip]
        for f in range(6):
            t = f / 5
            fx = root[0] + (tip[0] - root[0]) * (0.35 + 0.65 * t)
            fy = root[1] + (tip[1] - root[1]) * (0.35 + 0.65 * t) + 40
            wing.append((fx + side * 10, fy + 90 - 30 * t))
        wing = wing[:3] + list(reversed(wing[3:]))
        o.append(pen.shape(wing, DARK["base"], 4.2, sd + side))
        for f in range(6):
            t = f / 5
            fx = root[0] + (tip[0] - root[0]) * (0.3 + 0.65 * t)
            fy = root[1] + (tip[1] - root[1]) * (0.3 + 0.65 * t)
            o.append(pen.stroke([(fx, fy + 10), (fx + side * 12, fy + 90 - 26 * t)], 2.6, sd + 10 + f + side * 7, color=DARK["light"]))
    # body
    body = blob(0, -200, 90, 130, sd + 20, 0.06, 14)
    o.append(pen.shape(body, DARK["base"], 4.2, sd + 20))
    o.append(tx.ticks_in(pen.p(body), 30, sd + 21, ang=1.4, ln=pen.l(12), w=pen.w(2.2), red=False))
    # legs
    for side in (-1, 1):
        o.append(pen.shape([(side * 30, -80), (side * 44, -80), (side * 46, -10), (side * 30, -10)], SK["light"], 3.4, sd + 25 + side))
        for k in range(3):
            a = math.pi / 2 + (k - 1) * 0.6
            o.append(pen.stroke([(side * 38, -8), (side * 38 + math.cos(a) * 30 * side, -8 + math.sin(a) * 10)], 3.6, sd + 27 + k))
    # cream ruff + bald neck
    ruff = blob(0, -320, 100, 46, sd + 30, 0.1, 16)
    bar = tx.barbed(pen.p(ruff), sd + 30, amp=pen.l(8), every=pen.l(12))
    o.append(fill(bar, CREAMS["light"], sd + 30, 0.3) + contour(bar, pen.w(3.4), sd + 31))
    neck = [(-22, -330), (22, -330), (26, -420), (-18, -420)]
    o.append(pen.shape(neck, SK["base"], 3.8, sd + 32))
    for k in range(4):
        o.append(pen.fine([(-16, -350 - k * 18), (0, -346 - k * 18), (18, -350 - k * 18)], 2, sd + 33 + k))
    hp = Pen(pen.s, *pen.pt(0, -470))
    hp.ws = pen.ws
    o.append(JAT_HEAD.draw(hp, expr(expr_name, mouth="neutral" if expr_name not in ("shout", "shock") else expr_name, jaw=0)))
    # hooked beak, drawn over the face
    beak = [(-14, -460), (14, -460), (26, -430), (16, -396), (4, -380), (8, -404), (-8, -420)]
    o.append(pen.shape(beak, GOLD["light"], 4.0, sd + 40))
    o.append(pen.fill([(4, -460), (14, -460), (26, -430), (16, -396), (8, -404)], GOLD["dark"], sd + 41, 0.2))
    o.append(pen.fill(ellipse_pts(2, -446, 3, 2, 6), INK, sd + 42))
    return "".join(o)


# --------------------------------------------------------------- golden deer
def deer(pen, leap=0.0, seed=0):
    sd = 9200 + seed
    G = GOLD
    o = []
    by = -170 - 60 * leap
    for i, (x, side) in enumerate([(-80, -1), (-60, 1), (70, -1), (90, 1)]):
        a = (leap * (0.8 if x < 0 else -0.8))
        tip = (x + math.sin(a) * 150, by + math.cos(a) * 150 + 20)
        lo, *_ = limb_outline([(x, by + 10), (x + math.sin(a) * 75, by + 85), tip], [26, 16, 12])
        o.append(pen.shape(lo, G["base"] if side < 0 else G["dark"], 3.6, sd + i))
        o.append(pen.fill(ellipse_pts(tip[0], tip[1] + 4, 8, 6, 8), INK, sd + 10 + i))
    body = blob(0, by - 20, 140, 62, sd + 20, 0.05, 16)
    o.append(pen.shape(body, G["base"], 4.2, sd + 20))
    o.append(pen.fill([(-140, by + 4), (140, by + 4), (120, by + 40), (-120, by + 40)], G["dark"], sd + 21, 0.2))
    r = rng(sd)
    for k in range(16):
        x, y = r.uniform(-110, 110), r.uniform(by - 60, by + 10)
        o.append(pen.shape(ellipse_pts(x, y, 7, 5, 8), CREAMS["light"], 2.0, sd + 30 + k, jitter=0.1))
        if k % 5 == 0:
            o.append(tx.sparkle(*pen.pt(x, y), pen.l(7), sd + 50 + k))
    neck = [(90, by - 40), (130, by - 50), (180, by - 170), (150, by - 180)]
    o.append(pen.shape(neck, G["base"], 4.0, sd + 60))
    head = [(150, by - 170), (200, by - 200), (250, by - 180), (256, by - 160), (190, by - 140)]
    o.append(pen.shape(head, G["base"], 4.0, sd + 61))
    o.append(pen.fill(ellipse_pts(196, by - 178, 6, 4, 8), LILAC_EYE := "#ddcbe6", sd + 62))
    o.append(pen.dot(198, by - 177, 2.8, INK, 1, sd + 63))
    o.append(pen.stroke([(188, by - 184), (198, by - 186), (206, by - 182)], 3.4, sd + 64))
    o.append(pen.dot(252, by - 168, 3.4, INK, 1, sd + 65))
    # jewelled antlers
    for side, dx in ((-1, 0), (1, 18)):
        base = (190 + dx, by - 196)
        o.append(pen.stroke([base, (180 + dx, by - 250), (196 + dx, by - 300)], 5, sd + 70 + side))
        o.append(pen.stroke([(182 + dx, by - 240), (156 + dx, by - 270)], 4, sd + 72 + side))
        o.append(pen.stroke([(190 + dx, by - 280), (220 + dx, by - 300)], 4, sd + 74 + side))
        o.append(pen.shape(ellipse_pts(196 + dx, by - 304, 6, 6, 8), MADDER, 2.4, sd + 76 + side))
    o.append(tx.sparkle(*pen.pt(198, by - 308), pen.l(10), sd + 78))
    tail = [(-136, by - 40), (-170, by - 70), (-150, by - 30)]
    o.append(pen.shape(tail, CREAMS["light"], 3.4, sd + 80))
    return "".join(o)


# --------------------------------------------------------------- props
def chariot(pen, seed=0, flame=0.0):
    """Ravana's flying chariot: gilded car on a cloud of smoke, pulled by nothing but pride."""
    sd = 9400 + seed
    o = []
    r = rng(sd)
    # cloud base
    for k in range(7):
        x = -260 + k * 86
        c = blob(x, 70 + (k % 2) * 16, 70, 44, sd + k, 0.12, 12)
        o.append(pen.shape(c, CREAMS["base"] if k % 2 else CREAMS["light"], 3.6, sd + k))
        o.append(pen.fine([(x - 30, 70), (x, 56 + 8 * flame), (x + 30, 70)], 2, sd + 10 + k))
    car = [(-300, -40), (300, -40), (330, -140), (360, -150), (340, -40), (300, 50), (-300, 50), (-330, -20)]
    o.append(pen.shape(car, GOLD["base"], 4.4, sd + 20))
    o.append(pen.fill([(40, -40), (300, -40), (340, -40), (300, 50), (40, 50)], GOLD["dark"], sd + 21, 0.3))
    for k in range(7):
        o.append(tx.medallion(*pen.pt(-240 + k * 80, 4), pen.l(18), sd + 30 + k, GOLD["light"], pen.w(2.4), 8))
    o.append(tx.dash_row(pen.pt(-290, -28), pen.pt(290, -28), 24, sd + 40, w=pen.w(2)))
    # wheels-as-ornament
    for x in (-200, 200):
        w = ellipse_pts(x, 50, 56, 56, 18)
        o.append(pen.shape(w, MADDER, 4.2, sd + 41 + x))
        for k in range(8):
            a = k * math.pi / 4
            o.append(pen.stroke([(x, 50), (x + math.cos(a) * 52, 50 + math.sin(a) * 52)], 3.2, sd + 45 + k))
        o.append(pen.shape(ellipse_pts(x, 50, 12, 12, 8), GOLD["base"], 3, sd + 55 + x))
    # canopy pole + banner
    o.append(pen.shape([(-280, -40), (-268, -40), (-268, -420), (-280, -420)], GOLD["dark"], 3.6, sd + 60))
    wv = 20 * math.sin(flame * 6)
    flag = [(-268, -420), (-190, -418 + wv * 0.5), (-110, -414 + wv), (-60, -410 + wv), (-100, -370 + wv * 0.7), (-60, -330 + wv),
            (-110, -334 + wv), (-190, -338 + wv * 0.5), (-268, -340)]
    o.append(pen.shape(flag, MADDER, 3.8, sd + 61))
    o.append(tx.dash_row(pen.pt(-256, -406), pen.pt(-90, -400 + wv), 10, sd + 63, w=pen.w(2), red=False))
    o.append(tx.sparkle(*pen.pt(-150, -120), pen.l(12), sd + 62))
    return "".join(o)


def jewel_bundle(pen, seed=0):
    sd = 9600 + seed
    o = pen.shape(blob(0, 0, 60, 40, sd, 0.1, 12), SAFFRON, 4, sd)
    o += pen.fill([(-10, -40), (60, -10), (40, 30)], GOLD["dark"], sd + 1, 0.3)
    o += tx.dash_row(pen.pt(-50, 10), pen.pt(50, 10), 8, sd + 2, w=pen.w(2))
    for k in range(4):
        a = -2.4 + k * 0.5
        x, y = 60 * math.cos(a) * 0.8, 40 * math.sin(a) - 10
        o += pen.shape(ellipse_pts(x, y, 14, 9, 10, rot=a), GOLD["base"], 3, sd + 10 + k)
        o += pen.dot(x, y, 3, MADDER, 1, sd + 20 + k)
    o += tx.sparkle(*pen.pt(-20, -30), pen.l(12), sd + 30)
    return o


def ring(pen, seed=0):
    sd = 9700 + seed
    band = ellipse_pts(0, 0, 40, 40, 20)
    inner = ellipse_pts(0, 0, 28, 28, 16)
    o = pen.fill(band, GOLD["base"], sd) + pen.fill(inner, CREAMS["base"], sd + 1)
    o += pen.contour(band, 4, sd + 2) + pen.contour(inner, 3, sd + 3)
    o += pen.shape([(-22, -36), (22, -36), (16, -64), (-16, -64)], GOLD["base"], 4, sd + 4)
    o += pen.shape(ellipse_pts(0, -54, 12, 10, 10), COBALT, 3, sd + 5)
    o += tx.sparkle(*pen.pt(-4, -58), pen.l(12), sd + 6)
    o += pen.fine([(-30, 10), (-24, 24)], 2, sd + 7)
    return o


def arrow(pen, seed=0, glow=False):
    sd = 9800 + seed
    o = pen.shape([(-300, -5), (220, -5), (220, 5), (-300, 5)], BARK["light"], 3, sd)
    o += pen.shape([(220, -16), (290, 0), (220, 16), (232, 0)], GOLD["light"] if glow else CREAMS["light"], 3.4, sd + 1)
    for k in range(2):
        o += pen.shape([(-300, 0), (-260, -24 + k * 48), (-232, -24 + k * 48), (-266, 0)], MADDER, 3, sd + 2 + k)
    if glow:
        o += tx.sparkle(*pen.pt(276, -2), pen.l(22), sd + 9)
    return o


def stone(pen, seed=0, w=120, h=80, wet=False):
    sd = 9900 + seed
    pts = blob(0, 0, w, h, sd, 0.12, 10)
    o = pen.shape(pts, STONE["base"], 4.2, sd)
    o += pen.fill([(w * 0.1, -h * 1.2), (w * 1.3, -h * 1.2), (w * 1.3, h * 1.2), (w * 0.4, h * 1.2)], STONE["dark"], sd + 1, 0.3) if False else ""
    o += pen.fill(blob(w * 0.4, h * 0.2, w * 0.5, h * 0.6, sd + 1, 0.1, 9), STONE["dark"], sd + 1)
    o += tx.crack(*pen.pt(-w * 0.5, -h * 0.4), 0.5, pen.l(w * 0.8), sd + 2, w=pen.w(2.4))
    o += tx.dots_in(pen.p(pts), 10, sd + 3, rad=1.3 * pen.ws)
    if wet:
        o += pen.stroke([(-w * 0.8, h * 0.6), (0, h * 0.9), (w * 0.8, h * 0.6)], 3, sd + 4, color=CREAMS["light"])
    return o


def torch(pen, seed=0, t=0.0):
    sd = 10000 + seed
    o = pen.shape([(-8, 0), (8, 0), (6, 160), (-6, 160)], BARK["base"], 3.4, sd)
    o += pen.shape([(-16, -10), (16, -10), (12, 14), (-12, 14)], GOLD["dark"], 3.2, sd + 1)
    o += flame(pen, 0, -14, 40, sd + 2, t)
    return o


def flame(pen, x, y, size, seed, t=0.0):
    r = rng(seed)
    wob = [math.sin(t * 9 + k) * size * 0.08 for k in range(5)]
    outer = [(x - size * 0.5, y), (x - size * 0.6 + wob[0], y - size * 0.7), (x - size * 0.2 + wob[1], y - size * 1.2),
             (x + wob[2], y - size * 1.9), (x + size * 0.25 + wob[3], y - size * 1.1), (x + size * 0.6 + wob[4], y - size * 0.6),
             (x + size * 0.5, y)]
    inner = [(x - size * 0.25, y), (x - size * 0.25 + wob[1], y - size * 0.6), (x + wob[2] * 0.5, y - size * 1.1),
             (x + size * 0.25 + wob[3] * 0.5, y - size * 0.5), (x + size * 0.25, y)]
    o = pen.shape(outer, SAFFRON, 3.4, seed)
    o += pen.fill(inner, "#fff0b0", seed + 1)
    return o
