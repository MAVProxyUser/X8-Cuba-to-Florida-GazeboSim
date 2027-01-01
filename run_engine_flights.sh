#!/usr/bin/env bash
# Gazebo flights of the OPTIONAL fuel engines (the electric runs do not use this).
# Usage: X8_PY=/path/to/python ./run_engine_flights.sh turbine|glow
# The run list lives in engine_flights.py (GAZEBO_RUNS). Same harness as every
# other leg (run_x8.sh); the plant uses the wind-tunnel e = 0.61 (--eff).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="${1:?usage: run_engine_flights.sh turbine|glow}"
PY="${X8_PY:-$HERE/../venv/bin/python3}"
export X8_BUILD_ARGS="--eff 0.61"
export GZ_PARTITION="${GZ_PARTITION:-x8_engine_$$}"

"$PY" "$HERE/engine_flights.py" --engine "$ENGINE" --list-runs |
while read -r LABEL AUW FUEL LAUNCH LEG BSFC IDLE; do
  VTAS=21; EXTRA=""
  if [ "$ENGINE" = glow ]; then VTAS=12; fi
  if [ "$BSFC" != "-" ]; then EXTRA="--glow-bsfc $BSFC --glow-idle $IDLE"; fi
  # </dev/null keeps the run from swallowing the rest of the list
  "$HERE/run_x8.sh" "$LABEL" "$AUW" "$VTAS" 0 110 "$LEG" 10 \
      --engine "$ENGINE" --fuel-kg "$FUEL" $EXTRA --e 0.61 --launch-force "$LAUNCH" \
      --log-decim 250 --print-every 5000 --timeout 40000 --wall-timeout 6000 </dev/null |
    grep -E "^\[|ENGINE|RESULT|CRUISE|SERVER|WORLD|Error|Traceback"
done
"$PY" "$HERE/engine_flights.py" --engine "$ENGINE" --gazebo
