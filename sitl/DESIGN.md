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

## FC fixed-wing config spec (ready to implement)

All UAVObject writes over pyuavtalk (same path `flight_config.py` uses for the
quad). Percent -> +-127 via `ceil/floor(pct*127/100)`; vector order is
`[ThrottleCurve1, ThrottleCurve2, Roll, Pitch, Yaw]`.

- **`SystemSettings.AirframeType = FixedWingElevon`.**
- **`MixerSettings`** (canonical `setupElevon()`, vehicleconfigurationhelper.cpp:2029):
  - `Mixer1Type=Servo`, `Mixer1Vector=[0,0,127,-127,0]`  (elevon 1, Chan 1)
  - `Mixer2Type=Servo`, `Mixer2Vector=[0,0,127,127,0]`   (elevon 2, Chan 2)
  - `Mixer3Type=Motor`, `Mixer3Vector=[127,0,0,0,0]`     (throttle, Chan 3)
  - `Mixer4..10=Disabled`; `ThrottleCurve1=[0,.25,.5,.75,1]`.
  - Roll is COMMON, pitch DIFFERENTIAL in these vectors; correct roll/pitch
    falls out only with **one elevon servo reversed** via `ActuatorSettings`
    (Chan2 Max<Min). Verify the sign empirically against the Gazebo aero.
- **`ActuatorSettings`**: Chan1/2 = Servo endpoints (Min 1000 / Neutral 1500 /
  Max 2000, Chan2 reversed), Chan3 = Motor (Min=Neutral 1000 / Max 2000),
  `ChannelType` PWM, update rates as the quad uses.
- **`FixedWingPathFollowerSettings`** (defaults bracket the X8's ~12-14 m/s
  cruise): `HorizontalVelMin=10`, `HorizontalVelMax=20` (airspeed envelope),
  `VerticalVelMax=10`, `RollLimit=[-45,0,45]`, `PitchLimit=[-10,5,20]`,
  `AirspeedToPowerCrossFeed=[Kp 0.2, Max 1]`. Tune cruise to the study's vtas.
- **`FixedWingPathFollower` requires `AirspeedState`** (`airspeedstate.h`).
  **RESOLVED without any new bridge plumbing (better than first planned):** set
  `AirspeedSettings.AirspeedSensorType=GroundSpeedBasedWindEstimation` and the
  built-in `Airspeed` module derives airspeed (and a wind estimate) from the GPS
  velocity the bridge ALREADY injects. `fixedwingflycontroller` even states it
  assumes measured airspeed ≈ groundspeed-projection + bias when a direction
  sensor is missing, which is exactly this case. No `AirspeedSensor` topic, no
  Gazebo-relative-wind math in the bridge. In `airspeed_settings_fixedwing()`.

Note: a standalone FC-only mixer bench test is gated by arming (needs OK
alarms = attitude estimator + GPS), so the first *runnable* validation is M3
(bridge in the loop feeding sensors), not a pure-FC test.

### M3 — bridge fixed-wing mode: **DONE (plumbing, M4-pending flight)**

Implemented and verified (not yet flown closed-loop — that is M4):
- **`x8_build.py --sitl`** adds the navsat/magnetometer/air_pressure sensors the
  bridge injects, plus the world geodetic origin (Key West 24.5551,-81.78) and the
  Straits magnetic field. Gated: the default (study) SDF is byte-identical. All
  four sensor topics verified publishing live.
- **`gazebo_bridge.py NINJAPILOT_VEHICLE=fixedwing`** binds the X8 (model/world/ns/
  motor-topic/home), maps `ActuatorCommand.Channel[0,1]`→`servo_0/servo_1` (Double,
  PWM→±0.53 rad about 1500 us) and `Channel[2]`→throttle motor (sqrt, PWM→thrust
  linear). Default quad path byte-identical (verified). Firmware untouched.
- **`actuator_settings_fixedwing()`** encodes THE sign fix. Chain, start to finish:
  FC mixer → `Ch1 = Roll−Pitch`, `Ch2 = Roll+Pitch` (pitch on the differential, roll
  on the common). Gazebo model (M2.5, measured) → symmetric servo = pitch, differential
  = roll — the MIRROR. A straight Ch→servo map therefore SWAPS pitch and roll. Reversing
  servo_1 only (`ChannelMax<ChannelMin`) realigns both: a pure-pitch command then moves
  both servos together (→pitch) and a pure-roll command moves them oppositely (→roll).
  This is the whole reason M2.5 had to run before M3's mapping was trusted.

## Progress

### M1 — FC fixed-wing init: **DONE (verified 2026-12-31)**

`ground/pyuavtalk/fixedwing_config.py` (new, in the NinjaPilot tree; uncommitted
WIP) applies the config over UAVTalk/UDP and reads it back. Against a live
simposix:

- **PASS** `SystemSettings.AirframeType = FixedWingElevon` accepted.
- **PASS** elevon `MixerSettings` accepted (Mixer1/2=Servo, Mixer3=Motor); the
  `Actuator` alarm **cleared** (the mixer is now valid — it was Critical under
  the default empty mixer).
- **PASS** `FixedWingPathFollowerSettings` accepted.
- Settings **persist across a simposix reboot** (flashfs is durable).

**Finding — `BootFault: Critical` for fixed wing, and why.** Changing the frame
type raises `BootFault` (REBOOTREQUIRED) via `systemmod.c:checkSettingsUpdatedCb`
(`currentFrameType != bootFrameType`). `GetCurrentFrameType()` reads
`SystemSettings.AirframeType` (sanitycheck.c:334); `bootFrameType` is captured
very early (systemmod.c:204), **before** simposix's persisted settings finish
loading — so boot sees QuadX, then FixedWingElevon loads, and the mismatch trips
BootFault **every boot**, even once FixedWingElevon is persisted. The quad never
hits this (its boot type IS the default QuadX). BootFault ≥ Critical blocks
`okToArm`, **but** the bridge's documented `Arming="Always Armed"` force-arm
bypasses the alarm check, so it is not a flight blocker. M3 options: force-arm
(as the quad bridge does), or pre-seed the flashfs so AirframeType loads before
`bootFrameType` is captured.

### M2 — X8 elevon SDF: **SDF structure DONE (2026-12-31); dynamic sign-check pending**

Implemented in `x8_build.py` as an **opt-in flag** so the default idealized-torque
path (and every committed study flight) is untouched:
- `world_sdf(elevons=True)` / CLI `--elevons` injects two light control-surface
  links (`left_elevon`/`right_elevon`) hinged spanwise to `base_link` via
  `servo_0`/`servo_1` revolute joints (±0.53 rad), each with a
  `JointPositionController` (sub_topic `servo_0`/`servo_1`, p_gain 10), and sets
  `AdvancedLiftDrag` `<num_ctrl_surfaces>2</num_ctrl_surfaces>` with two
  `<control_surface>` blocks.
- Elevon derivatives live in one `ELEVON` dict (seed values from gz-sim8's own
  `advanced_lift_drag_system.sdf` elevon pair). Pitch COMMON (same CL/Cem), roll
  DIFFERENTIAL (`servo_1` negates CY/Cell/Cen).
- **Verified:** `gz sdf -k` → `Valid.` for BOTH `--elevons` (2 joints, 2 control
  surfaces, 2 controllers) and the default (num_ctrl_surfaces=0, no servos). The
  default output is functionally identical to before, so committed flights
  reproduce.

### M2.5 — dynamic sign/authority check: **DONE (verified 2026-12-31)**

Ran the `--elevons` model in a live sim with `base_link` pinned to the world on ONE
axis (a `world`→`base_link` revolute joint) and a 13 m/s headwind for airflow, then
stepped the servos and read the rotation off `/x8/odom` (harness
`sitl/m25_signcheck.py`, kept for reproduction). Result — the control surfaces are
correct and **cleanly axis-separated**:

| step (0.3 rad) | pin axis | Δpitch | Δroll | reading |
|---|---|---|---|---|
| **symmetric** (s0=s1=+) | Y (pitch) | **−22.6°** | 0.00° | pure PITCH, **+servo → nose-down** |
| **differential** (s0=+, s1=−) | X (roll) | 0.00° | **−80°** (pin limit) | pure ROLL, **+diff → −roll** |

- **No cross-coupling** — symmetric gave exactly 0 roll, differential exactly 0 pitch.
  The `<direction>`/`<index>` vs joint-sign convention is self-consistent.
- **Authority is ample, not weak** — 0.3 rad symmetric trims 22° of pitch (the seed
  magnitudes worry is disproved). Roll ran to the pin limit because a flying wing has
  no roll stiffness (only `Cellp` damping), as expected.
- **Signs for M3's bridge map (empirical):** to command **nose-up** send a *negative*
  symmetric angle; to command **+roll** send a *negative* differential. The FC mixer
  already outputs pitch-differential / roll-common on Ch1/Ch2 (with Chan2 reversed), so
  M3 maps `ActuatorCommand.Channel[0,1]` → `servo_0/servo_1` and these signs are the
  check M4 confirms in closed loop.

M4 still calibrates deflection *magnitude* against the oracle cruise trim, but the gate
is clear: **the bridge mapping (M3) can now be built on verified control signs.**

#### Original spec (kept for reference)


The X8 model today has **no modeled elevons** — attitude is an idealized
body-torque `EntityWrench` from the throwaway pilot (x8_build.py:205). The
`AdvancedLiftDrag` plugin already carries `<num_ctrl_surfaces>0</num_ctrl_surfaces>`
and natively supports control surfaces. Recipe, from the installed official
example `gz-sim8/.../worlds/advanced_lift_drag_system.sdf` (itself a flying wing
with an elevon pair):

1. Add two revolute joints **`servo_0`** (left elevon) and **`servo_1`** (right)
   on `base_link`, each a light control-surface link hinged at the elevon,
   hinge axis spanwise.
2. In `AdvancedLiftDrag` set `<num_ctrl_surfaces>2</num_ctrl_surfaces>` and two
   `<control_surface>` blocks:
   ```
   <control_surface><name>servo_0</name><index>0</index><direction>1</direction>
     <CD_ctrl/><CY_ctrl/><CL_ctrl/><Cell_ctrl/><Cem_ctrl/><Cen_ctrl/>
   </control_surface>
   ```
   An elevon pair is **symmetric**: same `CL_ctrl`/`Cem_ctrl` (pitch common),
   **opposite** `CY_ctrl`/`Cell_ctrl`/`Cen_ctrl` (roll differential) — exactly
   servo_0/servo_1 in the example. Use the X8 elevon derivatives from
   **Reinhardt ICUAS 2022 / krisgry/x8** (elevator `Cm_δe`, aileron `Cl_δa`);
   the example's values are a reasonable starting pair to calibrate against the
   oracle.
3. Add one `JointPositionController` per servo with a command topic; the bridge
   publishes a deflection angle (rad) to each.
4. **Bridge mapping:** FC `ActuatorCommand.Channel[0..1]` (the FC's MixerSettings
   already did the elevon mix) → servo_0/servo_1 deflection; `Channel[2]` →
   `command/motor_speed` (as now). Retire the `EntityWrench` idealized-torque
   path — the real FC now flies the surfaces.

This keeps the whole energetics chain physical (lift/drag/thrust/mass/wind) and
adds the (small) real elevon trim drag the current model waves away.

## The one rule carried over from NinjaPilot's CLAUDE.md

Every run is judged on THREE logs — the FC DebugLog (what it believed), the
bridge log (ground truth), the Gazebo server log (physics) — never one.
Disagreement between them is the diagnosis.
