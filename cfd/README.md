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

## Results & the mesh-fragility finding (re-run 2027-01-01)

The committed dicts are the **13.7 M-cell** setup. The numbers below trace to a full re-run of
that mesh — both angles rebuilt and converged to 4000 SIMPLE iters — in
[`logs/cfd_openfoam.csv`](../logs/cfd_openfoam.csv).

- **`CD0 = 0.0216` vs the wind tunnel's `0.0236` (−8.4 %)**, read at `α=0` (zero lift ⇒ no
  leading-edge-suction artifact). A coarse 0.8 M-cell realization had given `0.0235`; the
  converged 13.7 M-cell mesh gives `0.0216`. Across both, the independent 3-D RANS brackets the
  single most important drag number to **within ~8 %** of the wind tunnel — a real
  corroboration, to the accuracy a steady RANS on scanned foam can claim. (An earlier write-up
  quoted a sub-percent match from one lucky realization; the full-mesh re-run corrected it.)
- **The drag-due-to-lift sign is not resolved — not even at 13.7 M cells.** `CD` at incidence
  is the small residual of two near-canceling pressure integrals (LE suction vs pressure
  recovery). The coarse 0.8 M-cell mesh gave `CD` falling with `CL` and going slightly negative
  at `α=6°`. The 13.7 M-cell mesh (`snappyHexMeshDict` resolves the LE to **1.56 mm** with
  **tip-** and **wake-refinement boxes** to carry the trailing vortex), fully converged to 4000
  iters, gives the **same `CL = 0.42`** but `CD = −0.011` — *still negative*. The sign is
  **mesh-fragile**: `CD` is the residual of front/rear pressure forces ±0.54 in magnitude, so it
  flips between realizations of the very same mesh. **Do not read a cruise drag number off this
  CFD.**
- **Induced drag stays wind-tunnel-anchored.** Because the steady RANS cannot give a
  trustworthy drag-due-to-lift on this scanned geometry, **no Oswald `e` is fit from CFD;
  `e = 0.61` stays anchored to the wind tunnel.** Its first-principles bound is in
  [`../cfd_crosscheck.py`](../cfd_crosscheck.py).
- **Cost & scope.** Each converged angle on the 13.7 M mesh is **≈ 7–8 h** wall-clock (4000
  SIMPLE iters; `α=0` ≈ 7 h, `α=6°` ≈ 8 h in the re-run). `α=0` and `α=6°` are converged here;
  `α=2°, 4°` on the fine mesh, for a fully converged multi-angle polar, are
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
