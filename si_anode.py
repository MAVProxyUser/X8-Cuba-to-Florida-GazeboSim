#!/usr/bin/env python3
"""
Silicon-anode batteries, modeled for real against the X8 crossing oracle.

`chemistry.py` ranks the four buyable rechargeable chemistries (LiPo, Li-ion,
LiFePO4, Si-anode) on a clean 4-way comparison and keeps Si-anode at a single
round PACK-level 400 Wh/kg. This script opens up that one "Si-anode" bar into the
REAL commercial silicon landscape (Amprius) and works each variant's actual specs
through the SAME oracle (`cross_sim.py`): still-air range on a 2.0 kg reference
pack, the minimum pack that still crosses 150 km (calm and in the ESE trade), and
the max payload the airframe can carry at its 6.0 kg structural max.

CELL vs PACK. Vendor headline Wh/kg are CELL-level. The crossing is WEIGHT-limited
and flies a PACK (cells + BMS + wiring + holder), which always derates below the
cells. This study's own Li-ion anchor is cell 265 -> pack 225 Wh/kg = 0.85. For the
POUCH silicon rows (no hobby pack to weigh) we take a slightly harder DERATE = 0.82
cell->pack. The one silicon row we can ANCHOR TO A REAL PACK is the cylindrical
Amprius SA10: the Lumenier NAV 4S2P pack (118.4 Wh / 415 g) MEASURES 285 Wh/kg from a
~300 Wh/kg cell = 0.95, so SA10 uses that measured derate. (LiPo/Li-ion rows are
already pack-level, straight from cross_sim.CHEM.)

TWO TIERS of Amprius silicon, and they differ in what you can actually BUY:
  BUYABLE TODAY -- retail FPV channel -- the CYLINDRICAL SiCore SA-series:
    Amprius SA10 (18650, 4 Ah, ~300 cell -> 285 pack MEASURED) and its 21700 6 Ah
    sibling (~300 cell). Sold as loose cells AND finished packs by Lumenier (a whole
    NAV line), Green/Upgrade Energy, RaceDayQuads/GetFPV, UAVcells, SHLIZONE, Master
    Instruments -- in the same shopping cart as LiPo. A REAL ~25-30% pack-level
    step-up over graphite Li-ion (225 -> 285). This is the row that corrects the old
    "no buyable silicon beats Li-ion" claim.
  ALLOCATION-LOCKED FRONTIER -- aerospace/defense -- the high-energy POUCH:
    SiCore 450 and SiMaxx 500-520 (369-426 pack). 2-3x LiPo, third-party validated,
    CES-2026 award -- but shipped as B2B/allocation orders (AALTO/Airbus; drone OEMs
    from a U.S. pilot line), NOT a hobby-shop part. cross_sim.CHEM's round 400 Wh/kg
    "Si-anode" is this 500-validated class at pack (410 here), rounded, so
    chemistry.py's clean 4-way bar stays intact.

Competition is a data table (COMPETITION below). The honest two-part answer: a modest
but REAL silicon step-up (Amprius SA10 cylindrical, ~285 pack) IS buyable retail today
and beats Li-ion ~25-30%; the big 2-3x frontier (SiMaxx pouch) is the part that stays
allocation-locked. Pack assembly was never the wall (spot-weld + BMS is standard RC
practice); cell SOURCING is the wall only for the FRONTIER, not for silicon as such.

Deterministic: no randomness. Writes logs/si_anode.csv and plots/si_anode.png.
"""
import csv, os
import cross_sim as cs

ETA = 0.48
LEG = cs.LEG_COAST                 # 150 km nearest-coast crossing
CD0, E = cs.CD0_DEF, cs.E_DEF      # clean wind-tunnel polar (0.0236 / 0.61)
PACK_REF = 2.0                     # kg, common reference pack mass (matches chemistry.py)
TRADE_FROM, TRADE_MS = 110.0, 7.0  # typical ESE winter trade
SOUTH = 190.0                      # Key West -> Cuba course
MTOW = cs.AUW_REINF                # 6.0 kg reinforced (X8 Pro structural max)
DRY = cs.DRY_MASS                  # 1.46 kg fixed airframe+propulsion+avionics
RATED_PAYLOAD = 2.0                # X8 Pro rated payload ceiling (used in payload_plan.py)
DERATE = 0.82                      # silicon cell->pack (vs 0.85 for this study's Li-ion)

# Variant landscape. (name, cell_whkg, derate_or_None, availability, note)
# derate None => the number is already PACK-level (the LiPo/Li-ion reference anchors).
VARIANTS = [
    ("LiPo",                  cs.CHEM['LiPo']['whkg'],   None,   "off-the-shelf",
        "hobby default pack (ref)"),
    ("Li-ion",                cs.CHEM['Li-ion']['whkg'], None,   "off-the-shelf",
        "best GRAPHITE pack; what the study flies (ref)"),
    ("Amprius SA10 18650",    300.0,                     0.95,   "retail (FPV)",
        "SiCore 4Ah cylindrical; Lumenier NAV 4S2P pack MEASURES 285 (der 0.95); buyable now"),
    ("Amprius SiCore 3C",     346.0,                     DERATE, "B2B (drone OEM)",
        "silicon-carbon pouch, 346 Wh/kg/787 Wh/L @ 3C"),
    ("Amprius SiCore 450",    450.0,                     DERATE, "B2B (drone OEM)",
        "high-energy pouch, Apr-2025 'near-term mass production'"),
    ("Amprius SiMaxx 500",    500.0,                     DERATE, "allocation-ltd",
        "silicon-nanowire pouch; 500 Wh/kg/1300 Wh/L 3rd-party validated"),
    ("Amprius 520 (CES'26)",  520.0,                     DERATE, "flagship/future",
        "CES 2026 award pouch, 'highest known commercial' 520 Wh/kg"),
]

# Competition landscape (DATA, not computed). Columns:
#   maker, approach, sells, cell_class, for_a_diy_pack
COMPETITION = [
    ("Amprius SiMaxx",  "Si nanowire (99.5-99.9% Si)", "finished cells",
        "450-520 Wh/kg", "frontier density, but allocation-limited -> not buyable in qty"),
    ("Amprius SiCore",  "Si-carbon (Group14 SCC55)",   "finished cells",
        "285-450 Wh/kg", "CYLINDRICAL SA10/21700 sold RETAIL (Lumenier/UAVcells); pouch is B2B"),
    ("Enovix",          "3D 100%-silicon architecture","finished cells",
        "~950 Wh/L (vol.)", "Amprius's primary named rival; smartphone-first form factors"),
    ("Sila",            "Si-composite anode MATERIAL", "anode powder",
        "material only",   "sells powder to cell factories (Mercedes G-Class) -> can't DIY a cell"),
    ("Group14",         "Si-carbon SCC55 MATERIAL",    "anode powder",
        "material only",   "SUPPLIES Amprius its SCC55 -> a supplier to a rival, not a cell seller"),
    ("Enevate/Nexeon/StoreDot/EnPower", "Si-anode tech (various)", "mostly material/licensing",
        "development",     "mostly not buyable finished cells today"),
]


def still_air_range_km(pack_kg, whkg):
    """Best (min energy/distance) still-air range for a pack of this chemistry.
    Identical method to chemistry.py so the two scripts agree on shared variants."""
    m = cs.DRY_MASS + pack_kg
    whu = cs.usable_wh(pack_kg, whkg)
    best = (1e9, 0.0); V = 1.15 * cs.vstall(m)
    while V <= 30.0:
        P = cs.Pelec_level(m, V, CD0, E, ETA)
        best = min(best, (P / V, V)); V += 0.25
    return (whu * 3600.0 / best[0]) / 1000.0


def max_payload_at_mtow(whkg):
    """Fly at the 6.0 kg structural max, size the pack to the MINIMUM that crosses
    150 km calm, and bank the rest as payload (capped at the rated 2.0 kg). Mirrors
    payload_plan.py's MAX-PAYLOAD computation. Returns (Bmtow_kg, max_payload_kg)."""
    Bmtow = None; B = 0.30
    while B <= MTOW - DRY + 1e-9:
        if cs.best_cross(MTOW, cs.usable_wh(B, whkg), LEG, CD0, E, ETA, 110.0, 0.0):
            Bmtow = round(B, 2); break
        B += 0.01
    if Bmtow is None:
        return None, None
    return Bmtow, round(min(MTOW - DRY - Bmtow, RATED_PAYLOAD), 2)


def run():
    cs.COURSE_DEG = SOUTH
    rows = []
    fig_data = []

    print("=" * 104)
    print(f"SILICON-ANODE BATTERIES FOR REAL   (DRY {DRY:.2f} kg, eta {ETA}, 20% reserve; "
          f"pouch cell->pack {DERATE}, SA10 measured 0.95)")
    print(f"the crossing is WEIGHT-limited, so PACK Wh/kg decides it; vendor headlines are CELL-level")
    print("=" * 104)
    print(f"{'variant':22} {'cell':>5} {'der':>4} {'pack':>5} {'rng@2.0':>8} "
          f"{'minCalm':>8} {'minTr7':>8} {'maxPL@6':>8}  availability")

    for name, cell_whkg, der, avail, note in VARIANTS:
        pack = cell_whkg if der is None else cell_whkg * der
        rng = still_air_range_km(PACK_REF, pack)
        pkc, _ = cs.min_pack_to_cross(LEG, CD0, E, ETA, TRADE_FROM, 0.0, pack)
        pkt, _ = cs.min_pack_to_cross(LEG, CD0, E, ETA, TRADE_FROM, TRADE_MS, pack)
        Bmtow, maxpl = max_payload_at_mtow(pack)
        mpr = still_air_range_km(MTOW - DRY, pack)   # MAX pack at 6.0 kg AUW, no payload (traces §1b)
        calm_s = f"{pkc:.2f}kg" if pkc else "never"
        trade_s = f"{pkt:.2f}kg" if pkt else "never"
        der_s = "pack" if der is None else f"{der:.2f}"
        print(f"{name:22} {cell_whkg:5.0f} {der_s:>4} {pack:5.0f} {rng:7.0f}km "
              f"{calm_s:>8} {trade_s:>8} {maxpl:6.2f}kg  {avail} ({note})")
        rows.append(dict(variant=name, kind=("reference" if der is None else "silicon"),
                   cell_whkg=round(cell_whkg, 0), derate=("" if der is None else der),
                   pack_whkg=round(pack, 0), range_2p0kg_km=round(rng, 0),
                   max_pack_reach_km=round(mpr, 0),
                   min_pack_calm_kg=(round(pkc, 2) if pkc else ""),
                   min_pack_trade7_kg=(round(pkt, 2) if pkt else ""),
                   Bmtow_kg=(Bmtow if Bmtow else ""), max_payload_mtow_kg=(maxpl if maxpl else ""),
                   availability=avail))
        fig_data.append((name, pack, rng, (pkc or 0.0), (pkt or 0.0),
                         ("reference" if der is None else "silicon"), avail))

    # ---- can we build our own? (prose; the answer is cell sourcing, not assembly) -----
    print("\n" + "-" * 104)
    print("CAN WE BUILD OUR OWN SILICON PACK? The pack BUILD was never the wall -- spot-welding")
    print("cells + a BMS is standard RC practice. And CELL SOURCING is only HALF-walled:")
    print("  - BUYABLE: Amprius SA-series CYLINDRICAL SiCore (SA10 18650 4Ah ~285 pack; 21700 6Ah)")
    print("    sells retail as cells AND finished packs (Lumenier, Green, UAVcells, RDQ, SHLIZONE,")
    print("    Master Instruments) -- a real ~25-30% pack step-up over Li-ion you can buy today;")
    print("  - WALLED: the 450-520 Wh/kg POUCH frontier (SiMaxx) is allocation-locked aerospace/")
    print("    defense, and material-makers (Sila, Group14) sell anode POWDER, not cells.")
    print("  => a MODEST silicon step-up is buyable now; only the 2-3x FRONTIER stays out of reach.")

    # ---- competition table (data) -------------------------------------------------
    print("\n" + "-" * 104)
    print("WHO IS AMPRIUS'S COMPETITION? (cell-makers sell CELLS you can build a pack from;")
    print(" material-makers sell anode POWDER to cell factories -- you cannot roll a cell at home)")
    print("-" * 104)
    print(f"{'maker':34} {'approach':30} {'sells':>18}")
    for maker, approach, sells, cell_class, diy in COMPETITION:
        print(f"{maker:34} {approach:30} {sells:>18}")
        print(f"{'':34} {cell_class:30} {diy}")

    # ---- reading it ---------------------------------------------------------------
    print("\nReading it: the BUYABLE cylindrical SA10 (~285 pack) already beats Li-ion ~25-30%, and at")
    print("MTOW a small pack crosses so payload hits the 2.0 kg rated cap -- real gains you can order now.")
    print(f"The POUCH frontier (Amprius SiMaxx, ~{500*DERATE:.0f} pack) roughly triples LiPo's range but")
    print("is allocation-locked aerospace/defense. So: a modest silicon step-up is buyable today; only the")
    print("2-3x frontier is still walled -- by cell SOURCING, not pack assembly.")

    # ---- write CSV ----------------------------------------------------------------
    outp = os.path.join(os.path.dirname(__file__), "logs", "si_anode.csv")
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"\nwrote {outp}  ({len(rows)} rows)")

    make_figure(fig_data)


def make_figure(fig_data):
    """Two-panel dark figure: (L) still-air range on a 2.0 kg pack per variant vs the
    150 km crossing; (R) min pack to cross, calm vs ESE-trade-7, vs the 2.0 kg pack."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    BG, FG, GRID = "#0f1419", "#e8e8e8", "#2a3340"
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": FG, "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG,
        "axes.edgecolor": GRID, "grid.color": GRID, "font.size": 10, "axes.titlesize": 12})

    REF_COL = {"LiPo": "#2dd4bf", "Li-ion": "#4ade80"}
    AVAIL_COL = {                       # silicon bars colored by what you can BUY
        "retail (FPV)":    "#38bdf8",   # sky blue    = buyable retail today (SA10)
        "B2B (drone OEM)": "#f59e0b",   # amber       = commercial B2B order (SiCore pouch)
        "allocation-ltd":  "#a78bfa",   # purple      = allocation-locked frontier (SiMaxx)
        "flagship/future": "#7c3aed",   # deep purple = flagship/future pouch
    }

    def color_for(name, kind, avail):
        if kind == "reference":
            return REF_COL.get(name, "#4ade80")
        return AVAIL_COL.get(avail, "#7c3aed")

    # order by pack density ascending so the frontier is on top
    data = sorted(fig_data, key=lambda d: d[1])
    labels = [d[0] for d in data]
    packs = [d[1] for d in data]
    ranges = [d[2] for d in data]
    mincalm = [d[3] for d in data]
    mintr = [d[4] for d in data]
    kinds = [d[5] for d in data]
    avails = [d[6] for d in data]
    cols = [color_for(labels[i], kinds[i], avails[i]) for i in range(len(labels))]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 4.9))
    y = list(range(len(labels)))

    # --- left: still-air range on a 2.0 kg pack ---
    ax1.barh(y, ranges, color=cols, edgecolor=GRID, height=0.66)
    ax1.axvline(cs.LEG_COAST, color="#60a5fa", lw=1.6, ls="--")
    ax1.text(cs.LEG_COAST + 4, -0.75, "150 km crossing", color="#60a5fa", fontsize=8.5, va="center")
    for i, (rg, pk) in enumerate(zip(ranges, packs)):
        ax1.text(rg + 6, i, f"{rg:.0f} km  ·  {pk:.0f} Wh/kg pack", va="center", fontsize=8.6, color=FG)
    ax1.set_yticks(y); ax1.set_yticklabels(labels, fontsize=10, fontweight="bold")
    ax1.set_xlabel("still-air range on the SAME 2.0 kg pack  (km)")
    ax1.set_xlim(0, max(ranges) * 1.62)
    ax1.set_title("How far a 2.0 kg pack flies the crossing X8", fontweight="bold", loc="left")
    ax1.grid(axis="x", alpha=0.25); ax1.set_axisbelow(True)
    for sp in ("top", "right"): ax1.spines[sp].set_visible(False)

    # --- right: min pack to cross, calm vs ESE-trade-7 ---
    h = 0.36
    ycalm = [i + h/2 for i in y]
    ytr = [i - h/2 for i in y]
    XMAX = 3.2
    calm_plot = [c if c > 0 else XMAX for c in mincalm]
    tr_plot = [t if t > 0 else XMAX for t in mintr]
    ax2.barh(ycalm, calm_plot, height=h, color=cols, edgecolor=GRID, label="calm")
    ax2.barh(ytr, tr_plot, height=h, color=cols, alpha=0.5, edgecolor=GRID,
             hatch="///", label="ESE trade 7 m/s")
    for i in range(len(labels)):
        if mincalm[i] > 0:
            ax2.text(mincalm[i] + 0.04, ycalm[i], f"{mincalm[i]:.2f}", va="center", fontsize=8, color=FG)
        if mintr[i] > 0:
            ax2.text(mintr[i] + 0.04, ytr[i], f"{mintr[i]:.2f}", va="center", fontsize=8, color=FG)
        else:
            ax2.text(XMAX - 0.05, ytr[i], "never", va="center", ha="right", fontsize=8,
                     color="#f87171", fontweight="bold")
    ax2.axvline(2.0, color="#60a5fa", lw=1.4, ls="--")
    ax2.text(2.0 + 0.03, len(labels) - 0.4, "2.0 kg ref pack", color="#60a5fa", fontsize=8.5, va="center")
    ax2.set_yticks(y); ax2.set_yticklabels([])
    ax2.set_xlim(0, XMAX)
    ax2.set_xlabel("smallest pack that still crosses 150 km  (kg)")
    ax2.set_title("Min pack to cross: calm (solid) vs ESE trade (hatched)", fontweight="bold", loc="left")
    ax2.grid(axis="x", alpha=0.25); ax2.set_axisbelow(True)
    for sp in ("top", "right"): ax2.spines[sp].set_visible(False)

    leg = [Patch(facecolor="#4ade80", edgecolor=GRID, label="Li-ion / LiPo (reference)"),
           Patch(facecolor="#38bdf8", edgecolor=GRID, label="Amprius SA10 — buyable retail"),
           Patch(facecolor="#f59e0b", edgecolor=GRID, label="Amprius SiCore pouch — B2B"),
           Patch(facecolor="#a78bfa", edgecolor=GRID, label="Amprius SiMaxx — allocation-locked")]
    ax1.legend(handles=leg, loc="lower right", fontsize=7.6, framealpha=0.0, labelcolor=FG)

    fig.suptitle("Silicon-anode batteries for real: the commercial landscape on the X8 crossing",
                 fontweight="bold", fontsize=13.5, x=0.012, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots", "si_anode.png")
    fig.savefig(outp, dpi=130); plt.close(fig)
    print(f"wrote {outp}")


if __name__ == "__main__":
    run()
