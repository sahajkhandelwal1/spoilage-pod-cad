"""Reusable makers for recurring features. Each returns Bodies in local coordinates:
origin at the centre of the part's mounting face, +z pointing away from the board."""
from __future__ import annotations

import math
import random

from build123d import (Align, Axis, Box, Circle, Compound, Cylinder, FilletPolyline, Helix, Plane,
                       Polyline, Pos, Rectangle, RectangleRounded, RegularPolygon, Rot, Sphere,
                       Spline, Text, Torus, chamfer, extrude, fillet, sweep, trace)

from .core import Bodies, Body

BOT = (Align.CENTER, Align.CENTER, Align.MIN)


# ------------------------------------------------------------------ primitives
def box(l, w, h, mat, x=0.0, y=0.0, z=0.0, rz=0.0, solid=True):
    return Body(Pos(x, y, z) * Rot(0, 0, rz) * Box(l, w, h, align=BOT), mat, solid)


def cyl(r, h, mat, x=0.0, y=0.0, z=0.0, solid=True):
    return Body(Pos(x, y, z) * Cylinder(r, h, align=BOT), mat, solid)


def ring(ro, ri, h, mat, x=0.0, y=0.0, z=0.0, solid=True):
    return Body(Pos(x, y, z) * extrude(Circle(ro) - Circle(ri), h), mat, solid)


def hcyl(r, length, mat, x=0.0, y=0.0, z=0.0, rz=0.0, solid=True):
    """Cylinder lying on its side, axis along local x (rotated by rz), centred at x,y,z."""
    return Body(Pos(x, y, z) * Rot(0, 0, rz) * Rot(0, 90, 0) * Cylinder(r, length), mat, solid)


def rbox(l, w, h, mat, rad, x=0.0, y=0.0, z=0.0, rz=0.0):
    """Box with rounded vertical edges."""
    return Body(Pos(x, y, z) * Rot(0, 0, rz) * extrude(RectangleRounded(l, w, rad), h), mat)


def text(s, size, mat, x=0.0, y=0.0, z=0.0, rz=0.0, h=0.03, font_style=None):
    """Raised print (silkscreen, laser marking, display content). Decoration only."""
    sk = Text(s, font_size=size, align=(Align.CENTER, Align.CENTER))
    return Body(Pos(x, y, z) * Rot(0, 0, rz) * extrude(sk, h), mat, False)


# ------------------------------------------------------------------ ICs
def chip(l, w, h, style="qfn", mat="ic_black", mark=None, pitch=0.5):
    """Generic IC. style: qfn (edge pads), soic (gull-wing legs on the long sides),
    bga (ball grid), lga (no visible leads)."""
    out = Bodies()
    z0 = 0.22 if style == "bga" else 0.0
    bl, bw = (l, w)
    if style == "soic":
        bw = w - 1.6  # legs take the rest of the footprint width
    body = Pos(0, 0, z0) * Box(bl, bw, h - z0, align=BOT)
    try:
        body = chamfer(body.edges().group_by(Axis.Z)[-1], min(0.08, h * 0.2))
    except Exception:
        pass
    out.append(Body(body, mat))
    if style == "qfn":
        for (n_len, along_x) in ((l, True), (w, False)):
            n = max(2, int((n_len - 0.6) / pitch))
            span = (n - 1) * pitch
            for i in range(n):
                t = -span / 2 + i * pitch
                for s in (-1, 1):
                    if along_x:
                        out.append(box(pitch * 0.5, 0.3, 0.1, "tin", t, s * (w / 2 - 0.1), 0))
                    else:
                        out.append(box(0.3, pitch * 0.5, 0.1, "tin", s * (l / 2 - 0.1), t, 0))
    elif style == "soic":
        n = max(3, int((l - 0.6) / 1.27) + 1)
        span = (n - 1) * 1.27
        for i in range(n):
            t = -span / 2 + i * 1.27
            for s in (-1, 1):
                out.append(box(0.42, 0.55, 0.18, "tin", t, s * (w / 2 - 0.28), 0))       # foot
                out.append(box(0.42, 0.3, h * 0.55, "tin", t, s * (bw / 2 + 0.15), 0))   # riser
    elif style == "bga":
        n = max(3, int((min(l, w) - 0.8) / 0.8))
        span = (n - 1) * 0.8
        for i in range(n):
            for j in range(n):
                out.append(cyl(0.22, z0, "tin", -span / 2 + i * 0.8, -span / 2 + j * 0.8, 0))
    d = max(0.12, min(bl, bw) * 0.07)
    out.append(Body(Pos(-bl / 2 + 2.5 * d, -bw / 2 + 2.5 * d, h) * Cylinder(d, 0.02, align=BOT),
                    "ic_mark", False))
    if mark:
        size = min(bl / (0.62 * max(len(mark), 4)), bw * 0.3)
        out.append(text(mark, size, "ic_mark", 0, 0, h, h=0.02))
    return out


def lid_sensor(l, w, h, pinhole=True, base="ceramic"):
    """Metal-lid MEMS sensor (BME688 / BMP390 style): substrate plus steel lid with a pinhole."""
    out = Bodies([box(l, w, h * 0.3, base)])
    lid = Pos(0, 0, h * 0.3) * Box(l - 0.2, w - 0.2, h * 0.7, align=BOT)
    try:
        lid = fillet(lid.edges().group_by(Axis.Z)[-1], min(0.12, h * 0.2))
    except Exception:
        pass
    out.append(Body(lid, "steel"))
    if pinhole:
        out.append(Body(Pos(l * 0.2, -w * 0.2, h) * Cylinder(min(l, w) * 0.09, 0.02, align=BOT),
                        "ink", False))
    return out


def metal_can(d, h, top="mesh", mat="steel"):
    """TO-39 style can with a flange and a mesh or window top."""
    out = Bodies([cyl(d / 2 + 0.5, 0.5, mat), cyl(d / 2, h - 0.5, mat, z=0.5)])
    if top == "mesh":
        out.append(cyl(d / 2 - 0.9, 0.05, "steel_dark", z=h, solid=False))
        for i in range(-2, 3):
            out.append(box(d - 2.2, 0.12, 0.08, "steel", 0, i * (d - 2.4) / 5.5, h, solid=False))
            out.append(box(0.12, d - 2.2, 0.08, "steel", i * (d - 2.4) / 5.5, 0, h, solid=False))
    elif top == "window":
        out.append(cyl(d / 2 - 1.2, 0.06, "lens", z=h, solid=False))
    return out


def shield_can(l, w, h, mark=None):
    """Stamped RF shield: thin steel box, open underneath, with a vent-hole grid."""
    shell = Box(l, w, h, align=BOT) - Pos(0, 0, -0.01) * Box(l - 0.4, w - 0.4, h - 0.2 + 0.01, align=BOT)
    nx, ny = max(1, int(l / 3.0)), max(1, int(w / 3.0))
    holes = [Pos(-(nx - 1) * 1.5 + i * 3.0, -(ny - 1) * 1.5 + j * 3.0, h - 0.5) * Cylinder(0.45, 1.0, align=BOT)
             for i in range(nx) for j in range(ny)]
    shell = shell - holes
    out = Bodies([Body(shell, "tin")])
    if mark:
        out.append(text(mark, 1.3, "steel_dark", 0, -w / 2 + 1.6, h, h=0.02))
    return out


def passive(kind="cap", rz=0.0, x=0.0, y=0.0):
    """0402 chip capacitor (tan) or resistor (black): body plus two tinned end caps."""
    mat = "cap_tan" if kind == "cap" else "res_black"
    hh = 0.5 if kind == "cap" else 0.35
    return Bodies([
        box(0.56, 0.5, hh, mat, 0, 0, 0),
        box(0.24, 0.52, hh + 0.01, "tin", -0.39, 0, 0),
        box(0.24, 0.52, hh + 0.01, "tin", 0.39, 0, 0),
    ]).at(x, y, 0, rz)


def inductor(s=3.0, h=1.5):
    body = Box(s, s, h, align=BOT)
    try:
        body = chamfer(body.edges().filter_by(Axis.Z), s * 0.12)
    except Exception:
        pass
    return Bodies([Body(body, "inductor"),
                   box(0.5, s * 0.8, 0.12, "tin", -s / 2 + 0.1, 0, 0),
                   box(0.5, s * 0.8, 0.12, "tin", s / 2 - 0.1, 0, 0),
                   Body(Pos(0, 0, h) * Cylinder(s * 0.28, 0.02, align=BOT), "ferrite", False)])


def crystal(l=3.2, w=1.5, h=0.9):
    can = Pos(0, 0, 0.15) * Box(l - 0.3, w - 0.2, h - 0.15, align=BOT)
    try:
        can = fillet(can.edges().filter_by(Axis.Z), 0.3)
    except Exception:
        pass
    return Bodies([box(l, w, 0.15, "ceramic"), Body(can, "steel")])


def led(l=2.0, w=1.25, h=0.7, lens="led_white"):
    return Bodies([box(l, w, h * 0.45, "ceramic"), box(l * 0.75, w * 0.8, h * 0.55, lens, 0, 0, h * 0.45)])


def dome_led(s=3.0, h=1.5, dome="nir_dome"):
    d = Pos(0, 0, h * 0.4) * (Sphere(s * 0.38) & Pos(0, 0, 0) * Box(s, s, s, align=BOT))
    return Bodies([box(s, s, h * 0.4, "ceramic"), Body(d, dome)])


# ------------------------------------------------------------------ connectors
def fpc_connector(w=12.0, d=3.0, h=1.2):
    return Bodies([box(w, d, h, "connector"),
                   box(w - 1.0, d * 0.4, h * 0.3, "connector_dark", 0, d * 0.25, h),
                   box(w - 1.5, 0.4, 0.15, "tin", 0, -d / 2 - 0.1, 0)])


def mezzanine(l=12.0, w=3.0, h=4.0):
    out = Bodies([box(l, w, h, "connector")])
    out.append(box(l - 1.6, w * 0.34, 0.05, "connector_dark", 0, 0, h, solid=False))
    n = int((l - 1.5) / 0.8)
    for i in range(n):
        t = -(n - 1) * 0.4 + i * 0.8
        for s in (-1, 1):
            out.append(box(0.3, 0.45, 0.2, "gold", t, s * (w / 2 + 0.12), 0))
    return out


def pin_header(nx=5, ny=2, pitch=1.27, h=4.0):
    l, w = nx * pitch + 0.15, ny * pitch + 0.96
    out = Bodies([box(l, w, 1.8, "connector_dark")])
    for i in range(nx):
        for j in range(ny):
            out.append(box(0.4, 0.4, h - 1.8, "gold", -(nx - 1) * pitch / 2 + i * pitch,
                           -(ny - 1) * pitch / 2 + j * pitch, 1.8))
    return out


def jst(l=5.0, w=4.5, h=3.5):
    shell = Box(l, w, h, align=BOT) - Pos(0, -0.6, 0.8) * Box(l - 1.2, w, h, align=BOT)
    return Bodies([Body(shell, "connector"), box(0.5, 2.0, 2.0, "gold", -1.0, 0.3, 0.8),
                   box(0.5, 2.0, 2.0, "gold", 1.0, 0.3, 0.8)])


def ufl():
    return Bodies([box(2.6, 2.6, 0.35, "ceramic"), ring(1.0, 0.75, 0.9, "gold", z=0.35), cyl(0.25, 0.9, "gold", z=0.35)])


# ------------------------------------------------------------------ fasteners
def hex_standoff(h, af=4.0):
    prism = extrude(RegularPolygon(af / 2 / math.cos(math.pi / 6), 6), h)
    prism = prism - Cylinder(1.0, h * 3)
    return Bodies([Body(prism, "brass")])


def screw(length=8.0, head_d=3.8, head_h=1.3, d=2.0):
    """Pan-head Torx machine screw, head at local z = 0 pointing down, shaft going +z."""
    head = Cylinder(head_d / 2, head_h, align=BOT)
    try:
        head = fillet(head.edges().group_by(Axis.Z)[0], head_h * 0.45)
    except Exception:
        pass
    star = extrude(RegularPolygon(head_d * 0.27, 6), head_h * 0.6)
    head = head - (Pos(0, 0, -0.01) * star)
    shaft = Pos(0, 0, head_h) * Cylinder(d / 2, length, align=BOT)
    rings = [Pos(0, 0, head_h + 0.6 + i * 0.4) * extrude(Circle(d / 2 + 0.08) - Circle(d / 2 - 0.02), 0.18)
             for i in range(int((length - 1.0) / 0.4))]
    return Bodies([Body(head, "steel"), Body(shaft, "steel"), Body(Compound(rings), "steel", False)])


def heat_insert(d=3.2, h=4.0):
    out = Bodies([Body(Cylinder(d / 2 - 0.15, h, align=BOT) - Cylinder(0.8, h * 3), "brass")])
    for z in (0.3, h * 0.55):
        out.append(ring(d / 2, d / 2 - 0.2, h * 0.3, "brass", z=z, solid=False))
    return out


# ------------------------------------------------------------------ paths
def tube(points, od, mat, rad=None, solid=True):
    """Round tube or wire through 3D points. rad given -> filleted polyline, else a spline."""
    pts = [tuple(p) for p in points]
    path = FilletPolyline(*pts, radius=rad) if rad else Spline(*pts)
    return Body(sweep((path ^ 0) * Circle(od / 2), path), mat, solid)


def ribbon(points2d, width, plane, mat="flex", thickness=0.2, rad=1.2):
    """Flat flex ribbon: a 2D centre-line in `plane`, extruded `width` along the plane normal."""
    pts = [tuple(p) for p in points2d]
    line = FilletPolyline(*pts, radius=rad) if rad and len(pts) > 2 else Polyline(*pts)
    face = trace(line, thickness)
    solid = extrude(face, width / 2, both=True)
    return Body(plane * solid, mat)


def radial_plane(deg):
    """Plane whose local x is the outward radial direction at `deg` and local y is world z."""
    a = math.radians(deg)
    return Plane(origin=(0, 0, 0), x_dir=(math.cos(a), math.sin(a), 0), z_dir=(math.sin(a), -math.cos(a), 0))


def helix_tube(radius, pitch, height, od, mat, x=0.0, y=0.0, z=0.0):
    path = Helix(pitch, height, radius)
    return Body(Pos(x, y, z) * sweep((path ^ 0) * Circle(od / 2), path), mat)


def barb(length=2.5, d=2.2, mat="brass"):
    """Hose barb along local +x from the origin."""
    out = Bodies([hcyl(d / 2 * 0.72, length, mat, length / 2, 0, 0)])
    for i in range(2):
        out.append(hcyl(d / 2, 0.5, mat, 0.9 + i * 0.9, 0, 0, solid=False))
    return out


def vbarb(h=3.0, d=2.4, mat="brass"):
    """Vertical hose barb / manifold fitting standing on local z = 0."""
    return Bodies([cyl(d / 2 + 0.6, 0.7, mat), cyl(d / 2 * 0.72, h - 0.7, mat, z=0.7),
                   cyl(d / 2, 0.45, mat, z=h * 0.55, solid=False)])


# ------------------------------------------------------------------ boards
def disc_board(radius, t, holes=(), cutouts=()):
    """Round PCB / plate with through holes [(x, y, dia)] and 2D cut-out sketches."""
    sk = Circle(radius)
    for c in cutouts:
        sk = sk - c
    for (x, y, d) in holes:
        sk = sk - Pos(x, y) * Circle(d / 2)
    return extrude(sk, t)


def bus_traces(seed, z, n_buses, mat, inside, span=14.0):
    """Decorative copper: bundles of parallel 45-degree routed traces with vias at the ends."""
    rng = random.Random(seed)
    solids, vias = [], []
    tries = 0
    done = 0
    while done < n_buses and tries < n_buses * 30:
        tries += 1
        k = rng.randint(3, 8)
        pitch, w = 0.5, 0.22
        ang = rng.choice([0, 90, 180, 270])
        turn = rng.choice([-45, 45])
        lens = [rng.uniform(2.5, span * 0.6), rng.uniform(1.5, span * 0.4), rng.uniform(2.5, span * 0.6)]
        dirs = [ang, ang + turn, ang]
        x0, y0 = rng.uniform(-45, 45), rng.uniform(-45, 45)
        polys = []
        ok = True
        for j in range(k):
            off = (j - (k - 1) / 2) * pitch
            # centre-line vertices
            base = [(x0, y0)]
            for d, L in zip(dirs, lens):
                bx, by = base[-1]
                base.append((bx + L * math.cos(math.radians(d)), by + L * math.sin(math.radians(d))))
            pts = []
            for i, (bx, by) in enumerate(base):
                d_prev = dirs[max(0, i - 1)]
                d_next = dirs[min(len(dirs) - 1, i)]
                n1 = (-math.sin(math.radians(d_prev)), math.cos(math.radians(d_prev)))
                n2 = (-math.sin(math.radians(d_next)), math.cos(math.radians(d_next)))
                den = 1 + n1[0] * n2[0] + n1[1] * n2[1]
                mx, my = (n1[0] + n2[0]) / den, (n1[1] + n2[1]) / den
                pts.append((bx + off * mx, by + off * my))
            if not all(inside(px, py) for px, py in pts):
                ok = False
                break
            polys.append(pts)
        if not ok:
            continue
        done += 1
        for pts in polys:
            for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                L = math.hypot(bx - ax, by - ay)
                a = math.degrees(math.atan2(by - ay, bx - ax))
                solids.append(Pos((ax + bx) / 2, (ay + by) / 2, z) * Rot(0, 0, a) * Box(L + w, w, 0.03, align=BOT))
            for (vx, vy) in (pts[0], pts[-1]):
                vias.append(Pos(vx, vy, z) * Cylinder(0.3, 0.04, align=BOT))
    out = Bodies()
    if solids:
        out.append(Body(Compound(solids), mat, False))
        out.append(Body(Compound(vias), "gold", False))
    return out


class Deck:
    """Tracks what is mounted on a board so later parts and the passive scatter avoid it."""

    def __init__(self, model, group, z_top, z_bot, radius, lift0=0.0, name=""):
        self.m, self.group = model, group
        self.z_top, self.z_bot, self.radius = z_top, z_bot, radius
        self.lift0 = lift0          # explode lift of the board itself; parts ride on top of it
        self.name = name or group
        self.keep = {"top": [], "bot": []}

    @staticmethod
    def _half(l, w, rz, margin):
        a = math.radians(rz)
        return (abs(l / 2 * math.cos(a)) + abs(w / 2 * math.sin(a)) + margin,
                abs(l / 2 * math.sin(a)) + abs(w / 2 * math.cos(a)) + margin)

    def occupy(self, x, y, l, w, rz=0.0, side="top", margin=0.35, who=""):
        hx, hy = self._half(l, w, rz, margin)
        if not self.free(x, y, hx - margin - 0.05, hy - margin - 0.05, side):
            print(f"  ! footprint overlap on {self.name} ({side}): {who} at ({x:.1f}, {y:.1f})")
        self.keep[side].append((x - hx, y - hy, x + hx, y + hy))

    def free(self, x, y, hx, hy, side="top"):
        for (x0, y0, x1, y1) in self.keep[side]:
            if x - hx < x1 and x + hx > x0 and y - hy < y1 and y + hy > y0:
                return False
        return True

    def mount(self, pid, bodies, x, y, rz=0.0, fp=None, side="top", lift=None, hero=False, check=True):
        """Place a part on the board. fp = (l, w) footprint used for the keep-out."""
        if side == "top":
            placed = bodies.at(x, y, self.z_top, rz)
            lift = 9.0 if lift is None else lift
        else:
            placed = bodies.flip().at(x, y, self.z_bot, rz)
            lift = -7.0 if lift is None else lift
        if not isinstance(lift, tuple):
            lift = (0, 0, self.lift0 + lift)
        if fp:
            self.occupy(x, y, fp[0], fp[1], rz, side, who=pid)
        return self.m.add(pid, placed, self.group, lift=lift, hero=hero, check=check)

    def scatter(self, n, seed, side="top", rmax=None, rmin=0.0, inside=None, size=(1.3, 0.7)):
        """Find n free spots for small parts. Returns [(x, y, rz)] and reserves them."""
        rng = random.Random(seed)
        rmax = rmax or self.radius - 2.5
        spots, tries = [], 0
        while len(spots) < n and tries < n * 400:
            tries += 1
            r = math.sqrt(rng.uniform(rmin ** 2, rmax ** 2))
            a = rng.uniform(0, 2 * math.pi)
            x, y = r * math.cos(a), r * math.sin(a)
            rz = rng.choice([0, 90])
            hx, hy = (size[0] / 2, size[1] / 2) if rz == 0 else (size[1] / 2, size[0] / 2)
            if inside and not inside(x, y):
                continue
            if not self.free(x, y, hx + 0.25, hy + 0.25, side):
                continue
            self.keep[side].append((x - hx, y - hy, x + hx, y + hy))
            spots.append((x, y, rz))
        return spots

    def passives(self, pid, n, seed, side="top", inside=None, rmax=None, lift=None):
        """Scatter n 0402 passives as one instance."""
        rng = random.Random(seed + 1)
        bodies = Bodies()
        for (x, y, rz) in self.scatter(n, seed, side, rmax=rmax, inside=inside):
            # flip() mirrors y, so pre-mirror bottom-side positions to land on the reserved spots
            bodies += passive(rng.choice(["cap", "cap", "res"]), rz, x, y if side == "top" else -y)
        if side == "top":
            placed = bodies.at(0, 0, self.z_top)
            lift = 5.0 if lift is None else lift
        else:
            placed = bodies.flip().at(0, 0, self.z_bot)
            lift = -4.0 if lift is None else lift
        return self.m.add(pid, placed, self.group, lift=(0, 0, self.lift0 + lift))

    def test_points(self, n, r, d=1.0, inside=None):
        """Ring of gold test pads at radius r, skipping anything already occupied. Returns bodies."""
        pads = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            x, y = r * math.cos(a), r * math.sin(a)
            if inside and not inside(x, y):
                continue
            if self.free(x, y, d / 2 + 0.2, d / 2 + 0.2):
                pads.append(Pos(x, y, self.z_top) * Cylinder(d / 2, 0.04, align=BOT))
                self.keep["top"].append((x - d / 2, y - d / 2, x + d / 2, y + d / 2))
        return Bodies([Body(Compound(pads), "gold", False)]) if pads else Bodies()


def saddle(r, axis_h, width=2.0, mat="frame", along="x"):
    """U-shaped cradle for a horizontal cylinder of radius r whose axis sits axis_h above the deck."""
    blk = Box(width, 2 * r + 1.6, axis_h + r * 0.35, align=BOT)
    blk = blk - Pos(0, 0, axis_h) * Rot(0, 90, 0) * Cylinder(r + 0.05, width * 3)
    b = Bodies([Body(blk, mat)])
    return b if along == "x" else b.at(0, 0, 0, 90)
