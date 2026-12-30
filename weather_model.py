#!/usr/bin/env python3
"""
Regional WEATHER model for the Straits of Florida crossing, winter (Dec-Feb).

This replaces the earlier simplistic "zero vertical air velocity over water"
assumption, which is only valid in warm/stable return-flow.  In winter COLD-AIR
OUTBREAKS (CAO) cold dry continental air flows over the ~25 C Gulf Stream, air-sea
dT ~ 10-20 C, and the marine boundary layer becomes CONVECTIVE: cloud streets /
horizontal roll vortices with organized updraft cores of order +1..+3 m/s (extreme
~5 m/s).  Glider pilots soar these.  The classic "no thermals over water" rule is a
warm-season rule only.

Energy consequence (quantified below): mean vertical velocity ~0, so over a 2-3 h
crossing the up/down drafts cancel and TOTAL energy is ~unchanged -- the convection
is NOT a free range-extender -- but the INSTANTANEOUS power swing is large
(dP = m*g*w), so a real flight sees big current/ESC/airframe-load variance.  The
larger CAO energy effect is the stronger mean N/NW *wind*, handled by the wind cases.

Sources (see README for full citations):
  - NWS Key West wind climatology (mean ~9.6-9.8 kt winter, windiest season):
    https://www.weather.gov/key/wind_frequency
  - NWS Straits of Florida marine zones GMZ074/075 (post-frontal NW 20-35 kt):
    https://forecast.weather.gov/shmrn.php?mz=GMZ074
  - Chou & Ferguson 1991, Boundary-Layer Meteorol. (CAO heat flux + roll
    circulations over the WESTERN GULF STREAM): https://doi.org/10.1007/BF00122580
  - Marine CAO buoyancy flux 400-600 W/m^2, updrafts ~5 m/s (aircraft study,
    PREPRINT -> upper-bound): https://doi.org/10.31223/X50Q2D
  - Gulf Stream vertical-mixing / "north wall" wind enhancement:
    https://link.springer.com/article/10.1007/s00382-021-06098-9
  - Duscha et al. 2022, Boundary-Layer Meteorol. (CAO MABL, Labrador analog):
    https://ueaeprints.uea.ac.uk/id/eprint/82487/
  - Horizontal convective rolls / cloud streets (geometry, soaring):
    https://en.wikipedia.org/wiki/Horizontal_convective_rolls
"""
import math

G = 9.81

# ---- WIND regimes (low-level, surface-500 m), sourced above -------------------
# Over the open Straits add a few kt to the KEYW land station -> ESE baseline
# 5-8 m/s; cold-front passages back to NW at 10-18 m/s (20-35 kt) gusting ~40 kt.
WIND_REGIMES = {
    'calm':            dict(frm=110, spd=0.0,  note='rare winter lull'),
    'trade_baseline':  dict(frm=110, spd=7.0,  note='ESE trades, between fronts (10-15 kt)'),
    'moderate_front':  dict(frm=320, spd=11.0, note='post-frontal NW (~22 kt)'),
    'strong_front':    dict(frm=320, spd=16.0, note='strong post-frontal NW (~31 kt gust ~40)'),
}
GUST_FACTOR = 1.4   # sustained -> gust in a well-mixed convective layer (1.3-1.5x)

# ---- Convective velocity scale w* for a winter CAO over the Gulf Stream -------
def w_star(Q_wm2, zi_m, theta=290.0, rho=1.2, cp=1005.0):
    """Deardorff convective velocity scale. Q = surface sensible heat flux (W/m^2)."""
    wtheta = Q_wm2/(rho*cp)                 # kinematic heat flux, K m/s
    return ((G/theta)*wtheta*zi_m)**(1.0/3.0)

def cao_convection():
    print("="*70)
    print("GULF STREAM COLD-AIR-OUTBREAK CONVECTION (replaces 'zero thermal')")
    print("="*70)
    print(f"{'Q(W/m2)':>8} {'zi(m)':>6} {'w*(m/s)':>8}  regime")
    cases=[(300,1000,'moderate CAO'),(400,1200,'typical strong CAO'),
           (500,1500,'intense CAO'),(600,1500,'extreme (preprint upper bound)')]
    ws=[]
    for Q,zi,lbl in cases:
        w=w_star(Q,zi); ws.append(w)
        print(f"{Q:8.0f} {zi:6.0f} {w:8.2f}  {lbl}")
    print(f"\n-> w* ~ {min(ws):.1f}-{max(ws):.1f} m/s; organized updraft CORES ~ +1..+3 m/s,")
    print(f"   extreme cores to ~5 m/s; roll bands ~2-6 km wavelength; mean vertical")
    print(f"   velocity ~0 (updrafts balanced by downdrafts).")
    return ws

# ---- Energy impact: net ~0 over the crossing, but large instantaneous swing ---
def power_swing(auw, eta=0.48, w_core=2.0):
    """A level-flight aircraft needs dP = m*g*w LESS thrust-power in an updraft of w,
    and dP MORE in a downdraft.  Symmetric w -> zero MEAN change, large variance."""
    return auw*G*w_core/eta     # electrical W swing (+/-) at updraft/downdraft cores

def crossing_impact():
    print("\n"+"="*70)
    print("ENERGY IMPACT on the X8 crossing (level cruise through roll bands)")
    print("="*70)
    print(f"{'AUW(kg)':>7} {'cruiseP~':>9} {'swing +/-':>10}  (w*=2 m/s cores, eta 0.48)")
    for auw,P in [(3.66,157),(4.41,200),(5.16,240),(6.0,315)]:   # ~elec cruise P at eta .48
        dP=power_swing(auw, 0.48, 2.0)
        print(f"{auw:7.2f} {P:7.0f} W  +/-{dP:6.0f} W   ({dP/P*100:.0f}% of cruise power)")
    print("\nNET over a 150 km / ~3 h crossing crossing ~25-75 roll bands: ~0 Wh change")
    print("(up/down cancel) -> crossing feasibility is ROBUST to the corrected thermals.")
    print("But the +/- swing is a large fraction of cruise power -> real current/ESC/")
    print("airframe-load VARIANCE, and the organized rolls modulate wind a few kt on a")
    print("~km scale.  The dominant CAO *energy* term remains the stronger mean N/NW wind.")

if __name__=='__main__':
    cao_convection()
    crossing_impact()
    print("\nWIND regimes used by the crossing model:")
    for k,v in WIND_REGIMES.items():
        print(f"  {k:16} FROM {v['frm']:3.0f} deg at {v['spd']:4.1f} m/s  ({v['note']})")
    print(f"  gust factor {GUST_FACTOR} x sustained")
