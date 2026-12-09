"""Surfaces, slabs and cloth, on top of meshkit.py. Angles in degrees, 0 = front, 90 = hero's left."""
import math

import bpy
from mathutils import Matrix, Vector
from meshkit import MATERIALS, _part, axis_frame, loft, oval, ring, set_palette  # noqa: F401

part = _part


class Surf:
    """Stack of ovals. rows: (z, half width, half depth, centre x, centre y). Builds a loft and gives points on it."""

    def __init__(self, rows, n=12, e=2.6):
        self.rows, self.n, self.e = [tuple(r) + (0,) * (5 - len(r)) for r in rows], n, e

    def loft(self, mats, **kw):
        return loft([ring(oval(self.n, w, d, self.e), z, x, y) for z, w, d, x, y in self.rows], mats, **kw)

    def at(self, deg, z, off=0.0):
        rows = self.rows
        for lo, hi in zip(rows, rows[1:]):
            if hi[0] > lo[0] and z <= hi[0]:
                break
        t = (z - lo[0]) / (hi[0] - lo[0]) if hi[0] > lo[0] else 1
        w, d, x, y = (a + (b - a) * min(max(t, 0), 1) for a, b in zip(lo[1:], hi[1:]))
        s, c, p = math.sin(math.radians(deg)), math.cos(math.radians(deg)), 2 / self.e
        return Vector((x + math.copysign(abs(s) ** p, s) * (w + off), y - math.copysign(abs(c) ** p, c) * (d + off), z))


def slab(front, back, mat):
    """Closed solid between two grids of points with the same shape."""
    nr, nc = len(front), len(front[0])
    verts = [p for g in (front, back) for r in g for p in r]
    i = lambda g, r, c: g * nr * nc + r * nc + c  # noqa: E731
    faces = []
    for r in range(nr - 1):
        for c in range(nc - 1):
            q = [(r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)]
            faces += [[i(0, *p) for p in q], [i(1, *p) for p in reversed(q)]]
    rim = ([(0, c) for c in range(nc)] + [(r, nc - 1) for r in range(1, nr)] +
           [(nr - 1, c) for c in range(nc - 2, -1, -1)] + [(r, 0) for r in range(nr - 2, 0, -1)])
    for a, b in zip(rim, rim[1:] + rim[:1]):
        faces.append([i(0, *a), i(1, *a), i(1, *b), i(0, *b)])
    return _part(verts, faces, [mat] * len(faces))


def cloth(point, nu, nv, thick, mat):
    """Thick sheet. point(u, v), u -1 to 1 towards +X and v 0 to 1 down, is the side near the body; it thickens to the back."""
    us = nu if isinstance(nu, list) else [2 * i / nu - 1 for i in range(nu + 1)]
    vs, nu = nv if isinstance(nv, list) else [i / nv for i in range(nv + 1)], len(us) - 1
    nv = len(vs) - 1
    front = [[Vector(point(u, v)) for u in us] for v in vs]
    back = []
    for r, row in enumerate(front):
        back.append([])
        for c, p in enumerate(row):
            du = row[min(c + 1, nu)] - row[max(c - 1, 0)]
            dv = front[min(r + 1, nv)][c] - front[max(r - 1, 0)][c]
            back[-1].append(p - dv.cross(du).normalized() * thick)
    return slab(front, back, mat)


def cut(ob, tool):
    mod = ob.modifiers.new("c", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "MANIFOLD", tool
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool)
    return ob


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def start(palette):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    set_palette(palette)
