#!/usr/bin/env python3
"""Build the full-span X8 surface meshes for the hardware flow-visualization.

  clean/constant/triSurface/x8.stl   -- bare airframe (the scan), full span, mirrored X
  dirty/constant/triSurface/x8.stl   -- same airframe
  dirty/constant/triSurface/hw.stl   -- the external hardware merged (GPS puck, parachute
                                        pod, antenna whip, button, parachute shroud anchors)

Unlike ../make_stl.py (the half-span symmetry case used for the CD0 cross-check in README
section 4c), this keeps BOTH span halves because the hardware is left-right asymmetric, and
mirrors X so the nose faces a +X freestream.

Hardware SEATING: the planform position (x, y) is taken verbatim from viewer/components_edited.json
(the same editor the study uses); only the BASE height is re-seated onto the airframe skin. We
ray-cast the full-resolution scan and sample over each item's whole footprint, taking the HIGHEST
surface hit -- so an item rests on the local deck/rim and never drops through the parachute-bay
opening in the top skin. Each base then sinks SEAT_OVERLAP into the skin so snappyHexMesh sees one
fused surface rather than a hairline gap.

This is a flow-VISUALIZATION mesh (no boundary layers). It is NOT used for a drag number -- the
quantitative hardware penalty stays with excrescence_drag.py; see this folder's README.
"""
import os, json, math
import numpy as np
import trimesh
import pyvista as pv

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OBJ  = os.path.join(REPO, "assets", "x8_airframe.obj")
JSON = os.path.join(REPO, "viewer", "components_edited.json")
TRI  = {c: os.path.join(HERE, c, "constant", "triSurface") for c in ("clean", "dirty")}
for d in TRI.values():
    os.makedirs(d, exist_ok=True)
SEAT_OVERLAP = 0.004

# --- airframe: full-res for accurate seating, decimated for a fast mesh ---------
apv_full = pv.read(OBJ).extract_geometry().triangulate()
air_ray = trimesh.Trimesh(apv_full.points,
                          apv_full.faces.reshape(-1, 4)[:, 1:], process=True)   # seating queries
apv = apv_full.decimate(0.80)                                                   # keep ~20% for export
air = trimesh.Trimesh(apv.points, apv.faces.reshape(-1, 4)[:, 1:], process=True)
print(f"airframe: ray {len(air_ray.faces)} f (full) / export {len(air.faces)} f (decimated)")

def seat_z(xc, yc, hx, hy, n=3):
    """Highest airframe top-skin z sampled over the footprint [xc+-hx, yc+-hy]."""
    zmax = None
    for X in np.linspace(xc - hx, xc + hx, n):
        for Y in np.linspace(yc - hy, yc + hy, n):
            hits = air_ray.ray.intersects_location([[X, Y, 1.0]], [[0.0, 0.0, -1.0]])[0]
            if len(hits):
                z = float(hits[:, 2].max())
                zmax = z if zmax is None else max(zmax, z)
    return zmax

# --- hardware primitives in the JSON frame (+X nose, +Y port, +Z up) -----------
comps = json.load(open(JSON))
hw = []
for c in comps:
    if c["name"] == "rotor":          # the pusher prop is a functional link, not drag hardware
        continue
    x, y, z = c["pose"]
    if c["kind"] == "box":
        sx, sy, sz = c["size"]
        m = trimesh.creation.box(extents=[sx, sy, sz])
        rpy = c.get("rpy", (0, 0, 0))
        m.apply_transform(trimesh.transformations.euler_matrix(rpy[0], rpy[1], rpy[2], "sxyz"))
    else:
        r, L = c["radius"], c["length"]
        m = trimesh.creation.cylinder(radius=r, height=L, sections=28)
        if c["axis"] == "x":
            m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2, [0, 1, 0]))
        elif c["axis"] == "y":
            m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2, [1, 0, 0]))
    m.apply_translation([x, y, 0.0])                       # planform position (x,y)
    lo, hi = m.bounds
    hx = max((hi[0] - lo[0]) / 2.0, 0.012)                 # footprint half-extents (>=12 mm)
    hy = max((hi[1] - lo[1]) / 2.0, 0.012)
    sz_surf = seat_z(x, y, hx, hy)
    if sz_surf is None:
        m.apply_translation([0.0, 0.0, z]); seat = f"JSON-z {z:+.3f} (no skin hit)"
    else:
        m.apply_translation([0.0, 0.0, (sz_surf - SEAT_OVERLAP) - m.bounds[0][2]])
        seat = f"base on skin z={sz_surf:+.3f} (JSON z was {z:+.3f})"
    hw.append(m)
    print(f"  + {c['name']:12s} {c['kind']:4s}  {seat}")
hw = trimesh.util.concatenate(hw)

# --- mirror X on BOTH (nose -> -X, faces +X inlet); fix outward normals ---------
R = trimesh.transformations.reflection_matrix([0, 0, 0], [1, 0, 0])
for m in (air, hw):
    m.apply_transform(R); m.fix_normals()

air.export(os.path.join(TRI["clean"], "x8.stl"), file_type="stl_ascii")
air.export(os.path.join(TRI["dirty"], "x8.stl"), file_type="stl_ascii")
hw.export(os.path.join(TRI["dirty"], "hw.stl"),  file_type="stl_ascii")

both = trimesh.util.concatenate([air, hw])
lo, hi = both.bounds
print("\nfull dirty model bounds (m), mirrored frame:")
print(f"  x [{lo[0]:+.3f}, {hi[0]:+.3f}]   y [{lo[1]:+.3f}, {hi[1]:+.3f}]   z [{lo[2]:+.3f}, {hi[2]:+.3f}]")
print("wrote x8.stl (clean+dirty) and hw.stl (dirty)")
