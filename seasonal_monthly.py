#!/usr/bin/env python3
"""
MONTH-by-MONTH crossing feasibility -- the fine-grained version of seasonal.py.

seasonal.py groups the year into four seasons; this flies ALL 12 months x BOTH
crossing directions x BOTH chemistries, so the single "~8 m/s winter trade" the
study headlines is seen as just one cell in a 24-cell grid -- and you can read off
which calendar months a given pack actually crosses in.

Wind climatology (sourced; same basis as seasonal.py):
  - Monthly mean wind SPEED, Key West (WeatherSpark hourly 1980-2016): windiest
    Oct-May (peak Nov ~14.4 mph), calmest Jul-Aug (~9.5 mph). Over the open Straits
    runs ~+1.5 m/s higher than the land station (Gulf-Stream vertical mixing).
  - DIRECTION: held at the study's canonical prevailing E/ESE trade (110 deg FROM),
    the same direction the verdict table (README sec 11) and seasonal.py use, so this
    monthly sweep is consistent with the verdict and isolates the SPEED axis. The
    route is ~N-S (190/010 deg), so the trade is ~full CROSSWIND (a crab penalty that
    is the same whichever way you fly); direction sets only the small along-track
    (head/tail) term. NOTE: the Key West climatology shows the winter trade backs
    toward NE/ENE (USDA station wind-frequency file; NE most frequent Oct-Dec), which
    would make winter favor SOUTHBOUND -- the same way the NW cold fronts already do
    (sec 10/11). That refinement is flagged, not applied here, to keep the sweep's
    direction consistent with the verdict table.
  - Winter (Dec-Feb) additionally gets cold-front NW surges (NWS GMZ074, 20-35 kt);
    those are a separate regime (seasonal.py), not the monthly-mean trade shown here.

Out: logs/seasonal_monthly.csv, plots/seasonal_monthly.png
Run: python3 seasonal_monthly.py            (figure needs matplotlib)
"""
import os, csv, math
import cross_sim as cs

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MPH    = [13.6,13.3,13.3,12.7,11.4,10.1,9.5,9.5,10.6,13.0,14.4,13.9]   # WeatherSpark station
TRADE_FROM = 110.0                                                     # canonical E/ESE trade (sec 11)
DIR_FR = [TRADE_FROM]*12                                               # held constant; see header NOTE
MS = 0.44704
OPEN_WATER = 1.5                     # open-Straits enhancement over the land station
DIRS = {"KW->Cuba (S)": 190.0, "Cuba->KW (N)": 10.0}
LEG  = cs.LEG_COAST                  # 150 km
PACK_REF = 2.2                       # the study's reference Li-ion pack (kg)
MAX_PACK = cs.AUW_REINF - cs.DRY_MASS  # biggest structurally-allowed pack (~4.54 kg)

def over_water_ms(i): return MPH[i]*MS + OPEN_WATER

def components(course, wind_from, wspd):
    c = math.radians(course); u = (math.sin(c), math.cos(c)); p = (math.cos(c), -math.sin(c))
    wto = math.radians(wind_from+180.0); w = (wspd*math.sin(wto), wspd*math.cos(wto))
    return w[0]*u[0]+w[1]*u[1], w[0]*p[0]+w[1]*p[1]      # along (+tail), cross

def main():
    rows = []
    print("="*94)
    print("MONTH-BY-MONTH crossing of the 150 km leg -- min pack to cross, by direction & chemistry")
    print(f"  over-water wind = WeatherSpark station mph + {OPEN_WATER} m/s; eta 0.48, 20% reserve; "
          f"ref pack {PACK_REF} kg, max {MAX_PACK:.2f} kg")
    print("="*94)
    for chem in ("LiPo", "Li-ion"):
        whkg = cs.CHEM[chem]["whkg"]
        print(f"\n-- {chem} @ {whkg:.0f} Wh/kg --")
        print(f"  {'mon':4} {'wind':>6} {'from':>5} | "
              + " | ".join(f"{d:>13}" for d in DIRS))
        for i, mon in enumerate(MONTHS):
            ms = over_water_ms(i); wfrom = DIR_FR[i]
            cells = []
            for dname, course in DIRS.items():
                cs.COURSE_DEG = course
                al, cr = components(course, wfrom, ms)
                pk, b = cs.min_pack_to_cross(LEG, cs.CD0_DEF, cs.E_DEF, 0.48, wfrom, ms, whkg)
                if pk is None:
                    verdict = "never"; auw = None; th = None; crosses_ref = False
                else:
                    auw = cs.DRY_MASS + pk; th = b[1]["t_h"]
                    crosses_ref = pk <= PACK_REF
                    verdict = f"{pk:.2f}kg{'*' if crosses_ref else ''}"
                cells.append(verdict)
                rows.append(dict(chem=chem, month=mon, wind_ms=round(ms,1), wind_from=wfrom,
                                 direction=dname, along_ms=round(al,1), cross_ms=round(cr,1),
                                 min_pack_kg=("" if pk is None else round(pk,2)),
                                 auw_kg=("" if auw is None else round(auw,2)),
                                 t_h=("" if th is None else round(th,2)),
                                 crosses_on_ref_pack=int(crosses_ref)))
            cs.COURSE_DEG = 190.0
            print(f"  {mon:4} {ms:5.1f}m {wfrom:4.0f} | " + " | ".join(f"{c:>13}" for c in cells))
        print(f"  (* = crosses on the {PACK_REF} kg reference pack; 'never' = needs more than the "
              f"{MAX_PACK:.2f} kg max pack)")

    os.makedirs(os.path.join(os.path.dirname(__file__), "logs"), exist_ok=True)
    with open(os.path.join(os.path.dirname(__file__), "logs", "seasonal_monthly.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("\nwrote logs/seasonal_monthly.csv")
    make_fig(rows)

def make_fig(rows):
    try:
        import numpy as np, matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        winds = [over_water_ms(i) for i in range(12)]
        def series(chem, dname):
            out = []
            for i, mon in enumerate(MONTHS):
                r = next(x for x in rows if x["chem"]==chem and x["month"]==mon and x["direction"]==dname)
                out.append(np.nan if r["min_pack_kg"]=="" else float(r["min_pack_kg"]))
            return out
        fig, (axw, axp) = plt.subplots(2, 1, figsize=(10.5, 7.2), facecolor="white",
                                       gridspec_kw={"height_ratios":[1,1.6]}, sharex=True)
        x = np.arange(12)
        axw.bar(x, winds, color="#9ec5e8", width=0.6)
        axw.axhline(8.0, color="#d8572a", ls="--", lw=1.2)
        axw.text(0.1, 8.15, "the study's headline ~8 m/s = ONE month (Nov)", fontsize=7.8, color="#a33")
        axw.set_ylabel("over-water\nwind (m/s)"); axw.set_ylim(0, 9.5); axw.grid(axis="y", alpha=0.3)
        axw.set_title("Month-by-month Straits crossing: wind, and the min Li-ion pack to cross 150 km\n"
                      "(the '~8 m/s winter trade' is just one of twelve monthly cells)", fontsize=11)
        for chem, col, mk in [("Li-ion","#1f77b4","o"), ("LiPo","#d62728","s")]:
            for dname, ls in [("KW->Cuba (S)","-"), ("Cuba->KW (N)","--")]:
                axp.plot(x, series(chem, dname), ls=ls, marker=mk, ms=5, color=col, lw=1.6,
                         label=f"{chem} {dname}")
        axp.axhline(PACK_REF, color="#2ca02c", lw=1.3); axp.text(0.05, PACK_REF+0.05,
                    f"{PACK_REF} kg reference pack", fontsize=7.8, color="#2a7")
        axp.axhline(MAX_PACK, color="#555", ls=":", lw=1.2); axp.text(0.05, MAX_PACK+0.05,
                    f"{MAX_PACK:.1f} kg max pack (6 kg AUW)", fontsize=7.8, color="#555")
        axp.set_ylabel("min pack to cross (kg)"); axp.set_ylim(0, MAX_PACK+0.6)
        axp.set_xticks(x); axp.set_xticklabels(MONTHS); axp.grid(alpha=0.3)
        axp.legend(fontsize=7.6, ncol=2, loc="upper center")
        fig.tight_layout(); os.makedirs(os.path.join(os.path.dirname(__file__),"plots"), exist_ok=True)
        fig.savefig(os.path.join(os.path.dirname(__file__),"plots","seasonal_monthly.png"), dpi=130)
        plt.close(fig); print("wrote plots/seasonal_monthly.png")
    except Exception as ex:
        print(f"(figure skipped: {ex})")

if __name__ == "__main__":
    main()
