# SITL: fly the crossing on the REAL flight controller

**Goal.** Replace the throwaway `x8_pilot.py` with the actual NinjaPilot
`FixedWingPathFollower` flying a real waypoint mission across the strait, in
Gazebo with the validated NTNU X8 aero, and judge each run on the FC's own
on-board log. This is the "do it properly" task.

## What already exists (verified 2026-12-31)

- **Real FC runs.** `NinjaPilot-15.02.ninja/build/fw_simposix/fw_simposix.elf`
  boots and binds **UDP 9000** (UAVTalk telemetry), **9001** (GPS inject),
  **9003** (UDP PPM RC = the radio).
- **pyuavtalk link works.** `ground/pyuavtalk/uavtalk_client.py --host
  127.0.0.1 --port 9000` streams every live UAVObject (`FlightTelemetryStats:
  Connected`, `ActuatorCommand` channels, `AttitudeState`, sensors,
  `ManualControlCommand`) and can `--request X --set field=val`.
- **Fixed-wing controller is compiled in.** simposix `MODULES` includes
  `PathFollower`, which builds `fixedwingflycontroller.cpp`,
  `grounddrivecontroller.cpp`, plus the VTOL set. Also built: `PathPlanner`,
  `StateEstimation`, `Airspeed`, `Actuator`, `Sensors/simulated`, `Logging`.
- **Mature gz<->FC bridge exists:** `ground/gazebo_bridge/gazebo_bridge.py`
  (328 KB). `NINJAPILOT_EXTERNAL_PHYSICS=1` makes bridge UAVTalk traffic the
  ONLY sensor source (`sensors.c` yields). It already does: Gazebo pose/IMU ->
  FC sensor objects, GPS inject, **PathPlanner waypoint-mission upload**
  (GCS-identical: multi-instance Waypoint/PathAction + PathPlan CRC-8),
  arm/mode via GCSReceiver, **on-board DebugLog pull/decode**, and the
  three-log analysis (`tools/analyze_run.sh`). **But it is quadcopter-only**
  (X3 model, `VtolPathFollower`); nothing fixed-wing.
- `ground/gazebo_bridge/x8_crossing/` is just an **older copy of this study**
  (same `x8_pilot.py`), not an FC integration.

## The gap = fixed-wing adaptation of the quad bridge

The hard, battle-tested machinery (UAVTalk transport, sensor/GPS injection,
mission upload, DebugLog capture, three-log analysis) is **reusable as-is**.
The genuinely new work is vehicle-type-specific:

1. **FC airframe config = fixed wing.** `SystemSettings.AirframeType` ->
   a FixedWing type; `MixerSettings`/`ActuatorSettings` -> **elevon** mixing
   (2 elevons + throttle) instead of 4 rotors; FixedWing stabilization bank +
   `FixedWingPathFollowerSettings` (cruise/min/max airspeed, roll/pitch
   limits). All UAVObject writes, same mechanism the bridge already uses.
2. **X8 Gazebo model needs controllable elevons.** Today's `x8_build.py` SDF
   is fixed geometry + `AdvancedLiftDrag` + one motor. The FC commands two
   elevon deflections; the model must accept them (articulated control-surface
   joints the bridge drives from `ActuatorCommand`, or an aero-coupling that
   maps elevon deflection -> moment). New SDF work.
3. **Airspeed injection.** Fixed wing flies on airspeed, not ground speed, and
   the whole study is about wind. Feed Gazebo relative-wind airspeed into the
   FC `Airspeed`/`AirspeedState` path (the `Airspeed` module is built).
4. **Fixed-wing mission + launch.** Crossing waypoints (KW -> Cuban coast /
   Havana) as FollowVector legs at cruise airspeed + altitude (no hover/land).
   Launch: start airborne at cruise, or a fixed-wing takeoff. The wind-launch
   "BS problem" dissolves here — a real FC launches at flying speed regardless
   of wind, and a headwind raises airspeed.
5. **Actuator mapping.** `ActuatorCommand.Channel[]` -> X8 elevon joints +
   pusher motor (instead of 4 rotor omegas).
6. **Fly + energy.** Arm into Auto/PathPlanner, fly, pull the DebugLog, and
   compute energy from Gazebo's aero (drag x V) over the FLOWN trajectory —
   at `e=0.61` (fold in the held eff fix here, so flights test the reported
   polar). This supersedes the hand-flown `pl_*.csv` and §8.

## Build order (de-risk FC side first, cheapest unknowns first)

- **M1 — FC fixed-wing init.** Configure simposix as fixed-wing elevon via
  pyuavtalk; confirm `FixedWingPathFollower` activates and alarms clear with a
  synthetic airborne sensor state. No Gazebo yet. *(highest info / lowest cost
  — all CLAUDE.md experience is multirotor, so the FW controller is unproven
  here.)*
- **M2 — X8 elevon SDF.** Add elevon control-surface joints + a reusable
  actuator map to the study X8 model; validate with `gz sdf -k`.
- **M3 — Bridge fixed-wing mode.** A `NINJAPILOT_VEHICLE=fixedwing` path in
  the bridge: fixed-wing actuator mapping + airspeed injection + X8 model.
- **M4 — Cruise hold.** Fly a straight-and-level leg; the FC holds airspeed +
  altitude on NTNU aero. First real milestone.
- **M5 — Crossing mission.** Full KW->Cuba waypoints, calm, DebugLog captured,
  energy computed, compared to the oracle.
- **M6 — Wind.** ESE trade / NW front crossings — the cases the old pilot
  could never fly.

## Where things live

- Bridge + FC config changes: the **NinjaPilot-15.02.ninja** master tree
  (`ground/gazebo_bridge/`, `ground/pyuavtalk/`).
- Study-facing: the X8 fixed-wing model, the crossing mission, and the energy
  analysis of the FC flight go in THIS repo and feed §8.

## The one rule carried over from NinjaPilot's CLAUDE.md

Every run is judged on THREE logs — the FC DebugLog (what it believed), the
bridge log (ground truth), the Gazebo server log (physics) — never one.
Disagreement between them is the diagnosis.
