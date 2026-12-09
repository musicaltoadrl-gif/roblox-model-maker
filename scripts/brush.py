"""Brushes for the face texture. Every shape is drawn in studs (x across the face, z up), never in pixels, so paint lands on the sculpt."""
import numpy as np


def rgb(c):
    return np.array([int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)]) if isinstance(c, str) else np.asarray(c, float)


def mixed(a, b, k):
    return rgb(a) * (1 - k) + rgb(b) * k


def spline(pts, k=8, closed=False):
    """Catmull-Rom line through points; extra columns, such as widths, go along."""
    p = np.array(pts, float)
    p = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.arange(k) / k:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out if closed else out + [p[-2]])


def blur(im, px):
    """Soft blur, px wide. Wraps round the sides, as the head does."""
    r = max(int(px), 1)
    for _ in range(3):
        for axis, mode in ((1, "wrap"), (0, "edge")):
            pad = [(0, 0)] * im.ndim
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(im, pad, mode=mode), axis, dtype=np.float64)
            n = im.shape[axis]
            im = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, np.arange(n), axis)) / (2 * r + 1)
    return im


def speckle(shape, px, seed):
    """Soft noise from -1 to 1 with spots about px wide."""
    n = blur(np.random.default_rng(seed).standard_normal(shape), px)
    return np.clip(n / (2.2 * n.std()), -1, 1)


class Canvas:
    def __init__(self, x, z, front, colour):
        """x, z: studs at every texel. front: first and last column that shape brushes may touch."""
        self.x, self.z, (self.a, self.b) = x, z, front
        self.col = np.empty((*x.shape, 3))
        self.col[:] = rgb(colour)
        self.step = float(np.abs(np.diff(z[:, x.shape[1] // 2])).mean())

    def window(self, pts, pad):
        """Smallest box of texels that holds pts, found on a coarse copy of the grid."""
        x0, x1, z0, z1 = pts[:, 0].min() - pad - 0.02, pts[:, 0].max() + pad + 0.02, pts[:, 1].min() - pad - 0.025, pts[:, 1].max() + pad + 0.025
        x, z = self.x[::12, self.a : self.b : 8], self.z[::12, self.a : self.b : 8]
        r, c = np.nonzero((x > x0) & (x < x1) & (z > z0) & (z < z1))
        if not len(r):
            return None
        return slice(max(r.min() * 12 - 12, 0), r.max() * 12 + 13), slice(max(self.a + c.min() * 8 - 8, self.a), min(self.a + c.max() * 8 + 9, self.b))

    def lay(self, mask, colour, k=1.0, win=None, mode="mix"):
        """Put colour down where mask is 1. mode multiply darkens and keeps what is below."""
        at = win or (slice(None), slice(None))
        m = (np.clip(mask, 0, 1) * k)[..., None]
        old = self.col[at]
        self.col[at] = old * (1 - m) + m * (old * rgb(colour) if mode == "multiply" else rgb(colour))

    def fill(self, pts, colour, soft=0.003, k=1.0, clip=None, mode="mix"):
        """Filled outline with a soft edge. clip: a mask over the whole canvas."""
        pts = np.asarray(pts, float)[:, :2]
        win = self.window(pts, soft * 2 + 0.004)
        if not win:
            return
        m = self.inside(pts, win, soft)
        self.lay(m if clip is None else m * clip[win], colour, k, win, mode)

    def inside(self, pts, win, soft):
        x, z = self.x[win], self.z[win]
        d, odd = np.full(x.shape, 9.0), np.zeros(x.shape, bool)
        for (ax, az), (bx, bz) in zip(pts, np.roll(pts, -1, 0)):
            vx, vz = bx - ax, bz - az
            t = np.clip(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz + 1e-12), 0, 1)
            d = np.minimum(d, np.hypot(x - ax - t * vx, z - az - t * vz))
            if abs(vz) > 1e-9:
                odd ^= ((az > z) != (bz > z)) & (x < ax + vx * (z - az) / vz)
        d = np.where(odd, d, -d)
        return np.clip(0.5 + d / (2 * max(soft, self.step)), 0, 1)

    def stroke(self, pts, colour, soft=0.0015, k=1.0, clip=None, mode="mix", smooth=6):
        """Line through (x, z, half width) points."""
        p = spline(pts, smooth) if smooth > 1 and len(pts) > 2 else np.array(pts, float)
        win = self.window(p, p[:, 2].max() + soft * 2 + 0.003)
        if not win:
            return
        x, z = self.x[win], self.z[win]
        m = np.zeros(x.shape)
        s = max(soft, self.step)
        for (ax, az, aw), (bx, bz, bw) in zip(p, p[1:]):
            vx, vz = bx - ax, bz - az
            t = np.clip(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz + 1e-12), 0, 1)
            w = aw + (bw - aw) * t
            m = np.maximum(m, np.clip(0.5 + (w - np.hypot(x - ax - t * vx, z - az - t * vz)) / (2 * s), 0, 1) * np.clip(w / (0.5 * s), 0, 1))
        self.lay(m if clip is None else m * clip[win], colour, k, win, mode)
