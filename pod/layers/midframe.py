"""Structural mid-frame: the chassis the power and logic layers mount to."""
from build123d import Box, Circle, Cylinder, Pos, Rot, extrude

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import BOT, heat_insert

BATT = (0.0, -12.0, 50.0, 34.0)                 # battery centre x, y and size
PWR_POSTS = [(-31.0, 12.0), (31.0, 12.0), (-8.0, 35.5)]


def build(m):
    m.define("M.1", "Mid-frame chassis", "CORE",
             "Glass-filled nylon skeleton: battery tray, board posts and the four screw pillars", "Mid-frame",
             dims="DIA 97 x 10.8")
    m.define("M.2", "Brass heat-set inserts", "CORE", "Metal threads so the shell can be opened many times", "Mid-frame",
             dims="M2, DIA 3.2 x 4")

    tray = Circle(48.5) - Circle(14.0)
    for a in range(20, 360, 40):
        x, y, _ = polar(33.5, a)
        tray = tray - Pos(x, y) * Circle(3.4)
    for (x, y) in ((-21, 13), (21, 13)):
        tray = tray - Pos(x, y) * Circle(2.2)
    frame = Pos(0, 0, P.Z_TRAY) * extrude(tray, P.Z_TRAY_TOP - P.Z_TRAY)

    wall_h = P.Z_MAIN - P.Z_TRAY_TOP
    adds = [Pos(0, 0, P.Z_TRAY_TOP) * extrude(Circle(48.5) - Circle(47.0), wall_h)]
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        adds.append(Pos(x, y, P.Z_TRAY) * Cylinder(3.5, P.Z_MAIN - P.Z_TRAY, align=BOT))
        adds.append(Rot(0, 0, a) * Pos(46.4, 0, P.Z_TRAY_TOP) * Box(2.2, 3.0, wall_h, align=BOT))
    bx, by, bl, bw = BATT
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = bx + sx * (bl / 2 + 0.9), by + sy * (bw / 2 + 0.9)
            adds.append(Pos(cx - sx * 3.4, cy, P.Z_TRAY_TOP) * Box(8.0, 1.2, 3.0, align=BOT))
            adds.append(Pos(cx, cy - sy * 3.4, P.Z_TRAY_TOP) * Box(1.2, 8.0, 3.0, align=BOT))
    for (x, y) in PWR_POSTS:
        adds.append(Pos(x, y, P.Z_TRAY_TOP) * Cylinder(2.0, P.Z_PWR - P.Z_TRAY_TOP, align=BOT))
    for a in range(20, 360, 40):
        adds.append(Rot(0, 0, a) * Pos(46.0, 0, P.Z_TRAY_TOP) * Box(2.0, 1.2, 3.0, align=BOT))
    frame = frame + adds

    cuts = []
    for a in (0, 90, 180, 270):
        cuts.append(Rot(0, 0, a) * Pos(47.8, 0, 7.6) * Box(4.0, 14.0, 5.0, align=BOT))      # lightening windows
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        cuts.append(Pos(x, y, P.Z_TRAY - 0.01) * Cylinder(1.6, 4.01, align=BOT))           # insert pocket
        cuts.append(Pos(x, y, 8.0) * Cylinder(1.1, 2.4, align=BOT))                         # screw tip clearance
        cuts.append(Pos(x, y, 11.5) * Cylinder(0.85, 4.0, align=BOT))                       # standoff stud
    frame = frame - cuts
    m.add("M.1", Bodies([Body(frame, "frame")]), "frame", hero=True)

    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        m.add("M.2", heat_insert(3.2, 4.0).at(x, y, P.Z_TRAY), "frame", lift=(0, 0, -9), check=False)
