"""Palette, rings and lofts. Hero faces -Y, hero's left is +X."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

MATERIALS = []  # names, in slot order; every part shares the list so booleans keep the indices


def set_palette(palette):
    """palette: {name: '#RRGGBB'}. Call once, before any part is made."""
    MATERIALS.clear()
    for name, code in palette.items():
        mat = bpy.data.materials.new(name)
        srgb = [int(code[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
        mat.diffuse_color = (*lin, 1)
        for node in mat.node_tree.nodes if mat.node_tree else ():
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Base Color"].default_value = (*lin, 1)
                node.inputs["Roughness"].default_value = 0.7
        MATERIALS.append(name)


def oval(n, hw, hd, e=2.0):
    """Superellipse section. Point 0 is the front (-Y), then towards +X. e above 2 is squarer."""
    pts = []
    for k in range(n):
        s, c = math.sin(2 * math.pi * k / n), math.cos(2 * math.pi * k / n)
        pts.append((math.copysign(abs(s) ** (2 / e), s) * hw, -math.copysign(abs(c) ** (2 / e), c) * hd))
    return pts


def ring(section, z, cx=0.0, cy=0.0):
    """Section at height z. z may be a list with one height per point."""
    zs = z if isinstance(z, (list, tuple)) else [z] * len(section)
    return [Vector((x + cx, y + cy, h)) for (x, y), h in zip(section, zs)]


def axis_frame(origin, direction, front=(0, -1, 0)):
    """Matrix that puts local Z along direction and keeps local -Y near front."""
    z = Vector(direction).normalized()
    y = -(Vector(front) - Vector(front).dot(z) * z).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def _part(verts, faces, mats):
    me = bpy.data.meshes.new("part")
    me.from_pydata(verts, [], faces)
    for name in MATERIALS:
        me.materials.append(bpy.data.materials[name])
    me.polygons.foreach_set("material_index", [MATERIALS.index(m) for m in mats])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("part", me)
    bpy.context.collection.objects.link(ob)
    return ob


def loft(rings, mats, frame=None, start=None, end=None):
    """Closed skin over rings. mats: one name, or one per gap. start/end: optional fan point for that cap."""
    frame = frame or Matrix()
    n = len(rings[0])
    if isinstance(mats, str):
        mats = [mats] * (len(rings) - 1)
    assert len(mats) == len(rings) - 1 and all(len(r) == n for r in rings)
    verts = [frame @ p for r in rings for p in r]
    faces, fm = [], []
    for i, m in enumerate(mats):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
            fm.append(m)
    for base, tip, m in ((0, start, mats[0]), ((len(rings) - 1) * n, end, mats[-1])):
        loop = [base + k for k in range(n)]
        if tip is None:
            faces.append(loop)
            fm.append(m)
        else:
            verts.append(frame @ Vector(tip))
            for k in range(n):
                faces.append((loop[k], loop[(k + 1) % n], len(verts) - 1))
                fm.append(m)
    return _part(verts, faces, fm)
