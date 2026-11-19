"""Layer 5: interface parts under the top window. Display, light ring, touch and sound."""
from .. import params as P
from ..core import Bodies, Body, polar
from ..helpers import box, cyl, led, radial_plane, ribbon, ring, text
from .l2_logic import FLEX_DEG

L = "L5 Interface"
Z = P.Z_TOP_IN                    # underside of the window = 74


def build(m):
    d = m.define
    d("5.4", "E-paper display", "CORE", "Shows the answer without a phone and uses almost no power", L,
      ref="1.54 inch e-paper module", dims="31.8 x 37.3 x 1.0, active 27.5 x 27.5")
    d("5.5", "RGB light ring", "CORE", "Green, amber or red at a glance", L,
      dims="DIA 80 ring, 12 LEDs, frosted diffuser")
    d("5.6", "Capacitive touch button", "CORE", "Tap to wake, or to tell the pod a new food was added", L,
      dims="DIA 14 x 0.2 copper pad")
    d("5.7", "Piezo buzzer", "CORE", "Sounds the use-today alert", L, dims="DIA 9 x 1.8 brass disc")
    d("5.13", "Interface flex", "CORE", "Ribbon that carries the display, light ring and touch signals down to Layer 2", L,
      dims="10 wide x 0.2 thick")

    # ---- e-paper, face up under the smoke window (connector tail at +y)
    ez = Z - 1.1
    ep = Bodies([box(31.8, 37.3, 1.0, "frost"), box(27.5, 27.5, 0.02, "epaper", 0, -4.9, 1.0, solid=False),
                 box(10.0, 1.2, 0.05, "ic_black", 0, 14.4, 1.0, solid=False), box(8.0, 18.5, 0.15, "flex", 0, 27.6, 0.45)])
    ay = -4.9
    ep.append(text("CHICKEN", 4.6, "ink", 0, ay + 7.0, 1.02, h=0.02))
    ep.append(text("2 DAYS LEFT", 2.9, "ink", 0, ay + 1.2, 1.02, h=0.02))
    for i in range(7):
        x = -10.2 + i * 3.4
        if i < 2:
            ep.append(box(2.8, 2.4, 0.02, "ink", x, ay - 5.2, 1.02, solid=False))
        else:
            ep.append(box(2.8, 0.25, 0.02, "ink", x, ay - 5.2 + 0.05, 1.02, solid=False))
            ep.append(box(2.8, 0.25, 0.02, "ink", x, ay - 5.2 + 2.2, 1.02, solid=False))
            ep.append(box(0.25, 2.4, 0.02, "ink", x - 1.28, ay - 5.2, 1.02, solid=False))
            ep.append(box(0.25, 2.4, 0.02, "ink", x + 1.28, ay - 5.2, 1.02, solid=False))
    ep.append(text("3.4 C   62% RH   STORED 5 d", 1.35, "ink", 0, ay - 9.6, 1.02, h=0.02))
    ep.append(text("USE BY SMELL, NOT BY DATE", 1.1, "ink", 0, ay + 11.6, 1.02, h=0.02))
    m.add("5.4", ep.at(0, 2.0, ez), "l5", hero=True)

    # ---- touch pad and buzzer, bonded to the window underside
    pad = Bodies([cyl(7.0, 0.2, "copper"), box(2.0, 3.6, 0.1, "flex", 0, -8.6, 0.05),
                  ring(7.0, 6.2, 0.02, "gold", z=-0.02, solid=False)])
    m.add("5.6", pad.at(0, -29.0, Z - 0.2), "l5", hero=True)
    buz = Bodies([cyl(4.5, 0.3, "brass", z=1.5), ring(4.5, 3.9, 1.5, "brass"), cyl(3.0, 0.2, "ceramic", z=1.3)])
    m.add("5.7", buz.at(-27.0, 10.0, Z - 1.8), "l5", hero=True)

    # ---- light ring: flex with 12 LEDs, and the frosted diffuser set into the top shell
    strip = Bodies([ring(41.5, 38.5, 0.3, "pcb_black", z=Z - 1.0)])
    for i in range(12):
        a = 15 + i * 30
        x, y, _ = polar(40.0, a)
        strip += Bodies([box(2.0, 2.0, 0.3, "ceramic"), box(1.5, 1.5, 0.4, "led_glow", 0, 0, 0.3)]).at(x, y, Z - 0.7, rz=a)
    m.add("5.5", strip, "l5", hero=True)
    m.add("5.5", Bodies([ring(42.5, 39.0, 2.0, "diffuser", z=Z)]), "top", lift=(0, 0, 8))

    a = FLEX_DEG["ui"]
    flex = ribbon([(41.0, Z - 1.15), (46.0, Z - 1.15), (46.0, 71.4), (47.5, 69.6), (47.5, 17.95), (42.7, 17.95)],
                  10.0, radial_plane(a), rad=0.8)
    m.add("5.13", Bodies([flex]), "l5", hero=True)
