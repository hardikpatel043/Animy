"""Shot list as code.  Every shot is staged from its script clause: subject,
expression, body action and camera move; frame(t) builds the Scene for local
time t (seconds) of a shot of duration d."""
import math
from dataclasses import dataclass
from typing import Callable

from animy.compositor import Scene, Cam, Actor, Sprite
from animy import fx
from animy.anim import keys, step, face, spring, ease, ease_in, ease_out, lerp, breathe, wobble, clamp
from animy.cast import rama, sita, hanuman, ravana, vibhishana, extras as X
from animy.cast.rama import hand_draw as rama_hand
from animy.cast.hanuman import draw_tail
from . import script as SC

RA = rama.build()
SI = sita.build()
HA = hanuman.build()
RV = ravana.build()
VI = vibhishana.build()

FPS = 30


# ------------------------------------------------------------- sprite kits
def monkey(k, ex="joy", arm=0.0, x=0, y=0, scale=1.0, z=0.0, flip=False, sy=1.0, depth=1.0):
    key = f"monkey{k}|{ex}|{arm:.2f}"
    return Sprite(key, lambda pen: X.monkey(pen, k, ex, 0.0, arm), (-280, -640, 320, 40), x, y, scale, 0, z, depth, flip, sy)


def demon(k, ex="anger", x=0, y=0, scale=1.0, z=0.0, flip=False, sy=1.0, rot=0.0, depth=1.0):
    return Sprite(f"demon{k}|{ex}", lambda pen: X.demon(pen, k, ex), (-260, -900, 320, 40), x, y, scale, rot, z, depth, flip, sy)


def jatayu(wings, ex, x, y, scale, rot=0.0, z=0.0, flip=False):
    w = round(wings * 4) / 4
    return Sprite(f"jat|{w}|{ex}", lambda pen: X.jatayu(pen, w, ex), (-580, -840, 580, 60), x, y, scale, rot, z, 1.0, flip)


def deer(leap, x, y, scale, z=0.0, flip=False, rot=0.0):
    l = round(leap * 4) / 4
    return Sprite(f"deer|{l}", lambda pen: X.deer(pen, l), (-200, -620, 300, 30), x, y, scale, rot, z, 1.0, flip)


def chariot(x, y, scale, z=0.0, ph=0.0):
    p = round((ph % 1) * 6) / 6
    return Sprite(f"char|{p}", lambda pen: X.chariot(pen, 0, p), (-380, -460, 400, 150), x, y, scale, 0, z)


def prop(name, fn, box, x, y, scale=1.0, rot=0.0, z=0.0, depth=1.0, alpha=1.0, flip=False):
    return Sprite(name, fn, box, x, y, scale, rot, z, depth, flip, 1.0, alpha)


def jewels(x, y, s=1.0, rot=0.0, z=0.0):
    return prop("jewels", lambda pen: X.jewel_bundle(pen), (-90, -90, 90, 70), x, y, s, rot, z)


def ring(x, y, s=1.0, rot=0.0, z=0.0):
    return prop("ring", lambda pen: X.ring(pen), (-60, -90, 60, 60), x, y, s, rot, z)


def arrow(x, y, s=1.0, rot=0.0, z=0.0, glow=False):
    return prop(f"arrow{glow}", lambda pen: X.arrow(pen, 0, glow), (-320, -40, 320, 40), x, y, s, rot, z)


def stone(seed, x, y, s=1.0, rot=0.0, z=0.0):
    return prop(f"stone{seed}", lambda pen: X.stone(pen, seed, 120, 70), (-150, -100, 150, 100), x, y, s, rot, z)


def torch(x, y, s=1.0, ph=0.0, z=0.0, rot=0.0):
    p = round((ph % 1) * 8) / 8
    return prop(f"torch|{p}", lambda pen: X.torch(pen, 0, p * 6), (-50, -130, 50, 180), x, y, s, rot, z)


def small_head(i, ex, x, y, s, rot, z):
    return prop(f"rvhead{i}|{ex}", ravana.draw_small_head(i, ex), (-200, -320, 200, 160), x, y, s, rot, z)


def S(df, x, y, s=1.0, rot=0.0, z=0.0, depth=1.0, alpha=1.0, flip=False, screen=False):
    return fx.spr(df, x, y, s, rot, z, depth, flip, alpha, screen)


# ------------------------------------------------------------- shot model
@dataclass
class Shot:
    n: int
    clause: str
    start: tuple          # (line, token) of the first word
    set: str
    framing: str          # CU / MCU / MED / WIDE / INSERT / 2-SHOT / OTS
    subject: str
    expression: str
    action: str
    camera: str
    reaction: str         # visible second-character reaction ('' if none)
    frame: Callable       # frame(t, d) -> Scene
    rep: float = 0.6      # representative still (fraction of shot)
    whip_in: bool = False  # location change -> zoom/blur whip
    t0: float = 0.0
    t1: float = 0.0


def whip(scene, t, d, whip_in, whip_out, dir_in=(1, 0), dir_out=(1, 0)):
    """Bridge location changes: 5-frame blur-whip on both sides of the cut."""
    w = 5 / FPS
    if whip_in and t < w:
        k = 1 - t / w
        scene.whip = max(scene.whip, k)
        scene.whip_dir = dir_in
        scene.cam.zoom *= 1 + 0.35 * k
        scene.cam.x += 260 * k * dir_in[0]
    if whip_out and t > d - w:
        k = (t - (d - w)) / w
        scene.whip = max(scene.whip, k)
        scene.whip_dir = dir_out
        scene.cam.zoom *= 1 + 0.35 * k
        scene.cam.x -= 260 * k * dir_out[0]
    return scene


def rama_pose(**kw):
    return kw


# =================================================================== shots
def f01(t, d):
    # Ravana's chariot tears across the sky with Sita clamped under his arm.
    u = t / d
    cx = lerp(560, 860, ease(u))
    cy = 1350 + wobble(t, 8, 0.6)
    zoom = keys(t, [(0, 1.0), (d * 0.62, 1.32)], freq=1.2, damp=5)
    camx = lerp(620, 820, ease(u)) + (90 if t > d * 0.62 else 0) * spring(t - d * 0.62)
    cam = Cam(camx, keys(t, [(0, 1250), (d * 0.62, 1330)]), zoom)
    hr = face(t, [(0, "smug"), (0.5, "joy"), (1.1, "smug"), (1.7, "joy"), (2.4, "smug")], 1)
    hs = step(t, [(0, "fear"), (0.6, "shout"), (1.2, "fear"), (1.9, "shock"), (2.5, "anger")])
    flail = math.sin(t * 9)
    items = [
        Actor(RV, {"var": {"head": hr, "heads": step(t, [(0, "mix"), (1.4, "joy"), (2.2, "mix")]), "arm_r": 70, "arm_l": -30},
                   "rot": {"arm_r": -60, "arm_l": 24, "head": wobble(t, 3, 1.1)}}, cx - 60, cy - 120, 0.62, z=1, sy=breathe(t, 0.9, 0.02)),
        Actor(SI, {"var": {"head": hs, "arm_l": -80 + 30 * flail, "arm_r": 60, "braid": 40 * math.sin(t * 7)},
                   "rot": {"arm_l": 140 + 25 * flail, "arm_r": -150 - 20 * flail, "braid": 30 + 10 * math.sin(t * 6), "head": 14 * flail}},
              cx + 170, cy - 60, 0.5, rot=-22 + 6 * flail, z=2.5),
        chariot(cx, cy + 40, 0.8, z=2, ph=t),
        S(fx.speedlines(11, math.pi, 12, 600), cx - 600, cy - 100, 1.0, z=0.5, alpha=0.8),
        S(fx.birds(3, t * 2), 360 - t * 60, 700, 1.2, depth=0.4, z=-1),
        S(fx.puff(12, (t * 1.5) % 1, 90), cx - 420, cy + 90, 1.0, z=1.8),
    ]
    return Scene("sky", cam, items, set_kw={"t": 0.0})


def f02(t, d):
    # Insert: Sita rips the necklace off and throws the bundle; camera tilts after it.
    u = t / d
    rip = 0.9
    cam = Cam(760, keys(t, [(0, 980), (rip + 0.2, 1320)], freq=0.8, damp=3), 1.55)
    hs = step(t, [(0, "resolve"), (0.45, "anger"), (rip, "resolve"), (1.6, "grief")])
    arm_up = t < rip
    pose = {"var": {"head": hs, "arm_l": -120 if arm_up else -10, "arm_r": 120 if arm_up else -20,
                    "hand_l": "fist" if arm_up else "spread", "hand_r": "fist" if arm_up else "spread", "braid": 30 * math.sin(t * 6)},
            "rot": {"arm_l": keys(t, [(0, 150), (rip, 60)]), "arm_r": keys(t, [(0, -150), (rip, -60)]), "braid": 20}}
    items = [Actor(SI, pose, 760, 1560, 1.05, z=1, rot=-4)]
    if t >= rip:
        k = t - rip
        for i in range(4):
            items.append(jewels(760 + (i - 1.5) * 80 + 120 * k * (i - 1.5), 1100 + 520 * k * k + 200 * k + i * 30, 0.9 - 0.1 * i,
                                rot=200 * k * (1 if i % 2 else -1), z=3))
        items.append(S(fx.puff(21, min(1, k * 2), 40, "#fff0b0"), 760, 1300, 1.0, z=2.5, alpha=0.8))
    else:
        items.append(jewels(700, 1060 + 6 * math.sin(t * 30), 0.8, z=3))
    return Scene("sky", cam, items, defocus=5.0)


def f03(t, d):
    # Jatayu swoops in; Ravana's heads jolt in shock.
    u = t / d
    jx = lerp(1260, 900, ease_out(u * 1.3))
    jy = lerp(700, 1050, ease_out(u * 1.3))
    cam = Cam(lerp(820, 860, u), lerp(1120, 1200, u), 1.15)
    ex = step(t, [(0, "anger"), (0.5, "shout")])
    items = [
        chariot(560, 1520, 0.7, z=2, ph=t),
        Actor(RV, {"var": {"head": step(t, [(0, "smug"), (0.35, "shock")]), "heads": step(t, [(0, "mix"), (0.35, "shock")]),
                           "arm_r": 40, "arm_l": -40},
                   "rot": {"arm_r": keys(t, [(0, -20), (0.35, -120)]), "arm_l": keys(t, [(0, 20), (0.35, 110)]),
                           "head": keys(t, [(0, 0), (0.35, -12)])}},
              500, 1420 - 30 * spring(t - 0.35), 0.55, z=1, rot=keys(t, [(0, 0), (0.35, -8)])),
        jatayu(1.0, ex, jx, jy, 0.75, rot=-18 + wobble(t, 6, 2), z=3),
        S(fx.speedlines(31, math.radians(140), 10, 500), jx + 200, jy - 300, 1.0, z=2.5, alpha=0.9),
    ]
    return Scene("sky", cam, items)


def f04(t, d):
    # CU Ravana: anger, sword slash; feathers burst; Jatayu tumbles away behind.
    hit = 0.42
    cam = Cam(700, 1200, keys(t, [(0, 1.7), (hit, 1.85)]), shake=(14 * math.exp(-8 * max(0, t - hit)) * math.sin(t * 70) if t > hit else 0, 0))
    arm = keys(t, [(0, -165), (hit, -20)], freq=2.2, damp=6)
    items = [
        Actor(RV, {"var": {"head": step(t, [(0, "anger"), (hit, "shout"), (hit + 0.5, "smug")]), "heads": "anger", "arm_r": 30,
                           "hand_r": "fist"},
                   "rot": {"arm_r": arm, "sword": 0, "head": keys(t, [(0, -6), (hit, 8)])}, "hide": ()},
              620, 1820, 1.0, z=2, sy=breathe(t, 1.4, 0.025)),
    ]
    if t > hit:
        k = t - hit
        items.append(jatayu(0.0, "shock", 1000 + 80 * k, 900 + 900 * k * k, 0.5, rot=200 * k, z=1))
        items.append(S(fx.feathers(41, min(1, k * 1.4), 9, 360), 860, 1000, 1.0, z=3))
    else:
        items.append(jatayu(1.0, "shout", 1020, 880, 0.55, rot=-10, z=1))
    return Scene("sky", cam, items, defocus=3.0, flash=max(0, 1 - (t - hit) * 8) if t > hit else 0)


def f05(t, d):
    # CU Sita: grief, looking down at the forest falling away; whip out.
    cam = Cam(770, 1010, lerp(2.5, 2.7, t / d))
    items = [Actor(SI, {"var": {"head": face(t, [(0, "grief"), (0.5, "grief")], 2), "braid": 40 * math.sin(t * 5)},
                        "rot": {"head": 8 + wobble(t, 2, 0.8), "braid": 30 + 8 * math.sin(t * 5)}},
                   760, 1560, 1.15, z=1, sy=breathe(t, 0.5, 0.02))]
    items.append(S(fx.speedlines(51, -math.pi / 2, 8, 700), 760, 1400, 1.0, z=0.5, alpha=0.6))
    sc = Scene("sky", cam, items, defocus=6.0)
    return whip(sc, t, d, False, True)


def f06(t, d):
    # Rama at the hermitage: calm, then resolve; birds overhead, camera drift and push.
    cam = Cam(lerp(640, 700, t / d), 1420, lerp(1.25, 1.4, ease(t / d)))
    hx = face(t, [(0, "calm"), (0.8, "joy"), (1.5, "calm"), (2.2, "resolve")], 3)
    items = [
        Actor(RA, {"var": {"head": hx, "arm_r": keys(t, [(0, 10), (1.0, 60)])}, "rot": {"head": wobble(t, 2, 0.5),
                                                                                      "arm_r": keys(t, [(0, -8), (1.0, -30)])}},
              560, 1700, 0.62, z=1, sy=breathe(t)),
        S(fx.birds(61, t * 2.2), 460 + t * 70, 760, 1.0, depth=0.5),
        S(fx.birds(62, t * 2.0 + 0.3), 1000 + t * 50, 900, 0.8, depth=0.5),
    ]
    return whip(Scene("hermitage", cam, items), t, d, True, False)


def f07(t, d):
    # Wide: the golden deer bounds past; Rama turns and runs after it; Sita points from the door.
    u = t / d
    dxp = lerp(200, 1250, u)
    leap = abs(math.sin(t * 5))
    turn = 0.7
    rx = 600 if t < turn else lerp(600, 980, ease_in((t - turn) / (d - turn)))
    items = [
        Actor(SI, {"var": {"head": step(t, [(0, "joy"), (1.0, "calm")]), "arm_r": 0}, "rot": {"arm_r": keys(t, [(0, -10), (0.3, -100)])}},
              880, 1830, 0.36, z=0.5, sy=breathe(t)),
        Actor(RA, {"var": {"body": "stride" if t > turn else None, "head": step(t, [(0, "calm"), (0.4, "shock"), (turn, "resolve")]),
                           "arm_r": 40}, "rot": {"arm_r": keys(t, [(0, -8), (turn, -50)])}},
              rx, 1880 - (abs(math.sin(t * 9)) * 18 if t > turn else 0), 0.46, flip=t > turn, z=1),
        deer(leap, dxp, 2330 - 90 * leap, 1.0, z=2, rot=-8 * leap),
    ]
    cam = Cam(lerp(600, 860, ease(u)), 1800, 1.12)
    return Scene("hermitage", cam, items)


def f08(t, d):
    # Reveal punch-in: the deer's face pops into a grinning demon.
    pop = 0.7
    cam = Cam(760, 1320, keys(t, [(0, 1.5), (pop, 1.95)], freq=1.6))
    items = []
    if t < pop:
        items.append(deer(0.0, 600, 1700, 1.3, z=1))
    else:
        items.append(demon(1, step(t, [(pop, "smug"), (pop + 0.5, "joy")]), 760, 2050 + 30 * spring(t - pop), 1.05, z=1,
                           sy=breathe(t, 1.2, 0.02)))
    if pop - 0.05 < t < pop + 0.6:
        items.append(S(fx.puff(81, (t - pop + 0.05) / 0.65, 220), 760, 1250, 1.0, z=3))
    return Scene("hermitage", cam, items, defocus=6.0, flash=0.6 if abs(t - pop) < 0.04 else 0)


def f09(t, d):
    # CU Rama: resolve -> anger; his fist rises into frame and clenches.
    cam = Cam(720, 1140, lerp(1.75, 2.0, ease(t / d)))
    clench = 0.8
    hx = face(t, [(0, "grief"), (0.4, "resolve"), (clench, "anger"), (1.5, "resolve")], 4)
    items = [Actor(RA, {"var": {"head": hx, "arm_r": 150, "hand_r": "open" if t < clench else "fist", "hand_l": "grip"},
                        "rot": {"arm_r": keys(t, [(0, -10), (0.25, -40)]), "head": keys(t, [(0, 0), (clench, -5)])},
                        "hide": ("bow",)},
                   720, 1700, 1.0, z=1, sy=breathe(t, 0.6, 0.02))]
    return Scene("hermitage", cam, items, defocus=7.0)


def f10(t, d):
    # Lanka at night: Ravana laughs, arms flung up, guards cheer at his feet.
    cam = Cam(720, keys(t, [(0, 1500), (0.2, 1380)], freq=1, damp=4), lerp(1.05, 1.2, t / d))
    laugh = math.sin(t * 14)
    items = [
        Actor(RV, {"var": {"head": step(t, [(0, "joy"), (0.6, "smug"), (1.2, "joy"), (1.8, "smug")]),
                           "heads": step(t, [(0, "joy"), (0.8, "mix"), (1.6, "joy")]), "arm_l": -60, "arm_r": 60},
                   "rot": {"arm_l": keys(t, [(0, 40), (0.3, 150)]), "arm_r": keys(t, [(0, -40), (0.3, -150)]), "head": 4 * laugh}},
              720, 1720 + 6 * laugh, 0.78, z=1, sy=1 + 0.02 * laugh),
        demon(0, step(t, [(0, "joy"), (0.7, "smug"), (1.4, "joy")]), 280, 2200 + 10 * abs(math.sin(t * 8)), 0.55, z=2),
        demon(1, step(t, [(0, "smug"), (0.5, "joy")]), 1180, 2210 + 10 * abs(math.cos(t * 8)), 0.5, z=2, flip=True),
        S(fx.flame(91, t * 2.0, 60), 140, 1500, 1.0, z=0.5),
        S(fx.flame(92, t * 2.0 + 0.5, 60), 1300, 1500, 1.0, z=0.5),
    ]
    return whip(Scene("lanka", cam, items, set_kw={"t": 0.0}), t, d, True, True)


def f11(t, d):
    # The shore: Rama tiny on the sand; the camera creeps toward the far glint of Lanka.
    u = t / d
    cam = Cam(lerp(820, 960, ease(u)), lerp(1500, 1180, ease(u)), lerp(1.0, 1.45, ease(u)))
    items = [Actor(RA, {"var": {"head": face(t, [(0, "resolve")], 5)}, "rot": {"head": 6}}, 520, 1980, 0.38, z=1, sy=breathe(t)),
             S(fx.birds(111, t * 2), 900 + 30 * t, 900, 0.7, depth=0.45)]
    return whip(Scene("shore", cam, items), t, d, True, False)


def f12(t, d):
    # Monkeys pop up behind the rocks, cheering; Rama turns, startled then glad.
    pops = [0.15, 0.3, 0.42, 0.55, 0.7]
    items = [Actor(RA, {"var": {"head": step(t, [(0, "resolve"), (0.3, "shock"), (0.9, "joy")]), "arm_l": -40},
                        "rot": {"head": keys(t, [(0, 0), (0.3, -10)])}}, 820, 1880, 0.5, z=2, flip=True, sy=breathe(t))]
    spots = [(260, 2150, 0, 0.7), (470, 2210, 1, 0.75), (1180, 2160, 2, 0.7), (640, 2260, 0, 0.62), (1020, 2240, 1, 0.8)]
    for i, (x, y, k, s) in enumerate(spots):
        if t > pops[i]:
            up = spring(t - pops[i], 2.4, 6, 0.4)
            ex = ["joy", "shock", "joy", "smug", "joy"][(i + int(t * 2.5)) % 5]
            items.append(monkey(k, ex, arm=0.6 + 0.4 * math.sin(t * 6 + i), x=x, y=y + 260 * (1 - up), scale=s,
                                z=1 + i * 0.1, flip=i % 2 == 1, sy=breathe(t, 2, 0.03, i)))
    cam = Cam(720, 1900, keys(t, [(0, 1.0), (0.35, 1.12)]))
    return Scene("shore", cam, items)


def f13(t, d):
    # Insert: a fat old monkey holds Sita's jewels up high; Rama's blue hand reaches in.
    cam = Cam(720, 1250, lerp(1.0, 1.12, t / d))
    lift = ease_out(t / 0.5)
    items = [monkey(1, face(t, [(0, "joy"), (0.6, "smug")], 21), 1.0, 520, 2650 - 120 * lift, 2.1, z=1),
             jewels(700, 1150 - 120 * lift + 6 * math.sin(t * 5), 3.6, rot=wobble(t, 4, 1), z=2),
             prop("ramahand", lambda pen: rama_hand(1, True)(pen, "open"), (-80, -30, 80, 130), lerp(1060, 960, ease(t / d)),
                  lerp(420, 700, ease_out(t / d)), 4.0, rot=150, z=3)]
    items.append(S(fx.puff(131, (t * 0.8) % 1, 50, "#fff0b0"), 720, 1060, 1.0, z=2.5, alpha=0.6))
    return Scene("shore", cam, items, defocus=8.0)


def f14(t, d):
    # Hanuman, hero pose: grin, chest out, crouches for the jump.
    crouch = d * 0.7
    cam = Cam(720, 1500, lerp(1.25, 1.4, ease(t / d)))
    items = [
        Actor(HA, {"var": {"head": face(t, [(0, "joy"), (0.6, "smug"), (crouch, "anger")], 6), "arm_r": 120, "arm_l": -30},
                   "rot": {"arm_r": -20, "arm_l": 22, "tail": 10 * math.sin(t * 3), "mace": 140}},
              720, 1900 + (40 * ease((t - crouch) / 0.2) if t > crouch else 0), 0.7, z=2,
              sy=(1 - 0.1 * ease((t - crouch) / 0.2)) if t > crouch else breathe(t, 0.5, 0.02)),
        monkey(0, step(t, [(0, "joy"), (0.5, "shock")]), 0.8, 280, 2300, 0.55, z=3),
        monkey(2, step(t, [(0, "shock"), (0.6, "joy")]), 0.5, 1180, 2320, 0.55, z=3, flip=True),
    ]
    return Scene("shore", cam, items)


def f15(t, d):
    # Wide over the sea: Hanuman arcs across the sky toward Lanka.
    u = t / d
    x = lerp(300, 1180, u)
    y = 1700 - 700 * math.sin(math.pi * clamp(u * 0.9 + 0.05))
    cam = Cam(lerp(560, 880, u), lerp(1450, 1250, u), 1.1)
    items = [Actor(HA, {"var": {"body": "leap", "head": step(t, [(0, "joy"), (0.8, "smug")]), "arm_r": 0, "arm_l": 0},
                        "rot": {"arm_r": -160, "arm_l": 30, "tail": -40, "mace": 120}},
                   x, y, 0.72, rot=lerp(-30, 25, u), z=2),
             S(fx.speedlines(151, math.radians(160), 8, 400), x - 300, y + 120, 1.0, z=1, alpha=0.8)]
    return Scene("shore", cam, items)


def f16(t, d):
    # Ashoka garden: Sita grieving under the tree; Hanuman drops into view upside-down by his tail.
    drop = 0.4
    hy = keys(t, [(0, 600), (drop, 1300)], freq=1.8, damp=4)
    cam = Cam(820, 1480, lerp(1.12, 1.25, t / d))
    items = [
        Actor(SI, {"var": {"head": face(t, [(0, "grief"), (drop + 0.15, "shock"), (1.2, "fear")], 7), "arm_l": -20, "arm_r": 20},
                   "rot": {"head": keys(t, [(0, 10), (drop + 0.15, -6)])}}, 1010, 1820, 0.55, z=1, sy=breathe(t)),
        Actor(HA, {"var": {"head": step(t, [(0, "joy"), (0.9, "smug")]), "arm_l": -20, "arm_r": 20},
                   "rot": {"arm_l": 160, "arm_r": -160, "tail": 0}, "hide": ("mace",)},
              740, hy, 0.42, rot=180 + wobble(t, 5, 0.9), z=2),
    ]
    return whip(Scene("garden", cam, items), t, d, True, False)


def f17(t, d):
    # Close two-shot: Hanuman holds up Rama's ring; Sita gasps, then lights up.
    cam = Cam(720, 1100, lerp(1.5, 1.62, t / d))
    items = [
        Actor(SI, {"var": {"head": face(t, [(0, "shock"), (0.6, "joy"), (1.1, "joy")], 8)},
                   "rot": {"head": keys(t, [(0, -4), (0.6, 6)])}}, 900, 1600, 0.95, z=1, sy=breathe(t)),
        Actor(HA, {"var": {"head": face(t, [(0, "joy"), (0.7, "smug")], 9), "arm_l": -100, "hand_l": "fist"},
                   "rot": {"arm_l": 50}, "hide": ("mace",)}, 420, 1700, 0.85, z=2, sy=breathe(t)),
        ring(640, 1020 + 6 * math.sin(t * 4), 2.6, z=3),
        S(fx.puff(171, (t * 1.2) % 1, 30, "#fff0b0"), 640, 960, 1.0, z=2.9, alpha=0.5),
    ]
    return Scene("garden", cam, items, defocus=6.0)


def f18(t, d):
    # Lanka: two guards light Hanuman's tail; he grins - bad idea.
    light = 0.9
    cam = Cam(760, 1650, keys(t, [(0, 1.1), (light, 1.25)]))
    items = [
        Actor(HA, {"var": {"head": face(t, [(0, "smug"), (light, "joy"), (1.5, "smug")], 10), "arm_l": -100, "arm_r": 100},
                   "rot": {"arm_l": 40, "arm_r": -40, "tail": -10}, "hide": ("mace",)}, 640, 1840, 0.6, z=1, sy=breathe(t)),
        demon(0, step(t, [(0, "joy"), (light, "smug")]), 1200, 2080, 0.75, z=2, flip=True),
        demon(1, step(t, [(0, "smug"), (light + 0.3, "fear")]), 1010, 2100, 0.7, z=2.2, flip=True),
        torch(lerp(1060, 900, ease(t / light)), 1620, 1.2, t * 2, z=2.5, rot=-30),
    ]
    if t > light:
        items.append(S(fx.flame(181, t * 2.2, 50 + 30 * spring(t - light)), 900, 1500, 1.0, z=2.6))
    return whip(Scene("lanka", cam, items, set_kw={"t": 0.0, "parapet": False}), t, d, True, False)


def f19(t, d):
    # Wide: Lanka burns; Hanuman bounds over the rooftops trailing fire; guards flee.
    u = t / d
    x = lerp(220, 1240, u)
    y = 1250 - 220 * abs(math.sin(u * math.pi * 2))
    cam = Cam(lerp(560, 880, u), 1400, 1.0, shake=(5 * math.sin(t * 40), 3 * math.cos(t * 33)))
    items = [Actor(HA, {"var": {"body": "leap", "head": step(t, [(0, "joy"), (0.7, "smug"), (1.4, "joy")])},
                        "rot": {"arm_r": -150, "arm_l": 40, "tail": -30}, "hide": ("mace",)}, x, y + 150, 0.55, rot=-15, z=3)]
    for i in range(4):
        items.append(S(fx.flame(190 + i, t * 2 + i * 0.3, 80 - i * 10), x - 170 - i * 100, y + 150 + i * 30, 1.0, z=2.9))
    for i in range(5):
        items.append(S(fx.smoke(195 + i, t * 0.5 + i * 0.2, 160), 200 + i * 260, 1500, 1.0, depth=0.8, z=0))
    items.append(demon(0, "fear", 400 + 120 * t, 2250, 0.45, z=4, flip=True))
    items.append(demon(1, "shock", 1100 - 100 * t, 2260, 0.42, z=4))
    return Scene("lanka", cam, items, set_kw={"t": 0.0, "burning": True})


def f20(t, d):
    # Throne hall: Vibhishana on his knees, begging; Ravana lolls smugly on the throne.
    cam = Cam(lerp(540, 600, t / d), 1560, lerp(1.3, 1.42, ease(t / d)))
    beg = math.sin(t * 7)
    items = [
        Actor(RV, {"var": {"head": face(t, [(0, "smug"), (0.7, "neutral"), (1.3, "smug"), (1.9, "smug")], 11), "heads": "mix",
                           "arm_l": -60, "arm_r": 40}, "rot": {"arm_l": 30, "arm_r": -30, "head": -8}},
              720, 1560, 0.72, z=1, sy=breathe(t, 0.4, 0.015)),
        Actor(VI, {"var": {"body": "kneel", "head": face(t, [(0, "grief"), (0.6, "fear"), (1.2, "grief")], 12),
                           "arm_l": -120, "arm_r": 120},
                   "rot": {"arm_l": 120 + 10 * beg, "arm_r": -120 - 10 * beg, "head": 6}}, 360, 1980, 0.6, z=2),
    ]
    return whip(Scene("hall", cam, items), t, d, True, False)


def f21(t, d):
    # Ravana roars and points; Vibhishana is flung out of frame.
    fling = 0.25
    cam = Cam(720, 1450, keys(t, [(0, 1.2), (fling, 1.05)]), shake=(10 * math.sin(t * 60) * math.exp(-5 * t), 0))
    k = max(0, t - fling)
    items = [
        Actor(RV, {"var": {"head": "shout", "heads": "anger", "arm_l": -10, "hand_l": "point", "arm_r": 60, "hand_r": "fist"},
                   "rot": {"arm_l": keys(t, [(0, 40), (fling * 0.5, 100)]), "arm_r": -30, "head": -10}},
              820, 1560, 0.72, z=1, sy=1.03),
        Actor(VI, {"var": {"head": "fear", "arm_l": -60, "arm_r": 60}, "rot": {"arm_l": 150, "arm_r": -150}},
              lerp(560, -300, ease_in(min(1, k * 1.1))), 1900 - 500 * k + 700 * k * k, 0.6, rot=-120 * k, z=2),
    ]
    if k > 0:
        items.append(S(fx.puff(211, min(1, k * 2), 120), 420, 2000, 1.0, z=3))
    return Scene("hall", cam, items)


def f22(t, d):
    # The shore: Vibhishana walks in and bows; Rama welcomes him; Hanuman squints, then grins.
    bow = 1.1
    vx = keys(t, [(0, 260), (0.01, 260)]) if False else lerp(160, 520, ease_out(min(1, t / bow)))
    cam = Cam(760, 1650, 1.25)
    items = [
        Actor(VI, {"var": {"head": step(t, [(0, "grief"), (bow, "joy")]), "arm_l": -110, "arm_r": 110},
                   "rot": {"arm_l": 70, "arm_r": -70, "head": keys(t, [(0, 0), (bow, 18)])}},
              vx, 1830 - abs(math.sin(t * 8)) * 14 * (t < bow), 0.5, rot=keys(t, [(0, 0), (bow, 12)]), z=1),
        Actor(RA, {"var": {"head": face(t, [(0, "calm"), (bow, "joy")], 13), "arm_r": 40},
                   "rot": {"arm_r": keys(t, [(0, -8), (bow, -60)])}}, 920, 1820, 0.52, z=1.5, flip=True, sy=breathe(t)),
        Actor(HA, {"var": {"head": step(t, [(0, "anger"), (0.7, "smug"), (bow + 0.3, "joy")])}, "rot": {"mace": 140}},
              1180, 1860, 0.5, z=1.2, flip=True, sy=breathe(t, 0.5)),
    ]
    return whip(Scene("shore", cam, items), t, d, True, False)


def f23(t, d):
    # The bridge: monkeys pass stones down a chain; push in on one stone dropping with a splash.
    u = t / d
    push = d * 0.55
    cam = Cam(lerp(640, 600, u), keys(t, [(0, 1700), (push, 1900)], 1.2, 4), keys(t, [(0, 1.0), (push, 1.45)], 1.2, 4))
    items = []
    for i in range(5):
        x = 260 + i * 150
        y = 2180 - i * 60
        items.append(monkey(i % 3, ["joy", "neutral", "joy", "shock", "joy"][(i + int(t * 2)) % 5], 0.9,
                            x, y + 10 * math.sin(t * 6 + i), 0.42 - i * 0.03, z=2 - i * 0.1, flip=i % 2 == 0))
        sx = x + 60 * math.sin(t * 6 + i)
        items.append(stone(i, sx, y - 230 + 10 * math.sin(t * 6 + i), 0.5, rot=30 * math.sin(t * 3 + i), z=2.1 - i * 0.1))
    drop_t = (t * 1.3) % 1.0
    items.append(stone(9, 520, 1950 + 500 * drop_t ** 2, 0.7, rot=drop_t * 90, z=3))
    items.append(S(fx.splash(231, drop_t, 110), 520, 2350, 1.0, z=3.1))
    items.append(S(fx.ripple(232, (t * 0.7) % 1), 820, 2300, 1.0, z=0.5))
    return whip(Scene("bridge", cam, items), t, d, True, False)


def f24(t, d):
    # The war begins: armies charge from both sides, dust and banners.
    u = t / d
    cam = Cam(720, 1820, lerp(1.2, 1.3, u), shake=(8 * math.sin(t * 50), 5 * math.cos(t * 43)))
    items = []
    for i in range(4):
        items.append(monkey(i % 3, "anger" if i % 2 else "shout" if False else "anger", 0.9, 120 + i * 110 + 380 * u,
                            2200 + 30 * (i % 2) - abs(math.sin(t * 10 + i)) * 30, 0.72, z=2 + i * 0.1, flip=False))
        items.append(demon(i % 2, "anger", 1320 - i * 120 - 380 * u, 2230 + 20 * (i % 2) - abs(math.sin(t * 9 + i)) * 20, 0.58,
                           z=2 + i * 0.1, flip=True))
    for it in items:
        it.y -= 120
    for i in range(3):
        items.append(S(fx.puff(240 + i, (t * 1.6 + i * 0.3) % 1, 130, "#e6c9a8"), 520 + i * 200, 2280, 1.0, z=3))
    return whip(Scene("lanka", cam, items, set_kw={"t": 0.0, "parapet": False}), t, d, True, False)


def f25(t, d):
    # Over Rama's shoulder: he looses an arrow; one of Ravana's heads pops off.
    fire, hit = 0.35, 0.8
    cam = Cam(760, 1420, keys(t, [(0, 1.05), (hit, 1.15)]))
    m = "mix" if t < hit else "mix|m5"
    items = [
        Actor(RV, {"var": {"head": step(t, [(0, "smug"), (hit, "shock")]), "heads": m}}, 1000, 1580, 0.55, z=1, sy=breathe(t, 0.5)),
        Actor(RA, {"var": {"head": step(t, [(0, "resolve"), (fire, "anger"), (hit, "resolve")]), "arm_l": 0, "arm_r": 150,
                           "hand_r": "fist"},
                   "rot": {"arm_l": 80, "arm_r": 70, "bow": -80}}, 330, 1880, 1.05, z=3),
    ]
    if fire < t < hit:
        k = (t - fire) / (hit - fire)
        items.append(arrow(lerp(520, 1150, k), lerp(1400, 1060, k), 0.6, rot=-28, z=2.5))
    if t >= hit:
        k = t - hit
        items.append(small_head(5, "shock", 1180 + 400 * k, 1040 - 500 * k + 900 * k * k, 0.55, 500 * k, 2.4))
        items.append(S(fx.puff(251, min(1, k * 2), 80), 1140, 1060, 1.0, z=2.3))
    return Scene("lanka", cam, items, defocus=1.5)


def f26(t, d):
    # CU Ravana: the head sprouts back; another arrow, another pop, another sprout.
    g1, hit2, g2 = 0.05, 1.0, 1.25
    cam = Cam(720, 1180, keys(t, [(0, 1.45), (hit2, 1.6)]), shake=(10 * math.sin(t * 60) * math.exp(-6 * abs(t - hit2)), 0))
    if t < hit2:
        var = f"mix|m5|g{min(1.0, round(spring(t - g1, 2.0, 5, 0.35) * 10) / 10):.1f}"
    elif t < g2:
        var = "mix|m2"
    else:
        var = f"mix|m2|g{min(1.0, round(spring(t - g2, 2.0, 5, 0.35) * 10) / 10):.1f}"
    hx = step(t, [(0, "shock"), (0.35, "smug"), (hit2, "anger"), (g2 + 0.2, "joy")])
    items = [Actor(RV, {"var": {"head": hx, "heads": var}, "rot": {"head": 5 * math.sin(t * 6)}}, 720, 1760, 0.95, z=1,
                   sy=breathe(t, 1.0, 0.02))]
    if hit2 - 0.25 < t < hit2:
        k = (t - hit2 + 0.25) / 0.25
        items.append(arrow(lerp(-200, 420, k), lerp(1300, 1000, k), 0.8, rot=-25, z=2))
    if hit2 <= t < g2 + 0.4:
        items.append(S(fx.puff(261, min(1, (t - hit2) * 2.5), 90), 430, 1000, 1.0, z=2))
    if t > hit2:
        k = t - hit2
        items.append(small_head(2, "fear", 400 - 500 * k, 980 - 400 * k + 900 * k * k, 0.6, -400 * k, 2.2))
    return Scene("lanka", cam, items, defocus=5.0)


def f27(t, d):
    # Close two-shot: Vibhishana leans in and whispers; Rama's eyes narrow.
    cam = Cam(720, 1080, lerp(1.6, 1.75, t / d))
    items = [
        Actor(VI, {"var": {"head": face(t, [(0, "whisper"), (0.6, "fear"), (1.0, "whisper")], 14), "arm_l": -120, "hand_l": "open"},
                   "rot": {"arm_l": 140, "head": 14}}, 450, 1720, 0.95, rot=10, z=1),
        Actor(RA, {"var": {"head": face(t, [(0, "neutral"), (0.7, "resolve")], 15)}, "rot": {"head": -6}, "hide": ("bow",)},
              930, 1700, 0.95, z=2, flip=True, sy=breathe(t)),
    ]
    return Scene("lanka", cam, items, defocus=7.0)


def f28(t, d):
    # Insert: Ravana's belly medallion - the nectar of life glows inside the navel.
    reveal = 0.4
    cam = Cam(720, 1300, keys(t, [(0, 1.8), (reveal, 2.4)], 1.2, 5))
    items = [Actor(RV, {"var": {"head": "smug", "heads": "mix"}}, 720, 1350, 1.4, z=1, sy=breathe(t, 0.8, 0.025))]
    if t > reveal:
        items.append(S(fx.amrita((t - reveal) * 1.5), 720, 1290, 0.8 * min(1, spring(t - reveal, 2, 6)), z=3))
    return Scene("lanka", cam, items, flash=0.5 if abs(t - reveal) < 0.04 else 0, defocus=0)


def f29(t, d):
    # CU Rama: the glowing arrow drawn back to his cheek - then released.
    rel = d * 0.62
    cam = Cam(720, 1120, keys(t, [(0, 1.7), (rel, 1.55)]), shake=(12 * math.exp(-8 * max(0, t - rel)) * math.sin(t * 70) if t > rel else 0, 0))
    items = [Actor(RA, {"var": {"head": step(t, [(0, "resolve"), (rel - 0.3, "anger"), (rel, "shout")]), "arm_l": 0, "arm_r": 150,
                                "hand_r": "fist" if t < rel else "spread"},
                        "rot": {"arm_l": 90, "arm_r": keys(t, [(0, 80), (rel, 40)]), "bow": -90}},
                   720, 1760, 1.0, z=1)]
    if t < rel:
        items.append(arrow(830, 1170, 0.9, rot=0, z=2, glow=True))
    else:
        items.append(arrow(830 + 3000 * (t - rel), 1170, 0.9, z=2, glow=True))
        items.append(S(fx.speedlines(291, 0, 12, 500), 1100, 1170, 1.0, z=2.5))
    return Scene("lanka", cam, items, defocus=6.0, flash=0.7 if 0 <= t - rel < 0.05 else 0)


def f30(t, d):
    # Wide: Ravana topples like a felled tree; dust; monkeys cheer in the foreground.
    fall = 0.15
    k = clamp((t - fall) / 0.75)
    rot = -88 * ease_in(k)
    hit = t > fall + 0.75
    cam = Cam(720, 1650, lerp(1.0, 1.08, t / d), shake=(16 * math.sin(t * 50) * math.exp(-5 * (t - fall - 0.75)), 0) if hit else (0, 0))
    items = [Actor(RV, {"var": {"head": "shock", "heads": "shock", "arm_l": -40, "arm_r": 40},
                        "rot": {"arm_l": 130, "arm_r": -130}}, 840, 1700, 0.62, rot=rot, z=1)]
    if hit:
        items.append(S(fx.puff(301, min(1, (t - fall - 0.75) * 1.5), 260, "#e6c9a8"), 640, 2050, 1.0, z=2))
    for i, (x, kk) in enumerate([(200, 0), (1240, 2)]):
        items.append(monkey(kk, "joy" if hit else "shock", 1.0 if hit else 0.3, x, 2320 - (40 * abs(math.sin(t * 9 + i)) if hit else 0),
                            0.6, z=3, flip=i == 1))
    return Scene("lanka", cam, items, set_kw={"t": 0.0, "parapet": False})


def f31(t, d):
    # Final: the beaten king slumps in the dust; his ten heads still argue - every one its own opinion.
    u = t / d
    cam = Cam(lerp(420, 1020, ease(u)), 1180, lerp(1.45, 1.3, ease(u)))
    mix = step(t, [(0, "mix"), (1.6, "mix")])
    items = [Actor(RV, {"var": {"head": face(t, [(0, "anger"), (0.5, "smug"), (1.1, "shout"), (1.7, "sleep"), (2.4, "smug")], 16),
                                "heads": mix, "arm_l": -60, "arm_r": 60}, "rot": {"arm_l": 20, "arm_r": -20, "head": 8 * math.sin(t * 2)}},
                   720, 1900, 0.78, rot=6, z=1, sy=breathe(t, 0.3, 0.02))]
    for i in range(3):
        items.append(S(fx.birds(310 + i, t * 2 + i * 0.25, 2), 520 + 160 * i + 40 * t, 760 + 30 * math.sin(t * 2 + i), 0.5, z=2))
    items.append(S(fx.puff(311, 0.9, 200, "#e6c9a8"), 720, 2250, 1.0, z=2, alpha=0.8))
    return Scene("lanka", cam, items, set_kw={"t": 0.0, "parapet": False})


SHOTS = [
    Shot(1, "A ten-headed king is stealing a queen out of the sky.", (0, "a"), "sky", "WIDE -> punch-in", "Ravana + Sita in the flying chariot",
         "Ravana smug/laughing (heads mixed); Sita fear -> shout", "chariot tears across the sky; Sita flails, braid whipping",
         "tracking drift with parallax clouds, reveal punch-in on Sita", "Sita struggles", f01, 0.7),
    Shot(2, "She rips off her jewels and lets them fall.", (1, "she"), "sky", "INSERT (MCU)", "Sita's hands and jewels",
         "resolve -> anger -> grief", "rips the necklace, flings the bundle; jewels tumble", "tilt down after the falling jewels",
         "", f02, 0.62),
    Shot(3, "An old vulture attacks.", (2, "an"), "sky", "MED-WIDE", "Jatayu", "anger -> shout", "swoops in, wings spread, talons out",
         "push with the dive", "Ravana's ten heads jolt in shock", f03, 0.7),
    Shot(4, "The king cuts off its wings.", (2, "the"), "sky", "MCU", "Ravana", "anger -> shout -> smug",
         "sword overhead, slashes down; feathers burst; Jatayu tumbles away", "punch-in on the hit + shake", "Jatayu falls", f04, 0.55),
    Shot(5, "She is Sita.", (3, "she"), "sky", "CU", "Sita", "grief", "looks down at the forest falling away, braid streaming",
         "slow push, zoom-whip out", "", f05, 0.45),
    Shot(6, "Her husband, Rama, is a prince exiled to the forest.", (4, "her"), "hermitage", "MED", "Rama at the hut",
         "calm -> joy -> resolve", "stands with his bow, turns his head; birds overhead", "blur-whip in, drift + push",
         "", f06, 0.5, whip_in=True),
    Shot(7, "Minutes ago, a golden deer lured him away.", (5, "minutes"), "hermitage", "WIDE", "the golden deer, Rama",
         "Rama calm -> shock -> resolve", "deer bounds past; Rama spins and runs after it", "pan with the deer",
         "Sita points from the hut door", f07, 0.55),
    Shot(8, "The deer was a demon in disguise.", (6, "the"), "hermitage", "CU (reveal)", "deer -> demon",
         "demon smug -> grin", "deer's head pops in a puff into a grinning rakshasa", "reveal punch-in", "", f08, 0.75),
    Shot(9, "Rama wants one thing: his wife back.", (7, "rama"), "hermitage", "MCU", "Rama", "grief -> resolve -> anger",
         "his hand rises into frame and clenches into a fist", "slow push", "", f09, 0.62),
    Shot(10, "But the king, Ravana, has taken her to Lanka,", (8, "but"), "lanka", "WIDE (low)", "Ravana in Lanka",
         "joy/smug laughter; heads joining in", "arms flung up, belly-laugh bounce, torches flicker", "blur-whip in, crane up + push",
         "guards cheer at his feet", f10, 0.45, whip_in=True),
    Shot(11, "an island across the sea.", (8, "an"), "shore", "EXTREME WIDE", "Rama on the shore",
         "resolve", "stands tiny on the sand, staring out", "blur-whip in, slow push toward Lanka's glint on the horizon", "", f11, 0.6,
         whip_in=True),
    Shot(12, "So Rama finds an army of monkeys.", (9, "so"), "shore", "WIDE", "the monkey army",
         "cheering joy/shock/smug", "monkeys pop up from behind the rocks one by one, waving", "settle push",
         "Rama spins round, startled then glad", f12, 0.8),
    Shot(13, "They have her fallen jewels.", (10, "they"), "shore", "INSERT", "Sita's jewels held high by an old monkey",
         "monkey joy -> smug", "jewels lifted up glinting; Rama's blue hand reaches in", "slow push", "", f13, 0.7),
    Shot(14, "Their strongest, Hanuman,", (11, "their"), "shore", "MED", "Hanuman",
         "joy -> smug -> determined", "hero pose with mace, tail swinging, crouches to spring", "push",
         "two monkeys gawp, then cheer", f14, 0.4),
    Shot(15, "crosses the ocean in one leap.", (11, "crosses"), "shore", "WIDE", "Hanuman over the sea",
         "joy -> smug", "leaps in one arc across the sky toward Lanka", "pan + rise with the arc", "", f15, 0.5),
    Shot(16, "He finds Sita in a garden", (12, "he"), "garden", "MED-WIDE", "Sita under the Ashoka tree; Hanuman",
         "Sita grief -> shock", "Hanuman drops upside-down by his tail from the branches", "blur-whip in, slow push",
         "Sita startles", f16, 0.7, whip_in=True),
    Shot(17, "and shows her Rama's ring.", (12, "and"), "garden", "CLOSE 2-SHOT", "the ring between them",
         "Sita shock -> joy; Hanuman joy", "Hanuman holds up the glinting ring", "slow push", "Sita lights up", f17, 0.6),
    Shot(18, "The demons set his tail on fire.", (13, "the"), "lanka", "MED", "Hanuman + two guards",
         "Hanuman smug -> joy", "a guard pushes a torch to his tail; it catches", "blur-whip in, push on ignition",
         "guards gloat, then one wavers", f18, 0.75, whip_in=True),
    Shot(19, "He uses it to burn their city.", (14, "he"), "lanka", "WIDE", "Hanuman over burning Lanka",
         "joy", "bounds across the rooftops trailing flames; smoke columns rise", "pan + shake",
         "guards flee in fear", f19, 0.5),
    Shot(20, "Back home, Ravana's brother begs him: give her back.", (15, "back"), "hall", "MED 2-SHOT", "Vibhishana and Ravana",
         "Vibhishana grief -> fear; Ravana smug", "Vibhishana on his knees, hands raised, pleading; Ravana lolls",
         "blur-whip in, drift + push through the window shaft", "Ravana's ten heads smirk", f20, 0.55, whip_in=True),
    Shot(21, "Ravana throws him out.", (16, "ravana"), "hall", "MED", "Ravana",
         "shout", "points at the door; Vibhishana is flung backwards out of frame", "pull back + shake",
         "Vibhishana flies, terrified", f21, 0.4),
    Shot(22, "So the brother walks to Rama's side.", (17, "so"), "shore", "MED 3-SHOT", "Vibhishana, Rama, Hanuman",
         "Vibhishana grief -> joy; Rama calm -> joy", "walks in and bows; Rama raises a welcoming hand", "blur-whip in, hold",
         "Hanuman squints, then grins", f22, 0.75, whip_in=True),
    Shot(23, "The monkeys build a bridge across the sea, stone by stone.", (18, "the"), "bridge", "WIDE -> punch-in", "monkey chain",
         "joy/effort", "stones passed hand to hand; a stone drops with a splash", "blur-whip in, crane + reveal punch-in",
         "", f23, 0.8, whip_in=True),
    Shot(24, "The war begins.", (19, "the"), "lanka", "MED (crowd)", "the two armies", "anger", "monkeys and demons charge, dust boils",
         "blur-whip in, push + shake", "", f24, 0.6, whip_in=True),
    Shot(25, "Rama cuts off one of Ravana's heads.", (20, "rama"), "lanka", "OVER-SHOULDER", "Rama -> Ravana",
         "Rama resolve -> anger; Ravana smug -> shock", "arrow flies; a side head pops off in a puff and tumbles",
         "push on the hit", "Ravana's heads gape", f25, 0.85),
    Shot(26, "It grows back. He cuts again. It grows again.", (21, "it"), "lanka", "CU", "Ravana's heads",
         "shock -> smug -> anger -> joy", "the head sprouts back; a second arrow, a second pop, a second sprout", "punch-ins + shake",
         "", f26, 0.3),
    Shot(27, "Then the brother whispers the secret:", (23, "then"), "lanka", "CLOSE 2-SHOT", "Vibhishana and Rama",
         "Vibhishana whisper; Rama -> resolve", "Vibhishana leans in, hand cupped", "slow push", "Rama's eyes narrow", f27, 0.6),
    Shot(28, "\"Strike the navel. His life is hidden there.\"", (24, "strike"), "lanka", "INSERT", "Ravana's belly",
         "-", "the belt medallion flares; the nectar of life glows", "reveal punch-in", "", f28, 0.7),
    Shot(29, "One arrow.", (25, "one"), "lanka", "CU", "Rama", "resolve -> anger -> shout",
         "glowing arrow drawn to the cheek, released", "push, flash + shake", "", f29, 0.4),
    Shot(30, "The king falls.", (26, "the"), "lanka", "WIDE", "Ravana", "all ten heads in shock",
         "topples backwards like a felled tree; dust", "hold, then shake on impact", "monkeys cheer", f30, 0.8),
    Shot(31, "Ten heads, and not one of them would listen.", (27, "ten"), "lanka", "MED (tracking)", "the fallen king's ten heads",
         "each head still its own opinion", "slumped in the dust, heads still bickering, one snoring", "slow lateral track along the heads",
         "", f31, 0.5),
]


def layout(T=None):
    """Assign t0/t1 to every shot from the word timing."""
    T = T or SC.timing()
    for i, s in enumerate(SHOTS):
        wi = SC.find(*s.start)
        s.t0 = 0.0 if i == 0 else round(T[wi]["t0"] - 0.08, 3)
    end = T[-1]["t1"] + 2.4
    for i, s in enumerate(SHOTS):
        s.t1 = SHOTS[i + 1].t0 if i + 1 < len(SHOTS) else end
    # snap to frames
    for s in SHOTS:
        s.f0 = int(round(s.t0 * FPS))
        s.f1 = int(round(s.t1 * FPS))
    return SHOTS


def scene_at(shot, t):
    d = shot.t1 - shot.t0
    return shot.frame(max(0.0, min(t, d - 1e-3)), d)
