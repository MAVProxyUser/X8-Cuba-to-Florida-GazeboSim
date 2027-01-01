#!/usr/bin/env python3
"""
Compact sim-time fixed-wing autopilot for the Gazebo X8 (advanced-lift-drag).

Purpose: fly a straight instrumented cruise leg (optionally in wind) and LOG the
steady-state airspeed, ground speed, crab, and required thrust/power so they can
be compared against the point-mass oracle (cross_sim.py). Not the NinjaPilot
firmware -- a purpose-built AP, because the question is airframe feasibility.

State is taken from /x8/odom (Odometry: world pose + BODY-frame twist). Control is
bank-to-turn and holds a ground COURSE (so a crosswind is handled by crabbing,
exactly as the oracle's wind triangle predicts). Timing is driven by the sim
clock in the odom stamps, so behaviour is identical at any real-time factor as
long as the loop keeps up (control is decimated to CTRL_HZ in sim time).

Thrust = MOTOR_C * omega^2 (MulticopterMotorModel velocity mode), so with omega
commanded, thrust is known exactly; in steady level flight thrust == drag.
"""
import sys, os, math, time, csv, argparse
import gz.transport13 as transport
from gz.msgs10.odometry_pb2 import Odometry
from gz.msgs10.actuators_pb2 import Actuators
from gz.msgs10.entity_wrench_pb2 import EntityWrench
from gz.msgs10.entity_pb2 import Entity

MOTOR_C = 1.6e-6
ETA = 0.48            # prop*motor*esc -- MUST match the oracle eta (cross_sim.py, CLAUDE.md)
G = 9.81
REF_MASS = 3.36
REF_I = (0.335, 0.14, 0.40)  # Ixx,Iyy,Izz at REF_MASS -- MUST match x8_build.py (Reinhardt eq 15)
def inertia(m):
    s=m/REF_MASS; return REF_I[0]*s, REF_I[1]*s, REF_I[2]*s

# OPTIONAL fuel engines: --engine turbine|glow (default electric, unchanged).
# --mass is then the take-off weight including --fuel-kg of fuel; fuel flow comes
# from engines.py. As fuel burns, an upward force equal to its weight is added at
# the CG, so the wing has less to carry (inertia stays at its take-off value; it
# does not affect cruise energy). Out of fuel: motor off, glide at best L/D.

def quat_to_euler(w, x, y, z):
    # roll (x), pitch (y), yaw (z) from body-to-world quaternion
    sinr = 2*(w*x + y*z); cosr = 1-2*(x*x+y*y)
    roll = math.atan2(sinr, cosr)
    sinp = 2*(w*y - z*x)
    pitch = math.asin(max(-1, min(1, sinp)))
    siny = 2*(w*z + x*y); cosy = 1-2*(y*y+z*z)
    yaw = math.atan2(siny, cosy)
    return roll, pitch, yaw

def Rwb(w, x, y, z):
    # world<-body rotation matrix rows (to rotate body vec into world)
    return [
      [1-2*(y*y+z*z), 2*(x*y-w*z),   2*(x*z+w*y)],
      [2*(x*y+w*z),   1-2*(x*x+z*z), 2*(y*z-w*x)],
      [2*(x*z-w*y),   2*(y*z+w*x),   1-2*(x*x+y*y)],
    ]
def matvec(M,v): return [sum(M[i][j]*v[j] for j in range(3)) for i in range(3)]

class PI:
    def __init__(s,kp,ki,lo,hi,i0=0.0): s.kp,s.ki,s.lo,s.hi,s.i=kp,ki,lo,hi,i0
    def step(s,e,dt):
        s.i += e*dt
        u = s.kp*e + s.ki*s.i
        if u>s.hi: u=s.hi; s.i-=e*dt
        if u<s.lo: u=s.lo; s.i-=e*dt
        return u

class Pilot:
    def __init__(s, args):
        s.a=args
        s.node=transport.Node()
        s.mpub=s.node.advertise(f"/{args.ns}/command/motor_speed", Actuators)
        # one-shot wrench: applies for a single physics step then expires, so we
        # republish it EVERY odom callback (odom runs at physics rate). This
        # avoids both the accumulation of the persistent topic and the clear/set
        # race that cancelled it -- verified with the --probe mode.
        s.wpub=s.node.advertise(f"/world/{args.world}/wrench", EntityWrench)
        s.Ixx,s.Iyy,s.Izz = inertia(args.mass)
        # wind in sim-world frame (course = +x). headwind = -x, cross to +y.
        s.wind=[args.wind_x, args.wind_y, 0.0]
        # controllers
        s.spd=PI(35.0, 5.0, -1400.0, 1400.0, i0=0.0)   # Va->omega CORRECTION about FF
        s.last_t=None; s.last_ctrl=-1e9
        s.omega_cmd=800.0; s.Mb_cmd=[0.0,0.0,0.0]; s.Fb_cmd=[0.0,0.0,0.0]  # actuation targets
        s.phase="LAUNCH"; s.z_cmd=None; s.t0=None
        s.rows=[]; s.e_wh=0.0; s.n=0
        s.cruise_samples=[]
        s.eng=None; s.burned=0.0; s.flameout=False; s.marks={}; s.last_v_update=-1e9
        s.pos=(0.0,0.0)
        if args.engine!="electric":
            import engines, cross_sim
            s.cs=cross_sim
            kw={}
            if args.engine=="glow":
                if args.glow_bsfc: kw["bsfc"]=args.glow_bsfc
                if args.glow_idle is not None: kw["idle_ml"]=args.glow_idle
            s.eng=engines.make(args.engine, **kw)
            s.burned=s.eng.takeoff_kg                    # same allowance as the point-mass flights
            s.glide=PI(0.02, 0.002, -0.17, 0.17)
        os.makedirs(os.path.dirname(args.csv), exist_ok=True)
        s.done=False; s.result="?"
        s.node.subscribe(Odometry, f"/{args.ns}/odom", s.on_odom)

    def m_now(s):
        return s.a.mass - s.burned           # electric: burned stays 0

    def drag_level(s, V, m):
        # level-flight drag from the drag polar (same constants as the oracle)
        V=max(V,8.0)
        CL=m*G/(0.5*1.225*V*V*0.75)
        k=1.0/(math.pi*s.a.e*5.88)
        CD=0.0236 + k*CL*CL
        return 0.5*1.225*V*V*0.75*CD
    def omega_ff(s, V, m):
        return min(3600.0, math.sqrt(max(s.drag_level(V,m),0.1)/MOTOR_C))

    def send(s, omega, Mb, R, Fb=(0.0,0.0,0.0)):
        m=Actuators(); m.velocity.append(max(0.0,min(3600.0,omega))); s.mpub.publish(m)
        # body torque Mb (+ optional body force Fb) -> world (one-shot wrench)
        Mw=matvec(R, Mb); Fw=matvec(R, list(Fb))
        w=EntityWrench(); w.entity.name=s.a.ns; w.entity.type=w.entity.MODEL
        w.wrench.torque.x, w.wrench.torque.y, w.wrench.torque.z = Mw
        w.wrench.force.x,  w.wrench.force.y,  w.wrench.force.z  = Fw
        s.wpub.publish(w)

    def on_odom(s, msg):
        if s.done: return
        t = msg.header.stamp.sec + msg.header.stamp.nsec*1e-9
        if s.t0 is None: s.t0=t
        t_rel=t-s.t0
        p=msg.pose.position; q=msg.pose.orientation
        vb=msg.twist.linear          # body-frame velocity
        wb=msg.twist.angular
        # Attitude derived DIRECTLY from R (body->world), so pitch/roll/yaw are
        # guaranteed consistent with the frame used for forces/torques. (The old
        # quat_to_euler pitch was sign-flipped vs the true nose elevation.)
        R=Rwb(q.w,q.x,q.y,q.z)
        pitch = math.asin(max(-1.0,min(1.0, R[2][0])))   # + = nose up
        roll  = math.atan2(R[2][1], R[2][2])             # + = right wing down
        yaw   = math.atan2(R[1][0], R[0][0])             # heading, +x = 0
        vw = matvec(R,[vb.x,vb.y,vb.z])      # world velocity
        # airspeed (world) = ground velocity - wind
        va_w=[vw[0]-s.wind[0], vw[1]-s.wind[1], vw[2]-s.wind[2]]
        Va=math.sqrt(sum(c*c for c in va_w))
        # guard against garbage first samples / NaN: hold benign, don't react
        if (not math.isfinite(Va)) or Va>120 or (not math.isfinite(p.z)):
            m=Actuators(); m.velocity.append(1500.0); s.mpub.publish(m)
            return
        Vg=math.sqrt(vw[0]**2+vw[1]**2)
        gcourse=math.atan2(vw[1],vw[0])       # ground track angle
        crab=math.degrees(yaw-gcourse)
        # angle of attack from AIR velocity in body frame (R^T * va_world)
        vab=[R[0][0]*va_w[0]+R[1][0]*va_w[1]+R[2][0]*va_w[2],
             R[0][1]*va_w[0]+R[1][1]*va_w[1]+R[2][1]*va_w[2],
             R[0][2]*va_w[0]+R[1][2]*va_w[1]+R[2][2]*va_w[2]]
        alpha_meas = math.atan2(-vab[2], max(vab[0],0.5))   # +alpha = nose above airflow
        # --- Recompute control TARGETS at CTRL_HZ (sim time) for RTF-independent
        #     behaviour; ACTUATE every callback (below) so the one-shot wrench is
        #     refreshed each physics step. ---
        is_tick = (s.last_ctrl < -1e8) or (t - s.last_ctrl >= 1.0/s.a.ctrl_hz)
        if is_tick:
            dt = t - s.last_ctrl if s.last_ctrl>-1e8 else 1.0/s.a.ctrl_hz
            dt = max(1e-3, min(0.1, dt)); s.last_ctrl=t

            if s.eng and not s.flameout and t - s.last_v_update >= 30.0:
                best = s.eng.best_range_speed(s.m_now())     # re-trim speed as fuel burns
                if best: s.a.vtas = max(best[0], 1.35*s.cs.vstall(s.m_now()))  # clear of the stall guard
                s.last_v_update = t
            if s.a.probe:
                s.Mb_cmd=[s.a.probe_mx, s.a.probe_my, s.a.probe_mz]; s.omega_cmd=0.0
            else:
                climb = vw[2]
                if s.phase=="LAUNCH":
                    # catapult: a brief forward BODY FORCE brings it to flying
                    # speed in ~1s (like a bungee/hand launch), so it never
                    # lingers slow and never builds the downward velocity that a
                    # slow level-thrust accel does (which then stalls at handoff).
                    s.omega_cmd = s.omega_ff(s.a.vtas, s.a.mass)
                    s.Fb_cmd = [s.a.launch_force, 0.0, 0.0]
                    # hold the CRUISE trim pitch (not 0): this airframe's natural
                    # trim is alpha=0, which does not sustain lift, so a pitch-0
                    # launch mushes nose-down. Matching the cruise trim makes the
                    # hand-off seamless.
                    pitch_cmd = math.radians(s.a.alpha_trim); roll_cmd = 0.0; fast = False
                    # Transition to FLY once near cruise speed OR after a short
                    # catapult window (in a headwind Va can plateau below the
                    # threshold; letting the cruise TECS finish the acceleration
                    # avoids getting stuck in LAUNCH forever, wings-level).
                    if Va >= 0.8*s.a.vtas or t_rel > 1.8:
                        s.phase="FLY"; s.Fb_cmd=[0.0,0.0,0.0]
                        s.z_cmd = s.a.cruise_alt if s.a.cruise_alt>0 else p.z
                elif math.isfinite(s.a.trim_pitch_deg):
                    # TRIM mode: fixed pitch, wings level. With --motor-off it is a
                    # pure unpowered glide: the steady glide angle gives the drag
                    # polar directly (D = W*sin|gamma|, L = W*cos gamma), from
                    # reliable kinematics only (Va, vz) -- no attitude/alpha needed.
                    s.Fb_cmd=[0.0,0.0,0.0]
                    if s.a.motor_off:
                        s.omega_cmd = 0.0
                    else:
                        omega = s.omega_ff(s.a.vtas, s.a.mass) + s.spd.step(s.a.vtas - Va, dt)
                        s.omega_cmd = max(800.0, min(3600.0, omega))
                    pitch_cmd = math.radians(s.a.trim_pitch_deg); roll_cmd=0.0; fast=False
                elif s.flameout:
                    # dead-stick: hold the best-L/D airspeed with pitch, keep course
                    s.Fb_cmd=[0.0,0.0,0.0]; s.omega_cmd=0.0
                    v_glide=math.sqrt(2.0*s.m_now()*G/(1.225*0.75*math.sqrt(0.0236*math.pi*s.a.e*5.88)))
                    pitch_cmd=math.radians(-1.5) + s.glide.step(Va - v_glide, dt)
                    lerr = math.atan2(math.sin(gcourse), math.cos(gcourse))
                    roll_cmd = max(math.radians(-22), min(math.radians(22), s.a.kp_crs*lerr))
                    fast = True
                else:
                    # CRUISE (minimal TECS): THROTTLE supplies level drag + climb
                    # power; PITCH commands the climb angle at a fixed trim alpha,
                    # hard alpha-limited so a nose-up demand can never stall it.
                    s.Fb_cmd=[0.0,0.0,0.0]
                    W=s.m_now()*G
                    # stall speed for this mass (CLmax ~ 1.0): below ~1.3x of it, or
                    # at a clearly post-stall measured AoA, run the recovery below.
                    v_stall = math.sqrt(2.0*W/(1.225*0.75*1.0))   # S=0.75, CLmax~1.0
                    if Va < 1.3*v_stall or alpha_meas > math.radians(s.a.alpha_max+4):
                        # stall / deep-stall recovery: FIREWALL throttle and pitch
                        # DOWN to drop alpha below stall and build airspeed (nosing
                        # UP in a deep stall just holds the high-alpha mush). Plenty
                        # of altitude here (cruise ~300 m); recover then resume.
                        s.omega_cmd = 3600.0
                        pitch_cmd = math.radians(-12.0); roll_cmd = 0.0; fast = False
                    else:
                        z_err = s.z_cmd - p.z
                        climb_cmd = max(-3.0, min(3.0, s.a.kp_alt*z_err))   # m/s desired
                        thr = s.drag_level(s.a.vtas, s.m_now()) + W*climb_cmd/max(Va,8.0)
                        omega = math.sqrt(max(thr,0.1)/MOTOR_C) + s.spd.step(s.a.vtas - Va, dt)
                        s.omega_cmd = max(800.0, min(3600.0, omega))
                        gamma_cmd = math.asin(max(-0.35,min(0.35, climb_cmd/max(Va,8.0))))
                        pitch_cmd = gamma_cmd + math.radians(s.a.alpha_trim)
                        # stall guard from MEASURED AoA (body-frame velocity, clean):
                        # if alpha exceeds the cap, pull the pitch command down by the excess
                        aexcess = alpha_meas - math.radians(s.a.alpha_max)
                        if aexcess > 0: pitch_cmd = min(pitch_cmd, pitch - aexcess)
                    pitch_cmd = max(math.radians(-12), min(math.radians(15), pitch_cmd))
                    # hold wings DEAD LEVEL until there is real airspeed; only then
                    # chase ground course. Banking on heading error at near-zero
                    # airspeed spirals the heading around (can swap the plane end-for-end).
                    fast = Vg > 0.6*s.a.vtas
                    if fast:
                        # FLU frame: +roll (right bank) turns RIGHT -> ground course
                        # DECREASES, so to drive course->0 the bank has the SAME sign
                        # as the course error (= gcourse, since target track is +x/0).
                        lerr = math.atan2(math.sin(gcourse), math.cos(gcourse))
                        roll_cmd = max(math.radians(-22), min(math.radians(22), s.a.kp_crs*lerr))
                    else:
                        roll_cmd = 0.0
                # ---- inner loops: PD attitude -> angular accel -> torque = I*accel
                a_roll  = s.a.kp_roll *(roll_cmd  - roll ) - s.a.kd_roll *wb.x
                # body frame is FLU (y-axis LEFT) so wb.y = -d(pitch)/dt; the pitch
                # damping term is therefore +kd*wb.y, not -kd*wb.y (that sign was
                # anti-damping and caused the growing pitch oscillation / tumble)
                a_pitch = s.a.kp_pitch*(pitch_cmd - pitch) + s.a.kd_pitch*wb.y
                # +roll turns right = nose toward -y = yaw rate NEGATIVE in this frame
                if fast:
                    r_cmd = -G*math.tan(max(-0.6,min(0.6,roll)))/max(Va,5.0)   # coordinated turn
                elif s.phase=="LAUNCH":
                    # hold the nose on course (+x) during the catapult so the body
                    # force accelerates the right way and the wing doesn't
                    # weathervane off into a crosswind. +wb.z = nose LEFT, so to
                    # drive yaw->0 the commanded yaw rate is -k*yaw_err.
                    yaw_err = math.atan2(math.sin(yaw), math.cos(yaw))
                    r_cmd = max(-1.0, min(1.0, -1.5*yaw_err))
                else:
                    r_cmd = 0.0
                a_yaw   = s.a.kp_yaw*(r_cmd - wb.z)
                TMAX=s.a.tmax
                s.Mb_cmd=[max(-TMAX,min(TMAX, s.a.sgn_roll *s.Ixx*a_roll)),
                          max(-TMAX,min(TMAX, s.a.sgn_pitch*s.Iyy*a_pitch)),
                          max(-TMAX,min(TMAX, s.a.sgn_yaw  *s.Izz*a_yaw))]

            # ---- logging + termination on the control tick ----
            s.pos=(p.x, t_rel)
            mdot = 0.0
            if s.eng and not s.flameout:
                T_av = s.eng.max_thrust(Va)
                T_cmd = min(MOTOR_C*s.omega_cmd**2, T_av)
                s.omega_cmd = math.sqrt(max(T_cmd,0.0)/MOTOR_C)
                mdot = s.eng.fuel_kgps(T_cmd, Va)
                if mdot is None: mdot = s.eng.fuel_kgps(0.999*T_av, Va)
                s.burned += mdot*dt
                if "reserve" not in s.marks and s.burned >= s.a.fuel_kg*(1.0-0.2):
                    s.marks["reserve"]=(p.x, t_rel)
                if s.burned >= s.a.fuel_kg:
                    s.burned = s.a.fuel_kg; s.flameout=True; s.omega_cmd=0.0
                    s.marks["flameout"]=(p.x, t_rel)
            thrust = MOTOR_C*s.omega_cmd*s.omega_cmd
            if s.eng:
                P = mdot*s.eng.lhv_mj*1e6                # chemical (fuel) power, W
            else:
                P = thrust*max(Va,0.1)/s.a.eta
            s.e_wh += P*dt/3600.0; s.n+=1
            if (not s.a.probe) and t_rel>s.a.settle and not s.flameout:
                extra = ()
                if s.eng:
                    CL=s.m_now()*G/(0.5*1.225*Va*Va*0.75)
                    D_oracle=0.5*1.225*Va*Va*0.75*(0.0236+CL*CL/(math.pi*0.61*5.88))
                    extra=(mdot/s.eng.fuel_rho*6e4, D_oracle)
                s.cruise_samples.append((Va,Vg,thrust,P,crab,math.degrees(pitch),p.z)+extra)
            # decimate CSV rows on long (full-crossing) runs to keep the file sane
            if s.n % s.a.log_decim == 0:
                s.rows.append([round(t_rel,3),round(p.x,1),round(p.y,1),round(p.z,2),
                           round(Va,3),round(Vg,3),round(gcourse*57.3,2),round(yaw*57.3,2),
                           round(crab,2),round(math.degrees(pitch),2),round(math.degrees(roll),2),
                           round(s.omega_cmd,1),round(thrust,3),round(P,1),round(s.e_wh,3)]
                          + ([round(s.a.fuel_kg-s.burned,4), round(mdot/s.eng.fuel_rho*6e4,2)]
                             if s.eng else []))
            if s.n % s.a.print_every == 0:
                if s.a.probe:
                    print(f"[PROBE {t_rel:6.2f}s] wb=({wb.x:+.3f},{wb.y:+.3f},{wb.z:+.3f}) "
                          f"roll={math.degrees(roll):6.1f} pitch={math.degrees(pitch):6.1f} "
                          f"yaw={math.degrees(yaw):6.1f}", flush=True)
                else:
                    print(f"[{t_rel:7.1f}s {s.phase:6}] x={p.x:7.0f} z={p.z:6.1f} vz={vw[2]:+5.1f} Va={Va:5.2f} "
                          f"Vg={Vg:5.2f} a={math.degrees(alpha_meas):4.1f} crab={crab:5.1f} pitch={math.degrees(pitch):5.1f} "
                          f"roll={math.degrees(roll):5.1f} T={thrust:5.2f}N P={P:5.0f}W "
                          f"E={s.e_wh:5.1f}Wh"
                          + (f" fuel={1000*(s.a.fuel_kg-s.burned):.0f}g ({100*(1-s.burned/s.a.fuel_kg):.0f}%)"
                             if s.eng else ""), flush=True)
            # ---- termination ----
            if s.a.probe:
                if t_rel>s.a.timeout: s.result="PROBE_DONE"; s.done=True
            elif p.z < 15:   s.result="DITCHED"; s.done=True
            elif p.x >= s.a.leg_m: s.result="REACHED"; s.done=True
            elif t_rel > s.a.timeout: s.result="TIMEOUT"; s.done=True

        # ---- ACTUATE every callback: refresh one-shot wrench (current attitude)
        #      + motor so torque is continuous at the physics rate ----
        Fb = s.Fb_cmd
        if s.burned:      # weight of burned fuel, pushed back up (world +z, in body axes)
            lift = s.burned*G
            Fb = [s.Fb_cmd[i] + R[2][i]*lift for i in range(3)]
        s.send(s.omega_cmd, s.Mb_cmd, R, Fb)

    def finish(s):
        # one-shot wrenches expire on their own; stop commanding and idle the motor
        try:
            m=Actuators(); m.velocity.append(0.0); s.mpub.publish(m)
        except Exception: pass
        with open(s.a.csv,"w",newline="") as f:
            w=csv.writer(f)
            w.writerow(["t","x","y","z","Va","Vg","gcourse","yaw","crab","pitch","roll","omega","thrust","P","E_Wh"]
                       + (["fuel_kg","ml_min"] if s.eng else []))
            w.writerows(s.rows)
        cs=s.cruise_samples
        summ={}
        if cs:
            import statistics as st
            Va=st.mean(c[0] for c in cs); Vg=st.mean(c[1] for c in cs)
            T=st.mean(c[2] for c in cs);  P=st.mean(c[3] for c in cs)
            crab=st.mean(c[4] for c in cs); pit=st.mean(c[5] for c in cs)
            zspread=max(c[6] for c in cs)-min(c[6] for c in cs)
            summ=dict(Va=Va,Vg=Vg,drag=T,P=P,crab=crab,pitch=pit,z_spread=zspread,n=len(cs))
        if s.eng:
            if cs:
                summ["ml_min"]=sum(c[7] for c in cs)/len(cs)
                summ["drag_oracle"]=sum(c[8] for c in cs)/len(cs)
            for name,(x,t_) in s.marks.items():
                print(f"ENGINE {name:8s}: {x/1000.0:7.1f} km at {t_/60.0:6.1f} min")
            left = s.a.fuel_kg - s.burned
            print(f"ENGINE end     : {s.pos[0]/1000.0:7.1f} km at {s.pos[1]/60.0:6.1f} min  "
                  f"fuel used {s.burned:.3f} kg, left {left:.3f} kg ({100*left/s.a.fuel_kg:.0f}%), "
                  f"{'above' if left >= 0.2*s.a.fuel_kg else 'INSIDE'} the 20% reserve")
        return s.result, summ

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--ns", default="x8")
    ap.add_argument("--world", default="x8_straits")
    ap.add_argument("--mass", type=float, default=3.0)
    ap.add_argument("--vtas", type=float, default=16.0)
    ap.add_argument("--wind-x", type=float, default=0.0)  # +x tailwind, -x headwind
    ap.add_argument("--wind-y", type=float, default=0.0)  # crosswind
    ap.add_argument("--leg-m", type=float, default=8000.0)
    ap.add_argument("--timeout", type=float, default=4000.0)
    ap.add_argument("--settle", type=float, default=60.0)
    ap.add_argument("--ctrl-hz", type=float, default=50.0)
    ap.add_argument("--cruise-alt", type=float, default=-1.0)   # hold this alt (<=0 = capture)
    ap.add_argument("--launch-force", type=float, default=45.0)  # catapult body force (N) to flying speed
    ap.add_argument("--trim-pitch-deg", type=float, default=float('nan'))  # fixed-pitch trim test (NaN=off)
    ap.add_argument("--motor-off", action="store_true")  # trim mode: pure unpowered glide
    ap.add_argument("--kp-alt", type=float, default=0.15)       # alt err (m) -> climb rate (m/s)
    ap.add_argument("--alpha-trim", type=float, default=3.0)    # cruise trim AoA (deg) -> pitch = gamma + alpha_trim
    ap.add_argument("--alpha-max", type=float, default=10.0)    # stall-guard AoA cap (deg)
    ap.add_argument("--kp-crs", type=float, default=0.6)        # course err -> roll cmd
    # attitude PD in angular-accel units (torque = I*accel); wn~5, zeta~0.9
    # high stiffness so torque = I*(kp*err - kd*rate) actually reaches TMAX for a
    # few-degree error (near bang-bang attitude hold); strong rate damping
    ap.add_argument("--kp-pitch", type=float, default=140.0)
    ap.add_argument("--kd-pitch", type=float, default=24.0)
    ap.add_argument("--kp-roll", type=float, default=140.0)
    ap.add_argument("--kd-roll", type=float, default=24.0)
    ap.add_argument("--kp-yaw", type=float, default=40.0)
    ap.add_argument("--tmax", type=float, default=80.0)   # max control torque N*m
    ap.add_argument("--sgn-roll", type=float, default=1.0)
    ap.add_argument("--sgn-pitch", type=float, default=-1.0)  # +my = nose DOWN (probe), so -1 for neg feedback
    ap.add_argument("--sgn-yaw", type=float, default=1.0)
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--probe-mx", type=float, default=0.0)
    ap.add_argument("--probe-my", type=float, default=0.0)
    ap.add_argument("--probe-mz", type=float, default=0.0)
    ap.add_argument("--print-every", type=int, default=100)
    ap.add_argument("--log-decim", type=int, default=1)   # keep every Nth CSV row (long runs)
    ap.add_argument("--eta", type=float, default=ETA)     # prop*motor*esc; 0.48 ~ real X8 (diydrones 113km)
    ap.add_argument("--csv", default="/tmp/x8_run.csv")
    ap.add_argument("--engine", choices=("electric","turbine","glow"), default="electric")
    ap.add_argument("--fuel-kg", type=float, default=0.0)   # fuel engines: kg of fuel, included in --mass
    ap.add_argument("--glow-bsfc", type=float)              # glow: g/kWh of shaft work (default engines.GLOW_BSFC_DEF)
    ap.add_argument("--glow-idle", type=float)              # glow: idle flow ml/min (default engines.GLOW_IDLE_DEF)
    ap.add_argument("--e", type=float, default=0.70)        # Oswald for the throttle feed-forward
    ap.add_argument("--wall-timeout", type=float, default=600.0)
    a=ap.parse_args()
    p=Pilot(a)
    t_start=time.time()
    while not p.done and time.time()-t_start < a.wall_timeout:
        time.sleep(0.05)
    res,summ=p.finish()
    print(f"\nRESULT={res}")
    if summ:
        if "ml_min" in summ:
            print(f"ENGINE cruise fuel {summ['ml_min']:.1f} ml/min; sim thrust {summ['drag']:.2f} N "
                  f"vs oracle polar drag {summ['drag_oracle']:.2f} N")
        print(f"CRUISE(mean over {summ['n']} samples): Va={summ['Va']:.2f} Vg={summ['Vg']:.2f} "
              f"drag={summ['drag']:.2f} N  {'P_fuel' if 'ml_min' in summ else 'P_elec'}={summ['P']:.0f} W  crab={summ['crab']:.1f} deg "
              f"pitch={summ['pitch']:.1f} deg  alt_spread={summ['z_spread']:.1f} m")
    print(f"CSV={a.csv}")

if __name__=="__main__":
    main()
