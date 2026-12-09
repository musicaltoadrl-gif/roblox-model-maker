"""Close views of faces: front, three-quarter, side, plain clay and the flat texture. One row for each face.
sh blender.sh -P preview.py -- faces.json out.png [name ...]
faces.json: {"name": {"face": {any value of sculpt.SPEC}, "hair": {any value of hair.STYLE, or leave it out}}}. One hero's own face.json works too."""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from face import face_head  # noqa: E402
from hair import hair  # noqa: E402

PX = 420


def stage():
    """Soft light from the upper left, fill and rim, like the sheets of the heroes."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine, sc.render.film_transparent = "BLENDER_EEVEE", False
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.44, 0.47, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    for turn, power in (((50, 0, -32), 2.3), ((70, 0, 60), 0.5), ((-60, 0, 160), 1.0)):
        d = bpy.data.lights.new("l", "SUN")
        d.energy, d.angle = power, 0.3
        o = bpy.data.objects.new("l", d)
        o.rotation_euler = [math.radians(v) for v in turn]
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 85
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def shot(sc, cam, obs, yaw, px=PX, aim=(0, 0, 4.6), far=3.9, pitch=0):
    m = Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o not in obs
            o.matrix_world = m
    a, p = Vector(aim), math.radians(pitch)
    cam.location = a + Vector((0, -far * math.cos(p), far * math.sin(p)))
    cam.rotation_euler = (math.pi / 2 - p, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.filepath = "/tmp/_face.png" if not bpy.app.tempdir else bpy.app.tempdir + "face.png"
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    out = np.empty(px * px * 4, np.float32)
    im.pixels.foreach_get(out)
    bpy.data.images.remove(im)
    return out.reshape(px, px, 4)


def small(im, px):
    """Texture at tile size."""
    n = im.size[0]
    d = np.empty(n * n * 4, np.float32)
    im.pixels.foreach_get(d)
    i = (np.arange(px) * n / px).astype(int)
    return d.reshape(n, n, 4)[i][:, i]


def write(rows, path):
    sheet = np.concatenate(rows[::-1])
    im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    im.pixels.foreach_set(sheet.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = str(path), "PNG"
    im.save()
    print("SHEET", path)


if __name__ == "__main__":
    src, out, *names = sys.argv[sys.argv.index("--") + 1 :]
    faces = json.loads(Path(src).read_text())
    if "face" in faces:
        faces = {Path(src).resolve().parent.name: faces}
    sc, cam = stage()
    clay = bpy.data.materials.new("clay")
    rows = []
    for n in names or faces:
        t = time.time()
        ob = face_head(n, **faces[n]["face"])
        obs = [ob] + ([hair(n + "Hair", faces[n]["face"], **faces[n]["hair"])] if "hair" in faces[n] else [])
        print("FACE", n, [sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs], "triangles", round(time.time() - t, 1), "s")
        tiles = [shot(sc, cam, obs, y) for y in (0, 35, 88, 180)]
        skin, ob.data.materials[0] = ob.data.materials[0], clay
        tiles += [shot(sc, cam, [ob], 35), small(bpy.data.images[n], PX)]
        ob.data.materials[0] = skin
        rows.append(np.concatenate(tiles, 1))
    write(rows, out)
