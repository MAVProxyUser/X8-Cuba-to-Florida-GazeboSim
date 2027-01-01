#!/usr/bin/env python3
"""Figure for the X8 powertrain model (powertrain.py): motor+prop+velocity and
the electric-vs-.35-glow range comparison.  Writes plots/powertrain.png.
With --engine turbine the JetCat P20-SX is added and the figure is written to
plots/powertrain_turbine.png instead.

Four panels:
  (1) thrust required vs airspeed, with the matched prop rpm (electric & glow);
  (2) chain efficiency vs airspeed -- electric (ESC x motor x prop) vs glow
      (thermal x prop) -- the "efficiency vs velocity" the tweet asked for;
  (3) energy draw vs airspeed -- battery watts (electric) and fuel g/min (glow);
  (4) still-air range: electric LiPo vs glow (full fuel) vs glow (half fuel),
      against the 150 km coast / 170 km Havana crossing legs.
"""
import os, math, argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cross_sim as cs
import powertrain as pt

HERE = os.path.dirname(os.path.abspath(__file__))
_ap = argparse.ArgumentParser(description="powertrain figure")
_ap.add_argument("--engine", choices=("turbine",), help="add an optional engine")
ENGINE = _ap.parse_args().engine
MASS, EKG = 3.5, 1.5
elec_prop = pt.Prop(14, 8); motor = pt.Motor()
glow_prop = pt.Prop(11, 6)
import engines
glow = engines.GlowProp()                    # BSFC 3000, worst-case idle flow
lhv = pt.glow_fuel_lhv()
Vbr = cs.best_range_V_still(MASS, cs.CD0_DEF, cs.E_DEF)

Vs = [v * 0.5 for v in range(16, 62)]        # 8 .. 30.5 m/s
Treq, erpm, grpm, echain, gov, battW, gmin = [], [], [], [], [], [], []
for V in Vs:
    T, _ = pt.cruise_thrust(MASS, V); Treq.append(T)
    ne = elec_prop.rpm_for_thrust(T, V)
    _, Ps, ep, _ = elec_prop.perf(ne, V); el = motor.electrical(Ps, ne * 60)
    erpm.append(ne * 60); echain.append(el["eta_esc"] * el["eta_motor"] * ep)
    battW.append(el["P_elec"])
    ng = glow_prop.rpm_for_thrust(T, V)
    _, Psg, epg, _ = glow_prop.perf(ng, V)
    gm = glow.ml_min_power(Psg) * glow.fuel_rho                  # g/min
    grpm.append(ng * 60); gov.append(T * V / (gm / 6e4 * lhv * 1e6))
    gmin.append(gm)

fig, ax = plt.subplots(2, 2, figsize=(12, 8.2))
C_E, C_G, C_T = "#1f77b4", "#d62728", "#444444"

# (1) thrust + rpm
a = ax[0, 0]
a.plot(Vs, Treq, color=C_T, lw=2.2, label="thrust required (= drag)")
a.axvline(Vbr, color="#999", ls=":", lw=1); a.set_ylabel("thrust (N)", color=C_T)
a.set_xlabel("airspeed (m/s)"); a.set_title("(1) Operating point: thrust & prop rpm")
a2 = a.twinx()
a2.plot(Vs, erpm, color=C_E, lw=1.6, ls="--", label="14x8 elec rpm")
a2.plot(Vs, grpm, color=C_G, lw=1.6, ls="--", label="11x6 glow rpm")
a2.set_ylabel("prop rpm")
a.text(Vbr + 0.2, max(Treq) * 0.92, f"best-range\n{Vbr:.0f} m/s", fontsize=8, color="#666")
h1, l1 = a.get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels()
a.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper center")

# (2) chain efficiency
a = ax[0, 1]
a.plot(Vs, echain, color=C_E, lw=2.2, label="electric  ESC x motor x prop")
a.plot(Vs, gov, color=C_G, lw=2.2, label=f"glow  fuel -> thrust (idle {glow.idle_ml:.0f} ml/min)")
a.axhline(0.48, color=C_E, ls=":", lw=1.2)
a.text(Vs[-1], 0.49, "study eta 0.48", ha="right", fontsize=8, color=C_E)
a.axvline(Vbr, color="#999", ls=":", lw=1)
a.set_xlabel("airspeed (m/s)"); a.set_ylabel("source-energy -> thrust efficiency")
a.set_title("(2) Chain efficiency vs airspeed"); a.set_ylim(0, 0.6)
a.legend(fontsize=8, loc="center left")

# (3) energy draw
a = ax[1, 0]
a.plot(Vs, battW, color=C_E, lw=2.2, label="battery draw (W)")
a.set_xlabel("airspeed (m/s)"); a.set_ylabel("electric power (W)", color=C_E)
a.set_title("(3) Energy draw vs airspeed"); a.axvline(Vbr, color="#999", ls=":", lw=1)
a3 = a.twinx()
a3.plot(Vs, gmin, color=C_G, lw=2.2, ls="--", label=f"glow fuel (g/min, idle {glow.idle_ml:.0f} ml/min)")
a3.set_ylabel("glow fuel burn (g/min)", color=C_G)
h1, l1 = a.get_legend_handles_labels(); h3, l3 = a3.get_legend_handles_labels()
a.legend(h1 + h3, l1 + l3, fontsize=8, loc="upper left")

TURB = None
if ENGINE == "turbine":
    import engines
    TURB = engines.Turbine()
    pts = pt.turbine_table(MASS)
    C_J = "#7b3fa0"
    ax[0, 1].plot([r["V"] for r in pts], [r["t_eta"] for r in pts], color=C_J, lw=2.2,
                  label="turbine  fuel -> thrust power")
    ax[0, 1].legend(fontsize=8, loc="center left")
    a3.plot([r["V"] for r in pts], [r["t_gmin"] for r in pts], color=C_J, lw=2.2,
            label="turbine kerosene (g/min)")
    a3.set_ylabel("fuel burn (g/min)")
    h1, l1 = ax[1, 0].get_legend_handles_labels(); h3, l3 = a3.get_legend_handles_labels()
    ax[1, 0].legend(h1 + h3, l1 + l3, fontsize=8, loc="upper left")

# (4) range bars
a = ax[1, 1]
r_el, _ = pt.range_electric(MASS, EKG, Vbr, motor=motor, prop=elec_prop)
g_full = pt.glow_flight(MASS, EKG)["km"]
g_half = pt.glow_flight(MASS, EKG / 2)["km"]      # the rest of the load is payload
g_2 = pt.glow_flight(MASS, EKG, idle_ml=2.0)["km"]
g_0 = pt.glow_flight(MASS, EKG, idle_ml=0.0)["km"]
d = f"{engines.GLOW_IDLE_DEF:.0f}"
labels = [f"electric\nLiPo {EKG} kg", f"glow {EKG} kg\nidle {d}", f"glow {EKG/2} kg\nidle {d}",
          f"glow {EKG} kg\nidle 2", f"glow {EKG} kg\nidle 0"]
vals = [r_el, g_full, g_half, g_2, g_0]
cols = [C_E, C_G, "#f1a0a0", "#f7c6c6", "#fbe3e3"]
if TURB:
    import engines
    labels.append(f"turbine\nkerosene {EKG} kg"); cols.append("#7b3fa0")
    vals.append(engines.fly(TURB, MASS, EKG, takeoff=False)["km"])
bars = a.bar(labels, vals, color=cols)
a.tick_params(axis="x", labelsize=8)
a.axhline(cs.LEG_COAST, color="#2a2", ls="--", lw=1.3)
a.axhline(cs.LEG_HAVANA, color="#080", ls="--", lw=1.3)
a.text(-0.4, cs.LEG_HAVANA + 8, "150 / 170 km", ha="left", fontsize=8, color="#080")
for b, v in zip(bars, vals):
    a.text(b.get_x() + b.get_width() / 2, v + 20, f"{v:.0f} km", ha="center", fontsize=9)
a.set_ylabel("still-air range (km)"); a.set_title("(4) Range at 3.5 kg (glow: BSFC 3000, idle unmeasured)")
a.set_ylim(0, max(vals) * 1.15)

fig.suptitle("X8 powertrain: Battery->ESC->motor->prop->thrust  vs  fuel->.35 glow->prop->thrust"
             + ("  vs  P20-SX turbine" if ENGINE else ""),
             fontsize=12, y=0.995)
fig.tight_layout(rect=[0, 0, 1, 0.98])
os.makedirs(os.path.join(HERE, "plots"), exist_ok=True)
out = os.path.join(HERE, "plots", f"powertrain_{ENGINE}.png" if ENGINE else "powertrain.png")
fig.savefig(out, dpi=130); print("wrote", os.path.relpath(out, HERE))
