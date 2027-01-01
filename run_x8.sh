#!/usr/bin/env bash
# Headless accelerated X8 cruise-leg run. Three logs: gz server, pilot, CSV.
# Usage: run_x8.sh LABEL MASS VTAS WIND_SPEED WIND_FROM LEG_M RTF [extra pilot args...]
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
# Python with gz.transport + numpy. Override with X8_PY (e.g. a Homebrew python
# that has the gz bindings); falls back to a sibling venv for back-compat.
VENV="${X8_PY:-$HERE/../venv/bin/python3}"
LABEL="${1:-t}"; MASS="${2:-3.0}"; VTAS="${3:-16}"; WSPD="${4:-0}"; WFROM="${5:-110}"
LEG="${6:-8000}"; RTF="${7:-10}"; shift 7 2>/dev/null || shift $#
EXTRA="$@"
LOG="$HERE/logs"; mkdir -p "$LOG"
WORLD="${X8_WORLD_DIR:-/tmp}/x8_${LABEL}.sdf"

# decompose wind into sim frame (course 190 deg), same math as the oracle
read WA WC < <("$VENV" - "$WSPD" "$WFROM" <<'PY'
import sys,math
W=float(sys.argv[1]); wfrom=float(sys.argv[2]); c=math.radians(190.0)
wto=math.radians(wfrom+180.0)
w=(W*math.sin(wto), W*math.cos(wto))
u=(math.sin(c),math.cos(c)); p=(math.cos(c),-math.sin(c))
wa=w[0]*u[0]+w[1]*u[1]; wc=w[0]*p[0]+w[1]*p[1]
print(f"{wa:.4f} {wc:.4f}")
PY
)
echo "[$LABEL] mass=$MASS vtas=$VTAS wind=${WSPD}@${WFROM} -> sim(wa=$WA,wc=$WC) leg=${LEG}m rtf=$RTF"

"$VENV" "$HERE/x8_build.py" --mass "$MASS" --wind="$WA,$WC,0" --alt 300 --rtf "$RTF" --out "$WORLD" ${X8_BUILD_ARGS:-}
if [ ! -s "$WORLD" ]; then echo "WORLD GEN FAILED for $LABEL"; exit 1; fi

pkill -f "gz sim -s -r $WORLD" 2>/dev/null
gz sim -s -r "$WORLD" > "$LOG/${LABEL}_gz.log" 2>&1 &
GZPID=$!
sleep 2
if ! kill -0 $GZPID 2>/dev/null; then echo "SERVER DIED:"; tail -5 "$LOG/${LABEL}_gz.log"; exit 1; fi

"$VENV" "$HERE/x8_pilot.py" --ns x8 --world x8_straits --mass "$MASS" --vtas "$VTAS" \
    --wind-x="$WA" --wind-y="$WC" --leg-m "$LEG" --csv "$LOG/${LABEL}.csv" $EXTRA 2>&1 | tee "$LOG/${LABEL}_pilot.log"

kill $GZPID 2>/dev/null; pkill -f "gz sim -s -r $WORLD" 2>/dev/null
echo "[$LABEL] gz server errors:"; grep -iE "ODE INTERNAL|Abort|exception|\[Err\]" "$LOG/${LABEL}_gz.log" | grep -ivE "depric|robotNamespace" | head -3 || true
