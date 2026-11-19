"""Layer 3A: pneumatics deck. Moves a measured air sample from the intake to the sensing chamber.

Air path: intake ring -> membrane -> dust mesh -> selector valve -> (carbon scrubber | bypass)
-> dryer coil -> preconcentrator -> micro-GC column -> sensing chamber -> flow sensor -> blower
-> scrub valve -> (exhaust | ethylene absorber).
"""
import math

from build123d import Box, Circle, Cylinder, FilletPolyline, Polyline, Pos, Rot, extrude, sweep

from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import (BOT, barb, box, chip, cyl, disc_board, hcyl, helix_tube, hex_standoff, ring, saddle, text, tube,
                       vbarb)

L = "L3A Pneumatics"
ZT = P.Z_MANI + P.T_MANI          # manifold top = 29
ZC = P.Z_MANI + P.T_MANI / 2      # channel centre plane = 26
LIFT = 13.0                       # everything plumbed lifts together so the tubing stays connected

IN_DEG, OUT_DEG = 205, 332        # chamber wall ports
PORT_Z = 51.0
MEMBRANE = (-36.0, 8.0)
CHANNELS = {
    "C1": [(-36, 8), (-37, -10), (-30, -22), (-22, -32)],
    "C2": [(-10, -23.5), (-10, 3), (12, 5.5), (23, 9.5)],
    "C3": [(35.3, -24.5), (2, -8)],
    "C4": [(-4, 21.5), (-1.5, 46.5)],
    "C5": [(23, 9.5), (37.4, 17)],
}
FITTINGS = {"F1": (-22, -32), "F2": (-10, -23.5), "F3": (35.3, -24.5), "F4": (23, 9.5), "F5": (-4, 21.5),
            "F6": (37.4, 17)}
PORTS = list(FITTINGS.values()) + [MEMBRANE, (2, -8)]


def _channel(pts, r):
    p3 = [(x, y, ZC) for x, y in pts]
    path = FilletPolyline(*p3, radius=3.0) if len(p3) > 2 else Polyline(*p3)
    return sweep((path ^ 0) * Circle(r), path)


def _valve(body_len, coil_len, r, cap=1.0):
    """3-way micro solenoid lying along x, centred on its length, axis at local z = 0."""
    total = body_len + coil_len + cap
    x0 = -total / 2
    out = Bodies([hcyl(r - 0.2, body_len, "brass", x0 + body_len / 2), hcyl(r, coil_len, "ic_black", x0 + body_len + coil_len / 2),
                  hcyl(r - 0.9, cap, "brass", x0 + body_len + coil_len + cap / 2)])
    out.append(hcyl(r + 0.02, coil_len * 0.5, "ec_white", x0 + body_len + coil_len / 2, solid=False))   # rating label
    out += barb().moved(Rot(0, 0, 180)).at(x0, 0, 0)
    out += barb().at(x0 + total, 0, 0)
    out += barb().moved(Rot(0, 0, 90)).at(x0 + body_len * 0.55, r - 0.2, 0)
    return out, x0, total


def _cartridge(length, r, fill, cap=2.0):
    """Clear tube packed with granules, mint end caps, a barb each end. Along x, axis at z = 0."""
    out = Bodies([hcyl(r, length - 2 * cap, "glass"), hcyl(r - 0.8, length - 2 * cap - 0.4, fill, solid=False)])
    for s in (-1, 1):
        out.append(hcyl(r + 0.2, cap, "mint", s * (length / 2 - cap / 2)))
        out += barb().moved(Rot(0, 0, 0 if s > 0 else 180)).at(s * length / 2, 0, 0)
    return out


def build(m):
    d = m.define
    d("3.1", "Chamber manifold", "CORE", "Sealed 3 mm air channels so every sensor sees the same air sample", L,
      dims="DIA 91 x 6, clear")
    d("3.2", "Intake membrane", "CORE", "ePTFE: water-repellent but lets gas through; keeps liquid and condensation out",
      L, ref="ePTFE disc in a mint holder", dims="DIA 12 x 0.3")
    d("3.3", "Dust mesh", "CORE", "Keeps particles off the sensors", L, ref="stainless mesh", dims="DIA 11 x 0.2")
    d("3.4", "Selector valve (3-way micro solenoid)", "EXTENDED", "Switches between food air and clean reference air", L,
      dims="DIA 7 x 28, three barbed ports")
    d("3.5", "Zero-air scrubber cartridge", "EXTENDED",
      "Activated carbon makes clean reference air so the pod can re-zero itself and cancel sensor drift", L,
      dims="DIA 14 x 22")
    d("3.6", "Preconcentrator", "EXTENDED",
      "Traps faint gases over minutes, then releases them as one stronger pulse so early spoilage shows sooner", L,
      dims="DIA 6 x 25 glass tube, gold heater coil")
    d("3.7", "Piezo micro blower", "CORE", "Silent pump that draws the air sample through", L, ref="Murata MZB1001T02",
      dims="20 x 20 x 1.85")
    d("3.23", "Manifold fittings and silicone tubing", "CORE", "Barbed ports and tubing that link the deck together", L,
      dims="2.6 mm tube")
    d("3.24", "Scrub valve", "FRONTIER", "Sends exhaust air through the ethylene absorber when fruit is ripening too fast",
      L, dims="DIA 6 x 18")
    d("3.25", "Ethylene absorber cartridge", "FRONTIER",
      "Permanganate beads strip the ripening gas from the drawer: a physical actuator for the closed loop", L,
      dims="DIA 12 x 20")
    d("3.26", "Nafion dryer coil", "FRONTIER", "Strips water vapour that would confuse the metal-oxide sensors", L,
      ref="Perma Pure Nafion tubing", dims="DIA 13.5 x 11 coil")
    d("3.27", "Peltier cold trap and heatsink", "FRONTIER",
      "Chills the preconcentrator to catch more volatiles before the heater flashes them off", L,
      ref="8 x 8 mm thermoelectric cooler", dims="8 x 8 x 2.5; sink 10 x 6 x 10")
    d("3.28", "Micro gas-chromatography column", "FRONTIER",
      "Etched serpentine separates gases in time, so overlapping smells can be told apart", L,
      ref="MEMS silicon-glass GC column", dims="20 x 20 x 1")
    d("3.29", "FAIMS ion-mobility chip", "FRONTIER", "Separates gas ions by mobility: a second chemical-separation axis", L,
      ref="Owlstone class FAIMS", dims="12 x 12 x 2")
    d("3.30", "Mass flow sensor", "FRONTIER", "Measures the exact air volume of each sample", L,
      ref="Sensirion SDP3x class", dims="5 x 8 x 5")
    d("3.31", "Pneumatics driver board", "EXTENDED", "Drives the valves, heater, cooler and blower", L, dims="20 x 7 x 1")
    d("3.32", "Condensation comb electrode", "FRONTIER", "Detects moisture in the intake before it reaches the membrane", L,
      dims="8 x 8 x 0.2")

    # ------------------------------------------------------------ manifold
    holes = [(*polar(P.R_POST, a)[:2], 2.2) for a in P.POST_ANGLES]
    block = Pos(0, 0, P.Z_MANI) * disc_board(P.R_DECK, P.T_MANI, holes)
    cuts = [_channel(pts, 1.5) for pts in CHANNELS.values()]
    cuts += [Pos(x, y, ZC) * Cylinder(1.5, P.T_MANI / 2 + 0.1, align=BOT) for (x, y) in PORTS]
    cuts.append(Pos(*MEMBRANE, ZT - 0.5) * Cylinder(5.6, 0.6, align=BOT))
    block = block - cuts
    mani = Bodies([Body(block, "acrylic")])
    for pts in CHANNELS.values():
        mani.append(Body(_channel(pts, 1.25), "air", False))
    mani.append(text("MANIFOLD-01", 1.6, "silk_dark", 0, -40.5, ZT))
    m.add("3.1", mani, "l3a", hero=True)
    for a in P.POST_ANGLES:
        x, y, _ = polar(P.R_POST, a)
        m.add("M.3", hex_standoff(P.Z_DB - ZT).at(x, y, ZT), "l3a", lift=(0, 0, 5))

    def add(pid, bodies, hero=False, lift=LIFT, check=True):
        return m.add(pid, bodies, "l3a", lift=(0, 0, lift), hero=hero, check=check)

    # ------------------------------------------------------------ intake stack
    mx, my = MEMBRANE
    add("3.3", Bodies([cyl(5.4, 0.2, "steel_dark")] +
                      [box(10.2, 0.12, 0.05, "steel", 0, i * 1.1, 0.2, solid=False) for i in range(-4, 5)] +
                      [box(0.12, 10.2, 0.05, "steel", i * 1.1, 0, 0.2, solid=False) for i in range(-4, 5)]
                      ).at(mx, my, ZT - 0.3), hero=True, lift=LIFT + 4)
    add("3.2", Bodies([ring(8.0, 5.5, 1.4, "mint")]).at(mx, my, ZT), lift=LIFT)
    add("3.2", Bodies([cyl(6.0, 0.3, "ceramic")]).at(mx, my, ZT + 1.4), hero=True, lift=LIFT + 9)
    clamp = Bodies([ring(8.0, 5.0, 1.2, "mint")] + [cyl(0.7, 0.4, "steel", *polar(6.6, a)[:2], 1.2) for a in (30, 150, 270)])
    add("3.2", clamp.at(mx, my, ZT + 1.7), lift=LIFT + 15)

    # ------------------------------------------------------------ selector valve V1 (front)
    v1, x0, tot = _valve(11, 16, 3.5)
    v1c = (-2.0, -32.0, ZT + 0.6 + 3.5)
    add("3.4", v1.at(*v1c) + saddle(3.5, 4.1).at(-13, -32, ZT) + saddle(3.5, 4.1).at(7, -32, ZT), hero=True)

    # ------------------------------------------------------------ scrubber (right front), axis along y
    sc = (23.0, -8.0, ZT + 0.6 + 7.0)
    add("3.5", _cartridge(22, 7.0, "carbon").at(*sc, rz=90) + saddle(7.0, 7.6, along="y").at(23, -14, ZT)
        + saddle(7.0, 7.6, along="y").at(23, -2, ZT), hero=True)

    # ------------------------------------------------------------ Nafion dryer coil (right)
    nx, ny = 32.0, 17.0
    coil = Bodies([cyl(3.9, 12.0, "frost", nx, ny, ZT), cyl(4.6, 0.8, "mint", nx, ny, ZT + 12.0),
                   helix_tube(5.4, 3.0, 10.5, 2.6, "nafion", nx, ny, ZT + 1.5)])
    add("3.26", coil, hero=True)

    # ------------------------------------------------------------ preconcentrator + cold trap (back left)
    pc = (-8.0, 14.0, ZT + 1.0 + 3.0)
    pre = Bodies([hcyl(3.0, 25.0, "glass"), hcyl(2.2, 17.0, "ferrite", solid=False)])
    heater = Rot(0, 90, 0) * Pos(0, 0, -8.0) * helix_tube(3.25, 1.45, 16.0, 0.45, "gold").shape
    pre.append(Body(heater, "gold", False))
    pre += barb().moved(Rot(0, 0, 180)).at(-12.5, 0, 0) + barb().at(12.5, 0, 0)
    add("3.6", pre.at(*pc) + saddle(3.0, 4.0).at(-19.5, 14, ZT) + saddle(3.0, 4.0).at(3.0, 14, ZT), hero=True)
    tec = Bodies([box(8, 0.6, 8, "tec", 0, -0.95, 0), box(7.2, 1.3, 7.2, "steel_dark", 0, 0, 0.4), box(8, 0.6, 8, "tec", 0, 0.95, 0)])
    sink = Bodies([box(10, 1.5, 10, "heatsink", 0, 2.0, 0)])
    for i in range(4):
        for j in range(4):
            sink.append(box(1.3, 4.5, 1.3, "heatsink", -3.6 + i * 2.4, 5.0, 0.75 + j * 2.4))
    cold = (tec + sink).at(-13.0, 18.25, ZT + 0.2)
    for mat, dz in (("wire_red", 0.0), ("wire_black", 1.1)):
        cold.append(tube([(-9.0, 18.3, ZT + 6.4 + dz), (-5.0, 19.2, ZT + 9.6), (1.5, 16.5, ZT + 9.4), (4.5, 9.2, ZT + 4.0),
                          (4.5 + dz, 7.5, ZT + 1.3)], 0.5, mat))
    add("3.27", cold, hero=True, check=False)

    # ------------------------------------------------------------ micro-GC column chip (left)
    gx, gy = -20.0, -10.0
    gc = Bodies([box(20, 20, 0.55, "silicon"), box(20, 20, 0.45, "glass", 0, 0, 0.55)])
    for i in range(15):                      # etched serpentine
        yy = -7.7 + i * 1.1
        gc.append(box(15.4, 0.42, 0.05, "gold", 0, yy, 0.55, solid=False))
        if i < 14:
            gc.append(box(0.42, 1.52, 0.05, "gold", 7.7 if i % 2 == 0 else -7.7, yy + 0.55, 0.55, solid=False))
    gc += vbarb(2.5, 2.2).at(7, 7, 1.0) + vbarb(2.5, 2.2).at(-7, -7, 1.0)
    gc.append(text("uGC-2m", 1.3, "silk", 4.5, -8.6, 1.0))
    add("3.28", gc.at(gx, gy, ZT), hero=True)

    # ------------------------------------------------------------ blower (centre)
    bl = Bodies([box(20, 20, 0.25, "ferrite"), Body(Pos(0, 0, 0.25) * extrude(Circle(9.6), 1.6) + Pos(0, 0, 0.25) * Box(20, 20, 0.9, align=BOT), "tin"),
                 cyl(1.6, 1.4, "tin", 0, 0, 1.85), cyl(0.8, 0.03, "ink", 0, 0, 3.25, solid=False),
                 box(3.0, 3.4, 0.15, "flex", 0, 11.3, 0.3)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            bl.append(cyl(0.7, 0.03, "steel_dark", sx * 8.4, sy * 8.4, 1.15, solid=False))
    add("3.7", bl.at(2.0, -8.0, ZT), hero=True)

    # ------------------------------------------------------------ flow sensor (right front)
    fs = Bodies([box(5, 8, 5, "ic_black"), box(4.2, 5.0, 0.05, "ic_mark", 0, 0.8, 5.0, solid=False)])
    fs += barb().moved(Rot(0, 0, -90)).at(-1.2, -4.0, 2.7) + barb().moved(Rot(0, 0, -90)).at(1.2, -4.0, 2.7)
    add("3.30", fs.at(36.5, -12.0, ZT), hero=True)

    # ------------------------------------------------------------ scrub valve V2 + ethylene absorber (back)
    v2, x0b, totb = _valve(6, 11, 3.0)
    v2c = (7.0, 36.0, ZT + 0.6 + 3.0)
    add("3.24", v2.at(*v2c) + saddle(3.0, 3.6).at(11.5, 36, ZT), hero=True)
    ab = (9.0, 26.0, ZT + 0.6 + 6.0)
    add("3.25", _cartridge(20, 6.0, "permanganate").at(*ab) + saddle(6.0, 6.6).at(4.0, 26, ZT)
        + saddle(6.0, 6.6).at(14.0, 26, ZT), hero=True)

    # ------------------------------------------------------------ FAIMS, driver board, comb
    fa = Bodies([box(12, 12, 0.8, "pcb_blue"), box(8.4, 8.4, 0.5, "gold", 0, 0, 0.8), box(7.4, 7.4, 0.7, "ceramic", 0, 0, 1.3),
                 box(5.0, 5.0, 0.04, "lens", 0, 0, 2.0, solid=False), text("FAIMS", 1.2, "silk", 0, -5.2, 0.8)])
    add("3.29", fa.at(-12.0, 34.0, ZT), hero=True)
    dx, dy = 4.0, 6.5
    drv = Bodies([box(20, 7, 1.0, "pcb_green")])
    for i, xx in enumerate((-7.5, -4.5, -1.5)):
        drv += chip(1.6, 2.6, 0.9, "lga").at(xx, 1.2, 1.0)
    drv += chip(3, 3, 0.8, "qfn").at(3.5, 0.6, 1.0)
    drv.append(box(4.0, 2.0, 1.4, "connector", 7.6, 0.5, 1.0))
    drv.append(text("PNEU-DRV", 1.0, "silk", -4.0, -2.3, 1.0))
    add("3.31", drv.at(dx, dy, ZT), hero=True, check=False)
    comb = Bodies([box(8, 8, 0.2, "flex")])
    for i in range(7):
        comb.append(box(6.0, 0.4, 0.04, "gold", -0.5 if i % 2 else 0.5, -3.0 + i * 1.0, 0.2, solid=False))
    comb.append(box(0.4, 7.0, 0.04, "gold", -3.6, 0, 0.2, solid=False))
    comb.append(box(0.4, 7.0, 0.04, "gold", 3.6, 0, 0.2, solid=False))
    add("3.32", comb.at(-40.0, -6.0, ZT), hero=True)

    # ------------------------------------------------------------ fittings and tubing
    plumb = Bodies()
    for (x, y) in FITTINGS.values():
        plumb += vbarb(3.0).at(x, y, ZT)
    rin, rout = polar(43.5, IN_DEG), polar(43.5, OUT_DEG)
    win, wout = polar(40.7, IN_DEG), polar(40.7, OUT_DEG)
    zv1, zsc, zab, zv2, zpc = v1c[2], sc[2], ab[2], v2c[2], pc[2]
    T = {}
    T["F1"] = ([(-22, -32, ZT + 2.2), (-22, -32, zv1), (-17.4, -32, zv1)], 1.4)
    T["A"] = [(13.4, -32, zv1), (19.5, -31.2, zv1 + 0.8), (22.6, -27.5, zsc - 1.0), (23, -20.4, zsc)]
    T["F2"] = ([(-10.95, -27.2, zv1), (-10.95, -23.5, zv1), (-10.0, -23.5, ZT + 2.2)], 1.2)
    T["B"] = ([(23, 4.4, zsc), (23, 9.5, zsc), (23, 9.5, ZT + 2.2)], 2.0)
    T["C"] = [(26.6, 17.0, ZT + 12.0), (24.4, 13.6, ZT + 10.6), (15.0, 13.2, ZT + 6.2), (6.0, 14.0, zpc)]
    T["E"] = [(-22.0, 14.0, zpc), (-26.5, 12.6, zpc + 0.6), (-27.6, 7.0, zpc + 2.2), (-22.0, 1.5, zpc + 3.4),
              (-14.5, -1.6, zpc + 3.2), (-13.0, -3.0, ZT + 3.0)]
    T["F"] = ([(-27, -17, ZT + 3.0), (-27, -17, ZT + 8.5), (rin[0], rin[1], ZT + 8.5), (rin[0], rin[1], PORT_Z),
               (win[0], win[1], PORT_Z)], 2.0)
    T["OUT"] = ([(wout[0], wout[1], PORT_Z), (rout[0], rout[1], PORT_Z), (rout[0], rout[1], ZT + 2.7),
                 (37.7, -17.6, ZT + 2.7)], 1.4)
    T["H"] = [(35.3, -17.6, ZT + 2.7), (35.3, -22.4, ZT + 3.0), (35.3, -24.5, ZT + 2.0)]
    T["G"] = ([(2, -8, ZT + 3.0), (2, -8, ZT + 11.0), (-6.6, 36, ZT + 11.0), (-6.6, 36, zv2), (-3.6, 36, zv2)], 1.5)
    T["EX"] = [(4.0, 41.0, zv2), (4.6, 44.5, zv2 + 0.6), (7.5, 47.6, zv2 + 1.8), (10.2, 48.5, P.Z_RING_TOP + 4.0)]
    T["I"] = [(17.4, 36.0, zv2), (22.5, 35.2, zv2 + 0.6), (24.6, 31.0, zab - 1.0), (20.9, 26.0, zab)]
    T["J"] = [(-2.9, 26.0, zab), (-5.7, 25.4, zab - 0.7), (-5.9, 23.0, zab - 2.6), (-4.0, 21.5, ZT + 2.2)]
    for k, v in T.items():
        if isinstance(v, tuple):
            plumb.append(tube(v[0], 2.6, "tube", rad=v[1]))
        else:
            plumb.append(tube(v, 2.6, "tube"))
    add("3.23", plumb, hero=True, check=False)

    # ------------------------------------------------------------ air path for the viewer animation
    def pts(v):
        return list(v[0]) if isinstance(v, tuple) else list(v)

    def chan(name, rev=False):
        p = [(x, y, ZC) for x, y in CHANNELS[name]]
        return p[::-1] if rev else p

    helix = [(nx + 5.4 * math.cos(t), ny + 5.4 * math.sin(t), ZT + 1.5 + 10.5 * t / (7 * math.pi))
             for t in [i * math.pi / 4 for i in range(29)]]
    swirl = [(22 * (1 - i / 26) * math.cos(math.radians(IN_DEG + i * 38)) + 0, 22 * (1 - i / 26) * math.sin(math.radians(IN_DEG + i * 38)),
              PORT_Z + 4 + i * 0.25) for i in range(0, 13)]
    swirl += [(26 * (i / 8) * math.cos(math.radians(OUT_DEG - 180 + i * 22.5)), 26 * (i / 8) * math.sin(math.radians(OUT_DEG - 180 + i * 22.5)),
               PORT_Z + 7 - i * 0.8) for i in range(1, 9)]
    path = [(-62, 15, 27.5), (-52, 12, 27.5), (-45, 9.5, 31.5), (mx, my, ZT + 6), (mx, my, ZT + 1)]
    path += chan("C1") + pts(T["F1"]) + [(-2, -32, zv1)] + pts(T["A"]) + [(23, -8, zsc)] + pts(T["B"]) + chan("C5")
    path += helix + pts(T["C"]) + [(-8, 14, zpc)] + pts(T["E"])
    path += [(-13 - 0.0, -3, ZT + 0.8)] + [(gx + (7 if i % 2 == 0 else -7), gy + 6 - i * 2.2, ZT + 0.8) for i in range(7)] + [(-27, -17, ZT + 0.8)]
    path += pts(T["F"]) + [(34 * math.cos(math.radians(IN_DEG)), 34 * math.sin(math.radians(IN_DEG)), PORT_Z + 1)] + swirl
    path += [(34 * math.cos(math.radians(OUT_DEG)), 34 * math.sin(math.radians(OUT_DEG)), PORT_Z)] + pts(T["OUT"])
    path += [(36.5, -12, ZT + 2.7)] + pts(T["H"]) + chan("C3") + pts(T["G"]) + [(4.0, 36, zv2)] + pts(T["EX"])
    path += [(11.3, 54, P.Z_RING_TOP + 4.0), (13.5, 64, P.Z_RING_TOP + 6.0)]
    m.air_path = [[round(c, 2) for c in p] for p in path]
