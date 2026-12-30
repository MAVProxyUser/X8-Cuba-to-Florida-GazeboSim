#!/usr/bin/env python3
"""
Static analysis figures for the X8 Florida->Cuba crossing study (for the README).
Reads the three Gazebo crossing CSVs and emits PNGs into plots/.

  polar_validation.png  - oracle parabolic polar vs NTNU polynomial models,
                          with the three Gazebo cruise points overlaid
  payload_budget.png    - usable payload vs airframe MTOW, sourced spec variants,
                          structural caps, and the three flown loadings
  energy_budget.png     - energy used vs usable vs 20% reserve for the 3 runs
  weather_profile.png   - CAO convective velocity scale + cruise power swing
"""
import csv, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RHO, S, B, G = 1.225, 0.75, 2.1, 9.81
AR = B*B/S
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(HERE, "plots", n)
BG, FG, GRID = "#0f1419", "#e8e8e8", "#2a3340"
ACC = {"base":"#4ade80", "half":"#fbbf24", "full":"#f87171"}

plt.rcParams.update({"figure.facecolor":BG,"axes.facecolor":BG,"savefig.facecolor":BG,
    "text.color":FG,"axes.labelcolor":FG,"xtick.color":FG,"ytick.color":FG,
    "axes.edgecolor":GRID,"grid.color":GRID,"font.size":11,"axes.titlesize":13})

# energies are the REAL-WORLD-calibrated oracle values on the flown path (wind-tunnel
# e=0.61 + diydrones eta=0.48), not the sim's own ~12%-leaner integration.
RUNS = [("base",3.66,0.0,286.0),("half",4.41,0.75,344.0),("full",5.16,1.5,403.0)]
PACK_WH, RES = 495.0, 0.20
USABLE = PACK_WH*(1-RES)

def cruise_point(csvpath, auw):
    """mean cruise Va and drag(=thrust) over the steady portion -> (CL, CD, V, D)."""
    Vs=[]; Ts=[]
    with open(csvpath) as f:
        for row in csv.DictReader(f):
            t=float(row["t"]);
            if t<400: continue            # skip launch/climb transient
            Vs.append(float(row["Va"])); Ts.append(float(row["thrust"]))
    V=sum(Vs)/len(Vs); D=sum(Ts)/len(Ts)
    q=0.5*RHO*V*V*S
    return (auw*G)/q, D/q, V, D

# ---------- 1. DRAG POLAR VALIDATION ----------
def polar():
    import numpy as np
    a=np.radians(np.linspace(0,11,120))
    # NTNU polynomial models (alpha in rad)
    clR=0.058192+3.996278*a; cdR=0.023617+0.012051*a+1.725632*a*a      # Reinhardt 2022
    clG=0.0867+4.0203*a;      cdG=0.0197+0.0791*a+1.0555*a*a            # Gryte 2018 WT
    # oracle parabola, set to the wind-tunnel-fit Oswald e=0.61 (reality-anchored)
    cl=np.linspace(0,0.8,120); cd=0.0236+cl*cl/(math.pi*0.61*AR)
    fig,(ax1,ax2)=plt.subplots(1,2,figsize=(12,5))
    ax1.plot(cdR,clR,"-",color="#60a5fa",lw=2.2,label="NTNU Reinhardt 2022 (poly)")
    ax1.plot(cdG,clG,"--",color="#a78bfa",lw=1.8,label="NTNU Gryte 2018 WT (poly)")
    ax1.plot(cd,cl,":",color="#f0e6c8",lw=2.2,label="oracle parabola (CD0 .0236, e 0.61 = WT-fit)")
    for name,auw,_,_ in RUNS:
        CL,CD,V,D=cruise_point(os.path.join(HERE,"logs",f"pl_{name}.csv"),auw)
        ax1.plot(CD,CL,"o",color=ACC[name],ms=11,mec="white",mew=1.2,zorder=5,
                 label=f"Gazebo {name} (AUW {auw}, {V:.1f} m/s)")
    ax1.set_xlabel("drag coefficient  C_D"); ax1.set_ylabel("lift coefficient  C_L")
    ax1.set_title("Drag polar: oracle & Gazebo vs published NTNU model")
    ax1.grid(alpha=.3); ax1.legend(fontsize=8,loc="lower right",framealpha=.2)
    # L/D vs CL
    LDR=clR/cdR; LDpar=cl/np.where(cd>0,cd,1e-9)
    ax2.plot(clR,LDR,"-",color="#60a5fa",lw=2.2,label="NTNU Reinhardt 2022")
    ax2.plot(cl,LDpar,":",color="#f0e6c8",lw=2.2,label="oracle parabola")
    for name,auw,_,_ in RUNS:
        CL,CD,V,D=cruise_point(os.path.join(HERE,"logs",f"pl_{name}.csv"),auw)
        ax2.plot(CL,CL/CD,"o",color=ACC[name],ms=11,mec="white",mew=1.2,zorder=5)
    ax2.axhline(10.9,color=GRID,ls="--",lw=1); ax2.text(0.02,11.1,"L/D max 10.9 (e=0.61)",fontsize=8,color=FG)
    ax2.set_xlabel("lift coefficient  C_L"); ax2.set_ylabel("lift-to-drag  L/D")
    ax2.set_title("Oracle polar set to the wind-tunnel-fit e=0.61 (reality anchor #2)")
    ax2.grid(alpha=.3); ax2.legend(fontsize=8,loc="lower center",framealpha=.2)
    fig.suptitle("Aerodynamic validation  —  Gryte/Reinhardt NTNU X8 model (github.com/krisgry/x8)",
                 fontsize=12,y=1.00)
    fig.tight_layout(); fig.savefig(P("polar_validation.png"),dpi=130,bbox_inches="tight")
    print("wrote polar_validation.png")

# ---------- 2. PAYLOAD vs MTOW ----------
def payload():
    import numpy as np
    DRY=1.46; BATT=2.20; EREQ=78.9             # Wh/kg-AUW at eta 0.48, e 0.61, 150 km + climb
    mt=np.linspace(3.2,8.2,200)
    # as-flown fixed 2.20 kg battery: payload = MTOW-DRY-BATT, capped by energy
    auw_emax=USABLE/EREQ                        # heaviest AUW the fixed pack can cross
    pay_fixed=np.clip(np.minimum(mt-DRY-BATT, auw_emax-DRY-BATT),0,None)
    # battery RIGHT-SIZED per-MTOW: batt=EREQ*MTOW/(whkg*(1-res)); payload = rest, capped 2.0
    batt_opt=EREQ*mt/(225*0.8); pay_opt=np.clip(np.minimum(mt-DRY-batt_opt,2.0),0,None)
    fig,ax=plt.subplots(figsize=(11,6))
    ax.plot(mt,pay_opt,"-",color="#60a5fa",lw=2.6,label="battery RIGHT-SIZED to the mission")
    ax.plot(mt,pay_fixed,"-",color="#f0e6c8",lw=2.2,label="fixed 2.20 kg pack (wastes lift when light)")
    ax.axhline(2.0,color="#f87171",ls=":",lw=1.6,label="vendor rated payload 2.0 kg")
    ax.axhline(1.5,color="#fbbf24",ls="--",lw=1.2,label="earlier conservative pick 1.5 kg")
    ax.axvspan(6.0,8.0,color="#34d399",alpha=.08)
    # the max-payload point: AUW at MTOW 6.0
    pmax=min(6.0-DRY-EREQ*6.0/180.0,2.0)
    ax.plot(6.0,pmax,"*",color="#60a5fa",ms=20,mec="white",mew=1.2,zorder=7)
    ax.annotate(f"max payload {pmax:.2f} kg\n(right-sized, AUW 6.0)",(6.0,pmax),
                textcoords="offset points",xytext=(-10,10),fontsize=8.5,color="#60a5fa",ha="right")
    for x,lbl,c in [(3.5,"stock EPO 3.5","#9aa5b1"),(4.2,"brochure 4.2","#9aa5b1"),
                    (4.5,"X8 Pro normal 4.5","#34d399"),(6.0,"X8 Pro max 6-8","#34d399")]:
        ax.axvline(x,color=c,ls="-",lw=1,alpha=.5)
        ax.text(x,2.35,lbl,rotation=90,fontsize=7.5,va="top",ha="right",color=c)
    for name,auw,pay,_ in RUNS:
        ax.plot(auw,pay,"o",color=ACC[name],ms=13,mec="white",mew=1.3,zorder=6)
        ax.annotate(f"{name}\n{pay:.2f} kg",(auw,pay),textcoords="offset points",
                    xytext=(8,-4),fontsize=8.5,color=ACC[name])
    ax.set_xlabel("airframe max take-off weight MTOW  (kg)")
    ax.set_ylabel("usable payload across 150 km  (kg)")
    ax.set_title("Right-size the battery to the mission and bank the freed weight as payload:\n"
                 "max payload reaches ~1.9 kg at MTOW (vs 0.84 kg if you fly a fixed 2.2 kg pack)")
    ax.set_ylim(0,2.5); ax.set_xlim(3.2,8.2); ax.grid(alpha=.3)
    ax.legend(fontsize=8.5,loc="upper left",framealpha=.2)
    fig.tight_layout(); fig.savefig(P("payload_budget.png"),dpi=130,bbox_inches="tight")
    print("wrote payload_budget.png")

# ---------- 3. ENERGY BUDGET ----------
def energy():
    import numpy as np
    names=[r[0] for r in RUNS]; used=[r[3] for r in RUNS]
    x=np.arange(3)
    fig,ax=plt.subplots(figsize=(10,5.5))
    ax.axhspan(0,PACK_WH*RES,color="#7f1d1d",alpha=.35,label=f"20% reserve ({PACK_WH*RES:.0f} Wh)")
    ax.axhline(PACK_WH,color="#60a5fa",ls="--",lw=1.6,label=f"pack {PACK_WH:.0f} Wh (2.20 kg Li-ion @225)")
    ax.axhline(USABLE,color="#34d399",ls="--",lw=1.4,label=f"usable {USABLE:.0f} Wh")
    for i,(name,auw,pay,u) in enumerate(RUNS):
        ax.bar(i,u,width=.55,color=ACC[name],edgecolor="white",lw=1)
        ax.text(i,u+8,f"{u:.0f} Wh\n{(PACK_WH-u)/PACK_WH*100:.0f}% left",ha="center",fontsize=9,color=FG)
    ax.set_xticks(x); ax.set_xticklabels([f"{n}\nAUW {a} kg\npay {p} kg" for n,a,p,_ in RUNS])
    ax.set_ylabel("energy used to cross 150 km  (Wh)")
    ax.set_title("Energy budget (real-world-calibrated) — base/half clear the reserve with room;\n"
                 "full (1.5 kg) on the fixed 2.2 kg pack lands ~7 Wh INTO the 20% reserve")
    ax.set_ylim(0,PACK_WH*1.08); ax.grid(axis="y",alpha=.3)
    ax.legend(fontsize=9,loc="upper left",framealpha=.2)
    fig.tight_layout(); fig.savefig(P("energy_budget.png"),dpi=130,bbox_inches="tight")
    print("wrote energy_budget.png")

# ---------- 4. WEATHER ----------
def weather():
    import numpy as np
    def wstar(Q,zi,th=290,rho=1.2,cp=1005): return ((G/th)*(Q/(rho*cp))*zi)**(1/3)
    cases=[("moderate\nCAO",300,1000),("strong\nCAO",400,1200),
           ("intense\nCAO",500,1500),("extreme\n(preprint)",600,1500)]
    ws=[wstar(Q,zi) for _,Q,zi in cases]
    fig,(ax1,ax2)=plt.subplots(1,2,figsize=(12,5))
    ax1.bar(range(4),ws,color=["#2563eb","#3b82f6","#60a5fa","#93c5fd"],edgecolor="white")
    ax1.axhspan(1,3,color="#34d399",alpha=.15)
    ax1.text(0.05,2.8,"organized updraft cores +1..+3 m/s",fontsize=9,color="#34d399")
    for i,w in enumerate(ws): ax1.text(i,w+0.05,f"{w:.1f}",ha="center",fontsize=10,color=FG)
    ax1.set_xticks(range(4)); ax1.set_xticklabels([c[0] for c in cases],fontsize=9)
    ax1.set_ylabel("convective velocity scale  w*  (m/s)")
    ax1.set_title("Gulf Stream cold-air-outbreak convection\n(replaces 'zero thermal over water')")
    ax1.grid(axis="y",alpha=.3)
    # power swing
    auws=[3.66,4.41,5.16]; cruiseP=[157,200,240]; w=2.0; eta=0.48
    swing=[a*G*w/eta for a in auws]
    xb=np.arange(3)
    ax2.bar(xb,cruiseP,width=.5,color="#374151",edgecolor="white",label="cruise power")
    ax2.errorbar(xb,cruiseP,yerr=swing,fmt="none",ecolor="#fbbf24",elinewidth=2.5,capsize=8,
                 label="+/- swing in a 2 m/s core")
    for i,(p,s) in enumerate(zip(cruiseP,swing)):
        ax2.text(i,p+s+6,f"+/-{s:.0f} W",ha="center",fontsize=9,color="#fbbf24")
    ax2.set_xticks(xb); ax2.set_xticklabels([f"AUW {a}" for a in auws])
    ax2.set_ylabel("electrical power  (W)")
    ax2.set_title("Convection -> large power SWING, ~zero NET over the crossing")
    ax2.grid(axis="y",alpha=.3); ax2.legend(fontsize=9,framealpha=.2)
    fig.tight_layout(); fig.savefig(P("weather_profile.png"),dpi=130,bbox_inches="tight")
    print("wrote weather_profile.png")

# ---------- 5. SEASON x DIRECTION ----------
def seasonal():
    import numpy as np, csv
    MONTHS="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    MPH=[13.6,13.3,13.3,12.7,11.4,10.1,9.5,9.5,10.6,13.0,14.4,13.9]   # WeatherSpark KW
    # read Li-ion min-pack per season/direction from logs/seasonal.csv
    seas=[]; south={}; north={}
    path=os.path.join(HERE,"logs","seasonal.csv")
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["chem"]!="Li-ion" or not r["min_pack_kg"]: continue
            s=r["season"].split(" (")[0]
            (south if r["dir"].startswith("South") else north)[s]=float(r["min_pack_kg"])
            if s not in seas: seas.append(s)
    fig,(ax1,ax2)=plt.subplots(1,2,figsize=(13,5))
    # panel A: monthly wind, colored by season
    seas_col={0:"#60a5fa",1:"#60a5fa",2:"#34d399",3:"#34d399",4:"#34d399",5:"#fbbf24",
              6:"#fbbf24",7:"#fbbf24",8:"#fb923c",9:"#fb923c",10:"#fb923c",11:"#60a5fa"}
    ax1.bar(range(12),MPH,color=[seas_col[i] for i in range(12)],edgecolor="white",lw=.6)
    ax1.set_xticks(range(12)); ax1.set_xticklabels(MONTHS,fontsize=9)
    ax1.set_ylabel("mean wind speed, Key West  (mph)")
    ax1.axhline(9.5,color=GRID,ls=":",lw=1)
    ax1.annotate("calmest Jul-Aug ~9.5",(6.5,9.5),xytext=(4.2,6.2),fontsize=8,color="#fbbf24",
                 arrowprops=dict(arrowstyle="->",color="#fbbf24"))
    ax1.annotate("windiest Nov 14.4",(10,14.4),xytext=(6.5,15.0),fontsize=8,color="#fb923c",
                 arrowprops=dict(arrowstyle="->",color="#fb923c"))
    ax1.set_title("Straits trade wind by month (WeatherSpark 1980-2016)\nwindiest Oct-May, calmest summer")
    ax1.grid(axis="y",alpha=.3); ax1.set_ylim(0,16)
    # panel B: Li-ion min-pack south vs north per season
    x=np.arange(len(seas)); w=.36
    ax2.bar(x-w/2,[south[s] for s in seas],w,color="#f87171",edgecolor="white",label="South  KW->Cuba (headwind)")
    ax2.bar(x+w/2,[north[s] for s in seas],w,color="#4ade80",edgecolor="white",label="North  Cuba->KW (tailwind)")
    for i,s in enumerate(seas):
        ax2.text(i-w/2,south[s]+.02,f"{south[s]:.2f}",ha="center",fontsize=8,color=FG)
        ax2.text(i+w/2,north[s]+.02,f"{north[s]:.2f}",ha="center",fontsize=8,color=FG)
    ax2.set_xticks(x); ax2.set_xticklabels(seas,fontsize=9)
    ax2.set_ylabel("min Li-ion pack to cross 150 km  (kg)")
    ax2.set_title("Direction in the prevailing E/ESE trade\n(north is easier; winter NW fronts flip it)")
    ax2.grid(axis="y",alpha=.3); ax2.legend(fontsize=8.5,framealpha=.2,loc="upper left")
    fig.tight_layout(); fig.savefig(P("seasonal_direction.png"),dpi=130,bbox_inches="tight")
    print("wrote seasonal_direction.png")

if __name__=="__main__":
    polar(); payload(); energy(); weather(); seasonal()
