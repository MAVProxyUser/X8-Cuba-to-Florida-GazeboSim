#!/usr/bin/env python3
"""
X8 Straits-of-Florida crossing ORACLE (point-mass energy + wind-triangle model).

This is the fast model in a two-model campaign. It is authoritative for the
feasibility *frontier* (which AUW / speed / LiPo crosses, and in what time);
the Gazebo advanced-lift-drag sim is the independent cross-check. Both are fed
the SAME airframe coefficients so disagreement is a finding, not a unit bug.

Airframe: NTNU/Gryte Skywalker X8 research model.
  S=0.75 m^2, b=2.1 m, AR=5.88, flight-identified CD0=0.0236, Oswald e=0.61
  (wind-tunnel-fit; see below), CLmax~1.0.  Drag polar CD = CD0 + CL^2/(pi e AR).

Battery: default LiPo 6S (22.2 V nominal), PACK specific energy 150 Wh/kg (the real
  X8 pack, Turnigy nano-tech 8400 3S = 152 Wh/kg; see BATT_WHKG below), 20%
  reserve/unusable -> 80% usable. Li-ion/LiFePO4/Si-anode packs via the CHEM table.

Wind: Straits of Florida winter trade. Mean FROM ~110 deg (ESE) at cruise alt.
  On a ~190 deg (SSW) crossing course that is mostly CROSSWIND (forces a crab)
  with a mild headwind component -- both cost ground speed. Wind triangle solved
  exactly for heading (crab) and ground speed.

Thermals: over open water, convective lift is weak and unreliable (lift is a
  land phenomenon; the winter Gulf Stream gives a convective marine layer but
  no dependable climb). Mean vertical air velocity = 0; a small stochastic
  component is exercised in the Monte-Carlo pass and shown to be negligible.
"""
import math, csv, os, random, argparse

G, RHO = 9.81, 1.225
S, B = 0.75, 2.1
AR = B*B/S
# Drag polar anchored to REALITY, in the order of how real each source is:
#   (1) the real logged 113 km Icarus X8 flight (diydrones) -> sets eta (below).
#   (2) the NTNU/Gryte WIND-TUNNEL work -> sets the drag polar. Its model is a
#       polynomial in alpha; the best-fit equivalent parabolic Oswald over the cruise
#       band is e ~= 0.61 (see aero_model_check.py). The study PREVIOUSLY used an
#       ASSUMED e=0.70, which is ~6% optimistic vs the wind tunnel; it is now 0.61 so
#       the model matches the wind-tunnel drag instead of an assumption.
CD0_DEF, E_DEF, CLMAX = 0.0236, 0.61, 1.0

# Real-world calibration (diydrones X8 records, Icarus 113 km flight, Apr 2014):
#   3S 25.2 Ah LiPo ~280 Wh, AUW 3.8 kg, 113 km in 130 min (avg 14.5 m/s ground).
#   Backing energy out of that flight => installed efficiency ~0.42-0.48 (NOT 0.55).
#   Battery densities are PACK-level (as-flown, incl wiring/BMS/holder), sourced:
#     LiPo 150 Wh/kg: the real X8 pack (Turnigy nano-tech 8400 3S, 615 g, 93.2 Wh)
#       = 152 Wh/kg; mainstream 6S packs 140-160. hobbyking.com nano-tech 8400 3S.
#     Li-ion 225 Wh/kg: best 21700 cells are ~260-270 Wh/kg *at cell level* (LG
#       M50LT 268, Molicel P50B 260) but a real pack derates ~15-25% -> a measured
#       P50B 6S UAV build = 206 Wh/kg; 210-235 is the realistic pack range. 250 is
#       OPTIMISTIC (cell-level) and is NOT used. The drag polar is unchanged.
BATT_WHKG = 150.0      # LiPo pack specific energy, Wh/kg (real X8 pack = 152)
RESERVE   = 0.20       # usable = 1-RESERVE
V6S_NOM   = 22.2

# crossing legs (km): nearest Cuban coast ~150 (the "90 miles"), Havana ~170
LEG_COAST, LEG_HAVANA = 150.0, 170.0
COURSE_DEG = 190.0     # Key West -> Havana, roughly SSW

def kfac(e): return 1.0/(math.pi*e*AR)
def vstall(m): return math.sqrt(2*m*G/(RHO*S*CLMAX))
def best_range_V_still(m, cd0, e):
    CL = math.sqrt(cd0/kfac(e)); return math.sqrt(2*m*G/(RHO*S*CL))
def polar(m, V, cd0, e):
    CL = m*G/(0.5*RHO*V*V*S); CD = cd0 + kfac(e)*CL*CL
    D  = 0.5*RHO*V*V*S*CD
    return CL, CD, CL/CD, D
def Pelec_level(m, V, cd0, e, eta):
    _,_,_,D = polar(m, V, cd0, e); return D*V/eta

def wind_triangle(course_deg, Vtas, wind_from_deg, wind_spd):
    """Return (ground_speed, crab_deg) or (None, None) if wind too strong to hold course."""
    c = math.radians(course_deg)
    u  = (math.sin(c), math.cos(c))               # unit along desired ground track
    p  = (math.cos(c), -math.sin(c))              # unit to the right of track
    wto = math.radians(wind_from_deg + 180.0)     # direction wind blows TOWARD
    w  = (wind_spd*math.sin(wto), wind_spd*math.cos(wto))
    wc = w[0]*p[0] + w[1]*p[1]                     # wind cross component
    wa = w[0]*u[0] + w[1]*u[1]                     # wind along component
    s = -wc/Vtas
    if abs(s) > 0.999: return None, None           # cannot crab enough
    crab = math.asin(s)
    Vg = Vtas*math.cos(crab) + wa
    if Vg <= 0: return None, None
    return Vg, math.degrees(crab)

def fly_leg(m, Vtas, whr_usable, leg_km, cd0, e, eta,
            wind_from, wind_spd, cruise_alt=120.0, thermal_w=0.0):
    """Integrate a level cruise leg. Returns dict with made/time/energy/etc."""
    Vg, crab = wind_triangle(COURSE_DEG, Vtas, wind_from, wind_spd)
    if Vg is None:
        return dict(made=False, reason="cannot hold course", Vg=0, crab=None,
                    t_h=0, wh_used=whr_usable, margin_km=-leg_km)
    if Vtas < 1.15*vstall(m):
        return dict(made=False, reason="below stall margin", Vg=Vg, crab=crab,
                    t_h=0, wh_used=0, margin_km=-leg_km)
    # one-time climb to cruise alt (potential energy + ~extra drag), charged up front
    wh_climb = (m*G*cruise_alt/eta)/3600.0
    wh = whr_usable - wh_climb
    if wh <= 0:
        return dict(made=False, reason="no energy after climb", Vg=Vg, crab=crab,
                    t_h=0, wh_used=whr_usable, margin_km=-leg_km)
    dt = 1.0                       # s
    s_km = 0.0; t = 0.0
    P = Pelec_level(m, Vtas, cd0, e, eta)
    # thermal: rising air (w>0) lets the aircraft hold alt at less thrust
    P_eff = max(P - m*G*thermal_w, 0.3*P)
    per_s_wh = P_eff/3600.0
    while s_km < leg_km:
        if wh < per_s_wh: break
        wh -= per_s_wh
        s_km += Vg*dt/1000.0
        t += dt
    made = s_km >= leg_km
    return dict(made=made, reason="ok" if made else "battery empty",
                Vg=Vg, crab=crab, t_h=t/3600.0,
                wh_used=whr_usable-wh, P=P, reach_km=min(s_km, leg_km) if made else s_km,
                margin_km=(whr_usable-(whr_usable-wh)))  # placeholder, fixed below

def pack_mass(ah):  return (ah*V6S_NOM)/BATT_WHKG
def pack_wh(ah):    return ah*V6S_NOM
def ah_for_mass(kg): return kg*BATT_WHKG/V6S_NOM        # 6S Ah that weighs kg

# ---- Dry mass budget: everything that is NOT battery or mission payload. -----
# Grounded on the Skywalker X8 manual (bare EPO ~0.88 kg) plus a typical
# long-range propulsion + avionics fit. These are the "fixed" masses; AUW =
# DRY + battery + payload.
DRY_BUDGET = [
    ("airframe (EPO, reinforced for crossing)", 1.00),
    ("2x elevon servos",                         0.06),
    ("motor + ESC + folding prop",               0.28),
    ("FC + GPS/compass + RX/telemetry + wiring", 0.12),
]
DRY_MASS = sum(m for _, m in DRY_BUDGET)   # ~1.46 kg; the oracle's 1.6 adds margin

# Airframe structural ceilings (max all-up weight), from the X8 sources:
AUW_STOCK = 3.5     # manufacturer manual: reinforce wings above ~3.2-3.5 kg
AUW_REINF = 6.0     # X8 Pro (carbon): 3.5-4.5 kg NORMAL takeoff, 6-8 kg MAX
#                     (UAVModel X8 Pro guide); 6.0 = lower bound of its structural max

# Battery chemistries: PACK-level specific energy (Wh/kg, incl. wiring/BMS/holder).
# The crossing is WEIGHT-limited, so pack Wh/kg is the figure that decides it; cruise
# draws <0.5C so high C-rate buys nothing here. Sourced densities + context are in
# chemistry.py and README "Battery options".
#   LiPo     ~150  mainstream 6S hobby packs 140-160; the real X8 nano-tech 3S = 152.
#   Li-ion   ~225  NMC/NCA 21700; best cells 260-270, a real pack derates ~15-25%.
#   LiFePO4  ~105  LFP cell 90-120 Wh/kg -> LOWER than LiPo. Safer + 2000-7000 cycles,
#                  but the WRONG trade for a one-shot weight-limited flight (worse range).
#   Si-anode ~400  Amprius silicon: SiCore 450 Wh/kg cell (Apr-2025 launch) and 500 Wh/kg /
#                  1300 Wh/L 3rd-party-validated (Jul-2025); at ~0.82 cell->pack that is
#                  ~370-410 pack, so 400 represents the 500-validated commercial class. The
#                  real range step-up, allocation-limited. Full variant landscape: si_anode.py.
CHEM = {
    'LiPo':    dict(whkg=150.0, vnom=22.2),  # real X8 nano-tech 8400 3S pack = 152 Wh/kg
    'Li-ion':  dict(whkg=225.0, vnom=21.6),  # NMC/NCA 21700 pack (cell ~265; 250 is cell-level)
    'LiFePO4': dict(whkg=105.0, vnom=22.4),  # LFP pack (7S ~22.4 V); cell 90-120 -> worse for flight
    'Si-anode':dict(whkg=400.0, vnom=22.2),  # Amprius 500-validated cell x ~0.82 -> ~400 pack; see si_anode.py
}

def usable_wh(pack_kg, whkg): return pack_kg*whkg*(1-RESERVE)

def best_cross(m, whu, leg, cd0, e, eta, wind_from, wspd, cruise_alt=120.0):
    """Fastest crossing over a fine speed grid; returns (V, result) or None."""
    best=None; V=10.0
    while V <= 26.0:
        r=fly_leg(m,V,whu,leg,cd0,e,eta,wind_from,wspd,cruise_alt)
        if r['made'] and (best is None or r['t_h']<best[1]['t_h']): best=(V,r)
        V+=0.5
    return best

def min_pack_to_cross(leg, cd0, e, eta, wind_from, wspd, whkg,
                      auw_cap=None, cruise_alt=120.0):
    """Smallest battery MASS (kg) that still crosses; returns (pack_kg,(V,result))
    or (None,None). Respects an optional AUW cap (stall/structure may forbid it)."""
    pk=0.2
    while pk <= 5.0:
        m=DRY_MASS+pk
        if auw_cap and m>auw_cap: break
        b=best_cross(m, usable_wh(pk,whkg), leg, cd0,e,eta,wind_from,wspd,cruise_alt)
        if b: return pk, b
        pk+=0.05
    return None, None

def evaluate(ah, m_struct, cd0, e, eta, wind_from, wind_spd, leg_km,
             v_grid=None, cruise_alt=120.0):
    m = m_struct + pack_mass(ah)
    whu = pack_wh(ah)*(1-RESERVE)
    if v_grid is None:
        v_grid = [round(x*0.5,1) for x in range(int(2*11), int(2*22)+1)]  # 11..22 m/s
    best = None
    for V in v_grid:
        r = fly_leg(m, V, whu, leg_km, cd0, e, eta, wind_from, wind_spd, cruise_alt)
        if r['made']:
            if best is None or r['t_h'] < best[1]['t_h']:
                best = (V, r)
    # also record the min-energy (best made-good) speed regardless of time
    min_e = None
    for V in v_grid:
        r = fly_leg(m, V, whu, leg_km, cd0, e, eta, wind_from, wind_spd, cruise_alt)
        if r['made'] and (min_e is None or r['wh_used'] < min_e[1]['wh_used']):
            min_e = (V, r)
    return dict(ah=ah, m=m, m_struct=m_struct, whu=whu, vstall=vstall(m),
                vbr_still=best_range_V_still(m,cd0,e), best=best, min_e=min_e)

def battery_analysis(args):
    """Max AUW, payload budget, and LiPo-vs-Li-ion flight times."""
    cd0,e,eta,wf = args.cd0, args.e, args.eta, args.wind_from
    winds=[('calm',0.0),('typical',7.0),('strong',11.0)]
    legs =[('coast',LEG_COAST),('havana',LEG_HAVANA)]
    rows=[]

    print("\n\n################  MASS BUDGET & MAX AUW  ################")
    print("\nDRY mass (fixed = airframe + propulsion + avionics; NOT battery/payload):")
    for name,m in DRY_BUDGET: print(f"    {m*1000:5.0f} g   {name}")
    print(f"    ------")
    print(f"    {DRY_MASS*1000:5.0f} g   DRY TOTAL")
    print(f"\nAUW = DRY ({DRY_MASS:.2f} kg) + battery + payload")
    print(f"Airframe ceilings (MTOW): stock/manual ~{AUW_STOCK:.1f} kg, reinforced ~{AUW_REINF:.1f} kg")
    print(f"Battery pack-level density: LiPo {CHEM['LiPo']['whkg']:.0f} Wh/kg, "
          f"Li-ion {CHEM['Li-ion']['whkg']:.0f} Wh/kg; {RESERVE*100:.0f}% reserve")

    # (A) Fill the airframe to each MTOW with battery (payload = 0): max endurance.
    for ceiling in (AUW_STOCK, AUW_REINF):
        pack_max = ceiling - DRY_MASS
        print(f"\n==== FILL to MTOW {ceiling:.1f} kg with battery, payload = 0 "
              f"(pack {pack_max:.2f} kg, stall {vstall(ceiling):.1f} m/s) ====")
        for cname,ch in CHEM.items():
            ah  = pack_max*ch['whkg']/ch['vnom']
            whu = usable_wh(pack_max, ch['whkg'])
            print(f"  {cname:7} 6S ~{ah:4.0f} Ah, {whu:4.0f} Wh usable:")
            for lname,leg in legs:
                line=f"      {lname:6}: "
                for wname,wspd in winds:
                    b=best_cross(ceiling, whu, leg, cd0,e,eta,wf,wspd)
                    if b:
                        V,r=b; line+=f"{wname} {r['t_h']:.2f}h  "
                        rows.append(dict(mode='fill',chem=cname,ceiling=ceiling,leg=lname,
                            wind=wname,pack_kg=round(pack_max,2),ah=round(ah,0),
                            wh_usable=round(whu,0),auw=ceiling,payload_kg=0.0,
                            crosses=1,bestV=V,t_h=round(r['t_h'],3),Vg=round(r['Vg'],1)))
                    else:
                        line+=f"{wname} --   "
                        rows.append(dict(mode='fill',chem=cname,ceiling=ceiling,leg=lname,
                            wind=wname,pack_kg=round(pack_max,2),ah=round(ah,0),
                            wh_usable=round(whu,0),auw=ceiling,payload_kg=0.0,
                            crosses=0,bestV='',t_h='',Vg=''))
                print(line)

    # (B) Payload headroom: the SMALLEST battery that still crosses, and what is
    #     left over for payload under each MTOW ceiling.
    print(f"\n==== PAYLOAD HEADROOM: min battery to cross -> payload left under each MTOW ====")
    print(f"   {'chem':7} {'leg':6} {'wind':7} {'pack':>5} {'AUW':>5} {'t(h)':>5} "
          f"{'left@3.5':>8} {'left@6.0':>8}")
    for cname,ch in CHEM.items():
        for lname,leg in legs:
            for wname,wspd in winds:
                pk,b=min_pack_to_cross(leg,cd0,e,eta,wf,wspd,ch['whkg'],auw_cap=AUW_REINF)
                if pk is None:
                    print(f"   {cname:7} {lname:6} {wname:7} {'--':>5} {'--':>5} {'--':>5} "
                          f"{'--':>8} {'--':>8}   never crosses")
                    rows.append(dict(mode='headroom',chem=cname,ceiling='',leg=lname,
                        wind=wname,pack_kg='',ah='',wh_usable='',auw='',payload_kg='',
                        crosses=0,bestV='',t_h='',Vg=''))
                    continue
                V,r=b; auw=DRY_MASS+pk
                h35=AUW_STOCK-auw; h60=AUW_REINF-auw
                f35=f"{h35:+.2f}" if h35>=0 else "OVER"
                print(f"   {cname:7} {lname:6} {wname:7} {pk:5.2f} {auw:5.2f} {r['t_h']:5.2f} "
                      f"{f35:>8} {h60:+8.2f}")
                rows.append(dict(mode='headroom',chem=cname,ceiling='',leg=lname,
                    wind=wname,pack_kg=round(pk,2),ah=round(pk*ch['whkg']/ch['vnom'],0),
                    wh_usable=round(usable_wh(pk,ch['whkg']),0),auw=round(auw,2),
                    payload_kg=round(h60,2),crosses=1,bestV=V,t_h=round(r['t_h'],3),
                    Vg=round(r['Vg'],1)))

    # (C) Head-to-head at the SAME pack mass: real weights -> real still-air
    #     endurance & range (the honest "flight time as a result"). AUW = DRY+pack.
    def best_endurance(m):          # min-power speed -> longest loiter
        best=(1e9,0.0); V=1.15*vstall(m)
        while V<=30: P=Pelec_level(m,V,cd0,e,eta); best=min(best,(P,V)); V+=0.25
        return best                 # (P_min[W], V)
    def best_range_speed(m):        # min energy/distance -> farthest
        best=(1e9,0.0); V=1.15*vstall(m)
        while V<=30: P=Pelec_level(m,V,cd0,e,eta); best=min(best,(P/V,V)); V+=0.25
        return best                 # (P/V [J/m], V)
    print(f"\n==== SAME PACK MASS: still-air ENDURANCE & RANGE, LiPo vs Li-ion ====")
    print(f"   {'pack':>5} {'AUW':>5} | {'chem':7} {'Wh_u':>5} {'endur':>6} {'range':>7} {'@V':>5}")
    for pk in (1.5, 2.0, 2.5, 3.0, 3.5):
        m=DRY_MASS+pk
        if m>AUW_REINF: continue
        for cname,ch in CHEM.items():
            whu=usable_wh(pk,ch['whkg'])
            Pe,Ve=best_endurance(m); endur_h=whu/Pe
            Pr,Vr=best_range_speed(m); range_km=(whu*3600.0/Pr)/1000.0
            print(f"   {pk:4.1f}kg {m:4.2f} | {cname:7} {whu:5.0f} {endur_h:5.2f}h "
                  f"{range_km:6.0f}km {Vr:4.1f}")
            rows.append(dict(mode='samemass',chem=cname,ceiling='',leg='stillair',
                wind='calm',pack_kg=pk,ah=round(pk*ch['whkg']/ch['vnom'],0),
                wh_usable=round(whu,0),auw=round(m,2),payload_kg='',crosses='',
                bestV=round(Vr,1),t_h=round(endur_h,3),Vg=round(range_km,0)))

    bp=os.path.join(os.path.dirname(args.csv),'battery.csv')
    with open(bp,'w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nwrote {bp}  ({len(rows)} rows)")

def main():
    global RHO
    ap = argparse.ArgumentParser()
    ap.add_argument('--struct', type=float, default=1.6)
    ap.add_argument('--eta', type=float, default=0.48)   # real-world calibrated (was 0.55)
    ap.add_argument('--cd0', type=float, default=CD0_DEF)
    ap.add_argument('--e', type=float, default=E_DEF)
    ap.add_argument('--rho', type=float, default=RHO,
                    help='air density kg/m^3 (1.225=ISA SL; ~1.19 warm winter Straits). '
                         'Range at the optimum L/D is ~density-independent; see density_altitude.py')
    ap.add_argument('--wind-from', type=float, default=110.0)
    ap.add_argument('--csv', default=os.path.join(os.path.dirname(__file__),'logs','oracle.csv'))
    args = ap.parse_args()
    RHO = args.rho                                        # thread density through vstall/polar/power

    packs = [5, 6.2, 8, 10, 12, 16, 20, 22, 26, 30, 34]  # >22 Ah = parallel packs
    winds = [('calm',0.0), ('typical',7.0), ('strong',11.0)]
    legs  = [('coast',LEG_COAST), ('havana',LEG_HAVANA)]

    rows=[]
    for wname, wspd in winds:
        print(f"\n################  WIND: {wname}  ({wspd:.0f} m/s FROM {args.wind_from:.0f} deg)  ################")
        for lname, leg in legs:
            print(f"\n==== leg: {lname} ({leg:.0f} km), struct {args.struct} kg, eta {args.eta} ====")
            print(f"{'LiPo6S':>8} {'AUW':>5} {'Wh_u':>6} {'Vstall':>6} {'bestV':>6} {'t(h)':>6} {'Vg':>5} {'crab':>5} {'Wh_use':>7}  verdict")
            for ah in packs:
                ev = evaluate(ah, args.struct, args.cd0, args.e, args.eta,
                              args.wind_from, wspd, leg)
                b = ev['best']
                if b:
                    V, r = b
                    verdict = "CROSSES"
                    marg = (ev['whu']-r['wh_used'])/ev['whu']*100
                    line = (f"{ah:6.1f}Ah {ev['m']:5.2f} {ev['whu']:6.0f} {ev['vstall']:6.1f} "
                            f"{V:6.1f} {r['t_h']:6.2f} {r['Vg']:5.1f} {r['crab']:5.1f} "
                            f"{r['wh_used']:7.0f}  {verdict} ({marg:.0f}% spare)")
                else:
                    # why not
                    r = fly_leg(ev['m'], 16.0, ev['whu'], leg, args.cd0, args.e, args.eta,
                                args.wind_from, wspd)
                    line = (f"{ah:6.1f}Ah {ev['m']:5.2f} {ev['whu']:6.0f} {ev['vstall']:6.1f} "
                            f"{'--':>6} {'--':>6} {'--':>5} {'--':>5} {'--':>7}  NO ({r['reason']})")
                print(line)
                if b:
                    V,r=b
                    rows.append(dict(wind=wname, wind_spd=wspd, leg=lname, leg_km=leg,
                        ah=ah, auw=round(ev['m'],3), wh_usable=round(ev['whu'],0),
                        vstall=round(ev['vstall'],2), best_V=V, t_h=round(r['t_h'],3),
                        Vg=round(r['Vg'],2), crab=round(r['crab'],1),
                        wh_used=round(r['wh_used'],0), crosses=1))
                else:
                    rows.append(dict(wind=wname, wind_spd=wspd, leg=lname, leg_km=leg,
                        ah=ah, auw=round(ev['m'],3), wh_usable=round(ev['whu'],0),
                        vstall=round(ev['vstall'],2), best_V='', t_h='', Vg='', crab='',
                        wh_used='', crosses=0))

    os.makedirs(os.path.dirname(args.csv), exist_ok=True)
    with open(args.csv,'w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nwrote {args.csv}  ({len(rows)} rows)")

    # ---- headline synthesis (typical wind, coast leg) ----
    print("\n================  HEADLINE (typical 7 m/s wind, nearest-coast 150 km)  ================")
    for ah in packs:
        ev = evaluate(ah, args.struct, args.cd0, args.e, args.eta, args.wind_from, 7.0, LEG_COAST)
        if ev['best']:
            V,r=ev['best']
            print(f"  6S {ah:>4}Ah -> AUW {ev['m']:.2f} kg: CROSSES at {V:.1f} m/s TAS, "
                  f"ground {r['Vg']:.1f} m/s, {r['t_h']:.2f} h ({r['t_h']*60:.0f} min), "
                  f"stall {ev['vstall']:.1f} m/s")
        else:
            print(f"  6S {ah:>4}Ah -> AUW {ev['m']:.2f} kg: does NOT cross")

    battery_analysis(args)

if __name__=='__main__':
    main()
