#!/usr/bin/env python3
"""
Silicon-anode batteries, modeled for real against the X8 crossing oracle.

`chemistry.py` ranks the four buyable rechargeable chemistries (LiPo, Li-ion,
LiFePO4, Si-anode) on a clean 4-way comparison and keeps Si-anode at a single
round PACK-level 400 Wh/kg. This script opens up that one "Si-anode" bar into the
REAL commercial silicon landscape and works each variant's actual specs through
the SAME oracle (`cross_sim.py`): still-air range on a 2.0 kg reference pack, the
minimum pack that still crosses 150 km (calm and in the ESE trade), and the max
payload the airframe can carry at its 6.0 kg structural max.

CELL vs PACK. Vendor headline Wh/kg are CELL-level. The crossing is WEIGHT-limited
and flies a PACK (cells + BMS + wiring + holder), which always derates below the
cells. This study's own Li-ion anchor is cell 265 -> pack 225 Wh/kg = 0.85. Silicon
cells use thicker electrodes/packaging, so we take a slightly harder DERATE = 0.82
cell->pack for every silicon variant, stated in the table. (LiPo/Li-ion rows are
already pack-level, straight from cross_sim.CHEM.)

The silicon variants (cell Wh/kg -> pack Wh/kg at 0.82), each anchored to a VERIFIED
Amprius/NanoGraf figure (README §6b has the links; numbers confirmed Dec 2026):
  NanoGraf M38 18650    270 cell -> 221 pack    NanoGraf INR-18650-M38, from its 2025 datasheet:
                                                3800 mAh, 3.55 V, 777 Wh/L, 270 Wh/kg, 50 g. CAVEAT:
                                                the datasheet does NOT state a silicon anode ("INR"
                                                is an NMC designation); NanoGraf MARKETS its 18650 as
                                                silicon-graphene (IEEE Spectrum/electrek), but that is
                                                press, not the datasheet. And at 270 Wh/kg the pack
                                                (221) merely TIES Li-ion (225) -- so the one buyable
                                                "silicon" 18650 is NO pack-level energy step-up.
  Amprius SiCore 3C      346 cell -> 284 pack   silicon-CARBON (Group14 SCC55) pouch, the
                                                high-power 3C config (346 Wh/kg / 787 Wh/L,
                                                Amprius catalog); COMMERCIALLY AVAILABLE.
  Amprius SiCore 450     450 cell -> 369 pack   SiCore high-energy cell (Apr-2025 launch,
                                                "near-term mass production"); COMMERCIAL.
  Amprius SiMaxx 500     500 cell -> 410 pack   silicon-NANOWIRE; 500 Wh/kg / 1300 Wh/L
                                                THIRD-PARTY VALIDATED (Jul-2025); the
                                                frontier, ALLOCATION-LIMITED aerospace/defense.
  Amprius 520 (CES'26)   520 cell -> 426 pack   CES 2026 Best-of-Innovation award, 520 Wh/kg
                                                -- "highest known of any commercial battery."
cross_sim.CHEM keeps a round 400 Wh/kg for "Si-anode" -- that is this 500-validated-cell
class at pack (computed 410 here), rounded, so chemistry.py's clean 4-way bar stays intact.

Competition & DIY feasibility are a data table (COMPETITION below) summarized in the
README; the one-line distinction is: cell-makers (Amprius, Enovix, NanoGraf) sell finished
CELLS you can build a pack from; material-makers (Sila, Group14) sell anode POWDER to cell
factories -- you cannot roll a cell at home. So "build your own Si-anode pack" = buy Si-anode
CELLS and spot-weld + BMS them like any RC pack. The pack build is NOT the wall (spot-weld + BMS
is standard RC practice); the wall is CELLS. Two things stop a DIYer: (1) the real-energy
silicon cells (Amprius 450-520 Wh/kg) are allocation-locked aerospace/defense, not buyable; and
(2) the "silicon" 18650 that DOES have a public datasheet, NanoGraf's M38, lists only 270 Wh/kg
(its datasheet never even states a silicon anode) -- that is ~Li-ion-21700 class, so it buys no
pack-level energy. There is thus NO buyable cell that gives a real silicon step-up today.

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

# NanoGraf INR-18650-M38, from the 2025 product datasheet (hosted at stortronics.com):
#   3800 mAh typ, 3.55 V nom, 777 Wh/L, 270 Wh/kg specific energy, 50 g max weight.
# The datasheet does NOT state the anode chemistry ("INR" is an NMC-cathode designation);
# NanoGraf markets its 18650 as a silicon-graphene cell in press, but not on this datasheet.
NG_AH, NG_V, NG_G = 3.8, 3.55, 0.050
NG_CELL_WHKG = (NG_AH * NG_V) / NG_G          # = 270 Wh/kg, reproducing the datasheet's spec

# Variant landscape. (name, cell_whkg, derate_or_None, availability, note)
# derate None => the number is already PACK-level (the LiPo/Li-ion reference anchors).
VARIANTS = [
    ("LiPo",                  cs.CHEM['LiPo']['whkg'],   None,   "off-the-shelf",
        "hobby default pack (ref)"),
    ("Li-ion",                cs.CHEM['Li-ion']['whkg'], None,   "off-the-shelf",
        "best buyable today; what the study flies (ref)"),
    ("NanoGraf M38 18650",    NG_CELL_WHKG,              DERATE, "defense/B2B",
        "INR-18650-M38 datasheet 270 Wh/kg/777 Wh/L; Si marketed, not datasheet-stated"),
    ("Amprius SiCore 3C",     346.0,                     DERATE, "commercial",
        "silicon-carbon pouch, 346 Wh/kg/787 Wh/L @ 3C; buyable"),
    ("Amprius SiCore 450",    450.0,                     DERATE, "commercial",
        "high-energy cell, Apr-2025 'near-term mass production'"),
    ("Amprius SiMaxx 500",    500.0,                     DERATE, "allocation-ltd",
        "silicon-nanowire; 500 Wh/kg/1300 Wh/L 3rd-party validated"),
    ("Amprius 520 (CES'26)",  520.0,                     DERATE, "flagship/future",
        "CES 2026 award, 'highest known commercial' 520 Wh/kg"),
]

# Competition landscape (DATA, not computed). Columns:
#   maker, approach, sells, cell_class, for_a_diy_pack
COMPETITION = [
    ("Amprius SiMaxx",  "Si nanowire (99.5-99.9% Si)", "finished cells",
        "450-520 Wh/kg", "frontier density, but allocation-limited -> not buyable in qty"),
    ("Amprius SiCore",  "Si-carbon (Group14 SCC55)",   "finished cells",
        "340-450 Wh/kg", "SiCore pouch is buyable; most SiMaxx users moved here by end-2025"),
    ("Enovix",          "3D 100%-silicon architecture","finished cells",
        "~950 Wh/L (vol.)", "Amprius's primary named rival; smartphone-first form factors"),
    ("Sila",            "Si-composite anode MATERIAL", "anode powder",
        "material only",   "sells powder to cell factories (Mercedes G-Class) -> can't DIY a cell"),
    ("Group14",         "Si-carbon SCC55 MATERIAL",    "anode powder",
        "material only",   "SUPPLIES Amprius its SCC55 -> a supplier to a rival, not a cell seller"),
    ("NanoGraf",        "Si-graphene (marketed)",      "finished cells",
        "M38: 270 Wh/kg DS", "datasheet silent on anode; 270 Wh/kg ~ Li-ion; mainly defense (FAStBat/Thales)"),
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


def diy_nanograf_build():
    """Concrete DIY pack of NanoGraf 18650 silicon-graphene CELLS. Returns the
    smallest 6S*P series/parallel pack (cell count, pack mass, Wh) that crosses
    150 km calm with the 20% reserve intact, plus whether it also beats the trade."""
    pack_whkg = NG_CELL_WHKG * DERATE          # 246 Wh/kg at pack
    out = []
    chosen_calm = None
    for P in range(2, 8):                      # 6S2P .. 6S7P
        n = 6 * P
        cells_wh = n * NG_AH * NG_V
        cells_kg = n * NG_G
        pack_kg = round(cells_kg / DERATE, 2)  # add BMS/holder/wiring via the derate
        whu = cs.usable_wh(pack_kg, pack_whkg)
        calm = cs.best_cross(DRY + pack_kg, whu, LEG, CD0, E, ETA, TRADE_FROM, 0.0) is not None
        trade = cs.best_cross(DRY + pack_kg, whu, LEG, CD0, E, ETA, TRADE_FROM, TRADE_MS) is not None
        out.append(dict(config=f"6S{P}P", cells=n, pack_wh=round(cells_wh, 0),
                        pack_kg=pack_kg, crosses_calm=calm, crosses_trade7=trade))
        if calm and chosen_calm is None:
            chosen_calm = out[-1]
    return pack_whkg, out, chosen_calm


def run():
    cs.COURSE_DEG = SOUTH
    rows = []
    fig_data = []

    print("=" * 104)
    print(f"SILICON-ANODE BATTERIES FOR REAL   (DRY {DRY:.2f} kg, eta {ETA}, 20% reserve, "
          f"cell->pack derate {DERATE})")
    print(f"the crossing is WEIGHT-limited, so PACK Wh/kg decides it; vendor headlines are CELL-level")
    print("=" * 104)
    print(f"{'variant':22} {'cell':>5} {'der':>4} {'pack':>5} {'rng@2.0':>8} "
          f"{'minCalm':>8} {'minTr7':>8} {'maxPL@6':>8}  availability")

    diy_row = None
    for name, cell_whkg, der, avail, note in VARIANTS:
        pack = cell_whkg if der is None else cell_whkg * der
        rng = still_air_range_km(PACK_REF, pack)
        pkc, _ = cs.min_pack_to_cross(LEG, CD0, E, ETA, TRADE_FROM, 0.0, pack)
        pkt, _ = cs.min_pack_to_cross(LEG, CD0, E, ETA, TRADE_FROM, TRADE_MS, pack)
        Bmtow, maxpl = max_payload_at_mtow(pack)
        calm_s = f"{pkc:.2f}kg" if pkc else "never"
        trade_s = f"{pkt:.2f}kg" if pkt else "never"
        der_s = "pack" if der is None else f"{der:.2f}"
        print(f"{name:22} {cell_whkg:5.0f} {der_s:>4} {pack:5.0f} {rng:7.0f}km "
              f"{calm_s:>8} {trade_s:>8} {maxpl:6.2f}kg  {avail} ({note})")
        row = dict(variant=name, kind=("reference" if der is None else "silicon"),
                   cell_whkg=round(cell_whkg, 0), derate=("" if der is None else der),
                   pack_whkg=round(pack, 0), range_2p0kg_km=round(rng, 0),
                   min_pack_calm_kg=(round(pkc, 2) if pkc else ""),
                   min_pack_trade7_kg=(round(pkt, 2) if pkt else ""),
                   Bmtow_kg=(Bmtow if Bmtow else ""), max_payload_mtow_kg=(maxpl if maxpl else ""),
                   availability=avail, diy_config="", diy_cells="", diy_pack_kg="", diy_pack_wh="")
        rows.append(row)
        if name.startswith("NanoGraf"):
            diy_row = row
        # reference LiPo/Li-ion and the silicon frontier both go on the figure
        fig_data.append((name, pack, rng, (pkc or 0.0), (pkt or 0.0),
                         ("reference" if der is None else "silicon"), name.startswith("NanoGraf")))

    # ---- DIY NanoGraf concrete pack: can we roll our own? -------------------------
    pack_whkg, builds, chosen = diy_nanograf_build()
    print("\n" + "-" * 104)
    print("CAN WE BUILD OUR OWN? NanoGraf M38 18650 pack "
          f"({NG_AH} Ah x {NG_V} V, {NG_G*1000:.0f} g/cell = {NG_CELL_WHKG:.0f} Wh/kg datasheet cell "
          f"-> {pack_whkg:.0f} Wh/kg pack)")
    print("-" * 104)
    print(f"{'config':>7} {'cells':>6} {'pack Wh':>8} {'pack kg':>8}  crosses?")
    for b in builds:
        tag = ("calm + trade" if b['crosses_trade7'] else
               "calm only" if b['crosses_calm'] else "short even calm")
        print(f"{b['config']:>7} {b['cells']:6d} {b['pack_wh']:7.0f}W {b['pack_kg']:7.2f}kg  {tag}")
    if chosen:
        print(f"\n  -> smallest pack that crosses 150 km calm: {chosen['config']} "
              f"({chosen['cells']} cells, {chosen['pack_wh']:.0f} Wh, {chosen['pack_kg']:.2f} kg).")
        print(f"     Spot-weld + BMS is standard RC practice -- the pack BUILD is not the hard part.")
        print(f"     But at the M38 datasheet 270 Wh/kg, the pack is ~{pack_whkg:.0f} Wh/kg = ~Li-ion "
              f"({cs.CHEM['Li-ion']['whkg']:.0f}): NO silicon step-up.")
        print(f"     The real-energy silicon (Amprius 450-520 Wh/kg) is allocation-locked, so no BUYABLE")
        print(f"     cell gives a pack-level silicon gain today. Cell sourcing, not assembly, is the wall.")
        # record the chosen build on the DIY variant row so the README traces to the CSV
        if diy_row is not None:
            diy_row['diy_config'] = chosen['config']
            diy_row['diy_cells'] = chosen['cells']
            diy_row['diy_pack_kg'] = chosen['pack_kg']
            diy_row['diy_pack_wh'] = chosen['pack_wh']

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
    print("\nReading it: the real-energy (Amprius) silicon variants flip the binding limit at MTOW from")
    print("ENERGY to the airframe's 2.0 kg rated payload -- a tiny pack crosses, so you carry the full load.")
    print("(NanoGraf's M38 stays energy-limited at 1.87 kg payload -- it is Li-ion-class, not a step-up.)")
    print(f"The frontier (Amprius SiMaxx, ~{500*DERATE:.0f} pack) roughly triples LiPo's range but is")
    print(f"allocation-locked. The only silicon 18650 with a public datasheet (NanoGraf M38, {NG_CELL_WHKG:.0f} Wh/kg")
    print(f"-> ~{NG_CELL_WHKG*DERATE:.0f} pack) merely TIES Li-ion ({cs.CHEM['Li-ion']['whkg']:.0f}) -- and its datasheet never even states")
    print("a silicon anode. So no buyable cell gives a real silicon step-up today: cell SOURCING is the wall.")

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
    SI_GRAD = ["#a78bfa", "#9273f0", "#7c3aed", "#6d28d9"]  # ascending density
    DIY_COL = "#fbbf24"

    def color_for(name, kind, is_diy, si_idx):
        if is_diy:
            return DIY_COL
        if kind == "reference":
            return REF_COL.get(name, "#4ade80")
        return SI_GRAD[min(si_idx, len(SI_GRAD) - 1)]

    # order by pack density ascending so the frontier is on top
    data = sorted(fig_data, key=lambda d: d[1])
    labels = [d[0] for d in data]
    packs = [d[1] for d in data]
    ranges = [d[2] for d in data]
    mincalm = [d[3] for d in data]
    mintr = [d[4] for d in data]
    kinds = [d[5] for d in data]
    isdiy = [d[6] for d in data]
    si_rank = {}
    r = 0
    for name, _p, _rg, _c, _t, kind, ddiy in data:
        if kind == "silicon" and not ddiy:
            si_rank[name] = r; r += 1
    cols = [color_for(labels[i], kinds[i], isdiy[i], si_rank.get(labels[i], 0))
            for i in range(len(labels))]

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
    # a "never crosses" case shows as a hatched capped bar at the x-limit
    XMAX = 3.2
    calm_plot = [c if c > 0 else XMAX for c in mincalm]
    tr_plot = [t if t > 0 else XMAX for t in mintr]
    bc = ax2.barh(ycalm, calm_plot, height=h, color=cols, edgecolor=GRID, label="calm")
    bt = ax2.barh(ytr, tr_plot, height=h, color=cols, alpha=0.5, edgecolor=GRID,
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

    leg = [Patch(facecolor="#9273f0", edgecolor=GRID, label="Amprius silicon"),
           Patch(facecolor=DIY_COL, edgecolor=GRID, label="NanoGraf 18650 (defense/B2B)"),
           Patch(facecolor="#4ade80", edgecolor=GRID, label="Li-ion / LiPo (reference)")]
    ax1.legend(handles=leg, loc="lower right", fontsize=8.4, framealpha=0.0, labelcolor=FG)

    fig.suptitle("Silicon-anode batteries for real: the commercial landscape on the X8 crossing",
                 fontweight="bold", fontsize=13.5, x=0.012, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots", "si_anode.png")
    fig.savefig(outp, dpi=130); plt.close(fig)
    print(f"wrote {outp}")


if __name__ == "__main__":
    run()
