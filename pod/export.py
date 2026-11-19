"""Writes every deliverable from the one model: STEP (assembled + exploded), GLB, parts.json, BOM."""
import copy
import csv
import json
import sys
import time
from pathlib import Path

from build123d import Color, Compound, Pos, export_step

from . import params as P
from .assembly import build
from .core import merged
from .glb import write_glb

OUT = Path(__file__).resolve().parent.parent / "out"


def _color(mat):
    hexc, _metal, _rough, opacity = P.MATERIALS[mat]
    h = hexc.lstrip("#")
    return Color(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, opacity)


def tree(m, friendly=False, exploded=False, decorations=True):
    """Assembly tree: pod > explode group > part instance > one body per material."""
    titles = {k: t for k, t, _ in P.GROUPS}
    groups = {k: [] for k, _, _ in P.GROUPS}
    seen = {}
    for inst in m.instances:
        t = m.types[inst.pid]
        kids = []
        src = inst if decorations else copy.copy(inst)
        if not decorations:
            src.bodies = [b for b in inst.bodies if b.solid]
        for shape, mat in merged(src):
            s = copy.copy(shape)
            if exploded:
                s = Pos(inst.lift[0], inst.lift[1], inst.lift[2] + P.GROUP_Z[inst.group]) * s
            s.label = mat if friendly else f"{inst.uid}|{mat}"
            s.color = _color(mat)
            kids.append(s)
        if not kids:
            continue
        if friendly:
            seen[inst.pid] = seen.get(inst.pid, 0) + 1
            n = m.counts[inst.pid]
            label = f"{t.pid} {t.name}" + (f" #{seen[inst.pid]}" if n > 1 else "")
        else:
            label = inst.uid
        groups[inst.group].append(Compound(label=label, children=kids))
    top = []
    for key, kids in groups.items():
        if kids:
            top.append(Compound(label=titles[key] if friendly else f"G_{key}", children=kids))
    return Compound(label="Spoilage sensing pod" if friendly else "pod", children=top)


def _callouts(m):
    """One instance per CALLOUTS part id: the one a layer flagged as hero, else the first placed."""
    out = []
    for pid in P.CALLOUTS:
        mine = [i.uid for i in m.instances if i.pid == pid]
        flagged = [u for u in mine if u in m.hero]
        if mine:
            out.append((flagged or mine)[0])
    return out


def manifest(m):
    insts = []
    for inst in m.instances:
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for b in inst.bodies:
            bb = b.shape.bounding_box()
            for i, (a, c) in enumerate(((bb.min.X, bb.max.X), (bb.min.Y, bb.max.Y), (bb.min.Z, bb.max.Z))):
                lo[i], hi[i] = min(lo[i], a), max(hi[i], c)
        insts.append({
            "uid": inst.uid, "pid": inst.pid, "group": inst.group, "lift": list(inst.lift),
            "center": [round((a + c) / 2, 3) for a, c in zip(lo, hi)],
            "size": [round(c - a, 3) for a, c in zip(lo, hi)],
        })
    types = {}
    for pid, t in m.types.items():
        if m.counts.get(pid, 0) == 0:
            continue
        types[pid] = {"name": t.name, "tier": t.tier, "purpose": t.purpose, "layer": t.layer, "ref": t.ref,
                      "dims": t.dims, "qty": m.counts[pid]}
    return {
        "name": P.POD_NAME,
        "envelope": {"diameter": 2 * P.R_OUT, "height": P.Z_TOP + 1.0},
        "tiers": P.TIERS,
        "groups": [{"key": k, "title": t, "z": z} for k, t, z in P.GROUPS],
        "materials": {k: {"color": v[0], "metal": v[1], "rough": v[2], "opacity": v[3]} for k, v in P.MATERIALS.items()},
        "types": types,
        "instances": insts,
        "hero": _callouts(m),
        "air_path": m.air_path,
    }


def bom(m, man):
    rows = []
    for pid, t in man["types"].items():
        rows.append([pid, t["name"], t["layer"], t["tier"], t["qty"], t["dims"], t["ref"], t["purpose"]])
    with open(OUT / "bom.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Part", "Layer", "Tier", "Qty", "Size (mm)", "Reference part", "Purpose"])
        w.writerows(rows)
    lines = ["# Bill of materials", "",
             "Concept model. Dimensions are approximate and taken from typical real parts.", ""]
    tiers = {k: sum(1 for r in rows if r[3] == k) for k in P.TIERS}
    lines.append(f"{len(rows)} part types, {len(m.instances)} placed parts. " +
                 ", ".join(f"{v} {k.lower()}" for k, v in tiers.items()) + ".")
    layers = []
    for r in rows:
        if r[2] not in layers:
            layers.append(r[2])
    for layer in layers:
        lines += ["", f"## {layer}", "", "| ID | Part | Tier | Qty | Size (mm) | Reference part | Purpose |",
                  "|---|---|---|---|---|---|---|"]
        for r in rows:
            if r[2] == layer:
                lines.append(f"| {r[0]} | {r[1]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {r[7]} |")
    (OUT / "BOM.md").write_text("\n".join(lines) + "\n")


def main(argv):
    OUT.mkdir(exist_ok=True)
    quick = "--quick" in argv
    only = [a for a in argv if not a.startswith("--")] or None
    t0 = time.time()
    m = build(only)
    man = manifest(m)
    (OUT / "parts.json").write_text(json.dumps(man, separators=(",", ":")))
    bom(m, man)
    t = time.time()
    tris, n_mesh = write_glb(m, str(OUT / "pod.glb"))
    print(f"  pod.glb            {(OUT / 'pod.glb').stat().st_size / 1e6:6.1f} MB  {time.time() - t:5.1f}s"
          f"  ({n_mesh} meshes, {tris / 1e6:.2f} M triangles)")
    if not quick:
        t = time.time()
        export_step(tree(m, friendly=True, decorations=False), str(OUT / "pod.step"))
        print(f"  pod.step           {(OUT / 'pod.step').stat().st_size / 1e6:6.1f} MB  {time.time() - t:5.1f}s")
        t = time.time()
        export_step(tree(m, friendly=True, exploded=True, decorations=False), str(OUT / "pod_exploded.step"))
        print(f"  pod_exploded.step  {(OUT / 'pod_exploded.step').stat().st_size / 1e6:6.1f} MB  {time.time() - t:5.1f}s")
    print(f"{len(man['types'])} part types, {len(m.instances)} placed parts, "
          f"{sum(len(i.bodies) for i in m.instances)} bodies, {time.time() - t0:.1f}s total")


if __name__ == "__main__":
    main(sys.argv[1:])
