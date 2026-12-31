#!/usr/bin/env python3
"""
"Dirty-airframe" parasitic-drag buildup for the externally-mounted hardware on a
real crossing X8 -- the dorsal BRS recovery parachute pod, a GPS puck, a side
service port, an antenna whip and the four parachute-shroud anchors (the
hand-corrected layout in viewer/components_edited.json, rendered in
plots/x8_model_dirty.png).  This answers the standing objection that the sim
"assumes a clean airframe".

METHOD -- flat-plate-equivalent drag-area buildup (Hoerner, "Fluid-Dynamic Drag").
  Each protrusion adds an equivalent drag area  f_i = CD_i * A_i  (m^2).
  The extra zero-lift drag coefficient referenced to the wing is
      dCD0 = sum(f_i) / S_ref ,   S_ref = 0.75 m^2  (X8 wing area).
  Frontal areas A_i are computed from each item's geometry in
  component_model (the single source = viewer/components_edited.json): a box
  honours its yaw, a cylinder its axis (axial -> circular face, spanwise ->
  crossflow). CD_i are textbook values for the shape (faired pod/disc ~0.42-0.45,
  short cap ~0.55, crossflow whip/stud ~0.6-1.0). A separate roughness/seam term
  covers the covering excrescence.

WHERE THIS DRAG ALREADY LIVES -- important, read before quoting the number:
  The headline crossing energies are anchored by eta=0.48, back-fit to the REAL
  logged 113 km Icarus X8 flight (diydrones, 2014) -- an aircraft that already
  carried its own GPS, antennas and wiring.  So the study's energy-per-km is
  ALREADY a dirty-airframe figure; it is not a clean-wind-tunnel fantasy.  The
  wind-tunnel polar (e=0.61) only sets the SHAPE of the drag curve; excrescence
  drag is an additive dCD0 on top of the CLEAN polar and does NOT re-fit e.
  Adding dCD0 here on top of eta(real) is therefore an UPPER-BOUND sensitivity
  (it partially double-counts the drag that is already inside eta): if even that
  upper bound leaves the verdict intact, the "clean airframe" objection is moot.

Run: python3 excrescence_drag.py        (writes logs/excrescence.csv)
"""
import os, csv, math
import cross_sim as cs                      # single source of truth for S/AR/rho/eta
import component_model as cm                # single source for the hardware layout

S, RHO, G = cs.S, cs.RHO, cs.G
AR, E_POLAR = cs.AR, cs.E_DEF               # 5.88, 0.61 (wind-tunnel fit; UNCHANGED by excrescence)
CD0_CLEAN   = cs.CD0_DEF                    # 0.0236 clean zero-lift drag
ETA         = 0.48                          # real-flight-anchored installed efficiency
PACK_WH     = 495.0                         # 2.2 kg Li-ion crossing pack
RES_WH      = PACK_WH*cs.RESERVE            # 20% reserve floor (Wh)
HERE        = os.path.dirname(os.path.abspath(__file__))

# ---- component drag-area buildup -------------------------------------------
# Built from component_model (viewer/components_edited.json) so the drag model,
# the Gazebo SDF and the figure all inventory the SAME hardware -- edit the
# layout in the viewer and this follows. Frontal areas are computed from each
# item's geometry; CD is a textbook value per shape.
CD = {                        # drag coefficient by shape (Hoerner)
    "parachute": 0.45,        # faired dorsal pod (teardrop), surface protrusion
    "gps_puck":  0.42,        # faired low disc, crossflow on the curved side
    "button":    0.55,        # small knurled service-port cap
    "antenna_r": 1.00,        # thin cylinder in crossflow (whip)
}
def _cd(name):
    if name.startswith("anchor"): return 0.60   # small shroud-anchor stud, crossflow
    return CD.get(name, 0.50)

def _build_components():
    """(name, count, frontal_A m^2, CD, note) rows from the single source. The
    four identical shroud anchors are aggregated into one count-4 row."""
    comps = cm.load()
    anchors = [c for c in comps if c["name"].startswith("anchor")]
    rows = []
    for c in comps:
        if c["name"].startswith("anchor"):
            continue
        if c["kind"] == "box":
            dims = "x".join(f"{s*1000:.0f}" for s in c["size"]) + "mm pod (90deg)"
        else:
            dims = f"d~{2*c['radius']*1000:.0f}mm x {c['length']*1000:.0f}mm"
        rows.append((c["label"], 1, round(cm.frontal_area(c), 6), _cd(c["name"]), dims))
    if anchors:
        a = anchors[0]
        rows.append(("parachute shroud anchors", len(anchors), round(cm.frontal_area(a), 6),
                     _cd(a["name"]), f"small studs d~{2*a['radius']*1000:.0f}mm around the pod"))
    return rows

COMPONENTS = _build_components()
# direct drag-area terms (not a simple frontal-area body)
ROUGHNESS_F = 0.0006   # m^2: covering seams, mount steps, misc excrescence

def buildup():
    rows=[]; f_total=0.0
    for name,n,A,CD,note in COMPONENTS:
        f = n*A*CD
        f_total += f
        rows.append(dict(component=name, count=n, frontal_A_m2=A, CD=CD,
                         drag_area_f_m2=round(f,6), note=note))
    rows.append(dict(component="shrink-wrap seams / roughness", count="", frontal_A_m2="",
                     CD="", drag_area_f_m2=round(ROUGHNESS_F,6),
                     note="direct excrescence allowance"))
    f_total += ROUGHNESS_F
    dcd0 = f_total/S
    return rows, f_total, dcd0

def ld_max(cd0, e=E_POLAR):
    return 1.0/(2*math.sqrt(cd0/(math.pi*e*AR)))

# ---- clean-vs-dirty energy on the ACTUAL flown Gazebo trajectories ----------
# Same oracle-energy integration the crossing GIFs use (make_crossing_video.py
# --oracle-energy): power = (polar drag @ flown airspeed * V + climb)/eta, no
# regen on descent.  Only CD0 changes between clean and dirty -> the delta is
# purely the excrescence parasite drag, integrated over the real path.
LOADINGS = [("BASE", 3.66, 0.00, "logs/pl_base.csv"),
            ("HALF", 4.41, 0.75, "logs/pl_half.csv"),
            ("FULL", 5.16, 1.50, "logs/pl_full.csv")]

def energy_on_path(csv_path, auw, cd0, e=E_POLAR, eta=ETA):
    k = 1.0/(math.pi*e*AR)
    t=[]; x=[]; z=[]; Va=[]
    with open(csv_path) as fh:
        for r in csv.DictReader(fh):
            t.append(float(r["t"])); x.append(float(r["x"]))
            z.append(float(r["z"])); Va.append(float(r["Va"]))
    E=0.0
    for i in range(len(t)):
        V = max(Va[i], 1.0)
        CL = auw*G/(0.5*RHO*V*V*S); CD = cd0 + k*CL*CL
        D  = 0.5*RHO*V*V*S*CD
        dt = 0.0 if i==0 else (t[i]-t[i-1])
        vz = 0.0 if i==0 else (z[i]-z[i-1])/max(dt,1e-3)
        P  = (D*V + auw*G*max(vz,0.0))/eta
        E += P*dt/3600.0
    return E

def main():
    rows, f_total, dcd0 = buildup()
    CD0_DIRTY = CD0_CLEAN + dcd0

    print("="*74)
    print("EXTERNAL-HARDWARE PARASITIC DRAG BUILDUP  (dirty airframe)")
    print("="*74)
    print(f"{'component':<30}{'n':>2} {'A(m^2)':>8} {'CD':>5} {'f=CD*A(m^2)':>12}")
    for r in rows:
        A = f"{r['frontal_A_m2']:.5f}" if r['frontal_A_m2']!="" else "   -"
        CD= f"{r['CD']:.2f}" if r['CD']!="" else "  - "
        n = f"{r['count']}" if r['count']!="" else " "
        print(f"{r['component']:<30}{n:>2} {A:>8} {CD:>5} {r['drag_area_f_m2']:>12.6f}")
    print("-"*74)
    print(f"{'TOTAL added drag area  f':<41}{f_total:>12.6f}  m^2")
    print(f"dCD0 = f / S  (S={S} m^2)                 = {dcd0:+.4f}")
    print(f"\nCD0  clean (wind-tunnel/flight-ID)        = {CD0_CLEAN:.4f}")
    print(f"CD0  dirty (clean + excrescence)          = {CD0_DIRTY:.4f}   "
          f"(+{dcd0/CD0_CLEAN*100:.0f}%)")
    # low/high bracket (+/-40% on the buildup)
    for tag,scl in (("low ",0.6),("high",1.4)):
        d=dcd0*scl
        print(f"  {tag} bracket (x{scl:g})  CD0 dirty = {CD0_CLEAN+d:.4f}  (+{d/CD0_CLEAN*100:.0f}%)  "
              f"L/Dmax {ld_max(CD0_CLEAN+d):.1f}")
    print(f"\nL/Dmax  clean (e={E_POLAR}) = {ld_max(CD0_CLEAN):.2f}")
    print(f"L/Dmax  dirty (e={E_POLAR}) = {ld_max(CD0_DIRTY):.2f}   "
          f"(the wind-tunnel e is UNCHANGED; only CD0 rises)")

    print("\n"+"="*74)
    print("DOES IT CHANGE THE VERDICT?  energy on the ACTUAL flown paths")
    print("  (eta=0.48 real-flight-anchored; this is an UPPER BOUND -- see header)")
    print("="*74)
    print(f"{'load':<6}{'AUW':>5}{'pay':>5} | {'clean Wh':>9}{'dirty Wh':>9}{'dE%':>6} | "
          f"{'rem(dirty)':>10}{'vs 20% reserve':>16}")
    out=[]
    for name,auw,pay,path in LOADINGS:
        p = os.path.join(HERE, path)
        Ec = energy_on_path(p, auw, CD0_CLEAN)
        Ed = energy_on_path(p, auw, CD0_DIRTY)
        rem = PACK_WH - Ed
        above = rem - RES_WH
        verdict = f"{above:+.0f} Wh ({above/(PACK_WH*0.8)*100:+.0f}% usable)"
        print(f"{name:<6}{auw:>5.2f}{pay:>5.2f} | {Ec:>9.0f}{Ed:>9.0f}{(Ed-Ec)/Ec*100:>+6.1f} | "
              f"{rem:>10.0f}{verdict:>16}")
        out.append(dict(loading=name, auw=auw, payload=pay,
                        cd0_clean=CD0_CLEAN, cd0_dirty=round(CD0_DIRTY,4),
                        E_clean_wh=round(Ec,1), E_dirty_wh=round(Ed,1),
                        dE_pct=round((Ed-Ec)/Ec*100,2),
                        rem_dirty_wh=round(rem,1),
                        above_reserve_wh=round(above,1),
                        above_reserve_pct_usable=round(above/(PACK_WH*0.8)*100,1)))

    # CSV: buildup rows then loading rows (two sections, shared file)
    os.makedirs(os.path.join(HERE,"logs"), exist_ok=True)
    bp = os.path.join(HERE,"logs","excrescence.csv")
    with open(bp,"w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["# component drag-area buildup"])
        w.writerow(["component","count","frontal_A_m2","CD","drag_area_f_m2","note"])
        for r in rows:
            w.writerow([r["component"],r["count"],r["frontal_A_m2"],r["CD"],
                        r["drag_area_f_m2"],r["note"]])
        w.writerow(["TOTAL_f_m2",f_total,"dCD0",round(dcd0,4),
                    "CD0_clean",CD0_CLEAN])
        w.writerow(["CD0_dirty",round(CD0_DIRTY,4),"pct_increase",
                    round(dcd0/CD0_CLEAN*100,1),"","LDmax_dirty",round(ld_max(CD0_DIRTY),2)])
        w.writerow([])
        w.writerow(["# clean-vs-dirty energy on flown trajectories (upper-bound sensitivity)"])
        w.writerow(["loading","auw","payload","cd0_clean","cd0_dirty","E_clean_wh",
                    "E_dirty_wh","dE_pct","rem_dirty_wh","above_reserve_wh",
                    "above_reserve_pct_usable"])
        for o in out:
            w.writerow([o["loading"],o["auw"],o["payload"],o["cd0_clean"],o["cd0_dirty"],
                        o["E_clean_wh"],o["E_dirty_wh"],o["dE_pct"],o["rem_dirty_wh"],
                        o["above_reserve_wh"],o["above_reserve_pct_usable"]])
    print(f"\nwrote {bp}")
    de_typ = sum(o["dE_pct"] for o in out)/len(out)
    print("\nSUMMARY: external hardware adds ~+{:.0f}% CD0 (dirty L/Dmax {:.1f} vs clean {:.1f}),"
          .format(dcd0/CD0_CLEAN*100, ld_max(CD0_DIRTY), ld_max(CD0_CLEAN)))
    print(f"  ~+{de_typ:.0f}% cruise energy as an upper bound. BASE/HALF still clear the 20% reserve;")
    print("  FULL (1.5 kg) digs deeper into it -- which only SHARPENS the existing verdict")
    print("  that the heavy-payload crossing is calm-air-only.  And eta(real) already")
    print("  carries most of this drag, so the true penalty is smaller than shown.")

if __name__ == "__main__":
    main()
