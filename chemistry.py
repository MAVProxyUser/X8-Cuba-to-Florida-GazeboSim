#!/usr/bin/env python3
"""
Battery CHEMISTRY options for the X8 Straits of Florida crossing, in context.

LiPo and Li-ion are not the only choices -- but the crossing is WEIGHT-limited, so the
one figure that decides a chemistry is its PACK-level gravimetric energy density
(Wh/kg, as-flown incl. wiring/BMS/holder). Cell-level numbers and C-rate are red
herrings here: cruise draws <0.5C, so a high-C chemistry buys nothing, and a pack
always derates below its cells. This ranks the realistic rechargeable chemistries by
what they actually deliver on the SAME 2.0 kg pack and by the smallest pack that still
crosses 150 km, southbound in the typical ESE trade.

PACK-level Wh/kg (sourced; see README "Battery options" for links):
  LiPo      ~150   mainstream 6S hobby packs 140-160; the real X8 nano-tech 3S = 152.
  Li-ion    ~225   NMC/NCA 21700; best cells 260-270 Wh/kg, pack derates ~15-25%.
  LiFePO4   ~105   LFP cell 90-120 Wh/kg -> LOWER than LiPo. Safest chemistry and
                   2000-7000 cycles, but the WRONG trade for a one-shot weight-limited
                   flight: ~30% less range for safety/longevity you don't need here.
  Si-anode  ~400   Amprius silicon: SiCore 450 Wh/kg cell (Apr-2025) and 500 Wh/kg /
                   1300 Wh/L 3rd-party-validated (Jul-2025, CES-2026 award 520); at a
                   ~0.82 cell->pack derate that is ~400 at pack. The real range step-up,
                   but allocation-limited. This script keeps Si-anode as one round 400
                   bar; si_anode.py opens up the full commercial variant landscape.

Shown for context but NOT propulsion-viable (so they are left OUT of the cross math):
  Li primary (Li-SOCl2) ~500-700 Wh/kg but milliamp-class current + single-use.
  Lithium-sulfur (Lyten) is entering drone propulsion; no firm pack Wh/kg to cite yet.
"""
import cross_sim as cs

ETA = 0.48
LEG = cs.LEG_COAST          # 150 km nearest-coast crossing
PACK_REF = 2.0             # kg, a common reference pack mass
TRADE_FROM, TRADE_MS = 110.0, 7.0   # typical ESE trade
SOUTH = 190.0              # Key West -> Cuba course

# availability + one-line character of each chemistry (data, not computed)
NOTES = {
    'LiPo':    ("off-the-shelf", "hobby default; cheap, high C-rate"),
    'Li-ion':  ("off-the-shelf", "best mass-market range; 21700 cells everywhere"),
    'LiFePO4': ("off-the-shelf", "safest + longest life, but ~1/3 less energy -> worse here"),
    'Si-anode':("allocation-ltd", "Amprius SiCore/SiMaxx frontier; scarce (see si_anode.py)"),
}

def still_air_range_km(pack_kg, whkg):
    """Best (min energy/distance) still-air range for a pack of this chemistry."""
    m = cs.DRY_MASS + pack_kg
    whu = cs.usable_wh(pack_kg, whkg)
    best = (1e9, 0.0); V = 1.15 * cs.vstall(m)
    while V <= 30.0:
        P = cs.Pelec_level(m, V, cs.CD0_DEF, cs.E_DEF, ETA)
        best = min(best, (P / V, V)); V += 0.25
    return (whu * 3600.0 / best[0]) / 1000.0

# presentation color per chemistry (matches analysis_plots.py palette)
BARCOL = {'LiPo': "#2dd4bf", 'Li-ion': "#4ade80", 'LiFePO4': "#f87171", 'Si-anode': "#a78bfa"}

def make_figure(data):
    """data: list of (chem, whkg, avail, range_km). Writes plots/battery_chemistry.png."""
    import os
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    BG, FG, GRID = "#0f1419", "#e8e8e8", "#2a3340"
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": FG, "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG,
        "axes.edgecolor": GRID, "grid.color": GRID, "font.size": 11, "axes.titlesize": 13})
    data = sorted(data, key=lambda d: d[3])      # ascending range
    chems = [d[0] for d in data]; rng = [d[3] for d in data]
    whkg = [d[1] for d in data]; avail = [d[2] for d in data]
    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    y = range(len(chems))
    ax.barh(list(y), rng, color=[BARCOL[c] for c in chems], edgecolor=GRID, height=0.62)
    ax.axvline(cs.LEG_COAST, color="#60a5fa", lw=1.6, ls="--")
    ax.text(cs.LEG_COAST + 3, -0.6, "150 km crossing", color="#60a5fa", fontsize=9, va="center")
    for i, (c, w, a, r) in enumerate(data):
        ok = "crosses" if r >= cs.LEG_COAST else "short"
        ax.text(r + 5, i, f"{r:.0f} km  ·  {w:.0f} Wh/kg  ·  {a} ({ok})",
                va="center", fontsize=9, color=FG)
    ax.set_yticks(list(y)); ax.set_yticklabels(chems, fontsize=12, fontweight="bold")
    ax.set_xlabel("still-air range on the SAME 2.0 kg pack  (km)")
    ax.set_xlim(0, max(rng) * 1.72)
    ax.set_title("Battery chemistry in context: how far a 2.0 kg pack flies the crossing X8",
                 fontweight="bold", loc="left")
    ax.grid(axis="x", alpha=0.25); ax.set_axisbelow(True)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    fig.tight_layout()
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots", "battery_chemistry.png")
    fig.savefig(outp, dpi=130); plt.close(fig)
    print(f"wrote {outp}")

def run():
    import csv, os
    cs.COURSE_DEG = SOUTH
    rows = []
    fig_data = []
    print("=" * 100)
    print(f"BATTERY OPTIONS for the 150 km crossing   (DRY {cs.DRY_MASS:.2f} kg, eta {ETA}, 20% reserve)")
    print(f"metric that matters = PACK Wh/kg, because the crossing is weight-limited")
    print("=" * 100)
    print(f"{'chemistry':9} {'Wh/kg':>6} {'avail':>14}  {'range@2.0kg':>11} "
          f"{'min calm':>9} {'min trade7':>11}  {'2.0kg crosses?':>15}")
    for chem, ch in cs.CHEM.items():
        whkg = ch['whkg']
        rng = still_air_range_km(PACK_REF, whkg)
        pk_calm, _ = cs.min_pack_to_cross(LEG, cs.CD0_DEF, cs.E_DEF, ETA, TRADE_FROM, 0.0, whkg)
        pk_trade, _ = cs.min_pack_to_cross(LEG, cs.CD0_DEF, cs.E_DEF, ETA, TRADE_FROM, TRADE_MS, whkg)
        calm_s = f"{pk_calm:.2f}kg" if pk_calm else "never"
        trade_s = f"{pk_trade:.2f}kg" if pk_trade else "never"
        # does a fixed 2.0 kg pack cross 150 km, still air and in the trade?
        cross_still = rng >= LEG
        verdict = "yes, still-air" if cross_still else "NO"
        if cross_still and pk_trade and pk_trade <= PACK_REF:
            verdict = "yes (+ trade)"
        avail, _char = NOTES[chem]
        print(f"{chem:9} {whkg:6.0f} {avail:>14}  {rng:9.0f} km {calm_s:>9} {trade_s:>11}  {verdict:>15}")
        rows.append([chem, whkg, avail,
                     f"{rng:.0f}",
                     f"{pk_calm:.2f}" if pk_calm else "",
                     f"{pk_trade:.2f}" if pk_trade else "",
                     "1" if cross_still else "0"])
        fig_data.append((chem, whkg, avail, rng))
    cs.COURSE_DEG = SOUTH
    print("\nReading it: LiFePO4 is SAFER but ~1/3 less energy-dense than LiPo, so it is the"
          "\nworst crossing battery, not a better one. Li-ion is the practical best off-the-shelf"
          "\nchoice. Silicon-anode would roughly double LiPo's range, but you can't buy it at a"
          "\nhobby shop. Li primary and Li-S are shown in the header note, not here, because"
          "\nneither can source cruise current from a buyable, rechargeable pack today.")

    outp = os.path.join(os.path.dirname(__file__), "logs", "chemistry.csv")
    with open(outp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["chem", "pack_whkg", "availability", "range_2.0kg_km",
                    "min_pack_calm_kg", "min_pack_trade7_kg", "crosses_on_2.0kg_stillair"])
        w.writerows(rows)
    print(f"\nwrote {outp}")
    make_figure(fig_data)

if __name__ == "__main__":
    run()
