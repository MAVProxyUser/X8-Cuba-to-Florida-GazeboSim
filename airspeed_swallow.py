#!/usr/bin/env python3
"""
"What is the airspeed velocity of an unladen X8?"  --  "LiPos or Li-ion?"

The Monty Python bridgekeeper's trap (Holy Grail), answered with the oracle.
An UNLADEN X8 (no payload) still carries a battery, and the chemistry sets the
battery's WEIGHT. Best-range cruise airspeed scales with sqrt(wing loading), so:

  (A) at EQUAL PACK WEIGHT the airspeed is IDENTICAL for LiPo and Li-ion (same
      weight) -- only the RANGE differs (Li-ion packs more Wh per kg).
  (B) for the SAME MISSION ENERGY the LiPo pack is heavier, so the unladen X8
      cruises a few percent FASTER on LiPo, but doesn't go as far.

So "African or European?" has a real answer: the chemistry barely moves the
AIRSPEED (~12 m/s either way -- about the cruise of a real European swallow);
it decides the RANGE (and payload, sec 6b/7).

Reproduce:  python3 airspeed_swallow.py   ->  logs/airspeed_swallow.csv
"""
import os, csv
import cross_sim as cs

HERE = os.path.dirname(os.path.abspath(__file__))
DRY  = cs.DRY_MASS                      # 1.46 kg, UNLADEN (no payload)
CD0, E, ETA = cs.CD0_DEF, cs.E_DEF, 0.48
cs.RHO = 1.225                          # ISA sea level

def profile(auw):
    Vbr = cs.best_range_V_still(auw, CD0, E)
    P   = cs.Pelec_level(auw, Vbr, CD0, E, ETA)
    return Vbr, cs.vstall(auw), P

def range_km(auw, usable_wh):
    Vbr, _, P = profile(auw)
    return Vbr * (usable_wh / P) * 3.6

rows = []
# (A) EQUAL PACK MASS -- identical weight -> identical airspeed, different range
PACK = 2.2
for chem in ("LiPo", "Li-ion"):
    whkg = cs.CHEM[chem]['whkg']; uwh = cs.usable_wh(PACK, whkg); auw = DRY + PACK
    Vbr, Vst, _ = profile(auw)
    rows.append(dict(basis="equal pack mass 2.2 kg", chem=chem, cell_whkg=round(whkg),
                     pack_kg=round(PACK, 2), auw_kg=round(auw, 2),
                     Vbr_ms=round(Vbr, 2), Vbr_kmh=round(Vbr*3.6, 1),
                     Vstall_ms=round(Vst, 2), usable_wh=round(uwh),
                     range_km=round(range_km(auw, uwh))))
# (B) EQUAL USABLE ENERGY -- same Wh; heavier LiPo pack -> faster, shorter
UWH = 350.0
for chem in ("LiPo", "Li-ion"):
    whkg = cs.CHEM[chem]['whkg']; pack = UWH / (whkg*(1-cs.RESERVE)); auw = DRY + pack
    Vbr, Vst, _ = profile(auw)
    rows.append(dict(basis="equal usable energy 350 Wh", chem=chem, cell_whkg=round(whkg),
                     pack_kg=round(pack, 2), auw_kg=round(auw, 2),
                     Vbr_ms=round(Vbr, 2), Vbr_kmh=round(Vbr*3.6, 1),
                     Vstall_ms=round(Vst, 2), usable_wh=round(UWH),
                     range_km=round(range_km(auw, UWH))))

print('"AIRSPEED VELOCITY OF AN UNLADEN X8?"  --  "LiPos or Li-ion?"   (unladen = no payload)')
print(f"  DRY (no payload) = {DRY:.2f} kg   ISA sea level, best-range cruise")
hdr = f"{'basis':<26}{'chem':<8}{'pack kg':>8}{'AUW':>7}{'Vbr m/s':>9}{'km/h':>7}{'Vstall':>8}{'range km':>10}"
print(hdr); print("-"*len(hdr))
for r in rows:
    print(f"{r['basis']:<26}{r['chem']:<8}{r['pack_kg']:>8}{r['auw_kg']:>7}"
          f"{r['Vbr_ms']:>9}{r['Vbr_kmh']:>7}{r['Vstall_ms']:>8}{r['range_km']:>10}")
a = [r for r in rows if r['basis'].startswith('equal pack')]
b = [r for r in rows if r['basis'].startswith('equal usable')]
print("-"*len(hdr))
print(f"(A) equal pack weight: airspeed IDENTICAL at {a[0]['Vbr_ms']} m/s -- "
      f"range {a[0]['range_km']} (LiPo) vs {a[1]['range_km']} km (Li-ion).")
print(f"(B) equal energy: heavier LiPo pack ({b[0]['pack_kg']} vs {b[1]['pack_kg']} kg) -> "
      f"{b[0]['Vbr_ms']} vs {b[1]['Vbr_ms']} m/s "
      f"({(b[0]['Vbr_ms']/b[1]['Vbr_ms']-1)*100:+.0f} %), range {b[0]['range_km']} vs {b[1]['range_km']} km.")
out = os.path.join(HERE, 'logs', 'airspeed_swallow.csv')
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f"\nwrote {os.path.relpath(out, HERE)}")
