#!/usr/bin/env python3
"""Export the committed X8 scan (assets/x8_airframe.obj) to an OpenFOAM half-model
STL: starboard half (y>=0), decimated for fast surface intersection, open at the
y=0 symmetry plane (snappyHexMesh closes the domain with a symmetryPlane patch).
Writes cfd/constant/triSurface/x8.stl and prints the bounding box for domain sizing.
Run from the repo root:  python3 cfd/make_stl.py"""
import os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
SRC  = os.path.join(HERE, "..", "assets", "x8_airframe.obj")
OUT  = os.path.join(HERE, "constant", "triSurface", "x8.stl")
TARGET_FACES = 60000

def main():
    m = trimesh.load(SRC, process=True, force="mesh")
    print(f"loaded {SRC}: {len(m.vertices)} verts, {len(m.faces)} faces")
    # decimate for CFD (surface intersection cost scales with triangle count)
    if len(m.faces) > TARGET_FACES:
        try:
            m = m.simplify_quadric_decimation(face_count=TARGET_FACES)
            print(f"decimated to {len(m.faces)} faces")
        except Exception as e:
            print(f"decimation unavailable ({e}); using full resolution")
    # mesh frame has nose at +x; mirror in x so the nose points to -x and faces a
    # conventional +x inlet. Reflection flips winding, so repair outward normals.
    m.apply_transform(trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0]))
    m.fix_normals()
    # keep one span half (y <= 0); do NOT cap (y=0 is a symmetryPlane domain boundary)
    half = m.slice_plane(plane_origin=[0, 0, 0], plane_normal=[0, -1, 0], cap=False)
    if half is None or len(half.faces) == 0:
        print("slice produced nothing; exporting full model"); half = m
    half.merge_vertices()
    half.update_faces(half.nondegenerate_faces())
    half.remove_unreferenced_vertices()
    lo, hi = half.bounds
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # name the solid so snappyHexMesh can reference region 'x8'
    half.export(OUT, file_type="stl_ascii")
    # trimesh writes "solid" with no name in ascii; give it one for clarity
    with open(OUT) as f: txt = f.read()
    if txt.startswith("solid \n") or txt.startswith("solid\n"):
        txt = "solid x8\n" + txt.split("\n", 1)[1]
        txt = txt.replace("endsolid", "endsolid x8")
        with open(OUT, "w") as f: f.write(txt)
    print(f"wrote {OUT}: {len(half.faces)} faces")
    print(f"bbox (m): x[{lo[0]:+.3f},{hi[0]:+.3f}] y[{lo[1]:+.3f},{hi[1]:+.3f}] "
          f"z[{lo[2]:+.3f},{hi[2]:+.3f}]  half-span={hi[1]-lo[1]:.3f}  x-extent={hi[0]-lo[0]:.3f}")

if __name__ == "__main__":
    main()
