#!/bin/bash
# X8 polar sweep. Reuses the single snappyHexMesh mesh; only the freestream
# direction and the forceCoeffs lift/drag axes change per AoA (V=13.5 m/s).
# Run from the (meshed) case directory in a shell that has sourced the OpenFOAM
# environment:   source $WM_PROJECT_DIR/etc/bashrc ; bash run_polar.sh
# NOTE: on the macOS (gerlero) build, mpirun segfaults when nested too deep in
# child shells. Allrun therefore SOURCES this file (`. ./run_polar.sh`) so the
# solves run in its own shell. Running it standalone from your terminal is fine.
command -v simpleFoam >/dev/null || { echo "OpenFOAM not on PATH; source etc/bashrc."; return 1 2>/dev/null || exit 1; }
NP="${NP:-12}"
foamDictionary -entry endTime -set 2000 system/controlDict >/dev/null

aoas=(0      2         4         6)          # degrees
Ux=( 13.5   13.49178  13.46711  13.42605)    # V*cos(a)
Uz=( 0.0    0.471139  0.941706  1.411128)    # V*sin(a)
cosA=(1.0   0.999391  0.997564  0.994522)
sinA=(0.0   0.034899  0.069756  0.104528)

echo "# aoa Cl Cd" > polar.dat
for i in 0 1 2 3; do
  a=${aoas[$i]}
  echo "===== AoA $a deg ====="
  rm -rf 0 processor* postProcessing
  cp -r 0.orig 0
  {
    echo 'FoamFile { version 2.0; format ascii; class volVectorField; object U; }'
    echo 'dimensions [0 1 -1 0 0 0 0];'
    echo "internalField uniform (${Ux[$i]} 0 ${Uz[$i]});"
    echo 'boundaryField {'
    echo " \"(inlet|outlet|farfield|top|bottom)\" { type freestreamVelocity; freestreamValue uniform (${Ux[$i]} 0 ${Uz[$i]}); }"
    echo ' symmetry { type symmetryPlane; }'
    echo ' x8 { type noSlip; }'
    echo '}'
  } > 0/U
  {
    echo 'forceCoeffs1 {'
    echo ' type forceCoeffs; libs (forces); writeControl timeStep; writeInterval 1; log no;'
    echo ' patches (x8); rho rhoInf; rhoInf 1.225; magUInf 13.5; lRef 0.357; Aref 0.375;'
    echo " dragDir (${cosA[$i]} 0 ${sinA[$i]}); liftDir (-${sinA[$i]} 0 ${cosA[$i]}); CofR (0 0 0); pitchAxis (0 1 0);"
    echo '}'
  } > system/forceCoeffs
  decomposePar -force > log.decomposePar.a$a 2>&1
  mpirun -np "$NP" simpleFoam -parallel > log.simpleFoam.a$a 2>&1
  cp postProcessing/forceCoeffs1/0/coefficient.dat coeff_a$a.dat
  # v2612 coefficient.dat columns: 1 Time  2 Cd  3 Cd(f)  4 Cd(r)  5 Cl ...
  line=$(grep -v '#' coeff_a$a.dat | tail -1)
  cd=$(echo "$line" | awk '{print $2}'); cl=$(echo "$line" | awk '{print $5}')
  echo "RESULT aoa=$a Cl=$cl Cd=$cd  (iters $(grep -c '^Time =' log.simpleFoam.a$a))"
  echo "$a $cl $cd" >> polar.dat
done
echo "=== polar.dat ==="; cat polar.dat
