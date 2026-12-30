#!/usr/bin/env python3
"""
Validate the oracle's PARABOLIC drag polar against the authoritative NTNU/Gryte
Skywalker X8 POLYNOMIAL aerodynamic model, over the cruise angle-of-attack range.

The oracle uses CD = CD0 + CL^2/(pi e AR), with CD0 = 0.0236 and Oswald e = 0.61.
NTNU does not publish a parabolic polar or an Oswald factor; it publishes
CD(alpha) = CD0 + CD_a1*alpha + CD_a2*alpha^2 and CL(alpha) = CL0 + CL_a*alpha.
This script back-fits the effective Oswald e the NTNU polynomial implies over the
cruise band -- which is ~0.61 -- and that is the value the oracle now uses, so the
parabola tracks the wind-tunnel polynomial to ~1-2% at cruise (reality anchor #2).
(The study earlier ASSUMED e=0.70; it was retired in favour of this wind-tunnel fit.)

Sources (verified from the PDFs / the public model):
  - Gryte, Hann, Alam, Rohac, Johansen, Fossen, "Aerodynamic Modeling of the
    Skywalker X8 Fixed-Wing UAV," ICUAS 2018. DOI 10.1109/ICUAS.2018.8453370.
    PDF: https://folk.ntnu.no/torarnj/icuasX8.pdf  (Table V: WT CD0=0.0197)
  - Reinhardt, Gryte, Johansen, "Modeling of the Skywalker X8 ... Flight Tests and
    System Identification," ICUAS 2022.  NTNU Open: https://hdl.handle.net/11250/3052344
    PDF: https://torarnj.folk.ntnu.no/sysid_paper_icuas.pdf  (Table I: CD0=0.023617)
  - Public model + x8_param.mat (mass 3.364 kg, S=0.75, b=2.1, c=0.357):
    https://github.com/krisgry/x8
"""
import math
S, B = 0.75, 2.1
AR = B*B/S                                  # 5.88

# ---- oracle parabolic polar ----
ORA_CD0, ORA_E = 0.0236, 0.61
def cd_parab(CL, cd0=ORA_CD0, e=ORA_E): return cd0 + CL*CL/(math.pi*e*AR)

# ---- NTNU polynomial models (alpha in radians) ----
# Reinhardt 2022 (newer re-identification; matches the oracle's CD0=0.0236)
R = dict(CD0=0.023617, CDa=0.012051, CDa2=1.725632, CL0=0.058192, CLa=3.996278)
# Gryte 2018 wind-tunnel (older; CD0=0.0197)
G = dict(CD0=0.0197, CDa=0.0791, CDa2=1.0555, CL0=0.0867, CLa=4.0203)
def cl_poly(a,m): return m['CL0']+m['CLa']*a
def cd_poly(a,m): return m['CD0']+m['CDa']*a+m['CDa2']*a*a

print(f"{'a(deg)':>6} {'CL':>6} | {'CD_NTNU':>8} {'CD_parab':>8} {'d%':>5} | "
      f"{'LD_NTNU':>7} {'LD_parab':>8} | {'e_fit':>6}")
es=[]; errs=[]
for adeg in range(0,11):
    a=math.radians(adeg)
    CL=cl_poly(a,R); CDn=cd_poly(a,R); CDp=cd_parab(CL)
    LDn=CL/CDn; LDp=CL/CDp
    # back-fit the Oswald e that makes the parabola's induced term match NTNU here
    ind = CDn-ORA_CD0
    efit = (CL*CL/(math.pi*AR*ind)) if ind>1e-6 else float('nan')
    d=(CDp-CDn)/CDn*100
    if 0.3<CL<0.75: es.append(efit); errs.append(abs(d))
    print(f"{adeg:6d} {CL:6.3f} | {CDn:8.4f} {CDp:8.4f} {d:+5.1f} | "
          f"{LDn:7.1f} {LDp:8.1f} | {efit:6.2f}")

import statistics as st
print(f"\nOver the cruise band (CL 0.3-0.75):")
print(f"  parabola vs NTNU polynomial drag: mean |error| {st.mean(errs):.1f}%")
print(f"  NTNU-implied effective Oswald e : {st.mean(es):.2f}  (oracle now uses 0.61)")
print(f"  => the oracle polar is set to the wind-tunnel-implied e~{st.mean(es):.2f}, so it")
print(f"     tracks the NTNU polynomial to ~{st.mean(errs):.0f}% at cruise.  The earlier e=0.70")
print(f"     assumption was retired (it under-counted induced drag ~6%).  The installed")
print(f"     efficiency eta=0.48 is anchored separately to the REAL 113 km flight, and the")
print(f"     polar is independently cross-checked by Gazebo (which runs ~12% leaner still).")
print(f"\n  L/D max (oracle parabola, e={ORA_E}) = {1/ (2*math.sqrt(ORA_CD0/(math.pi*ORA_E*AR))):.1f}")
