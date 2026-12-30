#!/usr/bin/env python3
"""
Solve the X8 payload budget at the real-world-calibrated efficiency, and emit the
exact three Gazebo run configs: BASE (0 payload), HALF payload, FULL/MAX payload.

Design: reinforced airframe (MTOW 6.0 kg), Li-ion, calm 150 km, 20% reserve.
The battery is sized so that at FULL payload the aircraft sits exactly at MTOW and
crosses on its usable energy (reserve intact).  The SAME battery is flown at all
three loadings, so the only variable between runs is payload.
"""
import math, csv, os
import cross_sim as cs

ETA   = 0.48                 # real-world calibrated (diydrones 113 km flight)
CHEM  = 'Li-ion'; WHKG = cs.CHEM[CHEM]['whkg']       # 250 Wh/kg
MTOW  = cs.AUW_REINF        # 6.0 kg reinforced
DRY   = cs.DRY_MASS        # 1.46 kg
LEG   = cs.LEG_COAST       # 150 km
RES   = cs.RESERVE         # 0.20
CD0,E = cs.CD0_DEF, cs.E_DEF
ALT   = 120.0
PAYLOAD_CAP = 1.5          # HARD structural/CG/volume limit of the reinforced X8 bay.
                           # This binds before energy/MTOW and MUST be respected.

def Vmr(m):  return cs.best_range_V_still(m, CD0, E)
def vstall(m): return cs.vstall(m)
def E_cross(m, V):
    """Electrical Wh to cross LEG at speed V (calm) + one climb, at ETA."""
    P = cs.Pelec_level(m, V, CD0, E, ETA)
    t_h = (LEG*1000.0/V)/3600.0
    wh_climb = (m*cs.G*ALT/ETA)/3600.0
    return P*t_h + wh_climb, t_h, P

# ---- fixed battery: the as-flown 2.20 kg Li-ion pack (a realistic big 6S / ~84x
#      21700 pack).  At the honest 225 Wh/kg it carries the FULL rated-payload
#      crossing with the 20% reserve intact (+ a thin operational margin). ------
pack_kg = 2.20
pack_wh = pack_kg*WHKG
usable  = pack_wh*(1-RES)
base_auw = DRY + pack_kg                          # no payload
payload_energy_mtow = MTOW - base_auw             # energy+MTOW ceiling (informational)
payload_usable = min(payload_energy_mtow, PAYLOAD_CAP)   # HARD structural cap binds
auw_full = base_auw + payload_usable
mtow_headroom = MTOW - auw_full
Efull,_,_ = E_cross(auw_full, max(Vmr(auw_full), 1.33*vstall(auw_full)))

print("="*72)
print(f"AIRFRAME reinforced MTOW {MTOW:.1f} kg | DRY {DRY:.2f} kg | {CHEM} {WHKG:.0f} Wh/kg"
      f" (PACK level) | eta {ETA} | calm {LEG:.0f} km | {RES*100:.0f}% reserve")
print("="*72)
print(f"\nBattery (as-flown, fixed across loadings):")
print(f"   pack = {pack_kg:.2f} kg  ->  {pack_wh:.0f} Wh pack, {usable:.0f} Wh usable")
print(f"\n*** BASE AUW (dry + battery, no payload) = {base_auw:.2f} kg ***")
print(f"    energy+MTOW would allow payload up to  {payload_energy_mtow:.2f} kg,")
print(f"    BUT the airframe RATED payload is a HARD CAP of {PAYLOAD_CAP:.2f} kg.")
print(f"*** USABLE PAYLOAD (structure-limited)    = {payload_usable:.2f} kg ***")
print(f"    -> at full payload AUW = {auw_full:.2f} kg, leaving {mtow_headroom:.2f} kg of MTOW")
print(f"       unused (spend it on battery/range, NOT more payload).")
print(f"    full-rated-payload crossing needs {Efull:.0f} Wh of {usable:.0f} usable "
      f"-> {'CROSSES' if Efull<usable else 'SHORT'} ({usable-Efull:+.0f} Wh beyond reserve)")

# ---- the three loadings on that one battery, respecting the hard cap ----
loads = [("base", 0.0), ("half", payload_usable/2.0), ("full", payload_usable)]
print(f"\n{'run':5} {'payload':>8} {'AUW':>6} {'V_mr':>6} {'Vfly':>6} {'stall':>6} "
      f"{'E_use':>7} {'spare':>7} {'t(h)':>6}")
rows=[]
for name, pl in loads:
    auw = base_auw + pl
    V   = Vmr(auw)
    Vfly= max(V, 1.33*vstall(auw))              # keep clear of stall-protection
    Vfly= round(Vfly+0.1, 1)
    Euse, t_h, P = E_cross(auw, Vfly)
    spare = usable - Euse                        # Wh above the 20% reserve
    spare_pct = spare/usable*100
    lf = round(13.3*auw, 0)                       # launch force scales ~ with mass
    print(f"{name:5} {pl:7.2f}kg {auw:6.2f} {V:6.1f} {Vfly:6.1f} {vstall(auw):6.1f} "
          f"{Euse:6.0f}W {spare:6.0f}Wh {spare_pct:4.0f}% {t_h:6.2f}")
    rows.append(dict(run=name, payload_kg=round(pl,2), auw_kg=round(auw,2),
                     vfly=Vfly, vstall=round(vstall(auw),2), e_use_wh=round(Euse,0),
                     usable_wh=round(usable,0), spare_wh=round(spare,0),
                     spare_pct=round(spare_pct,0), t_h=round(t_h,3),
                     pack_kg=round(pack_kg,2), pack_wh=round(pack_wh,0),
                     launch_force=lf, eta=ETA))

op=os.path.join(os.path.dirname(__file__),'logs','payload_plan.csv')
os.makedirs(os.path.dirname(op), exist_ok=True)
with open(op,'w',newline='') as f:
    w=csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f"\nwrote {op}")

print("\n---- Gazebo run commands (full 150 km, calm, RTF from arg) ----")
RTF=7
for r in rows:
    print(f"./run_x8.sh pl_{r['run']} {r['auw_kg']} {r['vfly']} 0 110 150000 {RTF} "
          f"--eta {ETA} --kp-crs 0.5 --launch-force {r['launch_force']:.0f} --cruise-alt -1 "
          f"--timeout 13000 --settle 120 --print-every 40000 --log-decim 40 --wall-timeout 2700")
