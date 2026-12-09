"""Curved, detailed shapes, on top of kit15.py. Hero faces -Y, hero's left is +X."""
import math
from pathlib import Path  # noqa: F401

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit15
from kit15 import Surf, axis_frame, cloth, cut, loft, oval, rx, ry, rz, slab, start  # noqa: F401


PAINT = []  # painted detail, see paint.py


def paint(kind, on, **how):
    if "points" in how:
        how["points"] = [list(p) for p in how["points"]]
    PAINT.append(dict(kind=kind, on=on if isinstance(on, list) else [on], **how))


def spline(rows, k):
    """k steps per gap through rows of numbers, without overshoot. Two rows with the same first number keep a hard step."""
    runs, run = [], [rows[0]]
    for a, b in zip(rows, rows[1:]):
        if abs(b[0] - a[0]) < 1e-6:
            runs.append(run)
            run = []
        run.append(b)
    runs.append(run)
    out = []
    for run in runs:
        if len(run) == 1:
            out.append(tuple(run[0]))
            continue
        h = [b[0] - a[0] for a, b in zip(run, run[1:])]
        cols = []
        for c in range(1, len(run[0])):
            d = [(b[c] - a[c]) / s for a, b, s in zip(run, run[1:], h)]
            m = [d[0]] + [0 if x * y <= 0 else 2 * x * y / (x + y) for x, y in zip(d, d[1:])] + [d[-1]]
            cols.append(m)
        for i, s in enumerate(h):
            for j in range(k):
                t = j / k
                a, b = run[i], run[i + 1]
                f = (2 * t**3 - 3 * t**2 + 1, (t**3 - 2 * t**2 + t) * s, 3 * t**2 - 2 * t**3, (t**3 - t**2) * s)
                out.append((a[0] + t * s, *(f[0] * a[c] + f[1] * cols[c - 1][i] + f[2] * b[c] + f[3] * cols[c - 1][i + 1] for c in range(1, len(a)))))
        out.append(tuple(run[-1]))
    return out


class Form(Surf):
    """Smooth body of ovals through a few rows: (z, half width, half depth, centre x, centre y)."""

    def __init__(self, rows, n=28, e=2.3, k=2):
        rows = [tuple(r) + (0,) * (5 - len(r)) for r in rows]
        self.gaps = [1 if abs(b[0] - a[0]) < 1e-6 else k for a, b in zip(rows, rows[1:])]
        super().__init__(spline(rows, k), n, e)

    def make(self, mats, bump=None, **kw):
        """mats: one name or one per gap of the first rows. bump(angle, z): distance to push the skin out."""
        mats = mats if isinstance(mats, str) else [m for m, g in zip(mats, self.gaps) for _ in range(g)]
        if not bump:
            return self.loft(mats, **kw)
        rings = [[self.at_row(r, 360 * i / self.n, bump) for i in range(self.n)] for r in self.rows]
        return loft(rings, mats, **kw)

    def at_row(self, row, deg, bump):
        z, w, d, x, y = row
        s, c, p, o = math.sin(math.radians(deg)), math.cos(math.radians(deg)), 2 / self.e, bump(deg, z)
        return Vector((x + math.copysign(abs(s) ** p, s) * (w + o), y - math.copysign(abs(c) ** p, c) * (d + o), z))


def facing(surf, deg, z):
    """Direction straight out of a Surf."""
    a = surf.at(deg + 2, z) - surf.at(deg - 2, z)
    b = surf.at(deg, z + 0.05) - surf.at(deg, z - 0.05)
    return a.cross(b).normalized()


def scales(surf, lo, hi, n, rows, lift, mat):
    """Sleeve of raised diamond scales on a Surf, from height lo to hi."""
    pts = [[surf.at(360 * k / n, lo + (hi - lo) * i / rows, 0.05 + (lift if (i + k) % 2 else 0)) for k in range(n)] for i in range(rows + 1)]
    v, f = [p for r in pts for p in r], []
    for i in range(rows):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            c, d = b + n, a + n
            f += [(a, b, c), (a, c, d)] if (i + k) % 2 == 0 else [(a, b, d), (b, c, d)]
    f += [tuple(range(n)), tuple(rows * n + k for k in range(n))]
    return kit15.part(v, f, [mat] * len(f))


def _line(points, k):
    """Curve through (angle, bottom, top) style tuples, even steps."""
    n = len(points) - 1
    return spline([(i, *p) for i, p in enumerate(points)], k) if n else [(0, *points[0])]


def shell(front, back, mat):
    """Like slab(), for a back that is hidden inside the body: the back is one flat lid, which saves almost half the triangles."""
    nr, nc = len(front), len(front[0])
    rim = ([(0, c) for c in range(nc)] + [(r, nc - 1) for r in range(1, nr)] +
           [(nr - 1, c) for c in range(nc - 2, -1, -1)] + [(r, 0) for r in range(nr - 2, 0, -1)])
    verts = [p for r in front for p in r] + [back[r][c] for r, c in rim]
    i, n, base = lambda r, c: r * nc + c, len(rim), nr * nc  # noqa: E731
    faces = [[i(r, c), i(r, c + 1), i(r + 1, c + 1), i(r + 1, c)] for r in range(nr - 1) for c in range(nc - 1)]
    faces += [[i(*rim[k]), base + k, base + (k + 1) % n, i(*rim[(k + 1) % n])] for k in range(n)]
    mid = len(verts)
    verts.append(sum((verts[base + k] for k in range(n)), Vector()) / n)
    faces += [[mid, base + (k + 1) % n, base + k] for k in range(n)]
    return kit15.part(verts, faces, [mat] * len(faces))


def plate(surf, outline, mat, lift=0.2, sink=0.3, rim=0.12, k=2, nv=4, puff=0.0):
    """Raised, rounded armour plate. outline: (angle, bottom z, top z) from one side to the other. puff: extra height in the middle."""
    cols = [c[1:] for c in _line(outline, k)]
    lim = [0, rim] + [rim + (1 - 2 * rim) * i / (nv - 1) for i in range(1, nv - 1)] + [1 - rim, 1]
    front, back = [], []
    last = len(cols) - 1
    for v in lim:
        f, b = [], []
        for c, (a, lo, hi) in enumerate(cols):
            edge = v in (0, 1) or c in (0, last)
            u = c / last
            up = lift * 0.35 if edge else lift + puff * math.sin(math.pi * u) * math.sin(math.pi * v)
            z = lo + (hi - lo) * v
            f.append(surf.at(a, z, up))
            b.append(surf.at(a, z, -sink))
        front.append(f)
        back.append(b)
    return shell(front, back, mat)


def rope(points, sizes, mat, n=10, k=4, front=(0, -1, 0), e=2.0):
    """Rounded skin along a smooth curve. sizes: (half across, half along front) per point, or one pair."""
    if isinstance(sizes, tuple):
        sizes = [sizes] * len(points)
    rows = _curve([(*p, *s) for p, s in zip(points, sizes)], k)
    pts = [Vector(r[:3]) for r in rows]
    rings = []
    for i, r in enumerate(rows):
        m = axis_frame(pts[i], pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)], front(i, pts[i]) if callable(front) else front)
        rings.append([m @ Vector((x, y, 0)) for x, y in oval(n, r[3], r[4], e)])
    return loft(rings, mat)


def _curve(rows, k):
    """Catmull-Rom through tuples."""
    out = []
    for i in range(len(rows) - 1):
        a, b, c, d = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, len(rows) - 1)]
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t**3)
                             for p, q, r, s in zip(a, b, c, d)))
    return out + [tuple(rows[-1])]


def ball(centre, radii, mat, n=20, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(n * 2 // 3, 6), radius=1)
    bm.transform(Matrix.Translation(Vector(centre)) @ (rot or Matrix()) @ Matrix.Diagonal((*radii, 1)))
    return _take(bm, mat)


def box(centre, size, bevel, mat, rot=None, taper=(1, 1), seg=3):
    """Box with rounded edges. taper: x and y size of the top compared with the bottom."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        t = taper if v.co.z > 0 else (1, 1)
        v.co = Vector((v.co.x * size[0] * t[0], v.co.y * size[1] * t[1], v.co.z * size[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, profile=0.5, affect="EDGES")
    bm.transform(Matrix.Translation(Vector(centre)) @ (rot or Matrix()))
    return _take(bm, mat)


def _take(bm, mat):
    bm.verts.index_update()
    verts, faces = [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return kit15.part(verts, faces, [mat] * len(faces))


def lathe(centre, rings, mat, n=24, axis=(0, -1, 0), up=(0, 0, 1)):
    """Round piece. rings: (distance along axis, radius), back to front."""
    m = axis_frame(centre, axis, up)
    return loft([[m @ Vector((x, y, h)) for x, y in oval(n, r, r)] for h, r in rings], mat)


def prism(outline, thick, mat, frame=None, bevel=0.0, seg=2):
    """Flat shape with rounded edges. outline: (x, y) in the frame, thick along the frame's z, centred."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, -thick / 2)) for x, y in outline])
    up = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, verts=[v for v in up if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, thick))
    if bevel:
        rims = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=rims, offset=bevel, segments=seg, profile=0.5, affect="EDGES")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.transform(frame or Matrix())
    return _take(bm, mat)


def slim(ob, ratio):
    """Fast reduction of one part. Run before the union: afterwards it would smear the colour borders."""
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)


def melt(parts, mat, voxel, smooth=4, faces=2000):
    """Parts melted into one soft skin of about so many faces, as if sculpted from one lump."""
    ob = parts[0]
    bpy.context.view_layer.objects.active = ob
    for other in parts[1:]:
        mod = ob.modifiers.new("u", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "UNION", "MANIFOLD", other
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(other)
    mod = ob.modifiers.new("r", "REMESH")
    mod.mode, mod.voxel_size = "VOXEL", voxel
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod = ob.modifiers.new("s", "SMOOTH")
    mod.factor, mod.iterations = 0.5, smooth
    bpy.ops.object.modifier_apply(modifier=mod.name)
    slim(ob, min(1, faces / (2 * len(ob.data.polygons))))
    verts = [v.co.copy() for v in ob.data.vertices]
    faces = [list(p.vertices) for p in ob.data.polygons]
    bpy.data.objects.remove(ob)
    return kit15.part(verts, faces, [mat] * len(faces))


def seam(surf, points, size, mat, lift=0.0, n=6):
    """Thin raised line along (angle, z) points on a Surf."""
    return rope([surf.at(a, z, lift) for a, z in points], (size, size), mat, n, 4)
