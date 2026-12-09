"""Worn pieces the block-body heroes share: belts, boots, capes, coats, collars, cowls and hair. Build scripts import everything from here."""
import r6
from r6 import *  # noqa: F403
from r6 import Block, Form, LEG, SKULL, TORSO, Vector, box, kit15, lock, math, rope, slab, spline, wig, plate, on, on_ray

TALL = Block((0, 0, 2.5), (2.0, 1.0, 9), 0.2)  # the body's outline at every height, for coats and skirts
JAW = Form([(z, r, r) for z, r in r6.HEAD_ROWS], 32, 2.0, 1)  # the head itself, for plates


def way(s, *p):
    """Mirrored patch outline: places for the hero's left, turned round when s is -1."""
    return sorted((s * u, lo, hi) for u, lo, hi in p)


def suit(colours, torso, arm, leg):
    """arm, leg: f(side) gives the panels of that limb."""
    r6.body(colours, {"Torso": torso, "LeftArm": arm(1), "RightArm": arm(-1), "LeftLeg": leg(1), "RightLeg": leg(-1)})


def sheet(front, thick, mat, inner=None):
    """Cloth: a grid of points with a thickness. thick: a vector, or f(point). inner: colour of the back."""
    add = thick if callable(thick) else lambda p: thick
    ob = slab(front, [[p + add(p) for p in r] for r in front], mat)
    if inner:
        for p in list(ob.data.polygons)[1 : 2 * (len(front) - 1) * (len(front[0]) - 1) : 2]:
            p.material_index = kit15.MATERIALS.index(inner)
    return ob


def belt(mat, lo=2.04, hi=2.25, buckle=None, pouches=(), pouch=None, lift=0.07):
    """pouches: u of each pouch's middle."""
    out = [TORSO.band(lo, hi, mat, lift)]
    if buckle:
        out.append(box((0, -0.5 - lift, (lo + hi) / 2), (0.34, 0.12, hi - lo + 0.08), 0.035, buckle, seg=2))
    for u in pouches:
        out.append(TORSO.patch([(u - 0.13, lo - 0.03, hi + 0.05), (u + 0.13, lo - 0.03, hi + 0.05)], pouch or mat, lift + 0.1, 0.035))
        out.append(TORSO.patch([(u - 0.14, hi - 0.06, hi + 0.06), (u, hi - 0.1, hi + 0.06), (u + 0.14, hi - 0.06, hi + 0.06)], pouch or mat, lift + 0.13, 0.02))
    return out


def boot(s, mat, sole="Dark", top=0.85, cuff=None, toe=True, strap=()):
    """Panels of a boot; colour the leg itself up to top with body()."""
    b = LEG[s]
    out = [b.band(0, 0.12, sole, 0.06), b.band(top - 0.1, top, cuff or mat, 0.06)]
    if toe:
        out.append(b.patch([(-0.56, 0.1, 0.24), (-0.3, 0.1, 0.4), (0.3, 0.1, 0.4), (0.56, 0.1, 0.24)], mat, 0.06, puff=0.03))
    return out + [b.band(z - 0.045, z + 0.045, cuff or mat, 0.045, 0.02) for z in strap]


def knee(s, mat, z=1.18, w=0.36, h=0.26, lift=0.08):
    return LEG[s].patch([(-w, z - h * 0.5, z + h * 0.5), (-w * 0.55, z - h * 0.92, z + h * 0.92), (0, z - h, z + h), (w * 0.55, z - h * 0.92, z + h * 0.92), (w, z - h * 0.5, z + h * 0.5)], mat, lift, puff=0.04)


def cape(mat, inner=None, top=4.05, low=0.3, w0=1.02, w1=1.64, y=0.66, sweep=0.4, fold=0.11, waves=4.4, n=32, m=8, hem=None, over=None):
    """Cape down the back in deep folds. hem(u): extra height of the lower edge, u from -1 to 1. over: y where the cloth starts on top of the shoulders."""
    hem = hem or (lambda u: 0.3 * max(abs(u) - 0.8, 0) ** 2 / 0.04 - 0.06 * math.cos(waves * math.pi * u + 0.5))
    def at(u, v):
        w = w0 + (w1 - w0) * v**1.3
        deep = 0.03 + fold * v**0.8
        f = deep * (math.cos(waves * math.pi * u * (1 + 0.12 * v) + 0.5) + 0.3 * math.cos(1.66 * waves * math.pi * u + 1.9 + 1.4 * v))
        return Vector((u * w, y + 0.1 * v + sweep * v**2.2 + 0.1 * (1 - u * u) * v + f, top - 0.06 * u * u - (top - low - hem(u)) * v))

    grid = [[at(2 * i / n - 1, j / m) for i in range(n + 1)] for j in range(m + 1)]
    if over is not None:
        us = [2 * i / n - 1 for i in range(n + 1)]
        start = [min(max(over, math.sqrt(max(0.68**2 - (u * w0) ** 2, 0))), y - 0.06) for u in us]
        grid = [[Vector((u * w0, a + (y - 0.02 - a) * t, 4.27 - 0.05 * t)) for u, a in zip(us, start)] for t in (0, 0.6)] + grid
    return sheet(grid, lambda p: Vector((0, -0.07, 0)) if p.z < 4.08 else Vector((0, -0.03, -0.07)), mat, inner)


def yoke(mat, s, x0=0.47, x1=1.02, front=-0.6, low=3.7, thick=0.09, end=8, fold=0.03):
    """Cloth over one shoulder, from the chest to the cape on the back."""
    line = spline([(0, front + 0.1, low), (1, front, low + 0.06), (2, front, 3.92), (3, -0.42, 4.09), (4, 0.0, 4.13), (5, 0.42, 4.1), (6, 0.62, 3.98), (7, 0.66, 3.8)][:end], 2)
    outer, inner, q = [], [], 8 if fold else 2
    for j, (_, y, z) in enumerate(line):
        a, b = line[max(j - 1, 0)], line[min(j + 1, len(line) - 1)]
        n = Vector((0, a[2] - b[2], b[1] - a[1])).normalized()
        row = [Vector((s * (x0 + (x1 - x0) * i / q), y, z)) + n * fold * min(j / 4, 1) * math.cos(5 * math.pi * i / q + 0.1 * j) for i in range(q + 1)]
        outer.append(row if s > 0 else row[::-1])
        inner.append([p - n * thick for p in outer[-1]])
    return slab(outer, inner, mat)


def skirt(mat, u0, u1, top=2.2, low=0.6, lift=0.1, flare=0.3, fold=0.05, waves=7, thick=0.06, inner=None, n=30, m=6, hem=None):
    """Coat tail or skirt that hangs round the body from u0 to u1 (studs round, as on TORSO; 0 front, 3 back). hem(t): extra height, t from 0 to 1."""
    rows = []
    for j in range(m + 1):
        v, row = j / m, []
        for i in range(n + 1):
            t = i / n
            edge = min(1, 8 * t, 8 * (1 - t))
            out = lift + flare * v**1.2 + fold * (0.2 + v) * math.cos(waves * 2 * math.pi * t + 0.8 * v) * edge
            row.append(TALL.at(u0 + (u1 - u0) * t, top - (top - low - (hem(t) if hem else 0)) * v, out))
        rows.append(row)

    def back(p):
        d = Vector((p.x * 0.5, p.y, 0))
        return -thick * d.normalized()

    return sheet(rows, back, mat, inner)


def collar(mat, rows, a0, a1, thick=0.06, inner=None, n=24, rise=None, y=0.0):
    """Sheet that stands round the neck or head from angle a0 to a1 (0 front, 90 hero's left, 180 back). rows: (z, radius). rise(a): extra height at the top."""
    last = len(rows) - 1
    pts = []
    for j, (z, r) in enumerate(rows):
        pts.append([Vector((r * math.sin(a), y - r * math.cos(a), z + (rise(math.degrees(a)) * j / last if rise else 0))) for a in (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1))])
    return sheet(pts, lambda p: Vector((p.x, p.y - y, 0)).normalized() * -thick, mat, inner)


def neck(mat, r=0.55, top=4.15):
    """Low round collar at the bottom of the head."""
    return r6.lathe((0, 0, 0), [(3.94, r + 0.02), (4.04, r), (top - 0.03, r + 0.01), (top, r - 0.01), (top, r - 0.14)], mat, 28, (0, 0, 1), (0, -1, 0))


def cowl(mat, line, thick=0.03, surf=SKULL, lo=4.0, hi=5.32, n=40, m=7, shape=None):
    """Smooth mask or helmet shell. line: (angle 0 to 180, lower edge as part of the head's height)."""
    return wig(surf, lo, hi, line, thick, mat, n=n, m=m, soft=0.1, shape=shape)


HAIRLINE = [(0, 0.75), (30, 0.77), (52, 0.74), (66, 0.6), (78, 0.5), (100, 0.5), (116, 0.4), (130, 0.2), (180, 0.14)]


def short_hair(mats, line=HAIRLINE, thick=0.03, rows=((26, 92, 7, 0.7, 0.1, 0.1), (58, 132, 7, 0.82, 0.066, 0.11), (96, 178, 7, 0.85, 0.026, 0.115)), side=0.12, spin=0.0, seed=0):
    """Cap and clumps swept back. rows: (start angle, end angle over the top, clumps, spread, lift, width). spin: sideways sweep."""
    cap = wig(SKULL, 4.0, 5.32, line, thick, mats[0], n=40, m=7)
    out, K = [cap], 1.32
    for row, (f0, f1, count, spread, lift, wide) in enumerate(rows):
        for i in range(count):
            x = spread * (2 * i / (count - 1) - 1)
            far = abs(x) / spread
            a0, a1 = f0 + 6 * (i % 2) + 12 * far**2 * (row == 0), f1 + 8 * ((i * 7 + seed) % 3 - 1)
            path = []
            for t in (0, 0.2, 0.45, 0.75, 1):
                f = math.radians(a0 + (a1 - a0) * t)
                path.append((x * (1 + 0.08 * t) + side * math.sin(2.1 * i + row + seed) * t + spin * t, -math.cos(f), math.sin(f)))
            out.append(lock(cap, (0, 0.02, 4.72), path, wide * K, 0.05 * K, mats[0] if (i + row) % 3 or len(mats) < 2 else mats[1], lift * (1 - 0.6 * far), n=8, k=2))
    return out


def tufts(cap, mats, rows, centre=(0, 0.02, 4.72), lean=(0, 0.35, 1), wild=0.3, seed=0):
    """Short rough hair on a cap. rows: (angle over the top: 0 front, 90 crown, 180 back; count; spread; height; width). lean: the way the tips point."""
    out, c = [], Vector(centre)
    for r, (f, count, spread, high, wide) in enumerate(rows):
        for i in range(count):
            k = 12.9 * i + 7.3 * r + seed
            x, a = spread * (2 * (i + 0.5 * (r % 2)) / (count - 0.5) - 1), math.radians(f + 5 * math.sin(k))
            n = Vector((x, -math.cos(a), math.sin(a))).normalized()
            p = on_ray(cap, c, n)
            d = Vector(lean) + Vector((math.sin(1.7 * k) * wild + x * 0.3, math.cos(2.3 * k) * wild * 0.6, 0))
            d = (d - d.dot(n) * n).normalized()
            q, h = wide, high * (1 + 0.3 * math.sin(3.1 * k))
            out.append(rope([p - n * 0.06 - d * q * 1.2, p + n * h * 0.3, p + n * h * 0.75 + d * q * 1.2, p + n * h + d * q * 2.2], [(q * 0.75, q * 0.5), (q * 1.1, q * 0.6), (q * 0.95, q * 0.45), (q * 0.25, q * 0.15)], mats[(i + r) % 3 == 0 and len(mats) > 1], 6, 2, front=tuple(n)))
    return out


def cropped(mats, rows=None, line=None, thick=0.015, **kw):
    """Short back and sides with rough tufts on top."""
    cap = wig(SKULL, 4.0, 5.32, line or [(0, 0.76), (30, 0.77), (50, 0.73), (64, 0.6), (78, 0.5), (100, 0.5), (116, 0.42), (130, 0.35), (180, 0.34)], thick, mats[0], n=36, m=6)
    return [cap] + tufts(cap, mats, rows or ((24, 7, 0.62, 0.07, 0.1), (40, 7, 0.66, 0.1, 0.1), (57, 7, 0.68, 0.1, 0.1), (76, 7, 0.68, 0.08, 0.1), (98, 6, 0.66, 0.05, 0.1), (122, 5, 0.6, 0.03, 0.1)), **kw)


def diamonds(block, lo, hi, n, rows, mat, lift=0.035, gap=0.16):
    """Net of separate diamond scales: n round the block, staggered."""
    verts, faces = [], []
    w, h = block.round / n / 2 * (1 - gap), (hi - lo) / (rows + 1) * (1 - gap)
    for r in range(rows):
        for i in range(n):
            u, z = block.round * (i + 0.5 * (r % 2)) / n, lo + (hi - lo) * (r + 1) / (rows + 1)
            b = len(verts)
            for o, k in ((-0.02, 1.0), (lift, 0.8)):
                verts += [block.at(u - w * k, z, o), block.at(u, z - h * k, o), block.at(u + w * k, z, o), block.at(u, z + h * k, o)]
            faces += [(b + j, b + (j + 1) % 4, b + 4 + (j + 1) % 4, b + 4 + j) for j in range(4)] + [(b + 4, b + 5, b + 7), (b + 5, b + 6, b + 7), (b + 3, b + 1, b), (b + 3, b + 2, b + 1)]
    return kit15.part(verts, faces, [mat] * len(faces))


def long_hair(mats, low=3.6, part=0.0, front=56, count=13, r=0.7, end=0.74, wave=0.05, width=0.19, thick=0.07, line=HAIRLINE, ends=None, k=2, back=0.1, under=True):
    """Parted hair that falls from the top of the head. low: height of the ends at the back. front: angle of the first lock from the middle of the face.
    ends(side angle 0 to 180): own height of the ends. part: x of the parting."""
    cap = wig(SKULL, 4.0, 5.32, line, 0.035, mats[0], n=40, m=6)
    out = [cap]
    ends = ends or (lambda a: low)
    if under:
        a0 = front + 12
        rows = []
        for j in range(5):
            v = j / 4
            row = []
            for i in range(25):
                a = a0 + (360 - 2 * a0) * i / 24
                w = math.radians(a)
                z = 4.95 + (ends(min(a, 360 - a)) + 0.12 - 4.95) * v
                q = r - 0.04 + (end - r) * v + back * v * max(-math.cos(w), 0)
                row.append(Vector((q * math.sin(w), -q * math.cos(w), z)))
            rows.append(row)
        out.append(sheet(rows, lambda p: Vector((p.x, p.y, 0)).normalized() * -0.08, mats[0]))
    for i in range(count):
        a = front + (360 - 2 * front) * i / (count - 1)
        side, w = min(a, 360 - a), math.radians(a)
        low_i = ends(side) + 0.05 * math.sin(2.6 * i)
        pts = [(Vector((part + 0.03 * math.sin(w), -0.3 * (1 if side < 100 else 0.2) + 0.1, 5.3)), 0.4), (Vector((part * 0.6 + 0.42 * math.sin(w), -0.42 * math.cos(w), 5.27)), 0.9)]
        for j, z in enumerate([5.02, 4.7] + [4.7 + (low_i - 4.7) * t for t in (0.35, 0.7, 1)]):
            v = max(j - 1, 0) / 3
            q = r + 0.03 + 0.02 * (i % 2) + (end - r) * v + back * v * max(-math.cos(w), 0) - 0.05 * (j == 4)
            b = w + wave * math.sin(2.2 * j + 1.7 * i) * min(j, 1) / q
            pts.append((Vector((q * math.sin(b), -q * math.cos(b), z)), (1, 1, 1, 0.9, 0.3)[j]))
        out.append(rope([p for p, _ in pts], [(width * s, thick * max(s, 0.45)) for _, s in pts], mats[i % len(mats)] if i % 3 == 1 else mats[0], 8, k, front=lambda i, p: Vector((p.x, p.y, max(p.z - 4.8, 0) * 1.6))))
    return out


def beard(mat, low=4.25, high=4.4, lift=0.04):
    """Full short beard that frames the mouth."""
    return plate(JAW, [(-100, 4.5, 4.78), (-84, 4.25, 4.74), (-62, 4.06, 4.45), (-34, 4.03, high), (-20, 4.02, low + 0.01), (0, 4.02, low - 0.01), (20, 4.02, low + 0.01), (34, 4.03, high), (62, 4.06, 4.45), (84, 4.25, 4.74), (100, 4.5, 4.78)], mat, lift, 0.05, k=3, nv=4)


def moustache(skull, mat, size=1.0):
    return [rope([on(skull, s * x, z, 0.012) for x, z in ((0.0, 4.425), (0.1, 4.43), (0.22, 4.39), (0.32, 4.28))], [(0.03 * size, 0.03), (0.04 * size, 0.036), (0.04 * size, 0.036), (0.03 * size, 0.03)], mat, 8, 3) for s in (1, -1)]


def guard(s, mat, lo=2.36, hi=2.95, trim=None, lift=0.06):
    """Gauntlet or arm guard."""
    a = r6.ARM[s]
    return [a.band(lo, hi, mat, lift)] + ([a.band(lo + 0.03, lo + 0.1, trim, lift + 0.025), a.band(hi - 0.1, hi - 0.03, trim, lift + 0.025)] if trim else [])


def lashes(skull, mat="Dark", z=4.68, x=0.225):
    """Dark upper lid with a flick at the outer end."""
    return [rope([on(skull, s * (x + a), z + b, 0.02) for a, b in ((-0.1, 0.05), (-0.04, 0.11), (0.04, 0.115), (0.11, 0.06), (0.16, 0.075))], [(0.01, 0.012), (0.018, 0.018), (0.02, 0.02), (0.018, 0.018), (0.006, 0.008)], mat, 6, 2) for s in (1, -1)]
