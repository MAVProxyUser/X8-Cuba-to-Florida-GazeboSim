#!/usr/bin/env python3
"""Flow-visualization renders for the dirty X8 (run after run.sh has solved both cases):
  cp_clean_top.png / cp_dirty_top.png  -- top-view surface pressure (Cp)
  cp_dirty_side.png                    -- side-view Cp
  stream_iso.png / stream_side.png     -- streamline overlay coloured by speed
  u_dirty_top.png                      -- a wake slice coloured by speed
compose.py then stacks the clean/dirty tops into cp_clean_vs_dirty.png.

These are VISUALS ONLY. On this coarse, boundary-layer-free mesh the airframe pressure-drag
integral is dominated by a leading-edge-suction artifact, so NO drag number is taken from this
case; the quantitative hardware penalty stays with excrescence_drag.py (dCD0 +21%) and the
wind-tunnel CD0 0.0236. See README.md in this folder.
"""
import os, glob
import numpy as np, pyvista as pv, matplotlib
matplotlib.use("Agg")
pv.OFF_SCREEN = True
try: pv.start_xvfb()
except Exception: pass

HERE = os.path.dirname(os.path.abspath(__file__))
UINF = 13.5; Q = 0.5 * UINF**2
BG = "#0f1419"
CLIM_CP = [-1.2, 1.0]; CLIM_U = [0.0, 17.0]
LABELS = {"GPS puck": (-0.155, 0.118, 0.03), "parachute": (0.116, -0.002, 0.06),
          "antenna": (-0.088, -0.153, 0.11)}

def latest_vtm(case):
    fs = glob.glob(f"{HERE}/{case}/VTK/{case}_*.vtm")
    if not fs:
        raise SystemExit(f"no VTK for {case}/ -- run run.sh first")
    return max(fs, key=lambda p: int(p.rsplit('_', 1)[1].split('.')[0]))

def load(case):
    m = pv.read(latest_vtm(case))
    vol = m["internal"]; bnd = m["boundary"]
    vol.point_data["Umag"] = np.linalg.norm(vol.point_data["U"], axis=1)
    x8 = bnd["x8"]; x8.point_data["Cp"] = x8.point_data["p"] / Q
    hw = bnd["hw"] if "hw" in bnd.keys() else None
    if hw is not None: hw.point_data["Cp"] = hw.point_data["p"] / Q
    surf = x8.merge(hw) if hw is not None else x8
    surf.point_data["Cp"] = surf.point_data["p"] / Q
    return vol, surf, x8, hw

clean = load("clean")
dirty = load("dirty")

def screenshot(builders, cpos, fname, zoom=1.6, size=(1500, 950)):
    pl = pv.Plotter(off_screen=True, window_size=size); pl.set_background(BG)
    for b in builders: b(pl)
    pl.camera_position = cpos; pl.camera.zoom(zoom)
    pl.screenshot(os.path.join(HERE, fname)); pl.close()

def cp_surf(surf, labels=True):
    def b(pl):
        pl.add_mesh(surf, scalars="Cp", clim=CLIM_CP, cmap="RdBu_r", smooth_shading=True,
                    scalar_bar_args=dict(title="Cp", color="white", title_font_size=20, label_font_size=16))
        if labels:
            for n,(x,y,z) in LABELS.items():
                pl.add_point_labels([[x,y,z]], [n], font_size=20, text_color="white",
                    point_color="#ffd166", point_size=10, shape=None, always_visible=True)
    return b

TOP = [(0.0, 0.0, 3.2), (0.0, 0.0, 0.0), (1, 0, 0)]
SIDE = [(0.0, -3.2, 0.25), (0.0, 0.0, 0.0), (0, 0, 1)]
ISO  = [(-2.4, -2.0, 1.4), (0.0, 0.0, 0.0), (0, 0, 1)]

screenshot([cp_surf(clean[1], labels=False)], TOP, "cp_clean_top.png")
screenshot([cp_surf(dirty[1])], TOP, "cp_dirty_top.png")
screenshot([cp_surf(dirty[1])], SIDE, "cp_dirty_side.png")

seed = pv.Plane(center=(-1.0, 0.0, 0.02), direction=(1, 0, 0),
                i_size=0.9, j_size=0.26, i_resolution=46, j_resolution=11)
strm = dirty[0].streamlines_from_source(seed, vectors="U", integration_direction="forward",
                                        max_time=4.0, max_step_length=0.5)
def streambuild(pl):
    pl.add_mesh(dirty[1], color="#2a3442", opacity=0.55, smooth_shading=True)
    pl.add_mesh(strm.tube(radius=0.0016), scalars="Umag", clim=CLIM_U, cmap="turbo",
                scalar_bar_args=dict(title="|U| m/s", color="white", title_font_size=20, label_font_size=16))
    for n,(x,y,z) in LABELS.items():
        pl.add_point_labels([[x,y,z]], [n], font_size=18, text_color="white",
            point_color="#ffd166", point_size=9, shape=None, always_visible=True)
screenshot([streambuild], SIDE, "stream_side.png")
screenshot([streambuild], ISO,  "stream_iso.png")

slt = dirty[0].slice(normal="z", origin=(0, 0, 0.02))
def wakebuild(pl):
    pl.add_mesh(dirty[1], color="#334155", opacity=0.5)
    pl.add_mesh(slt, scalars="Umag", clim=CLIM_U, cmap="turbo", opacity=0.92,
                scalar_bar_args=dict(title="|U| m/s", color="white", title_font_size=20, label_font_size=16))
    for n,(x,y,z) in LABELS.items():
        pl.add_point_labels([[x,y,0.02]], [n], font_size=18, text_color="white",
            point_color="#ffd166", point_size=9, shape=None, always_visible=True)
screenshot([wakebuild], TOP, "u_dirty_top.png")
print("renders done ->", HERE)
