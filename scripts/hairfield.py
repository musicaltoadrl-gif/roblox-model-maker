"""Hair as a field over the head: how it is combed, how thick it is, and the strand texture that follows the comb."""
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brush import blur, rgb, speckle  # noqa: E402
from sculpt import hairline, step, surface  # noqa: E402

C = np.array([0, 0.02, 4.60])
SIZE = 1024
CAP = (0.01, 0.66)  # texture columns of the surface; the locks use the rest


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def skull(f, d):
    """Distance from C to the skull in the directions d."""
    w = np.stack([np.full(d.shape[:-1], 0.572 * f["width"]), np.full(d.shape[:-1], 0.605), np.where(d[..., 2] > 0, 0.612, 0.8)], -1)
    return (np.abs(d / w) ** 2.25).sum(-1) ** (-1 / 2.25)


def head_tree(f):
    """The real head, without the face, for the hair to sit on."""
    a, t = np.meshgrid(np.arange(-180, 180, 6.0), np.concatenate([[-1, -0.5], np.linspace(0, 1, 40)]))
    p = surface(f, a, t, None)
    n, m = p.shape[1], p.shape[0]
    quads = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]
    return BVHTree.FromPolygons([tuple(q) for q in p.reshape(-1, 3)], quads)


def reach(tree, d):
    """Distance from C to the real head in the directions d."""
    out = [tree.ray_cast(tuple(C + 2 * v), tuple(-v))[3] for v in d.reshape(-1, 3)]
    return 2 - np.array([1.45 if q is None else q for q in out]).reshape(d.shape[:-1])


def by_ear(f, p):
    """1 where the ear is, so that hair stays out of its bowl."""
    return step(1.25, 0.85, np.hypot((p[..., 1] - 0.045) / 0.10, (p[..., 2] - 4.555) / 0.165)) * step(0.3, 0.4, np.abs(p[..., 0]))


def comb(s, d):
    """Direction the hair is combed at the directions d from C."""
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    o = np.ones_like(x)
    if s["flow"] == "back":
        v = np.stack([0.15 * x, o, 0.35 - 0.8 * np.clip(0.4 - z, 0, 1)], -1)
    elif s["flow"] == "up":
        v = np.stack([0.15 * x, 0.75 * o, np.where(y < -0.2, 0.8, -0.3)], -1)
    elif s["flow"] == "part":
        away = np.tanh((x * 0.6 - s["part"]) * 30)
        v = np.stack([away * np.where(z > 0.4, 1.0, 0.25), 0.45 + 0.5 * np.clip(y, 0, 1), -0.2 * o], -1)
    else:
        v = unit(d - np.array([0.08, 0.5, 0.86])) + np.array([0.15, 0, 0])
    k = (np.clip((0.5 - z) / 0.45, 0, 1) * s["droop"])[..., None]
    v = unit(v) * (1 - k) + np.array([0, 0.16, -1.0]) * k
    v = unit(v - d * (v * d).sum(-1, keepdims=True))
    if s["wave"]:
        v = unit(v + np.cross(d, v) * (s["wave"] * np.sin(z * 9 + x * 3))[..., None])
    return v


def volume(f, s, d, q):
    """Height of the hair over the skull. q: 0 at the hairline, 1 at the crown."""
    top = step(0.25, 0.7, d[..., 2])
    back = step(0.1, 0.7, d[..., 1]) * (1 - top)
    h = s["volume"] * top + s["nape"] * back + s["side"] * (1 - top) * (1 - back)
    h = h + s["rise"] * np.exp(-(((d[..., 1] + 0.62) / 0.28) ** 2)) * step(0.35, 0.6, d[..., 2])
    if s["flow"] == "part":
        h = h * (1 - 0.65 * np.exp(-(((d[..., 0] * 0.6 - s["part"]) / 0.035) ** 2)) * step(0.45, 0.65, d[..., 2]))
    return 0.004 + h * np.clip(q / s["fade"], 0, 1) ** 0.6


def cap_dirs(f, a, q):
    """Directions from C: up from the hairline to the crown."""
    r = np.radians(a)
    low = unit(np.stack([0.56 * f["width"] * np.sin(r), -0.575 * np.cos(r), hairline(f, a) - C[2]], -1))
    crown = unit(np.array([0, 0.12, 1.0]))
    w = np.arccos(np.clip((low * crown).sum(-1), -1, 1))[..., None]
    return (np.sin((1 - q[..., None]) * w) * low + np.sin(q[..., None] * w) * crown) / np.sin(w)


def flow_paint(f, s):
    """Noise smeared along the comb: every strand of the surface texture runs the way the hair lies."""
    n, m = SIZE, int(SIZE * (CAP[1] - CAP[0]))
    a, q = np.meshgrid((np.arange(m) + 0.5) / m * 360 - 180, (np.arange(n) + 0.5) / n * 0.985)
    d = cap_dirs(f, a, q)
    p = d * skull(f, d)[..., None]
    du = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / 2
    dv = np.gradient(p, axis=0)
    v = comb(s, d)
    if s["curl"]:
        swirl = blur(np.random.default_rng(s["seed"]).standard_normal((n, m)), 34)
        v = v + np.cross(d, v) * (1.6 * s["curl"] * swirl / swirl.std())[..., None]
    uu, vv, uv = (du * du).sum(-1), (dv * dv).sum(-1), (du * dv).sum(-1)
    vu, vw = (v * du).sum(-1), (v * dv).sum(-1)
    det = np.maximum(uu * vv - uv * uv, 1e-14)
    su, sv = (vu * vv - vw * uv) / det, (vw * uu - vu * uv) / det  # texels for each stud along the comb
    rng = np.random.default_rng(s["seed"])
    out = []
    for grain, reach, steps in ((1, 0.16, 36), (6, 0.20, 24)):
        noise = blur(rng.standard_normal((n, m)), grain)
        total = np.zeros((n, m))
        for way in (1, -1):
            x, y = np.meshgrid(np.arange(m, dtype=float), np.arange(n, dtype=float))
            for _ in range(steps):
                i, j = np.clip(y, 0, n - 1).astype(int), x.astype(int) % m
                total += noise[i, j]
                x += way * su[i, j] * reach / steps
                y += way * sv[i, j] * reach / steps
        out.append(np.clip(0.5 + 0.28 * (total - total.mean()) / total.std(), 0, 1))
    return d, q, out[0], out[1]


def tones(s):
    base = rgb(s["colour"])
    return base, rgb(s["light"]) if s["light"] else np.clip(base * 1.45 + 0.05, 0, 1)


def strand_tile(s, n, m, rng):
    """Strands for the locks: root at the bottom, tip at the top."""
    base, light = tones(s)
    line = [blur(rng.standard_normal((1, m)), g)[0] for g in (6, 1)]
    k = np.clip(0.5 + 0.26 * line[0] / line[0].std() + 0.20 * line[1] / line[1].std(), 0, 1)[None, :]
    v = ((np.arange(n) + 0.5) / n)[:, None]
    band = np.exp(-(((v - 0.40 + 0.07 * (k - 0.5)) / 0.16) ** 2)) * (0.3 + 0.7 * k)
    return colour_of(s, k + 0 * v, band) * (0.84 + 0.16 * np.clip(v / 0.2, 0, 1))[..., None]


def colour_of(s, k, band):
    base, light = tones(s)
    k, band = k[..., None], band[..., None]
    px = base * (0.60 + 0.50 * k)
    return np.clip(px + (light - px) * np.clip(0.18 * k + 0.55 * band, 0, 1), 0, 1)


def texture(f, s):
    rng = np.random.default_rng(s["seed"] + 1)
    d, q, fine, broad = flow_paint(f, s)
    k = np.clip(0.55 * fine + 0.45 * broad, 0, 1)
    shine = np.exp(-(((d[..., 2] - 0.70 + 0.12 * (broad - 0.5)) / 0.11) ** 2)) * (0.25 + 0.75 * fine)
    if s["crop"]:  # clipped hair: short dots, no strands and no band of light
        dots = np.clip(0.5 + 0.3 * speckle(k.shape, 1, s["seed"]), 0, 1)
        k, shine = k + (dots - k) * s["crop"], shine * (1 - s["crop"])
    px = colour_of(s, k, 0.8 * shine)
    px *= (0.62 + 0.38 * step(0.0, 0.10, q))[..., None]
    if s["flow"] == "part":
        px *= (1 - 0.5 * np.exp(-(((d[..., 0] * 0.6 - s["part"]) / 0.014) ** 2)) * step(0.45, 0.6, d[..., 2]))[..., None]
    if s["grey"]:
        at = np.exp(-(((d[..., 2] - 0.18) / 0.16) ** 2)) * step(0.72, 0.9, np.abs(d[..., 0])) * step(0.3, 0.6, fine * 0.6 + broad * 0.4)
        px += (rgb(s["grey"]) * (0.55 + 0.3 * k[..., None]) - px) * 0.85 * at[..., None]
    im = np.ones((SIZE, SIZE, 3))
    a = int(CAP[0] * SIZE)
    im[:, a : a + px.shape[1]] = px
    im[:, :a], im[:, a + px.shape[1] : a + px.shape[1] + 8] = px[:, -a:], px[:, :8]
    b = a + px.shape[1] + 8
    im[:, b:] = strand_tile(s, SIZE, SIZE - b, rng)
    return np.clip(im, 0, 1), broad
