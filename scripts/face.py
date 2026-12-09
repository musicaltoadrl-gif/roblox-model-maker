"""Hero head with a sculpted, painted face. Runs inside Blender; no image generator is used anywhere.
from face import face_head; ob = face_head("Face", skin="#E2AE8C", iris="#4C7FB0", ...)   # any value of sculpt.SPEC"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brush import rgb  # noqa: E402
from features import paint_face  # noqa: E402
from sculpt import SPEC, curve, jawline, surface  # noqa: E402

SIZE = 1024
NECK = 0.06  # part of the texture height for the neck
WHITE = (0.985, 0.5)  # a white spot in the texture: parts with their own flat colour point here
SKIN = (0.965, 0.5)  # a plain skin spot, for ears
FRONT = 78.0  # degrees to each side that get most of the texture
TURN = [(-180, 0.0), (-FRONT, 0.10), (FRONT, 0.85), (180, 0.95)]


def u_of(a):
    return np.interp(a, [p[0] for p in TURN], [p[1] for p in TURN])


def v_of(t):
    return np.where(np.asarray(t) >= 0, NECK + (1 - NECK) * np.asarray(t), NECK * (1 + np.asarray(t)))


def grid(size):
    """Angle and height at every texel."""
    u, v = (np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size
    a = np.interp(u, [p[1] for p in TURN], [p[0] for p in TURN])
    t = np.where(v >= NECK, (v - NECK) / (1 - NECK), v / NECK - 1)
    return np.meshgrid(a, t)


def columns():
    """Angles of the mesh columns: close together at the nose and eyes, wide apart under the hair."""
    half = [0, 2.6, 5.2, 7.8, 10.6, 13.6, 16.8, 20, 23.2, 26.4, 29.8, 33.4, 37.4, 42, 47.5, 54, 62, 71, 81, 93, 108, 126, 150]
    return [-a for a in half[:0:-1]] + half + [180]


def rows(f):
    """Heights of the mesh rows on the middle line, then as t."""
    m, e, nb = f["mouth_z"], f["eye_z"], 4.395 - 0.07 * (f["nose_l"] - 1)
    z = [4.035, 4.06, 4.1, 4.145, m - 0.083, m - 0.052, m - 0.028, m - 0.002, m + 0.018, m + 0.042, m + 0.075, nb - 0.018, nb + 0.004, nb + 0.024, nb + 0.052, nb + 0.085, nb + 0.12,
         e - 0.062, e - 0.034, e - 0.008, e + 0.02, e + 0.05, e + 0.08, e + 0.112, e + 0.15, e + 0.2, 4.89, 4.97, 5.05, 5.12, 5.165, 5.19]
    z = sorted(z)
    z = [a for a, b in zip(z, z[1:] + [9]) if b - a > 0.009]
    return [-1, -0.45, -0.12] + [(a - 4.035) / (5.2 - 4.035) for a in z]


def ear(f, s):
    """One ear as rings from the outer edge to the bowl: points and faces, with a shade for each point."""
    n = 14
    rings = [(1.0, -0.03, 0.9), (1.06, 0.035, 1.0), (0.98, 0.06, 1.04), (0.8, 0.052, 0.97), (0.66, 0.026, 0.80), (0.46, 0.036, 0.93), (0.28, 0.008, 0.68)]
    pts, tone = [], []
    for k, out, shade in rings:
        for i in range(n):
            w = 2 * np.pi * i / n
            c, d = np.cos(w), np.sin(w)
            wide = 0.082 * (1 + 0.16 * d)  # wider at the top than at the lobe
            off = 0.05 * (1 - min(k, 1))  # the bowl sits low and to the front
            y, z = 0.045 - off + c * wide * k + 0.03 * d * k, 4.555 - off + d * 0.145 * k
            z += f["ear_point"] * max(d, 0) ** 6 * min(k, 1)  # elf or demon ears
            flare = 0.028 * np.clip(c, -0.4, 1)  # the back edge stands off the head
            pts.append((s * (0.538 * f["width"] + out + flare * k), y, z))
            tone.append(shade - (0.06 if k < 0.9 and d < -0.6 else 0))
    pts.append((s * (0.538 * f["width"] - 0.005), 0.0, 4.515))
    tone.append(0.5)
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    faces += [((len(rings) - 1) * n + i, (len(rings) - 1) * n + (i + 1) % n, len(pts) - 1) for i in range(n)]
    return pts, [q if s > 0 else q[::-1] for q in faces], tone


def face_head(name="Face", size=SIZE, save=None, **spec):
    """The finished head object. save: also write the texture as a .png there."""
    wrong = set(spec) - set(SPEC)
    assert not wrong, f"unknown face values: {sorted(wrong)}"
    f = SPEC | spec
    cols, ts = columns(), rows(f)
    A, T = np.meshgrid(cols[:-1], ts)
    P = surface(f, A, T, False)
    n, m = len(cols) - 1, len(ts)
    verts = [tuple(p) for p in P.reshape(-1, 3)] + [(0, 0, 5.2)]
    faces, uv = [], []
    for j in range(m - 1):
        for i in range(n):
            k = (i + 1) % n
            faces.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
            uv.append([(u_of(cols[i]), v_of(ts[j])), (u_of(cols[i + 1]), v_of(ts[j])), (u_of(cols[i + 1]), v_of(ts[j + 1])), (u_of(cols[i]), v_of(ts[j + 1]))])
    for i in range(n):
        faces.append(((m - 1) * n + i, (m - 1) * n + (i + 1) % n, len(verts) - 1))
        uv.append([(u_of(cols[i]), v_of(ts[-1])), (u_of(cols[i + 1]), v_of(ts[-1])), (u_of((cols[i] + cols[i + 1]) / 2), 0.999)])
    shade = [1.0] * len(verts)
    if f["ears"]:
        for s in (1, -1):
            p, q, tone = ear(f, s)
            base = len(verts)
            verts += p
            shade += tone
            faces += [tuple(base + i for i in face) for face in q]
            uv += [[SKIN] * len(face) for face in q]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer, tint = me.uv_layers.new(name="UVMap"), me.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER")
    i = 0
    for face, places in zip(faces, uv):
        for v, p in zip(face, places):
            layer.data[i].uv = p
            tint.data[i].color = (shade[v], shade[v] ** 1.5, shade[v] ** 1.6, 1)
            i += 1
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(material(name, texture(f, size, name, save)))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob["face"] = 1
    return ob


def texture(f, size, name, save=None):
    a, t = grid(size)
    px = paint_face(f, a, t)
    px[:, int(0.955 * size) : int(0.975 * size)] = rgb(f["skin"]) * [1.0, 0.93, 0.92]
    px[:, int(0.975 * size) :] = 1
    im = bpy.data.images.new(name, size, size)
    im.pixels.foreach_set(np.concatenate([np.clip(px, 0, 1), np.ones((size, size, 1))], -1).astype(np.float32).ravel())
    if save:
        im.filepath_raw, im.file_format = str(save), "PNG"
        im.save()
    im.pack()
    return im


def material(name, im):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = im
    b = next(q for q in nodes if q.type == "BSDF_PRINCIPLED")
    tint, mix = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeMix")  # Roblox multiplies the two, so the preview does
    tint.layer_name, mix.data_type, mix.blend_type = "Shade", "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1
    mat.node_tree.links.new(tex.outputs["Color"], mix.inputs[6])
    mat.node_tree.links.new(tint.outputs["Color"], mix.inputs[7])
    mat.node_tree.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    return mat
