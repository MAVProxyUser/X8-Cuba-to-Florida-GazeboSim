#!/usr/bin/env python3
"""
Single source of truth for the X8's externally-mounted hardware layout.

Loads `viewer/components_edited.json` -- the hand-corrected placement of the
external hardware on the real scan mesh -- and serves it to EVERY consumer so
they can never drift apart again:

  * x8_build.py        -> SDF box/cylinder visuals (the `--dirty` Gazebo model)
  * excrescence_drag.py -> parasite-drag buildup (frontal area per item -> dCD0)
  * render_model.py    -> the OpenSCAD figure (plots/x8_model_dirty.png / .obj)

Edit the layout in the viewer (which writes components_edited.json); every
artifact follows on the next regenerate. Before this module each of the three
kept its OWN hand-coded copy of the hardware and they silently diverged.

Frame: +X nose, +Y port (left), +Z up -- the scan / base_link frame. Poses are
metres, rpy radians, exactly as the viewer stores them. The `rotor` (pusher
prop) is modelled separately as a functional link, so it is excluded by default.
"""
import json, os, math

HERE  = os.path.dirname(os.path.abspath(__file__))
_JSON = os.path.join(HERE, "viewer", "components_edited.json")


def load(include_rotor=False):
    """The hardware components as normalised dicts (pose/size/rpy as tuples)."""
    with open(_JSON) as fh:
        comps = json.load(fh)
    out = []
    for c in comps:
        if not include_rotor and c["name"] == "rotor":
            continue
        d = dict(name=c["name"], kind=c["kind"], pose=tuple(c["pose"]),
                 color=tuple(c["color"]), label=c.get("label", c["name"]))
        if c["kind"] == "box":
            d["size"] = tuple(c["size"])
            d["rpy"]  = tuple(c.get("rpy", (0.0, 0.0, 0.0)))
        else:
            d["radius"] = c["radius"]; d["length"] = c["length"]; d["axis"] = c["axis"]
        out.append(d)
    return out


def frontal_area(c):
    """Frontal area (m^2) projected on the Y-Z plane -- what the +X freestream
    sees. Boxes honour a yaw rotation (rpy[2]); cylinders honour their axis
    (axial-to-flow -> circular face, spanwise/vertical -> crossflow rectangle)."""
    if c["kind"] == "box":
        sx, sy, sz = c["size"]
        yaw = c.get("rpy", (0.0, 0.0, 0.0))[2]
        wy = abs(sx*math.sin(yaw)) + abs(sy*math.cos(yaw))   # Y-extent after yaw
        return wy * sz
    r, L = c["radius"], c["length"]
    if c["axis"] == "x":
        return math.pi * r * r          # axis along flow -> circular frontal face
    return 2.0 * r * L                   # axis spanwise/vertical -> crossflow side


_AXIS_ROT = {"x": "rotate([0,90,0]) ", "y": "rotate([90,0,0]) ", "z": ""}


def scad(c):
    """OpenSCAD snippet (coloured, posed) for one component, for render_model.py."""
    x, y, z = c["pose"]
    col = "color([{:.3f},{:.3f},{:.3f}])".format(*c["color"])
    if c["kind"] == "box":
        rr, pp, yy = [math.degrees(a) for a in c.get("rpy", (0.0, 0.0, 0.0))]
        sx, sy, sz = c["size"]
        return (f'{col} translate([{x:.4f},{y:.4f},{z:.4f}]) '
                f'rotate([{rr:.2f},{pp:.2f},{yy:.2f}]) cube([{sx},{sy},{sz}], center=true);')
    r, L = c["radius"], c["length"]
    return (f'{col} translate([{x:.4f},{y:.4f},{z:.4f}]) {_AXIS_ROT[c["axis"]]}'
            f'cylinder(h={L}, r={r}, center=true, $fn=40);')


if __name__ == "__main__":
    for c in load():
        print(f"{c['name']:<12} {c['kind']:<4} f={frontal_area(c)*1e4:6.2f} cm^2  {c['label']}")
