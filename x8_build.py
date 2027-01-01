#!/usr/bin/env python3
"""
Generate a parametrized Gazebo (Harmonic/gz-sim8) world+model SDF for the X8.

Aero = NTNU/Gryte Skywalker X8 fed into gz advanced-lift-drag. The plugin forms
induced drag as CL^2/(pi*AR*eff), so (AR=5.88, eff=0.70, CD0=0.0236) reproduces
the oracle polar exactly. Thrust is a MulticopterMotorModel puller with a
force-torque sensor on its joint so thrust (=drag in steady cruise) is MEASURED.

Flying-wing control = 2 elevons (servo_0 left, servo_1 right) via
JointPositionController. elevator = (l+r)/2 (pitch), aileron = (l-r)/2 (roll).
"""
import math
import component_model as _cm      # single source for the external-hardware layout

# ---- Gryte X8 ----
S, B, MAC = 0.75, 2.1, 0.357
AR = B*B/S
CD0, EFF = 0.0236, 0.70
CL0, CLA = 0.0582, 4.0
ALPHA_STALL = 0.26
MOTOR_C = 1.6e-6          # thrust = MOTOR_C * omega^2  (N, omega rad/s)
MAX_OMEGA = 3600.0
REF_MASS = 3.36

# Elevon control-surface derivatives (per rad deflection), used ONLY by
# world_sdf(elevons=True) -- the real-FC SITL path that models articulated
# elevons instead of the idealized body-torque controller. The pair is pitch-
# COMMON (same CL/Cem on both surfaces) and roll-DIFFERENTIAL (CY/Cell/Cen
# opposite): servo_1 negates the roll terms. SEED values from gz-sim8's own
# advanced_lift_drag_system.sdf elevon pair (a flying wing) -- correct signs
# and structure, but area-scaled to that model; M4 CALIBRATES the magnitudes
# against the oracle cruise trim, and the FC->joint sign is fixed in the bridge.
# The default (elevons=False) idealized-torque path is UNCHANGED, so the
# committed study flights are byte-identical.
ELEVON = dict(CD=-0.000059, CY=0.000171, CL=-0.011940,
              Cell=-0.003331, Cem=0.001498, Cen=-0.000057)
# Inertia = the MEASURED bifilar-pendulum tensor J^b from Reinhardt, Gryte,
# Johansen, "Modeling of the Skywalker X8 ... Flight Tests and System ID"
# (ICUAS 2022), eq (15):  J = [[0.335,0,-0.029],[0,0.14,0],[-0.029,0,0.40]]
# (source of truth). Earlier guesses (Iyy 0.30, Izz 0.60) are retired. Attitude
# dynamics only -- steady cruise power = drag*V is inertia-independent, so the
# crossing energy/range results are unchanged.
REF_I   = (0.335, 0.14, 0.40)   # Ixx,Iyy,Izz at REF_MASS
REF_IXZ = -0.029                 # product of inertia (eq 15)

# "Dirty airframe": the externally-mounted hardware (BRS parachute pod, GPS puck,
# service port, antenna, shroud anchors) adds parasite drag the CLEAN wind-tunnel
# CD0 ignores. The component drag-area buildup (excrescence_drag.py) is the SINGLE
# SOURCE OF TRUTH for the extra; pull it here so the SDF can't drift out of sync
# (computed from the corrected layout => dCD0 = +0.0054, +23%). The wind-tunnel
# Oswald e is NOT touched -- excrescence is additive zero-lift drag, not a polar change.
try:
    import excrescence_drag as _ex
    DCD0_DIRTY = round(_ex.buildup()[2], 4)      # = excrescence_drag.py's dCD0
except Exception:
    DCD0_DIRTY = 0.0054                           # fallback: last computed value

# Externally-mounted hardware for the CRUDE box-mode dirty visual. VISUAL ONLY --
# their mass is already inside the lumped DRY/inertia; their DRAG is accounted via
# the CD0 bump above (the aero is the AdvancedLiftDrag plugin, not these meshes).
# Positioned on the AFT deck over the wing root (x<~0), matching the photo and the
# high-fidelity render_model.py placement -- NOT on the nose. For an accurate
# airframe prefer `--mesh-visual assets/x8_airframe.obj` (the real scan); these
# boxes are the dependency-free fallback.
#   kind 'box': size=(sx,sy,sz);  kind 'cyl': radius,length,axis in {'x','y','z'}
#   Layout LOADED from the single source (component_model -> viewer/
#   components_edited.json, the hand-corrected placement on the real scan mesh):
#   the dorsal white object is the BRS recovery parachute (not avionics), with
#   four shroud-line anchors around it. The drag model (excrescence_drag.py) and
#   the figure (render_model.py) read the SAME source, so the three cannot drift.
#   The literal below is only a dependency-free fallback if that file is missing.
_HARDWARE_FALLBACK = [
    dict(name="parachute", kind="box", pose=(-0.116,-0.0023,0.0069),
         size=(0.14,0.075,0.035), rpy=(0.0,0.0,1.5708), color=(0.95,0.95,0.97), label="BRS parachute"),
    dict(name="gps_puck", kind="cyl", pose=(0.1551,0.1177,-0.0019),
         radius=0.028, length=0.018, axis="z", color=(0.04,0.04,0.04), label="GPS puck"),
    dict(name="button", kind="cyl", pose=(0.03,0.1038,-0.0099),
         radius=0.009, length=0.012, axis="z", color=(0.4,0.05,0.05), label="side service port"),
    dict(name="antenna_r", kind="cyl", pose=(0.0878,-0.153,0.0381),
         radius=0.0015, length=0.13, axis="z", color=(0.9,0.9,0.9), label="antenna whip"),
    dict(name="anchor_fl", kind="cyl", pose=(-0.03, 0.09, 0.025),
         radius=0.006, length=0.012, axis="z", color=(0.85,0.65,0.10), label="shroud anchor FL"),
    dict(name="anchor_fr", kind="cyl", pose=(-0.03,-0.09, 0.025),
         radius=0.006, length=0.012, axis="z", color=(0.85,0.65,0.10), label="shroud anchor FR"),
    dict(name="anchor_al", kind="cyl", pose=(-0.21, 0.09, 0.025),
         radius=0.006, length=0.012, axis="z", color=(0.85,0.65,0.10), label="shroud anchor AL"),
    dict(name="anchor_ar", kind="cyl", pose=(-0.21,-0.09, 0.025),
         radius=0.006, length=0.012, axis="z", color=(0.85,0.65,0.10), label="shroud anchor AR"),
]
try:
    HARDWARE = _cm.load()
except (OSError, ValueError):
    HARDWARE = _HARDWARE_FALLBACK

def model_parts(dirty=True):
    """All VISIBLE primitives (airframe + optional hardware), mirroring the SDF
    exactly, for faithful rendering by render_model.py."""
    air = [
        dict(name="wing", kind="box", pose=(0.0,0.0,0.0), size=(0.45,2.1,0.05),
             color=(0.93,0.45,0.13), label="wing (aero body)"),
        dict(name="nose", kind="box", pose=(0.35,0.0,0.0), size=(0.35,0.18,0.10),
             color=(0.82,0.33,0.10), label="nose pod"),
        # PUSHER: the X8 motor/prop is at the AFT end, just behind the trailing
        # edge (real scan TE is x=-0.452), NOT a tractor on the nose. Thrust is
        # still +X (forward) -- that is set by the rotor_joint axis, not this
        # location -- so moving it aft is purely cosmetic (force stays on the
        # X-axis through z=0 => no new pitch moment).
        dict(name="rotor", kind="cyl", pose=(-0.32,0.0,0.0), radius=0.14, length=0.01,
             axis="x", color=(0.10,0.10,0.10), label="pusher prop disc"),
    ]
    return air + (list(HARDWARE) if dirty else [])

def _cyl_rpy(axis):
    return {"z":(0,0,0), "x":(0,1.5708,0), "y":(1.5708,0,0)}[axis]

def hardware_sdf():
    """Emit the HARDWARE list as SDF <visual> blocks (visual-only, no collision)."""
    out=[]
    for p in HARDWARE:
        r,g,b = p["color"]; x,y,z = p["pose"]
        if p["kind"]=="box":
            sx,sy,sz = p["size"]
            geo=f"<box><size>{sx} {sy} {sz}</size></box>"
            rr,pp,yy = p.get("rpy", (0,0,0))
            pose=f"{x} {y} {z} {rr} {pp} {yy}"
        else:
            rr,pp,yy = _cyl_rpy(p["axis"])
            geo=f"<cylinder><radius>{p['radius']}</radius><length>{p['length']}</length></cylinder>"
            pose=f"{x} {y} {z} {rr} {pp} {yy}"
        out.append(f"""    <visual name="{p['name']}"><pose>{pose}</pose><geometry>{geo}</geometry>
      <material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse></material></visual>""")
    return "\n".join(out)

def inertia(mass):
    s = mass/REF_MASS
    return REF_I[0]*s, REF_I[1]*s, REF_I[2]*s, REF_IXZ*s

def airframe_visual(mesh_visual=None):
    """The VISUAL for the airframe: either the two orange boxes (default) or the
    real scan mesh (visual-only -- collision + aero are unchanged). `mesh_visual`
    is a mesh URI (e.g. assets/x8_airframe.obj, resolved via GZ_SIM_RESOURCE_PATH
    or an absolute path); the scan frame (+X nose, +Z up, 2.1 m span) matches the
    base_link frame, so it drops in at pose 0 0 0."""
    if mesh_visual:
        return (f'<visual name="airframe_mesh"><geometry>'
                f'<mesh><uri>{mesh_visual}</uri></mesh></geometry>'
                f'<material><ambient>0.9 0.38 0.12 1</ambient>'
                f'<diffuse>0.95 0.45 0.16 1</diffuse></material></visual>')
    return ('<visual name="wing"><geometry><box><size>0.45 2.1 0.05</size></box></geometry>\n'
            '      <material><ambient>0.93 0.45 0.13 1</ambient><diffuse>0.95 0.5 0.16 1</diffuse></material></visual>\n'
            '    <visual name="nose"><pose>0.35 0 0 0 0 0</pose><geometry><box><size>0.35 0.18 0.1</size></box></geometry>\n'
            '      <material><ambient>0.82 0.33 0.1 1</ambient><diffuse>0.88 0.38 0.12 1</diffuse></material></visual>')

def elevon_blocks(enabled):
    """Articulated-elevon SITL path. Returns (links_and_joints, num_ctrl_surfaces,
    control_surface_xml). When disabled: ("", 0, "") -- the AdvancedLiftDrag plugin
    runs with num_ctrl_surfaces=0 and attitude comes from the idealized body-torque
    controller (the committed study path). When enabled: two light control-surface
    links (left/right_elevon) hinged spanwise to base_link via servo_0/servo_1
    revolute joints, each with a JointPositionController the bridge commands; plus
    two AdvancedLiftDrag <control_surface> blocks. Pitch is COMMON (same CL/Cem),
    roll DIFFERENTIAL (servo_1 negates CY/Cell/Cen). The link poses are cosmetic --
    the plugin reads only the JOINT ANGLE; the aero is applied at base_link."""
    if not enabled:
        return "", 0, ""
    e = ELEVON
    def _servo(name, child, y):
        return f"""
   <link name="{child}"><pose>-0.30 {y} 0 0 0 0</pose>
    <inertial><mass>1e-6</mass><inertia><ixx>1e-6</ixx><iyy>1e-6</iyy><izz>1e-6</izz>
      <ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
    <visual name="v"><geometry><box><size>0.10 0.45 0.01</size></box></geometry>
      <material><ambient>0.2 0.2 0.25 1</ambient></material></visual>
   </link>
   <joint name="{name}" type="revolute"><parent>base_link</parent><child>{child}</child>
    <pose>0.05 0 0 0 0 0</pose>
    <axis><xyz>0 1 0</xyz><limit><lower>-0.53</lower><upper>0.53</upper></limit>
      <dynamics><damping>1.0</damping></dynamics></axis>
    <physics><ode><implicit_spring_damper>1</implicit_spring_damper></ode></physics>
   </joint>
   <plugin filename="gz-sim-joint-position-controller-system" name="gz::sim::systems::JointPositionController">
     <joint_name>{name}</joint_name><sub_topic>{name}</sub_topic>
     <p_gain>10</p_gain><i_gain>0</i_gain><d_gain>0</d_gain></plugin>"""
    links = _servo("servo_0", "left_elevon", 0.55) + _servo("servo_1", "right_elevon", -0.55)
    def _cs(name, idx, sgn):
        return (f"""
     <control_surface><name>{name}</name><index>{idx}</index><direction>1</direction>
       <CD_ctrl>{e['CD']}</CD_ctrl><CY_ctrl>{sgn*e['CY']:.6f}</CY_ctrl><CL_ctrl>{e['CL']}</CL_ctrl>
       <Cell_ctrl>{sgn*e['Cell']:.6f}</Cell_ctrl><Cem_ctrl>{e['Cem']}</Cem_ctrl><Cen_ctrl>{sgn*e['Cen']:.6f}</Cen_ctrl>
     </control_surface>""")
    blocks = _cs("servo_0", 0, +1) + _cs("servo_1", 1, -1)
    return links, 2, blocks

# The comment in the world below describes the default. With elevons=True (SITL) the
# real flight code flies articulated servo_0/servo_1 surfaces instead.
def world_sdf(mass=3.0, wind=(0.0,0.0,0.0), start_alt=300.0,
              start_pitch_deg=0.0, start_yaw_deg=0.0, rtf=1000.0,
              step=0.0025, world_name="x8_straits", dirty=False, extra_cd0=None,
              rho=1.225, mesh_visual=None, eff=EFF, elevons=False, sitl=False, rail=False):
    ixx,iyy,izz,ixz = inertia(mass)
    # Effective zero-lift drag: clean CD0, plus excrescence if the externally
    # mounted hardware is fitted (dirty airframe). extra_cd0 overrides the default.
    d_cd0 = (extra_cd0 if extra_cd0 is not None else (DCD0_DIRTY if dirty else 0.0))
    eff_cd0 = CD0 + d_cd0
    hw_block = ("\n"+hardware_sdf()) if dirty else ""
    af_visual = airframe_visual(mesh_visual)
    elevon_links, n_ctrl, ctrl_surfaces = elevon_blocks(elevons)
    wx,wy,wz = wind
    use_wind = (abs(wx)+abs(wy)+abs(wz)) > 1e-6
    pitch = math.radians(start_pitch_deg); yaw = math.radians(start_yaw_deg)
    wind_block = f"""
    <wind><linear_velocity>{wx} {wy} {wz}</linear_velocity></wind>
    <plugin filename="gz-sim-wind-effects-system" name="gz::sim::systems::WindEffects">
      <horizontal><magnitude><time_for_rise>1</time_for_rise>
        <noise type="gaussian"><mean>0</mean><stddev>0.0</stddev></noise></magnitude>
        <direction><time_for_rise>1</time_for_rise>
        <noise type="gaussian"><mean>0</mean><stddev>0.0</stddev></noise></direction>
      </horizontal>
      <vertical><noise type="gaussian"><mean>0</mean><stddev>0.0</stddev></noise></vertical>
    </plugin>""" if use_wind else ""
    enable_wind = "<enable_wind>true</enable_wind>" if use_wind else ""

    # SITL sensor suite (real-FC path). Gated so the DEFAULT output is byte-identical
    # to the committed study: the oracle-calibration Gazebo flights never see any of
    # this. When sitl=True the model carries the same navsat/magnetometer/air_pressure
    # sensors the gazebo_bridge injects into the FC (IMU is already present above), plus
    # the world geodetic origin (Key West, the crossing's north launch point) and the
    # local magnetic field the bridge derives HomeLocation.Be from. Field is ENU Tesla
    # for the Straits of Florida (~24.5N: decl ~-6deg, incl ~57deg, |B| ~46uT).
    sitl_systems = ("""
  <plugin filename="gz-sim-navsat-system" name="gz::sim::systems::NavSat"/>
  <plugin filename="gz-sim-magnetometer-system" name="gz::sim::systems::Magnetometer"/>
  <plugin filename="gz-sim-air-pressure-system" name="gz::sim::systems::AirPressure"/>""" if sitl else "")
    sitl_geo = ("""
  <spherical_coordinates><surface_model>EARTH_WGS84</surface_model>
    <world_frame_orientation>ENU</world_frame_orientation>
    <latitude_deg>24.5551</latitude_deg><longitude_deg>-81.7800</longitude_deg>
    <elevation>0</elevation><heading_deg>0</heading_deg></spherical_coordinates>
  <magnetic_field>-0.0000026 0.0000249 -0.0000386</magnetic_field>""" if sitl else "")
    sitl_sensors = ("""
    <sensor name="navsat" type="navsat"><always_on>1</always_on><update_rate>10</update_rate>
      <topic>/x8/navsat</topic></sensor>
    <sensor name="magnetometer" type="magnetometer"><always_on>1</always_on><update_rate>100</update_rate>
      <topic>/x8/magnetometer</topic></sensor>
    <sensor name="air_pressure" type="air_pressure"><always_on>1</always_on><update_rate>50</update_rate>
      <air_pressure><reference_altitude>0</reference_altitude></air_pressure>
      <topic>/x8/air_pressure</topic></sensor>""" if sitl else "")

    # SITL launch rail: the real flight controller needs the aircraft still and level
    # while its estimator initialises and while it arms. A static "rail" holds it with
    # a fixed joint; publishing gz.msgs.Empty on /x8/release lets go.
    rail_block = ("""
  <model name="launch_rail"><static>true</static><link name="l"/>
    <plugin filename="gz-sim-detachable-joint-system" name="gz::sim::systems::DetachableJoint">
      <parent_link>l</parent_link><child_model>x8</child_model><child_link>base_link</child_link>
      <detach_topic>/x8/release</detach_topic></plugin>
  </model>""" if rail else "")

    return f"""<?xml version="1.0"?>
<sdf version="1.6">
 <world name="{world_name}">
  <physics name="fast" type="dart">
    <max_step_size>{step}</max_step_size>
    <real_time_factor>{rtf}</real_time_factor>
  </physics>
  <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
  <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
  <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
  <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
  <plugin filename="gz-sim-apply-link-wrench-system" name="gz::sim::systems::ApplyLinkWrench"/>{sitl_systems}{sitl_geo}
  {wind_block}
  <gravity>0 0 -9.81</gravity>
  <light type="directional" name="sun"><direction>-0.5 0.1 -0.9</direction>
    <diffuse>1 1 1 1</diffuse><specular>0.4 0.4 0.4 1</specular><cast_shadows>false</cast_shadows></light>
  <!-- sea is VISUAL ONLY: a collision plane large enough to sit under a long
       leg overflows ODE's AABB integer bounds and aborts. Altitude/ditching is
       tracked numerically in the pilot instead. -->
  <model name="sea"><static>true</static><link name="l">
    <visual name="v"><geometry><plane><normal>0 0 1</normal><size>40000 40000</size></plane></geometry>
      <material><ambient>0.0 0.2 0.35 1</ambient><diffuse>0.0 0.25 0.4 1</diffuse></material></visual>
  </link></model>

  <model name="x8">
   <pose>0 0 {start_alt} 0 {pitch:.5f} {yaw:.5f}</pose>
   <link name="base_link">
    {enable_wind}
    <inertial><mass>{mass}</mass><inertia>
      <ixx>{ixx:.4f}</ixx><iyy>{iyy:.4f}</iyy><izz>{izz:.4f}</izz>
      <ixy>0</ixy><ixz>{ixz:.4f}</ixz><iyz>0</iyz></inertia></inertial>
    <collision name="c"><geometry><box><size>0.6 2.1 0.08</size></box></geometry></collision>
    {af_visual}{hw_block}
    <sensor name="imu" type="imu"><always_on>1</always_on><update_rate>200</update_rate>
      <topic>/x8/imu</topic></sensor>{sitl_sensors}
   </link>

   <!-- PUSHER prop at the center-body trailing edge (x=-0.32; the swept wingtip
        TE reaches x=-0.452). Thrust direction is +X (forward), set by the
        rotor_joint axis below, and the disc stays on the centerline (y=z=0), so
        this position is cosmetic -- dynamically identical to the old pose. -->
   <link name="rotor"><pose>-0.32 0 0 0 1.5708 0</pose>
    <inertial><mass>0.02</mass><inertia><ixx>1e-5</ixx><iyy>1e-5</iyy><izz>1e-5</izz>
      <ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
    <visual name="v"><geometry><cylinder><length>0.01</length><radius>0.14</radius></cylinder></geometry>
      <material><ambient>0.1 0.1 0.1 1</ambient></material></visual>
   </link>
   <joint name="rotor_joint" type="revolute"><parent>base_link</parent><child>rotor</child>
    <axis><xyz>0 0 1</xyz><limit><lower>-1e16</lower><upper>1e16</upper></limit>
      <dynamics><damping>0.0005</damping></dynamics></axis>
   </joint>

   <!-- Attitude is held by an idealized body-torque controller (applied via
        EntityWrench from the pilot), NOT modeled elevons: this is an airframe
        ENERGETICS study, and lift/drag/thrust/mass/wind (what sets range) are
        all physical. Elevon trim drag is negligible for the crossing budget. -->{elevon_links}

   <plugin filename="gz-sim-odometry-publisher-system" name="gz::sim::systems::OdometryPublisher">
     <dimensions>3</dimensions><odom_frame>world</odom_frame><robot_base_frame>base_link</robot_base_frame>
     <odom_publish_frequency>400</odom_publish_frequency><odom_topic>/x8/odom</odom_topic></plugin>

   <plugin filename="gz-sim-advanced-lift-drag-system" name="gz::sim::systems::AdvancedLiftDrag">
     <a0>0.0</a0>
     <CL0>{CL0}</CL0><AR>{AR:.4f}</AR><eff>{eff}</eff><CLa>{CLA}</CLa><CD0>{eff_cd0:.4f}</CD0>
     <Cem0>0.0</Cem0><Cema>-0.40</Cema>
     <CYb>-0.20</CYb><Cellb>-0.04</Cellb><Cenb>0.08</Cenb>
     <CDp>0</CDp><CYp>0</CYp><CLp>0</CLp><Cellp>-0.45</Cellp><Cemp>0</Cemp><Cenp>-0.03</Cenp>
     <CDq>0</CDq><CYq>0</CYq><CLq>6.0</CLq><Cellq>0</Cellq><Cemq>-9.0</Cemq><Cenq>0</Cenq>
     <CDr>0</CDr><CYr>0.2</CYr><CLr>0</CLr><Cellr>0.06</Cellr><Cemr>0</Cemr><Cenr>-0.07</Cenr>
     <alpha_stall>{ALPHA_STALL}</alpha_stall><CLa_stall>-3.85</CLa_stall>
     <CDa_stall>-0.92</CDa_stall><Cema_stall>0</Cema_stall>
     <cp>-0.05 0 0</cp><area>{S}</area><mac>{MAC}</mac><air_density>{rho}</air_density>
     <forward>1 0 0</forward><upward>0 0 1</upward><link_name>base_link</link_name>
     <num_ctrl_surfaces>{n_ctrl}</num_ctrl_surfaces>{ctrl_surfaces}
   </plugin>

   <plugin filename="gz-sim-multicopter-motor-model-system" name="gz::sim::systems::MulticopterMotorModel">
     <jointName>rotor_joint</jointName><linkName>rotor</linkName><turningDirection>ccw</turningDirection>
     <timeConstantUp>0.05</timeConstantUp><timeConstantDown>0.1</timeConstantDown>
     <maxRotVelocity>{MAX_OMEGA}</maxRotVelocity><motorConstant>{MOTOR_C}</motorConstant>
     <momentConstant>0.0001</momentConstant><commandSubTopic>command/motor_speed</commandSubTopic>
     <motorNumber>0</motorNumber><rotorDragCoefficient>0</rotorDragCoefficient>
     <rollingMomentCoefficient>0</rollingMomentCoefficient>
     <rotorVelocitySlowdownSim>1000</rotorVelocitySlowdownSim><motorType>velocity</motorType></plugin>
  </model>{rail_block}
 </world>
</sdf>
"""

if __name__ == "__main__":
    import argparse, sys
    ap = argparse.ArgumentParser()
    ap.add_argument("--mass", type=float, default=3.0)
    ap.add_argument("--wind", default="0,0,0")
    ap.add_argument("--alt", type=float, default=300.0)
    ap.add_argument("--pitch", type=float, default=0.0)
    ap.add_argument("--yaw", type=float, default=0.0)
    ap.add_argument("--rtf", type=float, default=1000.0)
    ap.add_argument("--dirty", action="store_true",
                    help="fit externally-mounted hardware (GPS/FC/antenna/wiring): adds the "
                         "geometry AND +dCD0 excrescence drag (see excrescence_drag.py)")
    ap.add_argument("--extra-cd0", type=float, default=None,
                    help="override the excrescence dCD0 (default %.4f when --dirty)" % DCD0_DIRTY)
    ap.add_argument("--rho", type=float, default=1.225,
                    help="air density (kg/m^3); 1.225=ISA SL, ~1.20=warm winter Straits")
    ap.add_argument("--mesh-visual", default=None, metavar="URI",
                    help="VISUAL ONLY: replace the airframe boxes with a mesh (e.g. "
                         "assets/x8_airframe.obj, the real X8 scan). Collision + aero are "
                         "unchanged, so flights are identical; the URI resolves via "
                         "GZ_SIM_RESOURCE_PATH or an absolute path.")
    ap.add_argument("--eff", type=float, default=EFF,
                    help="Oswald efficiency in the lift-drag plugin (default %.2f; 0.61 = "
                         "the wind-tunnel fit the oracle uses)" % EFF)
    ap.add_argument("--elevons", action="store_true",
                    help="SITL path: model articulated servo_0/servo_1 elevons the real "
                         "flight controller flies (JointPositionController + AdvancedLiftDrag "
                         "control surfaces), instead of the default idealized body-torque "
                         "controller. Only for the real-FC crossing; the committed study "
                         "flights use the default.")
    ap.add_argument("--sitl", action="store_true",
                    help="SITL path: add the navsat/magnetometer/air_pressure sensors the "
                         "gazebo_bridge injects into the real flight controller, plus the "
                         "world geodetic origin and magnetic field. Normally paired with "
                         "--elevons. The committed study flights do NOT use this; the default "
                         "output is byte-identical without it.")
    ap.add_argument("--rail", action="store_true",
                    help="SITL path: hold the aircraft on a static launch rail until "
                         "/x8/release is published (used while the flight controller arms)")
    ap.add_argument("--out", default="/dev/stdout")
    a = ap.parse_args()
    w = tuple(float(x) for x in a.wind.split(","))
    sdf = world_sdf(mass=a.mass, wind=w, start_alt=a.alt,
                    start_pitch_deg=a.pitch, start_yaw_deg=a.yaw, rtf=a.rtf,
                    dirty=a.dirty, extra_cd0=a.extra_cd0, rho=a.rho,
                    mesh_visual=a.mesh_visual, eff=a.eff, elevons=a.elevons, sitl=a.sitl,
                    rail=a.rail)
    with open(a.out, "w") as f:
        f.write(sdf)
    d_cd0 = (a.extra_cd0 if a.extra_cd0 is not None else (DCD0_DIRTY if a.dirty else 0.0))
    sys.stderr.write(f"MOTOR_C={MOTOR_C} AR={AR:.3f} dirty={a.dirty} "
                     f"CD0={CD0+d_cd0:.4f} rho={a.rho} wrote {a.out}\n")
