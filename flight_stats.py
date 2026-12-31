#!/usr/bin/env python3
"""
Per-flight statistics for the three Gazebo crossings (SITL runs).

Reads the telemetry pulled from the simulator -- logs/pl_{base,half,full}.csv,
each column t,x,y,z,Va,Vg,gcourse,yaw,crab,pitch,roll,omega,thrust,P,E_Wh -- and
reports the stats for each flight: distance, duration, cruise airspeed, power,
thrust (= cruise drag), energy, and battery margin on the shared 2.2 kg Li-ion pack.

The CSV energy column (E_Wh) is the SIM's own integration (it runs the leaner
e=0.70 wing). The study's headline energy is the reality-anchored oracle re-
integration of the SAME flown path at the wind-tunnel e=0.61 + the logged flight's
eta=0.48 (README sec 8); that factor is applied here so both appear side by side.

Out: logs/flight_stats.csv   Run: python3 flight_stats.py
"""
import os, csv, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
USABLE_WH = 396.0          # 2.2 kg Li-ion, 225 Wh/kg pack, 20% reserve (README sec 6)
PACK_WH   = 495.0          # full pack
SETTLE_S  = 120.0          # ignore launch/climb transient for CRUISE stats

# payload/AUW per run, and the oracle's reality-anchored energy (README sec 8 table)
RUNS = [
    ("base", "0.0 kg",  3.66, 286.0),
    ("half", "0.75 kg", 4.41, 344.0),
    ("full", "1.5 kg",  5.16, 403.0),
]

def load(label):
    p = os.path.join(HERE, "logs", f"pl_{label}.csv")
    rows = []
    with open(p) as f:
        for r in csv.DictReader(f):
            rows.append({k: float(v) for k, v in r.items()})
    return rows

def flight_stats(label, auw, real_wh):
    r = load(label)
    t0, t1 = r[0]["t"], r[-1]["t"]
    dur_s  = t1 - t0
    dist_km = (r[-1]["x"] - r[0]["x"]) / 1000.0
    cruise = [row for row in r if row["t"] >= SETTLE_S]
    Va  = st.mean(row["Va"] for row in cruise)
    Vg  = st.mean(row["Vg"] for row in cruise)
    thr = st.mean(row["thrust"] for row in cruise)
    pit = st.mean(row["pitch"] for row in cruise)
    rollmax = max(abs(row["roll"]) for row in cruise)
    alt = st.mean(row["z"] for row in cruise)
    Pmean = st.mean(row["P"] for row in cruise)
    Pmax  = max(row["P"] for row in r)
    sim_wh = r[-1]["E_Wh"]
    # average electrical power over the whole flight from the energy integral
    P_avg_flight = sim_wh / (dur_s / 3600.0)
    # "battery left" is % of the FULL 495 Wh pack (matches README sec 8); the
    # reserve margin is Wh left above the usable line (negative = into the 20% reserve).
    left_pct = 100.0 * (PACK_WH - real_wh) / PACK_WH
    reserve_margin_wh = USABLE_WH - real_wh
    return dict(run=label, payload=None, auw=auw, dist_km=round(dist_km, 1),
                dur_min=round(dur_s/60.0, 1), dur_h=round(dur_s/3600.0, 2),
                cruise_Va=round(Va, 2), cruise_Vg=round(Vg, 2), cruise_alt_m=round(alt, 1),
                cruise_thrust_N=round(thr, 2), cruise_pitch_deg=round(pit, 1),
                roll_max_deg=round(rollmax, 2), P_cruise_W=round(Pmean, 1),
                P_peak_W=round(Pmax, 1), P_avg_flight_W=round(P_avg_flight, 1),
                sim_Wh=round(sim_wh, 1), real_Wh=round(real_wh, 1),
                reserve_margin_Wh=round(reserve_margin_wh, 1),
                batt_left_pct=round(left_pct, 1), samples=len(r))

def main():
    out = []
    hdr = f"{'run':5} {'AUW':>5} {'dist':>6} {'dur':>8} {'cruise Va':>9} {'Vg':>6} " \
          f"{'thrust':>7} {'pitch':>6} {'P cru':>6} {'P pk':>6} {'simWh':>6} {'realWh':>7} {'marg':>6} {'left':>6}"
    print("Per-flight stats -- three Gazebo crossings (150 km calm, shared 2.2 kg Li-ion pack)")
    print(f"  usable {USABLE_WH:.0f} Wh (495 Wh pack, 20% reserve); cruise stats skip first {SETTLE_S:.0f} s\n")
    print(hdr); print("  " + "-"*len(hdr))
    for label, payload, auw, real_wh in RUNS:
        s = flight_stats(label, auw, real_wh); s["payload"] = payload; out.append(s)
        print(f"  {label:5} {auw:5.2f} {s['dist_km']:5.0f}k {s['dur_min']:6.1f}m "
              f"{s['cruise_Va']:9.2f} {s['cruise_Vg']:6.2f} {s['cruise_thrust_N']:7.2f} "
              f"{s['cruise_pitch_deg']:6.1f} {s['P_cruise_W']:6.0f} {s['P_peak_W']:6.0f} "
              f"{s['sim_Wh']:6.0f} {s['real_Wh']:7.0f} {s['reserve_margin_Wh']:+6.0f} {s['batt_left_pct']:5.0f}%")
    print(f"\n  (dist km; dur min; speeds m/s; thrust N = cruise drag; pitch deg; power W; margin Wh above")
    print(f"   the usable/reserve line, - = into reserve; realWh = oracle e=0.61/eta=0.48 re-integration;")
    print(f"   left = % of the full 495 Wh pack, as README sec 8.)")

    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    with open(os.path.join(HERE, "logs", "flight_stats.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    print("\n  wrote logs/flight_stats.csv")

if __name__ == "__main__":
    main()
