#!/usr/bin/env python3
"""Stack the clean and dirty top-view Cp into one figure with a shared colorbar
-> the hardware pressure penalty at a glance. Run after render.py."""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.image as mpimg
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

HERE = os.path.dirname(os.path.abspath(__file__))
BG = "#0f1419"
clean = mpimg.imread(os.path.join(HERE, "cp_clean_top.png"))[:835]   # crop each image's own scalar bar
dirty = mpimg.imread(os.path.join(HERE, "cp_dirty_top.png"))[:835]
fig = plt.figure(figsize=(13, 16)); fig.patch.set_facecolor(BG)
gs = fig.add_gridspec(3, 1, height_ratios=[1, 1, 0.06], hspace=0.04)
for ax, img, t in ((fig.add_subplot(gs[0]), clean, "CLEAN  --  bare airframe"),
                   (fig.add_subplot(gs[1]), dirty, "DIRTY  --  + GPS puck, parachute pod, antenna")):
    ax.imshow(img); ax.axis("off")
    ax.set_title(t, color="#e8e8e8", fontsize=20, pad=8, loc="left")
cax = fig.add_subplot(gs[2])
sm = ScalarMappable(norm=Normalize(-1.2, 1.0), cmap="RdBu_r")
cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
cb.set_label("Cp  (pressure coefficient,  p / 0.5*rho*U_inf^2)", color="#e8e8e8", fontsize=15)
cb.ax.xaxis.set_tick_params(color="#e8e8e8"); plt.setp(cb.ax.get_xticklabels(), color="#e8e8e8")
fig.suptitle("Skywalker X8 surface pressure -- hardware drag at 13.5 m/s, alpha=2 deg  (RANS, flow-viz only)",
             color="#ffffff", fontsize=22, y=0.945)
fig.savefig(os.path.join(HERE, "cp_clean_vs_dirty.png"), dpi=110, facecolor=BG, bbox_inches="tight")
print("wrote cp_clean_vs_dirty.png")
