#!/usr/bin/env python3
"""
One-time processor: turn a community 3D scan of the real Skywalker X8 EPO airframe
into the clean, correctly-scaled, correctly-oriented airframe mesh this study uses.

The scan (both wing panels + centre pod + winglets) is captured at an arbitrary
scale/orientation.  This script:
  * picks the dominant axes (span = longest, thickness = shortest),
  * reorients to the repo convention  +X = nose, +Y = starboard span, +Z = up,
  * scales uniformly so the span is the published 2120 mm,
  * centres it on the planform,
  * writes assets/x8_airframe.obj  (the committed, full-resolution airframe).

Run once with the downloaded scan:
    python3 scan_to_model.py /path/to/X8-2018-ALL.obj
Thereafter render_model.py consumes assets/x8_airframe.obj (no raw scan needed).

Provenance: derived from a community 3D scan of the X8 EPO parts; cleaned, scaled
to the published geometry, kept full-resolution (~356k faces, ~14 MB).  Shape only —
the aero numbers are the NTNU/Reinhardt wind-tunnel values (see AGENT.md), unaffected
by this mesh.

Scan vs parametric CAD: a parametric CAD package (STEP + SolidWorks parts) also exists
for the X8, but it is an *idealized* clean body and needs a CAD kernel (FreeCAD) to
tessellate.  The scan is the real EPO geometry as it actually flies — bulbous nose pod,
true winglet sweep, foam surface — so it is the more honest basis for a "what the real
aircraft looks like" render.  We use the scan; the CAD is the clean-room counterpart.
"""
import os, sys
import numpy as np
import trimesh

SPAN_M = 2.120          # published X8 span
HERE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(HERE, "assets", "x8_airframe.obj")

def main(src):
    m = trimesh.load(src, force='mesh')
    V = np.asarray(m.vertices, float)
    ext = V.max(0) - V.min(0)
    thick_ax = int(np.argmin(ext)); span_ax = int(np.argmax(ext))
    chord_ax = ({0,1,2} - {thick_ax, span_ax}).pop()
    # reorder -> X=chord, Y=span, Z=thickness(up)
    V = V[:, [chord_ax, span_ax, thick_ax]]
    # scale uniformly so span (Y extent) = 2.120 m
    s = SPAN_M / (V[:,1].max() - V[:,1].min()); V *= s
    # centre on the planform / mid-thickness
    V -= (V.max(0) + V.min(0)) / 2.0
    # ---- nose to +X -------------------------------------------------------
    # The X8 is back-swept: its wing-tips (and winglets) sit AFT, on the tail
    # side.  So the nose is the body end OPPOSITE the span-tip X-centroid.
    # If the tips currently sweep toward +X, rotate 180 deg about Z (negate X
    # AND Y together -- a proper rotation that keeps the sweep/handedness; a
    # bare -X would MIRROR the wing into a forward sweep).
    tipx = V[np.abs(V[:,1]) > 0.9*np.abs(V[:,1]).max(), 0].mean()
    if tipx > 0:
        V[:,0] = -V[:,0]; V[:,1] = -V[:,1]
    # ---- up to +Z: the winglets rise, so span-tip mean Z should be > centre ----
    tip = V[np.abs(V[:,1]) > 0.9*np.abs(V[:,1]).max()]
    ctr = V[np.abs(V[:,1]) < 0.2*np.abs(V[:,1]).max()]
    if tip[:,2].mean() < ctr[:,2].mean():
        V[:,2] = -V[:,2]
    m = trimesh.Trimesh(vertices=V, faces=np.asarray(m.faces), process=True)
    # keep full scan resolution (~14 MB is within GitHub's limits) as the master airframe
    deci = f"kept full scan resolution: {len(m.faces)} faces"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    m.export(OUT)
    e = m.bounds[1] - m.bounds[0]
    print(f"span(Y)={e[1]:.3f} m  chord(X)={e[0]:.3f} m  thick(Z)={e[2]:.3f} m")
    # planform area via projection to X-Y (sum of triangle areas projected)
    tri = m.vertices[m.faces]
    xy = tri[:, :, :2]
    a = 0.5*np.abs((xy[:,1,0]-xy[:,0,0])*(xy[:,2,1]-xy[:,0,1])
                 - (xy[:,2,0]-xy[:,0,0])*(xy[:,1,1]-xy[:,0,1]))
    print(f"projected planform area (both surfaces /2) ~ {a.sum()/2:.3f} m^2  (paper S=0.75)")
    print(deci); print("wrote", OUT, f"({os.path.getsize(OUT)} bytes)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: scan_to_model.py <raw_x8_scan.obj>   "
                 "(a community 3D scan of the X8 EPO parts; writes assets/x8_airframe.obj)")
    main(sys.argv[1])
