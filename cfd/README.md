# OpenFOAM CFD cross-check of the X8 drag polar

A **third, independent** estimate of the X8 drag polar, after the energy-budget
oracle (`cross_sim.py`) and the Gazebo flights (`x8_build.py`). This is a steady
RANS (incompressible `simpleFoam`, k-ω SST) external-aero simulation around the
**real X8 scan** (`../assets/x8_airframe.obj`), swept over angle of attack to recover
`CL(α)` and `CD(α)`, from which a polar `CD = CD0 + CL²/(π·e·AR)` is fitted and
compared to the wind-tunnel-anchored values the study uses (`CD0 = 0.0236`, `e = 0.61`).

It is a **cross-check, not ground truth.** A RANS drag is a small difference of large
pressure integrals and is sensitive to mesh, turbulence model, and — here — to the
fact that the geometry is a *3D scan of a foam wing* (blunt trailing edge, surface
noise), not clean CAD. Treat agreement to tens of % as corroboration, not calibration.
The quantitative drag anchor remains the wind tunnel; see also the dependency-free
`../cfd_crosscheck.py` (analytical drag buildup).

## What it computes

- **Half model** (starboard half, `symmetryPlane` at y = 0) to halve cell count.
- `V∞ = 13.5 m/s` (best-range cruise), `ν = 1.478e-5 m²/s`, so `Re_MAC ≈ 3.3×10⁵`.
- AoA sweep **0°, 2°, 4°, 6°** by tilting the freestream (same mesh reused); lift/drag
  directions rotated per AoA in `system/forceCoeffs`.
- `Aref = 0.375 m²` = **half** of the study reference `S = 0.75 m²`, so the half-model
  `CL`/`CD` equal the full-aircraft coefficients directly. `lRef = MAC = 0.357 m`.

## Results & the two-mesh story (2026-12-31)

The committed dicts are the **13.7 M-cell** setup; getting here is part of the finding.

- **`CD0 = 0.0235` vs the wind tunnel's `0.0236` (−0.3 %)**, read at `α=0` (zero lift ⇒ no
  leading-edge-suction artifact; converges fast even on the first 0.8 M-cell mesh). This is
  the headline: an independent 3-D RANS reproduces the single most important drag number to
  under a percent.
- **Why a second mesh.** The first 0.8 M-cell mesh had LE cells (~6.25 mm) *coarser than the
  scanned foam's LE radius* (~2–5 mm), so it saw a sharp edge, over-predicted LE suction, and
  `CD` **fell with `CL` and went slightly negative at `α=6°`** — a pure mesh artifact, not
  physics. The `snappyHexMeshDict` here resolves the LE to **1.56 mm** (distance-mode surface
  refinement) and adds **tip-** and **wake-refinement boxes** so the trailing vortex is carried
  downstream. On it the converged `α=6°` solve gives a **physical `CD = 0.0325` at `CL = 0.42`**.
- **The cruise point is conservative.** That `CD = 0.0325` sits **~17 % below** the study's own
  polar (`0.0393` at `CL = 0.42`), so the wind-tunnel polar is, if anything, *conservative* at
  cruise — the CFD does not suggest the study under-counts drag.
- **Induced drag stays wind-tunnel-anchored.** Even at 13.7 M cells the drag-rise from `α=0` to
  `α=6` implies `e ≈ 1.06` — *above 1*, i.e. below the elliptical-wing minimum — so the steady
  RANS still under-predicts the trailing-vortex drag on this scanned geometry. **No Oswald `e`
  is fit from CFD; `e = 0.61` stays anchored to the wind tunnel.**
- **Cost & scope.** Each converged angle on the 13.7 M mesh is **≈ 8.6 h** wall-clock (4000
  SIMPLE iters). Only `α=0` (fast, coarse-mesh-OK at zero lift) and `α=6°` (refined mesh) are
  converged here; `α=2°, 4°` on the fine mesh, for a fully converged multi-angle polar, are
  **[open issue #3](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues/3)** —
  they would smooth the curve but, for the reason above, are not expected to pin `e`.

## Requirements & gotchas

1. **OpenFOAM** (developed on ESI **v2612**, arm64 macOS via the `gerlero/openfoam` cask).
   Put it on `PATH`: `source /path/to/OpenFOAM-vXXXX/etc/bashrc`.
   *On the macOS app the `openfoam` wrapper segfaulted when driving a long scripted
   loop; sourcing `etc/bashrc` into a normal shell is reliable.*
2. **No spaces in the path.** OpenFOAM strips spaces from filenames and aborts. If this
   repo lives under a path with spaces, copy `cfd/` somewhere space-free and run there.
3. **The STL is not committed** (39 MB, derived). Generate it first, from the repo root
   (plain Python, spaces OK): `python3 cfd/make_stl.py` → `constant/triSurface/x8.stl`
   (mirrors the scan so the nose faces the +x inlet, keeps one span half).

## Run it

```bash
python3 cfd/make_stl.py                 # 1. STL from the committed scan (repo root)
cp -r cfd /tmp/x8cfd && cd /tmp/x8cfd   # 2. space-free working copy
source /path/to/OpenFOAM-v2612/etc/bashrc
NP=12 ./Allrun                          # 3. blockMesh->snappy->checkMesh->AoA sweep
python3 /path/to/repo/cfd/compare_to_polar.py "$PWD/polar.dat"   # 4. fit + compare
```

`Allrun` meshes once and `run_polar.sh` sweeps AoA reusing that mesh. `compare_to_polar.py`
fits `CD0`/`e` from the CFD points and writes `../logs/cfd_openfoam.csv` and
`../plots/cfd_openfoam.png`. `Allclean` removes everything generated.

## Files

| file | role |
|------|------|
| `make_stl.py` | half-model STL from `../assets/x8_airframe.obj` (mirror + slice) |
| `system/blockMeshDict` | background box + symmetry plane |
| `system/snappyHexMeshDict` | surface + near/wake refinement + layers around the scan |
| `system/{fvSchemes,fvSolution,controlDict}` | steady SIMPLEC, k-ω SST, forceCoeffs |
| `system/forceCoeffs` | lift/drag coefficient function object (rewritten per AoA) |
| `constant/{transport,turbulence}Properties` | air ν, k-ω SST RAS |
| `0.orig/{U,p,k,omega,nut}` | freestream BCs (robust under AoA tilt), wall functions on `x8` |
| `Allrun` / `Allclean` / `run_polar.sh` | mesh + AoA sweep driver |
| `compare_to_polar.py` | fit CD0/e, compare to wind tunnel, plot |
