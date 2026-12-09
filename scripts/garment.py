"""Clothes as one sewn surface for each body part, not plates stuck on a box.
A garment is a flat pattern in (u, z), as a tailor would cut it: panels, seams, folds, scales. Each item is drawn into one mesh, so cloth runs on
under belts, hems have an edge, folds lie over cuffs, and every colour edge is a mesh edge.
g = Garment(ARM[1], "Cloth"); g.panel(...); g.fold(...); part = g.make(); other = g.make(mirror=True)"""
import math

import bmesh
import bpy
import kit15
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from pattern import curve, depth, lean, offset, ribbon, step, to_line  # noqa: F401

LIP = 0.007  # how steep the side of a panel is


class Top:
    """The flat top of a block as a low dome, so a shoulder is cut like the rest: u runs to the hero's left, z from front to back, both from its middle."""
    r = 0

    def __init__(self, block, high=0.07, inset=0.04):
        self.x, self.y, self.top, self.low, self.high = block.x, block.y, block.hi, block.lo, high
        self.round = 2 * (block.w - inset)
        self.hi = block.d - inset
        self.lo = -self.hi

    def corners(self):
        return []

    def at(self, u, z, lift=0.0):
        dome = (1 - abs(2 * u / self.round) ** 3) * (1 - abs(z / self.hi) ** 3)
        return Vector((self.x + u, self.y + z, self.top - 0.02 + self.high * dome + lift * min(3 * dome, 1)))


class Under(Top):
    """The underside of a fist. u runs to the hero's right, z from front to back."""

    def at(self, u, z, lift=0.0):
        p = Top.at(self, u, z, lift)
        return Vector((2 * self.x - p.x, p.y, self.top + self.low - p.z))


class Garment:
    """form: a Block, or anything with at(u, z, lift), lo, hi and round. start: u of the seam where the pattern closes, best hidden under an arm.
    shape(u, z): extra height of the body itself. grid: distance between plain mesh points. end: colour of the flat top. low: colour of the flat bottom."""

    def __init__(self, form, mat, start=None, shape=None, grid=0.2, caps=True, end=None, low=None):
        self.form, self.mat, self.shape, self.grid, self.caps, self.end, self.low = form, mat, shape or (lambda u, z: 0 * u), grid, caps, end, low
        self.a = -form.round / 4 if start is None else start
        self.b = self.a + form.round
        self.items, self.cuts = [], []

    def _copies(self, line, both):
        out = []
        for one in [np.asarray(line, float)] + ([np.asarray(line, float) * [-1, 1]] if both else []):
            for k in (-1, 0, 1):
                p = one + [k * self.form.round, 0]
                if p[:, 0].max() > self.a - 0.2 and p[:, 0].min() < self.b + 0.2:
                    out.append(p)
        return out

    def panel(self, outline, mat, h=0.035, both=False, round_=0, soft=0.02, puff=0.0, stitch=0.0, dark=0.35, groove=0.006, add=False, halo=True):
        """Closed piece of cloth, leather or metal. h: height over the body (add: over what is under it). soft: width of the rounded edge. puff: padding. stitch: distance of a sewn line from the edge. halo: mesh points for the soft shadow round it; leave out on busy ground."""
        p = curve(outline, round_, True) if round_ else np.asarray(outline, float)
        x, y = p[:, 0], p[:, 1]
        if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0:
            p = p[::-1]
        lines = [q if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0 else q[::-1] for q in self._copies(p, both)]
        self.items.append(dict(kind="panel", lines=lines, mat=mat, h=h, soft=soft, puff=puff, stitch=stitch, dark=dark, groove=groove, add=add, halo=halo))

    def band(self, lo, hi, mat, h=0.04, every=0.1, **kw):
        """Piece all the way round. lo, hi: a height, or f(u) for a shaped edge with a point every so many studs."""
        us = np.arange(self.a - 2 * every, self.b + 2.1 * every, every)
        low = [(u, lo(u)) for u in us] if callable(lo) else [(us[0], lo), (us[-1], lo)]
        high = [(u, hi(u)) for u in us] if callable(hi) else [(us[0], hi), (us[-1], hi)]
        p = np.array(low + high[::-1])
        self.items.append(dict(dict(kind="panel", lines=[p], mat=mat, h=h, soft=0.02, puff=0, stitch=0, dark=0.35, groove=0.006, add=False, halo=True), **kw))

    def seam(self, points, both=False, w=0.014, d=0.012, round_=0):
        """Sewn line: a narrow valley."""
        self.items.append(dict(kind="seam", lines=self._copies(curve(points, round_) if round_ else points, both), w=w, d=d))

    def fold(self, points, h=0.05, above=0.15, below=0.05, both=False, k=3):
        """Crease in cloth: soft slope over the line, sharp and dark under it, gone at both ends."""
        self.items.append(dict(kind="fold", lines=self._copies(curve(points, k) if k else points, both), h=h, above=above, below=below))

    def folds(self, z, n, spread, seed=0, size=(0.5, 1.0), h=0.045, tilt=0.12):
        """Loose creases round a bent joint."""
        rng = np.random.default_rng(seed)
        for i in range(n):
            u, w = self.a + (self.b - self.a) * (i * 0.618 % 1) + rng.uniform(-0.1, 0.1), rng.uniform(*size) / 2
            m, t = z + spread * (2 * (i + 0.5) / n - 1), rng.uniform(-tilt, tilt)
            self.fold([(u - w, m - t), (u - w * 0.35, m - t * 0.2 - 0.03), (u + w * 0.35, m + t * 0.3 - 0.03), (u + w, m + t)], h * rng.uniform(0.7, 1.15))

    def scales(self, outline, mat, w=0.16, t=0.14, h=0.035, rise=0.02, both=False):
        """Overlapping scales inside the outline: w wide, t high, each standing out at its lower tip."""
        self.panel(outline, mat, rise, both)
        self.items[-1].update(scale=(w, t, h))

    def cut(self, outline, hole=False, round_=0):
        """Keep only what is inside the outline, or make a hole with a thick rim."""
        self.cuts.append((curve(outline, round_, True) if round_ else np.asarray(outline, float), hole))

    # ------------------------------------------------------------ the surface
    def _scale(self, q, size):
        w, t, h = size
        x, y = q[:, 0] / w, q[:, 1] / t
        a, b = (y + x) % 1, (y - x) % 1
        return h * np.minimum(np.minimum(a, b) / 0.25, np.minimum(1 - a, 1 - b) / 0.75)

    def height(self, q):
        """Lift and shade at the pattern points q."""
        body = self.shape(q[:, 0], q[:, 1])
        lift, shade = np.array(body, float), np.ones(len(q))
        for it in self.items:
            for line in it["lines"]:
                if it["kind"] == "panel":
                    d = depth(q, line)
                    edge = np.interp(d, [0, LIP, it["soft"]], [0, 0.78, 1])
                    top = (lift if it["add"] else body) + it["h"] + it["puff"] * step(0, 0.16, d)
                    if it.get("scale"):
                        top = top + self._scale(q, it["scale"]) * step(0, 0.03, d)
                    if it["stitch"]:
                        near = np.clip(1 - np.abs(d - it["stitch"]) / 0.011, 0, 1) * (d > 0)
                        top, shade = top - 0.009 * near, np.where(d > 0, 1 - 0.28 * near, shade)
                    elif not it["add"]:
                        shade = np.where(d > 1e-4, 1, shade)
                    lift = lift * (1 - edge) + top * edge - it["groove"] * np.clip(1 - np.abs(d) / LIP, 0, 1)
                    shade = shade * (1 - it["dark"] * np.clip(1 + d / 0.05, 0, 1) * (d <= 1e-4))
                    if it.get("scale"):
                        shade = np.where(d > 0.01, 0.72 + 0.36 * self._scale(q, it["scale"]) / it["scale"][2], shade)
                else:
                    d, side, along = to_line(q, line)
                    if it["kind"] == "seam":
                        k = np.clip(1 - d / it["w"], 0, 1)
                        lift, shade = lift - it["d"] * k, shade * (1 - 0.4 * k)
                    else:
                        ends = np.sin(np.pi * np.clip(along, 0, 1)) ** 0.7
                        x = d * side * (1 if line[-1][0] > line[0][0] else -1)  # above the line is positive
                        up, low = np.clip(x / it["above"], 0, 1), np.clip(-x / it["below"], 0, 1)
                        hill = np.where(x >= 0, (1 - up) ** 2 * (1 + 2 * up), 1 - 1.25 * low)
                        out = np.clip((-x - it["below"]) / it["below"], 0, 1)
                        hill = np.where(x < -it["below"], -0.25 * (1 - out), hill)
                        lift = lift + it["h"] * hill * ends
                        shade = shade * (1 - 0.30 * ends * np.clip(1 - np.abs(x + it["below"]) / it["below"], 0, 1)) * (1 + 0.07 * ends * np.clip(1 - np.abs(x) / 0.05, 0, 1))
        return np.maximum(lift, -0.06), np.clip(shade, 0.35, 1.15)

    def colour(self, q):
        out = np.full(len(q), kit15.MATERIALS.index(self.mat))
        for it in self.items:
            if it["kind"] == "panel":
                for line in it["lines"]:
                    out[depth(q, line) > 0] = kit15.MATERIALS.index(it["mat"])
        return out

    # ------------------------------------------------------------ the mesh
    def _chains(self):
        """Lines the mesh must follow, each with the number of its item."""
        out = []
        for i, it in enumerate(self.items):
            for line in it["lines"]:
                if it["kind"] == "panel":
                    for d in ([-0.05] if it["halo"] else []) + [0, LIP, it["soft"]] + ([it["stitch"], it["stitch"] + 0.011] if it["stitch"] else []):
                        p = offset(line, d, True) if d else line
                        good = np.abs(depth(p, line) - d) < 0.3 * abs(d) + 0.002
                        out += [(i, p[[j, (j + 1) % len(p)]]) for j in range(len(p)) if good[j] and good[(j + 1) % len(p)]]
                    if it.get("scale"):
                        out += [(i, s) for s in self._lattice(line, it["scale"])]
                else:
                    way = 1 if line[-1][0] > line[0][0] else -1
                    for d in (-it["w"], 0, it["w"]) if it["kind"] == "seam" else (it["above"], it["above"] * 0.45, 0, -it["below"], -2 * it["below"]):
                        p = offset(line, d * way, False) if d else line
                        out += [(i, p[j : j + 2]) for j in range(len(p) - 1)]
        return out

    def _lattice(self, line, size):
        w, t, _ = size
        lo, hi = line.min(0), line.max(0)
        segs = []
        for i in range(int(lo[0] / w) - 2, int(hi[0] / w) + 3):
            for j in range(int(lo[1] / t) - 2, int(hi[1] / t) + 3):
                for du, dz in ((0, 0), (0.5, 0.5)):
                    c = np.array([(i + du) * w, (j + dz) * t])  # lower tip of one scale
                    left, right, tip = c + [-w / 2, t / 2], c + [w / 2, t / 2], c + [0, t * 0.25]
                    segs += [(c, left), (c, right), (c, tip), (left, tip), (right, tip)]
        segs = np.array(segs)
        good = (depth(segs[:, 0], line) > 0.028) & (depth(segs[:, 1], line) > 0.028)
        return list(segs[good])

    def make(self, mirror=False, name="garment"):
        f, r = self.form, getattr(self.form, "r", 0)
        a, b, lo, hi = self.a, self.b, f.lo, f.hi
        chains = self._chains()
        if chains:  # nothing is cut into cloth that a later panel covers
            ends = np.array([c[1] for c in chains])
            item = np.array([c[0] for c in chains])
            keep = np.ones(len(chains), bool)
            for i, it in enumerate(self.items):
                if it["kind"] == "panel" and not it["add"]:
                    for line in it["lines"]:
                        keep &= ~((item < i) & (depth(ends[:, 0], line) > it["soft"]) & (depth(ends[:, 1], line) > it["soft"]))
            segs = [s for s, k in zip(ends, keep) if k]
        else:
            segs = []
        for line, hole in self.cuts:
            segs += [np.array([p, q]) for p, q in zip(line, np.roll(line, -1, 0))]
        if not r:  # on a round form a long straight line would run through the body
            segs = [np.array([p + (q - p) * i / k, p + (q - p) * (i + 1) / k]) for p, q in segs for k in [max(math.ceil(float(np.hypot(*(q - p))) / self.grid), 1)] for i in range(k)]
        edge = [0, 0.12 * r, 0.45 * r, r] if r else [0]
        n = lambda p, q: max(round(float(np.hypot(*np.subtract(q, p))) / self.grid), 1) if getattr(f, "flesh", False) else 1  # noqa: E731  bare muscle needs even triangles
        run = lambda p, q: [np.array([np.add(p, np.subtract(q, p) * i / n(p, q)), np.add(p, np.subtract(q, p) * (i + 1) / n(p, q))]) for i in range(n(p, q))]  # noqa: E731
        for z in [lo + e for e in edge] + [hi - e for e in edge]:
            segs += run((a, z), (b, z))
        ring = [u + k * f.round for u in f.corners() for k in (-1, 0, 1) if a + 0.01 < u + k * f.round < b - 0.01] if r else []
        rise = np.linspace(lo, hi, max(int((hi - lo) / self.grid), 2))
        for u in [a, b]:  # the two sides of the closing seam get the same points
            segs += [np.array([(u, p), (u, q)]) for p, q in zip(rise, rise[1:])]
        segs += [s for u in ring for s in run((u, lo), (u, hi))]
        near = np.array([p for s in segs for p in (s[0], (s[0] + s[1]) / 2, s[1])]) if segs else np.zeros((0, 2))
        g = self.grid
        dots = [(u + (0.5 * g if j % 2 else 0), z) for j, z in enumerate(np.arange(lo + g / 2, hi - 0.02, g * 0.87)) for u in np.arange(a + g / 2, b - 0.02, g)]
        dots = [d for d in dots if d[0] < b - 0.02 and (not len(near) or np.hypot(*(near - d).T).min() > 0.35 * g)]
        pts = [Vector(p) for s in segs for p in s] + [Vector(d) for d in dots]
        v, _, faces, *_ = delaunay_2d_cdt(pts, [(2 * i, 2 * i + 1) for i in range(len(segs))], [], 0, 0.0025)
        v = np.array([tuple(p) for p in v])
        faces = np.array([t for t in faces if len(t) == 3])
        mid = v[faces].mean(1)
        ok = (mid[:, 0] > a) & (mid[:, 0] < b) & (mid[:, 1] > lo) & (mid[:, 1] < hi)
        for line, hole in self.cuts:
            ok &= (depth(mid, line) > 0) != hole
        return self._build(v, faces[ok], mid[ok], mirror, name)

    def _build(self, v, faces, mid, mirror, name):
        f = self.form
        for side in (f.lo, f.hi):  # a line that ends at the hem can pull a point off it
            v[np.abs(v[:, 1] - side) < 0.004, 1] = side
        for side in (self.a, self.b):
            v[np.abs(v[:, 0] - side) < 0.004, 0] = side
        lift, shade = self.height(v)
        mats = list(self.colour(mid))
        pts = [tuple(f.at(u, z, h)) for (u, z), h in zip(v, lift)]
        shade = list(shade)
        faces = [tuple(int(i) for i in t) for t in faces]
        count = {}
        for k, t in enumerate(faces):
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                count[e] = k
        rim = [(e, k) for e, k in count.items() if (e[1], e[0]) not in count]
        on_seam = lambda e: all(min(abs(v[i, 0] - self.a), abs(v[i, 0] - self.b)) < 1e-4 for i in e)  # noqa: E731
        hub = {}
        for (i, j), k in rim:
            if on_seam((i, j)):
                continue
            end = next((z for z in (f.lo, f.hi) if abs(v[i, 1] - z) < 1e-4 and abs(v[j, 1] - z) < 1e-4), None)
            if end is not None and self.caps:  # flat end of the block
                if end not in hub:
                    hub[end] = len(pts)
                    pts.append((f.x, f.y, end))
                    shade.append(1)
                faces.append((len(pts) + 1, len(pts), hub[end]))  # own points, so the edge's shading does not run over the flat end
                pts += [pts[i], pts[j]]
                shade += [1, 1]
                own = self.end if end == f.hi else self.low
                mats.append(kit15.MATERIALS.index(own) if own else mats[k])
            elif end is None or not self.caps:  # thickness of a cut edge
                base = len(pts)
                for m in (i, j):
                    pts.append(tuple(f.at(*v[m], -0.03)))
                    shade.append(0.6)
                faces += [(j, i, base), (j, base, base + 1)]
                mats += [mats[k]] * 2
        if mirror:
            pts, faces = [(-x, y, z) for x, y, z in pts], [t[::-1] for t in faces]
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts, [], faces)
        for m in kit15.MATERIALS:
            me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set("material_index", mats)
        col = me.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER")
        col.data.foreach_set("color", np.array([[shade[i]] * 3 + [1] for t in faces for i in t], np.float32).ravel())
        bm = bmesh.new()  # sew the pattern shut
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0035)
        lean(bm)
        if self.caps and not self.cuts:
            rim = {p for e in bm.edges if e.is_boundary for p in e.verts}
            bmesh.ops.remove_doubles(bm, verts=list(rim), dist=0.012)
            holes = [e for e in bm.edges if e.is_boundary]
            col = bm.loops.layers.float_color["Shade"]
            for face in bmesh.ops.holes_fill(bm, edges=holes, sides=0)["faces"]:
                face.material_index = next((q.material_index for e in face.edges for q in e.link_faces if q != face), 0)
                for c in face.loops:
                    c[col] = next((q[col] for q in c.vert.link_loops if q.face != face), (1, 1, 1, 1))
            bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 3])
        gaps = [tuple(round(c, 2) for c in e.verts[0].co) for e in bm.edges if len(e.link_faces) < 2]
        if self.caps and not self.cuts and gaps:
            print("OPEN", name, len(gaps), "edges near", gaps[:4], flush=True)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        return ob
