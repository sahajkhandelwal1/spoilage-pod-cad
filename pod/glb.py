"""Compact GLB writer: one mesh per body, named nodes, PBR materials, size-aware tessellation."""
import json
import math
import struct

import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

from . import params as P
from .core import merged

_to_face = getattr(TopoDS, "Face_s", None) or TopoDS.Face
_triangulation = getattr(BRep_Tool, "Triangulation_s", None) or BRep_Tool.Triangulation


def tessellate(shape, decoration=False):
    """Triangulate a shape. Returns (positions Nx3 float32, normals Nx3 float32, indices uint32)."""
    bb = shape.bounding_box()
    diag = math.dist((bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z))
    if decoration:
        lin, ang = 0.03, 0.6
    elif diag > 60:
        lin, ang = 0.03, 0.07
    elif diag > 15:
        lin, ang = 0.02, 0.16
    else:
        lin, ang = 0.012, 0.3
    BRepMesh_IncrementalMesh(shape.wrapped, lin, False, ang, True)
    verts, tris, off = [], [], 0
    exp = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
    while exp.More():
        face = _to_face(exp.Current())
        loc = TopLoc_Location()
        tri = _triangulation(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            n = tri.NbNodes()
            for i in range(1, n + 1):
                p = tri.Node(i).Transformed(trsf)
                verts.append((p.X(), p.Y(), p.Z()))
            rev = face.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                tris.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
            off += n
        exp.Next()
    if not tris:
        return None
    v = np.asarray(verts, dtype=np.float32)
    t = np.asarray(tris, dtype=np.uint32)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    nrm = np.zeros_like(v)
    for k in range(3):
        np.add.at(nrm, t[:, k], fn)
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(ln > 1e-12, nrm / np.maximum(ln, 1e-12), np.array([0, 0, 1], dtype=np.float32)).astype(np.float32)
    return v, nrm, t.reshape(-1)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def write_glb(m, path):
    nodes, meshes, accessors, views, materials = [], [], [], [], []
    blob = bytearray()
    mat_index = {}

    def add_view(data, target):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
        blob.extend(data)
        return len(views) - 1

    def material(name):
        if name not in mat_index:
            hexc, metal, rough, opacity = P.MATERIALS[name]
            h = hexc.lstrip("#")
            rgb = [_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
            d = {"name": name, "pbrMetallicRoughness": {"baseColorFactor": rgb + [opacity], "metallicFactor": metal,
                                                         "roughnessFactor": rough}}
            if opacity < 1:
                d["alphaMode"] = "BLEND"
                d["doubleSided"] = True
            mat_index[name] = len(materials)
            materials.append(d)
        return mat_index[name]

    root = {"name": "pod", "rotation": [-0.7071067811865476, 0, 0, 0.7071067811865476],
            "scale": [0.001, 0.001, 0.001], "children": []}
    nodes.append(root)
    group_nodes = {}
    tri_total = 0
    for inst in m.instances:
        if inst.group not in group_nodes:
            nodes.append({"name": f"G_{inst.group}", "children": []})
            group_nodes[inst.group] = len(nodes) - 1
        inode = {"name": inst.uid, "children": []}
        nodes.append(inode)
        nodes[group_nodes[inst.group]]["children"].append(len(nodes) - 1)
        solid_of = {}
        for b in inst.bodies:
            solid_of[b.mat] = solid_of.get(b.mat, False) or b.solid
        for shape, mat in merged(inst):
            res = tessellate(shape, decoration=not solid_of[mat])
            if res is None:
                continue
            v, nrm, idx = res
            tri_total += len(idx) // 3
            pv = add_view(v.tobytes(), 34962)
            accessors.append({"bufferView": pv, "componentType": 5126, "count": len(v), "type": "VEC3",
                              "min": v.min(axis=0).tolist(), "max": v.max(axis=0).tolist()})
            nv = add_view(nrm.tobytes(), 34962)
            accessors.append({"bufferView": nv, "componentType": 5126, "count": len(nrm), "type": "VEC3"})
            iv = add_view(idx.astype(np.uint32).tobytes(), 34963)
            accessors.append({"bufferView": iv, "componentType": 5125, "count": len(idx), "type": "SCALAR"})
            a = len(accessors)
            meshes.append({"primitives": [{"attributes": {"POSITION": a - 3, "NORMAL": a - 2}, "indices": a - 1,
                                           "material": material(mat)}]})
            nodes.append({"name": f"{inst.uid}|{mat}", "mesh": len(meshes) - 1})
            inode["children"].append(len(nodes) - 1)
    order = [k for k, _, _ in P.GROUPS if k in group_nodes]
    root["children"] = [group_nodes[k] for k in order]
    while len(blob) % 4:
        blob.append(0)
    gltf = {"asset": {"version": "2.0", "generator": "spoilage-pod-cad"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": nodes, "meshes": meshes, "materials": materials, "accessors": accessors, "bufferViews": views,
            "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    while len(js) % 4:
        js += b" "
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(blob), 0x004E4942))
        f.write(blob)
    return tri_total, len(meshes)
