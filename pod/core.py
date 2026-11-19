"""Part registry: every part type and every placed instance in the pod."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Compound, Location, Pos, Rot, Shape

from . import params as P


@dataclass
class Body:
    shape: Shape
    mat: str
    solid: bool = True  # False = decoration (traces, print, fill), skipped by the clash check


class Bodies(list):
    """A list of Body that can be moved as one."""

    def moved(self, loc: Location) -> "Bodies":
        return Bodies(Body(loc * b.shape, b.mat, b.solid) for b in self)

    def at(self, x=0.0, y=0.0, z=0.0, rz=0.0) -> "Bodies":
        return self.moved(Pos(x, y, z) * Rot(0, 0, rz))

    def flip(self) -> "Bodies":
        """Mirror for bottom-side mounting: local +z becomes -z."""
        return self.moved(Rot(180, 0, 0))

    def tilt(self, rx=0.0, ry=0.0) -> "Bodies":
        return self.moved(Rot(rx, ry, 0))

    def __add__(self, other):
        return Bodies(list(self) + list(other))


@dataclass
class PartType:
    pid: str
    name: str
    tier: str
    purpose: str
    layer: str
    ref: str = ""
    dims: str = ""


@dataclass
class Instance:
    uid: str
    pid: str
    group: str
    bodies: Bodies
    lift: tuple = (0.0, 0.0, 0.0)
    check: bool = True


@dataclass
class Model:
    types: dict = field(default_factory=dict)
    instances: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)
    air_path: list = field(default_factory=list)
    hero: list = field(default_factory=list)  # uids worth a leader-line callout

    def define(self, pid, name, tier, purpose, layer, ref="", dims=""):
        assert tier in P.TIERS, tier
        assert pid not in self.types, f"duplicate part id {pid}"
        self.types[pid] = PartType(pid, name, tier, purpose, layer, ref, dims)
        return pid

    def add(self, pid, bodies, group, lift=(0, 0, 0), check=True, hero=False):
        assert pid in self.types, f"undefined part {pid}"
        assert group in P.GROUP_Z, group
        for b in bodies:
            assert b.mat in P.MATERIALS, f"unknown material {b.mat}"
        n = self.counts.get(pid, 0) + 1
        self.counts[pid] = n
        uid = f"P{pid.replace('.', '_')}-{n}"
        inst = Instance(uid, pid, group, Bodies(bodies), tuple(float(v) for v in lift), check)
        self.instances.append(inst)
        if hero:
            self.hero.append(uid)
        return inst


def polar(r, deg, z=0.0):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a), z)


def merged(inst: Instance) -> list:
    """One (shape, material) per material for an instance, for export."""
    by = {}
    for b in inst.bodies:
        by.setdefault(b.mat, []).append(b.shape)
    out = []
    for mat, shapes in by.items():
        out.append((shapes[0] if len(shapes) == 1 else Compound(shapes), mat))
    return out
