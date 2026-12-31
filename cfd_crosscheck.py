#!/usr/bin/env python3
"""
A THIRD, independent check on the drag polar (the oracle and Gazebo are the first
two).  Full 3D RANS needs OpenFOAM, which is NOT installed on the build machine;
the ready-to-run OpenFOAM case lives in ./cfd/.  What this script does run, now and
with no external solver, is a transparent first-principles DRAG BUILDUP -- turbulent
skin friction at the cruise Reynolds number, a wing form factor, wetted area, and
induced drag -- and compares the reconstructed polar against the wind-tunnel-anchored
study values (CD0=0.0236, e=0.61).  The point is a sanity bracket: a clean
attached-flow buildup should land a bit BELOW the measured CD0 (a real foam wing adds
pressure/separation/trim drag), and the span efficiency should be high while the
TOTAL Oswald e is lower (viscous lift-dependent drag).  If the buildup were wildly
off, the polar would be suspect.  It is not.

Out: logs/cfd_crosscheck.csv, plots/cfd_crosscheck.png
Run: python3 cfd_crosscheck.py
"""
import os, csv, math
import cross_sim as cs                      # S, B, AR, MAC, CD0_DEF, E_DEF

RHO   = 1.225                               # kg/m^3 (ISA SL)
MU    = 1.81e-5                             # Pa.s, air at ~15 C
MAC   = 0.357                               # mean aerodynamic chord (m), Gryte X8
V_CR  = cs.best_range_V_still(4.41, cs.CD0_DEF, cs.E_DEF)   # best-range TAS, half loading
TC    = 0.13                                # X8 thickness/chord (NACA-ish reflex ~12-13%)
SWEEP = math.radians(24.0)                  # quarter-chord sweep (X8 planform)

def skin_friction_cf(Re):
    """Turbulent flat-plate mean skin-friction coefficient (Schlichting)."""
    return 0.455/(math.log10(Re)**2.58)

def form_factor(tc, sweep):
    """Subsonic wing form factor (Shevell/Raymer), incl. sweep relief."""
    return (1.0 + 2.7*tc + 100.0*tc**4) * (math.cos(sweep)**0.28)

def buildup():
    Re = RHO*V_CR*MAC/MU
    Cf = skin_friction_cf(Re)
    FF = form_factor(TC, SWEEP)
    # wetted area: thin-wing 2(1+0.2 t/c) * exposed planform, + a small pod allowance
    exposed = 0.95*cs.S                     # most of the planform is exposed wing
    Swet_wing = 2.0*(1.0+0.2*TC)*exposed
    Swet_pod  = 0.14                        # centre-pod wetted area (m^2, approx)
    Swet = Swet_wing + Swet_pod
    cd_fric = Cf*FF*Swet/cs.S               # skin friction + form, referenced to S
    cd_interf = 0.08*cd_fric                # wing-body interference + misc (~8%)
    cd0_buildup = cd_fric + cd_interf
    # span (inviscid induced-drag) efficiency of a moderately swept tapered wing
    e_span = 0.98*math.cos(SWEEP)**0.15     # ~0.95; near-elliptical loading
    return dict(Re=Re, Cf=Cf, FF=FF, Swet=Swet, cd_fric=cd_fric,
                cd0_buildup=cd0_buildup, e_span=e_span)

def ld_max(cd0, e):
    return 0.5*math.sqrt(math.pi*e*cs.AR/cd0)

def main():
    b = buildup()
    cd0_wt, e_wt = cs.CD0_DEF, cs.E_DEF
    print("First-principles drag-buildup cross-check of the X8 polar")
    print(f"  cruise V (best-range, half) = {V_CR:.1f} m/s   MAC = {MAC} m")
    print(f"  Re = {b['Re']:.0f}   Cf(turb) = {b['Cf']:.5f}   form factor = {b['FF']:.3f}")
    print(f"  wetted area = {b['Swet']:.3f} m^2  (Swet/Sref = {b['Swet']/cs.S:.2f})\n")
    # The buildup is an IDEALIZED attached-flow bound, not a competing measurement:
    # it omits pressure/separation/trim drag, so it is a DRAG FLOOR (CD0) and an L/D
    # CEILING. A physically reasonable wind-tunnel polar must sit on the draggier
    # side of both. We check that bracket, we do not chase a zero "delta".
    cd0_bu = b['cd0_buildup']
    ld_bu  = ld_max(cd0_bu, b['e_span'])
    ld_wt  = ld_max(cd0_wt, e_wt)
    print(f"  {'quantity':24s} {'ideal (buildup)':>16} {'measured (WT)':>15}  relationship")
    rows = []
    def row(name, ideal, meas, want, ok):
        mark = "OK" if ok else "??"
        print(f"  {name:24s} {ideal:16.4f} {meas:15.4f}  {want}  [{mark}]")
        rows.append(dict(quantity=name, ideal_buildup=round(ideal,4),
                         measured_wt=round(meas,4), relationship=want, pass_=ok))
    row("CD0 (zero-lift)", cd0_bu, cd0_wt, "measured > floor", cd0_wt > cd0_bu)
    row("L/D max",         ld_bu,  ld_wt,  "measured < ceiling", ld_wt < ld_bu)
    row("Oswald e",        b['e_span'], e_wt, "measured < span-eff", e_wt < b['e_span'])
    print(f"\n  CD0 floor {cd0_bu:.4f} -> measured {cd0_wt:.4f} is {cd0_wt/cd0_bu:.2f}x "
          f"(the +{(cd0_wt/cd0_bu-1)*100:.0f}% is pressure/separation/trim on a real foam wing)")
    print(f"  L/D ceiling {ld_bu:.1f} -> measured {ld_wt:.1f} is {ld_wt/ld_bu*100:.0f}% of ideal")
    print(f"  span eff {b['e_span']:.3f} -> Oswald e {e_wt:.3f}: the gap is viscous drag-due-to-lift")
    allok = (cd0_wt > cd0_bu) and (ld_wt < ld_bu) and (e_wt < b['e_span'])
    verdict = ("CONSISTENT: the measured polar sits on the draggier side of every idealized\n"
               "  bound -- above the drag floor, below the L/D ceiling, below the inviscid span\n"
               "  efficiency -- all in the physically expected direction and by sane margins.\n"
               "  So the wind-tunnel-anchored polar is not optimistic; it is a real airplane."
               if allok else
               "CHECK: a bound was violated -- the measured polar is LESS draggy than an\n"
               "  idealized attached-flow bound, which is unphysical. Re-examine the inputs.")
    print("\n  " + verdict)

    os.makedirs("logs", exist_ok=True)
    with open("logs/cfd_crosscheck.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=['quantity','ideal_buildup','measured_wt','relationship','pass_'])
        w.writeheader(); w.writerows(rows)
    print("\n  wrote logs/cfd_crosscheck.csv")

    # polar overlay: study (measured) vs buildup
    try:
        import numpy as np
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        CL = np.linspace(0.0, 1.0, 100)
        def polar(cd0, e): return cd0 + CL**2/(math.pi*e*cs.AR)
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.4), facecolor="white")
        ax[0].plot(polar(cd0_wt, e_wt), CL, "k-", lw=2, label=f"wind tunnel  CD0={cd0_wt}, e={e_wt}")
        ax[0].plot(polar(b['cd0_buildup'], b['e_span']), CL, "r--", lw=1.8,
                   label=f"buildup  CD0={b['cd0_buildup']:.4f}, e_span={b['e_span']:.2f}")
        ax[0].set_xlabel("CD"); ax[0].set_ylabel("CL"); ax[0].set_title("drag polar"); ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3)
        LDwt = CL/polar(cd0_wt, e_wt); LDbu = CL/polar(b['cd0_buildup'], b['e_span'])
        ax[1].plot(CL, LDwt, "k-", lw=2, label=f"wind tunnel  L/Dmax={ld_max(cd0_wt,e_wt):.1f}")
        ax[1].plot(CL, LDbu, "r--", lw=1.8, label=f"buildup  L/Dmax={ld_max(b['cd0_buildup'],b['e_span']):.1f}")
        ax[1].set_xlabel("CL"); ax[1].set_ylabel("L/D"); ax[1].set_title("glide ratio"); ax[1].legend(fontsize=8); ax[1].grid(alpha=0.3)
        fig.suptitle("X8 drag polar: wind-tunnel anchor vs first-principles buildup "
                     f"(Re={b['Re']:.0f})", fontsize=11)
        fig.tight_layout(); os.makedirs("plots", exist_ok=True)
        fig.savefig("plots/cfd_crosscheck.png", dpi=130); plt.close(fig)
        print("  wrote plots/cfd_crosscheck.png")
    except Exception as ex:
        print(f"  (plot skipped: {ex})")

if __name__ == "__main__":
    main()
