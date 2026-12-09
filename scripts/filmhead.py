"""Simple heads, hair caps, locks and hands, and ways to lay things on a curved target."""
import math

from filmshapes import Form, Matrix, Vector, ball, box, facing, loft, melt, paint, rope, rz, spline
from mathutils import noise
from mathutils.bvhtree import BVHTree

_trees = {}


def _tree(target):
    key = (target.name, len(target.data.vertices), tuple(target.data.vertices[0].co))  # names are used again
    if key not in _trees:
        _trees[key] = BVHTree.FromPolygons([v.co for v in target.data.vertices], [p.vertices for p in target.data.polygons])
    return _trees[key]


def _hit(target, x, z):
    p = _tree(target).ray_cast(Vector((x, -60, z)), Vector((0, 1, 0)))[0]
    assert p, f"point {x:.2f}, {z:.2f} misses the target"
    return p


def _lay(outline, target, mat, lift, sink):
    """Raised front shape that follows a curved target: an outline ring, an inner ring and a middle point."""
    cx, cz = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    rings = []
    for scale, up in ((1.0, -sink), (1.0, lift * 0.6), (0.88, lift), (0.45, lift)):
        rings.append([_hit(target, cx + (x - cx) * scale, cz + (z - cz) * scale) + Vector((0, -up, 0)) for x, z in outline])
    tip = _hit(target, cx, cz) + Vector((0, -lift, 0))
    return loft(rings, mat, end=tip)


def lock(target, centre, path, width, thick, mat, lift=0.0, n=6, k=1, taper=0.12):
    """Lock of hair on target. path: directions from centre, root to tip."""
    tree, pts = _tree(target), []
    c = Vector(centre)
    for d in path:
        hit = tree.ray_cast(c, Vector(d).normalized(), 99)[0]
        assert hit, "a lock misses the head"
        pts.append(hit + (hit - c).normalized() * lift)
    last = len(pts) - 1
    shape = [0.15 if i == 0 else taper if i == last else 1 - 0.35 * abs(2 * i / last - 0.9) for i in range(last + 1)]
    pts[0] -= (pts[0] - c).normalized() * (lift + thick * 0.5)  # the root starts inside the hair below
    return rope(pts, [(width * s, thick * max(s, 0.35)) for s in shape], mat, n, k, front=lambda i, p: p - c)


def push(ob, f):
    """Move each point along its normal by f(point)."""
    ob.data.update()
    normals = [v.normal.copy() for v in ob.data.vertices]
    for v, n in zip(ob.data.vertices, normals):
        v.co += n * f(v.co)
    return ob


def strands(across, freq, depth, wave=0.3):
    """Hair ridges for push(): across(point) gives the position across the strands."""
    def f(p):
        t = across(p) * freq + wave * noise.noise(p * 0.6) * 3
        return depth * (1 - 2 * abs(t - math.floor(t) - 0.5)) ** 0.7
    return f


def wig(surf, neck, top, line, thick, mat, ridge=None, shape=None, n=72, m=11, soft=0.16):
    """Hair on a head() skull. line: (angle 0 to 180, hairline as part of head height). It starts thin at the hairline.
    ridge(point): strand height, from strands(). shape(angle, v): extra height, v 0 at the hairline and 1 on top."""
    k = top - neck
    table = spline(line, 8)

    def low(a):
        a = abs((a + 180) % 360 - 180)
        for p, q in zip(table, table[1:]):
            if a <= q[0]:
                return p[1] + (q[1] - p[1]) * (a - p[0]) / (q[0] - p[0])
        return table[-1][1]

    rings = []
    for v in [-1, 0, soft * 0.4] + [soft + (1 - soft) * j / m for j in range(m + 1)]:
        row = []
        for i in range(n):
            a = 360 * i / n
            t = low(a) + (0.985 - low(a)) * max(v, 0) ** 0.8
            z = neck + t * k
            grow = min(max(v, 0) / soft, 1) ** 0.6
            p = surf.at(a, z)
            up = -0.06 * k if v < 0 else 0.012 * k + grow * (thick * k + (shape(a, v) * k if shape else 0) + (ridge(p) if ridge else 0))
            row.append(p + facing(surf, a, min(z, neck + 0.96 * k)) * up)
        rings.append(row)
    tip = sum(rings[-1], Vector()) / n
    return loft(rings, mat, end=tip + Vector((0, 0, 0.004 * k)))


def fist(centre, size, mat, s=1, grip=(0, 0, 1), back=(1, 0, 0), voxel=None, thumb=None, wrist=None, faces=1000):
    """Closed hand round a bar. grip: along the bar, towards the thumb. back: out of the back of the hand. size: width across the knuckles."""
    q = size
    g, b = Vector(grip).normalized(), Vector(back)
    b = (b - b.dot(g) * g).normalized()
    f = g.cross(b) * -s
    m = Matrix((b, f, g)).transposed().to_4x4()  # local x: back of hand, y: towards the knuckles, z: thumb side
    m.translation = Vector(centre)
    at = lambda x, y, z: m @ Vector((x * q, y * q, z * q))  # noqa: E731
    parts = [box((0, 0, 0), (0.42 * q, 0.95 * q, 0.95 * q), 0.16 * q, mat, m @ Matrix.Translation((0.28 * q, 0, 0)))]
    for i in range(4):
        z = (0.36 - 0.24 * i)
        r = (0.135 - 0.006 * i) * q
        parts.append(rope([at(0.38, 0.3, z), at(0.26, 0.56, z), at(-0.08, 0.58, z), at(-0.3, 0.3, z), at(-0.18, 0.02, z)], (r, r), mat, 8, 2, front=tuple(g)))
    parts.append(rope([at(0.2, -0.3, 0.36), at(-0.05, -0.2, 0.56), at(-0.34, 0.12, 0.46), at(-0.42, 0.36, 0.28)], [(0.2 * q, 0.18 * q), (0.18 * q, 0.17 * q), (0.16 * q, 0.15 * q), (0.13 * q, 0.12 * q)], thumb or mat, 8, 2))
    for z in (0.24, 0.0, -0.24):  # the gaps between the fingers are painted: too fine for the mesh
        paint("line", mat, points=[at(0.46, 0.38, z), at(0.34, 0.68, z), at(-0.1, 0.7, z), at(-0.42, 0.36, z)], width=0.085 * q, k=0.75, to="#9A6448")
    if wrist:  # (point inside the cuff, half width)
        parts.append(rope([wrist[0], at(0.12, -0.05, 0.1)], (wrist[1], wrist[1]), mat, 12, 2))
    if voxel:
        return [melt(parts, mat, voxel, 1, faces)]
    return parts


def head(neck, top, skin, width=1.0, jaw=1.0, nose=1.0, ears=True, voxel=None, brow=1.0, chin=1.0):
    """Sculpted toy head with brow, nose, cheeks, chin and ears: (object, Form of the skull). No real person's face."""
    k = top - neck
    rows = [(0.0, 0.13 * jaw, 0.15, 0, -0.10), (0.05, 0.215 * jaw, 0.235, 0, -0.085), (0.14, 0.285 * jaw, 0.31, 0, -0.05), (0.28, 0.335 * jaw, 0.355, 0, -0.015),
            (0.48, 0.365, 0.385, 0, 0.0), (0.68, 0.365, 0.395, 0, 0.01), (0.84, 0.30, 0.34, 0, 0.015), (0.95, 0.17, 0.20, 0, 0.02), (1.0, 0.04, 0.05, 0, 0.02)]
    s = Form([(neck + r[0] * k, r[1] * k * width, r[2] * k, 0, r[4] * k) for r in rows], 40, 2.35)
    y = lambda a, z, o=0.0: s.at(a, neck + z * k, o * k)  # noqa: E731
    parts = [s.make(skin), Form([(neck - 0.2 * k, 0.19 * k, 0.19 * k, 0, 0.03 * k), (neck + 0.2 * k, 0.18 * k, 0.18 * k, 0, 0.02 * k)], 20, 2).make(skin)]
    f = y(0, 0.5)
    for d in (1, -1):
        parts.append(rope([y(d * 4, 0.535, -0.02), y(d * 22, 0.56, 0.0), y(d * 46, 0.53, -0.03)], (0.035 * k, 0.04 * k * brow), skin, 8, 3, front=(0, 0, 1)))
        parts.append(ball(y(d * 34, 0.31, -0.045), (0.085 * k, 0.085 * k, 0.07 * k), skin, 14))
        if ears:
            parts.append(ball(y(d * 94, 0.43, 0.018), (0.032 * k, 0.07 * k, 0.1 * k), skin, 14, rz(d * 28)))
    parts.append(rope([(0, f.y + 0.03 * k, neck + 0.53 * k), (0, f.y - 0.012 * k, neck + 0.43 * k), (0, f.y - 0.05 * k * nose, neck + 0.345 * k), (0, f.y + 0.03 * k, neck + 0.315 * k)],
                      [(0.033 * k, 0.03 * k), (0.036 * k, 0.04 * k), (0.058 * k, 0.05 * k), (0.04 * k, 0.03 * k)], skin, 12, 4))
    parts.append(ball(y(0, 0.075, -0.035), (0.1 * k * jaw, 0.075 * k * chin, 0.06 * k), skin, 14))
    lump = melt(parts, skin, voxel or 0.018 * k, 5)
    return lump, s


def eyes(skull, surf, neck, top, white, iris, pupil, lid, z=0.43, x=0.155, w=0.075, h=0.052, look=0.0, tilt=0.0, iris2=None):
    """Eyes laid on the sculpted head: white, iris, pupil with a thick dark upper lid. iris2: colour for the right eye."""
    k, out = top - neck, []
    oval_ = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 24)]
    for s in (1, -1):
        c = (s * x * k, neck + z * k)
        place = lambda px, pz: (c[0] + s * px * k, c[1] + (pz + tilt * px / w) * k)  # noqa: E731
        out.append(_lay([place(w * a, h * b * (0.9 if b > 0 else 0.75)) for a, b in oval_], skull, white, 0.012 * k, 0.05 * k))
        r = h * 0.80
        out.append(_lay([place(look + r * a, r * b * 0.95) for a, b in oval_], skull, iris2 if iris2 and s < 0 else iris, 0.019 * k, 0.05 * k))
        out.append(_lay([place(look + r * 0.5 * a, r * 0.5 * b) for a, b in oval_], skull, pupil, 0.026 * k, 0.05 * k))
        arc = [(-1.1, 0.1), (-0.65, 0.78), (0, 1.02), (0.65, 0.84), (1.15, 0.2)]
        pts = [_hit(skull, *place(w * a, h * b)) + Vector((0, -0.014 * k, 0)) for a, b in arc]
        out.append(rope(pts, [(0.008 * k, 0.014 * k), (0.013 * k, 0.018 * k), (0.015 * k, 0.02 * k), (0.015 * k, 0.018 * k), (0.008 * k, 0.012 * k)], lid, 6, 2, front=(0, -1, 0)))
    return out


def lay(outline, target, mat, lift=0.06, sink=0.2):
    return _lay(outline, target, mat, lift, sink)


def on(target, x, z, lift=0.0):
    """Point on the front of target."""
    return _hit(target, x, z) + Vector((0, -lift, 0))


def on_ray(target, start, way):
    """Point where a line from inside target leaves it."""
    p = _tree(target).ray_cast(Vector(start), Vector(way), 99)[0]
    assert p, "the line misses the target"
    return p
