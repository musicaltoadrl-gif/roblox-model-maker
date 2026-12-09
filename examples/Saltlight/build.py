"""Saltlight, keeper of a lighthouse that walks: teal oilskin coat, mustard yoke and boots, brass headlamp, hooked lantern staff.
R6 character with a sculpted face, hair, a piece cut on the head and a held item."""
from tailor import *  # noqa: F403

start({"Oil": "#1F5D68", "OilDark": "#17434C", "Mustard": "#D99A2B", "Cream": "#E9DFC6", "Rope": "#C8AE7C", "Brass": "#B8863B", "BrassDark": "#6E4E22", "Rubber": "#22272E",
       "Trouser": "#3F3B4C", "Wood": "#6B4A30", "Skin": values(__file__)["skin"], "Glow": "#FFD070"})

# ---------------------------------------------------------------- coat
t = torso("Oil", chest=0.07, waist=0.03, end="Cream")
t.panel([(-0.42, 2.2), (0.34, 2.2), (0.46, 3.0), (0.5, 3.8), (-0.5, 3.8), (-0.46, 3.0)], "OilDark", 0.035, stitch=0.04)  # storm flap
for z in (2.5, 2.85, 3.2):  # rope loops and brass toggles
    line(t, [(-0.3, z), (0.3, z + 0.02)], "Rope", 0.04, 0.06)
    for u in (-0.3, 0.3):
        t.panel(rect(u - 0.05, u + 0.05, z - 0.07, z + 0.08, 0.02), "Brass", 0.1, soft=0.025, halo=False)
YOKE = [(0, 3.5), (0.55, 3.62), (1.0, 3.56), (1.5, 3.5), (2.0, 3.56), (2.5, 3.55), (3.0, 3.35)]
t.band(lambda u: np.interp(abs((u + 3) % 6 - 3), *np.array(YOKE).T), 4.2, "Mustard", 0.06, stitch=0.04)
line(t, YOKE, "Cream", 0.05, 0.085, both=True)
waist_folds(t)
belted(t, 2.05, 2.26, "Rubber", buckle="Brass", inner="BrassDark", pouches=(0.75,), pouch="OilDark", flap="Oil")
tails = skirt("Oil", 1.05, 4.95, 2.14, 1.25, 0.09, 0.22, 0.035, 5, inner="Mustard")

a = arm("Oil", sag=0.05, cuff=2.72, end="Mustard")
a.band(3.5, 3.62, "Cream", 0.04)
a.folds(3.05, 5, 0.14, 4, (0.6, 1.0), 0.04)
gloves(a, 2.66, "Rubber", cuff="Mustard", pad="BrassDark")

b = leg("Trouser", top=1.0, sag=0.05)
b.seam([(1, 1.0), (1, 2.0)])
b.fold([(-0.45, 1.74), (0, 1.66), (0.45, 1.76)], 0.04)
b.fold([(1.6, 1.34), (2, 1.26), (2.45, 1.35)], 0.04)
boots(b, 1.0, "Mustard", "Rubber", cuff="Cream", straps=(0.62,), strap="Rubber", metal="Brass")
dress(t, a, b, shoulder("Mustard", 0.08), Torso=[stand("Cream", 0.26, 0.6, 14, flare=0.04, dip=0.5)])
piece("CoatTails", [tails, TORSO.band(2.08, 2.16, "Oil", 0.06)], "Torso", "medium")

# ---------------------------------------------------------------- head: face.json, then a headlamp strap cut on the same head
portrait(__file__)
form = HeadForm(values(__file__), 0.13, 5.0)  # wide enough to go over the hair
s = Garment(form, "Rubber", -form.round / 2, None, 0.12, caps=False)
s.cut(rect(-2.2, 2.2, 4.86, 4.98))
lamp = form.at(0, 4.92, -0.04)
piece("Headlamp", [s.make(), lathe(lamp, [(0, 0.11), (0.08, 0.12), (0.1, 0.14), (0.14, 0.14), (0.14, 0.1), (0.1, 0.09)], "Brass", 24)], "Head", "medium")
piece("GlowHeadlamp", [lathe(lamp, [(0.08, 0.1), (0.12, 0.095), (0.14, 0.05)], "Glow", 20)], "Head", "small")

# ---------------------------------------------------------------- staff, along the fist's z
g = grip(-1)
at = lambda x, y, z: g @ Vector((x, y, z))  # noqa: E731
way, up = g.to_3x3() @ Vector((0, 0, 1)), g.to_3x3() @ Vector((0, 1, 0))
hook = rope([at(0, 0, 2.3), at(0, 0.02, 2.65), at(0, -0.14, 2.9), at(0, -0.4, 2.92), at(0, -0.52, 2.72)], (0.05, 0.05), "Brass", 8, 4, front=(1, 0, 0))
c = at(0, -0.52, 2.0)
cage = [lathe(c, [(0, 0.2), (0.05, 0.22), (0.1, 0.2)], "Brass", 16, way, up), lathe(c, [(0.5, 0.24), (0.55, 0.24), (0.68, 0.1), (0.76, 0.06)], "Brass", 16, way, up)]
for i in range(4):
    x, y = 0.18 * math.cos(math.pi * (i + 0.5) / 2), 0.18 * math.sin(math.pi * (i + 0.5) / 2)
    cage.append(rope([at(x, y - 0.52, 2.05), at(x, y - 0.52, 2.53)], (0.022, 0.022), "BrassDark", 6, 1, front=(1, 0, 0)))
piece("Staff", [rope([at(0, 0, -1.5), at(0, 0.02, 0.4), at(0, 0, 2.4)], (0.07, 0.07), "Wood", 10, 4, front=(1, 0, 0)), lathe(at(0, 0, 2.2), [(0, 0.1), (0.2, 0.1)], "Brass", 14, way, up), hook] + cage, "RightArm", "weapon")
piece("GlowLantern", [lathe(c, [(0.08, 0.1), (0.2, 0.15), (0.38, 0.15), (0.52, 0.1)], "Glow", 14, way, up)], "RightArm", "small")
done(__file__, {"LeftArm": (12, -12, 0), "RightArm": (-78, 10, 0), "LeftLeg": (-14, -4, 0), "RightLeg": (12, 4, 0), "Head": (0, 0, -6)}, glow="#FFD070")
