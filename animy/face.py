"""Expression heads.

A head is described by a spec (shape, features, hair, age) and drawn for an
expression (a dict of muscle settings).  Jaw drops deform the chin, jowls,
beard and lower lip together.  All geometry is in head-local units, mapped
through a Pen.
"""
import math
import itertools

from .ink import (INK, FINE, FINE_OP, Pen, rng, catmull_rom, fmt, jitter_closed,
                  ellipse_pts, blob, fill, stroke, contour, dot)
from . import texture as tx
from .palette import LILAC, CREAM, SKIN, RED

MOUTH_DARK = "#3b0c0c"
GUM = "#d9616a"
TONGUE = "#c8434a"
TOOTH = "#f6ecd6"

_ids = itertools.count()


def uid(p="c"):
    return f"{p}{next(_ids)}"


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------- expressions
BASE = dict(brow_in=0.0, brow_out=0.0, brow_asym=0.0, lid=0.42, lid_slant=0.0, low_lid=0.0,
            pupil=1.0, gaze=(0.0, 0.0), shock=False, closed=False, mouth="neutral",
            jaw=0.0, corner=0.0, flare=0.0, mouth_w=1.0, cheek=0.0, tilt_eyes=0.0)

EXPRESSIONS = {
    "neutral": dict(),
    "blink": dict(closed=True),
    "anger": dict(brow_in=11, brow_out=-5, lid=0.55, lid_slant=0.45, pupil=0.55, mouth="snarl",
                  jaw=6, flare=1.0, corner=4),
    "shout": dict(brow_in=12, brow_out=-6, lid=0.45, lid_slant=0.45, pupil=0.5, mouth="shout",
                  jaw=26, flare=1.0),
    "smug": dict(brow_in=-2, brow_out=-3, brow_asym=-9, lid=0.62, lid_slant=-0.05, mouth="smirk",
                 gaze=(3.5, 0.5), low_lid=0.25, cheek=0.4),
    "joy": dict(brow_in=-7, brow_out=-4, lid=0.35, low_lid=0.65, mouth="grin", jaw=9, corner=-7,
                cheek=1.0),
    "shock": dict(brow_in=-16, brow_out=-12, shock=True, mouth="shock", jaw=30, flare=0.6),
    "grief": dict(brow_in=-11, brow_out=4, lid=0.62, lid_slant=-0.4, gaze=(0, 3.5), mouth="frown",
                  corner=6),
    "fear": dict(brow_in=-13, brow_out=-3, lid=0.12, pupil=0.62, mouth="open", jaw=13, corner=4,
                 gaze=(-2, 0)),
    "calm": dict(lid=0.5, mouth="smile", corner=-1, low_lid=0.1),
    "resolve": dict(brow_in=6, brow_out=-2, lid=0.5, lid_slant=0.2, pupil=0.85, mouth="neutral",
                    corner=1.5),
    "whisper": dict(brow_in=-4, brow_out=1, lid=0.5, gaze=(4, 0), mouth="open", jaw=4, mouth_w=0.7),
    "sleep": dict(closed=True, mouth="open", jaw=5, mouth_w=0.6),
}


def expr(name, **over):
    e = dict(BASE)
    e.update(EXPRESSIONS[name])
    e.update(over)
    e["name"] = name
    return e


# --------------------------------------------------------------- the head
DEFAULT_SPEC = dict(
    W=100, top=-128, chin=104, chin_w=30, jaw_w=78, cheek_y=20, jowl=0.0, lump=0.05,
    double_chin=0, eye_y=-6, eye_dx=27, eye_rx=13, eye_ry=8.5, bags=1, nose_y=32, nose_w=15,
    nose_len=1.0, nose_bulb=1.0, mouth_y=62, mouth_hw=22, lip=1.0, brow_y=-24, brow_style="stroke",
    brow_w=7.0, brow_color=INK, age=0.3, folds=1.0, pores=14, stubble=0, ears=True, ear_y=4,
    ear_pointed=False, skin=SKIN, hair_back=None, hair_front=None, headgear=None, facial_hair=None,
    lash_w=5.2, earring=None, tilak=None, fangs=False, seed=1, ink_w=4.2, light_dir=1,
    muzzle=0.0, mark_density=1.0)


class Head:
    def __init__(self, **kw):
        self.spec = dict(DEFAULT_SPEC)
        self.spec.update(kw)

    # ------------------------------------------------------------ geometry
    def skull_pts(self):
        s = self.spec
        W, top, chin, cw, jw, cy = s["W"], s["top"], s["chin"], s["chin_w"], s["jaw_w"], s["cheek_y"]
        j = s["jowl"]
        my = s["mouth_y"]
        right = [
            (W * 0.52, top + 6), (W * 0.9, top + (cy - top) * 0.28), (W * 1.0, cy - 34),
            (W * 0.98 + j * 0.2, cy + 6), (jw + j, my + 4 - j * 0.3), (jw * 0.78 + j * 0.8, my + 26),
            (cw * 1.35 + j * 0.3, chin - 10), (cw * 0.7, chin - 1),
        ]
        pts = [(0, top)] + right + [(0, chin + 3)] + [(-x, y) for x, y in reversed(right)]
        r = rng(s["seed"])
        out = []
        for i, (x, y) in enumerate(pts):
            k = 1 + s["lump"] * (r.uniform(-1, 1))
            out.append((x * k, (y - cy) * (1 + s["lump"] * 0.5 * r.uniform(-1, 1)) + cy))
        return out

    def jaw_fn(self, e):
        s = self.spec
        my, chin = s["mouth_y"], s["chin"]
        J = e["jaw"]

        def f(pts):
            out = []
            for x, y in pts:
                t = smoothstep((y - (my - 2)) / max(chin - my + 2, 1))
                out.append((x * (1 - 0.0025 * J * t), y + J * t))
            return out
        return f

    # ------------------------------------------------------------- drawing
    def draw(self, pen, e):
        s = self.spec
        sd = s["seed"]
        skin = s["skin"]
        J = self.jaw_fn(e)
        parts = []
        A = parts.append
        w = s["ink_w"]

        if s["hair_back"]:
            A(s["hair_back"](pen, self, e))
        # ears
        if s["ears"]:
            for side in (-1, 1):
                A(self._ear(pen, side, e))
        # double chin lobe
        if s["double_chin"]:
            dc = s["double_chin"]
            cw = s["chin_w"]
            pts = J([(-cw * 2.0, s["chin"] - 16), (-cw * 1.2, s["chin"] + dc * 0.8),
                     (0, s["chin"] + dc), (cw * 1.2, s["chin"] + dc * 0.8), (cw * 2.0, s["chin"] - 16),
                     (0, s["chin"] - 20)])
            A(pen.fill(pts, skin["base"], sd + 3))
            A(pen.stroke(pts[:5], w * 0.9, sd + 4))
            A(pen.fill([(cw * 0.2, s["chin"] + dc * 0.6), (cw * 1.9, s["chin"] - 10),
                        (cw * 1.3, s["chin"] + dc * 0.85)], skin["dark"], sd + 5))
        skull = J(self.skull_pts())
        P = pen.p(skull)
        cid = uid("sk")
        A(fill(P, skin["base"], sd, 0.5 * pen.ws))
        # light & shadow inside skull clip
        inner = []
        W, top, chin = s["W"], s["top"], s["chin"]
        ld = s["light_dir"]
        x0 = W * 0.30
        sh = [(x0, top - 60), (W + 80, top - 60), (W + 80, chin + 90), (x0 + 0.42 * (chin - top + 150), chin + 90)]
        if ld < 0:
            sh = [(-x, y) for x, y in sh]
        inner.append(pen.fill(sh, skin["dark"], sd + 11, 0.2))
        # highlights
        lx = -ld
        inner.append(pen.fill(blob(lx * W * 0.38, top + (s["eye_y"] - top) * 0.38, W * 0.3, 16, sd + 12, 0.15, 10, rot=0.2 * lx),
                              skin["light"], sd + 12))
        inner.append(pen.fill(blob(lx * (s["eye_dx"] + 26), s["eye_y"] + 30, 16, 9, sd + 13, 0.2, 9, rot=-0.5 * lx),
                              skin["light"], sd + 13))
        # cheek raise in joy/smug
        if e["cheek"] > 0:
            for side in (-1, 1):
                cx = side * (s["eye_dx"] + 18)
                inner.append(pen.fill(blob(cx, s["eye_y"] + 24 - 4 * e["cheek"], 15, 9, sd + 14 + side, 0.15, 9),
                                      skin["light"] if side == -ld else skin["base"], sd + 14))
        # jowl shadow wedges
        if s["jowl"] > 0:
            for side in (-1, 1):
                jx = side * (s["jaw_w"] * 0.95)
                pts = J([(jx, s["mouth_y"] - 6), (jx + side * s["jowl"] * 0.8, s["mouth_y"] + 22),
                         (side * s["jaw_w"] * 0.62, s["mouth_y"] + 34), (side * s["jaw_w"] * 0.75, s["mouth_y"] + 10)])
                inner.append(pen.fill(pts, skin["dark"], sd + 15 + side, 0.3))
        # pores
        dens = s["mark_density"]
        if s["pores"]:
            for side in (-1, 1):
                region = blob(side * (s["eye_dx"] + 22), s["eye_y"] + 40, 22, 16, sd + 20 + side, 0.1, 10)
                inner.append(tx.dots_in(pen.p(region), int(s["pores"] * dens / 2), sd + 21 + side,
                                        rad=1.05 * pen.ws, margin=2))
        if s["stubble"]:
            region = J([(-s["jaw_w"] * 0.9, s["mouth_y"] - 8), (-s["mouth_hw"] * 1.3, s["nose_y"] + 18),
                        (s["mouth_hw"] * 1.3, s["nose_y"] + 18), (s["jaw_w"] * 0.9, s["mouth_y"] - 8),
                        (s["chin_w"] * 1.2, chin - 6), (-s["chin_w"] * 1.2, chin - 6)])
            inner.append(tx.ticks_in(pen.p(region), int(s["stubble"] * dens), sd + 22, ang=1.35,
                                     ang_jit=0.4, ln=4.2 * pen.ws, w=1.6 * pen.ws, red=True, margin=3))
        # forehead wrinkles that follow the skull
        if s["age"] > 0.35:
            n = 1 + int(s["age"] * 3)
            for i in range(n):
                y = top + (s["brow_y"] - top) * (0.35 + 0.16 * i) + (e["brow_in"] * 0.25 if e["brow_in"] < 0 else 0)
                hw = W * (0.42 - 0.04 * i)
                pts = [(-hw, y + 6), (-hw * 0.4, y - 2), (0, y - 3 + (3 if e["brow_in"] > 4 else 0)), (hw * 0.4, y - 2), (hw, y + 6)]
                inner.append(tx.dash_row(pen.pt(*pts[0]), pen.pt(*pts[-1]), 3, sd + 30 + i, dash=0.8,
                                         w=2.2 * pen.ws, sag=-pen.l(8)))
        A(f'<clipPath id="{cid}"><path d="{fmt(jitter_closed(P, sd, 0.3))}"/></clipPath>'
          f'<g clip-path="url(#{cid})">{"".join(inner)}</g>')

        if s["muzzle"]:
            A(self._muzzle(pen, e, J))
        if s["tilak"]:
            A(s["tilak"](pen, self, e))
        # eyes
        for side in (-1, 1):
            A(self._eye(pen, side, e))
        A(self._brows(pen, e))
        A(self._folds(pen, e, J))
        A(self._mouth(pen, e, J))
        A(self._nose(pen, e))
        if s["facial_hair"]:
            A(s["facial_hair"](pen, self, e, J))
        # skull ink
        A(contour(P, pen.w(w), sd))
        if s["hair_front"]:
            A(s["hair_front"](pen, self, e))
        if s["earring"]:
            A(s["earring"](pen, self, e))
        if s["headgear"]:
            A(s["headgear"](pen, self, e))
        return "".join(parts)

    # ---------------------------------------------------------------- ears
    def _ear(self, pen, side, e):
        s = self.spec
        x = side * s["W"] * 0.97
        y = s["eye_y"] + s["ear_y"]
        if s["ear_pointed"]:
            pts = [(x - side * 4, y - 22), (x + side * 26, y - 46), (x + side * 18, y - 8),
                   (x + side * 16, y + 18), (x - side * 4, y + 26)]
        else:
            pts = [(x - side * 4, y - 22), (x + side * 14, y - 20), (x + side * 18, y + 2),
                   (x + side * 12, y + 26), (x - side * 4, y + 28)]
        tone = s["skin"]["dark"] if side == s["light_dir"] else s["skin"]["base"]
        out = pen.shape(pts, tone, s["ink_w"] * 0.9, s["seed"] + 40 + side)
        out += pen.fine([(x + side * 4, y - 10), (x + side * 11, y - 4), (x + side * 8, y + 12)], 2.4,
                        s["seed"] + 42 + side)
        return out

    # ---------------------------------------------------------------- eyes
    def _eye(self, pen, side, e):
        s = self.spec
        sd = s["seed"] + 100 + side * 7
        cx = side * s["eye_dx"]
        cy = s["eye_y"] + e["tilt_eyes"] * side
        rx, ry = s["eye_rx"], s["eye_ry"]
        skin = s["skin"]
        out = []
        gx, gy = e["gaze"]
        if e["shock"]:
            R = ry * 1.55
            ccy = cy - ry * 0.35
            disc = ellipse_pts(cx, ccy, R * 1.05, R, 14)
            out.append(pen.fill(disc, LILAC, sd))
            out.append(pen.contour(disc, 3.6, sd, breaks=2))
            out.append(pen.dot(cx + gx * 0.3, ccy + gy * 0.3, 1.5, INK, 1, sd))
            # lid crease flung high, bags pulled
            out.append(pen.fine([(cx - R, ccy - R * 1.35), (cx, ccy - R * 1.7), (cx + R, ccy - R * 1.35)], 2.2, sd + 1))
            out.append(pen.fine([(cx - R * 0.8, ccy + R * 1.4), (cx, ccy + R * 1.6), (cx + R * 0.8, ccy + R * 1.4)], 2.0, sd + 2))
            return "".join(out)
        inner = (cx - side * rx, cy + ry * 0.12)
        outer = (cx + side * rx, cy - ry * 0.08)
        low = ry * (0.72 - 1.15 * e["low_lid"])
        top = [inner, (cx - side * rx * 0.35, cy - ry), (cx + side * rx * 0.4, cy - ry * 0.88), outer]
        bot = [outer, (cx + side * rx * 0.35, cy + low), (cx - side * rx * 0.35, cy + low * 0.95), inner]
        if e["closed"]:
            line = [inner, (cx - side * rx * 0.3, cy + ry * 0.45), (cx + side * rx * 0.4, cy + ry * 0.4),
                    (outer[0] + side * rx * 0.18, outer[1] + ry * 0.05)]
            out.append(pen.stroke(line, s["lash_w"] * 0.95, sd, taper=3, taper_end=4))
            for k in range(3):
                t = 0.4 + 0.25 * k
                bx = cx + side * rx * (t * 1.4 - 0.5)
                out.append(pen.stroke([(bx, cy + ry * 0.45), (bx + side * 2.5, cy + ry * 0.95)], 2.2, sd + 3 + k))
            out.append(pen.fine([(inner[0] - side * 1, cy - ry * 0.6), (cx, cy - ry * 1.15),
                                 (outer[0] + side * 1, cy - ry * 0.65)], 2.0, sd + 9))
        else:
            white = top + bot[1:-1]
            cid = uid("ey")
            P = pen.p(white)
            pr = ry * 0.6 * e["pupil"]
            px = cx + gx + side * 0.5
            py = cy + gy + ry * 0.12
            body = pen.fill(ellipse_pts(px, py, pr, pr * 1.05, 10), INK, sd + 1)
            body += pen.dot(px - pr * 0.35, py - pr * 0.4, max(pr * 0.22, 0.5), CREAM, 1, sd + 2)
            # upper lid (skin) coming down
            lid = e["lid"]
            sl = e["lid_slant"]
            li = (inner[0], inner[1] - ry * 1.2 + (ry * 1.9) * min(1, lid + sl * 0.9))
            lo = (outer[0], outer[1] - ry * 1.2 + (ry * 1.9) * min(1, lid - sl * 0.5))
            lm = (cx, cy - ry + (ry + low) * lid * 0.95)
            lidline = [li, lm, lo]
            lidpoly = [(inner[0] - side * 3, cy - ry * 3), (outer[0] + side * 3, cy - ry * 3),
                       (lo[0] + side * 3, lo[1]), lm, (li[0] - side * 3, li[1])]
            body += pen.fill(lidpoly, skin["base"], sd + 3, 0.2)
            out.append(fill(P, LILAC, sd, 0.3) +
                       f'<clipPath id="{cid}"><path d="{fmt(P)}"/></clipPath><g clip-path="url(#{cid})">{body}</g>')
            # heavy upper lash line along the lid, flicked past outer corner
            ll = [li, lm, lo, (lo[0] + side * rx * 0.3, lo[1] - ry * 0.25)]
            if lid < 0.05:
                ll = top + [(outer[0] + side * rx * 0.3, outer[1] - ry * 0.25)]
            out.append(pen.stroke(ll, s["lash_w"], sd + 4, taper=2.5, taper_end=5, swell=0.5))
            # lower lid fine
            out.append(pen.fine(bot[:3], 2.0, sd + 5))
            # crease over the hood
            out.append(pen.fine([(inner[0] - side * 1, cy - ry * 1.05 - 2), (cx, cy - ry * 1.45 - 2),
                                 (outer[0] + side * 2, cy - ry * 1.0 - 1)], 2.1, sd + 6))
        # stacked bags
        for k in range(s["bags"]):
            off = ry * (1.25 + 0.6 * k) + low * 0.3
            hw = rx * (0.95 - 0.15 * k)
            out.append(pen.fine([(cx - hw, cy + off - 2), (cx, cy + off + 2.5), (cx + hw, cy + off - 2)],
                                2.0, sd + 10 + k))
        if s["age"] > 0.5:
            for k in range(2):
                a = -0.35 + 0.5 * k
                ox = outer[0] + side * rx * 0.45
                out.append(pen.fine([(ox, outer[1] + k * 4), (ox + side * 8 * math.cos(a), outer[1] + k * 4 + 8 * math.sin(a))],
                                    1.8, sd + 20 + k))
        return "".join(out)

    def _brows(self, pen, e):
        s = self.spec
        out = []
        for side in (-1, 1):
            sd = s["seed"] + 200 + side
            cx = side * s["eye_dx"]
            by = s["brow_y"]
            asym = e["brow_asym"] if side == 1 else 0
            if e["shock"]:
                by -= 6
            ix, iy = cx - side * s["eye_rx"] * 0.85, by + e["brow_in"]
            ox, oy = cx + side * s["eye_rx"] * 1.35, by + e["brow_out"] + 4 + asym
            mx, my = cx + side * s["eye_rx"] * 0.25, by - 5 + (e["brow_in"] + e["brow_out"]) * 0.35 + asym * 0.6
            if s["brow_style"] == "solid":
                t = s["brow_w"]
                upper = [(ix, iy - t * 0.6), (mx, my - t * 0.75), (ox, oy - t * 0.2)]
                lower = [(ox + side * 4, oy + 2), (mx, my + t * 0.55), (ix, iy + t * 0.55)]
                pts = upper + lower
                if side == -1:
                    pts = list(reversed(pts))
                bar = tx.barbed(pen.p(pts), sd, amp=pen.l(3.2), every=pen.l(6))
                out.append(fill(bar, s["brow_color"], sd, 0.3))
                out.append(contour(bar, pen.w(2.0), sd, breaks=2) if s["brow_color"] != INK else "")
            else:
                out.append(pen.stroke([(ix, iy), (mx, my), (ox, oy)], s["brow_w"], sd,
                                      taper=4, taper_end=9, swell=0.6, color=s["brow_color"]))
            if e["brow_in"] > 5:  # knot between the brows
                out.append(pen.fine([(side * 4, by + e["brow_in"] - 8), (side * 6, by + e["brow_in"] - 1)], 2.2, sd + 3))
            if e["brow_in"] < -8:  # worry lines
                out.append(pen.fine([(side * 3, by - 2), (side * 7, by - 14)], 2.0, sd + 4))
        return "".join(out)

    # ---------------------------------------------------------------- nose
    def _nose(self, pen, e):
        s = self.spec
        sd = s["seed"] + 300
        ny = s["nose_y"]
        nw = s["nose_w"] * (1 + 0.18 * e["flare"])
        b = s["nose_bulb"]
        top = s["eye_y"] - 2
        skin = s["skin"]
        pts = [(-5, top), (-nw * 0.55, ny - 14 * s["nose_len"]), (-nw * 1.05, ny + 2), (-nw * 0.8, ny + 11 * b),
               (0, ny + 14 * b), (nw * 0.8, ny + 11 * b), (nw * 1.05, ny + 2), (nw * 0.55, ny - 14 * s["nose_len"]),
               (5, top)]
        out = [pen.fill(pts, skin["base"], sd, 0.3)]
        ld = s["light_dir"]
        shade = [(ld * 3, top + 4), (ld * nw * 0.55, ny - 14), (ld * nw * 1.05, ny + 2), (ld * nw * 0.8, ny + 11 * b),
                 (ld * 2, ny + 13 * b)]
        out.append(pen.fill(shade, skin["dark"], sd + 1, 0.3))
        out.append(pen.fill(blob(-ld * nw * 0.25, ny + 1, nw * 0.32, 5.5 * b, sd + 2, 0.1, 8), skin["light"], sd + 2))
        out.append(pen.fill([(-ld * 2, top + 8), (-ld * 4.5, ny - 10), (-ld * 1, ny - 6)], skin["light"], sd + 3))
        # cast shadow under nose, hard edged
        out.append(pen.fill([(ld * 2, ny + 13 * b), (ld * nw * 1.3, ny + 8), (ld * nw * 0.6, ny + 20), (-ld * 4, ny + 17)],
                            skin["dark"], sd + 4, 0.3))
        # ink: lower contour + bridge on shadow side
        out.append(pen.stroke([(-nw * 0.62, ny - 8), (-nw * 1.08, ny + 2), (-nw * 0.82, ny + 11 * b),
                               (-nw * 0.3, ny + 13 * b)], s["ink_w"] * 0.95, sd + 5))
        out.append(pen.stroke([(nw * 0.3, ny + 13 * b), (nw * 0.82, ny + 11 * b), (nw * 1.08, ny + 2),
                               (nw * 0.62, ny - 8)], s["ink_w"] * 0.95, sd + 6))
        out.append(pen.stroke([(ld * 4, top + 6), (ld * nw * 0.45, ny - 12), (ld * nw * 0.62, ny - 6)],
                              s["ink_w"] * 0.8, sd + 7))
        out.append(pen.fine([(-nw * 0.25, ny + 12 * b), (0, ny + 14.5 * b), (nw * 0.25, ny + 12 * b)], 2.4, sd + 8))
        for side in (-1, 1):
            fr = 1 + 0.45 * e["flare"]
            out.append(pen.fill(ellipse_pts(side * nw * 0.45, ny + 8 * b, 3.6 * fr, 2.3 * fr, 8, rot=side * 0.4),
                                INK, sd + 9 + side, 0.2))
        # pores on the bulb
        out.append(tx.dots_in(pen.p(blob(0, ny + 2, nw * 0.7, 7, sd + 12, 0.1, 8)), 4, sd + 13, rad=0.95 * pen.ws, margin=1))
        return "".join(out)

    # ----------------------------------------------------------- folds/jowls
    def _folds(self, pen, e, J):
        s = self.spec
        sd = s["seed"] + 400
        out = []
        my, ny, nw, mw = s["mouth_y"], s["nose_y"], s["nose_w"], s["mouth_hw"] * e["mouth_w"]
        f = s["folds"]
        if f <= 0:
            return ""
        for side in (-1, 1):
            c = e["corner"]
            start = (side * nw * 1.25, ny + 2)
            mid = (side * (mw + 8 + 4 * e["cheek"]), (ny + my) / 2 + 6 - 3 * e["cheek"])
            end = J([(side * (mw + 9), my + 10 + c * 0.5)])[0]
            out.append(pen.stroke([start, mid, end], s["ink_w"] * (0.6 + 0.35 * f), sd + side,
                                  taper=3, taper_end=9))
            if s["jowl"] > 0:
                jp = J([(side * (mw + 10), my + 16), (side * (mw + 18 + s["jowl"] * 0.3), my + 34),
                        (side * (mw + 14 + s["jowl"] * 0.4), my + 48)])
                out.append(pen.stroke(jp, s["ink_w"] * 0.85, sd + 5 + side, taper=4, taper_end=12))
                if s["age"] > 0.6:
                    out.append(pen.fine(J([(side * (mw + 22), my - 2), (side * (mw + 30), my + 18)]), 2.2, sd + 8 + side))
        return "".join(out)

    # ---------------------------------------------------------------- muzzle
    def _muzzle(self, pen, e, J):
        """Monkey muzzle: a raised pad around nose and mouth."""
        s = self.spec
        sd = s["seed"] + 600
        m = s["muzzle"]
        my, ny = s["mouth_y"], s["nose_y"]
        pts = J([(-m * 0.95, ny - 4), (-m * 0.62, ny - 20), (0, ny - 24), (m * 0.62, ny - 20), (m * 0.95, ny - 4),
                 (m * 1.12, my + 2), (m * 0.95, my + 26), (0, my + 36), (-m * 0.95, my + 26), (-m * 1.12, my + 2)])
        skin = s["skin"]
        out = pen.shape(pts, skin["light"], s["ink_w"] * 1.05, sd)
        out += pen.fine([(-3, ny + 16), (-4, my - 8)], 2.2, sd + 9) + pen.fine([(3, ny + 16), (4, my - 8)], 2.2, sd + 10)
        out += pen.stroke([(-s["W"] * 0.62, s["brow_y"] + 4), (0, s["brow_y"] - 4), (s["W"] * 0.62, s["brow_y"] + 4)], 4.2, sd + 11)
        ld = s["light_dir"]
        out += pen.fill(J([(ld * m * 0.35, ny - 20), (ld * m * 0.85, ny - 18), (ld * m * 1.08, my), (ld * m * 0.7, my + 22),
                           (ld * m * 0.45, my + 10)]), skin["base"], sd + 1, 0.3)
        out += tx.dots_in(pen.p(J([(-m * 0.9, my - 12), (-m * 0.3, ny + 18), (-m * 0.6, my + 10)])), 5, sd + 2, rad=1.1 * pen.ws, margin=0)
        out += tx.dots_in(pen.p(J([(m * 0.9, my - 12), (m * 0.3, ny + 18), (m * 0.6, my + 10)])), 5, sd + 3, rad=1.1 * pen.ws, margin=0)
        return out

    # ---------------------------------------------------------------- mouth
    def _mouth(self, pen, e, J):
        s = self.spec
        sd = s["seed"] + 500
        my = s["mouth_y"]
        hw = s["mouth_hw"] * e["mouth_w"]
        c = e["corner"]
        jaw = e["jaw"]
        skin = s["skin"]
        lip = s["lip"]
        kind = e["mouth"]
        out = []
        n = 9

        def curve(cy_corner, cy_mid, p=2.0, width=hw):
            return [(-width + 2 * width * i / (n - 1),
                     cy_corner + (cy_mid - cy_corner) * (1 - abs(-1 + 2 * i / (n - 1)) ** p)) for i in range(n)]

        if kind in ("neutral", "smile", "smirk", "frown"):
            if kind == "smirk":
                pts = [(-hw, my + 1), (-hw * 0.3, my + 2), (hw * 0.4, my - 1), (hw * 1.1, my - 7)]
                low = [(-hw * 0.4, my + 7 * lip), (hw * 0.2, my + 7.5 * lip), (hw * 0.6, my + 4)]
            elif kind == "smile":
                pts = curve(my - 5 + c, my + 2)
                low = [(-hw * 0.45, my + 8 * lip), (0, my + 9 * lip), (hw * 0.45, my + 8 * lip)]
            elif kind == "frown":
                pts = curve(my + 6 + c * 0.3, my - 1, p=1.6)
                low = [(-hw * 0.45, my + 5 * lip), (0, my + 4 * lip), (hw * 0.45, my + 5 * lip)]
            else:
                pts = curve(my + c, my + 1.5, p=1.5)
                low = [(-hw * 0.45, my + 7.5 * lip), (0, my + 9 * lip), (hw * 0.45, my + 7.5 * lip)]
            # lip rim: upper lip shadow, lower lip light
            up = [(x, y - (5.5 * lip) * (1 - abs(x / hw) ** 1.4)) for x, y in pts]
            out.append(pen.fill(pts + list(reversed(up)), skin["dark"], sd, 0.2))
            lowpoly = J([pts[1], low[0], low[1], low[2], pts[-2]])
            out.append(pen.fill(lowpoly, skin["light"], sd + 1, 0.2))
            out.append(pen.stroke(pts, s["ink_w"] * 0.95, sd + 2, taper=3, taper_end=4))
            out.append(pen.fine(J(low), 2.3, sd + 3))
            out.append(pen.fine([(x, y) for x, y in up[2:-2]], 1.8, sd + 4))
            if kind == "frown":
                out.append(pen.fine(J([(-6, my + 16), (0, my + 13), (6, my + 16)]), 2, sd + 5))
            if s["fangs"]:
                for side in (-1, 1):
                    out.append(pen.shape([(side * hw * 0.55, pts[2][1]), (side * hw * 0.7, pts[2][1] + 8),
                                          (side * hw * 0.42, pts[2][1] + 1)], TOOTH, 2.0, sd + 6 + side))
            return "".join(out)

        # ---- open mouths
        if kind == "grin":
            upper = curve(my - 7 + c, my - 2, p=2.2, width=hw * 1.12)
            lower = curve(my - 7 + c, my + 10 + jaw, p=2.6, width=hw * 1.12)
            gum_h, ut, lt, tongue = 4.5, 9.5, 5.5, True
        elif kind == "shock":
            ow = hw * 0.7
            oh = 9 + jaw
            cy0 = my + 2 + jaw * 0.35
            upper = [(ow * math.cos(math.pi - math.pi * i / (n - 1)), cy0 - (oh * 0.55) * math.sin(math.pi * i / (n - 1)) * 0.75 - 2)
                     for i in range(n)]
            lower = [(ow * math.cos(math.pi - math.pi * i / (n - 1)) * 1.02, cy0 + (oh * 0.55) * math.sin(math.pi * i / (n - 1)) ** 0.8)
                     for i in range(n)]
            upper = [(x, y) for x, y in upper]
            gum_h, ut, lt, tongue = 2.0, 7.5, 6.0, True
        elif kind == "snarl":
            upper = curve(my + 2 + c, my - 6, p=3.5, width=hw * 1.05)
            lower = curve(my + 4 + c, my + 6 + jaw, p=3.5, width=hw * 1.05)
            gum_h, ut, lt, tongue = 4.0, 7.0, 7.0, False
        elif kind == "shout":
            upper = curve(my + 1, my - 7, p=2.5, width=hw * 1.0)
            lower = curve(my + 3 + jaw * 0.3, my + 8 + jaw, p=2.6, width=hw * 0.95)
            gum_h, ut, lt, tongue = 3.0, 7.5, 6.5, True
        else:  # small open
            upper = curve(my + c * 0.5, my - 2, p=1.8, width=hw * 0.62)
            lower = curve(my + c * 0.5, my + 4 + jaw, p=2.4, width=hw * 0.62)
            gum_h, ut, lt, tongue = 0.0, 4.5 if jaw > 6 else 0, 0, jaw > 8
        if kind != "shock":
            lower = J(lower)
        interior = upper + list(reversed(lower))[1:-1]
        P = pen.p(interior)
        cid = uid("mo")
        body = [pen.fill(interior, MOUTH_DARK, sd, 0.2)]
        if tongue:
            lw = abs(lower[-1][0] - lower[0][0])
            ly = max(y for _, y in lower)
            body.append(pen.fill(blob(0, ly - 3, lw * 0.32, 7 + jaw * 0.12, sd + 1, 0.08, 10), TONGUE, sd + 1))
            body.append(pen.fine([(0, ly - 9 - jaw * 0.1), (0, ly - 2)], 1.8, sd + 2))
        # gums + upper teeth hang from upper inner lip
        if gum_h > 0:
            gp = [(x, y - 3) for x, y in upper] + [(x, y + gum_h) for x, y in reversed(upper)]
            body.append(pen.fill(gp, GUM, sd + 3, 0.2))
        teeth = []
        if ut > 0:
            nt = 6 if hw > 18 else 5
            xs0 = upper[0][0] + 3
            xs1 = upper[-1][0] - 3
            tw = (xs1 - xs0) / nt
            for i in range(nt):
                x0 = xs0 + i * tw + 0.6
                x1 = x0 + tw - 1.2
                yc = _interp(upper, (x0 + x1) / 2) + gum_h - 0.5
                h = ut * (1.0 if 0 < i < nt - 1 else 0.85)
                tp = [(x0, yc - 2), (x1, yc - 2), (x1, yc + h * 0.8), ((x0 + x1) / 2, yc + h), (x0, yc + h * 0.8)]
                teeth.append(pen.fill(tp, TOOTH, sd + 10 + i, 0.15))
                teeth.append(pen.fine([(x1, yc + 0.5), (x1, yc + h * 0.7), ((x0 + x1) / 2 + 1, yc + h)], 1.4, sd + 30 + i))
        if lt > 0:
            nt = 5
            xs0 = lower[0][0] + 5
            xs1 = lower[-1][0] - 5
            tw = (xs1 - xs0) / nt
            for i in range(nt):
                x0 = xs0 + i * tw + 0.6
                x1 = x0 + tw - 1.2
                yc = _interp(lower, (x0 + x1) / 2) - 0.5
                h = lt
                tp = [(x0, yc + 2), (x0, yc - h * 0.8), ((x0 + x1) / 2, yc - h), (x1, yc - h * 0.8), (x1, yc + 2)]
                teeth.append(pen.fill(tp, TOOTH, sd + 50 + i, 0.15))
                teeth.append(pen.fine([(x1, yc), (x1, yc - h * 0.7)], 1.3, sd + 60 + i))
        if s["fangs"]:
            for side in (-1, 1):
                x = side * abs(upper[0][0]) * 0.62
                yc = _interp(upper, x) + gum_h
                teeth.append(pen.shape([(x - 3, yc - 1), (x + 3, yc - 1), (x + side * 1, yc + ut + 7)], TOOTH, 1.8, sd + 80 + side))
        body += teeth
        out.append(f'<clipPath id="{cid}"><path d="{fmt(P)}"/></clipPath><g clip-path="url(#{cid})">{"".join(body)}</g>')
        # lip rim: upper lip band + lower lip band, inked
        ulip = [(x, y - (5 * lip) * (1 - abs(x / max(hw, 1)) ** 2) - 1.5) for x, y in upper]
        out.append(pen.fill(upper + list(reversed(ulip)), skin["dark"], sd + 90, 0.2))
        llip = [(x, y + (6.5 * lip) * (1 - abs(x / max(hw, 1)) ** 2) + 1.5) for x, y in lower]
        out.append(pen.fill(lower + list(reversed(llip)), skin["light"], sd + 91, 0.2))
        out.append(pen.contour(interior, s["ink_w"] * 0.95, sd + 92, breaks=2))
        out.append(pen.fine(ulip[1:-1], 2.0, sd + 93))
        out.append(pen.fine(llip[1:-1], 2.2, sd + 94))
        return "".join(out)


def _interp(curve, x):
    xs = [p[0] for p in curve]
    ys = [p[1] for p in curve]
    if x <= xs[0]:
        return ys[0]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / max(xs[i + 1] - xs[i], 1e-6)
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]
