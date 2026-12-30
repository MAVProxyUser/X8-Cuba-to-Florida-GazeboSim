---
name: x8-straits-crossing
description: >-
  Assess whether a Skywalker X8 flying wing can cross the Straits of Florida
  (Key West <-> Cuba, ~150 km): usable all-up weight, maximum payload, which
  battery chemistry, and crossing time. Use when asked about X8 (or similar
  ~2 m fixed-wing / flying-wing) range, endurance, payload-vs-battery trade,
  or feasibility of a long over-water crossing, and you want physics-grounded,
  twice-validated numbers rather than a guess. Also covers rebuttals to common
  objections (clean-airframe drag, density-altitude).
---

# X8 Straits-of-Florida crossing — skill

A reproducible, twice-validated feasibility model. Read [`AGENT.md`](AGENT.md) for the
full map; this file is the task-oriented entry point.

## When to use
- "Can an X8 fly from Cuba to Florida / across the Straits?"
- "How much payload can it carry and still make it?" / "Which battery?"
- "How long does the crossing take?" / "What AUW is usable?"
- Rebutting: "the sim ignores the drag of mounted GPS/antenna/wiring" or
  "it ignores temperature/air-density."

## How to answer (don't guess — run the models)

1. **Frontier** (AUW / speed / chemistry / wind × leg):
   `python3 cross_sim.py` → read `logs/oracle.csv`, `logs/battery.csv`, and the printed
   HEADLINE / MASS BUDGET / PAYLOAD HEADROOM sections.
2. **Max payload, right-sized battery:** `python3 payload_plan.py` → `logs/payload_plan.csv`.
3. **Battery chemistry comparison:** `python3 chemistry.py` → `logs/chemistry.csv`.
4. **Independent check (Gazebo):** `run_x8.sh <label> <mass> <vtas> <wind> <from> <leg_m> <rtf>`
   then compare its `logs/<label>.csv` energy to the oracle (expect the sim ~12% leaner).
5. **"Dirty airframe" objection:** `python3 excrescence_drag.py` — adds the externally
   mounted hardware's parasite drag (ΔCD0 ≈ +0.0049, +21%; CD0 0.0236→0.0285) and re-runs
   on the flown paths. `python3 render_model.py` shows the fitted X8.
6. **"Density-altitude" objection:** `python3 density_altitude.py` — shows crossing energy
   is ~density-independent at the optimum L/D (only TAS/time/stall move).

## Ground truth to cite
- Installed efficiency η = 0.48 ← real logged 113 km X8 flight (diydrones, 2014).
- Drag polar CD0 = 0.0236, Oswald e = 0.61 ← NTNU wind tunnel / Reinhardt ICUAS 2022,
  Table I; validate with `python3 aero_model_check.py` (tracks to ~2%).
- Pack-level specific energy (Wh/kg): LiPo 150, Li-ion 225, LiFePO4 105, Si-anode 400.

## Rules
- Never retune η / CD0 / e / densities to change a conclusion; re-anchor to a measurement,
  then regenerate every output. The oracle default CD0 is clean; dirty CD0 is a bounded
  sensitivity, not the baseline.
- Report the **real-world (oracle) energy**, not the sim's leaner integration, as the
  feasibility figure.
