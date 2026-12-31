#!/usr/bin/env python3
"""
Render an MP4 of the X8 Florida->Cuba crossing from logs/herocross.csv.
Map of the Straits of Florida (Key West + Cuba), moving aircraft along the
flown path, and a live HUD: flight time, distance, airspeed, power, energy,
and a draining battery gauge.  Stylised coastlines (cartopy not installed).
"""
import csv, math, argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Circle
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.animation as manim

plt.rcParams["animation.ffmpeg_path"] = "/opt/homebrew/bin/ffmpeg"
plt.rcParams["font.family"] = "DejaVu Sans"

ap = argparse.ArgumentParser()
ap.add_argument("--csv", default="logs/herocross.csv")
ap.add_argument("--out", default="plots/herocross.mp4")
ap.add_argument("--frames", type=int, default=640)
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--dpi", type=int, default=100)
ap.add_argument("--auw", type=float, default=4.5)       # all-up weight (kg)
ap.add_argument("--payload", type=float, default=1.1)    # payload (kg)
ap.add_argument("--pack-wh", type=float, default=495.0)  # Li-ion pack energy (Wh)
ap.add_argument("--whkg", type=float, default=225.0)     # chemistry Wh/kg (for batt mass)
ap.add_argument("--tag", default="")                     # banner tag, e.g. "FULL PAYLOAD"
ap.add_argument("--direction", default="south", choices=["south","north"],
                help="south = Key West->Cuba (fly down); north = Cuba->Key West (fly up). "
                     "Calm crossings are direction-symmetric, so the same flight CSV is "
                     "reused and only the map/labels flip.")
ap.add_argument("--oracle-energy", action="store_true",
                help="Show REAL-WORLD-calibrated energy: recompute power/energy from the "
                     "oracle drag polar at the flown airspeed (eta 0.48, calibrated to the "
                     "real 113 km flight) instead of the sim's own ~6%-leaner integration. "
                     "This is the honest feasibility figure; the sim is slightly optimistic.")
ap.add_argument("--eta", type=float, default=0.48)       # real-world-calibrated efficiency
ap.add_argument("--cd0", type=float, default=0.0236)     # oracle zero-lift drag
ap.add_argument("--e",   type=float, default=0.61)       # wind-tunnel-fit Oswald (parabolic polar)
A = ap.parse_args()

# ---------- load flight ----------
t=[]; x=[]; z=[]; Va=[]; Vg=[]; P=[]; E=[]
with open(A.csv) as f:
    for r in csv.DictReader(f):
        t.append(float(r["t"])); x.append(float(r["x"])); z.append(float(r["z"]))
        Va.append(float(r["Va"])); Vg.append(float(r["Vg"]))
        P.append(float(r["P"]));  E.append(float(r["E_Wh"]))
t=np.array(t); x=np.array(x); z=np.array(z)
Va=np.array(Va); Vg=np.array(Vg); P=np.array(P); E=np.array(E)
N=len(t)
TOTAL_KM=150.0
zc=np.median(z[t>120])                        # cruise reference for hold readout

# Replace the sim's own (slightly optimistic) energy integration with the real-world-
# calibrated ORACLE energy on the ACTUAL flown trajectory: power = (polar drag @ flown
# airspeed * V + climb) / eta. The sim supplies the trajectory and dynamics; the real
# calibration (eta from the logged 113 km flight) supplies the powertrain, so this is the
# honest energy the aircraft would really burn on exactly this path.
if A.oracle_energy:
    RHO_,S_,G_ = 1.225, 0.75, 9.81
    AR_ = 2.1*2.1/S_
    k_  = 1.0/(math.pi*A.e*AR_)
    m_  = A.auw
    Pn = np.zeros(N); En = np.zeros(N)
    for i in range(N):
        V = max(Va[i], 1.0)
        CL = m_*G_/(0.5*RHO_*V*V*S_); CD = A.cd0 + k_*CL*CL
        D  = 0.5*RHO_*V*V*S_*CD
        vz = 0.0 if i==0 else (z[i]-z[i-1])/max(t[i]-t[i-1], 1e-3)
        Pn[i] = (D*V + m_*G_*max(vz, 0.0))/A.eta           # no regen credit on descent
        En[i] = (En[i-1] if i>0 else 0.0) + Pn[i]*(0.0 if i==0 else (t[i]-t[i-1]))/3600.0
    P, E = Pn, En
    print(f"[oracle-energy] recomputed: total {E[-1]:.0f} Wh at eta {A.eta}, AUW {m_:.2f} kg")

# ---------- battery model ----------
PACK_WH   = A.pack_wh
BATT_KG   = PACK_WH/A.whkg
RES_FRAC  = 0.20      # 20% reserve floor
RES_WH    = PACK_WH*RES_FRAC

# ---------- geography (equirectangular) ----------
lat0,lon0 = 24.555,-81.78          # Key West (launch)
latm = 23.9
kN = 110.95
kE = 110.95*math.cos(math.radians(latm))
cross_deg = TOTAL_KM/kN
cuba_lat  = lat0 - cross_deg          # Cuba coast = the crossing's far end
NORTH = (A.direction == "north")
if NORTH:                             # Cuba -> Key West: start low, fly up
    lat_start, lat_end, sgn = cuba_lat, lat0, +1.0
else:                                 # Key West -> Cuba: start high, fly down
    lat_start, lat_end, sgn = lat0, cuba_lat, -1.0
LON_MIN,LON_MAX = -82.98,-80.82
LAT_MIN,LAT_MAX = 22.78, 25.03
ASPECT = 1.0/math.cos(math.radians(latm))

def latf(frac):  # latitude at fraction of crossing
    return lat_start + sgn*frac*cross_deg

# ---------- figure ----------
FIGW,FIGH = 12.8,7.2
fig = plt.figure(figsize=(FIGW,FIGH), dpi=A.dpi)
fig.patch.set_facecolor("#0c0f14")
gs = fig.add_gridspec(1,2, width_ratios=[1.95,1.0], left=0.0,right=1.0,
                      top=1.0,bottom=0.0,wspace=0.0)
axm = fig.add_subplot(gs[0,0]); axh = fig.add_subplot(gs[0,1])

# ===== MAP =====
axm.set_xlim(LON_MIN,LON_MAX); axm.set_ylim(LAT_MIN,LAT_MAX)
axm.set_aspect(ASPECT); axm.axis("off")

# sea gradient
sea = LinearSegmentedColormap.from_list("sea",["#123a57","#17567f","#1d7aa8"])
grad = np.linspace(0,1,256).reshape(-1,1)
axm.imshow(grad, extent=[LON_MIN,LON_MAX,LAT_MIN,LAT_MAX], origin="lower",
           cmap=sea, aspect="auto", zorder=0)

# graticule
for lo in np.arange(-83,-80.5,0.5):
    if LON_MIN<lo<LON_MAX:
        axm.plot([lo,lo],[LAT_MIN,LAT_MAX],color="w",alpha=.08,lw=.8,zorder=1)
        axm.text(lo,LAT_MIN+0.03,f"{abs(lo):.1f}°W",color="w",alpha=.35,
                 fontsize=7,ha="center",va="bottom",zorder=1)
for la in np.arange(23,25.1,0.5):
    if LAT_MIN<la<LAT_MAX:
        axm.plot([LON_MIN,LON_MAX],[la,la],color="w",alpha=.08,lw=.8,zorder=1)
        axm.text(LON_MIN+0.02,la,f"{la:.1f}°N",color="w",alpha=.35,
                 fontsize=7,ha="left",va="bottom",zorder=1)

TAN="#c9b98f"; TANE="#9c8f68"
# Cuba
cuba_coast=[(-82.98,23.00),(-82.6,22.97),(-82.38,23.15),(-82.18,23.07),
            (-82.0,23.12),(-81.86,23.19),(-81.78,23.205),(-81.62,23.17),
            (-81.4,23.13),(-81.15,23.07),(-80.9,23.05),(-80.82,23.04)]
cuba=cuba_coast+[(-80.82,LAT_MIN),(-82.98,LAT_MIN)]
axm.add_patch(Polygon(cuba,closed=True,facecolor=TAN,edgecolor=TANE,lw=1.5,zorder=3))
axm.text(-82.0,22.93,"C U B A",color="#5f553c",fontsize=20,fontweight="bold",
         ha="center",va="center",zorder=4,alpha=.9,family="DejaVu Sans")
# Havana
axm.plot(-82.38,23.13,"o",ms=6,mfc="#e8e8e8",mec="#333",mew=1,zorder=5)
axm.text(-82.36,23.13,"  Havana",color="#1c1c1c",fontsize=9,fontweight="bold",
         ha="left",va="center",zorder=5)
axm.text(-81.5,23.11,"Varadero / Matanzas coast",color="#3a3420",fontsize=7.5,
         ha="center",va="center",zorder=5,style="italic",alpha=.8)

# Florida keys
kw=[(-81.86,24.52),(-81.72,24.52),(-81.70,24.60),(-81.84,24.61)]
axm.add_patch(Polygon(kw,closed=True,facecolor=TAN,edgecolor=TANE,lw=1.4,zorder=3))
keys=[(-81.84,24.60),(-81.4,24.66),(-80.95,24.74),(-80.82,24.80),
      (-80.82,24.90),(-81.0,24.86),(-81.5,24.74),(-81.86,24.66)]
axm.add_patch(Polygon(keys,closed=True,facecolor=TAN,edgecolor=TANE,lw=1.4,zorder=3))
for lo,la in [(-81.55,24.63),(-81.25,24.66),(-80.98,24.70)]:
    axm.add_patch(Circle((lo,la),0.018,facecolor=TAN,edgecolor=TANE,lw=1,zorder=3))
# Florida peninsula hint (top-right): Homestead / Miami side
fl=[(-80.95,25.03),(-80.82,25.03),(-80.82,24.82),(-80.95,24.88)]
axm.add_patch(Polygon(fl,closed=True,facecolor=TAN,edgecolor=TANE,lw=1.2,zorder=3))
axm.text(-81.2,24.93,"FLORIDA  KEYS",color="#f0e6c8",
         fontsize=9,fontweight="bold",ha="center",rotation=-14,zorder=4,alpha=.95)
axm.text(-81.9,24.49,"Key West",color="#f4f4f4",fontsize=10,fontweight="bold",
         ha="center",va="top",zorder=6)

axm.text((LON_MIN+LON_MAX)/2-0.15,24.0,"Straits of Florida",color="#cfe8ff",
         fontsize=13,style="italic",ha="center",va="center",alpha=.7,zorder=2)

# planned path (dashed) + launch marker
axm.plot([lon0,lon0],[lat0,cuba_lat],color="#ffffff",lw=1.4,ls=(0,(5,4)),
         alpha=.55,zorder=4)
axm.plot(lon0,lat_start,"o",ms=9,mfc="#ffd23f",mec="#222",mew=1.4,zorder=7)  # launch
axm.plot(lon0,lat_end,"*",ms=16,mfc="#ff5a5a",mec="#222",mew=1,zorder=7)      # destination
axm.text(lon0+0.05,(lat0+cuba_lat)/2,"~150 km · 93 mi",color="#eaf4ff",
         fontsize=9,rotation=90,va="center",ha="left",alpha=.8,zorder=4)

# scale bar (50 km)
sb_km=50.0; sb_deg=sb_km/kE
sx0=LON_MIN+0.12; sy=LAT_MIN+0.12
axm.plot([sx0,sx0+sb_deg],[sy,sy],color="w",lw=3,zorder=8,solid_capstyle="butt")
axm.text(sx0+sb_deg/2,sy+0.03,"50 km",color="w",fontsize=8,ha="center",zorder=8)
# compass
cx,cy=LON_MAX-0.14,LAT_MAX-0.16
axm.annotate("",xy=(cx,cy+0.11),xytext=(cx,cy-0.02),
             arrowprops=dict(arrowstyle="-|>",color="w",lw=2),zorder=8)
axm.text(cx,cy+0.14,"N",color="w",fontsize=10,fontweight="bold",ha="center",zorder=8)

# dynamic map artists
flown,=axm.plot([],[],color="#39ff9a",lw=3.2,zorder=6,solid_capstyle="round")
glow=Circle((lon0,lat_start),0.055,facecolor="#ffe98a",alpha=.0,zorder=7); axm.add_patch(glow)
plane=Polygon([[lon0,lat_start]],closed=True,facecolor="#ffd23f",edgecolor="#111",
              lw=1.2,zorder=9); axm.add_patch(plane)

def plane_xy(lat):
    s=0.052*sgn    # nose points the way we fly: south (sgn<0) or north (sgn>0)
    w=0.62*abs(s)
    return [[lon0,lat+s],[lon0-w,lat-0.5*s],[lon0,lat-0.22*s],[lon0+w,lat-0.5*s]]

# ===== HUD =====
axh.set_xlim(0,1); axh.set_ylim(0,1); axh.axis("off")
axh.add_patch(Rectangle((0,0),1,1,facecolor="#0c0f14",edgecolor="none",zorder=0))
axh.plot([0.02,0.02],[0.02,0.98],color="#39ff9a",lw=3,alpha=.5)
INK="#eaf0f6"; DIM="#8a98a6"; ACC="#5ec8ff"

axh.text(0.07,0.965,"SKYWALKER X8",color=INK,fontsize=17,fontweight="bold",va="top")
_sub = "Cuba → Florida · Straits crossing" if NORTH else "Florida → Cuba · Straits crossing"
axh.text(0.07,0.925,_sub,color=ACC,fontsize=11,va="top")
axh.text(0.07,0.893,f"AUW {A.auw:.2f} kg · payload {A.payload:.2f} kg · Li-ion {BATT_KG:.2f} kg",
         color=DIM,fontsize=8.5,va="top")
if A.tag:
    axh.text(0.93,0.925,A.tag,color="#ffd23f",fontsize=11,fontweight="bold",
             va="top",ha="right")
axh.plot([0.07,0.93],[0.872,0.872],color="#26303a",lw=1)

rows=[("ELAPSED  (flight time)","clk"),
      ("DISTANCE","dist"),
      ("AIRSPEED","spd"),
      ("POWER","pow"),
      ("ENERGY USED","en")]
ry=[0.822,0.748,0.686,0.624,0.562]
val={}
for (lab,key),y in zip(rows,ry):
    axh.text(0.08,y,lab,color=DIM,fontsize=9,va="center")
    val[key]=axh.text(0.92,y,"",color=INK,fontsize=14,fontweight="bold",
                      va="center",ha="right",family="DejaVu Sans Mono")

# distance progress bar
pbx,pbw,pby,pbh=0.08,0.84,0.515,0.018
axh.add_patch(Rectangle((pbx,pby),pbw,pbh,facecolor="#20262d",edgecolor="none"))
pbar=Rectangle((pbx,pby),0,pbh,facecolor="#39ff9a",edgecolor="none"); axh.add_patch(pbar)

# battery
axh.text(0.08,0.455,"BATTERY REMAINING",color=DIM,fontsize=9,va="center")
bx0,bw,by0,bh=0.08,0.74,0.345,0.072
axh.add_patch(FancyBboxPatch((bx0,by0),bw,bh,boxstyle="round,pad=0.004,rounding_size=0.01",
              facecolor="#161b22",edgecolor="#49555f",lw=1.6))
axh.add_patch(Rectangle((bx0+bw,by0+bh*0.28),0.016,bh*0.44,facecolor="#49555f",edgecolor="none"))
# reserve zone (left 20%)
axh.add_patch(Rectangle((bx0,by0),0.20*bw,bh,facecolor="#f2555a",alpha=.18,edgecolor="none"))
axh.plot([bx0+0.20*bw,bx0+0.20*bw],[by0,by0+bh],color="#f2555a",lw=1,alpha=.6)
axh.text(bx0+0.20*bw,by0-0.012,"20% reserve",color="#f2555a",fontsize=7,
         ha="center",va="top",alpha=.85)
bfill=Rectangle((bx0+0.003,by0+0.004),0,bh-0.008,facecolor="#2ec27e",edgecolor="none")
axh.add_patch(bfill)
import matplotlib.patheffects as pe
bpct=axh.text(bx0+bw/2,by0+bh/2,"",color="#ffffff",fontsize=16,fontweight="bold",
              ha="center",va="center",zorder=5,
              path_effects=[pe.withStroke(linewidth=3,foreground="#0c0f14")])
bwh=axh.text(0.08,0.300,"",color=INK,fontsize=10,va="center")
bmar=axh.text(0.08,0.270,"",color="#39ff9a",fontsize=9,va="center")

axh.plot([0.07,0.93],[0.228,0.228],color="#26303a",lw=1)
altline=axh.text(0.08,0.192,"",color=DIM,fontsize=9.5,va="center")
axh.text(0.08,0.095,"Model + Gazebo-validated flight.",color=DIM,fontsize=8,va="center")
axh.text(0.08,0.068,"Playback accelerated; clock = real flight time.",
         color=DIM,fontsize=8,va="center")
status=axh.text(0.08,0.030,"IN FLIGHT",color="#ffd23f",fontsize=10,fontweight="bold",va="center")

def battery_color(fr):
    if fr>0.40: return "#2ec27e"
    if fr>0.20: return "#f1b24a"
    return "#f2555a"

def hms(sec):
    sec=int(sec); h=sec//3600; m=(sec%3600)//60; s=sec%60
    return f"{h}:{m:02d}:{s:02d}"

# frame -> row index (even over time), plus end hold
MOVE=A.frames
idxs=[int(round(k/(MOVE-1)*(N-1))) for k in range(MOVE)]
idxs+=[N-1]*A.fps          # 1 s hold on arrival

writer=manim.FFMpegWriter(fps=A.fps, bitrate=4200,
                          metadata=dict(title="X8 Florida-Cuba crossing"))
import os
os.makedirs("plots",exist_ok=True)
with writer.saving(fig, A.out, dpi=A.dpi):
    for fi,i in enumerate(idxs):
        frac=min(x[i]/ (TOTAL_KM*1000),1.0)
        lat=latf(frac)
        flown.set_data([lon0,lon0],[lat_start,lat])
        plane.set_xy(plane_xy(lat)); glow.center=(lon0,lat); glow.set_alpha(.33)
        # HUD
        val["clk"].set_text(hms(t[i]))
        val["dist"].set_text(f"{x[i]/1000:5.1f} / 150 km")
        val["spd"].set_text(f"{Va[i]:4.1f} m/s")
        val["pow"].set_text(f"{P[i]:4.0f} W")
        val["en"].set_text(f"{E[i]:4.0f} Wh")
        pbar.set_width(pbw*frac)
        rem=PACK_WH-E[i]; fr=rem/PACK_WH
        bfill.set_width(max(0,(bw-0.006)*fr)); bfill.set_facecolor(battery_color(fr))
        bpct.set_text(f"{fr*100:.0f}%")
        bwh.set_text(f"{rem:.0f} / {PACK_WH:.0f} Wh")
        above=rem-RES_WH
        _lbl = "margin above reserve" if above>=0 else "INTO reserve by"
        bmar.set_text(f"{_lbl}: {above:+.0f} Wh  ({above/(PACK_WH*0.8)*100:+.0f}% of usable)")
        bmar.set_color("#39ff9a" if above>=0 else "#f2555a")
        altline.set_text(f"Altitude: level cruise  (hold {z[i]-zc:+.2f} m, ±0.1 m)")
        if frac>=0.999:
            _dest = "KEY WEST" if NORTH else "CUBA"
            status.set_text(f"★ REACHED {_dest} — 150 km in "+hms(t[i])); status.set_color("#39ff9a")
            glow.set_alpha(.0)
        writer.grab_frame()
print("wrote",A.out)
