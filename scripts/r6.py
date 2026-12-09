"""Core of every build script: the R6 block body, finished meshes, joints and export. Also used for models with no R6 body: see rig(). Suits have flat vertex colours; faces and hair also have a painted texture.
1 Blender unit = 1 stud. The hero faces -Y, hero's left is +X, soles at Z 0. Roblox (X, Y, Z) = (-x, z, y) of Blender.
Build scripts: start(palette), rig(joints) if it is not an R6 character, build parts, piece(...) for each mesh, done(__file__, pose)."""
import json

import filmkit
from filmkit import *  # noqa: F403
from filmkit import Matrix, Path, Vector, bpy, lathe, lay, loft, math, on, rope, shell

from face import face_head
from hair import hair

# Joint each body part turns on, and the part that carries it
JOINTS = {"Torso": (0, 0, 3), "Head": (0, 0, 4), "LeftArm": (1, 0, 3.5), "RightArm": (-1, 0, 3.5), "LeftLeg": (0.5, 0, 2), "RightLeg": (-0.5, 0, 2)}
CAPS = {"part": 3200, "Torso": 7000, "Head": 4000, "small": 1000, "medium": 2400, "weapon": 3200, "head": 4000, "large": 8000}  # most triangles for each kind of mesh
MADE = {}  # mesh name: [body part, kind]


def rig(joints):
    """Own joints instead of the R6 body, for creatures, vehicles, props and buildings. joints: {name: point it turns on}."""
    JOINTS.clear()
    JOINTS.update(joints)


def place(part, at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """Move a part that was built upright at the origin. turn: degrees round X, Y, Z. Returns the part."""
    part.data.transform(Matrix.Translation(at) @ filmkit.rz(turn[2]) @ filmkit.ry(turn[1]) @ filmkit.rx(turn[0]) @ Matrix.Scale(size, 4))
    return part


class Block:
    """Box with rounded edges. Places on it are (u, z): u runs in studs round the sides from the middle of the front, positive to the hero's left."""

    def __init__(self, centre, size, r=0.09):
        (self.x, self.y, z), (w, d, h) = centre, size
        self.w, self.d, self.r = w / 2, d / 2, r
        self.lo, self.hi, self.round = z - h / 2, z + h / 2, 4 * (w + d) / 2

    def at(self, u, z, lift=0.0):
        w, d, r, full = self.w, self.d, self.r, self.round
        u = (u + full / 2) % full - full / 2
        s, u = (1, u) if u >= 0 else (-1, -u)
        for x, y, side, start in ((w, -d, 0, w), (w, d, 1, w + 2 * d)):  # the two corners on this side
            if u < start - r:
                p, n = ((u, -d), (0, -1)) if not side else ((w, u - w - d), (1, 0))
                break
            if u <= start + r:
                a = math.radians(90 * side + 45 * (u - start + r) / r)
                n = (math.sin(a), -math.cos(a))
                p = (x - r + r * n[0], y + (r if not side else -r) + r * n[1])
                break
        else:
            p, n = (2 * w + 2 * d - u, d), (0, 1)
        near = min(z - self.lo, self.hi - z)
        inset = 0 if near >= r else r - math.sqrt(max(r * r - (r - max(near, 0)) ** 2, 0))
        o = lift - inset
        return Vector((self.x + s * (p[0] + n[0] * o), self.y + p[1] + n[1] * o, z))

    def corners(self, lo=None, hi=None):
        """u of every point a line round the block needs to follow the corners."""
        out = []
        for c in (self.w, self.w + 2 * self.d):
            out += [s * (c + f * self.r) for s in (1, -1) for f in (-1, 0, 1)]
        if lo is None:
            return sorted(out)
        return sorted({round(u + k * self.round, 5) for u in out for k in (-1, 0, 1) if lo + 0.012 < u + k * self.round < hi - 0.012})

    def _ring(self, z, lift=0.0):
        return [self.at(u, z, lift) for u in self.corners()]

    def make(self, *cuts):
        """The body part. cuts: a colour, or (top z, colour) from the bottom up."""
        cuts = [(self.hi, cuts[0])] if isinstance(cuts[0], str) else cuts
        r = self.r
        ends = [0, 0.1 * r, 0.45 * r, r]
        zs = sorted({round(z, 5) for z in [self.lo + e for e in ends] + [self.hi - e for e in ends] + [c[0] for c in cuts]})
        mats = [next(m for top, m in cuts if (a + b) / 2 < top) for a, b in zip(zs, zs[1:])]
        return loft([self._ring(z) for z in zs], mats)

    def band(self, lo, hi, mat, lift=0.05, b=0.025):
        """Belt, cuff or strap all the way round."""
        return loft([self._ring(z, o) for z, o in ((lo, -0.04), (lo, lift - b), (lo + b, lift), (hi - b, lift), (hi, lift - b), (hi, -0.04))], mat)

    def patch(self, outline, mat, lift=0.04, b=0.025, k=1, puff=0.0, rows=0, sink=0.05):
        """Raised panel. outline: (u, bottom z, top z) from the hero's right to left. k over 1 rounds the outline."""
        line = filmkit.spline(outline, k) if k > 1 else outline

        def edge(u):
            for p, q in zip(line, line[1:]):
                if u <= q[0] + 1e-9:
                    t = (u - p[0]) / max(q[0] - p[0], 1e-9)
                    return p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t
            return line[-1][1:]

        lo, hi = line[0][0], line[-1][0]
        us = sorted({round(u, 5) for u in [p[0] for p in line[1:-1]] + self.corners(lo, hi) + [lo + b, hi - b] + ([lo + (hi - lo) * i / 8 for i in range(1, 8)] if puff else [])})
        us = [lo] + [u for i, u in enumerate(us) if not i or u - us[i - 1] > 0.004] + [hi]
        rows = rows or (3 if puff else 0)
        front, back = [], []
        for i in range(4 + rows):
            f, g = [], []
            for j, u in enumerate(us):
                a, c = edge(u)
                e = min(b, (c - a) / 2 - 1e-4) if c - a > 2e-4 else 0
                z = a if i == 0 else c if i == 3 + rows else a + e + (c - a - 2 * e) * (i - 1) / (rows + 1)
                rim = i in (0, 3 + rows) or j in (0, len(us) - 1)
                swell = puff * math.sin(math.pi * min(max((u - lo) / (hi - lo), 0), 1)) * math.sin(math.pi * (i - 1) / (rows + 1)) if not rim else 0
                f.append(self.at(u, z, (lift - b if rim else lift) + swell))
                g.append(self.at(u, z, -sink))
            front.append(f)
            back.append(g)
        return shell(front, back, mat)

    def line(self, points, size, mat, lift=0.0, n=6, k=3):
        """Raised cord or seam through (u, z) points."""
        pts = []
        for (a, za), (b, zb) in zip(points, points[1:]):
            mids = self.corners(min(a, b), max(a, b))
            pts += [(a, za)] + [(u, za + (zb - za) * (u - a) / (b - a)) for u in (mids if b > a else mids[::-1])]
        pts.append(points[-1])
        flat = len(pts) > len(points)
        return rope([self.at(u, z, lift) for u, z in pts], (size, size), mat, n, 1 if flat else k)

    def scales(self, lo, hi, n, rows, mat, lift=0.035):
        """Rows of overlapping scales: each row stands out at its lower edge, with a zigzag hem."""
        rings = []
        h = (hi - lo) / rows
        us = [self.round * i / (2 * n) for i in range(2 * n)]
        for r in range(rows):
            z = lo + r * h
            tip = lambda i: 0 if (i + r) % 2 else 0.42 * h  # noqa: E731, B023
            rings += [[self.at(u, z + tip(i), 0.004) for i, u in enumerate(us)], [self.at(u, z + tip(i) + 0.02, lift) for i, u in enumerate(us)]]
        rings.append([self.at(u, hi, 0.004) for u in us])
        return loft(rings, mat)


TORSO = Block((0, 0, 3), (2, 1, 2))
ARM = {1: Block((1.5, 0, 3), (1, 1, 2)), -1: Block((-1.5, 0, 3), (1, 1, 2))}
LEG = {1: Block((0.5, 0, 1), (1, 1, 2)), -1: Block((-0.5, 0, 1), (1, 1, 2))}
SIDE = {1: "Left", -1: "Right"}
# Classic round-edged head: 1.25 wide, 1.2 high. SKULL is the dome that hair, helmets and masks are shaped on.
HEAD_ROWS = [(4.0, 0.36), (4.015, 0.45), (4.075, 0.545), (4.19, 0.605), (4.34, 0.625), (4.86, 0.625), (5.01, 0.605), (5.125, 0.545), (5.185, 0.45), (5.2, 0.36)]
SKULL = filmkit.Form([(3.98, 0.5, 0.5), (4.1, 0.6, 0.6), (4.35, 0.65, 0.65), (4.75, 0.66, 0.66), (5.0, 0.64, 0.64), (5.18, 0.54, 0.54), (5.28, 0.36, 0.36), (5.32, 0.14, 0.14)], 32, 2.0, 2)


def head(mat, n=32):
    return lathe((0, 0, 0), HEAD_ROWS, mat, n, (0, 0, 1), (0, -1, 0))


def ellipse(x, z, w, h, n=14, tilt=0.0):
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return [(x + w * math.cos(a) * c - h * math.sin(a) * s, z + w * math.cos(a) * s + h * math.sin(a) * c) for a in (2 * math.pi * i / n for i in range(n))]


def face(skull, iris, brow, mouth=None, white="White", dark="Dark", iris2=None, tilt=10, z=4.68, x=0.225, smile=0.02, brow_up=0.15, thick=0.03):
    """Plain block-head face: eyes, brows, mouth. No likeness of any actor. tilt: degrees the brows drop to the nose. iris2: the right eye."""
    out = []
    for s in (1, -1):
        out.append(lay(ellipse(s * x, z, 0.1, 0.118), skull, white, 0.012, 0.03))
        out.append(lay(ellipse(s * (x - 0.01), z + 0.004, 0.077, 0.1, 14), skull, iris if s > 0 or not iris2 else iris2, 0.022, 0.01))
        out.append(lay(ellipse(s * (x - 0.012), z + 0.004, 0.042, 0.06, 12), skull, dark, 0.03, 0.005))
        d = 0.13 * math.tan(math.radians(tilt))
        pts = [(x - 0.135, z + brow_up - d), (x, z + brow_up + 0.02), (x + 0.13, z + brow_up + d * 0.6)]
        out.append(rope([on(skull, s * a, c, 0.012) for a, c in pts], [(thick * 0.8, thick)] + [(thick, thick)] + [(thick * 0.45, thick * 0.5)], brow, 8, 3))
    if mouth:
        out.append(rope([on(skull, a, 4.33 + smile * (abs(a) / 0.15) ** 2, 0.004) for a in (-0.15, -0.08, 0, 0.08, 0.15)], [(0.01, 0.01)] + [(0.018, 0.02)] * 3 + [(0.01, 0.01)], mouth, 6, 2))
    return out


def portrait(here, to="Head", at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """Sculpted and painted head, and its hair (face.py and hair.py). The values are in face.json beside the build script.
    The head stands on z 4.0; at, turn and size work as in place(), for another body."""
    values = json.loads((Path(here).resolve().parent / "face.json").read_text())
    face, style = values["face"], values.get("hair")
    out = Path(here).resolve().parent / "textures"
    out.mkdir(exist_ok=True)
    made = [face_head("Head", save=out / "Head.png", **face)]
    MADE["Head"] = [to, "Head"]
    if style is not None:
        made.append(hair("Hair", face, save=out / "Hair.png", **style))
        MADE["Hair"] = [to, "head"]
    for ob in made:
        place(ob, at, turn, size)
        bm = filmkit.bmesh.new()
        bm.from_mesh(ob.data)
        filmkit.bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()


def piece(name, parts, to, kind="part", cap=None, **kw):
    """One finished mesh. to: the body part that carries it. kind: which triangle cap holds."""
    assert to in JOINTS, f"{name}: no joint called {to}, only {list(JOINTS)}"
    kind = name if name in ("Torso", "Head") and "Torso" in JOINTS else kind
    ob = filmkit.finish(name, parts, cap or (99999 if kind in ("part", "Torso", "Head") else CAPS[kind]), **kw)  # reducing a suit part ruins its panels: build it lean instead
    MADE[name] = [to, kind]
    return ob


def body(colours, extra=None):
    """The six body parts. colours: {part: make() cuts}. extra: {part: [panels]}."""
    extra = extra or {}
    for s, side in SIDE.items():
        for what, blocks in (("Arm", ARM), ("Leg", LEG)):
            n = side + what
            piece(n, [blocks[s].make(*colours.get(n, colours.get(what)))] + extra.get(n, []), n)
    piece("Torso", [TORSO.make(*colours["Torso"])] + extra.get("Torso", []), "Torso")


def grip(s=-1, pitch=0):
    """Frame of a held item at the bottom of the arm: z forward out of the fist, y up, x to the hero's left. pitch tips the item up."""
    return Matrix.Translation((1.5 * s, 0, 2.2)) @ Matrix.Rotation(math.radians(90 - pitch), 4, "X")


def done(here, pose=None, height=None, glow="#FFFFFF", scale=1.0, **extra):
    """Colours, joints, files: <name>.glb stands straight for welding, <name>_statue.glb stands in its pose.
    scale: size of the finished model compared with the build. Build large things small: the kit's edges and gaps suit models 1 to 8 units big."""
    here = Path(here).resolve().parent
    name = here.name
    obs = {n: bpy.data.objects[n] for n in MADE}
    for n, ob in obs.items():
        me = ob.data
        col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        shade = me.color_attributes.get("Shade")
        painted = n in bpy.data.images  # face and hair: the texture has the colour, Shade has the rest
        tone = [tuple(_srgb(c) for c in m.diffuse_color[:3]) for m in me.materials]
        for p in me.polygons:
            for i in p.loop_indices:
                k = shade.data[i].color[:3] if shade else (1, 1, 1)
                col.data[i].color = (*((_srgb(c) for c in k) if painted else (min(a * b, 1) for a, b in zip(tone[p.material_index], k))), 1)
        if shade:
            me.color_attributes.remove(shade)
            col = me.color_attributes["Color"]
        me.color_attributes.active_color = col
        me.color_attributes.render_color_index = 0
        me.materials.clear()
        mat = _textured(n) if painted else bpy.data.materials.get("Flat") or bpy.data.materials.new("Flat")
        me.materials.append(mat)
        me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        j = Vector(JOINTS[MADE[n][0]])
        me.transform(Matrix.Scale(scale, 4) @ Matrix.Translation(-j))
        ob.location = j * scale
    tris = {n: len(o.data.polygons) for n, o in obs.items()}
    bpy.context.view_layer.update()
    spots = [o.matrix_world @ v.co for o in obs.values() for v in o.data.vertices]
    size = [round(max(p[i] for p in spots) - min(p[i] for p in spots), 2) for i in range(3)]
    spec = dict(name=name, size=size, scale=scale, height=height, meshes={n: dict(weld_to=t, kind=k, triangles=tris[n]) for n, (t, k) in MADE.items()},
                joints={n: [c * scale for c in j] for n, j in JOINTS.items()}, pose=pose or {}, glow=glow) | extra
    (here / "spec.json").write_text(json.dumps(spec, indent=1))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(here / f"{name}.blend"))
    _export(here / f"{name}.glb")
    for n, ob in obs.items():
        turn = (pose or {}).get(MADE[n][0])
        if turn:
            ob.rotation_euler = [math.radians(a) for a in turn]
    _export(here / f"{name}_statue.glb")
    for n, t in tris.items():
        print("TRIS", n, t, "of", CAPS[MADE[n][1]], "OVER" if t > CAPS[MADE[n][1]] else "")
    print("TRIS total", sum(tris.values()), "size", size)


def _textured(name):
    """Plain material with the painted texture; the vertex colour travels beside it."""
    mat = bpy.data.materials.new(name + "Paint")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images[name]
    mat.node_tree.links.new(tex.outputs["Color"], next(q for q in mat.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return mat


def _srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _export(path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_normals=True, export_yup=True, export_animations=False)
