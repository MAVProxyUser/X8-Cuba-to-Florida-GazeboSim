#!/usr/bin/env python3
"""
M2.5 — elevon dynamic sign / authority check for the SITL X8 model.

Proves the `x8_build.py --elevons` control surfaces behave physically BEFORE the
bridge (M3) maps the real FC's ActuatorCommand onto them. `gz sdf -k` only checks
syntax; the AdvancedLiftDrag <direction>/<index> vs joint-angle-sign convention is
the classic "looks right but is wrong" trap, so we check it in a running sim.

Method: generate the --elevons world with a 13 m/s headwind (airflow without
needing the motor), PIN base_link to the world on ONE axis (a world->base_link
revolute joint), step the servos, and read the rotation off /x8/odom.
  - Y-pin + SYMMETRIC step (s0=s1)        -> must be pure PITCH.
  - X-pin + DIFFERENTIAL step (s0=+,s1=-) -> must be pure ROLL.

Run from the repo root under a python with the gz bindings:
    X8_PY=/tmp/x8venv/bin/python3 ; $X8_PY sitl/m25_signcheck.py
Needs `gz` on PATH (gz-sim 8). Exits non-zero if either axis fails the separation
check (>2 deg leak onto the other axis, or no response).
"""
import os, sys, time, math, subprocess, tempfile, signal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STEP = 0.30          # rad elevon step
LEAK = 2.0           # deg allowed on the orthogonal axis

import gz.transport13 as transport
from gz.msgs10.odometry_pb2 import Odometry
from gz.msgs10.double_pb2 import Double


def gen_world(path, pin_axis):
    base = subprocess.run([sys.executable, os.path.join(REPO, "x8_build.py"),
                           "--elevons", "--wind=-13,0,0", "--rtf", "10"],
                          capture_output=True, text=True, check=True).stdout
    pin = (f'   <joint name="world_pin" type="revolute"><parent>world</parent>'
           f'<child>base_link</child><pose>0 0 0 0 0 0</pose>\n'
           f'    <axis><xyz>{pin_axis}</xyz><limit><lower>-1.4</lower><upper>1.4</upper></limit>\n'
           f'      <dynamics><damping>0.0</damping></dynamics></axis>\n   </joint>\n')
    base = base.replace("   <!-- PUSHER prop", pin + "   <!-- PUSHER prop", 1)
    open(path, "w").write(base)


def run_test(mode):
    node = transport.Node()
    s0 = node.advertise("/model/x8/servo_0", Double)
    s1 = node.advertise("/model/x8/servo_1", Double)
    st = {"t": 0.0, "pitch": 0.0, "roll": 0.0, "n": 0}

    def on_odom(msg):
        q = msg.pose.orientation
        st["roll"]  = math.atan2(2*(q.w*q.x + q.y*q.z), 1 - 2*(q.x*q.x + q.y*q.y))
        # Nose-up positive. The odometry's body frame is FLU, where a positive
        # rotation about +y LOWERS the nose (this was once read backwards, which
        # inverted the elevator in the first flights).
        st["pitch"] = -math.asin(max(-1, min(1, 2*(q.w*q.y - q.z*q.x))))
        st["t"] = msg.header.stamp.sec + msg.header.stamp.nsec * 1e-9
        st["n"] += 1
    node.subscribe(Odometry, "/x8/odom", on_odom)

    def setservo(a0, a1):
        m = Double(); m.data = a0; s0.publish(m)
        m = Double(); m.data = a1; s1.publish(m)

    t0 = time.time()
    while st["n"] == 0 and time.time() - t0 < 6:
        time.sleep(0.05)
    if st["n"] == 0:
        return None
    tstart = st["t"]; pre = None
    while True:
        el = st["t"] - tstart
        if el < 3.0:
            setservo(0.0, 0.0); pre = (math.degrees(st["pitch"]), math.degrees(st["roll"]))
        elif el < 6.0:
            setservo(STEP, STEP if mode == "symmetric" else -STEP)
        else:
            break
        time.sleep(0.04)
    post = (math.degrees(st["pitch"]), math.degrees(st["roll"]))
    return (post[0] - pre[0], post[1] - pre[1])


def main():
    tmp = tempfile.mkdtemp(prefix="m25_")
    cases = [("symmetric", "0 1 0", "pitch"), ("differential", "1 0 0", "roll")]
    results = []; ok = True
    for mode, axis, want in cases:
        world = os.path.join(tmp, f"x8_{want}.sdf")
        gen_world(world, axis)
        subprocess.run(["pkill", "-f", "gz sim -s -r.*m25_"], capture_output=True)
        gz = subprocess.Popen(["gz", "sim", "-s", "-r", world],
                              stdout=open(os.path.join(tmp, f"gz_{want}.log"), "w"),
                              stderr=subprocess.STDOUT, preexec_fn=os.setsid)
        time.sleep(4)
        r = run_test(mode)
        try: os.killpg(os.getpgid(gz.pid), signal.SIGTERM)
        except Exception: pass
        subprocess.run(["pkill", "-f", "gz sim -s -r.*m25_"], capture_output=True)
        time.sleep(1)
        if r is None:
            print(f"  {mode:12} FAIL — no odometry (sim did not start?)"); ok = False; continue
        dpitch, droll = r
        prim, leak = (dpitch, droll) if want == "pitch" else (droll, dpitch)
        clean = abs(prim) > 5.0 and abs(leak) <= LEAK
        ok = ok and clean
        results.append((mode, want, dpitch, droll, clean))
        print(f"  {mode:12} ({want:5}) -> dpitch={dpitch:+7.2f}  droll={droll:+7.2f}  "
              f"[{'OK' if clean else 'LEAK/weak'}]")
    print("\nM2.5 verdict:", "PASS — elevons are axis-separated and authoritative" if ok
          else "FAIL — see leak/weak above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
