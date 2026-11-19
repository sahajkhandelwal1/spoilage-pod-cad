"""Housing: base shell, intake ring, top shell, gaskets, windows, feet and shell screws."""
import math
import random

from build123d import Axis, Box, Circle, Compound, Cylinder, Pos, Rot, Torus, extrude, fillet

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import BOT, box, cyl, heat_insert, ring, screw, text

DOOR_Z = (62.2, 66.2)       # dye-card slot in the shell side (+x)
WIN_Z = (58.2, 67.6)        # front sensor window (-y)
WIN_HALF_X = 17.4
EXHAUST_DEG = 78
EXHAUST_Z = 35.0
LIGHTPIPE_DEG = 200
LIGHTPIPE_Z = 17.6


def _radial_hole(deg, z, d, r0=47.0, r1=54.0):
    return Rot(0, 0, deg) * Pos((r0 + r1) / 2, 0, z) * Rot(0, 90, 0) * Cylinder(d / 2, r1 - r0)


def _qr(size=12.6, n=21, seed=7):
    rng = random.Random(seed)
    cell = size / n
    cells = set()
    for (fx, fy) in ((0, 0), (n - 7, 0), (0, n - 7)):
        for i in range(7):
            for j in range(7):
                if i in (0, 6) or j in (0, 6) or (2 <= i <= 4 and 2 <= j <= 4):
                    cells.add((fx + i, fy + j))
    finder = lambda i, j: (i < 8 and j < 8) or (i >= n - 8 and j < 8) or (i < 8 and j >= n - 8)
    for i in range(n):
        for j in range(n):
            if not finder(i, j) and rng.random() < 0.48:
                cells.add((i, j))
    return Compound([Pos(-size / 2 + (i + 0.5) * cell, -size / 2 + (j + 0.5) * cell, 0) *
                     Box(cell, cell, 0.05, align=BOT) for (i, j) in sorted(cells)])


def build(m):
    L0, L5 = "L0 Base", "L5 Interface"
    m.define("0.1", "Base shell", "CORE", "Lower housing; sealed, washable, food-contact-safe polypropylene",
             L0, dims="DIA 104 x 24, 2.0 wall")
    m.define("0.5", "Silicone feet", "CORE", "Non-slip feet that also hide the four shell screws", L0, dims="DIA 8 x 1.6")
    m.define("5.10", "Shell screws", "CORE", "M2 x 8 stainless Torx screws into brass inserts", L5, dims="M2 x 8")
    m.define("5.1", "Top shell", "CORE", "Upper housing with ribs, sensor window and dye-card slot", L5,
             dims="DIA 104 x 45, 2.0 wall")
    m.define("5.2", "Side intake ring", "CORE", "48-slot band: air intake from every direction", L5,
             dims="DIA 104 x 7, 48 slots 1.2 x 3")
    m.define("5.3", "Exhaust port louvre", "CORE", "Sample air leaves here, on the far side from the intake valve", L5,
             dims="DIA 4 port")
    m.define("5.8", "Gasket", "CORE", "Seals the shell seams against moisture", L5, dims="DIA 102, 1.6 section")
    m.define("5.9", "Dye card slot door", "EXTENDED", "Swap the dye card without opening the pod", L5, dims="26 x 4 x 2")
    m.define("5.11", "Top window", "CORE", "Smoke-grey window over the display", L5, dims="DIA 78 x 2")
    m.define("5.12", "Front sensor window", "EXTENDED", "IR-transparent window for the outward-looking sensors", L5,
             dims="35 x 9.4 x 1")
    m.define("0.6", "Pressure-equalising vent", "CORE", "ePTFE vent: lets pressure equalise without letting water in",
             L0, ref="Gore PolyVent class", dims="DIA 6 x 0.8")

    # ------------------------------------------------------------ base shell
    outer = fillet(Cylinder(P.R_OUT, P.Z_SEAM, align=BOT).edges().group_by(Axis.Z)[0], 5.0)
    inner = Pos(0, 0, P.Z_FLOOR) * Cylinder(P.R_IN, P.Z_SEAM, align=BOT)
    inner = fillet(inner.edges().group_by(Axis.Z)[0], 3.0)
    shell = outer - inner
    adds = [Pos(0, 0, 21.0) * extrude(Circle(P.R_IN) - Circle(P.R_IN - 1.0), 4.5)]          # seam tongue
    adds.append(Pos(0, 0, P.Z_FLOOR) * extrude(Circle(23.2) - Circle(22.4), 1.2))           # coil locating ring
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        adds.append(Pos(x, y, P.Z_FLOOR) * Cylinder(3.25, P.Z_TRAY - P.Z_FLOOR, align=BOT))  # screw bosses
    for a in (90, 210, 330):
        x, y, _ = polar(38, a)
        adds.append(Pos(x, y, P.Z_FLOOR) * extrude(Circle(6.0) - Circle(5.2), 1.6))          # magnet pockets
    for a in range(0, 360, 60):
        adds.append(Rot(0, 0, a) * Pos(35.2, 0, P.Z_FLOOR) * Box(22.4, 1.2, 1.2, align=BOT))  # floor ribs
    shell = shell + adds
    cuts = [Pos(0, 0, P.Z_SEAM) * Torus(51.0, 0.8)]
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        cuts.append(Pos(x, y, -1) * Cylinder(1.15, 10, align=BOT))        # screw clearance
        cuts.append(Pos(x, y, 0.6) * Cylinder(2.2, 1.4, align=BOT))       # head counterbore
        cuts.append(Pos(x, y, -0.01) * Cylinder(4.2, 0.61, align=BOT))    # foot recess
    vx, vy, _ = polar(30, 165)
    cuts.append(Pos(vx, vy, -1) * Cylinder(1.0, 5, align=BOT))
    cuts.append(_radial_hole(LIGHTPIPE_DEG, LIGHTPIPE_Z, 2.2))
    shell = shell - cuts
    bodies = Bodies([Body(shell, "shell_white")])
    # underside laser etch (mirrored so it reads from below)
    etch = Bodies([Body(Pos(0, -20, 0) * _qr(), "label", False),
                   text("CONCEPT MODEL", 2.6, "label", 0, 16, 0, h=0.05),
                   text("PP5  FOOD-CONTACT SAFE", 1.9, "label", 0, 11.5, 0, h=0.05),
                   text("5 V  Qi WIRELESS  IP67", 1.9, "label", 0, 8, 0, h=0.05)])
    bodies += etch.flip()
    m.add("0.1", bodies, "base", hero=True)

    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        foot = fillet(Cylinder(4.0, 1.6, align=BOT).edges().group_by(Axis.Z)[0], 0.5)
        m.add("0.5", Bodies([Body(Pos(x, y, -1.0) * foot, "silicone")]), "base", lift=(0, 0, -10))
        m.add("5.10", screw(8.0).at(x, y, 0.7), "base", lift=(0, 0, -24))
    m.add("0.6", Bodies([ring(3.0, 1.2, 0.8, "ink"), cyl(1.2, 0.5, "frost", z=0.1)]).at(vx, vy, P.Z_FLOOR),
          "base", lift=(0, 0, 8))

    # ------------------------------------------------------------ intake ring
    h = P.Z_RING_TOP - P.Z_SEAM
    band = Pos(0, 0, P.Z_SEAM) * extrude(Circle(P.R_OUT) - Circle(P.R_IN), h)
    band = band + Pos(0, 0, 29.6) * extrude(Circle(P.R_IN) - Circle(P.R_IN - 1.0), 2.9)   # tongue into top shell
    slots = [Rot(0, 0, i * 7.5 + 3.75) * Pos(51, 0, 26.0) * Box(4.0, 1.2, 3.0, align=BOT) for i in range(48)]
    band = band - slots - [Pos(0, 0, P.Z_SEAM) * Torus(51.0, 0.8), Pos(0, 0, P.Z_RING_TOP) * Torus(51.0, 0.8)]
    m.add("5.2", Bodies([Body(band, "mint")]), "ring", hero=True)
    for z, g, lift in ((P.Z_SEAM, "ring", -9.0), (P.Z_RING_TOP, "ring", 9.0)):
        m.add("5.8", Bodies([Body(Pos(0, 0, z) * Torus(51.0, 0.78), "mint_soft")]), g, lift=(0, 0, lift),
              hero=(z == P.Z_SEAM))

    # ------------------------------------------------------------ top shell
    z0 = P.Z_RING_TOP
    outer = Pos(0, 0, z0) * Cylinder(P.R_OUT, P.Z_TOP - z0, align=BOT)
    outer = fillet(outer.edges().group_by(Axis.Z)[-1], 8.0)
    inner = Pos(0, 0, z0 - 1) * Cylinder(P.R_IN, P.Z_TOP_IN - z0 + 1, align=BOT)
    inner = fillet(inner.edges().group_by(Axis.Z)[-1], 6.0)
    top = outer - inner
    ribs = [Rot(0, 0, 22.5 + 45 * i) * Pos(49.5, 0, 33.0) * Box(1.2, 1.0, 33.0, align=BOT) for i in range(8)]
    top = top + ribs
    door_h = DOOR_Z[1] - DOOR_Z[0]
    win_h = WIN_Z[1] - WIN_Z[0]
    cuts = [
        Pos(0, 0, P.Z_TOP_IN - 1) * Cylinder(42.5, 6, align=BOT),                        # display + light ring opening
        Pos(51, 0, DOOR_Z[0]) * Box(8, 26.6, door_h, align=BOT),                         # dye-card slot
        Pos(0, -51, WIN_Z[0]) * Box(2 * WIN_HALF_X, 8, win_h, align=BOT),                # sensor window
        _radial_hole(EXHAUST_DEG, EXHAUST_Z, 4.0),
        Pos(0, 0, z0) * Torus(51.0, 0.8),
    ]
    top = top - cuts
    m.add("5.1", Bodies([Body(top, "shell_white")]), "top", hero=True)
    m.add("5.11", Bodies([cyl(39.0, 2.0, "smoke", z=P.Z_TOP_IN)]), "top", lift=(0, 0, 16))

    wall = Pos(0, 0, 0) * extrude(Circle(P.R_OUT) - Circle(P.R_IN + 0.2), 100)
    door = wall & (Pos(51, 0, DOOR_Z[0] + 0.1) * Box(8, 26.2, door_h - 0.2, align=BOT))
    m.add("5.9", Bodies([Body(door, "shell_white"), box(0.6, 8.0, 1.0, "mint", 52.1, 0, DOOR_Z[0] + 1.5)]),
          "top", lift=(16, 0, 0), hero=True)
    glass = (extrude(Circle(P.R_OUT) - Circle(P.R_OUT - 1.0), 100)
             & (Pos(0, -51, WIN_Z[0] + 0.1) * Box(2 * WIN_HALF_X - 0.2, 8, win_h - 0.2, align=BOT)))
    m.add("5.12", Bodies([Body(glass, "lens_glass")]), "top", lift=(0, -16, 0))

    louvre = Bodies([Body(Pos(P.R_OUT + 0.4, 0, EXHAUST_Z) * Rot(0, 90, 0) * extrude(Circle(3.2) - Circle(2.2), 0.4, both=True),
                          "shell_white")])
    for dz in (-1.3, 0, 1.3):
        louvre.append(Body(Pos(P.R_OUT + 0.4, 0, EXHAUST_Z + dz) * Rot(0, 25, 0) * Box(1.0, 5.2 - abs(dz), 0.35), "shell_white"))
    c, s = math.cos(math.radians(EXHAUST_DEG)), math.sin(math.radians(EXHAUST_DEG))
    m.add("5.3", louvre.moved(Rot(0, 0, EXHAUST_DEG)), "top", lift=(14 * c, 14 * s, 0), hero=True)
