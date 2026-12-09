"""Clothes the heroes share, cut with garment.py: body shapes, belts, zips, boots, gloves. Build scripts import everything from here.
Torso places: front middle u 0, hero's left side 1.5, back middle 3. Limbs: front 0, outside 1, back 2, inside 3; limbs are cut for the hero's left and mirrored."""
import json

import r6wear
from r6wear import *  # noqa: F403
from r6wear import ARM, LEG, SIDE, TORSO, Path, piece
from garment import Garment, Top, Under, np, ribbon, step
from headform import HeadForm  # noqa: F401


def bump(x, at, wide):
    return np.exp(-(((x - at) / wide) ** 2))


def values(here):
    """The hero's face values; their skin colour is also the colour of bare arms."""
    return json.loads((Path(here).resolve().parent / "face.json").read_text())["face"]


# ---------------------------------------------------------------- bodies
def torso(mat, chest=0.07, waist=0.0, back=0.05, base=0.03, **kw):
    """chest: how far it stands out. waist: how much the middle draws in."""
    def shape(u, z):
        front, rear = step(1.15, 0.5, np.abs(u)), step(1.15, 0.5, np.abs(u - 3))
        return base + chest * front * bump(z, 3.45, 0.4) + back * rear * bump(z, 3.5, 0.35) - waist * bump(z, 2.6, 0.3)

    return Garment(TORSO, mat, shape=shape, **kw)


def arm(mat, bare=0.0, sag=0.04, cuff=2.56, shoulder=0.05, **kw):
    """Sleeve that sags over the cuff. bare: size of the muscles of a bare arm."""
    def shape(u, z):
        out = step(0, 0.6, u) * step(2, 1.4, u)
        flesh = 0.05 * bump(u, 0, 0.5) * bump(z, 3.2, 0.22) + 0.04 * bump(u, 2, 0.5) * bump(z, 3.3, 0.25) + 0.05 * out * bump(z, 2.75, 0.2) - 0.02 * bump(z, 2.98, 0.07) - 0.02 * bump(z, 3.45, 0.06) * out
        return 0.03 + sag * bump(z, cuff, 0.07) + shoulder * bump(z, 3.65, 0.25) * out + bare * flesh

    return Garment(ARM[1], mat, shape=shape, **{"end": mat} | kw)


def leg(mat, top=0.88, toe=0.15, sag=0.05, calf=0.03, **kw):
    """top: height of the boot that the trousers bulge over."""
    def shape(u, z):
        return 0.03 + toe * step(0.46, 0.26, z) * step(0.75, 0.35, np.abs(u)) + sag * bump(z, top + 0.08, 0.07) + calf * bump(z, 0.75, 0.18) * bump(u, 2, 0.5)

    return Garment(LEG[1], mat, shape=shape, **kw)


def shoulder(mat, high=0.07):
    """Round top of the arm."""
    return Garment(Top(ARM[1], high), mat, -0.46, grid=0.15, caps=False)


def fist(mat, finger, n=4):
    """Fingers curled under the hand."""
    g = Garment(Under(ARM[1], 0.015, 0.08), mat, -0.42, grid=0.3, caps=False)
    for i in range(n):
        y, w = -0.41 + 0.82 * (i + 0.5) / n, 0.41 / n - 0.011
        g.panel([(-0.4, y - w), (0.12, y - w), (0.2, y), (0.12, y + w), (-0.4, y + w)], finger, 0.045, soft=0.04, dark=0.6, halo=False)
    return g


def dress(trunk, arms, legs, tops=None, **extra):
    """The five body parts. arms, legs, tops: one pattern for both sides, or {1: left, -1: right}. extra: more parts, such as Torso=[...]."""
    piece("Torso", [trunk.make()] + extra.get("Torso", []), "Torso")
    for s, side in SIDE.items():
        pick = lambda g: g[s] if isinstance(g, dict) else g  # noqa: E731, B023
        hand = getattr(pick(arms), "fist", None)
        piece(side + "Arm", [pick(arms).make(mirror=s < 0)] + ([fist(*hand).make(mirror=s < 0)] if hand else []) + ([pick(tops).make(mirror=s < 0)] if tops else []) + extra.get(side + "Arm", []), side + "Arm")
        piece(side + "Leg", [pick(legs).make(mirror=s < 0)] + extra.get(side + "Leg", []), side + "Leg")


# ---------------------------------------------------------------- pieces of clothing
def rect(u0, u1, z0, z1, c=0.0):
    """Outline of a box, with corners cut by c."""
    return [(u0 + c, z0), (u1 - c, z0), (u1, z0 + c), (u1, z1 - c), (u1 - c, z1), (u0 + c, z1), (u0, z1 - c), (u0, z0 + c)] if c else [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]


def mirror(half):
    """Whole outline from its right half, listed from the bottom middle up to the top middle."""
    return list(half) + [(-u, z) for u, z in half[::-1] if abs(u) > 1e-6]


def line(g, points, mat, w=0.03, h=0.05, both=False, k=0):
    """Piping or a metal edge."""
    g.panel(ribbon(points, w, k), mat, h, both, soft=min(0.012, w * 0.4), halo=False)


def trace(g, points, mat, r=0.014, up=0.004, side=1, sides=4, every=0.12):
    """Thin cord that lies on the garment, for nets and lit lines. side: -1 for the hero's right limb."""
    p = np.asarray(points, float)
    q = [p[0]] + [a + (b - a) * (i + 1) / n for a, b in zip(p, p[1:]) for n in [max(round(np.hypot(*(b - a)) / every), 1)] for i in range(n)]
    lift = g.height(np.array(q))[0]
    spots = [g.form.at(u, z, h + up) for (u, z), h in zip(q, lift)]
    return rope([r6wear.Vector((side * v.x, v.y, v.z)) for v in spots], (r, r), mat, sides, 1)


def zipper(g, points, cloth, metal, h=0.04, w=0.12):
    g.panel(ribbon(points, w), cloth, h, halo=False)
    g.panel(ribbon(points, 0.035), metal, h + 0.015, soft=0.012, halo=False)
    (u, z), (v, y) = points[0], points[1]
    g.panel(rect(u - 0.03, u + 0.03, z - 0.17, z - 0.04), metal, h + 0.035, halo=False)


def ribs(g, u0, u1, z0, z1, n, mat, h=0.05, gap=0.25, upright=False, both=False):
    """Row of n flat ribs."""
    for i in range(n):
        if upright:
            d = (u1 - u0) / n
            g.panel(rect(u0 + d * (i + gap / 2), u0 + d * (i + 1 - gap / 2), z0, z1), mat, h, both, halo=False)
        else:
            d = (z1 - z0) / n
            g.panel(rect(u0, u1, z0 + d * (i + gap / 2), z0 + d * (i + 1 - gap / 2)), mat, h, both, halo=False)


def belted(g, lo, hi, mat, h=0.09, buckle=None, inner=None, wide=0.36, pouches=(), pouch=None, flap=None, stitch=0.03):
    g.band(lo, hi, mat, h, stitch=stitch)
    for u in pouches:
        g.panel(rect(u - 0.15, u + 0.15, lo - 0.05, hi + 0.04), pouch or mat, h + 0.09, True, soft=0.035, halo=False)
        g.panel([(u - 0.17, hi - 0.09), (u, hi - 0.14), (u + 0.17, hi - 0.09), (u + 0.17, hi + 0.06), (u - 0.17, hi + 0.06)], flap or pouch or mat, h + 0.115, True, soft=0.03, halo=False)
    if buckle:
        g.panel(rect(-wide / 2, wide / 2, lo - 0.02, hi + 0.02, 0.03), buckle, h + 0.05, soft=0.03)
        if inner:
            g.panel(rect(-wide / 2 + 0.06, wide / 2 - 0.06, lo + 0.04, hi - 0.04), inner, h + 0.035, halo=False)


def boots(g, top, mat, sole, cuff=None, straps=(), strap=None, metal=None, laces=None, crease=True, welt=0.09):
    """Boot with a sole, a toe seam and creases. straps: heights. laces: colour."""
    g.band(-0.1, top, mat, 0.045, stitch=0.03)
    if crease and top > 0.5:
        g.fold([(-0.6, 0.45), (0, 0.4), (0.6, 0.45)], 0.035)
    g.seam([(-0.62, 0.1), (-0.5, 0.24), (0, 0.27), (0.5, 0.24), (0.62, 0.1)])
    if laces:
        g.panel(rect(-0.14, 0.14, 0.3, top - 0.03), mat, 0.06, halo=False)
        n = max(int((top - 0.36) / 0.1), 2)
        for i in range(n):
            z = 0.36 + (top - 0.42) * i / (n - 1)
            line(g, [(-0.12, z + 0.02 * (-1) ** i), (0.12, z - 0.02 * (-1) ** i)], laces, 0.03, 0.085)
    if cuff:
        g.band(top - 0.1, top + 0.01, cuff, 0.065)
    for z in straps:
        g.band(z - 0.05, z + 0.05, strap or mat, 0.068, soft=0.012, dark=0.2, halo=False)
        if metal:
            g.panel(rect(0.62, 0.82, z - 0.055, z + 0.055), metal, 0.1, halo=False)
    g.band(-0.1, welt, sole, 0.075)


def gloves(g, top, mat, cuff=None, tips=None, pad=None, h=0.035, cuff_low=0.15):
    """Glove with finger seams and a thumb. tips: colour of bare fingers. cuff: colour of its edge."""
    g.band(1.9, top, mat, h)
    if pad:
        g.panel(rect(0.62, 1.38, 2.12, 2.28, 0.04), pad, h + 0.03)
    g.panel([(-0.1, 1.99), (0.3, 1.99), (0.34, 2.17), (0.12, 2.27), (-0.08, 2.17)], mat, h + 0.045, round_=2, halo=False)
    g.fist = mat, tips or mat
    if tips:
        g.low = mat
        g.panel(rect(0.48, 1.52, 1.9, 2.085), tips, 0.02, dark=0.2, halo=False)
    for u in (0.75, 1.0, 1.25):
        g.seam([(u, 1.98), (u, 2.12)], w=0.02, d=0.03)
    if cuff:
        g.band(top - cuff_low, top + 0.02, cuff, h + 0.04, stitch=0.03)


def strap(g, z, mat, w=0.09, h=0.06, buckle=None, at=0.0, tilt=0.0):
    """Strap round a limb, with a buckle."""
    g.band((lambda u: z - w / 2 + tilt * np.sin(np.pi * u / 2)) if tilt else z - w / 2, (lambda u: z + w / 2 + tilt * np.sin(np.pi * u / 2)) if tilt else z + w / 2, mat, h, soft=0.014, halo=False)
    if buckle:
        z += tilt * np.sin(np.pi * at / 2)
        g.panel(rect(at - 0.07, at + 0.07, z - w * 0.75, z + w * 0.75), buckle, h + 0.035, halo=False)


def kneepad(g, mat, lo=1.0, hi=1.4, w=0.38, h=0.06, puff=0.03, stitch=0.035):
    m = (lo + hi) / 2
    g.panel([(-w * 0.85, lo), (w * 0.85, lo), (w, m), (w * 0.8, hi), (-w * 0.8, hi), (-w, m)], mat, h, puff=puff, stitch=stitch)


def holster(g, mat, flap, lo=1.22, hi=1.72, u=1.0):
    g.panel(rect(u - 0.26, u + 0.26, lo, hi, 0.05), mat, 0.14, soft=0.035)
    g.panel([(u - 0.28, hi - 0.12), (u, hi - 0.18), (u + 0.28, hi - 0.12), (u + 0.28, hi + 0.03), (u - 0.28, hi + 0.03)], flap, 0.165, soft=0.03, halo=False)
    g.panel(rect(u - 0.07, u + 0.07, hi, 2.1), mat, 0.07, halo=False)


def stand(mat, high=0.2, r=0.6, open_=12, thick=0.06, flare=0.02, dip=0.5, inner=None):
    """Stand-up collar. open_: degrees from the middle to each front end. dip: lower in front the nearer it is to 1."""
    top = lambda a: high * dip * (np.sin(np.radians((a - open_) * 180 / (360 - 2 * open_))) ** 0.5 if open_ < a < 360 - open_ else 0)  # noqa: E731
    return r6wear.collar(mat, [(3.95, r), (3.98 + high * (1 - dip) * 0.5, r), (4.0 + high * (1 - dip), r + flare)], open_, 360 - open_, thick, inner, rise=top)


def back_seams(g):
    g.seam([(3, 2.2), (3, 4.0)])
    g.seam([(2.1, 2.3), (2.35, 3.0), (2.25, 3.55), (2.0, 3.8)], both=True, round_=2)


def waist_folds(g, z=2.4, n=3, h=0.04):
    for k, (a, b) in enumerate(((1.15, 2.0), (2.1, 2.85), (1.3, 2.3))[:n]):
        g.fold([(a, z + 0.16 * k + 0.07), ((a + b) / 2, z + 0.16 * k - 0.02), (b, z + 0.16 * k + 0.03)], h, both=True)


class Pod:
    """Round-cornered body for packs and helmets. rows: (z, half width, half depth) from the bottom up. u runs in studs from the middle of the back towards the hero's right."""
    r = 0

    def __init__(self, rows, x=0.0, y=0.0, p=0.6):
        self.rows, self.x, self.y, self.p = np.array(rows, float).T, x, y, p
        self.lo, self.hi = rows[0][0], rows[-1][0]
        self.a = np.linspace(0, 2 * np.pi, 361)
        f = lambda v: np.sign(v) * np.abs(v) ** p  # noqa: E731
        q = np.stack([-self.rows[1].max() * f(np.sin(self.a)), self.rows[2].max() * f(np.cos(self.a))], 1)
        self.s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        self.round = self.s[-1]

    def corners(self):
        return []

    def at(self, u, z, lift=0.0):
        a = np.interp(u % self.round, self.s, self.a)
        w, d = np.interp(z, self.rows[0], self.rows[1]), np.interp(z, self.rows[0], self.rows[2])
        s, c, p = -np.sin(a), np.cos(a), self.p
        f = lambda v, e: np.sign(v) * abs(v) ** e  # noqa: E731
        n = np.array([f(s, 2 - p) / max(w, 0.05), f(c, 2 - p) / max(d, 0.05)])
        n = n / np.hypot(*n) * lift
        return r6wear.Vector((self.x + w * f(s, p) + n[0], self.y + d * f(c, p) + n[1], z))


def pod(rows, mat, y=0.5, grid=0.14, **kw):
    return Garment(Pod(rows, 0, y, **kw), mat, grid=grid)
