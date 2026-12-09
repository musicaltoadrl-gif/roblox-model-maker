"""Hair: one combed surface with painted strands that follow the comb, and flat tapered locks on top that break the outline.
from hair import hair; ob = hair("Hair", face_values, colour="#6B4A2C", flow="part", ...)   # any value of STYLE"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brush import blur  # noqa: E402
from face import material  # noqa: E402
from hairfield import CAP, SIZE, C, by_ear, cap_dirs, comb, head_tree, reach, texture, unit, volume  # noqa: E402
from sculpt import SPEC, step  # noqa: E402

# See references/hair-style.md for what each value does.
STYLE = dict(
    colour="#5A3D26", light=None, grey=None, seed=3,
    flow="down", part=0.16, droop=0.6, wave=0.0, curl=0.0, wild=0.12,
    volume=0.07, side=0.035, nape=0.045, rise=0.0, ridge=0.02, fade=0.13, crop=0.0,
    locks=46, length=0.34, side_length=None, width=0.15, thick=0.022, tip=0.06, flick=0.0, steps=7, start=0.0, fringe=0.0, low=0.45,
    long=0.0, hang=0, hang_length=0.8, hang_width=0.2, front_hang=0.0,
    extra=(),
)


def cap(f, s, broad, tree):
    """The combed surface: points, faces and places in the texture."""
    cols = np.linspace(-180, 180, 61)
    rows = np.array([0, 0.035, 0.09, 0.16, 0.25, 0.35, 0.46, 0.57, 0.68, 0.79, 0.90])
    a, q = np.meshgrid(cols, rows)
    d = cap_dirs(f, a, q)
    h = volume(f, s, d, q)
    i = np.clip((q / 0.985 * SIZE).astype(int), 0, SIZE - 1)
    j = ((a + 180) / 360 * broad.shape[1]).astype(int) % broad.shape[1]
    h = h + s["ridge"] * (blur(broad, 5)[i, j] - 0.5) * 2 * np.clip(q / 0.12, 0, 1) * (1 - step(0.8, 0.95, q))
    base = reach(tree, d)
    h = np.maximum(h, 0.006)
    h = h - (h + 0.02) * by_ear(f, C + d * base[..., None])
    h[0] = -0.02  # the edge goes into the skin
    p = C + d * (base + h)[..., None]
    n = len(cols) - 1
    top = C + unit(np.array([0, 0.12, 1.0])) * (reach(tree, unit(np.array([0, 0.12, 1.0]))) + s["volume"])
    verts = [tuple(v) for r in p[:, :-1] for v in r] + [tuple(top)]
    u = lambda c: CAP[0] + (CAP[1] - CAP[0]) * (c + 180) / 360  # noqa: E731
    faces, uv = [], []
    for r in range(len(rows) - 1):
        for c in range(n):
            e = (c + 1) % n
            faces.append((r * n + c, r * n + e, (r + 1) * n + e, (r + 1) * n + c))
            uv.append([(u(cols[c]), rows[r]), (u(cols[c + 1]), rows[r]), (u(cols[c + 1]), rows[r + 1]), (u(cols[c]), rows[r + 1])])
    for c in range(n):
        faces.append(((len(rows) - 1) * n + c, (len(rows) - 1) * n + (c + 1) % n, len(verts) - 1))
        uv.append([(u(cols[c]), rows[-1]), (u(cols[c + 1]), rows[-1]), (u((cols[c] + cols[c + 1]) / 2), 0.985)])
    return verts, faces, uv


def grow(f, s, d, size, rng, tree, hang=False):
    """Middle line of one lock, from inside the hair at d along the comb."""
    n = s["steps"] + (3 if hang else 0)
    turn, phase = rng.normal(0, s["wild"]), rng.uniform(0, 6.28)
    az = np.degrees(np.arctan2(abs(d[0]), -d[1]))
    way = -1 if az < 80 and s["front_hang"] else 1 if az > 100 else 0  # in front of, behind or resting on the shoulder
    if s["long"] >= 4.05:
        way = 0
    if hang and not way:
        size = min(size, C[2] + 0.55 * d[2] - max(s["long"] - 0.03, 4.03))
    p = C + d * (reach(tree, d) + 0.2 * volume(f, s, d, np.array(1.0)))
    pts = [p]
    for i in range(1, n + 1):
        t = i / n
        d = unit(p - C)
        v = comb(s, d)
        v = unit(v + np.cross(d, v) * (turn + s["curl"] * np.sin(phase + 5 * t)))
        fall = np.clip((4.72 - p[2]) / 0.25, 0, 1) if hang or size > 0.5 else 0
        bend = 0.22 * s["wave"] * np.sin(p[2] * 8 + phase * 0.25)
        v = unit(v * (1 - fall) + np.array([0.06 * d[0] - bend * d[1], bend * d[0], -1.0]) * fall)
        p = p + v * size / n
        d = unit(p - C)
        if p[2] > 4.5 or not hang:
            over = volume(f, s, d, np.array(1.0)) + 0.5 * s["thick"] + s["flick"] * t**2 + s["curl"] * 0.02 * np.cos(phase + 5 * t)
            p = C + d * (reach(tree, d) + over)
        elif way:  # ease towards the front or back of the shoulders
            near = step(4.55, 3.95, np.array(p[2]))
            p[1] += way * max(0.0, 0.64 - way * p[1]) * near * 0.55
        pts.append(p.copy())
    pts = np.array(pts)
    for _ in range(3):
        pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
    return pts


def curtain(f, s, tree, rng):
    """Long hair as one thick sheet from over the ears round the back: s["long"] is the height where it ends."""
    n, m, edge = 34, 12, 84 - 20 * s["front_hang"]
    az = np.linspace(edge, 360 - edge, n)
    r = np.radians(az)
    side = step(-0.72, -0.42, np.cos(r))  # over the shoulders the hair stops on top of them
    end = s["long"] + (max(s["long"], 4.08) - s["long"]) * side + 0.05 * np.where(np.arange(n) % 3 == 0, 1, -0.3) + rng.uniform(-0.03, 0.03, n)
    ridge = blur(rng.standard_normal((1, n)), 1)[0]
    ridge = 0.022 * ridge / ridge.std()
    lag = rng.uniform(0, 0.22, n)  # strands leave the surface at different heights, so no seam shows
    out = np.zeros((m, n, 3))
    for j in range(m):
        q = j / (m - 1)
        z = 4.90 + (end - 4.90) * q
        turn = r + 0.09 * s["wave"] * np.sin(z * 9 + 0.8 * np.sin(2 * r))
        zz = np.maximum(z, 4.5)
        flat = np.stack([np.sin(turn) * 0.56, -np.cos(turn) * 0.6, zz - C[2]], -1)
        d = unit(flat)
        h = volume(f, s, d, np.ones(n)) + ridge * min(1, 3 * q) + 0.05 * s["wave"] * np.sin(z * 10 + 3 * r) * q
        p = C + d * (reach(tree, d) + h + 0.045 * np.clip((q - lag) / 0.2, 0, 1) - 0.03)[:, None]
        p[:, 2] = np.where(z < 4.5, z, p[:, 2])
        behind = step(4.55, 4.02, z) * step(0.0, -0.5, np.cos(r))
        p[:, 1] += np.maximum(0, 0.60 - p[:, 1]) * behind
        out[j] = p
    middle = np.array([0, 0.03, 0])
    inward = unit((middle - out) * [1, 1, 0])
    inner = out + inward * (0.07 * (1 - (np.arange(m) / (m - 1)) ** 2))[:, None, None]
    verts = [tuple(p) for p in np.concatenate([out, inner]).reshape(-1, 3)]
    u0, span = CAP[1] + 0.03, 1 - CAP[1] - 0.04
    u = u0 + span * np.abs(((np.arange(n) * 0.3) % 2) - 1)
    v = 0.2 + 0.78 * np.arange(m) / (m - 1)
    faces, uv = [], []
    for j in range(m - 1):
        for i in range(n - 1):
            a, b = j * n + i, (j + 1) * n + i
            spot = [(u[i], v[j]), (u[i + 1], v[j]), (u[i + 1], v[j + 1]), (u[i], v[j + 1])]
            faces += [(b, b + 1, a + 1, a), (m * n + a, m * n + a + 1, m * n + b + 1, m * n + b)]
            uv += [[spot[3], spot[2], spot[1], spot[0]], spot]
        for i, flip in ((0, False), (n - 1, True)):
            a, b = j * n + i, (j + 1) * n + i
            q = (a, m * n + a, m * n + b, b)
            faces.append(q[::-1] if flip else q)
            uv.append([(u[i], v[j + (k in (b, m * n + b))]) for k in faces[-1]])
    return verts, faces, uv


def ribbon(s, pts, w, start, closed):
    """Flat lock: two thin edges and a low ridge. closed: also a back, for locks that hang free."""
    n = len(pts)
    q = np.linspace(0, 1, n)
    shape = np.interp(q, [0, 0.15, 0.45, 0.75, 1], [0.55, 0.95, 1, 0.7, s["tip"]])
    T = unit(np.gradient(pts, axis=0))
    out = (pts - C) * np.where(pts[:, 2:] < 4.5, [1, 1, 0.0], [1, 1, 1.0])
    out = unit(out - T * (out * T).sum(-1, keepdims=True))
    side = np.cross(T, out)
    half, h = (w * shape / 2)[:, None], (s["thick"] * (0.3 + 0.7 * shape))[:, None]
    rows = np.stack([pts - side * half - out * h * 0.6, pts - side * half * 0.35 + out * h * 0.8, pts + side * half * 0.35 + out * h, pts + side * half - out * h * 0.6], 1)
    verts = [tuple(p) for p in rows.reshape(-1, 3)]
    u0, span = CAP[1] + 0.03, 1 - CAP[1] - 0.04
    u = [u0 + span * (start + 0.3 * k) / 1.3 for k in (0, 0.33, 0.67, 1)]
    faces, uv = [], []
    for i in range(n - 1):
        for j in range(4 if closed else 3):
            k = (j + 1) % 4
            faces.append((4 * i + j, 4 * i + k, 4 * i + 4 + k, 4 * i + 4 + j)[::-1])
            a, b = q[i] * 0.97 + 0.015, q[i + 1] * 0.97 + 0.015
            uv.append([(u[j], a), (u[k], a), (u[k], b), (u[j], b)][::-1])
    if closed:
        faces.append((4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1)[::-1])
        uv.append([(u[0], 0.98)] * 4)
    return verts, faces, uv


def seeds(f, s, rng):
    """Where the locks start: even rows over the head, from the nape up, so upper locks lie on lower ones."""
    out = []
    for i in range(s["locks"]):
        q = s["start"] + (0.80 - s["start"]) * ((i * 0.618034) % 1) ** 1.15
        a = -180 + 360 * (i + 0.5) / s["locks"] + rng.uniform(-3, 3)
        if abs(a) < 35 and q < 0.15 and s["flow"] in ("back", "up"):
            q = 0.03
        out.append((unit(cap_dirs(f, np.array(a), np.array(q))), False))
    for i in range(s["hang"]):
        edge = 62 + 12 * (1 - s["front_hang"])
        a = edge + (360 - 2 * edge) * (i + 0.5) / s["hang"]
        out.append((unit(cap_dirs(f, np.array((a + 180) % 360 - 180), np.array(0.10 + 0.22 * (i % 3) / 2))), True))
    return sorted(out, key=lambda r: (not r[1], r[0][2]))


def hair(name, face, save=None, **style):
    """Hair object for the head made with the same face values."""
    wrong = set(style) - set(STYLE)
    assert not wrong, f"unknown hair values: {sorted(wrong)}"
    f, s = SPEC | face, STYLE | style
    rng = np.random.default_rng(s["seed"])
    px, broad = texture(f, s)
    tree = head_tree(f)
    verts, faces, uv = cap(f, s, broad, tree)
    if s["long"]:
        v, q, places = curtain(f, s, tree, rng)
        faces += [tuple(len(verts) + i for i in face_) for face_ in q]
        verts += v
        uv += places
    tint = [1.0] * len(faces)
    paths = []
    for d, hang in seeds(f, s, rng):
        size = s["hang_length"] if hang else s["length"] if d[2] > s["low"] or s["side_length"] is None else s["side_length"]
        if not hang and d[2] > 0.4 and d[1] < -0.45:
            size += s["fringe"]
        if size > 0.02:
            paths.append((grow(f, s, d, size * rng.uniform(0.85, 1.12), rng, tree, hang), (s["hang_width"] if hang else s["width"]) * rng.uniform(0.8, 1.2), hang))
    if not s["long"]:  # short hair goes round the ear, not over it
        paths = [p for p in paths if not (f["ears"] and by_ear(f, p[0]).max() > 0.3)]
    paths += [(np.array(e["path"], float), e.get("w", s["width"]), True) for e in s["extra"]]
    for pts, w, closed in paths:
        v, q, places = ribbon(s, pts, w, rng.uniform(0, 1), closed)
        faces += [tuple(len(verts) + i for i in face_) for face_ in q]
        verts += v
        uv += places
        tint += [rng.uniform(0.86, 1.0)] * len(q)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer, col = me.uv_layers.new(name="UVMap"), me.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER")
    i = 0
    for places, c in zip(uv, tint):
        for p in places:
            layer.data[i].uv = p
            col.data[i].color = (c, c, c, 1)
            i += 1
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    im = bpy.data.images.new(name, SIZE, SIZE)
    im.pixels.foreach_set(np.concatenate([px, np.ones((SIZE, SIZE, 1))], -1).astype(np.float32).ravel())
    if save:
        im.filepath_raw, im.file_format = str(save), "PNG"
        im.save()
    im.pack()
    me.materials.append(material(name, im))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob
