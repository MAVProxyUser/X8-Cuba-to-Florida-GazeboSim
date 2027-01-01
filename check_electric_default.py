#!/usr/bin/env python3
"""
Regression check: with no --engine flag, the electric study is unchanged by the
optional fuel engines.

  1. cross_sim.py, reachability.py and powertrain.py reproduce the pre-engine
     CSVs byte for byte (except powertrain.py's glow fuel column, corrected on
     purpose to measured engine efficiency);
  2. x8_build.py writes byte-identical world files to the pre-engine revision;
  3. x8_pilot.py, fed identical odometry, publishes byte-identical commands and
     writes a byte-identical CSV and console output (needs the gz Python
     bindings; skipped without them).

Gazebo re-flights themselves are timing-dependent, so (3) is the exact test of
the autopilot.

    python3 check_electric_default.py [--base REV]
"""
import argparse, contextlib, csv, importlib.util, io, math, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_REV = "a519501"          # last commit before the engine option


def run(*cmd, **kw):
    return subprocess.run(cmd, cwd=HERE, check=True, capture_output=True, **kw).stdout


def without(data, column):
    """CSV bytes as rows with one column removed."""
    rows = list(csv.reader(io.StringIO(data.decode())))
    if column not in rows[0]:
        return rows
    i = rows[0].index(column)
    return [r[:i] + r[i + 1:] for r in rows]


def check_outputs():
    ok = True
    for script, files in (("cross_sim.py", ["logs/oracle.csv", "logs/battery.csv"]),
                          ("reachability.py", ["logs/reachability.csv"]),
                          ("powertrain.py", ["logs/powertrain_vs_speed.csv"])):
        run(sys.executable, script)
        for f in files:
            old = run("git", "show", f"{BASE_REV}:{f}")
            with open(os.path.join(HERE, f), "rb") as fh:
                new = fh.read()
            if f.endswith("powertrain_vs_speed.csv"):
                # the glow fuel column was corrected on purpose; all others must match
                same, note = without(old, "g_gmin") == without(new, "g_gmin"), " (all but glow fuel g/min)"
            else:
                same, note = old == new, ""
            ok &= same
            print(f"  {'identical' if same else 'CHANGED  '}  {script} -> {f}{note}")
    return ok


def check_worlds(tmp):
    ok = True
    old = os.path.join(tmp, "x8_build_base.py")
    with open(old, "wb") as f:
        f.write(run("git", "show", f"{BASE_REV}:x8_build.py"))
    env = dict(os.environ, PYTHONPATH=HERE)
    for args in (["--mass", "3.66"], ["--mass", "4.41", "--rtf", "10"],
                 ["--mass", "5.16", "--wind=-1,6,0"], ["--mass", "3.66", "--dirty"]):
        out = []
        for tag, script in (("old", old), ("new", os.path.join(HERE, "x8_build.py"))):
            path = os.path.join(tmp, tag + ".sdf")
            run(sys.executable, script, *args, "--out", path, env=env)
            out.append(open(path, "rb").read())
        ok &= out[0] == out[1]
        print(f"  {'identical' if out[0] == out[1] else 'CHANGED  '}  world {' '.join(args)}")
    return ok


def check_pilot(tmp):
    try:
        import gz.transport13 as transport
        from gz.msgs10.odometry_pb2 import Odometry
    except ImportError:
        print("  skipped    autopilot replay (no gz Python bindings in this interpreter)")
        return True
    sent = []

    class Pub:
        def __init__(s, topic): s.topic = topic
        def publish(s, m): sent.append((s.topic, m.SerializeToString(deterministic=True)))

    class Node:
        cb = None
        def advertise(s, topic, typ): return Pub(topic)
        def subscribe(s, typ, topic, cb): Node.cb = cb

    transport.Node = Node

    def load(path, name):
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def states():
        """Repeatable states: launch, cruise, stall, crosswind, leg end, ditch."""
        rng = random.Random(1)
        t, x = 1.0, 0.0
        for i in range(40000):
            t += 0.01
            phase = i // 8000
            V = [8, 13, 6, 15, 12][phase] + rng.uniform(-1.5, 1.5)
            x += V * 0.01 * (30 if phase == 4 else 1)
            z = 300 + 5 * math.sin(t / 7) - (i - 32000) * 0.05 * (phase == 4)
            r, p, y = rng.uniform(-.3, .3), rng.uniform(-.25, .35), rng.uniform(-.2, .2)
            m = Odometry()
            m.header.stamp.sec, m.header.stamp.nsec = int(t), int((t % 1) * 1e9)
            m.pose.position.x, m.pose.position.y, m.pose.position.z = x, rng.uniform(-5, 5), z
            cr, sr = math.cos(r / 2), math.sin(r / 2)
            cp, sp = math.cos(p / 2), math.sin(p / 2)
            cy, sy = math.cos(y / 2), math.sin(y / 2)
            o = m.pose.orientation
            o.w, o.x = cr*cp*cy + sr*sp*sy, sr*cp*cy - cr*sp*sy
            o.y, o.z = cr*sp*cy + sr*cp*sy, cr*cp*sy - sr*sp*cy
            v = m.twist.linear
            v.x, v.y, v.z = V, rng.uniform(-1, 1), rng.uniform(-2, 2)
            w = m.twist.angular
            w.x, w.y, w.z = [rng.uniform(-.5, .5) for _ in range(3)]
            yield m

    def fly(mod, tag, argv):
        sent.clear()
        csv_path = os.path.join(tmp, tag + ".csv")
        text = io.StringIO()
        base_cls = mod.Pilot

        class Replayed(base_cls):
            def __init__(s, a):
                super().__init__(a)
                for m in states():
                    Node.cb(m)

        mod.Pilot = Replayed
        sys.argv = ["x8_pilot.py", *argv, "--csv", csv_path, "--wall-timeout", "0"]
        with contextlib.redirect_stdout(text):
            mod.main()
        mod.Pilot = base_cls
        return list(sent), open(csv_path, "rb").read(), text.getvalue().replace(csv_path, "CSV")

    old_path = os.path.join(tmp, "x8_pilot_base.py")
    with open(old_path, "wb") as f:
        f.write(run("git", "show", f"{BASE_REV}:x8_pilot.py"))
    old, new = load(old_path, "pilot_base"), load(os.path.join(HERE, "x8_pilot.py"), "pilot_now")
    ok = True
    for n, argv in enumerate((
            ["--mass", "3.66", "--vtas", "12.0", "--leg-m", "3000", "--print-every", "500"],
            ["--mass", "5.16", "--vtas", "14.2", "--leg-m", "150000",
             "--wind-x", "-2.5", "--wind-y", "6", "--log-decim", "10"],
            ["--mass", "4.41", "--vtas", "13.2", "--leg-m", "150000",
             "--motor-off", "--trim-pitch-deg", "2"])):
        a, b = fly(old, f"old{n}", argv), fly(new, f"new{n}", argv)
        same = a == b
        ok &= same
        print(f"  {'identical' if same else 'CHANGED  '}  autopilot replay {n}: "
              f"{len(a[0])} commands, {len(a[1])} CSV bytes")
    return ok


def main():
    global BASE_REV
    ap = argparse.ArgumentParser(description="electric default regression check")
    ap.add_argument("--base", default=BASE_REV)
    BASE_REV = ap.parse_args().base
    print(f"electric default vs {BASE_REV}:")
    with tempfile.TemporaryDirectory() as tmp:
        results = [check_outputs(), check_worlds(tmp), check_pilot(tmp)]
    print("PASS" if all(results) else "FAIL")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
