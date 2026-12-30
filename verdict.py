#!/usr/bin/env python3
"""
The VERDICT by condition, BOTH directions (Key West->Cuba and Cuba->Key West).

The crossing is ~N-S and the winds are ~E-W, so the dominant term -- crosswind crab --
is identical whichever way you fly. The direction asymmetry is entirely in the small
ALONG-track component, which flips sign with heading:
  * prevailing E/ESE trade  -> northbound Cuba->KW gets a tailwind, southbound a headwind
  * winter NW cold-front     -> it reverses: southbound KW->Cuba tailwind, north a headwind
This prints the minimum pack that still crosses, and the resulting AUW, for each
chemistry x wind x DIRECTION, and writes logs/verdict.csv.
"""
import cross_sim as cs

ETA = 0.48
LEG = cs.LEG_COAST                 # 150 km nearest-coast crossing
DIRS = {"S KW->Cuba": 190.0, "N Cuba->KW": 10.0}
# (label, wind_from_deg, wind_speed_ms); calm is direction-independent
CONDS = [
    ("calm",            None,  0.0),
    ("ESE trade 7",     110.0, 7.0),
    ("strong trade 11", 110.0, 11.0),
    ("NW front 14",     320.0, 14.0),
]
CHEMS = ("LiPo", "Li-ion")

def tag(auw):
    if auw is None:          return ""
    if auw <= cs.AUW_STOCK:  return "stock<=3.5"
    if auw <= 4.5:           return "Pro normal<=4.5"
    if auw <= 8.0:           return "Pro max 6-8"
    return "OVER 8"

def along(course, wind_from, wspd):
    import math
    if wind_from is None: return 0.0
    c = math.radians(course); u = (math.sin(c), math.cos(c))
    wto = math.radians(wind_from + 180.0); w = (wspd*math.sin(wto), wspd*math.cos(wto))
    return w[0]*u[0] + w[1]*u[1]

def minpack(course, wind_from, wspd, whkg):
    cs.COURSE_DEG = course
    wf = 110.0 if wind_from is None else wind_from     # irrelevant when wspd=0
    pk, b = cs.min_pack_to_cross(LEG, cs.CD0_DEF, cs.E_DEF, ETA, wf, wspd, whkg)
    cs.COURSE_DEG = 190.0
    if pk is None: return None, None, None
    V, r = b
    return pk, cs.DRY_MASS + pk, r['t_h']

def run():
    import csv, os
    rows = []
    for chem in CHEMS:
        whkg = cs.CHEM[chem]['whkg']
        print("=" * 104)
        print(f"MIN PACK TO CROSS 150 km  —  {chem} @ {whkg:.0f} Wh/kg pack, eta {ETA}, 20% reserve")
        print("=" * 104)
        print(f"{'condition':16} | {'direction':11} {'along':>6} | "
              f"{'min pack':>8} {'AUW':>6} {'t h':>5}  airframe")
        for cname, wfrom, wspd in CONDS:
            for dname, course in DIRS.items():
                al = along(course, wfrom, wspd)
                pk, auw, th = minpack(course, wfrom, wspd, whkg)
                if pk is None:
                    print(f"{cname:16} | {dname:11} {al:+6.1f} | {'--':>8} {'--':>6} {'--':>5}  never")
                    rows.append([chem, cname, dname, f"{al:.1f}", "", "", ""])
                else:
                    print(f"{cname:16} | {dname:11} {al:+6.1f} | {pk:7.2f}kg {auw:5.2f} {th:5.2f}  {tag(auw)}")
                    rows.append([chem, cname, dname, f"{al:.1f}", f"{pk:.2f}", f"{auw:.2f}", f"{th:.2f}"])
                if wspd == 0.0:   # calm is identical both ways; print once
                    break
        print()

    outp = os.path.join(os.path.dirname(__file__), "logs", "verdict.csv")
    with open(outp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["chem", "condition", "direction", "along_ms", "min_pack_kg", "auw_kg", "t_h"])
        w.writerows(rows)
    print(f"wrote {outp}")

if __name__ == "__main__":
    run()
