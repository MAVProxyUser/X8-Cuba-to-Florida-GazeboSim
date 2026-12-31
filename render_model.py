#!/usr/bin/env python3
"""
Render the Skywalker X8 from the REAL airframe geometry.

The airframe is `assets/x8_airframe.obj` -- a community 3D scan of the actual X8
EPO parts, reoriented and scaled to the published 2120 mm span by
`scan_to_model.py` (run once; see its header).  This is the genuine shape, not a
hand-lofted approximation.

Fitted to the real pod is the externally-mounted hardware from the reference photo
(a dorsal GNSS/datalink radome, two GNSS puck antennas, a clear GNSS dome, the
black antenna cradle, a side service/arming port, and draped coax cabling) whose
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
// ---- external hardware, inventoried from the reference photo (drag-accounted) ----
// frame: +X nose, +Y starboard, +Z up (scan_to_model orientation).  Placed on the
// MEASURED pod deck: crest z~+0.030 near x=+0.20, body half-width ~0.13 to x~+0.06,
// nose tip ~+0.45.  The cluster sits on the forward deck hump just aft of the nose
// dome; the port (-Y) side faces the hero camera.
zt=0.030;                                    // measured deck-top height over the cluster

module cable(pts, rr=0.0028){                // smooth black coax tube through points
  for(i=[0:len(pts)-2]) hull(){
    translate(pts[i])   sphere(r=rr,$fn=12);
    translate(pts[i+1]) sphere(r=rr,$fn=12); }
}

// GNSS / datalink radome: white glossy teardrop on the deck hump, fat end forward
color([0.93,0.93,0.95]) hull(){
  translate([0.195,0,zt+0.004]) scale([1,1,0.80]) sphere(r=0.027,$fn=36);
  translate([0.110,0,zt+0.002]) scale([1,1,0.62]) sphere(r=0.016,$fn=28);
}
// clear GNSS dome atop the radome, forward
color([0.60,0.66,0.72]) translate([0.205,0,zt+0.026]) sphere(r=0.012,$fn=24);

// black moulded cradle: curved saddle alongside the radome + a feed-through aft
color([0.07,0.07,0.08]){
  for(i=[0:5]) hull(){
    translate([0.225-0.022*i,     -0.028-0.004*sin(i*36), zt+0.012-0.001*i])     sphere(r=0.006,$fn=12);
    translate([0.225-0.022*(i+1), -0.028-0.004*sin((i+1)*36), zt+0.012-0.001*(i+1)]) sphere(r=0.006,$fn=12);
  }
  translate([0.055,0,zt-0.004]) scale([1.3,1.0,0.6]) sphere(r=0.022,$fn=28);  // aft feed-through
}

// two GNSS puck antennas on the deck, flanking the radome (dual = GNSS heading/RTK)
color([0.05,0.05,0.06]) for(p=[[0.115,-0.070],[0.080,0.062]]){
  translate([p[0],p[1],zt-0.008]) cylinder(h=0.010,r=0.027,$fn=40);
  translate([p[0],p[1],zt+0.002]) cylinder(h=0.004,r=0.006,$fn=16);   // centre nub
}

// side service / arming port: round knurled cap on the PORT (-Y) pod side, forward
translate([0.265,-0.106,-0.004]) rotate([90,0,0]){
  color([0.09,0.09,0.10]) cylinder(h=0.012,r=0.026,$fn=44);
  color([0.55,0.07,0.07]) translate([0,0,0.012]) cylinder(h=0.0015,r=0.016,$fn=36);  // red face
}

// draped coax cabling -- the "missing cables": over the port shoulder + down the sides
color([0.04,0.04,0.05]){
  cable([[0.20,-0.02,zt],[0.28,-0.06,zt-0.014],[0.35,-0.08,-0.03],[0.40,-0.07,-0.05]]);      // fwd -> over nose
  cable([[0.07,0.00,zt-0.002],[0.00,-0.04,zt-0.02],[-0.08,-0.09,-0.05],[-0.14,-0.11,-0.08]]); // aft -> wing-root TE
  cable([[0.12,-0.02,zt],[0.115,-0.070,zt-0.006]]);   // jumper to port puck
  cable([[0.09, 0.01,zt],[0.080, 0.062,zt-0.006]]);   // jumper to stbd puck
  cable([[0.19,-0.04,zt-0.004],[0.23,-0.08,-0.004],[0.262,-0.100,-0.004]]); // down-lead to side port
}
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
        _render(dirty_scad, P.setdefault("hero",os.path.join(tmp,"hero.png")), "0,0,0,76,0,200,500",(1300,900))
        _render(clean_scad, P.setdefault("top", os.path.join(tmp,"top.png")),  "0,0,0,0,0,0,500",  (900,760))
        _render(clean_scad, P.setdefault("side",os.path.join(tmp,"side.png")), "0,0,0,90,0,0,500", (1000,460))
        _render(clean_scad, P.setdefault("front",os.path.join(tmp,"front.png")),"0,0,0,90,0,90,500",(1000,420))
        print(f"rendered span={span:.3f} m chord={chord:.3f} m from the real scan")

        # ---- compose (match figure bg to the openscad dark scheme) ----
        heroimg=mpimg.imread(P["hero"]); bg=tuple(float(c) for c in heroimg[2,2,:3])
        fig=plt.figure(figsize=(14.2,8.0),dpi=135); fig.patch.set_facecolor(bg)
        fig.suptitle("Skywalker X8 — real airframe (3D scan of the EPO parts, scaled to 2120 mm span)",
                     color="#eaf0f6",fontsize=14.5,fontweight="bold",y=0.975)
        fig.text(0.5,0.930,"The dorsal GNSS/comms suite, side service port and draped coax are fitted to the real pod; "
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
        RAD=(0.93,0.93,0.95);PUCK=(0.05,0.05,0.06);DOME=(0.60,0.66,0.72);MNT=(0.07,0.07,0.08);PORT=(0.55,0.07,0.07);COAX=(0.04,0.04,0.05)
        FCM={"GNSS / datalink radome":("11.7",RAD),"GNSS puck ×2 (heading/RTK)":("9.2",PUCK),
             "GNSS dome (clear)":("2.1",DOME),"antenna mount / cradle":("4.1",MNT),
             "side service / arming port":("2.8",PORT),"draped coax cabling":("7.4",COAX)}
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
             f"L/Dmax {ldc:.1f} → {ldd:.1f}       cruise energy ≈ +12% (upper bound)")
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
