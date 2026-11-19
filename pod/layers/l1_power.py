"""Layer 1: battery and power board."""
from build123d import Axis, Box, Circle, Cylinder, Pos, Rectangle, Rot, extrude, fillet

from .. import params as P
from ..core import Bodies, Body
from ..helpers import (BOT, Deck, box, bus_traces, chip, cyl, hcyl, inductor, jst, mezzanine, passive, text, tube)
from .midframe import BATT, PWR_POSTS

L = "L1 Power"
BOARD_LIFT = 12.0


def on_board(x, y, m=1.2):
    r_ok = (x * x + y * y) ** 0.5 < 39.0 - m
    body = y > 6.5 + m or (abs(x) > 27.0 + m and y > -16.0 + m)
    notch = x > 12.4 - m and y > 26.3 - m
    return r_ok and body and not notch


def build(m):
    m.define("1.1", "Lithium polymer battery", "CORE", "Weeks of runtime between charges", L,
             ref="1200 mAh 3.7 V pouch cell with protection board", dims="50 x 34 x 6")
    m.define("1.2", "Power board", "CORE", "Carries charging, power rails and battery monitoring", L,
             dims="DIA 78 x 1.6 crescent")
    m.define("1.3", "Wireless power receiver IC", "CORE", "Turns coil energy into charge current", L,
             ref="Qi receiver, STWLC38 class", dims="4 x 4 x 0.8")
    m.define("1.4", "Battery charger and power management IC", "CORE", "Safe charging and the 3.3 V / 1.8 V rails", L,
             ref="nPM1300 class PMIC", dims="3 x 3 x 0.8")
    m.define("1.5", "Fuel gauge IC", "CORE", "Accurate battery percentage in the cold", L, ref="MAX17048 class",
             dims="2 x 2 x 0.6")
    m.define("1.6", "Battery temperature thermistor", "CORE", "Stops charging if the cell is too cold", L,
             ref="10k NTC bead", dims="1.6 x 0.8 x 0.8")
    m.define("1.7", "Supercapacitor", "EXTENDED", "Supplies short bursts for the pump and sensor heaters", L,
             ref="0.47 F radial cell", dims="DIA 8 x 12")
    m.define("1.8", "Board-to-board connectors", "CORE", "Join the power board to the main board", L,
             ref="0.8 mm pitch mezzanine pair", dims="12 x 3 x 5.8 mated")
    m.define("1.9", "Battery connector", "CORE", "Lets the cell be replaced without soldering", L, ref="JST-PH 2-pin",
             dims="5 x 4.5 x 3.5")
    m.define("1.10", "Power inductors and passives", "CORE", "Switching regulator inductors, decoupling and sense parts", L)

    # ------------------------------------------------------------ battery
    bx, by, bl, bw = BATT
    z0 = P.Z_TRAY_TOP
    cell = fillet(Box(bl, bw, 6.0, align=BOT).edges(), 0.9)
    slab = Pos(bl / 2 - 2.2, 0, -1) * Box(4.4, bw + 4, 10, align=BOT)
    batt = Bodies([Body(cell - slab, "battery"), Body(cell & slab, "battery_tape")])
    batt.append(box(1.0, 16.0, 5.0, "pcb_green", bl / 2 + 0.8, 0, 0.4))                 # protection board
    batt.append(box(0.5, 3.0, 2.0, "ic_black", bl / 2 + 1.55, 3.0, 2.0))
    batt.append(text("Li-Po  3.7 V  1200 mAh", 2.6, "label", -4, 5, 6.0))
    batt.append(text("4.44 Wh   +  CAUTION: DO NOT PUNCTURE", 1.5, "label", -4, 0.5, 6.0))
    batt = batt.at(bx, by, z0)
    jx, jy = 32.0, -6.0
    for mat, dx, ys in (("wire_red", -1.0, -11.0), ("wire_black", 1.0, -13.0)):
        batt.append(tube([(25.9, ys, z0 + 5.1), (28.3 + dx * 0.4, ys - 1.4, z0 + 6.9), (jx + dx, jy - 4.8, z0 + 6.8),
                          (jx + dx, jy - 1.6, P.Z_PWR + P.T_PWR + 1.7)], 1.0, mat))
    m.add("1.1", batt, "l1", hero=True)

    ty = by - 9.0
    th = Bodies([box(1.6, 0.8, 0.8, "ic_black", 10, ty, z0 + 6.0), box(9, 4, 0.1, "kapton", 10, ty, z0 + 6.8)])
    for dy in (-0.25, 0.25):
        th.append(tube([(10.8, ty + dy, z0 + 6.4), (17.0 + dy, -12.0, z0 + 6.6), (15.5 + dy, 2.0, z0 + 6.6),
                        (12.0 + dy, 9.0, P.Z_PWR + P.T_PWR + 0.3)], 0.3, "wire_black"))
    m.add("1.6", th, "l1", lift=(0, 0, 5), hero=True)

    # ------------------------------------------------------------ power board
    deck = Deck(m, "l1", P.Z_PWR + P.T_PWR, P.Z_PWR, 39.0, lift0=BOARD_LIFT, name="power board")
    sk = Circle(39.0) - Pos(0, 6.5 - 40) * Rectangle(54, 80) - Pos(0, -16 - 30) * Rectangle(90, 60)
    sk = sk - Pos(12.4 + 15, 26.3 + 10) * Rectangle(30, 20)
    for (x, y) in PWR_POSTS:
        sk = sk - Pos(x, y) * Circle(0.8)
    board = Bodies([Body(Pos(0, 0, P.Z_PWR) * extrude(sk, P.T_PWR), "pcb_green")])
    for (x, y) in PWR_POSTS:
        board.append(cyl(1.3, 0.8, "steel", x, y, deck.z_top))
        deck.occupy(x, y, 3.2, 3.2)
    deck.occupy(-21, 13, 4.5, 4.0)                                    # coil lead pads
    board.append(box(1.4, 1.4, 0.05, "gold", -21, 12.3, deck.z_top, solid=False))
    board.append(box(1.4, 1.4, 0.05, "gold", -21, 13.9, deck.z_top, solid=False))
    board.append(text("PWR-01  REV A", 1.5, "silk", -24, 26.5, deck.z_top, rz=-52))
    board += bus_traces(11, deck.z_top, 10, "trace_green", lambda x, y: on_board(x, y, 1.6), span=10)

    deck.mount("1.3", chip(4, 4, 0.8, "qfn", mark="WLC38"), -13.5, 20.5, fp=(4, 4), hero=True)
    deck.mount("1.4", chip(3, 3, 0.8, "qfn", mark="PMIC"), 2.0, 21.5, fp=(3, 3), hero=True)
    deck.mount("1.5", chip(2, 2, 0.6, "lga"), 9.5, 13.5, fp=(2, 2), hero=True)
    deck.mount("1.8", mezzanine(12, 3, 5.8), -10.0, 31.5, fp=(12, 3.6), lift=10, hero=True)
    deck.mount("1.8", mezzanine(12, 3, 5.8), -32.5, -4.0, rz=90, fp=(12, 3.6), lift=10)
    deck.mount("1.9", jst(), jx, jy, rz=0, fp=(5, 4.5), lift=8)

    extras = Bodies()
    for (x, y) in ((8.5, 26.5), (-4.5, 27.0)):
        extras += inductor(3.0, 1.5).at(x, y, deck.z_top)
        deck.occupy(x, y, 3, 3)
    extras += Bodies([box(2.0, 1.2, 0.5, "res_black"), box(0.4, 1.24, 0.52, "tin", -0.8), box(0.4, 1.24, 0.52, "tin", 0.8)]
                     ).at(13.5, 13.5, deck.z_top)
    deck.occupy(13.5, 13.5, 2.0, 1.2)
    m.add("1.10", extras, "l1", lift=(0, 0, BOARD_LIFT + 7))

    # supercap lying in the board notch, leads soldered to the board edge
    cx, cy = 19.6, 31.0
    cap = Bodies([hcyl(4.0, 11.4, "supercap", cx + 0.3, cy, 9.6), hcyl(3.7, 12.0, "alu", cx, cy, 9.6),
                  hcyl(4.02, 1.2, "ic_mark", cx + 4.0, cy, 9.6, solid=False)])
    for dy in (-1.8, 1.8):
        cap.append(tube([(cx - 5.8, cy + dy, 9.6), (cx - 7.4, cy + dy, 9.6), (cx - 8.4, cy + dy * 0.6, deck.z_top + 0.25)],
                        0.5, "tin"))
    deck.occupy(cx - 8.5, cy, 1.5, 4.5)
    m.add("1.7", cap, "l1", lift=(0, 0, BOARD_LIFT + 5), hero=True)

    board += deck.test_points(14, 36.5, 0.9, inside=lambda x, y: on_board(x, y, 1.0))
    m.add("1.2", board, "l1", lift=(0, 0, BOARD_LIFT), hero=True)
    deck.passives("1.10", 20, 21, inside=on_board, rmax=38)
