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
