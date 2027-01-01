#!/usr/bin/env bash
# Reproduce the X8 hardware flow-visualization (clean vs dirty surface pressure + streamlines).
#
# Requires: OpenFOAM (ESI v2612) already sourced into this shell, and python3 with
#           numpy, trimesh, pyvista installed. Serial, ~40 min on a laptop.
# Produces: ../../plots/cfd_flowviz_*.png
#
# This is a VISUALIZATION case only -- no drag number is taken from it (see README.md).
set -e
cd "$(dirname "$0")"
HERE="$(pwd)"

python3 make_stl_dirty.py

for c in clean dirty; do
  echo "=== solving $c ==="
  cd "$HERE/$c"
  rm -rf 0 [1-9]* processor* VTK log.* constant/polyMesh
  cp -r 0.orig 0
  blockMesh                       > log.blockMesh              2>&1
  surfaceFeatureExtract           > log.surfaceFeatureExtract  2>&1
  snappyHexMesh -overwrite        > log.snappyHexMesh          2>&1
  checkMesh                       > log.checkMesh              2>&1 || true
  renumberMesh -overwrite         > log.renumberMesh           2>&1
  simpleFoam                      > log.simpleFoam             2>&1
  foamToVTK -latestTime           > log.foamToVTK              2>&1
  cd "$HERE"
done

python3 render.py
python3 compose.py

mkdir -p ../../plots
cp cp_clean_vs_dirty.png ../../plots/cfd_flowviz_clean_vs_dirty.png
cp stream_iso.png        ../../plots/cfd_flowviz_streamlines.png
cp cp_dirty_side.png     ../../plots/cfd_flowviz_cp_side.png
cp cp_dirty_top.png      ../../plots/cfd_flowviz_cp_top.png
echo "done -> ../../plots/cfd_flowviz_*.png"
