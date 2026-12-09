"""LampCart, a small delivery cart: panelled cab cut on a block, a canvas roof, and four wheels that turn on their own joints. Vehicle."""
from tailor import *  # noqa: F403

start({"Body": "#C8503A", "BodyDark": "#8E3429", "Cream": "#EFE3C8", "Steel": "#8F979E", "Tyre": "#25282C", "Hub": "#E0B04A", "Glass": "#3E6472", "Wood": "#8A623E", "Glow": "#FFE39A"})
WHEELS = {"FrontLeft": (0.98, -1.1, 0.42), "FrontRight": (-0.98, -1.1, 0.42), "BackLeft": (0.98, 1.1, 0.42), "BackRight": (-0.98, 1.1, 0.42)}
rig({"Chassis": (0, 0, 0.42)} | WHEELS)

cab = Block((0, -0.95, 1.3), (1.7, 1.2, 1.6), 0.16)  # front middle u 0, side middle 1.45, back 2.9
g = Garment(cab, "Body", grid=0.3)
g.panel(rect(-0.66, 0.66, 1.35, 1.92, 0.08), "Cream", 0.03)
g.panel(rect(-0.58, 0.58, 1.42, 1.85, 0.06), "Glass", -0.02, halo=False)
g.panel(rect(1.0, 1.9, 0.62, 1.95, 0.06), "Body", 0.03, both=True)  # doors
g.panel(rect(1.1, 1.8, 1.4, 1.86, 0.06), "Glass", 0.0, both=True, halo=False)
g.panel(rect(1.66, 1.82, 1.18, 1.24), "Steel", 0.07, both=True, halo=False)
ribs(g, -0.34, 0.34, 0.74, 1.14, 5, "Steel", 0.04)
g.band(1.2, 1.28, "Cream", 0.04)
bed = Garment(Block((0, 0.78, 0.98), (1.8, 2.1, 0.8), 0.05), "Wood", grid=0.4)
for z in (0.79, 0.98, 1.17):
    bed.band(z - 0.012, z + 0.012, "BodyDark", -0.02, soft=0.008, halo=False)
bed.band(1.3, 1.5, "BodyDark", 0.03)
roof = Block((0, 0.78, 2.0), (1.84, 2.1, 0.5), 0.2).make("Cream")
posts = [box((x, y, 1.6), (0.09, 0.09, 0.7), 0.02, "Steel", seg=1) for x in (-0.8, 0.8) for y in (-0.16, 1.7)]
frame = [box((0, 0, 0.5), (1.4, 3.3, 0.24), 0.05, "BodyDark", seg=2), box((0, -1.62, 0.5), (1.8, 0.16, 0.2), 0.05, "Steel", seg=2)]
axles = [rope([(-0.95, y, 0.42), (0.95, y, 0.42)], (0.07, 0.07), "Steel", 8, 1) for y in (-1.1, 1.1)]
crates = [box((-0.35, 0.5, 1.56), (0.6, 0.6, 0.45), 0.03, "Wood", seg=1), box((0.4, 1.0, 1.52), (0.5, 0.7, 0.36), 0.03, "Body", seg=1)]
lamps = [lathe((s * 0.56, -1.53, 0.95), [(0, 0.17), (0.08, 0.17), (0.12, 0.14), (0.08, 0.11)], "Steel", 18) for s in (1, -1)]
piece("Chassis", [g.make(), bed.make(), roof] + posts + frame + axles + crates + lamps, "Chassis", "large")
piece("GlowLamps", [lathe((s * 0.56, -1.53, 0.95), [(0.06, 0.12), (0.11, 0.11), (0.14, 0.05)], "Glow", 16) for s in (1, -1)], "Chassis", "small")
for n, c in WHEELS.items():
    s = 1 if c[0] > 0 else -1
    nuts = [lathe(Vector(c) + Vector((s * 0.1, 0.17 * math.cos(a), 0.17 * math.sin(a))), [(0, 0.03), (0.05, 0.03)], "Steel", 6, (s, 0, 0)) for a in (2 * math.pi * i / 5 for i in range(5))]
    piece(n, [lathe(c, [(-0.13, 0.34), (-0.1, 0.41), (0.1, 0.41), (0.13, 0.34), (0.1, 0.27)], "Tyre", 28, (s, 0, 0)), lathe(c, [(0.05, 0.28), (0.12, 0.26), (0.13, 0.1), (0.17, 0.08)], "Hub", 20, (s, 0, 0))] + nuts, n, "small")
done(__file__, {"FrontLeft": (0, 0, 14), "FrontRight": (0, 0, 14)}, scale=2.5)
