#!/usr/bin/env python3
"""Fixed-wing (X8 flying-wing) FC config for simposix, over UAVTalk/UDP.

The quad bridge (flight_config.py) relies on the firmware's DEFAULT
AirframeType=QuadX plus a quad MixerSettings. A flying wing needs the airframe
type set explicitly to FixedWingElevon, an elevon mixer, and the fixed-wing
path-follower settings (the VTOL follower is what runs by default).

Mixer values are the canonical setupElevon() preset from the GCS
(vehicleconfigurationhelper.cpp): percent -> +-127 via round(pct*127/100),
vector order [ThrottleCurve1, ThrottleCurve2, Roll, Pitch, Yaw].

  M1 (this script, --verify): confirm simposix accepts the fixed-wing airframe
  type + elevon mixer + FW follower settings, and report the alarm picture.
  It does NOT fly - sensor injection + ActuatorSettings endpoints + the launch
  are the bridge's job (see sitl/DESIGN.md M2..M6). Run against a live FC:

      ./build/fw_simposix/fw_simposix.elf &
      python3 fixedwing_config.py --verify
"""
import argparse
import sys

import uavtalk
from uavtalk_client import UdpTransport, UAVTalkClient, default_xml_dir
from flight_config import resolve_enum_values


def system_settings_fixedwing():
    # Only the airframe type matters here; VehicleName/ThrustControl keep
    # their defaults. Whole-object write, so nothing else is zeroed that the
    # firmware cares about for a sim (GUIConfigData is GCS bookkeeping).
    return {"AirframeType": "FixedWingElevon"}


# Canonical FixedWingElevon mixer (setupElevon(), vehicleconfigurationhelper.cpp:2029).
# Ch1/Ch2 = elevon servos, Ch3 = throttle motor. Roll is common / pitch
# differential in these vectors; correct roll/pitch needs one servo reversed in
# ActuatorSettings (M3), which this M1 config does not set.
_ELEVON_VECTORS = [
    ("Servo", [0, 0, 127, -127, 0]),   # Mixer1 - elevon 1 (Chan 1)
    ("Servo", [0, 0, 127, 127, 0]),    # Mixer2 - elevon 2 (Chan 2)
    ("Motor", [127, 0, 0, 0, 0]),      # Mixer3 - throttle (Chan 3)
]


def mixer_settings_elevon():
    values = {}
    for i in range(1, 11):
        if i <= len(_ELEVON_VECTORS):
            mtype, vec = _ELEVON_VECTORS[i - 1]
            values["Mixer%dType" % i] = mtype
            values["Mixer%dVector" % i] = vec
        else:
            values["Mixer%dType" % i] = "Disabled"
            values["Mixer%dVector" % i] = [0, 0, 0, 0, 0]
    values["ThrottleCurve1"] = [0, 0.25, 0.5, 0.75, 1]
    values["ThrottleCurve2"] = [0, 0.25, 0.5, 0.75, 1]
    values["MixerValueRoll"] = 50
    values["MixerValuePitch"] = 50
    values["MixerValueYaw"] = 50
    values["MaxAccel"] = 1000.0
    values["FeedForward"] = 0.0
    values["AccelTime"] = 0.0
    values["DecelTime"] = 0.0
    values["Curve2Source"] = "Throttle"
    return values


def fw_pathfollower_settings():
    # Defaults bracket the X8's ~12-14 m/s cruise (Min 10 / Max 20). Kept
    # minimal here; the crossing mission tunes cruise to the study's vtas.
    return {
        "HorizontalVelMin": 10.0,
        "HorizontalVelMax": 20.0,
        "VerticalVelMax": 10.0,
    }


def actuator_settings_fixedwing():
    # THE M3->M4 sign fix. The FixedWingElevon mixer puts PITCH on the DIFFERENTIAL of
    # the two channels and ROLL on their COMMON part (Mixer1 = Roll - Pitch, Mixer2 =
    # Roll + Pitch). But M2.5 proved the Gazebo model is the MIRROR of that: a SYMMETRIC
    # servo step is pitch, a DIFFERENTIAL step is roll. Map Ch1->servo_0, Ch2->servo_1
    # straight and pitch/roll SWAP. Reversing exactly one servo (servo_1, ChannelMax <
    # ChannelMin) realigns them: a pure-pitch command then drives both servos the SAME
    # way (-> Gazebo pitch) and a pure-roll command drives them OPPOSITE (-> Gazebo roll).
    # Full derivation in DESIGN.md "M4". Whole-object write, so every channel is set.
    n = 12
    cmin = [1000] * n; cneu = [1000] * n; cmax = [1000] * n
    cmin[0], cneu[0], cmax[0] = 1000, 1500, 2000   # servo_0 (elevon 1): normal
    cmin[1], cneu[1], cmax[1] = 2000, 1500, 1000   # servo_1 (elevon 2): REVERSED
    cmin[2], cneu[2], cmax[2] = 1000, 1000, 2000   # throttle motor: idle at min
    return {
        "ChannelMin": cmin, "ChannelNeutral": cneu, "ChannelMax": cmax,
        "ChannelType": ["PWM"] * n,
        "ChannelAddr": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        "BankMode": ["PWM"] * 6, "BankUpdateFreq": [50] * 6,
        "MotorsSpinWhileArmed": "TRUE",
    }


def airspeed_settings_fixedwing():
    # No airspeed sensor in the sim. GroundSpeedBasedWindEstimation lets the Airspeed
    # module derive airspeed from the GPS velocity the bridge already injects, so the
    # fixedwingflycontroller gets a live AirspeedState with no new bridge plumbing.
    return {"AirspeedSensorType": "GroundSpeedBasedWindEstimation"}


CONFIG = [
    ("SystemSettings", system_settings_fixedwing),
    ("MixerSettings", mixer_settings_elevon),
    ("ActuatorSettings", actuator_settings_fixedwing),
    ("AirspeedSettings", airspeed_settings_fixedwing),
    ("FixedWingPathFollowerSettings", fw_pathfollower_settings),
]

_ALARM_NAMES = [
    "SystemConfiguration", "BootFault", "OutOfMemory", "StackOverflow", "CPUOverload",
    "EventSystem", "Telemetry", "Receiver", "ManualControl", "Actuator", "Attitude",
    "Sensors", "Magnetometer", "Airspeed", "Stabilization", "Guidance", "PathPlan",
    "Battery", "FlightTime", "I2C", "GPS",
]


def apply(host, port, verify):
    db = uavtalk.UAVObjectDB(default_xml_dir())
    client = UAVTalkClient(UdpTransport(host, port), db)
    seen = {}

    def on_object(objdef, inst_id, decoded):
        seen[objdef.name] = decoded

    def on_connected():
        for name, builder in CONFIG:
            vals = resolve_enum_values(db[name], builder())
            client.send_object(name, vals, msg_type=uavtalk.TYPE_OBJ_ACK)
            print("[send] %s <- %s" % (name, builder()))
        # ask for the readbacks
        for name, _ in CONFIG:
            client.request_object(name)
        client.request_object("SystemAlarms")

    print("Fixed-wing config -> %s:%d" % (host, port))
    client.run(duration=4.0, on_object=on_object, on_connected=on_connected)

    if not verify:
        return 0
    ok = True
    ss = seen.get("SystemSettings")
    if ss and str(ss.get("AirframeType")) in ("FixedWingElevon", "1"):
        print("PASS  SystemSettings.AirframeType = FixedWingElevon")
    else:
        print("FAIL  SystemSettings.AirframeType = %s" % (ss and ss.get("AirframeType")))
        ok = False
    mx = seen.get("MixerSettings")
    if mx and str(mx.get("Mixer1Type")) in ("Servo", "3") and str(mx.get("Mixer3Type")) in ("Motor", "2"):
        print("PASS  MixerSettings elevon layout accepted (Mixer1=Servo, Mixer3=Motor)")
    else:
        print("FAIL  MixerSettings not as sent: %s" % (mx and {k: mx.get(k) for k in ("Mixer1Type", "Mixer2Type", "Mixer3Type")}))
        ok = False
    if "FixedWingPathFollowerSettings" in seen:
        print("PASS  FixedWingPathFollowerSettings accepted")
    else:
        print("WARN  FixedWingPathFollowerSettings not echoed back")
    al = seen.get("SystemAlarms")
    if al and "Alarm" in al:
        active = [(n, v) for n, v in zip(_ALARM_NAMES, al["Alarm"]) if str(v) not in ("OK", "Uninitialised", "0", "1")]
        print("INFO  active alarms: %s" % (active or "none above Uninitialised"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=9000)
    ap.add_argument("--verify", action="store_true", help="read back and assert the config stuck")
    args = ap.parse_args()
    return apply(args.host, args.port, args.verify)


if __name__ == "__main__":
    sys.exit(main())
