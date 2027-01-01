# AGENT.md — working in this repo

Guide for AI coding agents (and humans) contributing to the **X8 Straits-of-Florida
crossing study**. Read this before editing. `CLAUDE.md` and `SKILL.md` point here.

## What this repo is

A two-model feasibility study of whether a **Skywalker X8** flying wing can cross the
Straits of Florida (Key West ↔ Cuba, ~150 km). It answers: usable all-up weight, max
payload, which battery chemistry, and crossing time — each validated **two independent
ways** so a disagreement is a finding, not a bug:

1. **Physics oracle** — `cross_sim.py`: point-mass energy budget + exact wind triangle.
2. **Gazebo sim** — `x8_build.py` (SDF generator) + `x8_pilot.py` (autopilot), using
   `gz-sim` `AdvancedLiftDrag`. Fed the **same** airframe coefficients as the oracle.

## Reality hierarchy (the spine of the whole study)

Every number is anchored to the most real source available, in this order. **Do not
invert this order, and do not "tune to make the headline nicer."**

1. **Real logged flight** (diydrones Icarus X8, 113 km, 2014) → sets installed
   efficiency **η = 0.48** (electrical→thrust, incl. motor/ESC/prop). This flight had
   its own GPS/antennas/wiring, so the study's energy-per-km is already a *dirty-airframe*
   figure.
2. **NTNU/Gryte/Reinhardt wind tunnel + flight ID** → sets the **drag polar**:
   CD0 = 0.0236, Oswald **e = 0.61** (wind-tunnel-fit; see `aero_model_check.py`).
3. **Oracle parabola** (`cross_sim.py`) — the fast model; authoritative for the frontier.
4. **Gazebo sim** — independent cross-check; runs ~12% leaner, i.e. **sim-optimistic**,
   *not* spare margin.

## Source of truth

`Modeling of the Skywalker X8 ... Flight Tests and System Identification`, Reinhardt,
Gryte, Johansen, **ICUAS 2022**. Confirmed values now used verbatim:
- **Table I** aero coefficients: CD0 = 0.023617, CL0 = 0.058192, CLα = 3.996278,
  CDα = 0.012051, CDα2 = 1.725632 (in `aero_model_check.py`).
- **Eq (15)** measured inertia J^b = diag(0.335, 0.14, 0.40), Ixz = −0.029 (in
  `x8_build.py`; attitude dynamics only — does **not** change range).
- **Eq (14)** propulsion: Sprop 0.108, ηprop 0.248, km 37.42.
Also: Gryte et al. ICUAS 2018 (wind tunnel), public model `github.com/krisgry/x8`.

## Fixed parameters (change only with a re-anchor + regen + note)

| quantity | value | source |
|---|---|---|
| wing area S | 0.75 m² | paper/Gryte |
| span b | 2.10 m (airframe 2.12 m) | published |
| AR | 5.88 | b²/S |
| MAC c | 0.357 m | paper |
| CD0 (clean) | 0.0236 | Reinhardt Table I |
| CD0 (dirty) | 0.0290 | clean + excrescence (`excrescence_drag.py`) |
| Oswald e | 0.61 | wind-tunnel fit |
| installed η | 0.48 | real 113 km flight |
| DRY mass | 1.46 kg | airframe+propulsion+avionics budget |
| MTOW | 3.5 kg stock / 6.0 kg reinforced | X8 / X8 Pro |
| battery pack Wh/kg | LiPo 150, Li-ion 225, LiFePO4 105, Si-anode 400 | pack-level |
| reserve | 20% (usable = 80%) | — |
| air density ρ | 1.225 (ISA); knob `--rho` | density-independent for range |

## Scripts

| script | purpose | writes |
|---|---|---|
| `cross_sim.py` | oracle: frontier of AUW/speed/chem/wind × leg | `logs/oracle.csv`, `logs/battery.csv` |
| `x8_build.py` | generate Gazebo world SDF (`--dirty`, `--extra-cd0`, `--rho`) | SDF to stdout/`--out` |
| `x8_pilot.py` | autopilot that flies a cruise leg in Gazebo | per-run `logs/*.csv` |
| `run_x8.sh` | headless accelerated Gazebo leg (LABEL MASS VTAS WIND ... ) | `logs/<label>*.csv` |
| `aero_model_check.py` | validate oracle parabola vs NTNU polynomial (e-fit) | prints |
| `excrescence_drag.py` | **dirty-airframe** parasite-drag buildup + clean/dirty re-run | `logs/excrescence.csv` |
| `density_altitude.py` | density-altitude sensitivity: range ~ρ-independent + MTOW power-to-sustain margin (§4b) | `logs/density.csv`, `logs/density_power_margin.csv` |
| `airspeed_swallow.py` | the "unladen X8" airspeed joke: best-range cruise, LiPo vs Li-ion at equal pack weight vs equal energy (§11a) | `logs/airspeed_swallow.csv` |
| `distances.py` | crossing-distance provenance (haversine; nm/sm; "90 miles") | `logs/distances.csv` |
| `render_model.py` | render the real X8 **scan** + fitted hardware (OpenSCAD); export OBJ | `plots/x8_model_dirty.png`, `plots/x8_model.obj` |
| `scan_to_model.py` | one-time: orient + scale a community X8 EPO scan to 2120 mm span | `assets/x8_airframe.obj` |
| `payload_plan.py` | right-size battery → max payload at each AUW | `logs/payload_plan.csv` |
| `chemistry.py`, `seasonal.py`, `verdict.py` | chemistry/season/verdict tables | `logs/*.csv` |
| `si_anode.py` | silicon-anode landscape: real Amprius silicon specs vs oracle (§6b) | `logs/si_anode.csv`, `plots/si_anode.png` |
| `powertrain.py` | motor+prop+velocity thrust; electric vs .35-glow range (§5b, issue #2); `--engine turbine` | `logs/powertrain_vs_speed.csv`, `powertrain_glow.csv` |
| `engines.py` | OPTIONAL fuel engines (`--engine turbine|glow`); electric is always the default (§5e). Glow idle flow is unmeasured: the worst what-if value, 6 ml/min, is the default | — |
| `engine_flights.py` | crossing flights with a fuel engine vs electric; `--gazebo` summary (§5c, §5d) | `logs/flights_*.csv`, `logs/gazebo_*.csv` |
| `sitl/run_fixedwing.sh` | SITL: the real flight code flies the X8 in Gazebo (`sitl/DESIGN.md`) | `<out-dir>/{fclog.jsonl,truth.csv}` |
| `sitl/fc_fuel.py` | .35 fuel burn with a part-throttle penalty, from the flight code's own log (§5d) | `logs/sitl_cruise_*.csv`, `logs/sitl_fuel*.csv` |
| `run_engine_flights.sh` | Gazebo flights of a fuel engine | `logs/<label>.csv` |
| `check_electric_default.py` | proves the engine option leaves the electric default byte-identical | — |
| `powertrain_plot.py` | powertrain figure (thrust/eff/range vs velocity) | `plots/powertrain.png` |
| `analysis_plots.py` | static README figures | `plots/*.png` |
| `make_crossing_video.py` | crossing MP4/GIF (`--oracle-energy`, `--direction`) | `plots/pl_*.{mp4,gif}` |

The airframe geometry is a **community 3D scan of the real X8 EPO parts**
(`assets/x8_airframe.obj`), reoriented to +X=nose/+Y=span/+Z=up and scaled to the 2120 mm
span by `scan_to_model.py` (run once with the downloaded scan). `render_model.py` renders it
solid with OpenSCAD and fits the external hardware. The scan is **shape only** — the aero
numbers are the NTNU/Reinhardt wind-tunnel values (S=0.75, CD0, e), unaffected by the mesh.
`x8_planform.json` (the older photo-measured outline) is superseded but kept for reference.

## Invariants / gotchas

- **Regenerate after any parameter change.** A change to CD0/e/η/ρ must be followed by
  re-running the affected scripts and the figures, or the CSVs/plots/README drift.
- **`x8_pilot.py` must track `x8_build.py` and the oracle.** The pilot closes its attitude
  loop with `torque = I·α`, so `REF_I` **must** equal `x8_build.py`'s inertia (eq-15
  J^b = 0.335/0.14/0.40) or the model over-/under-torques and tumbles; and the pilot's
  `ETA` default **must** equal the oracle η (0.48) or a default re-fly reads lean on power.
  Both were silently stale after the eq-15 inertia change and were re-synced — keep them
  equal to their source constants, not re-derived.
- **Re-flying needs the gz Python bindings.** `run_x8.sh` honours `X8_PY=<python>`; point it
  at an interpreter that imports `gz.transport13` + `gz.msgs10` + `numpy` (gz's `_pb2`
  modules also need `protobuf`). Keep `--rtf ≤ 10`: higher real-time factors outrun the
  one-shot-wrench loop and the model tumbles even with correct inertia.
- The oracle default stays **clean** CD0 (η already carries real-world drag). The dirty
  CD0 (+ΔCD0) is a **sensitivity / upper bound**, not the new baseline — see
  `excrescence_drag.py` header for why double-counting would otherwise occur.
- `--oracle-energy` in `make_crossing_video.py` reports the **real-world** energy on the
  flown Gazebo path; the sim's own integration is ~12% leaner (optimistic).
- Range at the optimum L/D is **density-independent** (Breguet-electric); `--rho` moves
  TAS/time/stall, not crossing energy.
- Gazebo's sea is **visual-only** (a real collision plane overflows ODE AABB bounds);
  ditching/altitude is tracked numerically in the pilot.
- Requires `gz-sim` 8 (Harmonic) for the sim; Python needs `numpy`, `matplotlib`;
  GIF/MP4 needs `ffmpeg`.

## Regenerate everything

```bash
python3 cross_sim.py            # oracle + battery frontier
python3 aero_model_check.py     # polar validation
python3 excrescence_drag.py     # dirty-airframe drag + re-run (§4a)
python3 density_altitude.py     # density-altitude sensitivity (§4b)
python3 airspeed_swallow.py     # "airspeed velocity of an unladen X8?" (§11a)
python3 cfd_crosscheck.py       # first-principles drag buildup (§4c)
python3 dlr_crosscheck.py       # independent DLR/NTNU 2025 flight-ID cross-check (§4e)
python3 icing_margin.py         # leading-edge-icing rebuttal (§4d)
python3 power_validation.py     # cruise-power-vs-mass validation (§5a)
python3 powertrain.py           # motor+prop+velocity thrust; glow vs electric (§5b, issue #2)
python3 check_electric_default.py   # engine option must not change the electric default (§5e)
python3 engine_flights.py --engine turbine   # and --engine glow (§5c, §5d)
python3 sitl/fc_fuel.py         # part-throttle penalty on the flight code's SITL cruise (§5d)
python3 powertrain_plot.py      # powertrain figure
python3 distances.py            # crossing-distance provenance (haversine; nm/sm)
python3 reachability.py         # which named towns are in range (§1b)
python3 payload_plan.py         # right-sized max payload
python3 chemistry.py; python3 seasonal.py; python3 seasonal_monthly.py; python3 verdict.py
python3 si_anode.py             # silicon-anode variant landscape + competition/DIY (§6b)
python3 flight_stats.py         # per-flight stats from the Gazebo logs (§8; needs pl_*.csv)
python3 analysis_plots.py       # README figures
python3 render_model.py         # X8 model render + OBJ
# crossing GIFs: see the render helper in make_crossing_video.py (--oracle-energy)
```
