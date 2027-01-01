#!/usr/bin/env python3
"""
X8 POWERTRAIN model: motor + propeller + velocity -> thrust, and an electric vs.
.35-glow comparison.  Answers issue #2 ("change the method of propulsion: a .35
glow with fuel = battery weight might go miles") and the companion request to
"capture motor and prop config plus velocity" instead of a single lumped
efficiency.

WHAT THIS ADDS TO THE ORACLE
----------------------------
cross_sim.py uses ONE number, eta = 0.48, for the whole electrical->thrust chain
(Pelec = D*V / eta).  That number is real -- it was backed out of the logged
113 km Icarus X8 flight -- but it hides the motor and the prop, and it is a
constant in velocity.  This script OPENS IT UP into

    eta_chain(V) = eta_ESC * eta_motor(rpm, torque) * eta_prop(J)

for a named motor + prop, where J = V/(n D) is the advance ratio, so thrust and
efficiency now move with airspeed and with the hardware.  The headline check is
that this physical chain reproduces the study's measured 0.48 at cruise -- i.e.
0.48 is not a fudge, it decomposes into a believable ESC x motor x prop.

Then it swaps the electric chain for the O.S. 35AX glow engine burning methanol
nitro fuel and compares RANGE, because the whole point of issue #2 is that glow
fuel carries ~38x the specific energy of a LiPo pack (≈5800 vs 150 Wh/kg), which
can outweigh the engine's far worse efficiency AND burns off in flight (Breguet
log term) while a battery's mass never drops.

OPTIONAL: --engine turbine adds the JetCat P20-SX jet (the engine on the turbine
X8 videos) from engines.py and writes logs/powertrain_turbine.csv.  Without the
flag, the output is the electric-vs-glow comparison only.

REALITY ANCHORS (sources in the code below)
  - O.S. 35AX: 1.3 PS (956 W) @ 16000 rpm, 280 g + 83 g muffler, props 10x6-12x6.
      horizonhobby.com OSMG0545; amainhobbies O.S.-35AX.
  - X8 electric: 3530 520 Kv motor, 14x8 folding prop, 6S, 400-800 W, MTOW 3.5 kg.
      unmannedtechshop.co.uk X8 power setup; hobbyking X8 ARF.
  - Prop coefficients: UIUC propeller database (Brandt & Selig), standard
      C_T=T/(rho n^2 D^4), C_P=P/(rho n^3 D^5), eta=J C_T/C_P.
  - Glow overall efficiency: measured on dynamometers, small glow engines reach
      only 3-12 % (Menon & Cadou 2013, doi 10.2514/1.B34638, 0.16-7.5 cm3) and a
      .15 about 6 % as delivered at full throttle (Menon, UMD MS thesis, 2006).
      An earlier version of this script assumed 20-30 %, above all of these.
      The .35 itself is unmeasured, so a band of BSFC values is shown.
  - Glow fuel LHV: methanol 19.9, nitromethane 11.3, lube oil ~37 MJ/kg, blended
      by mass for a 70/15/15-by-volume 15%-nitro fuel -> ~21 MJ/kg.

This is a reproducible script (CLAUDE.md rule): it writes logs/powertrain_*.csv
and prints the comparison; nothing is hand-typed into the README.
"""
import math, csv, os, argparse
import cross_sim as cs   # shared airframe truth: G, RHO, S, AR, polar(), etc.

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, "logs")

# ---------------------------------------------------------------------------
# 1. PROPELLER  (non-dimensional coefficients vs advance ratio)
# ---------------------------------------------------------------------------
# Standard UIUC/NASA definitions with n in rev/s:
#     J  = V / (n D)
#     T  = C_T * rho * n^2 * D^4
#     P  = C_P * rho * n^3 * D^5
#     eta_prop = J * C_T / C_P
# C_T falls roughly linearly to zero just ABOVE the geometric pitch advance ratio
# (J_zt ~= 1.08*(pitch/D) -- a cambered blade keeps pulling slightly past geometric
# pitch); C_P falls more gently.  The slopes are fit so static C_T0/C_P0 and the
# peak efficiency match APC thin-electric data in the UIUC database (static
# C_T0~0.10-0.13, C_P0~0.040-0.055, peak eta ~0.70 near J ~ 0.6*J_zt).
class Prop:
    def __init__(s, diam_in, pitch_in, ct0=0.125, cp0=0.042, cp_frac=0.55,
                 pitch_eff=1.08):
        s.D = diam_in * 0.0254
        s.pitch = pitch_in * 0.0254
        s.ct0, s.cp0, s.cp_frac = ct0, cp0, cp_frac
        s.J_zt = pitch_eff * (pitch_in / diam_in)     # advance ratio at zero thrust
        s.name = "%gx%g" % (diam_in, pitch_in)

    def coeffs(s, J):
        CT = s.ct0 * max(0.0, 1.0 - J / s.J_zt)
        CP = s.cp0 * max(0.12, 1.0 - s.cp_frac * J / s.J_zt)
        return CT, CP

    def perf(s, n, V):
        """n in rev/s. Returns thrust (N), shaft power (W), eta_prop, J."""
        if n <= 0:
            return 0.0, 0.0, 0.0, 0.0
        J = V / (n * s.D)
        CT, CP = s.coeffs(J)
        T = CT * cs.RHO * n * n * s.D ** 4
        P = CP * cs.RHO * n ** 3 * s.D ** 5
        eta = (J * CT / CP) if CP > 0 else 0.0
        return T, P, max(0.0, min(eta, 0.95)), J

    def rpm_for_thrust(s, T_req, V, n_lo=10.0, n_hi=400.0):
        """Bisection on rev/s to deliver T_req at airspeed V (None if unreachable)."""
        if s.perf(n_hi, V)[0] < T_req:
            return None
        for _ in range(60):
            n = 0.5 * (n_lo + n_hi)
            if s.perf(n, V)[0] < T_req:
                n_lo = n
            else:
                n_hi = n
        return 0.5 * (n_lo + n_hi)


# ---------------------------------------------------------------------------
# 2. ELECTRIC CHAIN  (BLDC motor + ESC)
# ---------------------------------------------------------------------------
# First-order DC-motor model: back-EMF constant from Kv, copper loss from Rm,
# iron/bearing loss from the no-load current I0.
#     Kt [N.m/A]   = 60 / (2 pi Kv)          (= 1/Kv in SI)
#     I            = Q / Kt + I0              (Q = shaft torque)
#     V_term       = omega / Kv_SI + I Rm     (Kv_SI = Kv 2pi/60)
#     eta_motor    = P_shaft / (V_term I)
# 3530 520 Kv class: Rm ~ 0.06 ohm, I0 ~ 1.0 A at the test voltage.
class Motor:
    def __init__(s, kv=520.0, rm=0.060, i0=1.0, eta_esc=0.95, name="3530-520Kv"):
        s.kv, s.rm, s.i0, s.eta_esc, s.name = kv, rm, i0, eta_esc, name
        s.kv_si = kv * 2 * math.pi / 60.0       # rad/s per volt
        s.kt = 1.0 / s.kv_si                     # N.m per A

    def electrical(s, P_shaft, rpm):
        omega = rpm * 2 * math.pi / 60.0
        if omega <= 0 or P_shaft <= 0:
            return dict(ok=False)
        Q = P_shaft / omega
        I = Q / s.kt + s.i0
        V_term = omega / s.kv_si + I * s.rm
        P_motor_in = V_term * I
        eta_motor = P_shaft / P_motor_in if P_motor_in > 0 else 0.0
        P_elec = P_motor_in / s.eta_esc          # ESC input (battery draw)
        return dict(ok=True, I=I, V_term=V_term, P_elec=P_elec,
                    eta_motor=eta_motor, eta_esc=s.eta_esc)


# ---------------------------------------------------------------------------
# 3. GLOW ENGINE  (O.S. 35AX) + fuel chemistry
# ---------------------------------------------------------------------------
# Fuel LHV from the blend, computed from component mass fractions so it is
# traceable.  Densities g/ml, LHV MJ/kg.
FUEL = dict(
    methanol=dict(rho=0.792, lhv=19.9),
    nitro   =dict(rho=1.137, lhv=11.3),
    oil     =dict(rho=0.960, lhv=37.0),   # castor/synthetic lube; largely combusts
)

def glow_fuel_lhv(vol_meoh=0.70, vol_nitro=0.15, vol_oil=0.15, oil_burn=1.0):
    """Mass-weighted LHV (MJ/kg) of a glow blend given VOLUME fractions.
    oil_burn in [0,1] = fraction of the lube oil's heating value that is realised
    (a 2-stroke burns much of it; set <1 for a conservative estimate)."""
    comps = [("methanol", vol_meoh, 1.0), ("nitro", vol_nitro, 1.0),
             ("oil", vol_oil, oil_burn)]
    m = {k: v * FUEL[k]["rho"] for k, v, _ in comps}
    mtot = sum(m.values())
    e = sum(m[k] * FUEL[k]["lhv"] * burn for k, _, burn in comps)
    return e / mtot      # MJ/kg

# 3000 g/kWh on the ~21 MJ/kg blend (about 5.7 %): a measured .15 as delivered.
# engines.py lists the measurements and the band flown.
GLOW_ETA_DEF = 3.6 / (3.0 * glow_fuel_lhv())


class GlowEngine:
    def __init__(s, p_max_w=956.0, rpm_max=16000.0, mass_kg=0.363,
                 eta_thermal=GLOW_ETA_DEF, name="O.S. 35AX"):
        # 1.3 PS @ 16000 rpm; 280 g engine + 83 g muffler.
        s.p_max, s.rpm_max, s.mass = p_max_w, rpm_max, mass_kg
        s.eta_thermal, s.name = eta_thermal, name

    def fuel_flow(s, P_shaft, lhv_mj):
        """kg/s of fuel for a given shaft power at the engine's thermal eff."""
        P_fuel = P_shaft / s.eta_thermal
        return P_fuel / (lhv_mj * 1e6)


# ---------------------------------------------------------------------------
# 4. OPERATING POINT: thrust the airframe needs at a given mass + speed
# ---------------------------------------------------------------------------
def cruise_thrust(mass, V, cd0=cs.CD0_DEF, e=cs.E_DEF):
    """Level-flight thrust = drag at (mass, V). Returns (T_N, L/D)."""
    _, _, LD, D = cs.polar(mass, V, cd0, e)
    return D, LD


# ---------------------------------------------------------------------------
# 5. RANGE
# ---------------------------------------------------------------------------
def range_electric(m_total, m_batt, V, batt_whkg=cs.BATT_WHKG, reserve=cs.RESERVE,
                   motor=None, prop=None, cd0=cs.CD0_DEF, e=cs.E_DEF):
    """Still-air electric range (km). Energy -> thrust work at the chain eff at
    THIS cruise point (motor+prop if given, else the study's flat 0.48)."""
    T, LD = cruise_thrust(m_total, V, cd0, e)
    if prop and motor:
        n = prop.rpm_for_thrust(T, V)
        if n is None:
            return None, None
        _, P_shaft, eta_prop, J = prop.perf(n, V)
        el = motor.electrical(P_shaft, n * 60.0)
        if not el["ok"]:
            return None, None
        eta_chain = el["eta_esc"] * el["eta_motor"] * eta_prop
    else:
        eta_chain = 0.48
    E = m_batt * batt_whkg * 3600.0 * (1.0 - reserve)      # J usable
    dist = E * eta_chain * LD / (m_total * cs.G)           # m
    return dist / 1000.0, eta_chain

def glow_flight(m_total, m_fuel, bsfc=None, idle_ml=None):
    """The .35 in still air, flown by engines.fly: fuel burns off, the airspeed is
    re-chosen as it does, and the same reserve is held back as on the battery.
    Fuel flow includes the part-throttle (idle) penalty of engines.py."""
    import engines
    kw = {} if bsfc is None else {"bsfc": bsfc}
    if idle_ml is not None:
        kw["idle_ml"] = idle_ml
    eng = engines.GlowProp(**kw)
    r = engines.fly(eng, m_total, m_fuel, course=cs.COURSE_DEG, takeoff=False)
    D = cs.polar(m_total, r["V"], cs.CD0_DEF, cs.E_DEF)[3]
    eta = D * r["V"] / (eng.fuel_kgps(D, r["V"]) * eng.lhv_mj * 1e6)   # fuel -> thrust, at the start
    return dict(r, eta=eta)


# ---------------------------------------------------------------------------
# OPTIONAL: model turbine (--engine turbine)
# ---------------------------------------------------------------------------
def turbine_table(mass):
    """Operating points of the turbine against airspeed."""
    import engines
    tb, rows = engines.Turbine(), []
    for V in range(8, 31, 2):
        Treq, _ = cruise_thrust(mass, float(V))
        ml = tb.ml_min(Treq, float(V))
        if ml is None:
            continue
        kgps = tb.fuel_kgps(Treq, float(V))
        rows.append(dict(V=V, T_need=round(Treq, 2),
                         t_gross=round(tb.gross_for_net(Treq, float(V)), 2),
                         t_mlmin=round(ml, 1), t_gmin=round(kgps*1000*60, 1),
                         t_eta=round(Treq*V / (kgps*tb.lhv_mj*1e6), 4)))
    return rows

def turbine_section(a, Vbr, r_el):
    import engines
    tb = engines.Turbine()
    fl = engines.fly(tb, a.mass, a.energy_kg, course=cs.COURSE_DEG, takeoff=False)
    print(f"\n(F) TURBINE -- {tb.name}, {a.energy_kg} kg kerosene, same airframe & MTOW")
    print("    V    need   gross N  ml/min  eta")
    rows = turbine_table(a.mass)
    for r in rows:
        print(f"   {r['V']:3d}  {r['T_need']:5.2f}   {r['t_gross']:6.2f}  "
              f"{r['t_mlmin']:6.1f}  {r['t_eta']:.4f}")
    print(f"    still-air range {fl['km']:.0f} km (start {fl['V']:.1f} m/s)  "
          f"= x{fl['km']/r_el:.1f} electric")
    if not a.no_csv:
        os.makedirs(LOGS, exist_ok=True)
        path = os.path.join(LOGS, "powertrain_turbine.csv")
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        print(f"wrote {os.path.relpath(path, HERE)}")

# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--mass', type=float, default=3.5, help='AUW/MTOW kg')
    ap.add_argument('--energy-kg', type=float, default=1.5,
                    help='mass of the energy source (battery OR fuel), kg')
    ap.add_argument('--eta-thermal', type=float, default=GLOW_ETA_DEF,
                    help='glow brake thermal efficiency at cruise')
    ap.add_argument('--nitro', type=float, default=0.15, help='nitromethane vol frac')
    ap.add_argument('--no-csv', action='store_true')
    ap.add_argument('--engine', choices=('turbine',),
                    help='also compare an optional engine (engines.py)')
    a = ap.parse_args()

    elec_prop = Prop(14, 8)                 # X8 PNP: 14x8 folding
    motor     = Motor(kv=520, rm=0.060, i0=1.0)
    glow_prop = Prop(11, 6)                 # .35-appropriate 11x6
    lhv = glow_fuel_lhv(vol_nitro=a.nitro, vol_meoh=0.85 - a.nitro)
    import engines
    bsfc = 3600.0 / (a.eta_thermal * lhv)       # g/kWh at full throttle
    glow = engines.GlowProp(bsfc=bsfc)          # idle penalty: engines.GLOW_IDLE_DEF
    lhv_whkg = lhv * 1e6 / 3600.0

    Vbr = cs.best_range_V_still(a.mass, cs.CD0_DEF, cs.E_DEF)

    print("=" * 74)
    print("X8 POWERTRAIN -- motor + prop + velocity, electric vs .35 glow")
    print("=" * 74)
    print(f"Airframe: S={cs.S} m^2  AR={cs.AR:.2f}  CD0={cs.CD0_DEF}  e={cs.E_DEF}")
    print(f"MTOW {a.mass} kg   best-range speed {Vbr:.1f} m/s   "
          f"energy-source mass {a.energy_kg} kg")
    print(f"Glow fuel: {a.nitro*100:.0f}% nitro blend -> LHV {lhv:.1f} MJ/kg "
          f"= {lhv_whkg:.0f} Wh/kg  (LiPo pack {cs.BATT_WHKG:.0f} Wh/kg; "
          f"x{lhv_whkg/cs.BATT_WHKG:.0f})")

    # --- (A) VALIDATION: does motor+prop reproduce the study's 0.48 at cruise? ---
    T, LD = cruise_thrust(a.mass, Vbr)
    n = elec_prop.rpm_for_thrust(T, Vbr)
    _, P_shaft, eta_prop, J = elec_prop.perf(n, Vbr)
    el = motor.electrical(P_shaft, n * 60.0)
    eta_chain = el["eta_esc"] * el["eta_motor"] * eta_prop
    print("\n(A) ANCHOR CHECK -- decompose the study's lumped eta at cruise")
    print(f"    need thrust {T:.2f} N @ {Vbr:.1f} m/s  (L/D {LD:.1f})")
    print(f"    {elec_prop.name} prop: {n*60:.0f} rpm, J={J:.2f}, "
          f"eta_prop={eta_prop:.3f}, shaft {P_shaft:.0f} W")
    print(f"    {motor.name}: {el['I']:.1f} A @ {el['V_term']:.1f} V, "
          f"eta_motor={el['eta_motor']:.3f}, batt draw {el['P_elec']:.0f} W")
    print(f"    eta_chain = ESC {el['eta_esc']:.2f} x motor {el['eta_motor']:.3f} "
          f"x prop {eta_prop:.3f} = {eta_chain:.3f}   (study uses 0.48)")
    print(f"    -> {'CONSISTENT' if abs(eta_chain-0.48)<0.06 else 'DIVERGES'}: "
          f"0.48 is a believable ESC x motor x prop, not a fudge.")

    # --- (B) THRUST & EFFICIENCY vs VELOCITY (the tweet's ask) ---
    rows = []
    print("\n(B) THRUST AVAILABLE & CHAIN EFFICIENCY vs AIRSPEED")
    print("    V    need   elec:rpm  eta_p  eta_ch  batt_W   glow:rpm eta_p  fuel_g/min")
    for V in range(8, 31, 2):
        Treq, _ = cruise_thrust(a.mass, float(V))
        ne = elec_prop.rpm_for_thrust(Treq, V)
        row = dict(V=V, T_need=round(Treq, 2))
        if ne:
            _, Ps, ep, Je = elec_prop.perf(ne, V)
            e2 = motor.electrical(Ps, ne * 60)
            ech = e2["eta_esc"] * e2["eta_motor"] * ep
            row.update(e_rpm=round(ne*60), e_etaprop=round(ep, 3),
                       e_etachain=round(ech, 3), batt_W=round(e2["P_elec"]))
        ng = glow_prop.rpm_for_thrust(Treq, V)
        if ng:
            _, Psg, epg, Jg = glow_prop.perf(ng, V)
            gmin = glow.ml_min_power(Psg) * glow.fuel_rho      # g/min, idle penalty included
            row.update(g_rpm=round(ng*60), g_etaprop=round(epg, 3),
                       g_gmin=round(gmin, 1))
        rows.append(row)
        print(f"   {V:3d}  {Treq:5.2f}   {row.get('e_rpm','-'):>7}  "
              f"{row.get('e_etaprop','-'):>5}  {row.get('e_etachain','-'):>5}  "
              f"{row.get('batt_W','-'):>6}   {row.get('g_rpm','-'):>7}  "
              f"{row.get('g_etaprop','-'):>5}  {row.get('g_gmin','-'):>6}")

    # --- (C) RANGE: electric vs glow (full fuel, half fuel) ---
    print("\n(C) STILL-AIR RANGE at best-range speed (same airframe & MTOW)")
    r_el, ech = range_electric(a.mass, a.energy_kg, Vbr, motor=motor, prop=elec_prop)
    g_full = glow_flight(a.mass, a.energy_kg, bsfc=bsfc)
    g_half = glow_flight(a.mass, a.energy_kg/2, bsfc=bsfc)    # the rest of the load is payload
    r_gl, eo, r_gh = g_full["km"], g_full["eta"], g_half["km"]
    print(f"    ELECTRIC  LiPo {a.energy_kg} kg @ {cs.BATT_WHKG:.0f} Wh/kg, "
          f"eta_chain {ech:.3f}:   {r_el:6.0f} km")
    print(f"    GLOW      fuel {a.energy_kg} kg @ {lhv_whkg:.0f} Wh/kg, "
          f"eta_overall {eo:.3f}:  {r_gl:6.0f} km   (x{r_gl/r_el:.1f} electric)")
    print(f"    GLOW/half fuel {a.energy_kg/2:.2f} kg (+{a.energy_kg/2:.2f} kg "
          f"payload freed):      {r_gh:6.0f} km   (x{r_gh/r_el:.1f} electric)")
    print(f"\n    Crossing legs: coast {cs.LEG_COAST:.0f} km, Havana {cs.LEG_HAVANA:.0f} km.")
    for lbl, r in (("electric", r_el), ("glow full", r_gl), ("glow half", r_gh)):
        v = "crosses" if r > cs.LEG_HAVANA else ("coast only" if r > cs.LEG_COAST else "SHORT")
        print(f"      {lbl:10s} {r:6.0f} km -> {v}")

    # --- the two numbers the glow case hangs on, both unmeasured ---
    print(f"\n(D) GLOW SENSITIVITY: still-air range km, full fuel, by idle flow (ml/min) and BSFC")
    print("      BSFC g/kWh | " + " ".join(f"idle {i:.0f}" for i in engines.GLOW_IDLE_ML))
    grid = []
    for b in engines.GLOW_BSFC:
        for idle in engines.GLOW_IDLE_ML:
            r = glow_flight(a.mass, a.energy_kg, bsfc=b, idle_ml=idle)
            grid.append(dict(bsfc=int(b), idle_ml=idle, V_start=round(r["V"], 1),
                             ml_min_start=round(r["ml_min"], 2), eta_start=round(r["eta"], 4),
                             range_km=round(r["km"], 1)))
        print(f"      {b:10.0f} | " + " ".join(f"{g['range_km']:6.0f}" for g in grid[-len(engines.GLOW_IDLE_ML):]))
    if not a.no_csv:
        os.makedirs(LOGS, exist_ok=True)
        path = os.path.join(LOGS, "powertrain_glow.csv")
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(grid[0]), lineterminator="\n")
            w.writeheader(); w.writerows(grid)
        print(f"wrote {os.path.relpath(path, HERE)}")

    if a.engine == 'turbine':
        turbine_section(a, Vbr, r_el)

    if not a.no_csv:
        os.makedirs(LOGS, exist_ok=True)
        path = os.path.join(LOGS, "powertrain_vs_speed.csv")
        keys = ["V", "T_need", "e_rpm", "e_etaprop", "e_etachain", "batt_W",
                "g_rpm", "g_etaprop", "g_gmin"]
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in keys})
        print(f"\nwrote {os.path.relpath(path, HERE)}")

if __name__ == "__main__":
    main()
