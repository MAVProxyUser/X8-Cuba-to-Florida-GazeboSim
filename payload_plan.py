#!/usr/bin/env python3
"""
Right-size the battery to the mission, and bank the freed weight as PAYLOAD.

The earlier plan FIXED a 2.2 kg pack and varied payload, so the lighter loadings landed
with a lot of battery unused -- dead weight that could have been payload. This instead
sizes the battery to the MINIMUM that still crosses 150 km calm with the 20% reserve
intact, at each payload, and reports the MAX payload the airframe can carry under its
MTOW and rated-payload limits.

Reality-anchored (see README): NTNU wind-tunnel drag polar (e=0.61) + the diydrones
113 km-flight-calibrated efficiency (eta=0.48). Li-ion pack at the honest 225 Wh/kg.
"""
import csv, os
import cross_sim as cs

ETA   = 0.48
CHEM  = 'Li-ion'; WHKG = cs.CHEM[CHEM]['whkg']
MTOW  = cs.AUW_REINF        # 6.0 kg reinforced (lower bound of the X8 Pro 6-8 kg max)
DRY   = cs.DRY_MASS         # 1.46 kg
LEG   = cs.LEG_COAST        # 150 km
RES   = cs.RESERVE          # 0.20
CD0,E = cs.CD0_DEF, cs.E_DEF
RATED_PAYLOAD = 2.0         # X8 Pro rated payload is 1.0-2.0 kg; use the top of the range
FIXED_PACK = 2.20           # the old "one fixed pack" for the before/after comparison

cs.COURSE_DEG = 190.0       # Key West -> Cuba

def min_batt_for_payload(P, wspd=0.0, wind_from=110.0, auw_cap=MTOW):
    """Smallest Li-ion battery (kg) so a (DRY+B+P) aircraft still crosses 150 km with
    the 20% reserve intact. Returns (battery_kg, auw_kg, t_h) or (None,None,None)."""
    B = 0.30
    while B <= 5.0:
        m = DRY + B + P
        if auw_cap and m > auw_cap + 1e-9:
            return None, None, None
        b = cs.best_cross(m, cs.usable_wh(B, WHKG), LEG, CD0, E, ETA, wind_from, wspd)
        if b:
            V, r = b
            return round(B, 2), round(m, 2), r['t_h']
        B += 0.02
    return None, None, None

def payload_at_fixed_pack(pack_kg):
    """With a FIXED pack, the biggest payload that still crosses (reserve intact)."""
    P = 0.0
    best = 0.0
    while P <= RATED_PAYLOAD + 1e-9:
        m = DRY + pack_kg + P
        if m > MTOW + 1e-9:
            break
        b = cs.best_cross(m, cs.usable_wh(pack_kg, WHKG), LEG, CD0, E, ETA, 110.0, 0.0)
        if b:
            best = P
        P += 0.05
    return round(best, 2)

def run():
    print("=" * 84)
    print(f"RIGHT-SIZED BATTERY -> MAX PAYLOAD   (reality: wind-tunnel e={E}, diydrones eta={ETA})")
    print(f"airframe: DRY {DRY:.2f} kg | {CHEM} {WHKG:.0f} Wh/kg | MTOW {MTOW:.1f} kg | "
          f"rated payload <= {RATED_PAYLOAD:.1f} kg | calm {LEG:.0f} km | {RES*100:.0f}% reserve")
    print("=" * 84)

    # --- payload<->battery frontier (size the pack to the mission at each payload) ---
    print(f"\n{'payload':>8} {'min batt':>9} {'AUW':>6} {'t(h)':>6}  airframe")
    rows = []
    P = 0.0
    while P <= RATED_PAYLOAD + 1e-9:
        B, m, th = min_batt_for_payload(P)
        if B is None:
            print(f"{P:7.2f}kg {'--':>9} {'--':>6} {'--':>6}  over MTOW")
            rows.append(dict(payload_kg=round(P,2), min_batt_kg="", auw_kg="", t_h="",
                             fits="0"))
        else:
            tag = ("stock<=3.5" if m <= cs.AUW_STOCK else
                   "Pro normal<=4.5" if m <= 4.5 else "Pro max 6-8")
            print(f"{P:7.2f}kg {B:7.2f}kg {m:6.2f} {th:6.2f}  {tag}")
            rows.append(dict(payload_kg=round(P,2), min_batt_kg=B, auw_kg=m,
                             t_h=round(th,3), fits="1"))
        P += 0.1

    # --- the headline: max payload = payload at MTOW (payload grows with AUW), capped ---
    #     at the rated load. Fly at the ceiling and size the battery to the mission.
    Bmtow = None; B = 0.30
    while B <= MTOW - DRY + 1e-9:
        if cs.best_cross(MTOW, cs.usable_wh(B, WHKG), LEG, CD0, E, ETA, 110.0, 0.0):
            Bmtow = round(B, 2); break
        B += 0.01
    max_pl = round(min(MTOW - DRY - Bmtow, RATED_PAYLOAD), 2)
    print(f"\n*** MAX PAYLOAD across 150 km calm = {max_pl:.2f} kg "
          f"(battery {Bmtow:.2f} kg, AUW {DRY+Bmtow+max_pl:.2f} kg) ***")
    if max_pl >= RATED_PAYLOAD - 1e-6:
        print(f"    -> the airframe's RATED payload ({RATED_PAYLOAD:.1f} kg) binds before energy/MTOW:")
        print(f"       you can carry the full rated load and still cross. Energy is NOT the limit.")
    else:
        print(f"    -> MTOW ({MTOW:.1f} kg) binds first; rated payload {RATED_PAYLOAD:.1f} kg not reachable calm.")

    # --- before/after: fixed 2.2 kg pack vs right-sized, at the useful MTOW points ---
    print(f"\n{'at AUW':>8} | {'fixed 2.2kg pack':>22} | {'right-sized battery':>26}")
    print(f"{'ceiling':>8} | {'payload that crosses':>22} | {'battery':>10} {'payload gained':>15}")
    for ceil, name in [(cs.AUW_STOCK, "stock 3.5"), (4.5, "Pro normal"), (MTOW, "Pro max 6.0")]:
        # fixed pack: payload = ceiling - DRY - 2.2, if that pack crosses at that AUW
        fixed_pl = ceil - DRY - FIXED_PACK
        m_fixed = ceil
        crosses_fixed = (fixed_pl >= 0 and
            cs.best_cross(m_fixed, cs.usable_wh(FIXED_PACK, WHKG), LEG, CD0, E, ETA, 110.0, 0.0))
        # right-sized: at this AUW ceiling, min battery and the payload it frees
        # (fly at the ceiling for max payload; payload = ceiling - DRY - min_batt)
        Bc = None
        B = 0.30
        while B <= ceil - DRY + 1e-9:
            if cs.best_cross(ceil, cs.usable_wh(B, WHKG), LEG, CD0, E, ETA, 110.0, 0.0):
                Bc = round(B, 2); break
            B += 0.02
        rs_pl = None if Bc is None else round(min(ceil - DRY - Bc, RATED_PAYLOAD), 2)
        fx = f"{fixed_pl:.2f} kg" + ("" if crosses_fixed else " (short)") if fixed_pl >= 0 else "n/a"
        rs = "n/a" if Bc is None else f"{Bc:.2f} kg -> {rs_pl:.2f} kg"
        print(f"{name:>8} | {fx:>22} | {rs:>26}")

    op = os.path.join(os.path.dirname(__file__), "logs", "payload_plan.csv")
    os.makedirs(os.path.dirname(op), exist_ok=True)
    with open(op, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"\nwrote {op}")

if __name__ == "__main__":
    run()
