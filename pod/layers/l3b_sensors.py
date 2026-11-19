"""Layer 3B: gas sensing chamber. The electronic nose and the gas-specific sensors."""
import math

from build123d import Axis, Box, Circle, Cylinder, Pos, Rot, extrude, fillet

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import (BOT, Deck, box, bus_traces, chip, cyl, disc_board, fpc_connector, hex_standoff, lid_sensor,
                       metal_can, radial_plane, rbox, ribbon, ring, text)
from .l2_logic import FLEX_DEG, R_FPC
from .l3a_pneumatics import IN_DEG, OUT_DEG, PORT_Z

L = "L3B Gas sensing"
ZT = P.Z_DB + P.T_DB              # daughterboard top = 46
RING_R = 25.0                     # the five large sensors sit on this radius
BIG = {"nh3": 90, "h2s": 162, "etoh": 234, "c2h4": 306, "pid": 18}
GAP = {"co2": 54, "o2": 126, "qcm_a": 198, "qcm_b": 270, "tma": 342}
CARD_Z = 63.8
WALL_LIFT, LID_LIFT = 36.0, 62.0


def ec_cell(dot, label):
    """Screen-printed electrochemical cell: 20 x 20 x 3.8 with a round membrane window."""
    out = Bodies([rbox(20, 20, 3.2, "ec_white", 2.0), cyl(7.0, 0.6, "ec_white", z=3.2), cyl(5.6, 0.04, "ec_membrane", z=3.8, solid=False),
                  cyl(1.3, 0.05, dot, 7.4, 7.4, 3.2, solid=False), text(label, 2.0, "silk_dark", -4.5, -8.0, 3.2)])
    for i in range(4):
        out.append(box(1.0, 0.6, 0.3, "gold", -6 + i * 4, -10.1, 0, solid=False))
    return out


def qcm(coat):
    """Quartz crystal microbalance: coated gold-on-quartz disc held upright between two posts."""
    disc = Pos(0, 0, 6.6) * Rot(90, 0, 0) * Cylinder(4.0, 0.3)
    elec = Pos(0, 0, 6.6) * Rot(90, 0, 0) * Cylinder(2.6, 0.36)
    coatd = Pos(0, -0.19, 6.6) * Rot(90, 0, 0) * Cylinder(2.3, 0.04)
    out = Bodies([box(10, 3, 1.5, "ceramic"), Body(disc, "quartz"), Body(elec, "gold", False), Body(coatd, coat, False)])
    for s in (-1, 1):
        out.append(cyl(0.4, 8.5, "tin", s * 4.5, 0, 1.5))
        out.append(box(1.0, 0.5, 1.2, "tin", s * 4.1, 0, 6.0))
    return out


def build(m):
    d = m.define
    d("3.8", "Gas sensor daughterboard", "CORE", "Floor of the sensing chamber; carries every gas sensor", L,
      dims="DIA 91 x 1.0, white solder mask")
    d("3.9", "Metal-oxide gas sensor array", "CORE",
      "Eight sensors run at different heater temperatures; the pattern across them is the smell fingerprint", L,
      ref="Bosch BME688", dims="3 x 3 x 0.93 each, 2 x 4 grid at 6 pitch")
    d("3.10", "VOC and NOx index sensor", "CORE", "Second opinion on total volatile gases", L, ref="Sensirion SGP41",
      dims="2.4 x 2.4 x 0.85")
    d("3.11", "Ammonia sensor (electrochemical)", "CORE", "Ammonia is the main marker of meat and fish spoilage", L,
      ref="SPEC Sensors 110-series", dims="20 x 20 x 3.8")
    d("3.12", "Hydrogen sulfide sensor (electrochemical)", "CORE", "Sulfur gases from poultry, eggs and dairy", L,
      ref="SPEC Sensors 110-series", dims="20 x 20 x 3.8")
    d("3.13", "Ethylene sensor (electrochemical)", "EXTENDED", "Ethylene is the ripening hormone for fruit and vegetables",
      L, dims="DIA 20 x 17")
    d("3.14", "Ethanol sensor", "EXTENDED", "Fermentation in fruit, juice and bread", L, dims="20 x 20 x 3.8")
    d("3.15", "Carbon dioxide sensor (photoacoustic)", "CORE", "CO2 rises as microbes and produce respire", L,
      ref="Sensirion SCD41", dims="10.1 x 10.1 x 6.5")
    d("3.16", "Oxygen sensor (optical luminescence)", "EXTENDED", "Oxygen falls in a sealed bin as food respires", L,
      dims="DIA 10 x 12")
    d("3.17", "Photoionisation detector", "EXTENDED",
      "Parts-per-billion reading of total organic vapours: the lab-grade sensor in the pod", L,
      ref="ION Science MiniPID 2", dims="DIA 20 x 16.6")
    d("3.18", "Quartz crystal microbalance array", "EXTENDED",
      "Each coated crystal changes frequency as specific gases stick to it: four more fingerprint channels", L,
      dims="DIA 8 x 0.3 discs, x4")
    d("3.19", "Trimethylamine-tuned sensor", "EXTENDED", "Trimethylamine is the fishy smell of seafood spoilage", L,
      ref="TO-39 metal-oxide can", dims="DIA 9 x 8")
    d("3.20", "Temperature and humidity sensor", "CORE", "Corrects every gas reading; drives the shelf-life forecast", L,
      ref="Sensirion SHT45", dims="1.5 x 1.5 x 0.5")
    d("3.21", "Chamber micro-heater", "EXTENDED", "Holds the chamber just above dew point to stop condensation", L,
      dims="15 x 15 x 0.3 polyimide film")
    d("3.22", "Flex cable to main board", "CORE", "Carries all sensor signals down to Layer 2", L,
      dims="10 wide x 0.2 thick")
    d("3.33", "Sensing chamber wall and seal", "CORE", "Clear wall and gasket that enclose the air sample over the sensors",
      L, dims="DIA 80 x 18.4")
    d("3.34", "Chamber lid with card rails", "CORE", "Clear lid the optics look through; rails hold the dye card", L,
      dims="DIA 80 x 1.2")
    d("3.35", "Electrochemical front-end ICs", "CORE", "Potentiostats that bias each electrochemical cell and read its current",
      L, ref="TI LMP91000 class", dims="4 x 4 x 0.8, x4")
    d("3.36", "Precision ADC and sensor passives", "CORE", "24-bit converter, references and filtering for the sensor signals",
      L, dims="4 x 4 x 0.8")
    d("4.2", "Colour-changing dye array card (replaceable)", "EXTENDED",
      "Chemical dyes that change colour with specific gases: an independent method that cross-checks the electronics",
      "L4 Optical", dims="22 x 22 x 0.8 array, 6 x 6 dots, on a slide-out carrier")
    d("4.5", "Colour reference patch", "EXTENDED", "Lets the camera correct for its own drift", "L4 Optical",
      dims="6 x 22 x 0.3")
    d("4.10", "UV-C sanitising LED", "EXTENDED",
      "Cleans the sensing chamber between foods so one item does not contaminate the next reading", "L4 Optical",
      dims="3.5 x 3.5 x 1.2")

    deck = Deck(m, "l3b", ZT, P.Z_DB, P.R_DECK, name="daughterboard")
    holes = [(*polar(P.R_POST, a)[:2], 2.2) for a in P.POST_ANGLES]
    notches = [Pos(*polar(43.5, a)[:2]) * Circle(2.1) for a in (IN_DEG, OUT_DEG)]
    board = Bodies([Body(Pos(0, 0, P.Z_DB) * disc_board(P.R_DECK, P.T_DB, holes, notches), "pcb_white")])
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        deck.occupy(x, y, 5.4, 5.4)
        deck.occupy(x, y, 5.4, 5.4, side="bot")
        m.add("M.3", hex_standoff(P.Z_OPT - ZT).at(x, y, ZT), "l3b", lift=(0, 0, 0))

    # ---- five large sensors on a ring
    def big(pid, bodies, key, fp, lift, hero=True):
        a = BIG[key]
        x, y, _ = polar(RING_R, a)
        return deck.mount(pid, bodies, x, y, rz=a - 90, fp=fp, lift=lift, hero=hero)

    big("3.11", ec_cell("dot_orange", "NH3"), "nh3", (20, 20), 10)
    big("3.12", ec_cell("dot_yellow", "H2S"), "h2s", (20, 20), 10)
    big("3.14", ec_cell("dot_green", "EtOH"), "etoh", (20, 20), 10)
    eth = Bodies([cyl(10.0, 16.2, "sensor_blue"), cyl(9.2, 0.8, "ec_white", z=16.2), cyl(10.05, 5.0, "ec_white", z=5.0, solid=False),
                  cyl(3.0, 0.04, "ec_membrane", z=17.0, solid=False)])
    for a in range(0, 360, 60):
        eth.append(cyl(0.8, 0.04, "ec_membrane", *polar(6.0, a)[:2], 17.0, solid=False))
    big("3.13", eth, "c2h4", (17, 17), 14)
    pid = Bodies([cyl(10.0, 15.6, "pid_black"), ring(10.0, 7.2, 1.0, "steel", z=15.6), cyl(7.2, 0.5, "steel_dark", z=15.6),
                  cyl(3.0, 0.5, "uv_window", z=16.1), ring(4.6, 3.4, 0.3, "gold", z=16.1, solid=False),
                  cyl(10.05, 4.0, "steel_dark", z=4.0, solid=False)])
    big("3.17", pid, "pid", (17, 17), 14)

    # ---- the gaps between them
    def gap(pid, bodies, key, r, fp, lift=10, hero=True, rz_off=-90):
        a = GAP[key]
        x, y, _ = polar(r, a)
        return deck.mount(pid, bodies, x, y, rz=a + rz_off, fp=fp, lift=lift, hero=hero)

    co2 = Bodies([box(10.1, 10.1, 0.8, "pcb_green")])
    can = fillet(Box(9.6, 9.6, 5.7, align=BOT).edges().group_by(Axis.Z)[-1], 0.5)
    co2 += Bodies([Body(Pos(0, 0, 0.8) * can, "steel"), box(5.6, 5.6, 0.05, "ec_white", 1.2, 1.2, 6.5, solid=False)])
    gap("3.15", co2, "co2", 31.5, (10.1, 10.1), 11)
    o2 = Bodies([cyl(5.0, 11.4, "steel"), ring(5.0, 3.6, 0.6, "steel_dark", z=11.4), cyl(3.6, 0.3, "glass", z=11.4),
                 cyl(2.2, 0.04, "dye_pink", z=11.7, solid=False)])
    gap("3.16", o2, "o2", 31.0, (10, 10), 12)
    gap("3.19", metal_can(9, 8, "mesh"), "tma", 31.0, (10, 10), 11)
    for i, (key, r, coat) in enumerate((("qcm_a", 28.5, "coat_red"), ("qcm_a", 34.5, "coat_teal"),
                                        ("qcm_b", 28.5, "coat_violet"), ("qcm_b", 34.5, "coat_amber"))):
        gap("3.18", qcm(coat), key, r, (10, 3), 11, hero=(i == 0), rz_off=-90)

    # ---- centre: the electronic nose array
    for i in range(4):
        for j in range(2):
            deck.mount("3.9", lid_sensor(3, 3, 0.93), -9 + i * 6, -3 + j * 6, fp=(3, 3), lift=8, hero=(i == 0 and j == 1))
    deck.mount("3.10", lid_sensor(2.4, 2.4, 0.85), 0.0, 9.6, fp=(2.4, 2.4), lift=8, hero=True)
    sht = Bodies([box(1.5, 1.5, 0.5, "ic_black"), cyl(1.1, 0.9, "ec_white", z=0.5)])
    deck.mount("3.20", sht, 0.0, -9.6, fp=(2.4, 2.4), lift=8, hero=True)

    # ---- underside: heater film, analogue front ends
    film = Bodies([box(15, 15, 0.3, "kapton")])
    for i in range(9):
        film.append(box(12.0, 0.5, 0.04, "copper", 0, -5.6 + i * 1.4, 0.3, solid=False))
        if i < 8:
            film.append(box(0.5, 1.9, 0.04, "copper", 6.0 if i % 2 == 0 else -6.0, -4.9 + i * 1.4, 0.3, solid=False))
    deck.mount("3.21", film, 0, 0, fp=(15, 15), side="bot", lift=-9, hero=True)
    for key in ("nh3", "h2s", "etoh", "c2h4"):
        x, y, _ = polar(RING_R, BIG[key])
        deck.mount("3.35", chip(4, 4, 0.8, "qfn"), x, y, rz=BIG[key], fp=(4, 4), side="bot", hero=(key == "h2s"))
    deck.mount("3.36", chip(4, 4, 0.8, "qfn", mark="ADC"), *polar(RING_R, BIG["pid"])[:2], fp=(4, 4), side="bot", hero=True)
    deck.passives("3.36", 26, 31, side="bot", rmax=40)

    # ---- flex to the main board
    a = FLEX_DEG["sensor"]
    x, y, _ = polar(43.0, a)
    deck.mount("2.19", fpc_connector(), x, y, rz=a + 90, fp=(12, 3), lift=7)
    flex = ribbon([(44.7, ZT + 0.9), (47.6, ZT + 0.9), (47.6, 38.0), (46.5, 34.0), (47.6, 30.0), (47.6, 17.95), (42.7, 17.95)],
                  10.0, radial_plane(a), rad=1.0)
    m.add("3.22", Bodies([flex]), "l3b", lift=(0, 0, 0), hero=True)

    # ---- board print
    for key, lab in (("nh3", "NH3"), ("h2s", "H2S"), ("etoh", "EtOH"), ("c2h4", "C2H4"), ("pid", "PID")):
        x, y, _ = polar(RING_R + 11.6, BIG[key])
        board.append(text(lab, 1.5, "silk_dark", x, y, ZT, rz=BIG[key] - 90))
    board.append(text("MOX ARRAY  8x BME688", 1.2, "silk_dark", 0, -6.2, ZT))
    board.append(text("NOSE-01  REV B", 1.3, "silk_dark", *polar(42.6, 90)[:2], ZT))
    board += deck.test_points(40, 41.6, 0.9)
    board += bus_traces(17, ZT, 18, "trace_white", lambda x, y: x * x + y * y < 36 ** 2, span=14)
    m.add("3.8", board, "l3b", hero=True)

    # ---- chamber wall, seal and lid
    wall = Pos(0, 0, ZT + 0.6) * extrude(Circle(P.R_CH_OUT) - Circle(P.R_CH_IN), P.Z_CH_TOP - ZT - 0.6)
    cuts = [Pos(39.0, 0, CARD_Z - 0.5) * Box(6, 26.4, 3.0, align=BOT)]
    grom = Bodies()
    for ang in (IN_DEG, OUT_DEG):
        cuts.append(Rot(0, 0, ang) * Pos(39.2, 0, PORT_Z) * Rot(0, 90, 0) * Cylinder(1.3, 5))
        g = Rot(0, 0, ang) * Pos(40.7, 0, PORT_Z) * Rot(0, 90, 0) * (Cylinder(2.5, 1.4) - Cylinder(1.31, 3))
        grom.append(Body(g, "mint"))
    wall = wall - cuts
    seal = Bodies([ring(P.R_CH_OUT, P.R_CH_IN, 0.6, "mint_soft", z=ZT)])
    m.add("3.33", seal, "l3b", lift=(0, 0, 22))
    m.add("3.33", Bodies([Body(wall, "clear")]) + grom, "l3b", lift=(0, 0, WALL_LIFT), hero=True)

    lid = Bodies([cyl(P.R_CH_OUT, P.T_LID, "clear", z=P.Z_CH_TOP)])
    for s in (-1, 1):
        lid.append(box(49.5, 1.2, 1.7, "frost", 12.75, s * 11.9, CARD_Z - 0.5))          # rail wall
        lid.append(box(49.5, 1.2, 0.5, "frost", 12.75, s * 10.9, CARD_Z - 0.5))          # rail lip
    m.add("3.34", lid, "l3b", lift=(0, 0, LID_LIFT), hero=True)
    uvc = Bodies([box(3.5, 3.5, 0.7, "ceramic"), box(2.2, 2.2, 0.5, "uvc", 0, 0, 0.7)]).flip().at(-20, 14, P.Z_CH_TOP)
    m.add("4.10", uvc, "l3b", lift=(0, 0, LID_LIFT - 8), hero=True)
    ref = Bodies([box(6, 22, 0.25, "ec_white")] +
                 [box(4.6, 4.6, 0.05, mat, 0, -8.0 + i * 5.3, -0.05, solid=False)
                  for i, mat in enumerate(("epaper", "frost", "ec_membrane", "ink"))])
    m.add("4.5", ref.at(-15.5, 0, P.Z_CH_TOP - 0.25), "l3b", lift=(0, 0, LID_LIFT - 8), hero=True)

    card = Bodies([box(59.4, 21.4, 0.8, "ec_white", 18.7, 0, 0), box(3.0, 21.4, 2.2, "mint", 46.9, 0, -0.7)])
    for i in range(6):
        for j in range(6):
            k = (i * 5 + j * 3) % 12
            card.append(cyl(1.0, 0.06, f"dye{k}", -8.25 + i * 3.3, -8.25 + j * 3.3, 0.8, solid=False))
    card.append(text("DYE ARRAY  LOT 0412", 1.4, "silk_dark", 28, 0, 0.8))
    m.add("4.2", card.at(0, 0, CARD_Z), "l3b", lift=(34, 0, LID_LIFT - 14), hero=True)
