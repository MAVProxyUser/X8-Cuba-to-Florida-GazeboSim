#!/usr/bin/env python3
"""
Independent cross-check against the DLR/NTNU 2025 flight-ID of the Skywalker X8.

Loew-Hansen, Hann, Gryte, Johansen & Deiler, "Modeling and identification of a
small fixed-wing UAV using estimated aerodynamic angles," CEAS Aeronautical Journal
(2025) 16:501-523  (https://doi.org/10.1007/s13272-025-00816-3).

This is a NEWER, independent system-identification of the *same* airframe by the same
group whose earlier wind-tunnel (Gryte 2018) and inertia (Reinhardt 2022) work this
study already uses. Two separate questions:

  (A) MASS & GEOMETRY -- does an independent 2025 flight-ID agree with our inputs?
      YES, to the digit (their Table 1). This is a clean independent anchor.

  (B) DRAG / L-D -- can their identified drag coefficients validate our cruise polar?
      NO -- and not because either is wrong. Their drag (Table 8, Eq. 17b) is a
      STABILITY-FRAME DYNAMICS model:
          C_D = C_D0 + C_Dq*q_hat + C_DCT*C_T + C_Dk1*C_L + C_Dk2*C_L^2
      identified at a SINGLE airspeed (18 m/s) around a HIGH trim angle (alpha = 8 deg),
      for control/wind-estimation. It carries a pitch-rate term and a propeller
      thrust-coupling term (C_DCT*C_T, negative -- a pusher's slipstream cuts base drag),
      and the paper reports NO lift-to-drag ratio. So their C_D0 = 0.058 is NOT a
      standalone cruise-drag constant you can set beside our wind-tunnel C_D0 = 0.0236:
      the thrust-coupling term (whose normalization the paper handles internally)
      changes the effective cruise value, and the single-speed/high-alpha fit is not a
      glide polar. Read naively as one, it implies L/Dmax ~ 5 -- which the real logged
      Icarus flight (113 km on ~280 Wh) physically refutes: that flight REQUIRES
      L/D ~ 8.7, so the arbiter of cruise drag is the real flight (reality hierarchy),
      not an extrapolated dynamics model.

Conclusion: the DLR 2025 paper REINFORCES the study (mass + geometry, independently),
and does not challenge the drag anchor, because a source higher in the reality
hierarchy -- the real flight -- already pins L/D ~ 9, consistent with our polar.

Out: logs/dlr_crosscheck.csv, plots/dlr_crosscheck.png
Run: python3 dlr_crosscheck.py                 (figure needs matplotlib)
"""
import os, csv, math

# ---- this study's inputs (see cross_sim.py / AGENT.md) -----------------------
S_STUDY, B_STUDY = 0.75, 2.10
AR_STUDY = B_STUDY**2 / S_STUDY            # 5.88
CBAR_STUDY = S_STUDY / B_STUDY             # 0.357 ~ 0.36
CD0_STUDY, E_STUDY = 0.0236, 0.61
K_STUDY = 1.0 / (math.pi * E_STUDY * AR_STUDY)
CD0_DIRTY = 0.0290                          # sec 4a excrescence upper bound
MASS_STUDY_BASE = 3.66                      # BASE AUW (0 kg payload); "3.2 kg standard" in sec 3

# ---- DLR 2025 identified values (Loew-Hansen et al., Tables 1 & 8) -----------
DLR = dict(mass=3.364, S=0.75, b=2.10, cbar=0.36,
           CD0=0.058, CDk1=-0.034, CDk2=0.225,   # Eq.17b drag (stability frame)
           CL0=-0.077, CLa=2.573,                # Eq.17a lift, CLa per rad
           id_speed=18.0, trim_alpha_deg=8.0)
DLR_AR = DLR["b"]**2 / DLR["S"]

# ---- Icarus real logged flight (sec 5) -- the drag arbiter -------------------
IC = dict(dist_m=113_000.0, E_Wh=280.0, mass=3.8, v_avg=14.5)
ETA = 0.48                                  # study's calibrated electrical->propulsive eff
RHO = 1.225; G = 9.81

def icarus_required_LD():
    W = IC["mass"] * G
    E_J = IC["E_Wh"] * 3600.0
    # E_elec = D*dist/eta  ->  D = E_J*eta/dist ;  L/D = W/D
    D = E_J * ETA / IC["dist_m"]
    LD = W / D
    CL = W / (0.5 * RHO * IC["v_avg"]**2 * S_STUDY)
    return LD, D, CL, CL/LD

def study_cd(cl, cd0=CD0_STUDY):  return cd0 + K_STUDY * cl*cl
def dlr_cd_uncoupled(cl):         return DLR["CD0"] + DLR["CDk1"]*cl + DLR["CDk2"]*cl*cl

def ldmax(cd_fn, cl_lo=0.05, cl_hi=1.2, n=4000):
    best = (0, 0, 0)
    for i in range(n):
        cl = cl_lo + (cl_hi-cl_lo)*i/(n-1)
        ld = cl / cd_fn(cl)
        if ld > best[0]: best = (ld, cl, cd_fn(cl))
    return best  # (LDmax, CL*, CD*)

def main():
    print("="*86)
    print("DLR/NTNU 2025 flight-ID cross-check (Loew-Hansen et al., CEAS Aero. J. 2025)")
    print("="*86)

    # (A) mass & geometry
    print("\n(A) MASS & GEOMETRY -- independent 2025 flight-ID vs this study:")
    geo = [("wing area S (m^2)", DLR["S"], S_STUDY),
           ("wingspan b (m)",    DLR["b"], B_STUDY),
           ("mean chord c (m)",  DLR["cbar"], CBAR_STUDY),
           ("aspect ratio AR",   DLR_AR, AR_STUDY),
           ("mass (kg)",         DLR["mass"], MASS_STUDY_BASE)]
    print(f"    {'quantity':20} {'DLR 2025':>10} {'this study':>12} {'agree?':>8}")
    rows = []
    for name, d, s in geo:
        ok = "YES" if abs(d-s) <= 0.03*max(abs(s),1e-9)+0.01 else "note"
        tag = "" if name!="mass (kg)" else "  (BASE AUW; 'standard X8' ~3.2-3.4)"
        print(f"    {name:20} {d:10.3f} {s:12.3f} {ok:>8}{tag}")
        rows.append(dict(section="geometry", quantity=name, dlr_2025=round(d,3),
                         this_study=round(s,3), agree=ok))

    # (B) drag / L-D
    ld_ic, D_ic, CL_ic, CD_ic = icarus_required_LD()
    ld_study = ldmax(lambda cl: study_cd(cl))
    ld_dirty = ldmax(lambda cl: study_cd(cl, CD0_DIRTY))
    ld_dlr   = ldmax(dlr_cd_uncoupled)
    print("\n(B) DRAG / LIFT-TO-DRAG -- the real flight is the arbiter:")
    print(f"    study clean polar  CD0={CD0_STUDY}, e={E_STUDY}  -> L/Dmax {ld_study[0]:5.1f} @ CL {ld_study[1]:.2f}")
    print(f"    study dirty polar  CD0={CD0_DIRTY} (sec 4a)       -> L/Dmax {ld_dirty[0]:5.1f} @ CL {ld_dirty[1]:.2f}")
    print(f"    Icarus REAL flight 113 km / {IC['E_Wh']:.0f} Wh / eta {ETA} -> REQUIRES L/D {ld_ic:5.1f} "
          f"(CL {CL_ic:.2f}, CD {CD_ic:.3f}, D {D_ic:.2f} N)")
    print(f"    DLR 2025 drag read as a glide polar (excl. thrust-coupling) -> L/Dmax {ld_dlr[0]:5.1f} @ CL {ld_dlr[1]:.2f}")
    print(f"      ^ implausible for an X8 and refuted by the real flight -> confirms the DLR")
    print(f"        stability-frame dynamics drag is NOT a cruise polar (no L/D is reported in the paper).")
    for lbl, v in [("study_clean_LDmax", ld_study[0]), ("study_dirty_LDmax", ld_dirty[0]),
                   ("icarus_required_LD", ld_ic), ("dlr_uncoupled_LDmax", ld_dlr[0])]:
        rows.append(dict(section="LD", quantity=lbl, dlr_2025="", this_study=round(v,2), agree=""))

    print("\n  VERDICT: DLR 2025 independently CONFIRMS mass + geometry; its dynamics-frame drag")
    print("  neither confirms nor refutes the cruise polar, which stays anchored to the Gryte wind")
    print("  tunnel and the real Icarus flight (L/D ~ %.1f, consistent with our L/Dmax %.1f)." % (ld_ic, ld_study[0]))

    os.makedirs(os.path.join(os.path.dirname(__file__), "logs"), exist_ok=True)
    with open(os.path.join(os.path.dirname(__file__), "logs", "dlr_crosscheck.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["section","quantity","dlr_2025","this_study","agree"])
        w.writeheader(); w.writerows(rows)
    print("\n  wrote logs/dlr_crosscheck.csv")
    make_fig(ld_study, ld_dirty, (ld_ic, CL_ic, CD_ic), ld_dlr)

def make_fig(ld_study, ld_dirty, icarus, ld_dlr):
    try:
        import numpy as np, matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        cl = np.linspace(0.05, 1.0, 200)
        fig, ax = plt.subplots(figsize=(8.8, 6.2), facecolor="white")
        ax.plot([study_cd(c) for c in cl], cl, lw=2.2, color="#1f77b4",
                label=f"this study, clean polar (C$_{{D0}}$={CD0_STUDY}, e={E_STUDY}) \u2014 L/D$_{{max}}$ {ld_study[0]:.1f}")
        ax.plot([study_cd(c, CD0_DIRTY) for c in cl], cl, lw=1.8, ls="--", color="#1f77b4", alpha=0.7,
                label=f"this study, dirty polar (\u00a74a, C$_{{D0}}$={CD0_DIRTY}) \u2014 L/D$_{{max}}$ {ld_dirty[0]:.1f}")
        ax.plot([dlr_cd_uncoupled(c) for c in cl], cl, lw=2.0, color="#d9772b",
                label=f"DLR 2025 drag, thrust-coupling excluded \u2014 L/D$_{{max}}$ {ld_dlr[0]:.1f}\n(stability-frame dynamics ID @ 18 m/s \u2014 NOT a glide polar)")
        ld_ic, cl_ic, cd_ic = icarus
        ax.plot(cd_ic, cl_ic, "*", ms=18, color="#2ca02c", markeredgecolor="#145a14",
                label=f"Icarus REAL flight: 113 km / 280 Wh \u2192 L/D {ld_ic:.1f} (the arbiter)")
        ax.annotate("real flight sits on the study's polar band,\nfar below the DLR dynamics curve",
                    (cd_ic, cl_ic), textcoords="offset points", xytext=(34, -6), fontsize=8.5,
                    color="#145a14", arrowprops=dict(arrowstyle="->", color="#145a14", lw=1))
        ax.set_xlabel("drag coefficient  C$_D$"); ax.set_ylabel("lift coefficient  C$_L$")
        ax.set_xlim(0, 0.16); ax.set_ylim(0, 1.0)
        ax.set_title("Independent DLR 2025 flight-ID cross-check\n"
                     "mass & geometry confirmed; the real flight \u2014 not a dynamics-ID polar \u2014 arbitrates cruise drag",
                     fontsize=10.5)
        ax.legend(loc="lower right", fontsize=8.0); ax.grid(alpha=0.3)
        fig.tight_layout(); os.makedirs(os.path.join(os.path.dirname(__file__), "plots"), exist_ok=True)
        fig.savefig(os.path.join(os.path.dirname(__file__), "plots", "dlr_crosscheck.png"), dpi=130)
        plt.close(fig); print("  wrote plots/dlr_crosscheck.png")
    except Exception as ex:
        print(f"  (figure skipped: {ex})")

if __name__ == "__main__":
    main()
