"""The fixed lights for review sheets. Suns, so hero size does not matter. The camera looks along +Y."""
import math

import bpy
from mathutils import Vector

LIGHTS = (("Key", 2.6, (-40, -45)), ("Fill", 0.9, (45, -15)), ("Rim", 1.6, (150, -35)))  # strength, (side, down)


def add_lights(scene):
    for name, strength, (side, down) in LIGHTS:
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy, sun.data.angle = strength, math.radians(8)
        a, d = math.radians(side), math.radians(down)
        # side: 0 is the camera, negative is the viewer's left
        travel = Vector((-math.sin(a) * math.cos(d), math.cos(a) * math.cos(d), math.sin(d)))
        sun.rotation_mode, sun.rotation_quaternion = "QUATERNION", travel.to_track_quat("-Z", "Y")
        scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("Sheet")
    scene.world.color = (0.35, 0.35, 0.35)
    if scene.world.node_tree:
        for node in scene.world.node_tree.nodes:
            if node.type == "BACKGROUND":
                node.inputs["Color"].default_value = (0.35, 0.35, 0.35, 1)
