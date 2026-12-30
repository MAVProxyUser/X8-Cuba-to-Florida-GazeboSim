#!/usr/bin/env python3
"""
SEASON and DIRECTION sensitivity for the X8 Straits of Florida crossing.

The crossing is wind-limited, and the Straits trade wind varies by season, so the
feasibility question has a season axis.  The route is ~N-S and the trades are ~E-W,
so the crossing is dominated by CROSSWIND (a crab penalty that is the same whichever
way you fly).  The only direction asymmetry is the small ALONG-track component of the
trade: in the prevailing E/ESE trade the northbound leg (Cuba->Key West) gets a slight
tailwind and the southbound leg (Key West->Cuba) a slight headwind; in a winter NW
cold-front surge it flips.  This script quantifies both axes.

Wind climatology (sourced):
  - Monthly mean wind speed, Key West (WeatherSpark hourly, 1980-2016): windiest
    Oct-May (peak Nov ~14.4 mph), calmest Jul-Aug (~9.5 mph).
    https://weatherspark.com/y/17561/Average-Weather-in-Key-West-Florida-United-States-Year-Round
  - NOAA 1991-2020 normals agree on the SHAPE (peak Nov, min Jul) at ~2-3 mph lower.
    https://www.climate-zone.com/climate/us/key-west
  - Over the open Straits winds run several kt higher than the land station (Gulf
    Stream vertical-mixing enhancement) -> +~1.5 m/s applied. See weather_model.py.
  - Winter adds cold-front NW surges (NWS Straits marine GMZ074, 20-35 kt) that the
    other seasons largely lack.
"""
import cross_sim as cs

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MPH    = [13.6,13.3,13.3,12.7,11.4,10.1,9.5,9.5,10.6,13.0,14.4,13.9]   # WeatherSpark
MS = 0.44704
OPEN_WATER = 1.5           # m/s added for the open Straits vs the land station
TRADE_FROM = 110.0         # prevailing E/ESE trade (deg FROM)
FRONT_FROM, FRONT_SPD = 320.0, 14.0   # winter post-frontal NW surge

SEASONS = {                # month indices (0=Jan)
    "summer (Jun-Aug)": [5,6,7],
    "spring (Mar-May)": [2,3,4],
    "fall (Sep-Nov)":   [8,9,10],
    "winter (Dec-Feb)": [11,0,1],
}
DIRS = {"South  KW->Cuba": 190.0, "North  Cuba->KW": 10.0}
LEG = cs.LEG_COAST          # 150 km

def season_trade(idxs):
    mph = sum(MPH[i] for i in idxs)/len(idxs)
    return mph, mph*MS + OPEN_WATER        # (station mph, over-water m/s)

def components(course, wind_from, wspd):
    import math
    c=math.radians(course); u=(math.sin(c),math.cos(c)); p=(math.cos(c),-math.sin(c))
    wto=math.radians(wind_from+180.0); w=(wspd*math.sin(wto),wspd*math.cos(wto))
    return w[0]*u[0]+w[1]*u[1], w[0]*p[0]+w[1]*p[1]     # along (+tail), cross

def mtow_tag(auw):
    if auw<=cs.AUW_STOCK: return "stock OK (<=3.5)"
    if auw<=4.5:          return "X8 Pro normal (<=4.5)"
    if auw<=8.0:          return "X8 Pro max (6-8)"
    return "OVER 8 kg"

def run():
    import csv,os
    rows=[]
    print("="*92)
    print("SEASONAL TRADE WIND over the Straits (Key West station + open-water enhancement)")
    print("="*92)
    print(f"{'season':20} {'station':>9} {'over-water':>11}")
    for name,idxs in SEASONS.items():
        mph,ms=season_trade(idxs); print(f"{name:20} {mph:6.1f}mph {ms:8.1f} m/s")

    for chem in ("LiPo","Li-ion"):
        whkg=cs.CHEM[chem]['whkg']
        print("\n"+"="*92)
        print(f"MIN PACK TO CROSS 150 km  —  {chem} @ {whkg:.0f} Wh/kg (pack), eta {0.48}, 20% reserve")
        print("="*92)
        print(f"{'season':18} {'trade m/s':>9} | {'dir':16} {'along':>6} {'cross':>6} "
              f"{'pack kg':>8} {'AUW kg':>7} {'t h':>5}  airframe")
        for sname,idxs in SEASONS.items():
            _,ms=season_trade(idxs)
            for dname,course in DIRS.items():
                cs.COURSE_DEG=course
                al,cr=components(course,TRADE_FROM,ms)
                pk,b=cs.min_pack_to_cross(LEG,cs.CD0_DEF,cs.E_DEF,0.48,TRADE_FROM,ms,whkg)
                if pk is None:
                    print(f"{sname:18} {ms:7.1f}   | {dname:16} {al:+6.1f} {cr:+6.1f} "
                          f"{'--':>8} {'--':>7} {'--':>5}  never");
                    rows.append([chem,sname,f"{ms:.1f}",dname,f"{al:.1f}",f"{cr:.1f}","","",""])
                    continue
                V,r=b; auw=cs.DRY_MASS+pk
                print(f"{sname:18} {ms:7.1f}   | {dname:16} {al:+6.1f} {cr:+6.1f} "
                      f"{pk:8.2f} {auw:7.2f} {r['t_h']:5.2f}  {mtow_tag(auw)}")
                rows.append([chem,sname,f"{ms:.1f}",dname,f"{al:.1f}",f"{cr:.1f}",
                             f"{pk:.2f}",f"{auw:.2f}",f"{r['t_h']:.2f}"])
        cs.COURSE_DEG=190.0

    # winter cold-front NW surge: shows the direction flip
    print("\n"+"="*92)
    print(f"WINTER COLD-FRONT NW SURGE ({FRONT_SPD:.0f} m/s from {FRONT_FROM:.0f}) — direction flip")
    print("="*92)
    for dname,course in DIRS.items():
        al,cr=components(course,FRONT_FROM,FRONT_SPD)
        cs.COURSE_DEG=course
        pk,b=cs.min_pack_to_cross(LEG,cs.CD0_DEF,cs.E_DEF,0.48,FRONT_FROM,FRONT_SPD,cs.CHEM['Li-ion']['whkg'])
        tag = "never" if pk is None else f"pack {pk:.2f} kg AUW {cs.DRY_MASS+pk:.2f}"
        kind = "TAILWIND" if al>0.5 else ("HEADWIND" if al<-0.5 else "crosswind")
        print(f"  {dname:16} along {al:+5.1f} ({kind:8}) cross {cr:+5.1f}  Li-ion: {tag}")
    cs.COURSE_DEG=190.0

    with open(os.path.join(os.path.dirname(__file__),"logs","seasonal.csv"),"w",newline="") as f:
        w=csv.writer(f); w.writerow(["chem","season","trade_ms","dir","along_ms","cross_ms","min_pack_kg","auw_kg","t_h"])
        w.writerows(rows)
    print("\nwrote logs/seasonal.csv")

if __name__=="__main__":
    run()
