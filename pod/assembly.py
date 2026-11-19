"""Builds every layer into one Model."""
import importlib
import sys
import time

from .core import Model

LAYERS = ["shells", "l0_base", "midframe", "l1_power", "l2_logic", "l3a_pneumatics", "l3b_sensors",
          "l4_optical", "l5_top"]


def build(only=None, verbose=True):
    m = Model()
    m.define("M.3", "Hex standoffs", "CORE", "Brass spacers that stack the decks on the four screw columns",
             "Mid-frame", dims="M2, 4 mm across flats")
    for name in LAYERS:
        if only and name not in only:
            continue
        try:
            mod = importlib.import_module(f"pod.layers.{name}")
        except ModuleNotFoundError:
            if verbose:
                print(f"  (layer {name} not written yet)")
            continue
        t = time.time()
        n0 = len(m.instances)
        mod.build(m)
        if verbose:
            print(f"  {name:16s} {len(m.instances) - n0:4d} instances  {time.time() - t:5.1f}s")
    return m


if __name__ == "__main__":
    m = build(sys.argv[1:] or None)
    print(f"{len(m.types)} part types, {len(m.instances)} instances, "
          f"{sum(len(i.bodies) for i in m.instances)} bodies")
