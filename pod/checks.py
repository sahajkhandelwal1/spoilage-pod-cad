"""Design checks: solid-to-solid interference, envelope, and coverage of the handoff part list."""
import sys
import time

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

from . import params as P
from .assembly import build

_volprops = getattr(BRepGProp, "VolumeProperties_s", None) or BRepGProp.VolumeProperties
TOL = 0.05          # mm^3 of overlap that counts as a clash
HANDOFF = ([f"0.{i}" for i in range(1, 5)] + [f"1.{i}" for i in range(1, 9)] + [f"2.{i}" for i in range(1, 15)]
           + [f"3.{i}" for i in range(1, 23)] + [f"4.{i}" for i in range(1, 11)] + [f"5.{i}" for i in range(1, 11)])


def _bb(shape):
    b = shape.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)


def _hit(a, b, pad=0.0):
    return (a[0] < b[3] - pad and b[0] < a[3] - pad and a[1] < b[4] - pad and b[1] < a[4] - pad
            and a[2] < b[5] - pad and b[2] < a[5] - pad)


def common_volume(a, b):
    op = BRepAlgoAPI_Common(a.wrapped, b.wrapped)
    op.Build()
    if not op.IsDone():
        return 0.0
    props = GProp_GProps()
    _volprops(op.Shape(), props)
    return props.Mass()


def clashes(m, verbose=True, everything=False):
    items = []
    for inst in m.instances:
        if not inst.check and not everything:
            continue
        solids = [(b.shape, _bb(b.shape)) for b in inst.bodies if b.solid]
        if not solids:
            continue
        box = (min(s[1][0] for s in solids), min(s[1][1] for s in solids), min(s[1][2] for s in solids),
               max(s[1][3] for s in solids), max(s[1][4] for s in solids), max(s[1][5] for s in solids))
        items.append((inst, solids, box))
    found, tested = [], 0
    for i in range(len(items)):
        ia, sa, ba = items[i]
        for j in range(i + 1, len(items)):
            ib, sb, bb = items[j]
            if not _hit(ba, bb, 0.01):
                continue
            vol = 0.0
            for (xa, xba) in sa:
                for (xb, xbb) in sb:
                    if _hit(xba, xbb, 0.01):
                        tested += 1
                        try:
                            vol += max(0.0, common_volume(xa, xb))
                        except Exception:
                            pass
            if vol > TOL:
                found.append((vol, ia, ib))
    found.sort(key=lambda r: -r[0])
    if verbose:
        print(f"  interference: {len(items)} checked parts, {tested} solid pairs tested, {len(found)} clashes > {TOL} mm^3")
        for vol, ia, ib in found[:60]:
            ta, tb = m.types[ia.pid], m.types[ib.pid]
            print(f"    {vol:9.2f} mm^3  {ia.uid:10s} {ta.name[:34]:34s} x  {ib.uid:10s} {tb.name[:34]}")
    return found


def envelope(m):
    bad = []
    for inst in m.instances:
        for b in inst.bodies:
            if not b.solid:
                continue
            bb = _bb(b.shape)
            if bb[2] < -1.05 or bb[5] > P.Z_TOP + 0.05 or max(abs(bb[0]), abs(bb[3]), abs(bb[1]), abs(bb[4])) > P.R_OUT + 1.3:
                bad.append((inst.uid, m.types[inst.pid].name, [round(v, 2) for v in bb]))
    print(f"  envelope: {len(bad)} bodies outside DIA {2 * P.R_OUT:.0f} x {P.Z_TOP + 1:.0f}")
    for row in bad[:20]:
        print("   ", row)
    return bad


def coverage(m):
    missing = [pid for pid in HANDOFF if m.counts.get(pid, 0) == 0]
    tiers = {k: sum(1 for pid, t in m.types.items() if t.tier == k and m.counts.get(pid, 0)) for k in P.TIERS}
    extra = [pid for pid in m.types if pid not in HANDOFF and m.counts.get(pid, 0)]
    print(f"  handoff coverage: {len(HANDOFF) - len(missing)}/{len(HANDOFF)} parts modelled"
          + (f"; missing {missing}" if missing else ""))
    print(f"  added beyond the handoff: {len(extra)} part types")
    print(f"  tiers: {tiers}")
    return missing


def main():
    t = time.time()
    m = build(verbose=False)
    print(f"{sum(1 for p in m.types if m.counts.get(p, 0))} part types, {len(m.instances)} placed parts, "
          f"{sum(len(i.bodies) for i in m.instances)} bodies")
    miss = coverage(m)
    env = envelope(m)
    found = clashes(m, everything="--all" in sys.argv)
    print(f"checks finished in {time.time() - t:.1f}s")
    return 1 if (miss or env or found) else 0


if __name__ == "__main__":
    sys.exit(main())
