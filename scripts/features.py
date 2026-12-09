"""Paints the face on the sculpt, in the order a painter works: skin, baked shade, colour zones, brows, eyes, lips, beard, marks."""
import numpy as np
from brush import Canvas, blur, mixed, rgb, speckle, spline
from sculpt import along, beard_mask, curve, hairline, lids, lump, relief, round_, step, surface


def paint_face(f, a, t):
    rng = np.random.default_rng(f["seed"])
    P = surface(f, a, t, True)
    x, z = P[..., 0], P[..., 2]
    cols = np.nonzero(np.abs(a[0]) < 86)[0]
    c = Canvas(x, z, (cols[0], cols[-1] + 1), f["skin"])
    front = 1 - step(74, 88, np.abs(a))
    ax = np.abs(x)
    zones(c, f, ax, z, front)
    bake(c, f, a, t, P)
    if f["scalp"]:
        scalp(c, f, a, z, rng)
    for s in (1, -1):
        eye(c, f, s, ax, x, z, rng)
        brow(c, f, s, rng)
    mouth(c, f, ax, x, z)
    if f["beard"]:
        beard(c, f, a, t, z, rng)
    for m in f["marks"]:
        mark(c, f, m)
    return c.col


def zones(c, f, x, z, front):
    """Skin is not one colour: warm cheeks, nose and ears, a paler forehead, a cooler jaw."""
    skin, ez, m = rgb(f["skin"]), f["eye_z"], f["mouth_z"]
    warm = np.clip(skin * [1.0, 0.80, 0.76], 0, 1)
    c.lay(front * lump(x, z, 0.35, ez - 0.16, 0.16, 0.10, -0.3), warm, 0.55 * f["blush"])
    c.lay(front * lump(x, z, 0, 4.45, 0.09, 0.07), warm, 0.50 * f["blush"])
    c.lay(front * lump(x, z, 0, 4.09, 0.10, 0.05), warm, 0.30 * f["blush"])
    c.lay(front * lump(x, z, 0, 4.86, 0.34, 0.10), np.clip(skin * [1.04, 1.05, 1.02], 0, 1), 0.6)
    c.lay(front * lump(x, z, f["eye_x"], ez - 0.065, 0.10, 0.03), skin * [0.86, 0.76, 0.78], 0.35 + 0.4 * f["age"])
    c.lay(1 - step(4.0, 4.22, z), skin * [0.90, 0.82, 0.80], 0.5)
    n = speckle(x.shape, 9, f["seed"]) * 0.018 + speckle(x.shape, 2, f["seed"] + 1) * 0.013
    c.col *= 1 + n[..., None] * np.array([0.7, 1.1, 1.2])


def bake(c, f, a, t, P):
    """Shade from the fine sculpt. Only what differs from the plain skull is painted: the game's own light does the rest."""
    def normal(p):
        n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
        return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)

    light = np.array([0.18, -0.62, 0.76])
    light = light / np.linalg.norm(light)
    on = (1 - step(70, 90, np.abs(a))) * step(0.0, 0.03, t) * (1 - step(0.86, 0.93, t))
    built = normal(surface(f, a, t, False))  # the mesh has these shapes: paint only a hint of them
    d = blur((normal(P) - built + 0.30 * (built - normal(surface(f, a, t, None)))) @ light, 2) * on
    h = relief(f, P[..., 0], P[..., 2], True, round_(a)) * on
    px = 1 / c.step
    cave = sum(k * np.clip(blur(h, w * px) - h, 0, 1) / w for k, w in ((0.55, 0.012), (0.34, 0.045)))
    dark = np.clip(0.38 * np.clip(-d, 0, 1) + 0.75 * cave, 0, 0.6)
    bright = np.clip(0.34 * np.clip(d, 0, 1), 0, 0.3)
    c.col *= 1 - dark[..., None] * np.array([0.62, 0.95, 1.0])  # shade on skin turns red, never grey
    c.col += (np.array([1.0, 0.95, 0.88]) - c.col) * bright[..., None] * 0.8
    x, z = np.abs(P[..., 0]), P[..., 2]
    shine = 0.16 * along(x, z, [(0, 4.5), (0, 4.6)], 0.018) + 0.22 * lump(x, z, 0.0, 4.46, 0.026, 0.02) + 0.07 * lump(x, z, 0.34, 4.53, 0.08, 0.03, -0.4)
    c.lay(shine * on, (1.0, 0.96, 0.90))


def eye(c, f, s, ax, x, z, rng):
    ex, ez, w = f["eye_x"], f["eye_z"], f["eye_w"]
    iris = rgb(f["iris2"] if s < 0 and f["iris2"] else f["iris"])
    q = np.linspace(ex - w, ex + w, 33)
    up, low, _ = lids(f, q)
    shape = np.concatenate([np.stack([s * q, up], 1), np.stack([s * q, low], 1)[-2:0:-1]])
    win = c.window(shape, 0.03)
    hole = np.zeros(x.shape)
    hole[win] = c.inside(shape, win, 0.0018)
    if f["shadow"]:  # eye shadow, or the dark paint round a mask's eye holes
        c.lay(lump(x, z, s * (ex + 0.015), ez + 0.028, w * 1.12, 0.052) * 1.25, f["shadow"], 0.75, mode="mix")
    if f["glow_eyes"]:
        c.lay(hole, f["glow_eyes"])
        c.lay(hole * lump(x, z, s * ex, ez, w * 0.6, 0.03), (1, 1, 1), 0.8)
    else:
        upper, lower, _ = lids(f, ax)
        c.lay(hole, (0.90, 0.875, 0.85))
        c.lay(hole * step(0.55, 1.05, np.abs(ax - ex) / w), (0.70, 0.55, 0.50), 0.55)
        r, cx, cz = f["iris_r"], s * (ex - 0.004) + f["gaze"], ez + 0.012
        d = np.hypot(x - cx, z - cz) / r
        ang = np.arctan2(z - cz, x - cx)
        on = hole * (1 - step(0.95, 1.05, d))
        fibre = 0.5 + 0.5 * np.sin(ang * 23 + 3 * np.sin(ang * 7)) * np.sin(ang * 11 + 1)
        c.lay(on, iris * 0.62)
        c.lay(on * (1 - step(0.55, 0.95, d)) * (0.55 + 0.45 * fibre), np.clip(iris * 1.15 + 0.03, 0, 1))
        c.lay(on * np.clip(-(z - cz) / r, 0, 1) * (1 - step(0.8, 1.0, d)), np.clip(iris * 1.45 + 0.10, 0, 1), 0.75)  # light gathers low in the iris
        c.lay(on * step(0.78, 0.98, d), iris * 0.22, 0.85)
        c.lay(hole * (1 - step(0.40, 0.50, d)), (0.03, 0.025, 0.03))
        c.lay(hole * (1 - step(0.004, 0.034, upper - z)), (0.16, 0.09, 0.09), 0.62)  # shadow of the upper lid
        c.lay(hole * lump(x, z, s * (ex - w + 0.008), ez - f["eye_tilt"], 0.014, 0.011), (0.78, 0.45, 0.42), 0.9)
        c.lay(hole * (1 - step(0.75, 1.15, np.hypot((x - cx + 0.017) / 0.0115, (z - cz - 0.017) / 0.0105))), (1, 1, 1))
        c.lay(hole * (1 - step(0.5, 1.3, np.hypot((x - cx - 0.018) / 0.009, (z - cz + 0.020) / 0.007))), (1, 1, 1), 0.35)
    lash = mixed(mixed(f["brow"], "#140C0A", 0.75), "#000000", 0.3 * f["liner"])
    thick = 0.0052 + 0.0035 * f["lashes"] + 0.006 * f["liner"]
    top = [(s * q[i], up[i] + thick * 0.35, thick * g) for i, g in ((0, 0.25), (3, 0.6), (9, 0.95), (16, 1.0), (23, 1.15), (29, 1.15), (32, 0.8))]
    flick = 0.010 + 0.020 * max(f["lashes"] - 0.4, 0) + 0.018 * f["liner"]
    top.append((s * (q[-1] + flick), up[-1] + flick * (0.15 + 0.5 * f["lashes"]), thick * 0.1))
    c.stroke(top, lash, 0.0015, 0.95)
    if f["lashes"] > 0.5:
        for k in np.linspace(0.35, 1.0, 9):
            i = int(k * 32)
            n = (f["lashes"] - 0.25) * 0.042 * (0.6 + 0.6 * k)
            c.stroke([(s * q[i], up[i] + 0.002, 0.0028), (s * (q[i] + n * (k - 0.35) * 0.7), up[i] + n * 0.55, 0.002), (s * (q[i] + n * (k - 0.25) * 1.3), up[i] + n * 0.9, 0.0004)], lash, 0.001, 0.9)
    c.stroke([(s * q[i], low[i] - 0.002, 0.0022 * g) for i, g in ((6, 0.3), (14, 0.7), (22, 1.0), (29, 1.2), (32, 0.6))], lash, 0.002, 0.35 + 0.4 * f["liner"])
    c.stroke([(s * q[i], low[i] - 0.0085, 0.003) for i in (4, 12, 20, 28)], np.clip(rgb(f["skin"]) * 1.12 + 0.02, 0, 1), 0.003, 0.4)  # wet edge of the lower lid
    lift = 0.014 + 0.016 * (1 - f["hood"])
    fold = [(s * (q[i] + 0.004 * (i - 16) / 16), up[i] + lift * (0.55 + 0.45 * np.sin(np.pi * i / 32)) + 0.01 * (q[i] - ex), 0.0032 * g) for i, g in ((2, 0.3), (8, 0.8), (16, 1), (24, 1), (31, 0.4))]
    c.stroke(fold, rgb(f["skin"]) * [0.58, 0.40, 0.36], 0.0032, 0.75)


def brow(c, f, s, rng):
    """Hairs over a soft base: upright at the nose, then lying along the brow."""
    z0 = f["eye_z"] + f["brow_up"] + (f["brow_raise"] if s > 0 else 0)
    g, n, t = f["brow_gap"], f["brow_len"], f["brow_t"]
    mid = spline([(g, z0 - f["brow_tilt"]), (g + 0.30 * n, z0 - 0.2 * f["brow_tilt"] + 0.3 * f["brow_arch"]), (g + 0.66 * n, z0 + 0.6 * f["brow_tilt"] + f["brow_arch"]), (g + n, z0 + 0.5 * f["brow_tilt"] - 0.4 * f["brow_arch"])], 8)
    k = np.linspace(0, 1, len(mid))
    half = t * 0.5 * np.interp(k, [0, 0.12, 0.55, 1], [0.72, 1.0, 0.92, 0.12])
    edge = np.concatenate([np.stack([s * mid[:, 0], mid[:, 1] + half], 1), np.stack([s * mid[:, 0], mid[:, 1] - half], 1)[::-1]])
    c.fill(edge, f["brow"], 0.0065, 0.72)
    dark, pale = rgb(f["brow"]) * 0.62, np.clip(rgb(f["brow"]) * 1.25, 0, 1)
    for _ in range(int(150 * n / 0.265)):
        q = rng.random() ** 0.9
        o = rng.uniform(-1, 1)
        p = np.array([np.interp(q, k, mid[:, 0]), np.interp(q, k, mid[:, 1] + 0 * half) + o * np.interp(q, k, half) * 0.92])
        turn = np.radians(np.interp(q, [0, 0.15, 0.45, 1], [78, 48, 18, -14]) - o * 16 + rng.normal(0, 6))
        size = t * rng.uniform(0.55, 0.95) * (1 - 0.35 * q)
        d = np.array([np.cos(turn), np.sin(turn)]) * size
        c.stroke([(s * (p[0] - d[0] * 0.4), p[1] - d[1] * 0.4, 0.0021), (s * (p[0] + d[0] * 0.6), p[1] + d[1] * 0.6, 0.0004)], dark if rng.random() < 0.7 else pale, 0.0011, 0.8, smooth=1)


def mouth(c, f, ax, x, z):
    m, w = f["mouth_z"], f["lip_w"]
    skin, lip = rgb(f["skin"]), rgb(f["lips"])
    bow = [(0, 0.82), (0.17, 1.0), (0.45, 0.74), (0.78, 0.30), (1, 0)]
    line = lambda q: m + f["smile"] * (q * w / 0.16) ** 2 + 0.003 * np.cos(q * 6)  # noqa: E731
    q = np.linspace(-1, 1, 41)
    up = line(q) + f["lip_up"] * curve(np.abs(q), bow)
    low = line(q) - f["lip_low"] * np.clip(1 - np.abs(q) ** 2.4, 0, 1) ** 0.8
    k, soft = 0.62 + 0.38 * f["paint_lips"], 0.005 - 0.003 * f["paint_lips"]
    c.fill(np.concatenate([np.stack([q * w, up], 1), np.stack([q * w, line(q)], 1)[::-1]]), lip * [0.80, 0.72, 0.74], soft, k)
    c.fill(np.concatenate([np.stack([q * w, line(q)], 1), np.stack([q * w, low], 1)[::-1]]), lip, soft, k * 0.9)
    c.lay(lump(x, z, -0.02, m - f["lip_low"] * 0.48, 0.075, 0.010), np.clip(lip * 1.35 + 0.08, 0, 1), 0.45 + 0.25 * f["paint_lips"])
    dark = lip * [0.36, 0.22, 0.24]
    c.stroke([(v * w, line(v), g) for v, g in ((-1.06, 0.0022), (-0.8, 0.0036), (-0.4, 0.0042), (0, 0.0036), (0.4, 0.0042), (0.8, 0.0036), (1.06, 0.0022))], dark, 0.0022, 0.92)
    for s in (1, -1):
        c.lay(lump(x, z, s * w * 1.06, line(1.06), 0.014, 0.012), dark, 0.4)
        nb = 4.395 - 0.07 * (f["nose_l"] - 1)
        c.lay(lump(x, z, s * 0.044 * f["nose_w"], nb + 0.002, 0.023, 0.0085, s * 0.35) * 1.3, skin * [0.34, 0.17, 0.15], 0.85)
    c.lay(lump(ax, z, 0, m - f["lip_low"] - 0.022, 0.10, 0.014), skin * [0.66, 0.50, 0.46], 0.40)  # shadow under the lower lip


def beard(c, f, a, t, z, rng):
    """Stubble is a tint with dots. Longer beards are hairs that follow the jaw."""
    kind, tone = f["beard"], rgb(f["beard_c"])
    x = round_(a)  # hairs on the cheek need a scale that does not shrink towards the ear
    c.x, (c.a, c.b) = x, np.searchsorted(a[0], (-112, 112))
    mask = beard_mask(f, x, z) * step(-0.30, -0.05, t)
    if kind == "stubble":
        soft = blur(mask, 14)
        dots = np.clip(speckle(x.shape, 1, f["seed"] + 5) * 1.6, 0, 1)
        c.lay(soft, mixed(f["skin"], tone, 0.62), 0.42)
        c.lay(soft * dots, tone * 0.7, 0.55)
        return
    edge = np.clip(blur(mask, 5) + speckle(x.shape, 3, f["seed"] + 6) * 0.25 * (mask < 0.98), 0, 1) * (mask > 0.02)
    c.lay(edge, tone * 0.72, 0.90 if kind != "short" else 0.80)
    rows, cs = np.nonzero(mask[::4, ::4] > 0.35)
    pick = rng.integers(0, len(rows), 2600 if kind != "moustache" else 500)
    m = f["mouth_z"]
    for r, q in zip(rows[pick] * 4, cs[pick] * 4):
        px, pz = x[r, q], z[r, q]
        side = np.sign(px) or 1
        turn = np.interp(abs(px), [0, 0.1, 0.25, 0.5, 0.8], [-88, -76, -64, -62, -84]) if pz < m else np.interp(abs(px), [0, 0.06, 0.18, 0.3, 0.5, 0.8], [-60, -32, -58, -64, -66, -86])
        turn = np.radians(turn + rng.normal(0, 9))
        size = rng.uniform(0.022, 0.045) * (0.6 if kind == "short" else 1)
        dx, dz = side * np.cos(turn) * size, np.sin(turn) * size
        g = rng.random()
        hair = tone * (0.45 + 0.35 * g) if g < 0.55 else np.clip(tone * (1.0 + 0.45 * g), 0, 1)
        c.stroke([(px - dx * 0.4, pz - dz * 0.4, 0.0024), (px + dx * 0.6, pz + dz * 0.6, 0.0005)], hair, 0.0012, 0.75, smooth=1)


def scalp(c, f, a, z, rng):
    """Hair colour on the skull under the hair mesh, with a ragged edge, so the hair grows out of the skin."""
    line = hairline(f, a)
    wave = speckle(a.shape, 4, f["seed"] + 8) * 0.018 + speckle(a.shape, 1, f["seed"] + 9) * 0.010
    c.lay(step(-0.022, 0.020, z + wave - line), rgb(f["scalp"]) * 0.8, 0.95)


def mark(c, f, m):
    """Scar, war paint or tattoo: {"line": [(x, z, half width)...]} or {"shape": [(x, z)...]}, with c, k, soft."""
    k, soft = m.get("k", 0.85), m.get("soft", 0.002)
    if "line" in m:
        c.stroke(m["line"], m["c"], soft, k)
        if m.get("scar"):
            c.stroke([(x + 0.004, z - 0.002, w * 0.5) for x, z, w in m["line"]], np.clip(rgb(f["skin"]) * 1.15 + 0.03, 0, 1), soft, 0.6)
    else:
        c.fill(spline(m["shape"], 6, True) if m.get("round") else m["shape"], m["c"], soft, k)
