"""Layer 0: wireless charging coil, magnets, NFC antenna."""
import math

from build123d import Box, Circle, Cylinder, Plane, Pos, Rectangle, Spline, extrude, trace

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import BOT, box, cyl, ribbon, tube

L = "L0 Base"


def _spiral(r0, r1, turns, width, h):
    """Flat spiral winding, falling back to concentric rings if the offset fails."""
    try:
        n = int(turns * 20)
        pts = []
        for i in range(n + 1):
            t = i / n
            r = r0 + (r1 - r0) * t
            a = 2 * math.pi * turns * t
            pts.append((r * math.cos(a), r * math.sin(a)))
        face = trace(Spline(*pts), width)
        s = extrude(face, h)
        if s.volume > 1:
            return s
    except Exception as e:  # pragma: no cover
        print("  spiral fallback:", e)
    pitch = (r1 - r0) / turns
    rings = None
    for i in range(int(turns)):
        r = r0 + pitch * (i + 0.5)
        ring_ = extrude(Circle(r + width / 2) - Circle(r - width / 2), h)
        rings = ring_ if rings is None else rings + ring_
    return rings


def build(m):
    m.define("0.2", "Wireless charging coil", "CORE", "Sealed charging with no open port, so the pod can be washed",
             L, ref="Qi receiver coil on ferrite", dims="DIA 40 x 1.0 on DIA 44 x 0.5 ferrite")
    m.define("0.3", "Mounting magnets", "CORE", "Hold the pod to a fridge wall or a steel bin", L, dims="DIA 10 x 2, x3")
    m.define("0.4", "NFC antenna", "EXTENDED", "Tap a phone to pair the pod or log a new food item", L,
             dims="30 x 30 x 0.2 flex loop")

    ferrite = Bodies([cyl(22.0, 0.5, "ferrite", z=P.Z_FLOOR)])
    coil = Bodies([Body(Pos(0, 0, P.Z_FLOOR + 0.5) * _spiral(8.0, 19.6, 10, 0.85, 1.0), "copper")])
    # two lead-out wires up to the power board through the tray
    for dy in (-0.7, 0.7):
        coil.append(tube([(-17.0, 10.5 + dy, 3.75), (-21.0, 13.0 + dy, 3.75), (-21.0, 13.0 + dy, P.Z_PWR)],
                         0.6, "copper", rad=0.9))
    m.add("0.2", ferrite, "l0", lift=(0, 0, 0))
    m.add("0.2", coil, "l0", lift=(0, 0, 7), hero=True)

    for a in (90, 210, 330):
        x, y, _ = polar(38, a)
        m.add("0.3", Bodies([cyl(5.0, 2.0, "nickel", x, y, P.Z_FLOOR)]), "l0", lift=(0, 0, 4), hero=(a == 210))

    z = 3.6
    loop = extrude(Rectangle(30, 30) - Rectangle(21, 21), 0.2)
    nfc = Bodies([Body(Pos(0, 0, z) * loop, "flex")])
    for i in range(3):
        s = 28.6 - i * 2.4
        tr = extrude(Rectangle(s, s) - Rectangle(s - 1.0, s - 1.0), 0.04)
        nfc.append(Body(Pos(0, 0, z + 0.2) * tr, "copper", False))
    tail_plane = Plane(origin=(0, 13, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    nfc.append(ribbon([(14.5, z + 0.1), (21.0, z + 0.1), (21.0, P.Z_PWR - 0.1)], 3.0, tail_plane, rad=0.8))
    m.add("0.4", nfc, "l0", lift=(0, 0, 14), hero=True)
