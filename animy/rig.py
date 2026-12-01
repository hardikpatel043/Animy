"""Jointed cut-out rig.

A Character owns Parts.  Each Part has a pivot at its local origin, a parent
and an attach point in the parent's local frame.  A Pose sets joint angles,
drawing variants (expression head, hand shape, arm bend, body pose) and
offsets.  `assemble_svg` builds a single SVG (design sheet / stills);
`layers` returns per-part placements for the raster compositor.
"""
import math
import numpy as np

from .ink import Pen


class Part:
    def __init__(self, name, draw, box, parent=None, attach=(0, 0), z=0, attach_fn=None):
        self.name = name
        self.draw = draw          # draw(pen, variant) -> svg (local units, pivot at 0,0)
        self.box = box            # (x0, y0, x1, y1) local units, generous
        self.parent = parent
        self.attach = attach      # point in parent's local frame (or fn(parent_variant))
        self.attach_fn = attach_fn
        self.z = z


def mat(tx=0, ty=0, rot=0.0, sx=1.0, sy=None):
    sy = sx if sy is None else sy
    c, s = math.cos(rot), math.sin(rot)
    return np.array([[c * sx, -s * sy, tx], [s * sx, c * sy, ty], [0, 0, 1.0]])


class Character:
    def __init__(self, name, parts, default_pose):
        self.name = name
        self.parts = {p.name: p for p in parts}
        self.default = default_pose

    def resolve(self, pose):
        P = dict(self.default)
        for k, v in pose.items():
            if isinstance(v, dict) and isinstance(P.get(k), dict):
                d = dict(P[k]); d.update(v); P[k] = d
            else:
                P[k] = v
        return P

    def world(self, pose, root=None):
        """Return {part: (matrix, variant)} in character units (root at hip)."""
        P = self.resolve(pose)
        root = root if root is not None else np.eye(3)
        out = {}

        def get(name):
            if name in out:
                return out[name][0]
            part = self.parts[name]
            ang = math.radians(P.get("rot", {}).get(name, 0.0))
            off = P.get("off", {}).get(name, (0, 0))
            sc = P.get("scale", {}).get(name, (1.0, 1.0))
            if part.parent is None:
                M = root @ mat(off[0], off[1], ang, sc[0], sc[1])
            else:
                PM = get(part.parent)
                pv = P.get("var", {}).get(part.parent)
                a = part.attach_fn(pv) if part.attach_fn else part.attach
                inh = a[2] if len(a) > 2 else 0.0
                M = PM @ mat(a[0] + off[0], a[1] + off[1]) @ mat(0, 0, ang + inh, sc[0], sc[1])
            out[name] = (M, P.get("var", {}).get(name))
            return M

        for n in self.parts:
            if n in P.get("hide", ()):
                continue
            get(n)
        for n in P.get("hide", ()):
            out.pop(n, None)
        return out, P

    def order(self, P):
        zo = P.get("z", {})
        names = [n for n in self.parts if n not in P.get("hide", ())]
        return sorted(names, key=lambda n: zo.get(n, self.parts[n].z))

    def assemble_svg(self, pose, x, y, scale=1.0):
        """Draw the whole posed character as one SVG fragment at (x,y)."""
        W, P = self.world(pose)
        body = []
        for n in self.order(P):
            if n not in W:
                continue
            M, var = W[n]
            part = self.parts[n]
            pen = Pen(scale)
            svg = part.draw(pen, var)
            # place: world = T(x,y) * S(scale) * M ; part drawn already in scaled units,
            # so conjugate: T(x,y) * S * M * S^-1
            a, b, c, d, e, f = M[0, 0], M[1, 0], M[0, 1], M[1, 1], M[0, 2] * scale, M[1, 2] * scale
            body.append(f'<g transform="translate({x:.2f},{y:.2f}) matrix({a:.5f},{b:.5f},{c:.5f},{d:.5f},{e:.2f},{f:.2f})">{svg}</g>')
        return "".join(body)
