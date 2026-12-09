"""Review sheet made from the exported files, not the .blend, so lost normals or colours show.
Top: the model in its pose from the front, three-quarter, side and back. Below: close views (an R6 character) or more angles (anything else), then the largest pieces alone.
sh blender.sh -P sheet.py -- <model folder> [more model folders: one line-up picture instead]"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import add_lights  # noqa: E402

folders = [Path(a).resolve() for a in sys.argv[sys.argv.index("--") + 1 :]]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
TMP = folders[0] / "review" / "_tmp.png"
TMP.parent.mkdir(exist_ok=True)


def bring(path, glow):
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    obs = [o for o in scene.objects if o not in before and o.type == "MESH"]
    paint = {o: next((n.image for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE"), None) for o in obs}
    for lit, im in [(False, None), (True, None)] + [(False, i) for i in paint.values() if i]:
        mat = bpy.data.materials.new("m")
        b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        a, g = mat.node_tree.nodes.new("ShaderNodeVertexColor"), mat.node_tree.nodes.new("ShaderNodeGamma")
        a.layer_name = obs[0].data.color_attributes[0].name
        g.inputs["Gamma"].default_value = 2.2  # the file holds sRGB numbers, as Roblox reads them
        mat.node_tree.links.new(a.outputs["Color"], g.inputs["Color"])
        out = g.outputs[0]
        if im:  # Roblox multiplies the texture by the vertex colour
            tex, mix = mat.node_tree.nodes.new("ShaderNodeTexImage"), mat.node_tree.nodes.new("ShaderNodeMix")
            tex.image, mix.data_type, mix.blend_type = im, "RGBA", "MULTIPLY"
            mix.inputs["Factor"].default_value = 1
            mat.node_tree.links.new(tex.outputs["Color"], mix.inputs[6])
            mat.node_tree.links.new(out, mix.inputs[7])
            out = mix.outputs[2]
        mat.node_tree.links.new(out, b.inputs["Emission Color" if lit else "Base Color"])
        b.inputs["Roughness"].default_value = 0.5
        if lit:
            b.inputs["Emission Strength"].default_value = 1.0
            b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        for o in obs:
            if o.name.startswith("Glow") == lit and paint[o] == im:
                o.data.materials.clear()
                o.data.materials.append(mat)
    return obs


add_lights(scene)
scene.render.engine, scene.render.film_transparent = "BLENDER_EEVEE", True
scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
scene.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type, cam.rotation_euler = "ORTHO", (math.pi / 2, 0, 0)
scene.collection.objects.link(cam)
scene.camera = cam


def box(obs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def shot(obs, w, h, yaw, pitch, aim=None, span=None):
    """span: studs across the height of the picture; left out, the objects fill it."""
    m = Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    keep = {o: o.matrix_world.copy() for o in obs}
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in obs
    for o in obs:
        o.matrix_world = m @ keep[o]
    lo, hi = box(obs)
    a = m @ Vector(aim) if aim else (lo + hi) / 2
    cam.location = (a.x, -100, a.z)
    cam.data.sensor_fit, cam.data.ortho_scale = "VERTICAL", span or 1.08 * max(hi.z - lo.z, (hi.x - lo.x) * h / w)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.filepath = w, h, str(TMP)
    bpy.ops.render.render(write_still=True)
    for o in obs:
        o.matrix_world = keep[o]
    im = bpy.data.images.load(str(TMP))
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    px = px.reshape(h, w, 4)
    px[..., :3] = px[..., :3] * px[..., 3:] + 0.6 * (1 - px[..., 3:])
    px[..., 3] = 1
    return px


def write(rows, path):
    sheet = np.concatenate(rows[::-1])  # pixels start at the bottom
    im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw, im.file_format = str(path), "PNG"
    im.save()
    print("SHEET", path)


if len(folders) == 1:
    f = folders[0]
    spec = json.loads((f / "spec.json").read_text())
    obs = bring(f / f"{f.name}_statue.glb", spec["glow"])
    rows = [np.concatenate([shot(obs, 450, 600, y, p, None, None) for y, p in ((0, 0), (-35, 8), (-90, 0), (180, 0))], 1)]
    head = [o for o in obs if spec["meshes"].get(o.name, {}).get("weld_to") in ("Head", "Torso")]
    k = spec["scale"]
    if {"Head", "Torso"} <= set(spec["joints"]) and head:
        near = [shot(head, 450, 450, 0, 0, (0, 0, 4.65 * k), 1.9 * k), shot(head, 450, 450, 40, 0, (0, 0, 4.65 * k), 1.9 * k), shot(head, 450, 450, 25, 0, (0, 0, 3.1 * k), 2.6 * k), shot(obs, 450, 450, 155, 25)]
    else:
        near = [shot(obs, 450, 450, y, p) for y, p in ((35, 25), (145, 25), (0, 89), (-35, -20))]  # the last from below
    rows.append(np.concatenate(near, 1))
    worn = [o for o in bring(f / f"{f.name}.glb", spec["glow"]) if spec["meshes"].get(o.name.split(".")[0], {}).get("kind") not in (("part", "Torso", "Head") if "Torso" in spec["joints"] else ()) and not o.name.startswith("Glow")]
    worn = sorted(worn, key=lambda o: -len(o.data.polygons))[:3]
    tiles = [shot([o], 300, 300, y, p) for o in worn for y, p in ((35, 15), (-80, 10))]
    tiles += [np.ones((300, 300, 4), np.float32) * [0.6, 0.6, 0.6, 1] for _ in range(6 - len(tiles))]
    rows.append(np.concatenate(tiles, 1).astype(np.float32))
    write(rows, f / "review" / f"{f.name}.png")
else:
    tiles = []
    for f in folders:
        obs = bring(f / f"{f.name}_statue.glb", json.loads((f / "spec.json").read_text())["glow"])
        tiles.append(np.concatenate([shot(obs, 400, 480, -30, 8), shot(obs, 400, 480, 180, 0)]))
    per = 5
    tiles += [np.ones((960, 400, 4), np.float32) * np.array([0.6, 0.6, 0.6, 1], np.float32) for _ in range(-len(tiles) % per)]
    write([np.concatenate(tiles[i : i + per], 1) for i in range(0, len(tiles), per)], folders[0].parent / "review" / "lineup.png")
TMP.unlink()
