# `cfd/flowviz/` — hardware flow-visualization (clean vs dirty)

A full-span OpenFOAM (ESI v2612) RANS used **only to picture** how the external hardware —
the GPS puck, the parachute pod, the antenna whip, the button and the parachute shroud
anchors — disturbs the flow over the Skywalker X8. It renders the surface pressure
coefficient `Cp` and velocity streamlines so the excrescence drag you can otherwise only
read as a number (`excrescence_drag.py`, ΔCD0 **+23 %**) can be *seen*.

> **This case produces no drag number, by design.** It is a coarse mesh with **no boundary
> layers**, so the airframe's integrated pressure-drag is dominated by a leading-edge-suction
> artifact (it even comes out negative). The hardware's own pressure-drag integral does come
> out positive (it adds drag, the physically-correct sign), but we still do **not** quote it.
> The quantitative hardware penalty stays with `../../excrescence_drag.py` and the wind-tunnel
> `CD0 = 0.0236`; the quantitative *airframe* CD0 cross-check stays with the half-span case in
> [`../`](../) (README §4c). Nothing here changes a calibrated parameter.

## Why a separate case from `../`

`../` is a **half-span symmetry** case for the clean airframe (the CD0 match). The hardware is
**left–right asymmetric** (the puck is to port, the antenna to starboard), so this case keeps
**both** span halves. The geometry is mirrored in X so the nose faces a `+X` freestream.

## What it solves

- Steady incompressible `simpleFoam`, k-ω SST, `U∞ = 13.5 m/s`, `α = 2°`
  (freestream `(13.492, 0, 0.4712)`), `ν = 1.478e-5`.
- `clean/` — the bare airframe scan (`x8.stl`).
- `dirty/` — the same airframe plus `hw.stl`, the merged hardware, with extra local mesh
  refinement around the puck and antenna.
- Hardware placement comes verbatim from `../../viewer/components_edited.json`; only each
  item's **base height** is re-seated onto the scanned skin (see `make_stl_dirty.py`).

## Reproduce

```bash
# source your OpenFOAM v2612 environment first, then:
./run.sh            # builds the STLs, solves clean+dirty, renders -> ../../plots/cfd_flowviz_*.png
```

Needs `python3` with `numpy`, `trimesh`, `pyvista`. Serial, ~40 min on a laptop.

## Outputs (in `../../plots/`)

| figure | what it shows |
|---|---|
| `cfd_flowviz_clean_vs_dirty.png` | top-view `Cp`, clean over dirty — the hardware penalty at a glance |
| `cfd_flowviz_cp_side.png` | side-view `Cp` — the red stagnation face on the front of the pod |
| `cfd_flowviz_cp_top.png` | labelled top-view `Cp` — each item's own pressure signature |
| `cfd_flowviz_streamlines.png` | streamlines coloured by speed — flow slowing into the wake behind the puck and pod |

## Files

```
make_stl_dirty.py   full-span clean + dirty STLs from the scan + the hardware JSON (ray-cast seating)
clean/  dirty/       the two OpenFOAM cases (setup only; mesh/solution/VTK are generated)
render.py           Cp + streamline + wake renders (pyvista, headless)
compose.py          stacks the clean/dirty tops into the comparison figure
run.sh              end-to-end: STLs -> solve both -> render -> copy figures to ../../plots/
```
