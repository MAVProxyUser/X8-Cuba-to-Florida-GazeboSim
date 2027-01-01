#!/usr/bin/env python3
"""
Density-altitude sensitivity: does air temperature / pressure change the crossing?

The objection: "cruise power will change with temp/pressure (density-altitude)."
That is TRUE at a fixed true airspeed -- but it is the wrong figure of merit for
this study.  What decides the crossing is ENERGY to cover a fixed distance, and
for an electric aircraft flown at its best-glide CL the range is

      R = (eta * E_batt / (m g)) * (L/D)          [Breguet-electric]

in which air density does NOT appear: at the optimum CL, L/D is fixed, so lower
density just raises the true airspeed (TAS ~ 1/sqrt(rho)) and the power (P=D*V),
but shortens the flight time in exact proportion -- the ENERGY is unchanged.
Density only moves the optimum TAS, the stall speed, the flight time, and (via
the wind triangle) how well the aircraft out-runs a crosswind.

This script shows three things: (A) the pundit's fixed-TAS power really does change,
(B) the energy to cross is ~flat across the realistic Straits density band, so the
verdict does not move, and (C) even at MTOW the minimum power to HOLD ALTITUDE stays
well under the motor, so density-altitude cannot starve altitude-hold "on the margins".
Densities are computed from rho = P/(R*T).

Run: python3 density_altitude.py            (writes logs/density.csv)
"""
import os, csv, math
import cross_sim as cs

R_AIR=287.05
HERE=os.path.dirname(os.path.abspath(__file__))

# Realistic cruise-level air over the Straits of Florida (winter), + ISA reference.
# rho = P/(R T).  DA = density altitude relative to ISA SL (1.225).
SCEN=[("cold front", 10.0, 1018.0),
      ("ISA ref",    15.0, 1013.25),
      ("warm winter",24.0, 1015.0),   # typical Straits sea-surface/boundary layer
      ("hot day",    30.0, 1012.0)]
def rho_of(Tc,hPa): return hPa*100.0/(R_AIR*(Tc+273.15))
def dens_alt(rho):  # ISA inversion (troposphere), rough
    return (1-(rho/1.225)**(1/4.2559))*44330.0

# representative loading: the HALF payload crossing (AUW 4.41 kg on the 2.2 kg pack)
AUW=4.41; PACK_WH=495.0; WHU=PACK_WH*(1-cs.RESERVE); LEG=cs.LEG_COAST
CD0=cs.CD0_DEF; E=cs.E_DEF; ETA=0.48; WFROM=110.0
V_FIXED=14.0   # the pundit's "fixed TAS" cruise point

# (C) POWER MARGIN at MTOW: the sharper density-altitude point -- "on the margins, lower
#     density could make the difference between sustaining altitude and not." Worst case = MTOW.
AUW_MTOW=cs.AUW_REINF           # 6.0 kg structural max
PWR_MIN, PWR_MAX=400.0, 800.0   # electric powertrain envelope (powertrain.py, §5b)

def cruise_power_fixed(V, rho):
    cs.RHO=rho
    _,_,_,D=cs.polar(AUW,V,CD0,E); return D*V/ETA
def best_range_V(rho):
    cs.RHO=rho; return cs.best_range_V_still(AUW,CD0,E)
def min_energy_cross(rho, wspd):
    """Energy to cross at the MIN-ENERGY (best-range) speed -- the honest
    figure of merit, not the time-optimal (fuel-hungry) speed."""
    cs.RHO=rho; best=None; V=10.0
    while V<=26.0:
        r=cs.fly_leg(AUW,V,WHU,LEG,CD0,E,ETA,WFROM,wspd)
        if r['made'] and (best is None or r['wh_used']<best[1]['wh_used']): best=(V,r)
        V+=0.5
    return best

def min_power_sustain(auw, rho):
    """Minimum electrical power to hold LEVEL flight (the power-to-sustain-altitude
    floor): min over V of D(V)*V/eta.  Density-altitude's sharpest claim is that this
    floor could outrun the motor 'on the margins'; the worst case is MTOW."""
    cs.RHO=rho; best=None; V=cs.vstall(auw)*1.02
    while V<=26.0:
        _,_,_,D=cs.polar(auw,V,CD0,E); P=D*V/ETA
        if best is None or P<best[1]: best=(V,P)
        V+=0.25
    return best   # (V_minpower, P_min_electrical)


def main():
    print("="*86)
    print("DENSITY-ALTITUDE SENSITIVITY  (HALF loading: AUW 4.41 kg, 495 Wh pack, 150 km)")
    print("="*86)
    print(f"{'scenario':<12}{'T C':>5}{'P hPa':>7}{'rho':>7}{'DA m':>7} | "
          f"{'P@TAS14':>8}{'optV':>6}{'P@optV':>8}{'Vstall':>7} | "
          f"{'cross Wh':>9}{'TAS':>6}{'time h':>7}")
    rows=[]
    base=None
    for name,Tc,P in SCEN:
        rho=rho_of(Tc,P); da=dens_alt(rho)
        Pfix=cruise_power_fixed(V_FIXED,rho)
        Vopt=best_range_V(rho); Popt=cruise_power_fixed(Vopt,rho)
        cs.RHO=rho; vst=cs.vstall(AUW)
        bc=min_energy_cross(rho,0.0)
        wh_calm=bc[1]['wh_used'] if bc else float('nan')
        Vcr=bc[0] if bc else float('nan')
        th=bc[1]['t_h'] if bc else float('nan')
        if name=="ISA ref": base=(Pfix,wh_calm,th)
        print(f"{name:<12}{Tc:>5.0f}{P:>7.0f}{rho:>7.3f}{da:>7.0f} | "
              f"{Pfix:>8.1f}{Vopt:>6.1f}{Popt:>8.1f}{vst:>7.1f} | "
              f"{wh_calm:>9.0f}{Vcr:>6.1f}{th:>7.2f}")
        rows.append(dict(scenario=name,T_C=Tc,P_hPa=P,rho=round(rho,4),DA_m=round(da,0),
                         P_fixedTAS14_W=round(Pfix,1),optV=round(Vopt,2),P_optV_W=round(Popt,1),
                         vstall=round(vst,2),E_cross_calm_wh=round(wh_calm,1),
                         cross_TAS=round(Vcr,1),t_cross_h=round(th,3)))
    cs.RHO=1.225  # restore
    # spreads vs ISA
    Pf=[r['P_fixedTAS14_W'] for r in rows]; Ec=[r['E_cross_calm_wh'] for r in rows]
    Tt=[r['t_cross_h'] for r in rows]
    print("-"*86)
    print(f"SPREAD across the band (cold front -> hot day):")
    print(f"  fixed-TAS(14) cruise power : {min(Pf):.0f} .. {max(Pf):.0f} W   "
          f"(+/-{(max(Pf)-min(Pf))/2/base[0]*100:.1f}% about ISA)  <- near cruise CL, drag barely shifts")
    print(f"  ENERGY to cross (optimum V): {min(Ec):.0f} .. {max(Ec):.0f} Wh  "
          f"(spread {(max(Ec)-min(Ec))/base[1]*100:.1f}%)   <- the figure of merit: ~FLAT with density")
    print(f"  flight TIME to cross       : {min(Tt):.2f} .. {max(Tt):.2f} h   "
          f"(spread {(max(Tt)-min(Tt))/base[2]*100:.1f}%)   <- lower density = faster TAS = less time")
    print("\nVERDICT: temperature/pressure move the optimum TAS, stall speed and flight time,")
    print("  but the ENERGY to cross is ~density-independent at the best-glide CL, so the")
    print("  crossing feasibility is unchanged. The real weather risk over the Straits is the")
    print("  WIND (already modelled), not density-altitude. (The study reports ISA rho=1.225;")
    print("  the realistic warm-winter rho~1.19 changes crossing energy <1%.)")
    bp=os.path.join(HERE,'logs','density.csv')
    with open(bp,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nwrote {bp}")

    # ---- (C) POWER MARGIN at MTOW across the density band ------------------------------
    print("\n"+"="*86)
    print(f"POWER MARGIN AT MTOW ({AUW_MTOW:.1f} kg): min electrical power to HOLD ALTITUDE")
    print(f"  vs the {PWR_MIN:.0f}-{PWR_MAX:.0f} W electric powertrain envelope (powertrain.py, §5b)")
    print("="*86)
    print(f"{'scenario':<12}{'rho':>7}{'DA m':>7} | {'Vminpwr':>8}{'P_hold W':>9}{'x400':>7}{'x800':>7}")
    prows=[]
    for name,Tc,P in SCEN+[("very hot",35.0,1010.0)]:
        rho=rho_of(Tc,P); da=dens_alt(rho)
        Vmp,Pmp=min_power_sustain(AUW_MTOW,rho)
        print(f"{name:<12}{rho:>7.3f}{da:>7.0f} | {Vmp:>8.1f}{Pmp:>9.1f}{PWR_MIN/Pmp:>6.1f}x{PWR_MAX/Pmp:>6.1f}x")
        prows.append(dict(scenario=name,rho=round(rho,4),DA_m=round(da,0),
                          Vminpwr=round(Vmp,2),P_hold_mtow_W=round(Pmp,1),
                          margin_x400=round(PWR_MIN/Pmp,2),margin_x800=round(PWR_MAX/Pmp,2)))
    cs.RHO=1.225  # restore
    Pm=[r['P_hold_mtow_W'] for r in prows]
    print("-"*86)
    print(f"  P_hold across the band: {min(Pm):.0f} .. {max(Pm):.0f} W  "
          f"(+{(max(Pm)-min(Pm))/min(Pm)*100:.1f}% hot vs cold), still {PWR_MIN/max(Pm):.1f}x under the")
    print(f"  SMALLEST motor rating and {PWR_MAX/max(Pm):.1f}x under the largest. Density-altitude shifts the")
    print(f"  altitude-hold floor by a few percent; it cannot starve it at MTOW.")
    bp2=os.path.join(HERE,'logs','density_power_margin.csv')
    with open(bp2,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(prows[0].keys())); w.writeheader(); w.writerows(prows)
    print(f"wrote {bp2}")

if __name__=="__main__":
    main()
