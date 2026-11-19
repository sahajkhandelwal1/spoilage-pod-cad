"""Layer 4: optical deck. Reads the dye card from above and looks out at the food through the side window."""
import math

from build123d import Box, Circle, Cylinder, Pos, Rot, extrude

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import (BOT, Deck, box, bus_traces, chip, cyl, disc_board, dome_led, fpc_connector, led, metal_can,
                       radial_plane, ribbon, ring, screw, text)
from .l2_logic import FLEX_DEG

L = "L4 Optical"
ZT = P.Z_OPT + P.T_OPT            # deck top = 69.8
BAR_Y = -41.8                     # outward-looking sensor bar (vertical board at the front window)
BAR_Z = (58.6, 68.0)


def out_face(bodies, x, z):
    """Mount a part on the outward (-y) face of the sensor bar: local +z points out of the pod."""
    return bodies.moved(Pos(x, BAR_Y - 0.5, z) * Rot(90, 0, 0))


def build(m):
    d = m.define
    d("4.1", "Optical deck plate", "CORE", "Matte black board that carries the optics above the sensing chamber", L,
      dims="DIA 91 x 1.6, centre window DIA 24")
    d("4.3", "Micro camera", "EXTENDED", "Photographs the dye card to read its colours", L, ref="OV2640 module",
      dims="8 x 8 x 6")
    d("4.4", "White LED ring", "EXTENDED", "Fixed lighting so colour readings are repeatable", L,
      dims="2 x 1.25 x 0.7, x6 at radius 10")
    d("4.6", "Multispectral light sensor", "EXTENDED", "Reads colour in narrow bands the camera cannot separate", L,
      ref="ams AS7341 (11 channels)", dims="3.1 x 2.0 x 1.0")
    d("4.7", "Near-infrared emitters", "EXTENDED", "Near-infrared light for the spectral sensor", L,
      dims="3 x 3 x 1.5, x2")
    d("4.8", "Thermal camera array", "EXTENDED", "Maps the temperature of the food and finds warm spots in the drawer", L,
      ref="Melexis MLX90640 (32 x 24 pixels)", dims="DIA 9 x 8")
    d("4.9", "Time-of-flight distance sensor", "EXTENDED", "Estimates how full the drawer or bin is", L,
      ref="ST VL53L4CD", dims="4.4 x 2.4 x 1.0")
    d("4.11", "Mini spectrometer", "FRONTIER", "Full spectrum of the dye card, far finer than a colour camera", L,
      ref="Hamamatsu C14384MA class", dims="11.5 x 4 x 3.1")
    d("4.12", "Outward camera", "FRONTIER", "Looks at the food itself for visible mould and browning", L,
      ref="OV2640 module", dims="8 x 8 x 6")
    d("4.13", "60 GHz radar", "FRONTIER", "Senses drawer contents and motion in the dark, through packaging", L,
      ref="Infineon BGT60TR13C (antenna in package)", dims="6.5 x 5 x 0.9")
    d("4.14", "UV-A fluorescence LEDs", "FRONTIER", "365 nm light makes spoilage by-products fluoresce for the camera", L,
      dims="1.6 x 1.6 x 0.7, x2")
    d("4.15", "Camera ring board", "EXTENDED", "Small board that holds the camera, LED ring and spectral sensor on axis", L,
      dims="DIA 28 x 0.8")
    d("4.16", "Front sensor bar", "EXTENDED", "Vertical board that points the outward sensors through the side window", L,
      dims="34 x 9.4 x 1")
    d("4.17", "Optical flex and image processor", "EXTENDED", "Image signal processor, LED driver and the ribbon to Layer 2",
      L, dims="4 x 4 x 0.8")
    d("4.18", "Deck screws", "CORE", "M2 screws that clamp the deck stack to the standoffs", L, dims="M2 x 4")

    deck = Deck(m, "l4", ZT, P.Z_OPT, P.R_DECK, name="optical deck")
    holes = [(*polar(P.R_POST, a)[:2], 2.2) for a in P.POST_ANGLES]
    plate = Bodies([Body(Pos(0, 0, P.Z_OPT) * disc_board(P.R_DECK, P.T_OPT, holes, [Circle(12.0)]), "pcb_black")])
    plate.append(ring(12.6, 12.0, 0.03, "gold", z=ZT, solid=False))
    deck.occupy(0, 0, 25, 25)
    deck.occupy(0, 0, 29, 29, side="bot")
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        deck.occupy(x, y, 5.4, 5.4)
        deck.occupy(x, y, 5.4, 5.4, side="bot")
        m.add("4.18", screw(3.4).flip().at(x, y, ZT + 1.3), "l4", lift=(0, 0, 14), check=False)

    # ---- camera head: ring board under the window, camera on top, LEDs and spectral sensor underneath
    zr = P.Z_OPT - 0.8
    ringb = Bodies([Body(Pos(0, 0, zr) * extrude(Circle(14.0) - Circle(3.3), 0.8), "pcb_black"),
                    ring(14.0, 13.5, 0.03, "gold", z=zr - 0.03, solid=False)])
    m.add("4.15", ringb, "l4", lift=(0, 0, -6), hero=True)
    cam = Bodies([box(8, 8, 3.5, "ic_black", 0, 0, P.Z_OPT), cyl(3.0, 1.7, "steel_dark", z=P.Z_OPT - 1.7),
                  cyl(2.0, 0.05, "lens", z=P.Z_OPT - 1.75, solid=False), box(5, 9, 0.15, "flex", 0, 8.4, ZT + 0.02),
                  box(5.5, 2.4, 1.0, "connector", 0, 14.4, ZT)])
    deck.occupy(0, 14.4, 5.5, 2.6)
    m.add("4.3", cam, "l4", lift=(0, 0, 10), hero=True)
    for i in range(6):
        a = 30 + i * 60
        x, y, _ = polar(10.0, a)
        m.add("4.4", led().flip().at(x, y, zr, rz=a + 90), "l4", lift=(0, 0, -13), hero=(i == 3))
    m.add("4.6", Bodies([box(3.1, 2.0, 0.6, "ic_black"), box(2.3, 1.4, 0.4, "glass", 0, 0, 0.6)]).flip().at(6.6, 0, zr, rz=90),
          "l4", lift=(0, 0, -13), hero=True)
    for i, x in enumerate((-18.0, 18.0)):
        deck.mount("4.7", dome_led(), x, 0.0, fp=(3, 3), side="bot", lift=-9, hero=(i == 0))

    # ---- deck-top parts
    spec = Bodies([box(11.5, 4.0, 2.6, "ic_black"), box(10.6, 3.2, 0.5, "gold", 0, 0, 2.6), box(4.0, 0.5, 0.04, "lens", -2.0, 0, 3.1, solid=False)])
    deck.mount("4.11", spec, 0.0, -19.6, fp=(11.5, 4.0), hero=True)
    deck.mount("4.17", chip(4, 4, 0.8, "qfn", mark="ISP"), 22.0, -14.0, fp=(4, 4), hero=True)
    deck.mount("4.17", chip(3, 3, 0.8, "qfn"), -22.0, -12.0, fp=(3, 3))
    deck.mount("4.17", chip(5, 5, 0.9, "bga"), -24.0, 12.0, fp=(5, 5))
    a = FLEX_DEG["optical"]
    x, y, _ = polar(41.5, a)
    deck.mount("2.19", fpc_connector(), x, y, rz=a + 90, fp=(12, 3), lift=7)
    flex = ribbon([(43.2, ZT + 0.6), (47.5, ZT + 0.6), (47.5, 17.95), (42.7, 17.95)], 10.0, radial_plane(a), rad=1.4)
    m.add("4.17", Bodies([flex]), "l4", lift=(0, 0, 0), hero=False)
    deck.passives("4.17", 26, 41, rmax=40)
    deck.passives("4.17", 10, 42, side="bot", rmax=36, inside=lambda x, y: y > -30)

    # ---- outward-looking sensor bar at the front window
    bar_h = BAR_Z[1] - BAR_Z[0]
    bar = Bodies([box(34.0, 1.0, bar_h, "pcb_black", 0, BAR_Y, BAR_Z[0]),
                  box(12.0, 2.2, 1.7, "connector", 0, BAR_Y + 1.6, P.Z_OPT - 1.75)])
    deck.occupy(0, BAR_Y + 1.6, 13, 3, side="bot")
    m.add("4.16", bar, "l4", lift=(0, -8, -4), hero=True)
    lift_out = (0, -22, -4)
    zc = (BAR_Z[0] + BAR_Z[1]) / 2 - 0.4
    m.add("4.8", out_face(metal_can(9, 8, "window"), 0, zc), "l4", lift=lift_out, hero=True)
    ocam = Bodies([box(8, 8, 3.5, "ic_black"), cyl(3.0, 2.5, "steel_dark", z=3.5), cyl(2.0, 0.05, "lens", z=6.0, solid=False)])
    m.add("4.12", out_face(ocam, -11.5, zc), "l4", lift=lift_out, hero=True)
    tof = Bodies([box(4.4, 2.4, 1.0, "ic_black"), box(1.2, 1.4, 0.04, "lens", -1.2, 0, 1.0, solid=False),
                  box(1.2, 1.4, 0.04, "lens", 1.2, 0, 1.0, solid=False)])
    m.add("4.9", out_face(tof, 9.5, 65.4), "l4", lift=lift_out, hero=True)
    radar = Bodies([box(6.5, 5.0, 0.9, "ic_black")] +
                   [box(1.1, 1.1, 0.04, "gold", -2.0 + i * 1.6, 1.2 if i < 3 else -1.2, 0.9, solid=False) for i in (0, 1, 2)] +
                   [box(1.1, 1.1, 0.04, "gold", -0.4, -1.2, 0.9, solid=False)])
    m.add("4.13", out_face(radar, 9.2, 61.0), "l4", lift=lift_out, hero=True)
    for i, z in enumerate((60.6, 65.0)):
        uva = Bodies([box(1.6, 1.6, 0.4, "ceramic"), box(1.1, 1.1, 0.3, "uv_window", 0, 0, 0.4)])
        m.add("4.14", out_face(uva, 15.3, z), "l4", lift=lift_out, hero=(i == 0))

    # ---- print and copper
    for s_, x, y in (("OPTICS-01  REV A", 0, 40.0), ("CAM", 9.5, 14.4), ("SPEC", 0, -23.4)):
        plate.append(text(s_, 1.25, "silk", x, y, ZT))
    plate += deck.test_points(32, 43.4, 0.9)
    plate += bus_traces(29, ZT, 16, "trace_dark", lambda x, y: 14.5 ** 2 < x * x + y * y < 40 ** 2, span=12)
    m.add("4.1", plate, "l4", hero=True)
