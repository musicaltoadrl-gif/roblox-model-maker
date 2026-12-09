"""NetLoft, a fisher's hut on stilts. Building: built 5 units high and exported four times larger, with a door on its own hinge."""
from tailor import *  # noqa: F403

start({"Plank": "#7FA3A0", "PlankDark": "#5F827F", "Trim": "#EFE8D6", "Roof": "#B5533C", "RoofDark": "#8C3D2D", "Wood": "#7A5A40", "WoodDark": "#553D2B", "Stone": "#8B8D8A", "Iron": "#33383D", "Glow": "#FFD98A"})
rig({"House": (0, 0, 0), "Door": (-0.3, -1.06, 1.1)})

walls = Block((0, 0, 2.05), (2.6, 2.1, 1.9), 0.04)  # front middle u 0, side middle 2.35, back 4.7
w = Garment(walls, "Plank", grid=0.6)
for i in range(1, 9):
    w.band(1.1 + 0.21 * i, 1.125 + 0.21 * i, "PlankDark", -0.015, soft=0.008, halo=False)
for u in (1.3, 3.4):  # corner boards
    w.panel(rect(u - 0.1, u + 0.1, 1.0, 3.1), "Trim", 0.035, both=True, halo=False)
w.panel(rect(-0.4, 0.4, 1.0, 2.5), "Trim", 0.04, halo=False)
w.panel(rect(-0.31, 0.31, 1.0, 2.41), "WoodDark", -0.04, halo=False)
WINDOWS = [(0.85, 1.9), (2.35, 1.9), (-2.35, 1.9), (4.7, 1.9)]
for u, z in WINDOWS:
    w.panel(rect(u - 0.29, u + 0.29, z - 0.3, z + 0.36), "Trim", 0.045, halo=False)
gable = prism([(-1.28, 0), (1.28, 0), (0, 1.05)], 2.06, "Plank", Matrix.Translation((0, 0, 2.97)) @ rx(90))
roof = []
for s in (1, -1):
    for k in range(5):  # rows of shingles from the eaves up, each over the one below
        t = k / 5
        x, z = s * (1.62 - 1.5 * t), 2.8 + 1.23 * t
        roof.append(box((x - s * 0.14, 0, z + 0.12), (0.46, 2.6, 0.08), 0.015, "Roof" if k % 2 else "RoofDark", ry(s * 45), seg=1))
roof.append(box((0, 0, 4.08), (0.34, 2.68, 0.16), 0.04, "RoofDark", seg=1))
deck = [box((0, -0.35, 1.02), (3.1, 3.2, 0.16), 0.03, "Wood", seg=1)] + [box((0, -1.85 + 0.2 * i, 1.11), (3.06, 0.17, 0.05), 0.01, "Wood" if i % 2 else "WoodDark", seg=1) for i in range(4)]
stilts = [rope([(x, y, 0), (x * 0.96, y * 0.96, 1.0)], (0.1, 0.1), "WoodDark", 8, 1) for x in (-1.35, 0, 1.35) for y in (-1.75, 0, 1.05)]
stones = [ball((x, y, 0.06), (0.24, 0.22, 0.13), "Stone", 8) for x in (-1.35, 0, 1.35) for y in (-1.75, 0, 1.05)]
steps = [box((0, -2.02 - 0.2 * i, 0.84 - 0.24 * i), (0.9, 0.26, 0.08), 0.02, "Wood", seg=1) for i in range(4)] + [rope([(s * 0.42, -1.8, 0.98), (s * 0.42, -2.75, 0.0)], (0.05, 0.08), "WoodDark", 6, 1, front=(0, -1, 1)) for s in (1, -1)]
rail = [rope([(s * 1.45, -1.85, 1.05), (s * 1.45, -1.85, 1.62)], (0.05, 0.05), "Trim", 8, 1) for s in (1, -1)] + [rope([(s * 0.55, -1.85, 1.05), (s * 0.55, -1.85, 1.62)], (0.05, 0.05), "Trim", 8, 1) for s in (1, -1)] + [rope([(s * 0.5, -1.85, 1.56), (s * 1.5, -1.85, 1.56)], (0.035, 0.035), "Trim", 8, 1) for s in (1, -1)]
pipe = [rope([(0.75, 0.5, 3.2), (0.75, 0.5, 4.3)], (0.1, 0.1), "Iron", 10, 1), lathe((0.75, 0.5, 4.28), [(0, 0.16), (0.04, 0.16), (0.16, 0.03)], "Iron", 12, (0, 0, 1), (0, -1, 0))]
piece("House", [w.make(), gable] + roof + deck + stilts + stones + steps + rail + pipe, "House", "large")
door = box((0, -1.06, 1.75), (0.6, 0.07, 1.28), 0.015, "Wood", seg=1)
piece("Door", [door, box((0, -1.1, 2.0), (0.6, 0.03, 0.07), 0.01, "Iron", seg=1), box((0, -1.1, 1.45), (0.6, 0.03, 0.07), 0.01, "Iron", seg=1), ball((0.22, -1.13, 1.72), (0.035, 0.04, 0.035), "Iron", 8)], "Door", "small")
panes = []
for u, z in WINDOWS:
    for du in (-0.12, 0.12):
        for dz in (-0.11, 0.17):
            panes.append(walls.patch([(u + du - 0.1, z + dz - 0.12, z + dz + 0.12), (u + du + 0.1, z + dz - 0.12, z + dz + 0.12)], "Glow", 0.06, 0.01))
piece("GlowWindows", panes, "House", "small")
done(__file__, {"Door": (0, 0, -50)}, scale=4, glow="#FFD98A")
