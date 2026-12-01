"""Frame compositor.

Parts and sprites are rendered once at 2x their scale bucket onto their own
transparent layer (pivot + padding both sides), cached, and drawn to the
output with one affine transform each: camera @ actor @ joint chain @ part.
Set layers are cached at 1.5x and moved at depth-dependent rates.
"""
import hashlib
import math
import os
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
from PIL import Image, ImageFilter

from .ink import Pen, svg_doc
from .raster import rasterize, CACHE
from .rig import mat
from . import sets as SETS

W, H = 1080, 1920
BUCKETS = [0.3, 0.42, 0.6, 0.85, 1.2, 1.7, 2.4, 3.4, 4.8]
PAD = 18
SET_RES = 1.5

_mem = {}


def _code_version():
    import glob
    h = hashlib.sha1()
    base = os.path.dirname(__file__)
    for f in sorted(glob.glob(os.path.join(base, "*.py")) + glob.glob(os.path.join(base, "cast", "*.py"))):
        if f.endswith(("compositor.py", "post.py", "anim.py")):
            continue
        h.update(open(f, "rb").read())
    return h.hexdigest()[:10]


CODE_V = _code_version()


def bucket(e):
    for b in BUCKETS:
        if b >= e * 0.97:
            return b
    return BUCKETS[-1]


def _cached(key, make):
    if key in _mem:
        return _mem[key]
    h = hashlib.sha1((key + "|" + CODE_V).encode()).hexdigest()
    path = os.path.join(CACHE, "k_" + h + ".png")
    im = None
    if os.path.exists(path):
        try:
            im = Image.open(path).convert("RGBA")
        except Exception:
            im = None
    if im is None:
        im = make()
        tmp = f"{path}.{os.getpid()}.tmp.png"
        im.save(tmp)
        os.replace(tmp, path)
    _mem[key] = im
    if len(_mem) > 900:
        for k in list(_mem)[:300]:
            _mem.pop(k, None)
    return im


def render_local(draw, box, sb, key):
    """draw(pen) -> svg in local units; box in local units.  Returns (img, pivot_px, res)."""
    x0, y0, x1, y1 = box
    while max(x1 - x0, y1 - y0) * 2.0 * sb > 6400 and sb > BUCKETS[0]:
        sb = BUCKETS[max(0, BUCKETS.index(sb) - 1)]
    res = 2.0 * sb
    w = int(math.ceil((x1 - x0) * res + 2 * PAD))
    h = int(math.ceil((y1 - y0) * res + 2 * PAD))
    px, py = PAD - x0 * res, PAD - y0 * res

    def make():
        pen = Pen(res, px, py)
        pen.ws = 2.0 * sb ** 0.22
        return rasterize(svg_doc(draw(pen), w, h), 1, cache=False)
    return _cached(f"{key}|{sb}", make), (px, py), res


# --------------------------------------------------------------- scene
@dataclass
class Cam:
    x: float = 720.0
    y: float = 1200.0
    zoom: float = 1.0
    rot: float = 0.0          # degrees
    shake: tuple = (0.0, 0.0)


@dataclass
class Actor:
    char: object               # rig.Character
    pose: dict
    x: float
    y: float
    scale: float = 1.0
    rot: float = 0.0           # degrees, about the actor origin (hips)
    flip: bool = False
    z: float = 0.0
    depth: float = 1.0
    sy: float = 1.0            # breathing squash
    alpha: float = 1.0


@dataclass
class Sprite:
    key: str
    draw: Callable             # draw(pen) -> svg
    box: tuple
    x: float
    y: float
    scale: float = 1.0
    rot: float = 0.0
    z: float = 0.0
    depth: float = 1.0
    flip: bool = False
    sy: float = 1.0
    alpha: float = 1.0
    screen: bool = False       # if True x,y are screen coords (ignores camera)


@dataclass
class Scene:
    set: str
    cam: Cam
    items: list = field(default_factory=list)
    set_kw: dict = field(default_factory=dict)
    defocus: float = 0.0       # px blur of the set behind the action
    whip: float = 0.0          # 0..1 directional blur amount
    whip_dir: tuple = (1.0, 0.0)
    flash: float = 0.0
    tint: Optional[tuple] = None


# --------------------------------------------------------------- set layers
DEPTH = {"sky": 0.15, "back": 0.45, "mid": 1.0, "fore": 1.2}


def set_layer(name, layer, kw):
    key = f"set|{name}|{layer}|{sorted(kw.items())}|{SET_RES}"

    def make():
        L = SETS.SETS[name](**kw)
        body = L[layer]
        sw, sh = int(SETS.SW * SET_RES), int(SETS.SH * SET_RES)
        return rasterize(svg_doc(body, sw, sh, (0, 0, SETS.SW, SETS.SH)), 1, cache=False)
    return _cached(key, make)


def cam_matrix(cam, depth):
    """World(set units) -> screen for a layer at given depth."""
    z = 1.0 + (cam.zoom - 1.0) * min(1.0, depth) ** 0.7
    if depth > 1:
        z = cam.zoom * (1 + 0.12 * (depth - 1) * cam.zoom)
    cx = 720 + (cam.x - 720) * depth
    cy = 1200 + (cam.y - 1200) * depth
    # clamp inside the set
    hw, hh = W / 2 / z, H / 2 / z
    cx = min(max(cx, hw), SETS.SW - hw)
    cy = min(max(cy, hh), SETS.SH - hh)
    sx, sy = cam.shake
    return (mat(W / 2 + sx, H / 2 + sy) @ mat(0, 0, math.radians(cam.rot), z) @ mat(-cx, -cy)), z


def _affine_draw(canvas, src, A, alpha=1.0, resample=Image.BICUBIC):
    """Draw src (RGBA) onto canvas through 3x3 matrix A (src px -> canvas px)."""
    w, h = src.size
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float).T
    P = A @ corners
    x0, y0 = int(math.floor(P[0].min())) - 1, int(math.floor(P[1].min())) - 1
    x1, y1 = int(math.ceil(P[0].max())) + 1, int(math.ceil(P[1].max())) + 1
    X0, Y0 = max(x0, 0), max(y0, 0)
    X1, Y1 = min(x1, canvas.width), min(y1, canvas.height)
    if X1 <= X0 or Y1 <= Y0:
        return
    T = np.linalg.inv(A) @ mat(X0, Y0)
    coeffs = (T[0, 0], T[0, 1], T[0, 2], T[1, 0], T[1, 1], T[1, 2])
    patch = src.transform((X1 - X0, Y1 - Y0), Image.AFFINE, coeffs, resample=resample)
    if alpha < 1.0:
        a = patch.getchannel("A").point(lambda v: int(v * alpha))
        patch.putalpha(a)
    canvas.alpha_composite(patch, (X0, Y0))


def _scale_of(M):
    return math.sqrt(abs(np.linalg.det(M[:2, :2])))


def draw_actor_parts(actor):
    """Yield (z, draw_fn, box, key, M_local) for every part of the actor."""
    W_, P = actor.char.world(actor.pose)
    for n in actor.char.order(P):
        if n not in W_:
            continue
        M, var = W_[n]
        part = actor.char.parts[n]
        z = P.get("z", {}).get(n, part.z)
        yield z, part.draw, part.box, f"{actor.char.name}|{n}|{var!r}", M, var


def render(scene: Scene):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    # ---- set layers sky/back/mid
    for layer in ("sky", "back", "mid"):
        im = set_layer(scene.set, layer, scene.set_kw)
        M, _ = cam_matrix(scene.cam, DEPTH[layer])
        _affine_draw(canvas, im, M @ mat(0, 0, 0, 1 / SET_RES), resample=Image.BILINEAR)
    # items that sit in the set (depth<1) drawn before defocus
    items = sorted(scene.items, key=lambda it: it.z)
    back_items = [it for it in items if it.depth < 0.95]
    front_items = [it for it in items if it.depth >= 0.95]
    for it in back_items:
        _draw_item(canvas, it, scene.cam)
    if scene.defocus > 0.3:
        canvas = canvas.filter(ImageFilter.GaussianBlur(scene.defocus))
    # ---- characters / sprites at the action depth, z-sorted across actors
    queue = []
    for it in front_items:
        if isinstance(it, Actor):
            for z, draw, box, key, M, var in draw_actor_parts(it):
                queue.append((it.z + z * 0.001, it, draw, box, key, M, var))
        else:
            queue.append((it.z, it, None, None, None, None, None))
    queue.sort(key=lambda q: q[0])
    for z, it, draw, box, key, M, var in queue:
        if isinstance(it, Actor):
            _draw_part(canvas, it, scene.cam, draw, box, key, M, var)
        else:
            _draw_item(canvas, it, scene.cam)
    # ---- foreground set layer
    im = set_layer(scene.set, "fore", scene.set_kw)
    M, _ = cam_matrix(scene.cam, DEPTH["fore"])
    _affine_draw(canvas, im, M @ mat(0, 0, 0, 1 / SET_RES), resample=Image.BILINEAR)
    out = canvas.convert("RGB")
    if scene.whip > 0.01:
        out = whip_blur(out, scene.whip, scene.whip_dir)
    if scene.flash > 0.01:
        out = Image.blend(out, Image.new("RGB", out.size, (255, 246, 220)), min(scene.flash, 1.0) * 0.8)
    if scene.tint:
        c, a = scene.tint
        out = Image.blend(out, Image.new("RGB", out.size, c), a)
    return out


def _actor_matrix(it, cam):
    C, _ = cam_matrix(cam, it.depth)
    sx = -it.scale if it.flip else it.scale
    return C @ mat(it.x, it.y) @ mat(0, 0, math.radians(it.rot)) @ mat(0, 0, 0, sx, it.scale * it.sy)


def _draw_part(canvas, actor, cam, draw, box, key, M, var):
    A = _actor_matrix(actor, cam) @ M
    e = _scale_of(A)
    sb = bucket(e)
    img, (px, py), res = render_local(lambda pen: draw(pen, var), box, sb, key)
    _affine_draw(canvas, img, A @ mat(0, 0, 0, 1 / res) @ mat(-px, -py), actor.alpha)


def _draw_item(canvas, it, cam):
    if isinstance(it, Actor):
        for z, draw, box, key, M, var in draw_actor_parts(it):
            _draw_part(canvas, it, cam, draw, box, key, M, var)
        return
    if it.screen:
        C = np.eye(3)
    else:
        C, _ = cam_matrix(cam, it.depth)
    sx = -it.scale if it.flip else it.scale
    A = C @ mat(it.x, it.y) @ mat(0, 0, math.radians(it.rot)) @ mat(0, 0, 0, sx, it.scale * it.sy)
    e = _scale_of(A)
    sb = bucket(e)
    img, (px, py), res = render_local(it.draw, it.box, sb, "spr|" + it.key)
    _affine_draw(canvas, img, A @ mat(0, 0, 0, 1 / res) @ mat(-px, -py), it.alpha)


def whip_blur(img, amt, d):
    """Directional motion blur for zoom/blur whips."""
    a = np.asarray(img).astype(np.float32)
    n = int(4 + 40 * amt)
    dx, dy = d
    L = math.hypot(dx, dy) or 1
    dx, dy = dx / L, dy / L
    acc = np.zeros_like(a)
    for k in range(n):
        s = (k - n / 2) * (1 + 60 * amt) / n
        acc += np.roll(np.roll(a, int(round(s * dy)), 0), int(round(s * dx)), 1)
    return Image.fromarray(np.clip(acc / n, 0, 255).astype(np.uint8))
