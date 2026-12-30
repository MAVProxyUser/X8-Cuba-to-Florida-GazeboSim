#!/usr/bin/env python3
"""
Render the Skywalker X8 from the REAL airframe geometry.

The airframe is `assets/x8_airframe.obj` -- a community 3D scan of the actual X8
EPO parts, reoriented and scaled to the published 2120 mm span by
`scan_to_model.py` (run once; see its header).  This is the genuine shape, not a
hand-lofted approximation.

Fitted to the real pod is the externally-mounted hardware from the reference photo
(GPS puck, short antenna whips, draped wiring loom, shrink-wrapped FC) whose
parasite drag the sim accounts for as +ΔCD0 (excrescence_drag.py; x8_build.py
--dirty).  We render it solid with OpenSCAD (clean surfaces, real lighting) and
compose a labelled figure: a 3/4 "dirty airframe" hero plus clean top/side/front.

Out: plots/x8_model_dirty.png   (hero + 3-view, labelled)
     plots/x8_model.obj         (the dirty airframe: scan + hardware, for Gazebo)
Run: python3 render_model.py        (needs openscad + trimesh)
"""
import os, sys, subprocess, tempfile, shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import Patch
import trimesh
import excrescence_drag as ex

HERE=os.path.dirname(os.path.abspath(__file__))
AIRFRAME=os.path.join(HERE,"assets","x8_airframe.obj")
OSCAD=shutil.which("openscad") or "/opt/homebrew/bin/openscad"

ORANGE="[0.90,0.38,0.12]"
# hardware primitives placed on the real pod top deck (metres; +X nose, +Y span, +Z up)
HARDWARE_SCAD = """
zt=0.020;
// GPS puck: low disc + slight dome
color([0.05,0.05,0.06]){
  translate([0.07,0,zt]) cylinder(h=0.013,r=0.032,$fn=44);
  translate([0.07,0,zt+0.013]) scale([1,1,0.55]) sphere(r=0.027,$fn=30);
}
// shrink-wrapped FC / avionics hump (aft of the puck)
color([0.14,0.14,0.16]) translate([-0.05,0,zt-0.010]) scale([1.7,1.05,0.55]) sphere(r=0.055,$fn=32);
// power button, forward of the puck
color([0.02,0.02,0.02]) translate([0.145,0,zt]) cylinder(h=0.011,r=0.011,$fn=24);
// antenna whips x2: short, raked aft
color([0.82,0.82,0.86]){
  translate([0.085,0.030,zt]) rotate([0,-20,0]) cylinder(h=0.075,r=0.0017,$fn=12);
  translate([0.075,-0.030,zt]) rotate([0,-20,0]) cylinder(h=0.070,r=0.0017,$fn=12);
}
// wiring loom: thin tubes running fore-aft along the deck
color([0.08,0.08,0.09]) for(dy=[-0.022,0,0.022])
  translate([-0.06,dy,zt-0.002]) rotate([0,90,0]) cylinder(h=0.145,r=0.0022,$fn=10);
"""

def _scad(stl, with_hw):
    s=f'color({ORANGE}) import("{stl}");\n'
    if with_hw: s+=HARDWARE_SCAD
    return s

def _render(scad_path, png, cam, size):
    subprocess.run([OSCAD,"-o",png,f"--imgsize={size[0]},{size[1]}",
                    "--colorscheme=Tomorrow Night","--viewall","--autocenter",
                    f"--camera={cam}",scad_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    _, f_total, dcd0 = ex.buildup()
    cd0c=ex.CD0_CLEAN; cd0d=cd0c+dcd0; ldc,ldd=ex.ld_max(cd0c),ex.ld_max(cd0d)

    tmp=tempfile.mkdtemp(prefix="x8render_")
    try:
        m=trimesh.load(AIRFRAME, force='mesh')
        ext=m.bounds[1]-m.bounds[0]; span=ext[1]; chord=ext[0]
        stl=os.path.join(tmp,"x8.stl"); m.export(stl)
        dirty_scad=os.path.join(tmp,"dirty.scad"); open(dirty_scad,"w").write(_scad(stl,True))
        clean_scad=os.path.join(tmp,"clean.scad"); open(clean_scad,"w").write(_scad(stl,False))

        # export the dirty airframe (scan + hardware) as an OBJ for Gazebo
        objp=os.path.join(HERE,"plots","x8_model.obj")
        subprocess.run([OSCAD,"-o",objp,dirty_scad],check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

        P={}
        _render(dirty_scad, P.setdefault("hero",os.path.join(tmp,"hero.png")), "0,0,0,62,0,23,500",(1300,900))
        _render(clean_scad, P.setdefault("top", os.path.join(tmp,"top.png")),  "0,0,0,0,0,0,500",  (900,760))
        _render(clean_scad, P.setdefault("side",os.path.join(tmp,"side.png")), "0,0,0,90,0,0,500", (1000,460))
        _render(clean_scad, P.setdefault("front",os.path.join(tmp,"front.png")),"0,0,0,90,0,90,500",(1000,420))
        print(f"rendered span={span:.3f} m chord={chord:.3f} m from the real scan")

        # ---- compose (match figure bg to the openscad dark scheme) ----
        heroimg=mpimg.imread(P["hero"]); bg=tuple(float(c) for c in heroimg[2,2,:3])
        fig=plt.figure(figsize=(14.2,8.0),dpi=135); fig.patch.set_facecolor(bg)
        fig.suptitle("Skywalker X8 — real airframe (3D scan of the EPO parts, scaled to 2120 mm span)",
                     color="#eaf0f6",fontsize=14.5,fontweight="bold",y=0.975)
        fig.text(0.5,0.930,"The externally-mounted GPS / antennas / wiring / FC are fitted to the real pod; "
                 "their parasite drag enters the sim as +ΔCD0 (excrescence_drag.py).",
                 color="#5ec8ff",fontsize=9.2,ha="center")

        def place(rect,png,title=None,tc="#9fb0bf"):
            ax=fig.add_axes(rect); ax.imshow(mpimg.imread(png)); ax.set_axis_off()
            if title: ax.set_title(title,color=tc,fontsize=9.5,pad=2)
            return ax
        # hero (dirty 3/4) on the left
        place([0.015,0.30,0.60,0.60],P["hero"],"Dirty airframe — 3/4 view (real scan + fitted hardware)","#ffd23f")
        # 3-view column on the right
        place([0.635,0.60,0.355,0.30],P["top"],  "Top (planform)")
        place([0.635,0.41,0.355,0.19],P["side"], "Side")
        place([0.635,0.22,0.355,0.19],P["front"],"Front")

        # hardware legend
        BLACK=(0.05,0.05,0.06);DG=(0.14,0.14,0.16);BT=(0.02,0.02,0.02);ANT=(0.82,0.82,0.86);WIRE=(0.08,0.08,0.09)
        FCM={"GPS puck":("4.6",BLACK),"FC / avionics (shrink)":("11.7",DG),"power button":("2.8",BT),
             "antenna whip ×2":("5.3",ANT),"wiring loom":("6.0",WIRE)}
        hs=[Patch(facecolor=v[1],edgecolor="#555",label=f"{k}   —   f≈{v[0]} cm²") for k,v in FCM.items()]
        lg=fig.legend(handles=hs,loc="upper left",bbox_to_anchor=(0.035,0.88),fontsize=7.6,framealpha=0.92,
                      facecolor="#0e1218",edgecolor="#2b3640",labelcolor="#eaf0f6",
                      title="externally mounted (drag-accounted)",title_fontsize=7.9)
        lg.get_title().set_color("#8a98a6")

        dim=(f"span 2.120 m   •   root chord ≈ {chord:.2f} m   •   fuselage ≈ 0.79 m   •   "
             f"aero ref S = 0.75 m² (NTNU)   •   geometry: community X8 EPO scan")
        fig.text(0.5,0.115,dim,color="#9fb0bf",fontsize=8.0,ha="center")
        cap=(f"Drag buildup (excrescence_drag.py):   Σf = {f_total*1e4:.1f} cm²   →   "
             f"ΔCD0 = +{dcd0:.4f} (+{dcd0/cd0c*100:.0f}%)       CD0 {cd0c:.4f} → {cd0d:.4f}       "
             f"L/Dmax {ldc:.1f} → {ldd:.1f}       cruise energy ≈ +9% (upper bound)")
        fig.text(0.5,0.055,cap,color="#cfe0ee",fontsize=8.8,ha="center",
                 bbox=dict(boxstyle="round,pad=0.5",fc=(0.06,0.08,0.11,0.95),ec="#2b3640",lw=1))
        fig.text(0.5,0.018,"Airframe is a real 3D scan; η is anchored to a real, dirty 113 km flight — "
                 "the fitted hardware's ΔCD0 is an upper bound, not an added penalty.",
                 color="#7a8794",fontsize=7.8,ha="center")
        out=os.path.join(HERE,"plots","x8_model_dirty.png")
        fig.savefig(out,facecolor=fig.get_facecolor(),dpi=135); print("wrote",out); print("wrote",objp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__=="__main__":
    main()
