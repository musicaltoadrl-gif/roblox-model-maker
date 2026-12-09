"""DiveHelm, a brass diving helmet to wear: one closed shell cut on the plain head, with a window, bolts and side ports.
Accessory on its own joint. The place where it fits an R6 head is kept, so weld it to the head without an offset."""
from tailor import *  # noqa: F403

start({"Brass": "#C08A3E", "BrassDark": "#7A5426", "Dark": "#1B2026", "Glass": "#5FA9B5", "Glow": "#9CF0E4"})
rig({"Head": (0, 0, 4)})

form = HeadForm({"nose_out": 0.2, "brow_ridge": 0.2}, 0.1)  # a flat face, so no nose shows through the shell
h = Garment(form, "Brass", -form.round / 2, lambda u, z: 0.06 * step(4.35, 4.1, z), 0.14, caps=False)
h.band(3.9, 4.16, "BrassDark", 0.06, soft=0.03)
WINDOW = [(0, 4.36), (0.26, 4.4), (0.38, 4.6), (0.26, 4.82), (0, 4.86)]
h.panel([(u * 1.3, 4.61 + (z - 4.61) * 1.3) for u, z in mirror(WINDOW)], "BrassDark", 0.06, soft=0.03, round_=3)
h.panel(mirror(WINDOW), "Glass", 0.015, soft=0.03, round_=3, halo=False)
for z in (4.52, 4.7):
    line(h, [(-0.36, z), (0.36, z)], "BrassDark", 0.03, 0.07)
h.seam([(0.5, 4.98), (0, 5.02), (-0.5, 4.98)])
h.seam([(1.885, 4.2), (1.885, 5.4)])
parts = [h.make()]
for i in range(8):
    a = 2 * math.pi * (i + 0.5) / 8
    parts.append(lathe(form.at(0.415 * math.cos(a), 4.61 + 0.285 * math.sin(a), 0.04), [(0, 0.03), (0.035, 0.03), (0.045, 0.015)], "Brass", 8))
for s in (1, -1):
    parts.append(lathe(form.at(s * 0.94, 4.6, -0.04), [(0, 0.2), (0.1, 0.2), (0.14, 0.16), (0.14, 0.12), (0.1, 0.1)], "BrassDark", 20, (s, 0, 0)))
parts.append(lathe((0, 0.02, 5.24), [(0, 0.16), (0.1, 0.14), (0.14, 0.2), (0.2, 0.2), (0.22, 0.16)], "BrassDark", 16, (0, 0, 1), (0, -1, 0)))
piece("DiveHelm", parts, "Head", "head", soft=["Brass"])
piece("GlowPorts", [lathe(form.at(s * 0.94, 4.6, -0.04), [(0.06, 0.11), (0.12, 0.1), (0.14, 0.05)], "Glow", 16, (s, 0, 0)) for s in (1, -1)], "Head", "small")
done(__file__, glow="#9CF0E4")
