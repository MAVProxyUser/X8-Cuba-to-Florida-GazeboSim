#!/usr/bin/env python3
"""
OPTIONAL fuel engines for the X8 study.  The electric powertrain is the study's
default everywhere; nothing here is used unless a script is run with
`--engine turbine` or `--engine glow`.

  turbine : JetCat P20-SX model jet -- what has actually flown on an X8
  glow    : O.S. 35AX .35 glow two-stroke swinging an 11x6 PROPELLER -- Gary
            Mortimer's suggestion (issue #2)

Both answer the same questions (fuel flow to deliver a thrust at an airspeed, most
thrust available, mass budget), so the flight integrator below, the reach tables
and the Gazebo autopilot do not care which one is fitted.

Mass budgets: lines marked "estimate" are NOT sourced; weigh a real build.
"""
import math
import cross_sim as cs
import powertrain as pt

CHOICES = ("turbine", "glow")
X8_VMAX = 85.0 / 3.6      # m/s; X-8 manual: keep speed within 85 km/h
WFROM = 110.0             # deg, the study's ESE trade wind

COMMON_DRY = [
    ("airframe (EPO, reinforced) -- study budget",       1.00),
    ("2x elevon servos -- study budget",                 0.06),
    ("FC + GPS + RX/telemetry + wiring -- study budget", 0.12),
    ("avionics battery (no generator) -- estimate",      0.15),
]


class Engine:
    """Shared behaviour. Subclasses give max_thrust(V) and ml_min(thrust, V)."""

    @property
    def dry_kg(s):
        return sum(m for _, m in s.dry_items)

    @property
    def takeoff_kg(s):
        return s.takeoff_ml * s.fuel_rho / 1000.0

    def fuel_kgps(s, T, V):
        ml = s.ml_min(T, V)
        return None if ml is None else ml * s.fuel_rho / 1000.0 / 60.0

    def best_range_speed(s, mass, cd0=cs.CD0_DEF, e=cs.E_DEF, vmax=X8_VMAX,
                         wind_from=WFROM, wind_spd=0.0, course=cs.COURSE_DEG):
        """Airspeed with the most ground distance per kg of fuel.
        Returns (V, ground speed, fuel kg/s, thrust) or None."""
        best, V = None, max(10.0, 1.2 * cs.vstall(mass))
        while V <= vmax + 1e-9:
            Vg, _ = cs.wind_triangle(course, V, wind_from, wind_spd)
            D = cs.polar(mass, V, cd0, e)[3]
            mdot = s.fuel_kgps(D, V)
            if Vg is not None and mdot is not None:
                if best is None or Vg / mdot > best[0]:
                    best = (Vg / mdot, V, Vg, mdot, D)
            V += 0.1
        return best[1:] if best else None


# ---------------------------------------------------------------------------
# MODEL TURBINE  (JetCat P20-SX)
# ---------------------------------------------------------------------------
# Maker's spec sheet (discontinued model, part 71110-0000), TURB_URL below:
#   24 N @ 245 000 rpm, 0.3 N @ idle, 90 ml/min full, 12 ml/min idle, air mass
#   flow 0.05 kg/s, exhaust 1674 km/h, 350 g, SFC 0.188 kg/(N h).
#
# PART LOAD.  The sheet gives only the two end points.  Between them fuel flow is
# taken as LINEAR in thrust, which is what a bench test of a larger JetCat
# (P200-RX) shows from idle to 82 % thrust (Tikhonov et al. 2020, IOP Conf. Ser.
# Mater. Sci. Eng. 986 012052, Figs 10-11: fuel/max ~= 0.21 + 0.79 T/max, read
# off the plots).  A Princeton bench test of a real P20-SX (Jones 2014, abstract
# only: the PDF is restricted) reports TSFC 1.9 /h at full throttle and 5.8 lbf,
# i.e. ~14 % thirstier than the sheet -- so the sheet is the generous case.
#
# RAM DRAG.  Bench thrust is measured at zero airspeed.  In flight the engine
# swallows air arriving at V and must re-accelerate it: net = gross - mdot_air*V,
# with mdot_air ~ sqrt(gross thrust) (momentum theory, rpm-proportional flow).
TURB_URL = ("https://www.jetcat.de/en/productdetails/produkte/jetcat/produkte/"
            "Eingestellte%20Produkte%20Zubehoer/p20_sx")
TURB_T_MAX,  TURB_T_IDLE  = 24.0, 0.3     # N, static
TURB_ML_MAX, TURB_ML_IDLE = 90.0, 12.0    # ml/min
TURB_MDOT_AIR = 0.05                      # kg/s at max rpm
TURB_MASS     = 0.350                     # kg, engine only


class Turbine(Engine):
    key, name = "turbine", "JetCat P20-SX"
    fuel_rho = 0.81          # kg/L, kerosene + 5 % turbine oil
    lhv_mj = 43.0
    dry_items = COMMON_DRY + [
        ("JetCat P20-SX engine -- maker's sheet",              TURB_MASS),
        ("ECU, fuel pump, valves, tubing -- estimate",         0.20),
        ("ECU battery 2S 3.1 Ah -- maker's rec. at 150 Wh/kg", 0.15),
        ("twin thrust pipe -- estimate",                       0.15),
        ("fuel tank + heat shield -- estimate",                0.15),
    ]

    def __init__(s, install=1.0, burn=1.0):
        # install: fraction of bench thrust surviving inlet + split exhaust pipe
        #          (1.0 = no loss, the generous default)
        # burn:    multiplier on the sheet's fuel flow (Princeton bench: ~1.14)
        s.install, s.burn = install, burn

    @property
    def takeoff_ml(s):
        return 90.0 * s.burn     # one minute at full throttle (assumption)

    def air_flow(s, T_gross):
        return TURB_MDOT_AIR * math.sqrt(max(T_gross, 0.0) / TURB_T_MAX)

    def net(s, T_gross, V):
        return s.install * T_gross - s.air_flow(T_gross) * V

    def gross_for_net(s, T_net, V):
        """Bench-equivalent thrust needed to deliver T_net at airspeed V."""
        b = TURB_MDOT_AIR * V / math.sqrt(TURB_T_MAX)
        x = (b + math.sqrt(b * b + 4.0 * s.install * max(T_net, 0.0))) / (2.0 * s.install)
        return max(TURB_T_IDLE, x * x)

    def max_thrust(s, V):
        return s.net(TURB_T_MAX, V)

    def ml_min_gross(s, T_gross):
        f = (T_gross - TURB_T_IDLE) / (TURB_T_MAX - TURB_T_IDLE)
        f = min(max(f, 0.0), 1.0)
        return s.burn * (TURB_ML_IDLE + (TURB_ML_MAX - TURB_ML_IDLE) * f)

    def ml_min(s, T, V):
        Tg = s.gross_for_net(T, V)
        return None if Tg > TURB_T_MAX + 1e-9 else s.ml_min_gross(Tg)


# ---------------------------------------------------------------------------
# .35 GLOW + PROPELLER  (O.S. 35AX, 11x6)
# ---------------------------------------------------------------------------
# Thrust comes from the same propeller model as the electric chain (powertrain.Prop),
# limited by the engine's rated power and rpm.
#
# FUEL FLOW = BSFC x SHAFT POWER, integrated over the flight: it follows the
# throttle and falls as the tank empties and the aircraft gets lighter.
#
# BSFC of THIS engine is NOT measured.  What has been measured, on dynamometers:
#   * nine small engines, 0.16-7.5 cm3 (the .35 is 5.8 cm3): overall efficiency
#     3-12 %.  Menon & Cadou 2013, J. Propulsion and Power 29(4) 774-787,
#     doi 10.2514/1.B34638 (figures from the abstract; full text not read).
#   * a .15 glow (AP Yellowjacket, 2.46 cm3), full throttle: about 6 % at peak
#     power as delivered; BSFC 2 kg/kWh (8.3 %) with the mixture leaned.  Menon,
#     MS thesis, University of Maryland, 2006.
# These are FULL-THROTTLE figures; part throttle is charged separately (below).
GLOW_BSFC = [1400.0, 2000.0, 3000.0, 6000.0]     # g per kWh of shaft work
GLOW_BSFC_WHAT = {1400.0: "best of nine engines up to 7.5 cm3, about 12 %",
                  2000.0: ".15 with mixture leaned, 8.3 %",
                  3000.0: ".15 as delivered, about 6 %",
                  6000.0: "low end of the nine engines' range, about 3 %"}
GLOW_BSFC_DEF = 3000.0
GLOW_NITRO = 0.15
# PART THROTTLE.  Best-range cruise needs about 7 % of the .35's rated power, and a
# throttled engine still burns fuel just to keep turning.  Fuel flow is a Willans
# line: a fixed idle flow plus a straight line up to the same full-power flow
# (BSFC x rated power).  THE IDLE FLOW OF THIS ENGINE IS NOT MEASURED, so 0, 2, 4
# and 6 ml/min are what-if values, and wherever one number is given it is the
# WORST of them.  (For scale: a .40 ran 6 oz in 20 min at mixed throttle, about
# 9 ml/min AVERAGE -- Wagner, Model Aviation, Dec 2004.)  Running the engine at
# cruise rpm off a weighed tank would settle it.
GLOW_IDLE_ML = [0.0, 2.0, 4.0, 6.0]             # ml/min; 0 = no penalty
GLOW_IDLE_DEF = 6.0


class GlowProp(Engine):
    key = "glow"
    takeoff_ml = 30.0        # about a minute at full throttle (assumption)
    fuel_rho = sum(v * pt.FUEL[k]["rho"] for k, v in
                   (("methanol", 0.85 - GLOW_NITRO), ("nitro", GLOW_NITRO), ("oil", 0.15)))
    lhv_mj = pt.glow_fuel_lhv(vol_meoh=0.85 - GLOW_NITRO, vol_nitro=GLOW_NITRO)

    def __init__(s, bsfc=GLOW_BSFC_DEF, idle_ml=GLOW_IDLE_DEF):
        s.bsfc, s.idle_ml = bsfc, idle_ml
        s.engine = pt.GlowEngine()            # rating, rpm limit and mass
        s.prop = pt.Prop(11, 6)
        s.name = f"{s.engine.name} + {s.prop.name} prop"
        s.dry_items = COMMON_DRY + [
            ("O.S. 35AX engine + muffler -- maker",     s.engine.mass),
            ("engine mount + pusher prop -- estimate",  0.05),
            ("fuel tank + lines -- estimate",           0.10),
            ("throttle servo, glow driver -- estimate", 0.05),
        ]
    def shaft_power(s, T, V):
        """Shaft watts to make thrust T at airspeed V; None if beyond the engine.
        C_T is linear in J, so the rev/s for a thrust solves a quadratic."""
        D, J0 = s.prop.D, s.prop.J_zt
        b = V / (D * J0)
        c = max(T, 0.0) / (s.prop.ct0 * cs.RHO * D ** 4)
        n = max(10.0, 0.5 * (b + math.sqrt(b * b + 4.0 * c)))
        if n * 60.0 > s.engine.rpm_max:
            return None
        P = s.prop.perf(n, V)[1]
        return None if P > s.engine.p_max else P

    def max_thrust(s, V):
        lo, hi = 0.0, s.engine.rpm_max / 60.0
        for _ in range(40):
            n = 0.5 * (lo + hi)
            if s.prop.perf(n, V)[1] > s.engine.p_max:
                hi = n
            else:
                lo = n
        return s.prop.perf(lo, V)[0]

    def ml_min_power(s, P):
        """Fuel flow at P watts of shaft power."""
        flow = s.bsfc * P / 1000.0 / s.fuel_rho / 60.0
        full = s.bsfc * s.engine.p_max / 1000.0 / s.fuel_rho / 60.0
        return s.idle_ml + (1.0 - s.idle_ml / full) * flow

    def ml_min(s, T, V):
        P = s.shaft_power(T, V)
        return None if P is None else s.ml_min_power(P)

    def cruise_ml_min(s, mass=3.5):
        """Fuel flow at the still-air best-range cruise of a given weight."""
        V = cs.best_range_V_still(mass, cs.CD0_DEF, cs.E_DEF)
        return s.ml_min(cs.polar(mass, V, cs.CD0_DEF, cs.E_DEF)[3], V)


def glow_variants():
    """(label, engine) pairs the study tables fly: the idle-flow band at the
    default BSFC, then the other BSFC values at the default (worst) idle flow."""
    pairs = [(GLOW_BSFC_DEF, i) for i in GLOW_IDLE_ML]
    pairs += [(b, GLOW_IDLE_DEF) for b in GLOW_BSFC if b != GLOW_BSFC_DEF]
    return [(f"BSFC {b:.0f}, idle {i:.0f}", GlowProp(bsfc=b, idle_ml=i)) for b, i in pairs]


def make(key, **kw):
    """make('turbine') / make('glow', bsfc=3000.0, idle_ml=6.0)."""
    return {"turbine": Turbine, "glow": GlowProp}[key](**kw)


# ---------------------------------------------------------------------------
# FLIGHT INTEGRATOR
# ---------------------------------------------------------------------------
def fly(engine, auw, fuel_kg, wind=0.0, course=cs.COURSE_DEG, cd0=cs.CD0_DEF,
        vmax=X8_VMAX, wind_from=WFROM, takeoff=True, leg_km=None):
    """Fly until the tank is dry, re-choosing airspeed as fuel burns off (in steps
    of about 0.5 % of the fuel load).
    Returns km and hours at the 20 % reserve point, km at flame-out, the starting
    airspeed and fuel burn and, given leg_km, the fuel used and hours on arrival
    there (None if the tank runs dry first)."""
    burned = engine.takeoff_kg if takeoff else 0.0
    reserve_at = fuel_kg * (1.0 - cs.RESERVE)
    dist = t = 0.0
    at_res = at_leg = None
    V0 = ml0 = None
    while burned < fuel_kg:
        best = engine.best_range_speed(auw - burned, cd0, cs.E_DEF, vmax,
                                       wind_from, wind, course)
        if best is None:
            break                      # cannot make headway / hold level
        V, Vg, mdot, T = best
        if V0 is None:
            V0, ml0 = V, engine.ml_min(T, V)
        step = min(max(10.0, 0.005 * fuel_kg / mdot), (fuel_kg - burned) / mdot)
        if at_res is None and burned + mdot * step >= reserve_at:
            frac = max(0.0, (reserve_at - burned) / mdot)
            at_res = (dist + Vg * frac, t + frac)
        if leg_km is not None and at_leg is None and dist + Vg * step >= leg_km * 1000.0:
            frac = (leg_km * 1000.0 - dist) / Vg
            at_leg = (burned + mdot * frac, t + frac)
        dist += Vg * step
        t += step
        burned += mdot * step
    at_res = at_res or (0.0, 0.0)
    return dict(km=at_res[0] / 1000.0, h=at_res[1] / 3600.0, km_dry=dist / 1000.0,
                V=V0 or 0.0, ml_min=ml0 or 0.0,
                leg_used_kg=None if at_leg is None else at_leg[0],
                leg_h=None if at_leg is None else at_leg[1] / 3600.0)
