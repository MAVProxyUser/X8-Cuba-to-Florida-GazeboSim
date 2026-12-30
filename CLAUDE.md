# CLAUDE.md

This file guides Claude Code (and other AI agents) in this repository.

**Read [`AGENT.md`](AGENT.md) first** — it is the full working guide: what the study is,
the reality hierarchy, the fixed parameters, every script, the invariants, and the
source-of-truth paper (Reinhardt et al., ICUAS 2022). This file only adds Claude-specific
notes; it does not repeat AGENT.md.

## The one rule that matters most

Every number is **anchored to the most real source available** (real flight → wind
tunnel → oracle → Gazebo). Never change `η` (0.48), `CD0` (0.0236), `e` (0.61), or the
battery densities to make a conclusion look better. If you change a calibrated parameter,
you must (1) justify it against a measurement, (2) re-run every affected script, (3)
regenerate the figures, and (4) update the README — or the repo silently drifts out of
self-consistency.

## Working style here

- **Everything is a reproducible script.** Don't hand-edit a CSV or hard-code a result in
  the README; change the script that generates it and re-run. The README numbers must
  trace to `logs/*.csv` and `plots/*`.
- After editing a model parameter, regenerate (see "Regenerate everything" in AGENT.md)
  and sanity-check that `aero_model_check.py` still tracks the wind tunnel to ~2%.
- The **oracle** default CD0 is clean; the **dirty** CD0 (`excrescence_drag.py`,
  `x8_build.py --dirty`) is an upper-bound sensitivity, not the baseline.
- Validate any generated SDF with `gz sdf -k <file>` before claiming the sim runs.

## Repository hygiene

- This is a **public** repo. Do not commit secrets, private paths, personal emails, or
  internal/cross-project references. Keep everything self-contained and citable.
- Prefer small, verifiable commits that each keep the study self-consistent (model change
  + regenerated outputs + doc update together).

## Quick map

- Oracle: `cross_sim.py` → `logs/oracle.csv`, `logs/battery.csv`
- Gazebo: `x8_build.py` + `x8_pilot.py` (via `run_x8.sh`) → `logs/<label>.csv`
- Answering the "dirty airframe" critique: `excrescence_drag.py`, `render_model.py`
- Answering "density-altitude": `density_altitude.py`
- Figures/video: `analysis_plots.py`, `make_crossing_video.py`
