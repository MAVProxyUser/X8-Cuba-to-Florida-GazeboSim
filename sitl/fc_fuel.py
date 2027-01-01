#!/usr/bin/env python3
"""
.35 glow fuel burn, with a part-throttle penalty, for the cruise the FLIGHT CODE flew in SITL.

  sitl/fc_fuel.py --extract <run>/fclog.jsonl logs/sitl_cruise_19.csv   # from the FC's own log
  sitl/fc_fuel.py                                   # every logs/sitl_cruise_*.csv -> tables + logs/

The samples come from the flight controller's onboard DebugLog: the motor pulse it
sent (ActuatorCommand channel 3) and the airspeed it held (AirspeedState). The
simulated motor makes 20.74 N at full throttle, linear in that pulse, so each
sample is a THRUST; engines.GlowProp turns thrust and airspeed into the .35's
shaft power and fuel flow.

The simulation does not burn fuel and its motor is not the glow engine: this is
arithmetic on the log. The idle flow that sets the penalty is NOT measured.
"""
import argparse, csv, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, STUDY)
import cross_sim as cs
import engines
import engine_flights

LOGS = os.path.join(STUDY, "logs")
T_MAX = 1.6e-6 * 3600.0 ** 2     # N at full throttle: x8_build.py MOTOR_C, MAX_OMEGA
MASS = 3.66                      # kg, the SITL airframe
SETTLE_S = 60.0                  # skip the launch and the capture of the leg
BSFC = [2000.0, 3000.0]          # full-throttle figures measured on a .15 (engines.py)
LEG_KM = 150.0                   # the crossing budget of README 5d, same builds and fuel
WINDS = [("calm", 0.0), ("typical", 7.0)]


def extract(fclog, out):
    rows, airspeed = [], 0.0
    t0 = None
    for r in sorted((json.loads(l) for l in open(fclog)), key=lambda r: r.get("t_us", 0)):
        if r.get("kind") != "uavobject":
            continue
        if r["object"] == "AirspeedState":
            airspeed = r["data"]["CalibratedAirspeed"]
            if t0 is None and airspeed > 5.0:
                t0 = r["t_us"] / 1e6                    # launch
        elif r["object"] == "ActuatorCommand" and t0 is not None:
            rows.append((r["t_us"] / 1e6 - t0, r["data"]["Channel"][2], airspeed))
    powered = [t for t, us, _ in rows if us > 1000]
    if not powered:
        sys.exit(f"{fclog}: the motor never ran")
    cruise = [x for x in rows if SETTLE_S <= x[0] <= max(powered) - 5.0]   # 5 s: before disarm
    if len(cruise) < 100:
        sys.exit(f"{fclog}: less than 20 s of cruise after the first {SETTLE_S:.0f} s")
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["t_s", "throttle_us", "airspeed_ms"])
        w.writerows((f"{t:.1f}", us, f"{v:.2f}") for t, us, v in cruise)
    print(f"{out}: {len(cruise)} samples, {cruise[-1][0] - cruise[0][0]:.0f} s of cruise")


def flight_rows(path):
    samples = [(float(r["throttle_us"]), float(r["airspeed_ms"])) for r in csv.DictReader(open(path))]
    n = len(samples)
    thr = [max(0.0, min(1.0, (us - 1000.0) / 1000.0)) for us, _ in samples]
    V = sum(v for _, v in samples) / n
    eng = engines.GlowProp()
    power = [eng.shaft_power(f * T_MAX, v) for f, (_, v) in zip(thr, samples)]
    if None in power:
        sys.exit(f"{path}: a sample asks for more than the engine has")
    P = sum(power) / n
    base = dict(log=os.path.basename(path), airspeed=round(V, 2),
                sitl_throttle=round(sum(thr) / n, 3), throttle_sd=round(
                    (sum((f - sum(thr) / n) ** 2 for f in thr) / n) ** 0.5, 3),
                thrust_N=round(sum(thr) / n * T_MAX, 2),
                oracle_drag_N=round(cs.polar(MASS, V, cs.CD0_DEF, cs.E_DEF)[3], 2),
                shaft_W=round(P, 1), pct_rated=round(100 * P / eng.engine.p_max, 1))
    out = []
    for bsfc in BSFC:
        for idle in engines.GLOW_IDLE_ML:
            e = engines.GlowProp(bsfc=bsfc, idle_ml=idle)
            ml = sum(e.ml_min_power(p) for p in power) / n
            plain = sum(engines.GlowProp(bsfc=bsfc, idle_ml=0.0).ml_min_power(p) for p in power) / n
            out.append(dict(base, bsfc=int(bsfc), idle_ml=idle, ml_min=round(ml, 2),
                            ml_per_km=round(ml * 1000.0 / 60.0 / V, 2),
                            penalty_pct=round(100 * (ml / plain - 1))))
    return out


def crossing_rows():
    out = []
    for bsfc in BSFC:
        for idle in engines.GLOW_IDLE_ML:
            for build, auw, payload in engine_flights.BUILDS:
                for wind, w in WINDS:
                    e = engines.GlowProp(bsfc=bsfc, idle_ml=idle)
                    fuel = auw - e.dry_kg - payload
                    r = engines.fly(e, auw, fuel, w, leg_km=LEG_KM)
                    used = r["leg_used_kg"]
                    lipo = engine_flights.fly_electric(auw, auw - cs.DRY_MASS - payload, "LiPo", w)
                    out.append(dict(bsfc=int(bsfc), idle_ml=idle, build=build, auw=auw, wind=wind,
                                    V=round(r["V"], 1), km_reserve=round(r["km"]),
                                    lipo_km_reserve=round(lipo),
                                    used_kg=None if used is None else round(used, 2),
                                    over_reserve_kg=None if used is None else
                                    round(fuel * (1.0 - cs.RESERVE) - used, 2)))
    return out


def write(name, rows):
    path = os.path.join(LOGS, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote logs/{name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extract", nargs=2, metavar=("FCLOG", "CSV"))
    args = ap.parse_args()
    if args.extract:
        return extract(*args.extract)

    logs = sorted(glob.glob(os.path.join(LOGS, "sitl_cruise_*.csv")))
    if not logs:
        sys.exit("no logs/sitl_cruise_*.csv: fly sitl/run_fixedwing.sh, then --extract")
    flights = [r for p in logs for r in flight_rows(p)]
    print("\nCruise flown by the flight code (.35 glow fuel computed from its log)")
    print(f"{'V m/s':>6} {'throttle':>8} {'thrust':>7} {'drag':>6} {'shaft W':>8} {'% rated':>7} "
          f"{'BSFC':>5} | " + " ".join(f"idle {i:.0f}" for i in engines.GLOW_IDLE_ML) + "  (ml/min)")
    for i in range(0, len(flights), len(engines.GLOW_IDLE_ML)):
        g = flights[i:i + len(engines.GLOW_IDLE_ML)]
        r = g[0]
        print(f"{r['airspeed']:6.1f} {r['sitl_throttle']:8.3f} {r['thrust_N']:7.2f} {r['oracle_drag_N']:6.2f} "
              f"{r['shaft_W']:8.1f} {r['pct_rated']:7.1f} {r['bsfc']:5d} | "
              + " ".join(f"{x['ml_min']:6.2f}" for x in g))
    write("sitl_fuel.csv", flights)

    cross = crossing_rows()
    print(f"\n{LEG_KM:.0f} km crossing (point-mass): kg used / kg left over the 20% reserve")
    print(f"{'BSFC':>5} {'build':>5} {'wind':>7} | " + " ".join(f"{'idle %.0f' % i:>12}" for i in engines.GLOW_IDLE_ML))
    for bsfc in BSFC:
        for build, _, _ in engine_flights.BUILDS:
            for wind, _ in WINDS:
                g = [r for r in cross if r["bsfc"] == int(bsfc) and r["build"] == build and r["wind"] == wind]
                print(f"{int(bsfc):5d} {build:>5} {wind:>7} | " + " ".join(
                    f"{'dry':>12}" if r["used_kg"] is None else f"{r['used_kg']:5.2f}/{r['over_reserve_kg']:+5.2f} "
                    for r in g))
    print("\nRange with 20% reserve, km (same cases)")
    for bsfc in BSFC:
        for build, _, _ in engine_flights.BUILDS:
            for wind, _ in WINDS:
                g = [r for r in cross if r["bsfc"] == int(bsfc) and r["build"] == build and r["wind"] == wind]
                print(f"{int(bsfc):5d} {build:>5} {wind:>7} | " + " ".join(f"{r['km_reserve']:12.0f}" for r in g))
    write("sitl_fuel_crossing.csv", cross)


if __name__ == "__main__":
    main()
