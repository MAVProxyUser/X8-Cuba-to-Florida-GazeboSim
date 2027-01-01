#!/usr/bin/env bash
# Fly the X8 on the real flight controller (SITL) and collect all three logs.
#
#   NINJAPILOT_DIR=<flight-code checkout> sitl/run_fixedwing.sh <out-dir>
#
# Needs: Gazebo (gz), a built fw_simposix.elf (FC_ELF, default
# $NINJAPILOT_DIR/build/fw_simposix/fw_simposix.elf) and a Python with the gz
# bindings (BRIDGE_PY, default the gazebo_bridge venv).
# Optional: MASS (kg, 3.66), ALT (m, 400: room to recover after the launch), NINJAPILOT_TEST_MODE (fixedwing_pf),
# NINJAPILOT_FW_HOLD_S (150), NINJAPILOT_FW_AIRSPEED (19).
set -u

: "${NINJAPILOT_DIR:?set NINJAPILOT_DIR to the flight-code checkout}"
OUT=${1:?usage: run_fixedwing.sh <out-dir>}
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDY="$(cd "$HERE/.." && pwd)"
BRIDGE_DIR="$NINJAPILOT_DIR/ground/gazebo_bridge"
FC_ELF=${FC_ELF:-$NINJAPILOT_DIR/build/fw_simposix/fw_simposix.elf}
BRIDGE_PY=${BRIDGE_PY:-$BRIDGE_DIR/venv/bin/python3}
MASS=${MASS:-3.66}
ALT=${ALT:-400}
export GZ_PARTITION="x8sitl_$$"
# --yaw 90 below: facing NORTH, the heading the simulated flight controller starts with.

mkdir -p "$OUT/fc"
OUT="$(cd "$OUT" && pwd)"
rm -f "$OUT"/fc/233CDC*          # this run's onboard log only

python3 "$STUDY/x8_build.py" --mass "$MASS" --elevons --sitl --rail --eff 0.61 \
    --alt "$ALT" --yaw 90 --rtf 1 --out "$OUT/world.sdf" || exit 1
gz sdf -k "$OUT/world.sdf" || exit 1

GZ=""; FC=""; BR=""
cleanup() {
    trap - EXIT INT TERM
    for p in $BR $FC $GZ; do kill "$p" 2>/dev/null; done
    sleep 1
    for p in $BR $FC $GZ; do kill -9 "$p" 2>/dev/null; done
}
trap cleanup EXIT INT TERM

gz sim -s -r "$OUT/world.sdf" > "$OUT/gzserver.log" 2>&1 & GZ=$!
sleep 6
( cd "$OUT/fc" && NINJAPILOT_EXTERNAL_PHYSICS=1 exec "$FC_ELF" ) > "$OUT/fc_console.log" 2>&1 & FC=$!
sleep 2

NINJAPILOT_VEHICLE=fixedwing \
NINJAPILOT_TEST_MODE=${NINJAPILOT_TEST_MODE:-fixedwing_pf} \
NINJAPILOT_HOME_ALT="$ALT" NINJAPILOT_FW_MASS="$MASS" \
NINJAPILOT_GZ_LOG="$OUT/gzserver.log" NINJAPILOT_FW_TRUTH="$OUT/truth.csv" \
    "$BRIDGE_PY" "$BRIDGE_DIR/gazebo_bridge.py" > "$OUT/bridge.log" 2>&1 & BR=$!

limit=$(( ${NINJAPILOT_FW_HOLD_S:-150} + 150 ))
for _ in $(seq "$limit"); do
    sleep 1
    grep -qE "done - disarmed|aborting" "$OUT/bridge.log" && break
    kill -0 "$BR" 2>/dev/null || break
done
sleep 3                           # let the onboard log flush on disarm
cleanup

"$BRIDGE_PY" "$BRIDGE_DIR/tools/decode_fcwd.py" "$OUT/fc" "$OUT/fclog.jsonl"
grep -E "^\[fw\]|\[fclog\]|Traceback|Error" "$OUT/bridge.log" | head -60
