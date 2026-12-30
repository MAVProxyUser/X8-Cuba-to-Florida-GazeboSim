#!/usr/bin/env python3
"""
Render the Skywalker X8 to its REAL planform (not a stylised plank).  The wing
outline is lofted from x8_planform.json, which is the silhouette measured off a
true top-view photo of the X8 and scaled to the published 2120 mm span; the
aero reference values it must agree with are the NTNU/Gryte/Reinhardt figures
the sim uses (S=0.75 m^2, b=2.1 m, MAC=0.357 m -> AR=5.88).  Fitted to it is the
externally-mounted hardware from the reference photo (GPS puck, antenna whips,
draped wiring, shrink-wrapped FC) whose parasite drag the sim now accounts for
(excrescence_drag.py -> +dCD0; x8_build.py --dirty).

Out: plots/x8_model_dirty.png  and  plots/x8_model.obj (the exact dirty airframe)
Run: python3 render_model.py
"""
import os, math, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import excrescence_drag as ex

HERE=os.path.dirname(os.path.abspath(__file__))
L=np.array([-0.45,-0.25,0.86]); L=L/np.linalg.norm(L)
PF=json.load(open(os.path.join(HERE,"x8_planform.json")))

# airfoil + body thickness (fractions of local chord / absolute metres)
TC=0.052          # half-thickness / chord  -> ~10.4% t/c wing section
BELLY=0.090       # centre-pod belly depth (m) below the wing (from side view ~20% t/c body)
CROWN=0.022       # pod upper crown (m)
WLH=0.130         # winglet height (m)

# ---------- shading ----------
def shade(faces, base, amb=0.40, dif=0.60):
    base=np.array(base,float); out=[]
    for f in faces:
        p=np.array(f); n=np.cross(p[1]-p[0],p[2]-p[0]); nn=np.linalg.norm(n)
        inten=amb+dif*(abs(n.dot(L))/nn if nn>1e-12 else 0.0)
        c=np.clip(base*inten,0,1); out.append((c[0],c[1],c[2],1.0))
    return out

# ---------- generic surface helpers ----------
def surf_faces(X,Y,Z):
    f=[]; ns,nu=X.shape
    for i in range(ns-1):
        for j in range(nu-1):
            f.append([(X[i,j],Y[i,j],Z[i,j]),(X[i+1,j],Y[i+1,j],Z[i+1,j]),
                      (X[i+1,j+1],Y[i+1,j+1],Z[i+1,j+1]),(X[i,j+1],Y[i,j+1],Z[i,j+1])])
    return f
def ellipsoid(c,r,nu=20,nv=12,zmin=None):
    u=np.linspace(0,2*np.pi,nu); v=np.linspace(0,np.pi,nv); U,V=np.meshgrid(u,v)
    X=c[0]+r[0]*np.cos(U)*np.sin(V); Y=c[1]+r[1]*np.sin(U)*np.sin(V); Z=c[2]+r[2]*np.cos(V)
    f=surf_faces(X,Y,Z)
    return [q for q in f if (zmin is None or np.mean([p[2] for p in q])>=zmin)]
def dome(c,R,nu=16,nv=7):
    u=np.linspace(0,2*np.pi,nu); v=np.linspace(0,np.pi/2,nv); U,V=np.meshgrid(u,v)
    X=c[0]+R*np.cos(U)*np.sin(V); Y=c[1]+R*np.sin(U)*np.sin(V); Z=c[2]+R*np.cos(V)
    return surf_faces(X,Y,Z)
def cyl(p0,p1,r,n=14,caps=True):
    p0=np.array(p0,float); p1=np.array(p1,float); t=p1-p0; t/=np.linalg.norm(t)
    up=np.array([0,0,1.0]) if abs(t[2])<0.9 else np.array([1.0,0,0])
    rg=np.cross(t,up); rg/=np.linalg.norm(rg); u2=np.cross(rg,t)
    th=np.linspace(0,2*np.pi,n,endpoint=False)
    ring=lambda P:[P+r*(math.cos(a)*rg+math.sin(a)*u2) for a in th]
    r0=ring(p0); r1=ring(p1); f=[]
    for i in range(n):
        j=(i+1)%n; f.append([tuple(r0[i]),tuple(r0[j]),tuple(r1[j]),tuple(r1[i])])
    if caps: f+=[[tuple(p) for p in r1],[tuple(p) for p in r0[::-1]]]
    return f
def bez(P,n=14):
    P=[np.array(p,float) for p in P]; out=[]
    for i in range(n+1):
        t=i/n; a=P
        while len(a)>1: a=[a[k]*(1-t)+a[k+1]*t for k in range(len(a)-1)]
        out.append(a[0])
    return out
def tube(pts,r,n=9):
    f=[];
    for k in range(len(pts)-1): f+=cyl(pts[k],pts[k+1],r,n=n,caps=False)
    return f

# ---------- X8 loft from the measured planform ----------
def airframe():
    st=[s for s in PF["stations"]]
    st.sort(key=lambda s:s["y"])
    # keep wing stations with real chord; remember outer tips for winglets
    good=[s for s in st if s["chord"]>0.055]
    ys=np.array([s["y"] for s in good])
    xF=np.array([-s["x_le"] for s in good])     # nose/front (+x forward)
    xR=np.array([-s["x_te"] for s in good])     # trailing edge
    ch=xF-xR
    # anchor chord scale to the paper's reference area S=0.75 m^2 (the photo's
    # top view foreshortens chord ~20%); keeps the measured taper, fixes the area
    # and brings root chord to ~0.84 m, consistent with the 790 mm fuselage.
    S0=sum(0.5*(ch[i]+ch[i-1])*abs(ys[i]-ys[i-1]) for i in range(1,len(ch)))
    k=0.75/S0; xF*=k; xR*=k; ch*=k
    nu=26; u=np.linspace(0,1,nu)
    shp=(1-(2*u-1)**2)**0.60
    win=np.clip(1-abs(2*u-0.9),0,1)              # chordwise window for the pod bump
    ns=len(good)
    X=np.zeros((ns,nu)); Y=np.zeros((ns,nu)); ZT=np.zeros((ns,nu)); ZB=np.zeros((ns,nu))
    S_area=0.0
    for i in range(ns):
        g=math.exp(-(ys[i]/0.17)**2); gc=math.exp(-(ys[i]/0.12)**2)
        ht=TC*ch[i]*shp
        X[i]=xF[i]-u*ch[i]; Y[i]=ys[i]
        ZT[i]= ht + CROWN*gc*win
        ZB[i]= -0.45*ht - BELLY*g*win
        if i>0: S_area+=0.5*(ch[i]+ch[i-1])*abs(ys[i]-ys[i-1])
    faces=surf_faces(X,Y,ZT)+surf_faces(X,Y,ZB)
    # trailing-edge + leading-edge closers
    for i in range(ns-1):
        faces.append([(X[i,-1],Y[i,-1],ZT[i,-1]),(X[i+1,-1],Y[i+1,-1],ZT[i+1,-1]),
                      (X[i+1,-1],Y[i+1,-1],ZB[i+1,-1]),(X[i,-1],Y[i,-1],ZB[i,-1])])
        faces.append([(X[i,0],Y[i,0],ZT[i,0]),(X[i+1,0],Y[i+1,0],ZT[i+1,0]),
                      (X[i+1,0],Y[i+1,0],ZB[i+1,0]),(X[i,0],Y[i,0],ZB[i,0])])
    # tip caps + upswept winglets at both ends (tapered + swept, like the X8)
    wl=[]
    for end in (0,-1):
        for j in range(nu-1):
            faces.append([(X[end,j],Y[end,j],ZT[end,j]),(X[end,j+1],Y[end,j+1],ZT[end,j+1]),
                          (X[end,j+1],Y[end,j+1],ZB[end,j+1]),(X[end,j],Y[end,j],ZB[end,j])])
        yt=Y[end,0]; s=1.0 if yt>0 else -1.0
        xf=X[end,0]; xr=X[end,-1]; base_c=xf-xr
        # X8 winglet: rises ~VERTICALLY at the tip (barely any outboard splay),
        # swept aft, tapered -- not a flared-out panel.
        topc=0.50*base_c; xc=0.5*(xf+xr)-0.11*base_c        # swept aft
        ywl=yt+0.004*s                                      # essentially vertical
        zb=0.5*(ZT[end,0]+ZB[end,0])
        tle=(xc+topc/2, ywl, zb+WLH); tte=(xc-topc/2, ywl, zb+WLH*0.86)
        wl.append([(xf,yt,ZT[end,0]),(xr,yt,ZB[end,-1]),tte,tle])             # outer face
        wl.append([(xf,yt,ZB[end,0]),(xr,yt,ZB[end,-1]),tte,tle])             # inner face (thin)
    return faces, wl, S_area, (xF[ns//2], xR[ns//2], float(ZT[ns//2].max()))

def main():
    _, f_total, dcd0 = ex.buildup()
    cd0_clean=ex.CD0_CLEAN; cd0_dirty=cd0_clean+dcd0
    ldc,ldd=ex.ld_max(cd0_clean),ex.ld_max(cd0_dirty)
    wing, winglets, S_area, (xnose,xte,ztop)=airframe()
    print(f"lofted planform area ~{S_area:.3f} m^2 (sim/paper S=0.75); root chord {xnose-xte:.3f} m; "
          f"nose x={xnose:.3f} TE x={xte:.3f}")

    ORANGE=(0.92,0.35,0.11); WHITE=(0.93,0.93,0.93)
    BLACK=(0.06,0.06,0.07); DGREY=(0.13,0.13,0.15); WIRE=(0.09,0.09,0.10); ANT=(0.82,0.82,0.86)

    groups=[]                     # (faces, base)
    groups.append((wing,ORANGE)); groups.append((winglets,ORANGE))
    # orange tape stripes (echo the photo): two chordwise-ish bands near the wing root
    # -- skipped as separate geometry; colour carries the read.
    zt=max(ztop,0.05); gx=0.03                              # cluster on the forward pod
    groups.append((cyl((gx,0,zt),(gx,0,zt+0.012),0.028),BLACK))                  # GPS puck (LOW disc)
    groups.append((dome((gx,0,zt+0.012),0.019),BLACK))                          # slight dome, not a hemisphere
    groups.append((cyl((gx+0.055,0,zt),(gx+0.055,0,zt+0.010),0.010),(0.03,0.03,0.03)))  # power button (fwd of puck)
    groups.append((ellipsoid((0.135,0,zt+0.002),(0.070,0.042,0.022),zmin=zt-0.01),DGREY)) # FC hump (aft, by wing root)
    groups.append((cyl((gx+0.015,0.022,zt),(gx-0.03,0.028,zt+0.075),0.0016),ANT))   # antenna L: SHORT, raked aft
    groups.append((cyl((gx+0.005,-0.022,zt),(gx-0.04,-0.028,zt+0.070),0.0016),ANT))  # antenna R
    for yo in (0.006,0.018,0.030):                                              # wiring loom: drapes aft + over one side
        groups.append((tube(bez([(0.15,0.0,zt+0.004),(0.09,yo,zt+0.016),
                     (gx,yo+0.01,zt+0.010),(-0.05,yo+0.04,zt-0.015)]),0.0022),WIRE))

    # ---- OBJ export (the exact dirty airframe) ----
    objp=os.path.join(HERE,"plots","x8_model.obj"); vi=1
    with open(objp,"w") as o:
        o.write("# Skywalker X8 (dirty airframe) - lofted from measured planform; span 2.12 m\n")
        for faces,_ in groups:
            for f in faces:
                for v in f: o.write(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}\n")
                o.write("f "+" ".join(str(vi+k) for k in range(len(f)))+"\n"); vi+=len(f)
    print("wrote",objp)

    fig=plt.figure(figsize=(14.2,6.8),dpi=135); fig.patch.set_facecolor("#0c0f14")
    fig.suptitle("Skywalker X8 — true planform (2.12 m span) with the external hardware fitted",
                 color="#eaf0f6",fontsize=14,fontweight="bold",y=0.975)
    fig.text(0.5,0.925,"Wing outline lofted from the measured top-view silhouette (x8_planform.json); "
             "area ≈ S=0.75 m². The fitted GPS/antenna/wiring/FC adds +ΔCD0 parasite drag to the sim.",
             color="#5ec8ff",fontsize=9,ha="center")

    def paint(ax,xr,yr,zr,elev,azim):
        ax.computed_zorder=False          # else the big pod paints over the small hardware
        for gi,(faces,base) in enumerate(groups):
            zo = 1 if gi<2 else 10        # wing/winglets under; hardware on top
            pc=Poly3DCollection(faces,facecolors=shade(faces,base),
                                edgecolors=(0,0,0,0.10),linewidths=0.12)
            pc.set_zorder(zo); ax.add_collection3d(pc)
        ax.set_xlim(*xr); ax.set_ylim(*yr); ax.set_zlim(*zr)
        ax.set_box_aspect((xr[1]-xr[0],yr[1]-yr[0],zr[1]-zr[0]))
        ax.view_init(elev=elev,azim=azim); ax.set_axis_off(); ax.set_facecolor("#0c0f14")

    ax1=fig.add_subplot(1,2,1,projection="3d")
    paint(ax1,(-0.55,0.55),(-1.15,1.15),(-0.35,0.35),elev=20,azim=-62)
    ax1.set_title("Full airframe (3/4 view)",color="#9fb0bf",fontsize=9.5,pad=-6)

    ax2=fig.add_subplot(1,2,2,projection="3d")
    paint(ax2,(-0.18,0.34),(-0.17,0.17),(-0.04,0.28),elev=40,azim=-66)
    ax2.set_title("Centre-pod detail (looking down on the top deck)",color="#ffd23f",fontsize=9.5,pad=-6)
    FCM2={"GPS puck":"4.6","FC / avionics (shrink)":"11.7","power button":"2.8",
          "antenna whip ×2":"5.3","wiring loom":"6.0"}
    HLC={"GPS puck":BLACK,"FC / avionics (shrink)":DGREY,"power button":(0.02,0.02,0.02),
         "antenna whip ×2":ANT,"wiring loom":WIRE}
    hs=[Patch(facecolor=HLC[k],edgecolor="#555",label=f"{k}   —   f≈{FCM2[k]} cm²") for k in FCM2]
    ax2.legend(handles=hs,loc="upper left",bbox_to_anchor=(-0.04,0.98),fontsize=7.3,framealpha=0.92,
               facecolor="#0e1218",edgecolor="#2b3640",labelcolor="#eaf0f6",
               title="externally mounted (drag-accounted)",title_fontsize=7.6
               ).get_title().set_color("#8a98a6")

    cap=(f"Drag buildup (excrescence_drag.py):   Σf = {f_total*1e4:.1f} cm²   →   "
         f"ΔCD0 = +{dcd0:.4f} (+{dcd0/cd0_clean*100:.0f}%)       CD0 {cd0_clean:.4f} → {cd0_dirty:.4f}       "
         f"L/Dmax {ldc:.1f} → {ldd:.1f}       cruise energy ≈ +9% (upper bound)")
    fig.text(0.5,0.055,cap,color="#cfe0ee",fontsize=8.8,ha="center",
             bbox=dict(boxstyle="round,pad=0.5",fc=(0.06,0.08,0.11,0.95),ec="#2b3640",lw=1))
    fig.text(0.5,0.015,"Planform measured from a real X8 photo, scaled to the published 2120 mm span; "
             "η is already anchored to a real, dirty 113 km flight.",color="#7a8794",fontsize=7.8,ha="center")
    fig.subplots_adjust(left=0.0,right=1.0,top=0.9,bottom=0.1,wspace=0.0)
    out=os.path.join(HERE,"plots","x8_model_dirty.png")
    fig.savefig(out,facecolor=fig.get_facecolor(),dpi=135); print("wrote",out)

if __name__=="__main__":
    main()
