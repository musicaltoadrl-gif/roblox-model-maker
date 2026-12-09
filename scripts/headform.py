"""The sculpted head as a form that clothes can be cut on: cowls, masks and helmets.
Places are (u, z): u in studs round the head at radius 0.6, 0 at the nose. Up to RIM z is the true height; from RIM to hi it runs over the crown."""
import math

from mathutils import Vector
from sculpt import SPEC, surface

RIM, TOP = 4.88, 5.2


class HeadForm:
    r = 0

    def __init__(self, face, gap=0.035, rim=RIM):
        """rim: raise it for a band that must clear the forehead of a real head."""
        self.f, self.gap, self.rim = {**SPEC, **face}, gap, rim
        self.lo, self.hi, self.round = 4.0, rim + 0.7, 2 * math.pi * 0.6
        self.x, self.y = 0, 0.02

    def corners(self):
        return []

    def at(self, u, z, lift=0.0):
        a, o = math.degrees(u / 0.6), self.gap + lift
        t = lambda h: (h - 4.0) / 1.2  # noqa: E731
        low = min(z, self.rim)
        p = None
        for _ in range(4):  # the head counts height from its jaw edge, so look for the height wanted
            k = t(low) if p is None else k + (low - p[2]) / 1.2
            p = max((surface(self.f, a, max(k, 0), fine) for fine in (None, False)), key=lambda q: math.hypot(q[0], q[1]))  # clear of nose and brow, not down into the eyes
        r, out = Vector((p[0], p[1], 0)), Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
        w = math.pi / 2 * min(max((z - self.rim) / (self.hi - self.rim), 0), 1)
        return Vector((0, 0, low + (TOP - self.rim + o) * math.sin(w))) + (r + out * o) * math.cos(w)
