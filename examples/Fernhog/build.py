"""Fernhog, a round forest pet with a coat of fern leaves. Creature with its own joints: soft body melted from simple lumps, eyes laid on it."""
from tailor import *  # noqa: F403

start({"Fur": "#8A6244", "Belly": "#D9B98C", "Leaf": "#4F8A3C", "LeafDark": "#33652F", "Nose": "#2A1E1C", "White": "#F4EFE4", "Paw": "#5C3F2E"})
LEGS = {"FrontLeft": (0.42, -0.5, 0.55), "FrontRight": (-0.42, -0.5, 0.55), "BackLeft": (0.45, 0.55, 0.55), "BackRight": (-0.45, 0.55, 0.55)}
rig({"Body": (0, 0, 0.9), "Head": (0, -0.75, 1.05), "Tail": (0, 1.0, 0.8)} | LEGS)

trunk = melt([ball((0, 0.1, 0.95), (0.78, 0.98, 0.66), "Fur"), ball((0, -0.5, 0.95), (0.6, 0.5, 0.52), "Fur")], "Fur", 0.07, 5, 900)
leaves = []
for r, (tilt, n) in enumerate(((-38, 7), (-14, 9), (10, 9), (34, 9), (58, 7))):  # rows from the neck to the tail
    for i in range(n):
        side = math.radians(-82 + 164 * (i + 0.5 * (r % 2) * 0.6) / (n - 0.6))
        f = math.radians(tilt)
        d = Vector((math.sin(side) * math.cos(f), math.sin(f), math.cos(side) * math.cos(f))).normalized()
        p = on_ray(trunk, (0, 0.1, 0.95), d)
        back = (Vector((0, 1, 0.25)) - d * d.dot(Vector((0, 1, 0.25)))).normalized()
        leaves.append(rope([p - d * 0.06, p + d * 0.12 + back * 0.12, p + d * 0.2 + back * 0.36, p + d * 0.2 + back * 0.56], [(0.07, 0.04), (0.15, 0.04), (0.11, 0.03), (0.015, 0.01)], "Leaf" if (i + r) % 2 else "LeafDark", 6, 2, front=tuple(d)))
piece("Body", [trunk, ball((0, -0.02, 0.74), (0.6, 0.84, 0.5), "Belly", 16)] + leaves, "Body", "large", soft=["Fur", "Belly"])

skull = melt([ball((0, -1.0, 1.12), (0.46, 0.44, 0.42), "Fur"), rope([(0, -1.2, 1.04), (0, -1.5, 0.99), (0, -1.66, 1.0)], [(0.3, 0.26), (0.17, 0.15), (0.09, 0.08)], "Fur", 12, 3, front=(0, 0, 1))], "Fur", 0.04, 4, 900)
head_ = [skull, ball((0, -1.7, 1.03), (0.095, 0.085, 0.08), "Nose", 12)]
for s in (1, -1):
    head_.append(lay(ellipse(s * 0.23, 1.2, 0.085, 0.105), skull, "Nose", 0.025, 0.04))
    head_.append(lay(ellipse(s * 0.205, 1.245, 0.026, 0.03, 10), skull, "White", 0.045, 0.02))
    head_.append(place(lathe((0, 0, 0), [(-0.06, 0.13), (0.02, 0.17), (0.06, 0.16), (0.02, 0.1)], "Fur", 14), (s * 0.36, -0.9, 1.46), (-12, s * 24, s * 18)))
piece("Head", head_, "Head", "head", soft=["Fur"])
for n, (x, y, z) in LEGS.items():
    piece(n, [rope([(x, y, 0.75), (x, y, 0.4), (x, y - 0.02, 0.1)], [(0.2, 0.22), (0.17, 0.18), (0.16, 0.17)], "Fur", 12, 3), ball((x, y - 0.07, 0.09), (0.19, 0.24, 0.09), "Paw", 14)], n, "small", soft=["Fur"])
piece("Tail", [rope([(0, 0.95, 0.8), (0, 1.2, 0.86), (0, 1.36, 1.04)], [(0.14, 0.14), (0.12, 0.12), (0.04, 0.04)], "Fur", 10, 3, front=(1, 0, 0))], "Tail", "small")
done(__file__, {"Head": (6, 0, 14), "FrontLeft": (-22, 0, 0), "BackRight": (-18, 0, 0), "FrontRight": (14, 0, 0), "BackLeft": (14, 0, 0)})
