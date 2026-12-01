"""RAVANA - huge, pear-shaped, ten crowned heads, barbed hooked moustache."""
import math

from ..ink import INK, Pen, ellipse_pts, blob, rng
from .. import texture as tx
from ..face import Head, expr
from ..hands import hand, fist
from ..rig import Part, Character
from ..palette import SKIN, GOLD, RED, CREAM, MADDER, COBALT
from .common import make_arm, crown, hoop, fold_lines, HAIR, necklace


def _moustache(pen, head, e, J):
    s = head.spec
    my, ny, mw = s["mouth_y"], s["nose_y"], s["mouth_hw"]
    c = e["corner"]
    lift = -4 if e["mouth"] in ("grin",) else 0
    drop = e["jaw"] * 0.12
    o = []
    for side in (-1, 1):
        pts = [(side * 3, ny + 15), (side * (mw * 0.6), ny + 17 + lift * 0.3), (side * (mw + 8), my - 6 + c * 0.6 + drop + lift),
               (side * (mw + 30), my - 4 + c * 0.4 + drop), (side * (mw + 46), my - 26 + c * 0.3),
               (side * (mw + 40), my - 44), (side * (mw + 30), my - 40), (side * (mw + 36), my - 28),
               (side * (mw + 24), my - 20 + c * 0.3), (side * (mw * 0.55), ny + 6), (side * 3, ny + 9)]
        if side == 1:
            pts = list(reversed(pts))
        bar = tx.barbed(pen.p(pts), s["seed"] + 700 + side, amp=pen.l(3.4), every=pen.l(5.5))
        from ..ink import fill
        o.append(fill(bar, HAIR, s["seed"] + 701 + side, 0.3))
        o.append(pen.fine([(side * 8, ny + 13), (side * (mw + 10), my - 8 + c * 0.5), (side * (mw + 34), my - 14)],
                          2.0, s["seed"] + 703 + side, color="#5a3a30") if False else "")
        # a few pale hair strands
        for k in range(3):
            y0 = ny + 12 + k * 2
            o.append(pen.stroke([(side * (8 + k * 9), y0), (side * (20 + k * 12), y0 + 3 + c * 0.2)], 1.6,
                                s["seed"] + 710 + side * 5 + k, color="#6b4a3a"))
    # barbed goatee rides the jaw
    gb = J([(-14, my + 14), (0, my + 12), (14, my + 14), (12, s["chin"] + 18), (0, s["chin"] + 34), (-12, s["chin"] + 18)])
    from ..ink import fill
    bar = tx.barbed(pen.p(gb), s["seed"] + 720, amp=pen.l(3.2), every=pen.l(5.5))
    o.append(fill(bar, HAIR, s["seed"] + 721, 0.3))
    return "".join(o)


def _crown_main(pen, head, e):
    s = head.spec
    return crown(pen, 0, s["top"] + 62, s["W"] * 0.86, 170, s["seed"] + 800)


def _hair_back(pen, head, e):
    s = head.spec
    W = s["W"]
    pts = [(-W * 1.02, -40), (-W * 1.12, 30), (-W * 0.98, 70), (-W * 0.7, 40), (W * 0.7, 40), (W * 0.98, 70), (W * 1.12, 30),
           (W * 1.02, -40), (W * 0.6, s["top"] + 20), (-W * 0.6, s["top"] + 20)]
    o = pen.shape(pts, HAIR, 4.0, s["seed"] + 820)
    for k in range(7):
        x = -W * 1.05 + k * 8
        o += pen.stroke([(x, -30 + k * 6), (x - 4, 30 + k * 5)], 1.8, s["seed"] + 830 + k, color="#5a3a30")
        o += pen.stroke([(-x, -30 + k * 6), (-x + 4, 30 + k * 5)], 1.8, s["seed"] + 840 + k, color="#5a3a30")
    return o


def _earring(pen, head, e):
    s = head.spec
    W = s["W"]
    y = s["eye_y"] + s["ear_y"] + 26
    return hoop(pen, -W * 1.06, y, 14, s["seed"] + 850) + hoop(pen, W * 1.06, y, 14, s["seed"] + 852)


def ravana_head(seed=11, small=False):
    kw = dict(W=118, top=-140, chin=116, chin_w=34, jaw_w=96, cheek_y=24, jowl=22, lump=0.06, double_chin=28,
              eye_y=-8, eye_dx=30, eye_rx=14, eye_ry=8.6, bags=3, nose_y=36, nose_w=19, nose_bulb=1.25, nose_len=1.1,
              mouth_y=70, mouth_hw=24, brow_y=-28, brow_style="solid", brow_w=11, age=0.85, folds=1.3, pores=26,
              stubble=80, ear_pointed=False, skin=SKIN, facial_hair=_moustache, headgear=_crown_main,
              hair_back=_hair_back, earring=_earring, seed=seed, lash_w=5.6)
    if small:
        kw.update(stubble=40, pores=10, mark_density=0.6, bags=2)
    return Head(**kw)


HEAD = ravana_head()
SIDE_SEEDS = [21, 22, 23, 24, 25, 26, 27, 28, 29]
SIDE_HEADS = [ravana_head(s, small=True) for s in SIDE_SEEDS]
# offsets (x, y) of the nine extra heads relative to the neck, back to front order
SIDE_POS = [(-395, -122), (395, -122), (-300, -146), (300, -146), (-205, -166), (205, -166), (-112, -186), (112, -186), (470, -98)]
SIDE_POS = [(-440, -140), (-345, -176), (-250, -204), (-150, -226), (150, -226), (250, -204), (345, -176), (440, -140), (520, -100)]
MIX = ["smug", "anger", "neutral", "joy", "smug", "anger", "sleep", "neutral", "joy"]


def draw_head(pen, var):
    e = expr(var or "neutral")
    k = 1.32
    p = Pen(pen.s * k, pen.ox, pen.oy - 150 * pen.s)
    p.ws = pen.ws * 1.04
    return HEAD.draw(p, e)


def draw_side_heads(pen, var):
    """var: an expression name for all heads, 'mix' for ten opinions; optional
    '|m<i>' removes head i, '|g<x>' regrows it at scale x (0..1)."""
    var = var or "mix"
    bits = var.split("|")
    base = bits[0]
    missing, grow = None, None
    for b in bits[1:]:
        if b.startswith("m"):
            missing = int(b[1:])
        if b.startswith("g"):
            grow = float(b[1:])
    o = []
    order = [0, 7, 1, 6, 2, 5, 3, 4, 8]
    for i in order:
        x, y = SIDE_POS[i]
        name = MIX[i] if base == "mix" else base
        if base == "shock" and i % 3 == 1:
            name = "fear"
        sc = 0.66
        if i == missing:
            if grow is None or grow <= 0.02:
                # a smoking stump of a neck
                o.append(pen.shape([(x - 22, y + 74), (x + 22, y + 74), (x + 18, y + 40), (x - 18, y + 40)], SKIN["dark"], 3.2, 3500 + i))
                continue
            sc *= grow
        p = Pen(pen.s * sc, pen.ox + x * pen.s, pen.oy + (y - 20 + (1 - sc / 0.66) * 60) * pen.s)
        p.ws = pen.ws * 0.92
        o.append(SIDE_HEADS[i].draw(p, expr(name, gaze=((2.5 if x < 0 else -2.5), 0) if name in ("neutral", "anger") else expr(name)["gaze"])))
    return "".join(o)


def draw_small_head(i, name):
    def d(pen):
        p = Pen(pen.s * 0.66, pen.ox, pen.oy)
        p.ws = pen.ws * 0.92
        return SIDE_HEADS[i].draw(p, expr(name))
    return d


SK = SKIN
BODY_PTS = [(-150, -410), (-200, -330), (-246, -200), (-262, -90), (-224, 0), (-226, 120), (-244, 232), (-120, 246),
            (0, 238), (120, 246), (244, 232), (226, 120), (224, 0), (262, -90), (246, -200), (200, -330), (150, -410)]


def draw_body(pen, var):
    o = []
    sd = 3000
    # feet: curled gold slippers
    for side in (-1, 1):
        fp = [(side * 40, 222), (side * 120, 220), (side * 150, 238), (side * 172, 226), (side * 168, 250), (side * 120, 262),
              (side * 40, 260)]
        o.append(pen.shape(fp, GOLD["base"], 4.0, sd + side))
        o.append(pen.fill([(side * 40, 246), (side * 130, 248), (side * 120, 262), (side * 40, 260)], GOLD["dark"], sd + 3 + side, 0.2))
    # robe
    o.append(pen.fill(BODY_PTS, RED["base"], sd + 10))
    # brocade: medallions + scrolls in a staggered grid, then the shadow
    pat = []
    r = rng(sd)
    for row in range(8):
        for col in range(-4, 5):
            x = col * 58 + (29 if row % 2 else 0)
            y = -380 + row * 80
            if abs(x) > 190 + (row * 8 if row > 4 else 0):
                continue
            pat.append(tx.medallion(*pen.pt(x, y), pen.l(13), sd + 20 + row * 10 + col, GOLD["base"], pen.w(2.2), 6))
            pat.append(tx.scroll(*pen.pt(x + 29, y + 40), pen.l(9), sd + 200 + row * 10 + col, w=pen.w(2.0),
                                 flip=1 if col % 2 else -1, color=GOLD["dark"]))
    from ..ink import fill, fmt, jitter_closed
    from ..face import uid
    cid = uid("rb")
    P = pen.p(BODY_PTS)
    shadow = pen.fill([(40, -430), (300, -430), (300, 270), (150, 270), (90, 0)], RED["dark"], sd + 30, 0.3)
    hi = pen.fill([(-200, -300), (-120, -380), (-150, -120), (-206, -60)], RED["light"], sd + 31, 0.5)
    folds = fold_lines(pen, [[(-170, 40), (-160, 140), (-176, 228)], [(-60, 60), (-50, 150), (-64, 236)],
                             [(70, 70), (78, 160), (64, 236)], [(160, 40), (168, 150), (156, 226)],
                             [(-120, -200), (-150, -110)], [(130, -210), (160, -120)]], sd + 40, 2.6)
    o.append(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath>'
             f'<g clip-path="url(#{cid})">{hi}{"".join(pat)}{shadow}{folds}</g>')
    o.append(pen.contour(BODY_PTS, 4.6, sd + 50))
    # belly sash + belt
    belt = [(-246, -64), (246, -64), (230, -22), (-230, -22)]
    o.append(pen.shape(belt, GOLD["base"], 4.2, sd + 60))
    o.append(pen.fill([(60, -64), (246, -64), (230, -22), (60, -22)], GOLD["dark"], sd + 61, 0.2))
    o.append(tx.medallion(*pen.pt(0, -45), pen.l(26), sd + 62, GOLD["light"], pen.w(3)))
    o.append(tx.sparkle(*pen.pt(-8, -52), pen.l(9), sd + 63))
    o.append(tx.dash_row(pen.pt(-200, -58), pen.pt(-40, -58), 9, sd + 64, w=pen.w(2)))
    # sash tail
    tail = [(-40, -30), (0, -30), (20, 90), (-6, 150), (-30, 96)]
    o.append(pen.shape(tail, GOLD["base"], 4.0, sd + 65))
    o.append(tx.dash_row(pen.pt(-18, 0), pen.pt(-8, 120), 6, sd + 66, w=pen.w(2)))
    # armoured collar
    collar = [(-172, -418), (172, -418), (186, -376), (130, -318), (0, -294), (-130, -318), (-186, -376)]
    o.append(pen.shape(collar, GOLD["base"], 4.4, sd + 70))
    o.append(pen.fill([(40, -418), (172, -418), (186, -376), (130, -318), (40, -300)], GOLD["dark"], sd + 71, 0.2))
    for k in range(5):
        x = -120 + k * 60
        y = -372 + abs(x) * 0.18
        o.append(tx.medallion(*pen.pt(x, y), pen.l(15), sd + 72 + k, GOLD["light"], pen.w(2.4), 8))
    o.append(tx.dash_row(pen.pt(-150, -330), pen.pt(150, -330), 14, sd + 80, w=pen.w(2), sag=pen.l(30)))
    o.append(pen.shape(ellipse_pts(0, -320, 11, 14, 10), MADDER, 3.0, sd + 81))
    o.append(tx.sparkle(*pen.pt(-3, -326), pen.l(7), sd + 82))
    return "".join(o)


def draw_neck(pen, var):
    pts = [(-62, 0), (-58, -70), (58, -70), (62, 0)]
    o = pen.fill(pts, SK["base"], 3100)
    o += pen.fill([(10, -70), (58, -70), (62, 0), (20, 0)], SK["dark"], 3101, 0.2)
    o += pen.fill([(-58, -60), (58, -60), (40, -40), (-40, -40)], SK["dark"], 3102, 0.2)
    return o


arm_kw = dict(skin=SK, ink_w=4.4, band=True, bangles=3, muscle=10)
L_ARM, L_ATT = make_arm(130, 122, [86, 82, 66, 58, 46], seed=3200, light=1, **arm_kw)
R_ARM, R_ATT = make_arm(130, 122, [86, 82, 66, 58, 46], seed=3300, light=1, **arm_kw)


def hand_draw(side, lit):
    def d(pen, var):
        v = var or "relaxed"
        if v == "fist":
            return fist(pen, lit, SK, side, 3400 + side, ring=True, scale=1.7)
        if v == "point":
            return fist(pen, lit, SK, side, 3400 + side, ring=True, scale=1.7, point=True)
        return hand(pen, v, lit, SK, side, 3400 + side, ring=True, scale=1.7, back=(v == "relaxed"))
    return d


def draw_sword(pen, var):
    from ..fx import sword
    return sword(1)[0](pen)


def build():
    parts = [
        Part("sword", draw_sword, (-60, -380, 80, 130), parent="hand_r", attach=(10, 60), z=3.5),
        Part("body", draw_body, (-260, -440, 260, 270), z=0),
        Part("neck", draw_neck, (-70, -80, 70, 10), parent="body", attach=(0, -400), z=-1),
        Part("heads", draw_side_heads, (-660, -520, 680, 120), parent="neck", attach=(0, -40), z=-3),
        Part("head", draw_head, (-260, -560, 260, 80), parent="neck", attach=(0, -30), z=5),
        Part("arm_l", L_ARM, (-200, -60, 200, 300), parent="body", attach=(-182, -372), z=2),
        Part("arm_r", R_ARM, (-200, -60, 200, 300), parent="body", attach=(182, -372), z=2),
        Part("hand_l", hand_draw(-1, True), (-100, -20, 100, 170), parent="arm_l", attach_fn=L_ATT, z=3),
        Part("hand_r", hand_draw(1, False), (-100, -20, 100, 170), parent="arm_r", attach_fn=R_ATT, z=3),
    ]
    pose = {"rot": {"arm_l": 14, "arm_r": -14}, "var": {"arm_l": -20, "arm_r": 20, "head": "neutral",
                                                       "heads": "mix", "hand_l": "relaxed", "hand_r": "relaxed"}, "hide": ("sword",)}
    return Character("Ravana", parts, pose)
