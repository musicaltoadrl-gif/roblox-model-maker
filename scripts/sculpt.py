"""Shape of a hero head. One field, surface(), gives the mesh its points and the painter its fine shading, so both always line up.
1 unit = 1 stud. The face looks to -Y, the hero's left is +X. The head stands from z 4.0 (shoulders) to 5.2 (crown)."""
import numpy as np
from brush import spline

# Every number a face can change. See references/face-spec.md for what each one does to the look.
SPEC = dict(
    skin="#E2AE8C", age=0.25, seed=1,
    jaw=1.0, square=0.5, chin=1.0, chin_w=1.0, cheek=1.0, hollow=0.4, width=0.97, neck=1.0,
    brow_ridge=0.6, nose_l=1.0, nose_w=1.0, nose_out=1.0, nose_bridge=1.0,
    eye_x=0.232, eye_z=4.615, eye_w=0.126, eye_up=0.053, eye_low=0.034, eye_tilt=0.012, hood=0.35, gaze=0.0,
    iris="#5B8FB8", iris2=None, iris_r=0.059, glow_eyes=None,
    brow="#5A3D26", brow_t=0.044, brow_tilt=0.018, brow_arch=0.012, brow_gap=0.090, brow_len=0.285, brow_up=0.128, brow_raise=0.0,
    lips="#B4705E", lip_w=0.172, lip_up=0.031, lip_low=0.044, smile=0.0, mouth_z=4.265, paint_lips=0.0,
    blush=0.5, liner=0.0, shadow=None, lashes=0.4,
    beard=None, beard_c="#5A3D26", scalp=None, hairline=4.99, temple=0.0, peak=0.0, marks=(), ears=True, ear_point=0.0, muscle=0.0,
)


def curve(x, pts):
    """Smooth line through (x, y) points, without overshoot."""
    px, py = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    d = np.diff(py) / np.diff(px)
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0), [d[-1]]])
    x = np.clip(x, px[0], px[-1])
    i = np.clip(np.searchsorted(px, x, "right") - 1, 0, len(px) - 2)
    h = px[i + 1] - px[i]
    t = (x - px[i]) / h
    return (2 * t**3 - 3 * t**2 + 1) * py[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (3 * t**2 - 2 * t**3) * py[i + 1] + (t**3 - t**2) * h * m[i + 1]


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lump(x, z, cx, cz, sx, sz, turn=0.0):
    c, s = np.cos(turn), np.sin(turn)
    u, v = (x - cx) * c + (z - cz) * s, (z - cz) * c - (x - cx) * s
    return np.exp(-((u / sx) ** 2) - (v / sz) ** 2)


def along(x, z, pts, size):
    """Soft ridge along a line of points."""
    d = np.full(np.shape(x), 9.0)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        vx, vz = bx - ax, bz - az
        t = np.clip(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * vx, z - az - t * vz))
    return np.exp(-((d / size) ** 2))


def lids(f, x):
    """Upper and lower lid height over eye position x, 0 at the nose corner and 1 at the outer corner."""
    q = np.clip((x - (f["eye_x"] - f["eye_w"])) / (2 * f["eye_w"]), 0, 1)
    mid = f["eye_z"] + (q - 0.5) * 2 * f["eye_tilt"]
    up = f["eye_up"] * np.clip(1 - np.abs(2 * q ** 0.86 - 1) ** 2.3, 0, 1) ** 0.82
    low = f["eye_low"] * np.clip(1 - np.abs(2 * q ** 1.2 - 1) ** 2.2, 0, 1) ** 0.9
    return mid + up, mid - low, mid


def round_(a):
    """Distance round the head from the middle line, in studs. Equals x on the face and keeps growing past the ears, where x stops."""
    return 0.57 * np.radians(a)


def relief(f, x, z, fine=True, r=None):
    """How far the face stands out from the plain skull, in studs. fine adds lids, lip edges and folds that only the paint can show."""
    r, x = np.abs(x if r is None else r), np.abs(x)
    ez, ex, m, age = f["eye_z"], f["eye_x"], f["mouth_z"], f["age"]
    nb = 4.395 - 0.07 * (f["nose_l"] - 1)  # base of the nose
    h = -0.060 * lump(x, z, ex + 0.01, ez + 0.015, 0.135, 0.075) - (0.022 + 0.016 * f["brow_ridge"]) * lump(x, z, 0.1, ez + 0.04, 0.055, 0.06)
    h += (0.022 + 0.034 * f["brow_ridge"]) * along(x, z, [(0.05, ez + 0.115), (0.2, ez + 0.135), (0.36, ez + 0.115)], 0.052)
    h += 0.052 * lump(x, z, ex, ez, 0.115, 0.062)  # eyeball under the lids
    tall = curve(z, [(nb - 0.05, 0), (nb - 0.02, 0.016), (nb + 0.008, 0.085), (nb + 0.04, 0.138), (nb + 0.075, 0.143), (nb + 0.15, 0.108 * f["nose_bridge"]),
                     (ez + 0.01, 0.058 * f["nose_bridge"]), (ez + 0.07, 0.034 * f["nose_bridge"]), (ez + 0.16, 0.012), (ez + 0.26, 0)]) * f["nose_out"]
    wide = curve(z, [(nb - 0.05, 0.07), (nb + 0.05, 0.072), (nb + 0.14, 0.060), (ez, 0.054), (ez + 0.1, 0.07), (ez + 0.26, 0.1)]) * (0.5 + 0.5 * f["nose_w"])
    h += tall * np.exp(-((x / wide) ** 2.0))
    h += 0.050 * f["nose_out"] * lump(x, z, 0.085 * f["nose_w"], nb + 0.028, 0.040, 0.038)
    h += 0.040 * f["cheek"] * lump(x, z, 0.36, ez - 0.135, 0.15, 0.075, -0.35) - 0.045 * f["hollow"] * lump(x, z, 0.37, m + 0.045, 0.12, 0.1, -0.5)
    h += 0.045 * lump(x, z, 0, m + 0.012, 0.21, 0.095)  # teeth behind the lips
    line = m + f["smile"] * (x / 0.16) ** 2
    lip = np.clip(1 - (x / f["lip_w"]) ** 2, 0, 1) ** 0.7
    h += 0.030 * lip * np.exp(-(((z - line - 0.018) / 0.024) ** 2)) + 0.036 * lip * np.exp(-(((z - line + 0.026) / 0.027) ** 2))
    h -= 0.012 * lump(x, z, f["lip_w"] + 0.012, m + f["smile"], 0.035, 0.035)
    h -= 0.030 * lump(x, z, 0, m - 0.083, 0.11, 0.026)
    h += 0.062 * f["chin"] * lump(x, z, 0, 4.095, 0.125 * f["chin_w"], 0.062)
    h -= (0.002 + 0.024 * age) * along(x, z, spline([(0.118, nb + 0.04), (0.175, nb - 0.02), (0.225, m + 0.055), (0.245, m - 0.005)], 5), 0.024) * (1 - 0.8 * step(m + 0.08, m, z))
    if f["muscle"]:
        h += f["muscle"] * (0.022 * along(x, z, [(0, ez + 0.135), (0.2, ez + 0.135), (0.42, ez + 0.1)], 0.075) + 0.03 * lump(x, z, 0.42, 4.2, 0.1, 0.1))
    if f["beard"] in ("full", "short"):
        h += (0.045 if f["beard"] == "full" else 0.018) * beard_mask(f, r, z)
    if not fine:
        return h
    up, low, mid = lids(f, x)
    span = step(ex - f["eye_w"] - 0.004, ex - f["eye_w"] + 0.012, x) * (1 - step(ex + f["eye_w"] - 0.012, ex + f["eye_w"] + 0.004, x))
    hole = span * step(-0.004, 0.004, up - z) * step(-0.004, 0.004, z - low)
    h -= 0.012 * hole
    crease = up + 0.014 + 0.016 * (1 - f["hood"]) + 0.01 * (x - ex)
    reach = np.exp(-(((x - ex) / (f["eye_w"] * 1.15)) ** 6))
    h -= 0.009 * reach * np.exp(-(((z - crease) / 0.007) ** 2))
    h += 0.008 * reach * f["hood"] * np.exp(-(((z - crease - 0.02) / 0.018) ** 2))
    h -= (0.0015 + 0.010 * age) * reach * np.exp(-(((z - (low - 0.030 + 0.10 * (x - ex))) / 0.011) ** 2))  # under the eye
    h -= 0.018 * lip ** 0.5 * np.exp(-(((z - line) / 0.0055) ** 2))
    h -= 0.010 * np.exp(-((x / 0.017) ** 2)) * step(m + 0.03, m + 0.05, z) * (1 - step(nb - 0.03, nb - 0.012, z))  # philtrum
    h -= 0.030 * lump(x, z, 0.043 * f["nose_w"], nb + 0.002, 0.024, 0.009, 0.35)  # nostril
    h -= 0.007 * along(x, z, spline([(0.088 * f["nose_w"], nb + 0.078), (0.113 * f["nose_w"], nb + 0.064), (0.126 * f["nose_w"], nb + 0.038), (0.122 * f["nose_w"], nb + 0.012)], 5), 0.012)
    if age > 0.2:
        for up_ in (0.19, 0.245, 0.3):
            h -= 0.0055 * (age - 0.2) * 1.25 * np.exp(-(((z - ez - up_ - 0.012 * np.cos(9 * x)) / 0.006) ** 2)) * (1 - step(0.2, 0.32, x))
        h -= 0.008 * age * along(x, z, [(0.034, ez + 0.07), (0.04, ez + 0.14)], 0.006)
        for d in (-0.02, 0.004, 0.028):
            h -= 0.007 * age * along(x, z, [(ex + f["eye_w"] + 0.02, ez + d * 0.6), (ex + f["eye_w"] + 0.075, ez + d * 1.9)], 0.0045)
    return h


def beard_mask(f, r, z):
    """1 where a beard grows. r: round_() of the angle."""
    r, m = np.abs(r), f["mouth_z"]
    top = curve(r, [(0, m + 0.085), (0.1, m + 0.088), (0.17, m + 0.062), (0.215, m - 0.005), (0.3, m - 0.005), (0.44, m + 0.06), (0.58, m + 0.155), (0.67, m + 0.27), (0.715, m + 0.42), (0.78, m + 0.47)])
    b = step(-0.012, 0.022, top - z)
    back = curve(z, [(4.0, 0.98), (4.25, 0.92), (4.4, 0.835), (4.7, 0.80)])  # the ear, then the corner of the jaw
    b = b * (1 - step(-0.02, 0.015, r - back))
    line = m + f["smile"] * (r / 0.16) ** 2
    b *= step(0.85, 1.12, np.hypot(r / (f["lip_w"] + 0.012), (z - line + 0.008) / 0.052))  # lips stay bare
    b *= 1 - 0.75 * lump(r, z, 0.088, m - 0.072, 0.03, 0.02)
    if f["beard"] == "goatee":
        wide = curve(z, [(4.0, 0.07), (4.06, 0.115), (4.13, 0.145), (m - 0.04, 0.165), (m, 0.195), (m + 0.06, 0.18)])  # narrow at the chin, round the corners of the mouth
        b *= 1 - step(-0.015, 0.02, r - wide)
    if f["beard"] == "moustache":
        b *= step(m - 0.005, m + 0.02, z) * (1 - step(0.19, 0.23, r))
    return b


def hairline(f, a):
    """Height where hair starts over the angle: forehead, temple, round the ear, nape."""
    h = f["hairline"]
    return curve(np.abs(a), [(0, h - 0.02 * f["peak"]), (22, h), (40, h + 0.03 * f["temple"]), (56, h - 0.07 + 0.05 * f["temple"]), (68, 4.80), (74, 4.66), (84, 4.52), (93, 4.50), (102, 4.62), (112, 4.50), (135, 4.30), (180, 4.24)])


def jawline(f, a):
    """Height of the jaw edge over the angle from the front, in degrees."""
    q = np.clip(np.abs(a) / 82, 0, 1)
    return 4.035 + 0.19 * q ** (1.5 + 2.2 * f["square"]) + 0.07 * step(82, 110, np.abs(a))


def surface(f, a, t, fine=False):
    """Points on the head. a: degrees from the front, positive to the hero's left. t: 0 at the jaw edge, 1 at the crown, below 0 down the neck."""
    a, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(t, float))
    j = jawline(f, a)
    z = np.where(t >= 0, j + (5.2 - j) * np.clip(t, 0, 1), j + (j - 3.93) * np.clip(t, -1, 0))
    zz = np.maximum(z, j)
    w = curve(zz, [(4.0, 0.37 * f["jaw"]), (4.2, 0.435 * f["jaw"]), (4.36, 0.486 * (0.5 + 0.5 * f["jaw"])), (4.5, 0.528), (4.65, 0.552), (4.82, 0.565), (4.97, 0.55), (5.08, 0.48), (5.16, 0.34), (5.2, 0.06)]) * f["width"]
    front = curve(zz, [(4.0, 0.50), (4.15, 0.535), (4.4, 0.55), (4.62, 0.565), (4.8, 0.580), (4.92, 0.565), (5.02, 0.51), (5.1, 0.42), (5.17, 0.27), (5.2, 0.05)])
    back = curve(zz, [(4.0, 0.42), (4.25, 0.46), (4.45, 0.56), (4.7, 0.62), (4.88, 0.61), (5.02, 0.53), (5.12, 0.4), (5.18, 0.22), (5.2, 0.05)])
    r = np.radians(a)
    sn, cs = np.abs(np.sin(r)), np.cos(r)
    d = np.where(cs > 0, front, back)
    n = np.where(cs > 0, 2.25, 2.0)
    rad = ((sn / w) ** n + (np.abs(cs) / d) ** n) ** (-1 / n)
    x, y = rad * np.sin(r), -rad * cs
    on = step(0.05, 0.4, cs)
    if fine is not None:
        y = y - on * relief(f, x, z, fine, round_(a)) * (1 - step(5.0, 5.15, z))
    under = np.clip(-t * 2.2, 0, 1)  # the neck starts well inside the jaw
    nw, nd = 0.37 * f["neck"], np.where(cs > 0, 0.27, 0.40) * f["neck"]
    nr = ((sn / nw) ** 2 + (np.abs(cs) / nd) ** 2) ** -0.5
    k = under ** 0.6
    return np.stack([x * (1 - k) + nr * np.sin(r) * k, y * (1 - k) - nr * cs * k, z], -1)
