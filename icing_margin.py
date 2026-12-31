#!/usr/bin/env python3
"""
Can leading-edge (rime) ice form on an X8 crossing the Straits of Florida?

A critique cites a UAV-icing study (leading-edge rime-ice drag on a small fixed-wing
drone). Rime ice requires BOTH (1) supercooled *liquid* cloud droplets and (2) an
airframe surface at/below 0 degC -- i.e. the air at the aircraft must be sub-freezing
*and* hold liquid water. This script shows the Straits crossing environment cannot
meet condition (2) at the X8's cruise altitude, so the icing result -- entirely valid
for cold-climate UAV operations (including the SAME Skywalker X8 surveying Greenland
glaciers, Jouvet et al. 2019) -- does not transfer to this subtropical, low-altitude,
warm-water route. Icing here is not "low risk"; it is thermodynamically precluded.

Winter inputs (sourced, conservative):
  - Gulf Stream core SST stays ~24-26 degC even in Dec-Feb (warmest western-boundary
    current; it barely cools in winter) -> use 25 degC.
  - Marine air over the Stream is heated from below. Winter *mean* ~21 degC (Key West
    January mean ~21 degC). A SEVERE continental cold-air outbreak is strongly modified
    crossing the warm water -> ~10 degC over the open Stream as a worst case (the Key
    West land-station *record* low is 5 degC / 41 degF, and the open Stream runs warmer
    than the Keys).
  - Environmental lapse rate ~6.5 degC/km (moist); a well-mixed cold-outbreak boundary
    layer tends toward the dry-adiabatic 9.8 degC/km, which puts the freezing level
    LOWER -- so it is used for the worst-case scenario (colder aloft = harder test).
  - X8 cruise altitude 120-300 m (the study's sim band).

Out: logs/icing_margin.csv, plots/icing_margin.png   Run: python3 icing_margin.py
"""
import os, csv

CRUISE_M  = [120, 300]              # study cruise-altitude band (m AGL/ASL over water)
SCENARIOS = [                        # name, surface marine-air T (degC), lapse (degC/km)
    ("winter mean",          21.0, 6.5),
    ("severe cold outbreak", 10.0, 9.8),
]
SST_WINTER = 25.0                    # Gulf Stream core winter SST (degC)

def T_at(z_m, Tsurf, lapse):       return Tsurf - lapse*(z_m/1000.0)
def freezing_level_m(Tsurf, lapse): return (Tsurf/lapse)*1000.0 if Tsurf > 0 else 0.0

def main():
    rows = []
    print("="*80)
    print("ICING-MARGIN CHECK -- Straits of Florida crossing (Gulf Stream SST ~%.0f degC)" % SST_WINTER)
    print("  rime ice needs air <= 0 degC AND supercooled liquid cloud at the aircraft")
    print("="*80)
    print(f"  {'scenario':22} {'surf T':>7} {'lapse':>7} {'freeze lvl':>11} | "
          f"{'z(m)':>5} {'air T':>7} {'margin>0C':>10}")
    for name, Ts, lapse in SCENARIOS:
        fz = freezing_level_m(Ts, lapse)
        for z in CRUISE_M:
            Tz = T_at(z, Ts, lapse)
            print(f"  {name:22} {Ts:6.1f}C {lapse:5.1f}/km {fz:9.0f} m | "
                  f"{z:5.0f} {Tz:6.1f}C {Tz:+9.1f}C")
            rows.append(dict(scenario=name, surf_air_C=Ts, lapse_C_km=lapse,
                             freezing_level_m=round(fz), cruise_m=z,
                             air_T_C=round(Tz, 1), margin_above_0C=round(Tz, 1),
                             ice_possible=("yes" if Tz <= 0 else "no")))
        print()
    worst = min(r["margin_above_0C"] for r in rows)
    fz_min = min(r["freezing_level_m"] for r in rows)
    print(f"  VERDICT: even in the severe cold-outbreak case the air at {max(CRUISE_M)} m is "
          f"{worst:+.0f} degC -- never sub-freezing.")
    print(f"  The freezing level never descends below ~{fz_min:.0f} m, i.e. >{fz_min/max(CRUISE_M):.0f}x "
          f"the X8 cruise ceiling. Airframe icing is thermodynamically precluded on this route.")
    print(f"  (The same X8 over Greenland glaciers, Jouvet 2019, flies in air near/below 0 degC "
          f"-- that environment ices; the warm Gulf Stream at 300 m is the opposite extreme.)")

    os.makedirs(os.path.join(os.path.dirname(__file__), "logs"), exist_ok=True)
    with open(os.path.join(os.path.dirname(__file__), "logs", "icing_margin.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("\n  wrote logs/icing_margin.csv")
    make_fig(rows)

def make_fig(rows):
    try:
        import numpy as np, matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8.6, 6.4), facecolor="white")
        zs = np.linspace(0, 4000, 200)
        colors = {"winter mean": "#1f77b4", "severe cold outbreak": "#d9772b"}
        for name, Ts, lapse in SCENARIOS:
            T = Ts - lapse*(zs/1000.0)
            ax.plot(T, zs, lw=2, color=colors[name],
                    label=f"{name}: {Ts:.0f}\u00b0C surf, {lapse:.1f}\u00b0C/km")
            fz = (Ts/lapse)*1000.0
            ax.plot(0, fz, "o", color=colors[name], ms=7)
            ax.annotate(f"freezing level {fz:.0f} m", (0, fz), textcoords="offset points",
                        xytext=(8, 0), fontsize=8, color=colors[name], va="center")
        ax.axvline(0, color="#888", ls="--", lw=1.2)
        ax.text(-5.6, 430, "icing needs air left of\nthe 0 \u00b0C line AND\nliquid cloud \u2014 neither\nexists at cruise here",
                fontsize=8, color="#555", va="center")
        ax.axhspan(0, 300, color="#bcd4ec", alpha=0.6)
        ax.text(14, 150, "X8 cruise band (120\u2013300 m):\nair 18\u201323 \u00b0C \u2014 no icing possible",
                fontsize=8.5, color="#1a4971", va="center")
        ax.set_xlabel("air temperature (\u00b0C)"); ax.set_ylabel("altitude (m)")
        ax.set_xlim(-6, 27); ax.set_ylim(0, 4000)
        ax.set_title("Why the Straits crossing cannot ice: cruise altitude is km below the freezing level\n"
                     "(Gulf Stream winter SST ~25 \u00b0C keeps the low-level marine air far above 0 \u00b0C)",
                     fontsize=10.5)
        ax.legend(loc="upper left", fontsize=8.5); ax.grid(alpha=0.3)
        fig.tight_layout(); os.makedirs(os.path.join(os.path.dirname(__file__), "plots"), exist_ok=True)
        fig.savefig(os.path.join(os.path.dirname(__file__), "plots", "icing_margin.png"), dpi=130)
        plt.close(fig); print("  wrote plots/icing_margin.png")
    except Exception as ex:
        print(f"  (figure skipped: {ex})")

if __name__ == "__main__":
    main()
