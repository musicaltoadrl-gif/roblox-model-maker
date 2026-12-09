"""Flat pattern work for garment.py: lines, outlines and distances in (u, z)."""
import bmesh
import numpy as np


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(points, k=6, closed=False):
    """Smooth line through the points."""
    p = np.array(points, float)
    n = len(p)
    at = (lambda i: p[i % n]) if closed else (lambda i: p[min(max(i, 0), n - 1)])
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        for t in np.arange(k) / k:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out if closed else out + [p[-1]])


def ribbon(points, w, k=0):
    """Outline of a strap of width w along the points."""
    p = curve(points, k) if k else np.array(points, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], 1) * (np.broadcast_to(np.asarray(w, float), len(p)) / 2)[:, None]
    return np.concatenate([p + n, (p - n)[::-1]])


def to_line(q, line, closed=False):
    """For points q: distance to the line, side (above 0 on its left), and place along it from 0 to 1."""
    a = np.asarray(line, float)
    b = np.roll(a, -1, 0) if closed else a[1:]
    a = a if closed else a[:-1]
    e = b - a
    size = np.maximum((e * e).sum(1), 1e-12)
    w = q[:, None] - a[None]
    t = np.clip((w * e).sum(2) / size, 0, 1)
    d = np.linalg.norm(w - t[..., None] * e, axis=2)
    i = d.argmin(1)
    r = np.arange(len(q))
    side = np.sign(e[i, 0] * w[r, i, 1] - e[i, 1] * w[r, i, 0])
    run = np.concatenate([[0], np.cumsum(np.sqrt(size))])
    return d[r, i], side, (run[i] + t[r, i] * np.sqrt(size[i])) / run[-1]


def depth(q, outline):
    """Distance inside the outline; below 0 outside."""
    a = np.asarray(outline, float)
    b = np.roll(a, -1, 0)
    up = (a[None, :, 1] > q[:, None, 1]) != (b[None, :, 1] > q[:, None, 1])
    with np.errstate(divide="ignore", invalid="ignore"):
        x = a[None, :, 0] + (q[:, None, 1] - a[None, :, 1]) * (b - a)[None, :, 0] / (b - a)[None, :, 1]
    inside = (up & (q[:, None, 0] < x)).sum(1) % 2 == 1
    return to_line(q, a, True)[0] * np.where(inside, 1, -1)


def offset(line, d, closed):
    """The line moved by d to its left."""
    p = np.asarray(line, float)
    e = (np.roll(p, -1, 0) - p) if closed else np.diff(p, axis=0)
    e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    before, after = (np.roll(n, 1, 0), n) if closed else (np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]]))
    m = before + after
    return p + m * (d / np.maximum((m * m).sum(1) / 2, 0.35))[:, None]


def lean(bm, angle=10, tone=0.15):
    """Take out points that neither bend the cloth nor carry a shadow or a colour edge."""
    layer = bm.loops.layers.float_color["Shade"]
    bm.normal_update()
    flat = []
    for e in bm.edges:
        k = [loop[layer][0] for f in e.link_faces for loop in f.loops]
        if len(e.link_faces) == 2 and max(k) - min(k) < tone:
            flat.append(e)
    verts = [v for v in bm.verts if not v.is_boundary]
    bmesh.ops.dissolve_limit(bm, angle_limit=np.radians(angle), use_dissolve_boundaries=False, verts=verts, edges=flat, delimit={"MATERIAL"})
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
