#!/usr/bin/env python3
"""
Crossing-distance provenance for the Straits of Florida.

"90 miles to Cuba" is famously ambiguous: the Key West landmark is 90 *statute*
miles to the nearest point of Cuba (~145 km), while sailors quote 90 *nautical*
miles (~167 km), which is essentially the Key West -> Havana run.  People also
"measure on Google Maps", which gives the great-circle (straight-line) distance.
This script pins each figure down with real coordinates + a haversine so the study's
leg lengths (LEG_COAST=150 km, LEG_HAVANA=170 km) are auditable, and shows the
oracle's energy-to-cross scaling with distance.

Out: logs/distances.csv   Run: python3 distances.py
"""
import os, csv, math

R_EARTH_KM = 6371.0088
KM_PER_SM  = 1.609344      # statute mile
KM_PER_NM  = 1.852         # nautical mile

# Endpoints (decimal degrees).  Key West Southernmost Point buoy; Havana city.
KEY_WEST = (24.5465, -81.7975)
HAVANA   = (23.1136, -82.3666)

def haversine_km(a, b):
    (la1, lo1), (la2, lo2) = map(lambda p: (math.radians(p[0]), math.radians(p[1])), (a, b))
    dla, dlo = la2 - la1, lo2 - lo1
    h = math.sin(dla/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(dlo/2)**2
    return 2*R_EARTH_KM*math.asin(math.sqrt(h))

def km_to(nm_sm_km):
    km = nm_sm_km
    return km, km/KM_PER_NM, km/KM_PER_SM     # km, nautical mi, statute mi

def main():
    kw_hav = haversine_km(KEY_WEST, HAVANA)
    # measurement -> km (some are definitions, one is the computed great-circle)
    rows = [
        ('"90 miles" Key West landmark (statute)', 90*KM_PER_SM, 'statute-mile reading of the famous sign'),
        ('nearest Cuban coast (study LEG_COAST)',  150.0,        'nearest Cuban landfall; study baseline'),
        ('90 nautical miles',                      90*KM_PER_NM, 'nautical-mile reading; ~the Havana run'),
        ('Key West -> Havana (great-circle)',      kw_hav,       'haversine of the two coordinates below'),
        ('Key West -> Havana (study LEG_HAVANA)',  170.0,        'study Havana leg'),
    ]
    print("Straits-of-Florida crossing distances")
    print(f"  Key West {KEY_WEST}  ->  Havana {HAVANA}   (great-circle = {kw_hav:.1f} km)\n")
    print(f"  {'measurement':42s} {'km':>7} {'nmi':>7} {'smi':>7}   note")
    out = []
    for name, km, note in rows:
        k, nmi, smi = km_to(km)
        print(f"  {name:42s} {k:7.1f} {nmi:7.1f} {smi:7.1f}   {note}")
        out.append(dict(measurement=name, km=round(k,1), nmi=round(nmi,1), smi=round(smi,1), note=note))
    print("\n  Note: a Google-Maps 'measure distance' over water is the great-circle line,")
    print("  i.e. the haversine above - not a driving route. The study models BOTH ends of")
    print("  the range: 150 km (nearest coast, ~'90 statute mi') and 170 km (Havana, ~92 nmi).")
    print("  '90 nautical miles' (166.7 km) sits inside that bracket, ~the Havana crossing.")

    # energy-to-cross scales ~linearly with distance (Breguet-electric); show it via the oracle
    try:
        import cross_sim as cs
        m, eta, cd0, e = 4.41, 0.48, cs.CD0_DEF, cs.E_DEF
        whu = cs.usable_wh(2.2, cs.CHEM['Li-ion']['whkg'])
        def min_energy(leg):               # minimum Wh to cross (not time-optimal)
            best = None; V = 10.0
            while V <= 26.0:
                r = cs.fly_leg(m, V, whu, leg, cd0, e, eta, 110.0, 0.0)
                if r['made'] and (best is None or r['wh_used'] < best['wh_used']): best = r
                V += 0.5
            return best
        print(f"\n  Oracle min-energy to cross (HALF loading {m:.2f} kg, calm, 2.2 kg Li-ion "
              f"= {whu:.0f} Wh usable):")
        for name, km in [('90 statute mi', 90*KM_PER_SM), ('LEG_COAST', 150.0),
                         ('90 nautical mi', 90*KM_PER_NM), ('LEG_HAVANA', 170.0)]:
            r = min_energy(km)
            tag = f"{r['wh_used']:5.0f} Wh, {r['t_h']:.2f} h" if r else "DOES NOT CROSS"
            print(f"    {name:16s} {km:6.1f} km  ->  {tag}")
    except Exception as ex:
        print(f"\n  (oracle energy table skipped: {ex})")

    os.makedirs("logs", exist_ok=True)
    with open("logs/distances.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=['measurement','km','nmi','smi','note']); w.writeheader(); w.writerows(out)
    print("\n  wrote logs/distances.csv")

if __name__ == "__main__":
    main()
