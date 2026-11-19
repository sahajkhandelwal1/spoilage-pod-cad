"""Layer 2: main logic board. On-device AI, radios, memory and housekeeping sensors."""
import math

from build123d import Box, Circle, Cylinder, Pos, Rot, extrude

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import (BOT, Deck, box, bus_traces, chip, crystal, cyl, disc_board, fpc_connector, hcyl, hex_standoff,
                       inductor, lid_sensor, pin_header, ring, shield_can, text, tube, ufl)

L = "L2 Logic"
FLEX_DEG = {"ui": 60, "sensor": 115, "optical": 150}     # where the vertical flex ribbons plug in
R_FPC = 41.0


def esp32_module():
    """ESP32-S3-MINI-1 style module: long axis x, antenna end at -x."""
    out = Bodies([box(20.5, 15.4, 0.8, "pcb_black")])
    out.append(Body(Pos(3.0, 0, 0.8) * Box(14.3, 14.4, 1.6, align=BOT), "tin"))
    out.append(text("ESP32-S3", 1.9, "steel_dark", 3.0, 1.2, 2.4, h=0.02))
    out.append(text("MINI-1  N8", 1.2, "steel_dark", 3.0, -2.0, 2.4, h=0.02))
    for i in range(5):                                                   # meander antenna
        out.append(box(0.5, 11.0 if i % 2 == 0 else 0.5, 0.04, "gold", -9.6 + i * 1.05, 0 if i % 2 == 0 else (5.2 if i % 4 == 1 else -5.2), 0.8, solid=False))
    for i in range(14):                                                  # castellated edge pads
        for s in (-1, 1):
            out.append(box(0.5, 0.6, 0.82, "gold", -3.0 + i * 0.95, s * 7.55, 0, solid=False))
    return out


def build(m):
    d = m.define
    d("2.1", "Main board", "CORE", "The brain: six-layer board carrying compute, radios and memory", L,
      dims="DIA 90 x 1.6, matte black")
    d("2.2", "Main microcontroller with wireless", "CORE", "Runs the pod; Wi-Fi and Bluetooth to the phone and cloud", L,
      ref="Espressif ESP32-S3-MINI-1", dims="15.4 x 20.5 x 2.4")
    d("2.3", "Neural processing chip (edge AI accelerator)", "EXTENDED",
      "On-device AI: spoilage classifier and shelf-life forecast, so no data has to leave the home for a reading", L,
      ref="STM32N6 class MCU with neural accelerator", dims="10 x 10 x 1.2 BGA")
    d("2.4", "Low-power sensor hub microcontroller", "EXTENDED",
      "Keeps sampling while the main chip sleeps; the on-pod learning agent picks the next sensor settings here", L,
      ref="Nordic nRF52 / Ambiq Apollo class", dims="6 x 6 x 0.9")
    d("2.5", "Flash memory", "CORE", "Stores weeks of readings if Wi-Fi is down", L, ref="SOIC-8 NOR flash", dims="8 x 6 x 0.8")
    d("2.6", "Model memory (second flash)", "EXTENDED", "Holds the per-food models downloaded from the cloud", L,
      dims="6 x 5 x 0.8")
    d("2.7", "Secure element", "EXTENDED", "Device identity and encrypted uploads", L, ref="Microchip ATECC608",
      dims="3 x 2 x 0.6")
    d("2.8", "Real-time clock crystal", "CORE", "Timestamps every reading", L, ref="32.768 kHz", dims="3.2 x 1.5 x 0.9")
    d("2.9", "Thread / Matter radio and chip antenna", "EXTENDED", "Talks to smart fridges and home hubs", L,
      ref="802.15.4 radio + ceramic antenna", dims="5 x 5 x 0.9; antenna 8 x 3 x 1.3")
    d("2.10", "Accelerometer", "CORE", "Detects the drawer or door opening, and pod orientation", L, ref="ST LIS2DH12",
      dims="2 x 2 x 1")
    d("2.11", "Ambient light sensor and light pipe", "CORE", "Fridge light on means the door is open; logs door-open time",
      L, dims="2 x 2 x 0.8")
    d("2.12", "Barometric pressure sensor", "EXTENDED", "Corrects gas readings for pressure", L, ref="Bosch BMP390",
      dims="2 x 2 x 0.75")
    d("2.13", "Debug header", "CORE", "Programming and test", L, ref="1.27 mm pitch 2 x 5", dims="6.5 x 3.5 x 4")
    d("2.14", "Passive components", "CORE", "Decoupling capacitors, resistors and regulator inductors", L,
      dims="about 60 x 0402, 6 inductors")
    d("2.15", "Copper heat spreader", "EXTENDED", "Spreads heat from the neural chip into the board", L,
      dims="12 x 12 x 0.5")
    d("2.16", "Sub-GHz LoRa radio and antenna", "FRONTIER",
      "Reaches the router from inside a metal fridge, where 2.4 GHz struggles", L, ref="Semtech SX1262 + flex antenna",
      dims="4 x 4 x 0.9")
    d("2.17", "MEMS microphone", "FRONTIER", "Hears the compressor cycle to learn the fridge's cooling pattern", L,
      ref="Knowles SPH0645 class", dims="3.5 x 2.65 x 1")
    d("2.18", "RF shield can", "CORE", "Keeps the radios from disturbing the sensor front ends", L, dims="14 x 30 x 2")
    d("2.19", "Flex cable connectors", "CORE", "Sockets for the ribbons that run up to the upper decks", L,
      ref="0.5 mm pitch FPC", dims="12 x 3 x 1.2")

    zt = P.Z_MAIN + P.T_MAIN
    deck = Deck(m, "l2", zt, P.Z_MAIN, P.R_BOARD, name="main board")
    holes = [(*polar(P.R_POST, a)[:2], 2.2) for a in P.POST_ANGLES]
    board = Bodies([Body(Pos(0, 0, P.Z_MAIN) * disc_board(P.R_BOARD, P.T_MAIN, holes), "pcb_black")])
    board.append(ring(P.R_BOARD, P.R_BOARD - 0.5, 0.03, "gold", z=zt, solid=False))
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        deck.occupy(x, y, 5.4, 5.4)
        board.append(ring(2.4, 1.1, 0.03, "gold", x, y, zt, solid=False))
        m.add("M.3", hex_standoff(P.Z_MANI - zt).at(x, y, zt), "l2", lift=(0, 0, 12))
    for x, y in ((-10.0, 31.5), (-32.5, -4.0)):                 # mezzanine connectors arrive from below
        deck.occupy(x, y, 12 if y > 0 else 3.6, 3.6 if y > 0 else 12, side="bot")

    # ---- compute
    deck.mount("2.2", esp32_module(), -31.0, 0.0, fp=(20.5, 15.4), lift=13, hero=True)
    deck.mount("2.3", chip(10, 10, 1.2, "bga", mark="STM32N6"), 3.0, -3.0, fp=(10, 10), lift=10, hero=True)
    sp = Bodies([box(12, 12, 0.5, "copper"), text("NPU", 1.6, "trace_dark", 0, 0, 0.5, h=0.02)])
    deck.mount("2.15", sp, 3.0, -3.0, fp=(12, 12), lift=17)
    for inst in m.instances[-1:]:
        inst.bodies = inst.bodies.at(0, 0, 1.2)
    deck.mount("2.4", chip(6, 6, 0.9, "qfn", mark="nRF52"), 17.0, 15.0, fp=(6, 6), hero=True)
    deck.mount("2.5", chip(6.0, 8.0, 0.8, "soic", mark="W25Q"), -10.0, 19.0, fp=(6, 8), hero=True)
    deck.mount("2.6", chip(6, 5, 0.8, "lga", mark="MODEL"), 4.0, 21.0, fp=(6, 5), hero=True)
    deck.mount("2.7", chip(3, 2, 0.6, "lga"), 18.0, 3.0, fp=(3, 2), hero=True)
    deck.mount("2.8", crystal(), -13.0, 8.5, fp=(3.2, 1.5))
    deck.mount("2.10", chip(2, 2, 1.0, "lga"), -5.0, -14.0, fp=(2, 2))
    deck.mount("2.12", lid_sensor(2, 2, 0.75), 8.0, -22.0, fp=(2, 2))
    deck.mount("2.17", lid_sensor(3.5, 2.65, 1.0), -6.0, -30.0, fp=(3.5, 2.65), hero=True)
    deck.mount("2.13", pin_header(), 0.0, 36.0, fp=(6.5, 3.5), lift=11, hero=True)

    # ---- radios under one shield can
    deck.mount("2.9", chip(5, 5, 0.9, "qfn", mark="15.4"), 30.0, 4.0, fp=(5, 5), lift=7, hero=True)
    ant = Bodies([box(8, 3, 1.3, "ceramic"), box(0.6, 3.02, 1.31, "tin", -3.7), box(0.6, 3.02, 1.31, "tin", 3.7)])
    deck.mount("2.9", ant, 41.0, 4.0, rz=90, fp=(8, 3))
    deck.mount("2.16", chip(4, 4, 0.9, "qfn", mark="LoRa"), 27.0, -12.0, fp=(4, 4), lift=7, hero=True)
    deck.occupy(28.0, -4.0, 14.6, 30.6)
    m.add("2.18", shield_can(14, 30, 2.0, mark="RF").at(28.0, -4.0, zt), "l2", lift=(0, 0, 20), hero=True)
    deck.mount("2.16", ufl(), 24.0, -23.0, fp=(2.6, 2.6), lift=7)
    a0, a1 = 10, 40
    strip = (extrude(Circle(49.9) - Circle(49.75), 5.0)
             & extrude(Pos(0, 0) * Circle(60) - Circle(1), 5.0))
    wedge = Rot(0, 0, (a0 + a1) / 2) * Pos(49.8, 0, 0) * Box(4, 27.0, 5.0, align=BOT)
    ant_flex = Bodies([Body(Pos(0, 0, 15.6) * (strip & wedge), "flex")])
    ant_flex.append(tube([(24.0, -23.0, zt + 1.85), (33.5, -24.6, zt + 2.4), (43.6, -15.0, zt + 2.9), (47.7, -4.0, zt + 2.9),
                          (48.9, 6.5, zt + 2.6)], 1.1, "coax"))
    c, s = math.cos(math.radians(25)), math.sin(math.radians(25))
    m.add("2.16", ant_flex, "l2", lift=(9 * c, 9 * s, 6))

    # ---- light sensor with pipe to the shell wall
    lx, ly, _ = polar(42.0, 200)
    als = Bodies([box(2, 2, 0.6, "ic_black"), box(1.2, 1.2, 0.2, "glass", 0, 0, 0.6)])
    deck.mount("2.11", als, lx, ly, rz=200, fp=(2, 2), hero=True)
    pipe = Rot(0, 0, 200) * Pos((43.2 + 51.9) / 2, 0, 17.6) * Rot(0, 90, 0) * Cylinder(1.0, 51.9 - 43.2)
    m.add("2.11", Bodies([Body(pipe, "clear")]), "l2", lift=(-10 * math.cos(math.radians(20)), -10 * math.sin(math.radians(20)), 9))

    # ---- flex sockets
    for k, a in FLEX_DEG.items():
        x, y, _ = polar(R_FPC, a)
        deck.mount("2.19", fpc_connector(), x, y, rz=a - 90, fp=(12, 3), lift=7, hero=(k == "ui"))

    # ---- regulators and passives
    induct = Bodies()
    for (x, y) in ((-14, -9), (-17, -22), (13, -12), (-2, 10), (-22, 24), (14, 28)):
        induct += inductor().at(x, y, zt)
        deck.occupy(x, y, 3, 3, who="inductor")
    m.add("2.14", induct, "l2", lift=(0, 0, 8))
    board += deck.test_points(28, 43.3, 1.0)
    deck.passives("2.14", 60, 5)
    deck.passives("2.14", 14, 6, side="bot", rmax=36)

    # ---- board print
    for s_, x, y, rz in (("LOGIC-01  REV C", 0, -39.5, 0), ("U1", -31, 9.5, 0), ("U2", 3, 5.2, 0), ("U3", 17, 19.8, 0),
                         ("U4", -10, 24.6, 0), ("U5", 4, 25.2, 0), ("J1  SWD", 0, 32.6, 0), ("Y1", -13, 10.6, 0),
                         ("MIC", -6, -27.4, 0), ("ANT", 37.6, 9.6, 0)):
        board.append(text(s_, 1.25, "silk", x, y, zt, rz=rz))
    board += bus_traces(3, zt, 26, "trace_dark", lambda x, y: x * x + y * y < 41.5 ** 2, span=16)
    m.add("2.1", board, "l2", hero=True)
