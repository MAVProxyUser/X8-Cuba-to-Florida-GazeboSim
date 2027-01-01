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
import os
import sys
import xml.etree.ElementTree as ET

import uavtalk
from uavtalk_client import UdpTransport, UAVTalkClient, default_xml_dir
from flight_config import REVOSETTINGS_DEFAULTS, resolve_enum_values


def xml_defaults(name):
    """Every field of a UAVObject at its XML default.

    A UAVTalk write replaces the WHOLE object and pack() sends any field it is
    not given as zero, so a partial dict silently wipes the rest: sending only
    the speed limits of FixedWingPathFollowerSettings also set its update period,
    every gain and the throttle limits to 0."""
    path = os.path.join(default_xml_dir(), name.lower() + ".xml")
    values = {}
    for el in ET.parse(path).getroot().find("object").findall("field"):
        field = el.get("name")
        if el.get("cloneof"):
            values[field] = values[el.get("cloneof")]
            continue
        names = el.get("elementnames")
        if names:
            count = len(names.split(","))
        elif el.find("elementnames") is not None:
            count = len(el.find("elementnames").findall("elementname"))
        else:
            count = int(el.get("elements", "1"))
        default = el.get("defaultvalue", el.get("default"))
        if default is None:
            continue
        items = [v.strip() for v in default.split(",")]
        if el.get("type") == "float":
            items = [float(v) for v in items]
        elif el.get("type") != "enum":
            items = [int(v) for v in items]
        if len(items) == 1:
            items = items * count
        values[field] = items if count > 1 else items[0]
    return values


def system_settings_fixedwing():
    values = xml_defaults("SystemSettings")
    values["AirframeType"] = "FixedWingElevon"
    return values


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
    values = xml_defaults("MixerSettings")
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
    # XML defaults with one setup step every pilot does: ThrustLimit neutral set
    # near cruise throttle. The sim motor gives 20.7 N at full and cruise drag is
    # 4 to 6 N, so the stock neutral of 0.5 starts at double the needed thrust or
    # more. Min 0 lets it glide.
    # Also the stall margins an X8 owner would set: stall is near 9 m/s at 3.66 kg,
    # and the stock 20 deg pitch-up limit held this wing in a deep stall.
    values = xml_defaults("FixedWingPathFollowerSettings")
    values["ThrustLimit"] = [0.0, 0.2, 0.9]        # Min, Neutral, Max
    values["HorizontalVelMin"] = 12.0
    values["HorizontalVelMax"] = 23.0              # X-8 manual: keep within 85 km/h
    values["PitchLimit"] = [-10.0, 5.0, 12.0]      # Min, Neutral, Max
    return values


def stabilization_bank1():
    # What the GCS setup wizard writes for every airframe: the stock defaults.
    # (The bridge otherwise leaves its quadcopter tune in place.)
    return xml_defaults("StabilizationSettingsBank1")


def stabilization_bank_mirror():
    # The volatile mirror the flight code reads until the first mode change.
    # Same values as Bank1 (its own XML lacks some defaults).
    return xml_defaults("StabilizationSettingsBank1")


def actuator_settings_fixedwing():
    # Servo_1 is reversed, as on a real elevon installation, so about neutral the two
    # channels carry Ch1 = roll - pitch and Ch2 = -roll - pitch. The Gazebo joints
    # raise the nose for a positive angle on both, so the bridge sends each joint its
    # own channel negated (sitl/DESIGN.md, "Elevon signs"). Every channel is set:
    # this is a whole-object write.
    n = 12
    values = xml_defaults("ActuatorSettings")
    cmin = [1000] * n; cneu = [1000] * n; cmax = [1000] * n
    cmin[0], cneu[0], cmax[0] = 1000, 1500, 2000   # servo_0 (elevon 1): normal
    cmin[1], cneu[1], cmax[1] = 2000, 1500, 1000   # servo_1 (elevon 2): REVERSED
    cmin[2], cneu[2], cmax[2] = 1000, 1000, 2000   # throttle motor: idle at min
    values.update({
        "ChannelMin": cmin, "ChannelNeutral": cneu, "ChannelMax": cmax,
        "ChannelType": ["PWM"] * n,
        "ChannelAddr": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        "BankMode": ["PWM"] * 6, "BankUpdateFreq": [50] * 6,
        "MotorsSpinWhileArmed": "TRUE",
    })
    return values


def airspeed_settings_fixedwing():
    # "None" keeps the flight code's Airspeed module from writing AirspeedSensor,
    # so the bridge's pitot reading gets through. The module's own GPS-only
    # estimate works only while turning: in straight flight it read 2 m/s in a
    # 48 m/s dive, and the path follower answered with full throttle, nose down.
    values = xml_defaults("AirspeedSettings")
    values["AirspeedSensorType"] = "None"
    return values


def revo_settings_fixedwing():
    # The complementary filter the quad bridge flies. The GPS-aided INS that a
    # real fixed wing would use does not converge in this noiseless sim (reads
    # upside down on the rail) until its noise matrices are tuned.
    values = xml_defaults("RevoSettings")
    values.update(REVOSETTINGS_DEFAULTS)
    values["FusionAlgorithm"] = os.environ.get("NINJAPILOT_FW_FUSION", "Complementary+Mag+GPSOutdoor")
    return values


def attitude_settings_fixedwing():
    # SIMULATION AID, NOT A FLIGHT SETTING. A complementary filter takes the
    # accelerometer for "down", which in a fixed wing's turns and pull-ups it is
    # not: tens of degrees of error in SITL, and a porpoising dive. The simulated
    # gyro has no drift, so the accelerometer correction is switched off after the
    # start-up calibration. A real gyro would drift without it.
    values = xml_defaults("AttitudeSettings")
    values["AccelKp"] = 0.0
    values["AccelKi"] = 0.0
    values["ZeroDuringArming"] = "FALSE"
    return values


CONFIG = [
    ("RevoSettings", revo_settings_fixedwing),
    ("AttitudeSettings", attitude_settings_fixedwing),
    ("SystemSettings", system_settings_fixedwing),
    ("MixerSettings", mixer_settings_elevon),
    ("ActuatorSettings", actuator_settings_fixedwing),
    ("AirspeedSettings", airspeed_settings_fixedwing),
    ("FixedWingPathFollowerSettings", fw_pathfollower_settings),
    ("StabilizationSettingsBank1", stabilization_bank1),
    ("StabilizationBank", stabilization_bank_mirror),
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
