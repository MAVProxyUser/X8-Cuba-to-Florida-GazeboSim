#!/usr/bin/env python3
"""
Simulated crossing flights with an OPTIONAL fuel engine (engines.py), next to the
electric X8 at the same all-up weights.

  python3 engine_flights.py --engine turbine          # logs/flights_turbine.csv
  python3 engine_flights.py --engine glow             # logs/flights_glow.csv
  python3 engine_flights.py --engine turbine --gazebo # logs/gazebo_turbine.csv
                                                      # (fly run_engine_flights.sh first)

Each powertrain carries its OWN dry weight, so at a given all-up weight it gets
what is left for fuel or battery.  Fuel burns off along the way, the airspeed is
re-chosen as the aircraft gets lighter, and the same wind triangle and 20 %
reserve as the oracle (cross_sim.py) apply.
"""
import argparse, csv, os
import cross_sim as cs
import engines

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, "logs")
CRUISE_ALT = 120.0
WINDS = [("calm", 0.0), ("typical", 7.0), ("strong", 11.0)]
COURSES = [("south", cs.COURSE_DEG), ("north", cs.COURSE_DEG - 180.0)]
AUWS = [3.5, 4.5, 6.0]     # stock MTOW, X8 Pro normal, the study's ceiling
GEAR_KG = 0.25             # wheels as on the turbine video airframe; estimate

BUILDS = [("base", 3.66, 0.0), ("half", 4.41, 0.75), ("full", 5.16, 1.5)]   # as §8

# Gazebo runs: label, AUW kg, fuel kg, catapult N, leg m, glow BSFC g/kWh, glow idle ml/min
GAZEBO_RUNS = {
    "turbine": [("turb_35", 3.5, 1.17, 42, 200000, None, None),
                ("turb_45", 4.5, 2.17, 54, 200000, None, None),
                ("turb_60", 6.0, 3.67, 72, 200000, None, None),
                ("turb_cross", 6.23, 3.90, 75, 150000, None, None)],
    "glow":    [("glow_base", 3.66, 1.77, 44, 150000, 3000, 6),
                ("glow_base_idle4", 3.66, 1.77, 44, 150000, 3000, 4),
                ("glow_full", 5.16, 1.77, 62, 150000, 3000, 6)],
}


def variants(key):
    """(label, engine) pairs to fly for one engine type."""
    if key == "turbine":
        return [("sheet", engines.Turbine())]
    return engines.glow_variants()


def fly_electric(auw, batt_kg, chem="LiPo", wind=0.0, course=cs.COURSE_DEG):
    """Same accounting for the battery build (oracle polar, eta 0.48)."""
    E = batt_kg * cs.CHEM[chem]["whkg"] * 3600.0
    E_use = E * (1.0 - cs.RESERVE) - auw * cs.G * CRUISE_ALT / 0.48
    best, V = None, max(10.0, 1.2 * cs.vstall(auw))
    while V <= engines.X8_VMAX:
        Vg, _ = cs.wind_triangle(course, V, engines.WFROM, wind)
        if Vg is not None:
            P = cs.Pelec_level(auw, V, cs.CD0_DEF, cs.E_DEF, 0.48)
            if best is None or Vg / P > best[0]:
                best = (Vg / P, V)
        V += 0.1
    return 0.0 if best is None else E_use * best[0] / 1000.0


def min_fuel_to_cross(engine, leg_km, wind):
    """Smallest fuel load (kg, to 0.05) reaching leg_km southbound with 20 % left."""
    def ok(f):
        return engines.fly(engine, engine.dry_kg + f, f, wind)["km"] >= leg_km
    lo, hi = 1, 240                       # in steps of 0.05 kg: 0.05 .. 12 kg
    if not ok(hi * 0.05):
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid * 0.05):
            hi = mid
        else:
            lo = mid + 1
    return lo * 0.05


def point_mass(key):
    rows = []
    base = variants(key)[0][1]
    print(f"{base.name}: dry mass {base.dry_kg:.2f} kg (electric {cs.DRY_MASS:.2f} kg)")
    for name, m in base.dry_items:
        print(f"    {m*1000:5.0f} g  {name}")

    print("\n=== km flown with 20% reserve left, airspeed <= "
          f"{engines.X8_VMAX:.1f} m/s (X-8 manual limit) ===")
    print(f"{'fuel burn':>17} {'AUW':>4} {'fuel':>5} | {'S calm':>6} {'S 7':>5} {'S 11':>5} "
          f"{'N calm':>6} {'N 7':>5} {'N 11':>5} | LiPo same AUW, S calm / 7 / 11")
    for label, eng in variants(key):
        for auw in AUWS:
            fuel = auw - eng.dry_kg
            kms, first = [], None
            for dname, course in COURSES:
                for wname, w in WINDS:
                    r = engines.fly(eng, auw, fuel, w, course)
                    first = first or r
                    lipo = fly_electric(auw, auw - cs.DRY_MASS, "LiPo", w, course)
                    liion = fly_electric(auw, auw - cs.DRY_MASS, "Li-ion", w, course)
                    kms.append(r["km"])
                    rows.append(dict(case="flight", variant=label, auw=auw, direction=dname,
                                     wind=wname, fuel_kg=round(fuel, 2), V=round(r["V"], 1),
                                     ml_min=round(r["ml_min"], 1), km=round(r["km"], 1),
                                     km_dry=round(r["km_dry"], 1), hours=round(r["h"], 2),
                                     lipo_km=round(lipo, 1), liion_km=round(liion, 1)))
            lp = [fly_electric(auw, auw - cs.DRY_MASS, "LiPo", w) for _, w in WINDS]
            print(f"{label:>17} {auw:4.1f} {fuel:5.2f} | {kms[0]:6.0f} {kms[1]:5.0f} {kms[2]:5.0f} "
                  f"{kms[3]:6.0f} {kms[4]:5.0f} {kms[5]:5.0f} | "
                  f"{lp[0]:4.0f} / {lp[1]:3.0f} / {lp[2]:3.0f}")

    print("\n=== fuel needed to cross southbound with 20% reserve ===")
    for label, eng in variants(key):
        for leg in (cs.LEG_COAST, cs.LEG_HAVANA):
            parts = []
            for wname, w in WINDS:
                f = min_fuel_to_cross(eng, leg, w)
                parts.append(f"{wname} " + ("none" if f is None else
                             f"{f:4.2f} kg (AUW {eng.dry_kg+f:4.2f})"))
                rows.append(dict(case=f"minfuel_{leg:.0f}", variant=label, direction="south",
                                 wind=wname, fuel_kg=None if f is None else round(f, 2),
                                 auw=None if f is None else round(eng.dry_kg + f, 2)))
            print(f"  {label:>17} {leg:.0f} km: " + " | ".join(parts))

    print("\n=== sensitivity, calm, southbound (AUW 3.5 / 6.0 kg) ===")
    ref = f"BSFC {engines.GLOW_BSFC_DEF:.0f}, idle {engines.GLOW_IDLE_DEF:.0f}"
    mid = variants(key)[0] if key == "turbine" else next(v for v in variants(key) if v[0] == ref)
    cases = [("base", mid[1], 0.0, {}),
             ("carries wheels (+%.2f kg)" % GEAR_KG, mid[1], GEAR_KG, {}),
             ("dirty airframe (CD0 +0.0054)", mid[1], 0.0, {"cd0": cs.CD0_DEF + 0.0054}),
             ("no airspeed limit (to 40 m/s)", mid[1], 0.0, {"vmax": 40.0})]
    if key == "turbine":
        cases += [("10% thrust lost in inlet + pipe", engines.Turbine(install=0.90), 0.0, {}),
                  ("14% thirstier (Princeton test)", engines.Turbine(burn=1.14), 0.0, {})]
    for label, eng, extra, kw in cases:
        km = [engines.fly(eng, a, a - eng.dry_kg - extra, **kw)["km"] for a in (3.5, 6.0)]
        print(f"  {mid[0]}: {label:34s} {km[0]:5.0f} km   {km[1]:5.0f} km")
        for a, k in zip((3.5, 6.0), km):
            rows.append(dict(case="sens: " + label, variant=mid[0], auw=a, wind="calm",
                             direction="south", km=round(k, 1)))

    print("\n=== crossing fuel budget, calm, southbound (same weights and payloads as the "
          "battery crossings) ===")
    for label, eng in variants(key):
        for build, auw, pay in BUILDS:
            fuel = auw - eng.dry_kg - pay
            for leg in (cs.LEG_COAST, cs.LEG_HAVANA):
                r = engines.fly(eng, auw, fuel, leg_km=leg)
                row = dict(case=f"crossing_{leg:.0f}", variant=label, build=build, auw=auw,
                           payload_kg=pay, direction="south", wind="calm",
                           fuel_kg=round(fuel, 2), ml_min=round(r["ml_min"], 1))
                used = r["leg_used_kg"]
                if used is None:
                    text = f"tank dry at {r['km_dry']:.0f} km"
                    row.update(outcome="ditched", km=round(r["km_dry"], 1), used_kg=round(fuel, 3),
                               left_kg=0.0, left_pct=0, margin_kg=round(-cs.RESERVE * fuel, 3))
                else:
                    left = fuel - used
                    margin = left - cs.RESERVE * fuel
                    text = (f"used {used:5.3f} kg, left {left:5.3f} kg ({100*left/fuel:3.0f}%), "
                            f"{margin:+6.3f} kg vs reserve, {r['leg_h']:.1f} h")
                    row.update(outcome="reached", km=leg, used_kg=round(used, 3),
                               left_kg=round(left, 3), left_pct=round(100 * left / fuel),
                               margin_kg=round(margin, 3), hours=round(r["leg_h"], 2))
                rows.append(row)
                print(f"  {label:>10} {build:4s} AUW {auw:4.2f} fuel {fuel:4.2f} kg "
                      f"-> {leg:.0f} km: {text}")

    keys = ["case", "variant", "build", "auw", "payload_kg", "direction", "wind", "fuel_kg", "V",
            "ml_min", "km", "km_dry", "hours", "lipo_km", "liion_km", "outcome", "used_kg",
            "left_kg", "left_pct", "margin_kg"]
    path = os.path.join(LOGS, f"flights_{key}.csv")
    os.makedirs(LOGS, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {os.path.relpath(path, HERE)}")


def gazebo_summary(key):
    """Condense the flown Gazebo logs (logs/<label>.csv) into one table."""
    rows = []
    for label, auw, fuel, _, leg, bsfc, idle in GAZEBO_RUNS[key]:
        path = os.path.join(LOGS, label + ".csv")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            log = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
        res = next((r for r in log if r["fuel_kg"] <= fuel * cs.RESERVE), None)
        dry = next((r for r in log if r["fuel_kg"] <= 1e-6), None)
        cruise = [r for r in log if r["fuel_kg"] > 1e-6 and r["t"] > 60.0]
        eng = engines.make(key, **({"bsfc": bsfc, "idle_ml": idle} if bsfc else {}))
        last = log[-1]
        rows.append(dict(
            label=label, auw=auw, fuel_kg=fuel, glow_bsfc="" if bsfc is None else bsfc,
            **({} if idle is None else {"glow_idle_ml": idle}),
            leg_km=leg / 1000.0, outcome="reached leg" if last["x"] >= leg - 100 else "ditched",
            km_end=round(last["x"] / 1000.0, 1), hours=round(last["t"] / 3600.0, 2),
            fuel_used_kg=round(fuel - last["fuel_kg"], 3),
            fuel_left_kg=round(last["fuel_kg"], 3),
            fuel_left_pct=round(100 * last["fuel_kg"] / fuel),
            reserve_margin_kg=round(last["fuel_kg"] - cs.RESERVE * fuel, 3),
            km_reserve="" if res is None else round(res["x"] / 1000.0, 1),
            km_flameout="" if dry is None else round(dry["x"] / 1000.0, 1),
            cruise_ml_min=round(sum(r["ml_min"] for r in cruise) / len(cruise), 1),
            cruise_Va=round(sum(r["Va"] for r in cruise) / len(cruise), 1),
            pointmass_km_reserve=round(engines.fly(eng, auw, fuel)["km"], 1)))
    if not rows:
        print("no Gazebo logs found -- run ./run_engine_flights.sh", key)
        return
    out = os.path.join(LOGS, f"gazebo_{key}.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print("  ".join(f"{k}={v}" for k, v in r.items()))
    print(f"wrote {os.path.relpath(out, HERE)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", choices=engines.CHOICES, required=True)
    ap.add_argument("--gazebo", action="store_true", help="summarise the Gazebo logs")
    ap.add_argument("--list-runs", action="store_true", help="print the Gazebo run list")
    a = ap.parse_args()
    if a.list_runs:
        for r in GAZEBO_RUNS[a.engine]:
            print(" ".join("-" if v is None else str(v) for v in r))
    elif a.gazebo:
        gazebo_summary(a.engine)
    else:
        point_mass(a.engine)


if __name__ == "__main__":
    main()
