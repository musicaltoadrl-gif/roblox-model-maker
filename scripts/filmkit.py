"""Joins parts into finished meshes: checks for loose parts, reduces, cleans and sets sharp edges."""
from filmhead import *  # noqa: F403
from filmshapes import *  # noqa: F403
from filmshapes import _take  # noqa: F401
from mathutils.bvhtree import BVHTree


def finish(name, parts, target, keep=(), soft=(), crisp=(), smooth=46):
    """One mesh of closed, overlapping shells with at most target triangles. keep: colours whose parts stay as they were built.
    soft: colours with no sharp edge at all, such as skin. crisp: colours where every fold is sharp, such as scales."""
    trees = []
    for o in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        trees.append(BVHTree.FromBMesh(bm))
        bm.free()
    if not name.startswith("Glow"):
        for i, (o, t) in enumerate(zip(parts, trees)):
            if len(parts) > 1 and not any(i != j and t.overlap(u) for j, u in enumerate(trees)):
                print("LOOSE", name, i, kit15.MATERIALS[o.data.polygons[0].material_index], [round(c, 2) for c in o.data.vertices[0].co])
    size = lambda o: len(o.data.polygons)  # noqa: E731
    made = sum(map(size, parts))
    loose = [o for o in parts if size(o) > 120 and kit15.MATERIALS[o.data.polygons[0].material_index] not in keep]
    loose = loose or parts
    total = sum(map(size, loose))
    ratio = 1 if made <= target else (target * 0.995 - made + total) / total
    assert ratio > 0.1, f"{name}: {made} triangles cannot come down to {target}"
    for o in loose if ratio < 1 else ():
        slim(o, ratio)
    bm = bmesh.new()
    shaded = any("Shade" in o.data.color_attributes for o in parts)
    for o in parts:
        if shaded and "Shade" not in o.data.color_attributes:  # parts without shading count as fully lit
            o.data.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [1.0] * 4 * len(o.data.loops))
        bm.from_mesh(o.data)
        bpy.data.objects.remove(o)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(6):  # a triangle with no area
        thin = [f for f in bm.faces if f.calc_area() < 4e-6]
        if not thin:
            break
        short = [min(f.edges, key=lambda e: e.calc_length()) for f in thin]
        bmesh.ops.collapse(bm, edges=list({e for e in short if e.calc_length() < 0.02}))
        wide = [f for f in bm.faces if f.calc_area() < 4e-6]
        bmesh.ops.rotate_edges(bm, edges=list({max(f.edges, key=lambda e: e.calc_length()) for f in wide}))
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    for v in bm.verts:  # the reduction can push a sole just under the floor
        if -0.02 < v.co.z < 0.01:
            v.co.z = 0
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        m = kit15.MATERIALS[e.link_faces[0].material_index]
        e.smooth = e.calc_face_angle(9) < math.radians(120 if m in soft else 14 if m in crisp else smooth)
    me = bpy.data.meshes.new(name)
    for m in kit15.MATERIALS:
        me.materials.append(bpy.data.materials[m])
    bm.to_mesh(me)
    print(f"FINISH {name}: {made} to {len(bm.faces)}", flush=True)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def turn_copy(name, new):
    """Mirror image of a finished mesh, for the other arm."""
    ob = bpy.data.objects[name].copy()
    ob.data = ob.data.copy()
    ob.name = ob.data.name = new
    bpy.context.collection.objects.link(ob)
    ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    ob.data.flip_normals()
    return ob
