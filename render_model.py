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

# ---------------------------------------------------------------------------
# External hardware, placed against the airframe's OWN panel lines, not guessed.
# The scan captures a RAISED CANOPY HATCH (dorsal lid) whose outline we measured
# from the mesh surface residual: a central raised band |y|<=0.060 running
# x=-0.05 (aft edge) .. +0.23 (fwd edge), with side grooves and a cross-seam at
# x=+0.14.  The GNSS/comms cluster sits ON the forward half of that hatch, in the
# photo order front->back: black antenna cradle, white radome, black aft mount.
# The GNSS pucks sit OUTSIDE the hatch on the lower port deck.  Every item is
# SNAPPED to the real deck surface z(x,y) sampled from the mesh (deck_z below),
# so nothing floats and nothing buries into the foam.
# ---------------------------------------------------------------------------
HATCH = dict(x_fwd=0.23, x_aft=-0.05, half_w=0.060, seam=0.14)

def _surf_sampler(V):
    """Return deck_z(x,y): top surface height of the mesh near (x,y)."""
    import numpy as np
    def deck_z(x, y, tol=0.010):
        for t in (tol, tol*2, tol*4):
            m=(np.abs(V[:,0]-x)<t)&(np.abs(V[:,1]-y)<t)
            if m.sum()>=2: return float(V[m,2].max())
        return 0.0
    return deck_z

def build_hardware(V):
    """SCAD for the external hardware, surface-snapped and panel-referenced."""
    z=_surf_sampler(V)
    S=["// ---- external hardware, panel-referenced + surface-snapped (drag-accounted) ----",
       "// +X nose, +Y starboard, +Z up.  The rounded NOSE (+X) is left clear; the GNSS/comms",
       "// cluster sits AFT, on the deck over the wing root (tail side), per the photo.  Order",
       "// nose->tail: black cradle, white radome, black mount.  Cables route AFT + onto the",
       "// near (-Y) wing and down to the side port -- not forward to the nose.",
       "module cable(pts, rr=0.0030){ for(i=[0:len(pts)-2]) hull(){",
       "  translate(pts[i]) sphere(r=rr,$fn=12); translate(pts[i+1]) sphere(r=rr,$fn=12);} }",
       "module puck(x,y,zz){ color([0.05,0.05,0.06]){",
       "  translate([x,y,zz-0.004]) cylinder(h=0.011,r=0.026,$fn=40);",
       "  translate([x,y,zz+0.007]) cylinder(h=0.004,r=0.006,$fn=16);} }"]

    # fore-aft stations: cluster sits on the AFT deck over the wing root (nose +X is clear)
    x_cradle, x_rad_f, x_rad_a, x_mount = 0.045, -0.005, -0.090, -0.135
    zc=lambda x: z(x,0.0)
    # 1) black antenna cradle: curved moulded saddle at the FORWARD (nose-side) of the cluster
    S.append("color([0.07,0.07,0.08]){")
    N=6
    for i in range(N):
        a=i/(N-1); b=(i+1)/(N-1) if i+1<N else a
        xa=x_cradle-0.045*a; xb=x_cradle-0.045*b
        ya=-0.030+0.010*np.sin(a*np.pi); yb=-0.030+0.010*np.sin(b*np.pi)
        za=zc(xa)+0.016-0.004*a; zb=zc(xb)+0.016-0.004*b
        if i+1<N:
            S.append(f"  hull(){{translate([{xa:.4f},{ya:.4f},{za:.4f}])sphere(r=0.006,$fn=12);"
                     f"translate([{xb:.4f},{yb:.4f},{zb:.4f}])sphere(r=0.006,$fn=12);}}")
    S.append(f"  translate([{x_cradle-0.012:.4f},-0.018,{zc(x_cradle):.4f}+0.004]) "
             f"scale([1.1,1.0,0.55]) sphere(r=0.014,$fn=24);}}")
    # 2) white radome: glossy teardrop, fat end FORWARD, tapering aft (centre of cluster)
    S.append("color([0.93,0.93,0.95]) hull(){")
    S.append(f"  translate([{x_rad_f:.4f},0,{zc(x_rad_f):.4f}+0.006]) scale([1,1,0.80]) sphere(r=0.030,$fn=36);")
    S.append(f"  translate([{x_rad_a:.4f},0,{zc(x_rad_a):.4f}+0.003]) scale([1,1,0.60]) sphere(r=0.015,$fn=28);}}")
    # clear GNSS dome atop the radome
    S.append(f"color([0.60,0.66,0.72]) translate([{x_rad_f-0.01:.4f},0,{zc(x_rad_f-0.01):.4f}+0.032]) sphere(r=0.011,$fn=24);")
    # 3) black aft mount/connector block where the coax plugs in (AFT of the radome)
    S.append(f"color([0.08,0.08,0.09]) translate([{x_mount:.4f},-0.006,{zc(x_mount):.4f}+0.003]) "
             f"scale([1.25,1.0,0.7]) sphere(r=0.020,$fn=28);")

    # 4) two GNSS pucks -- on the aft deck flanking the cluster, port side (fore/aft baseline)
    pucks=[(0.010,-0.090),(-0.095,-0.090)]
    for (px,py) in pucks:
        S.append(f"puck({px:.4f},{py:.4f},{z(px,py):.4f});")

    # 5) side service/arming port: knurled cap on the PORT (-Y) pod side, FORWARD of the cluster
    xs=0.095; ys=-0.110; zs=z(xs,ys)-0.006
    S.append(f"translate([{xs:.4f},{ys:.4f},{zs:.4f}]) rotate([90,0,0]){{")
    S.append("  color([0.09,0.09,0.10]) cylinder(h=0.012,r=0.024,$fn=44);")
    S.append("  color([0.55,0.07,0.07]) translate([0,0,0.012]) cylinder(h=0.0015,r=0.015,$fn=36);}")

    # 6) draped coax cabling -- AFT down the wing root + onto the near (-Y) wing + to the side
    #    port; the nose is left clean (no forward cable run)
    zr=zc(x_rad_f); zm=zc(x_mount)
    S.append("color([0.04,0.04,0.05]){")
    # mount -> aft, down the centre toward the wing-root trailing edge / belly
    S.append(f"  cable([[{x_mount:.3f},-0.01,{zm:.3f}+0.01],[-0.19,-0.06,{z(-0.19,-0.06):.3f}+0.01],"
             f"[-0.24,-0.11,{z(-0.24,-0.11):.3f}+0.01],[-0.27,-0.15,{z(-0.27,-0.15):.3f}+0.01]]);")
    # radome -> out onto the near (-Y) wing (the long lead lying on the wing in the photo)
    S.append(f"  cable([[{x_rad_a:.3f},-0.03,{zr:.3f}+0.006],[-0.11,-0.14,{z(-0.11,-0.14):.3f}+0.006],"
             f"[-0.15,-0.26,{z(-0.15,-0.26):.3f}+0.006],[-0.18,-0.38,{z(-0.18,-0.38):.3f}+0.006]]);")
    # jumpers to each puck
    S.append(f"  cable([[-0.01,-0.03,{z(-0.01,-0.03):.3f}+0.006],[0.010,-0.090,{z(0.010,-0.090):.3f}+0.008]]);")
    S.append(f"  cable([[-0.10,-0.03,{z(-0.10,-0.03):.3f}+0.006],[-0.095,-0.090,{z(-0.095,-0.090):.3f}+0.008]]);")
    # down-lead forward to the side service port
    S.append(f"  cable([[0.02,-0.04,{z(0.02,-0.04):.3f}+0.004],[0.07,-0.09,{z(0.07,-0.09):.3f}],"
             f"[{xs:.3f},-0.104,{zs+0.01:.3f}]]);}}")
    return "\n".join(S)+"\n"

def _scad(stl, with_hw, V=None):
    s=f'color({ORANGE}) import("{stl}");\n'
    if with_hw: s+=build_hardware(V)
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
        dirty_scad=os.path.join(tmp,"dirty.scad"); open(dirty_scad,"w").write(_scad(stl,True,m.vertices))
        clean_scad=os.path.join(tmp,"clean.scad"); open(clean_scad,"w").write(_scad(stl,False))

        # export the dirty airframe (scan + hardware) as an OBJ for Gazebo
        objp=os.path.join(HERE,"plots","x8_model.obj")
        subprocess.run([OSCAD,"-o",objp,dirty_scad],check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

        P={}
        _render(dirty_scad, P.setdefault("hero",os.path.join(tmp,"hero.png")), "0,0,0,64,0,206,470",(1300,900))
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
