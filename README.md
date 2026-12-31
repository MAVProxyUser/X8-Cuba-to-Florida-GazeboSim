# Can a Skywalker X8 cross the Straits of Florida?

**A physics + Gazebo study of a Skywalker X8 flying wing crossing Key West → Cuba (150 km nearest coast → 170 km Havana).**

<a href="https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues"><img src="plots/submit_an_issue.png" alt="Submit a git issue" width="140" align="right"></a>

### See something wrong? Say something.

This is a best‑effort, fully‑sourced physics study — assumptions and all. If a number, a
source, the aerodynamics, or the weather looks off, **[open an issue](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues)**.
Corrections are welcome and make it better.

> **🚧 W.I.P. — Work In Progress.** This study is **actively being revised** in response to
> community suggestions and corrections. Sections are re-run as fixes land, so some figures,
> flight logs, and tables may be **stale at any given moment** — treat the current outputs as
> **provisional, not final**. In particular, the Gazebo flight section (§8) is being re-flown
> on a real flight-controller autopilot (SITL), which will supersede the earlier hand-flown runs.

<br clear="right"/>

> **Short answer — yes, with caveats that matter.** A *calm-air* 150 km crossing is
> real: it was flown **end-to-end in Gazebo** and the energy model is anchored to
> **two pieces of reality — a logged 113 km X8 flight and the NTNU wind-tunnel drag
> polar**. But it is a **reinforced, battery-heavy** build; it is **wind-limited, not
> range-limited**; **right-size the battery to the mission and you carry ~1.1 kg at
> the X8 Pro's normal weight, up to ~1.9 kg at its structural max**; and the **typical
> winter trade wind — and Havana — need Li-ion, not LiPo** (at the honest drag number,
> LiPo now barely crosses even in dead calm).

| | |
|---|---|
| **Distance** | **150 km** (nearest Cuban coast, ~"90 *statute* mi") → **170 km** (Havana, ~"90 *nautical* mi" = 167 km) — both modelled; see [§1a](#1a-how-far-is-it--the-90-miles-question) |
| **Calm crossing (real-world energy)** | AUW **3.66–5.16 kg**, **286–403 Wh** used, **19–42 %** battery left — flown in Gazebo |
| **Cruise** | ~**12–14 m/s** TAS, **L/D ≈ 10.9**, ~**2.9–3.5 h** airborne |
| **Battery to make it** | **Li-ion** crosses calm on **~1.2 kg**; **LiPo needs ~2.8 kg even in calm** and fails in any trade |
| **Which chemistry** | **Li-ion** (~225 Wh/kg pack) is the buyable best; **LiFePO4 is *worse*** (~105, weight-limited); silicon-anode (~400) is the real frontier but allocation-only |
| **Max payload (150 km calm)** | **~1.9 kg** right-sized at the 6 kg max; **~1.1 kg** at the 4.5 kg normal weight — energy & MTOW set it, not the payload rating |
| **The wall** | the **crosswind trade** — worst Oct–May, calmest in summer — not energy |
| **Direction** | ~symmetric; **Cuba→KW easier in the trade**, **KW→Cuba easier behind a cold front** |

Everything below is sourced, and every talking point has the Gazebo video or the
figure that backs it rendered inline. Numbers come from two independent models —
an analytic energy/wind oracle and a full-physics Gazebo flight — both anchored to a
real flight and the wind tunnel; where they differ, the sim runs the *leaner* (more
optimistic) of the two, so the reported figures are the conservative ones.

---

## 1. It's an energy-budget question, not an airframe-spec argument

The usual "can a foam wing fly 90 miles?" debate is framed around airframe specs, but
the physics is an **energy budget**:

> usable battery energy (Wh)  vs.  power-to-cruise × time airborne

and the time airborne is set by the **wind triangle** — in a crosswind you must crab,
so you fly *farther through the air* than the ground distance. Flight dynamics barely
enter; what dominates is the **drag polar** (how much power the wing needs to stay up)
and the **battery energy**. So the whole verdict rests on two things: *the drag polar*
and *the usable Wh*. We nail down both.

## 1a. How far is it? — the "90 miles" question

"90 miles to Cuba" is famously ambiguous, and the ambiguity is a real part of the
energy budget — so the study pins the distance down with actual coordinates
([`distances.py`](distances.py), haversine great-circle):

| measurement | km | n.mi | st.mi |
|---|---|---|---|
| "90 miles" Key West landmark (statute) | 144.8 | 78 | 90 |
| **shortest launch — nearest coast → Key West** | **153.1** | **83** | **95** |
| nearest Cuban coast — study `LEG_COAST` (round) | 150 | 81 | 93 |
| **90 nautical miles** | **166.7** | **90** | 104 |
| Key West → Havana (great-circle) | 169.5 | 92 | 105 |
| Havana — study `LEG_HAVANA` | 170 | 92 | 106 |

**The shortest launch point is *not* Havana.** Havana sits ~45 km *west* of the nearest
Cuban coast, which is exactly why the Havana leg (170 km) is the **long** end of the
bracket, not the short one. The shortest realistic crossing runs from the north-central
Cuban coast near **Playa Jibacoa / Santa Cruz del Norte (23.170°N, 81.830°W)** to the
**Key West Southernmost Point buoy (24.5465°N, 81.7975°W)** — a great-circle of **153 km**
(matching the ~153 km in [issue #1](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues/1);
the study's round `LEG_COAST = 150 km` is ~3 km / 2 % under it). Measured from **Sand Key
Light (24.4536°N, 81.8775°W)** — the southernmost US land here — it drops to ~143 km, i.e.
essentially the 90-*statute*-mile figure. All of these are `haversine` great-circles in
[`distances.py`](distances.py), auditable from the coordinates above.

The famous "90 miles" is **90 *statute* miles = 145 km** to the nearest point of Cuba
(≈ the study's 150 km coast leg); sailors' **"90 *nautical* miles" = 167 km** is
essentially the **Key West → Havana** crossing (haversine 169.5 km ≈ the 170 km Havana
leg). A "measure distance" on Google Maps over water is this same great-circle line (not
a driving route). **The study already models both ends** — 150 km and 170 km — so the
90 nm figure sits inside the bracket.

It is not free distance, though. Minimum energy to cross on the HALF loading (4.41 kg,
calm, 2.2 kg Li-ion = 396 Wh usable):

| distance | Wh to cross | vs 396 usable |
|---|---|---|
| 90 statute mi (145 km) | 335 | clear |
| 150 km (nearest coast) | 347 | clear |
| **90 nautical mi (167 km)** | **385** | **only ~11 Wh spare** |
| 170 km (Havana) | 393 | on the reserve line |

So at the **90-nm / Havana** distance the mid-payload X8 is right at the edge of a
right-sized 2.2 kg Li-ion pack — which is exactly why the verdict (§11) calls for Li-ion,
not LiPo, for anything past the nearest-coast crossing.

This matches the field measurements in [issue #1](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues/1):
the **closest Cuba→Florida crossing measures ~153 km** (≈ the study's 150 km coast leg),
**90 nautical miles = 166 km** is the right reading (not 90 statute), and reaching
**Homestead (~304 km)** or Miami, well up the Florida peninsula, is a different, much
harder question — answered next.

## 1b. Which named towns can it reach? (issue #1)

"Closest point in Florida" is one number; *named* destinations are another. From a Cuban
north-coast launch, the **still-air safe reach** of each configuration (best-range speed,
keeping the 20 % reserve) lands exactly where an energy-limited flying wing should — the
**Keys, not Homestead or Miami** ([`reachability.py`](reachability.py) →
[`logs/reachability.csv`](logs/reachability.csv)):

| configuration | pack (usable Wh) | still-air reach | named towns in reach |
|---|---|---|---|
| **base** — 0 kg payload | 2.2 kg Li-ion (396) | **207 km** | Key West (153), Big Pine Key (174), Marathon (187) |
| **half** — 0.75 kg | 2.2 kg Li-ion (396) | 171 km | Key West (153) |
| **full** — 1.5 kg | 2.2 kg Li-ion (396) | 146 km | — (crosses 153 km only *into the reserve*, §8) |
| MAX Li-ion pack, no payload | AUW 6.0 kg (817) | 261 km | + Islamorada (230), Key Largo (255) |
| Si-anode MAX pack, no payload | AUW 6.0 kg (1453) | **465 km** | + Homestead, Miami |

(Distances are great-circle from the nearest-coast launch point, Playa Jibacoa 23.170°N /
81.830°W, §1a. From Havana every figure is ~15–35 km longer — e.g. Key West 170 km,
Homestead 324 km — which is why the nearest coast, not Havana, is the launch to beat.)

![X8 reachability across the Straits of Florida, OSM basemap with still-air range rings from the Cuban north coast](plots/reachability_map.png)

Named destinations, great-circle from the nearest-coast launch (Playa Jibacoa, §1a):

| destination | km | n.mi | reachable with a real 2.2 kg Li-ion pack? |
|---|---|---|---|
| Key West, FL | 153 | 83 | ✅ base / half |
| Big Pine Key, FL | 174 | 94 | ✅ base (no payload) |
| Marathon, FL | 187 | 101 | ✅ base (no payload) |
| Islamorada → Key Largo, FL | 230–255 | 124–138 | ⚠️ only a max pack, no payload |
| **Homestead / Florida City, FL** | **288–290** | **156–157** | ❌ — Gary's "304 to Homestead"; beyond every Li-ion config |
| Miami, FL | 332 | 180 | ❌ |

**Bottom line:** on a real 2.2 kg Li-ion pack the X8 reaches the **Lower/Middle Keys**
(Key West, Big Pine, and now **Marathon** on the base config — the gain over the earlier
table is purely from launching at the *true* nearest coast, 15 km closer than a
Havana-side launch) — **Homestead and Miami are out of reach**. Homestead would need
roughly **twice** the range: a max-size pack *and* next-gen Si-anode chemistry (465 km) — and
that is the **allocation-locked Amprius frontier**, not a cell you can buy; the one *buyable*
"silicon" 18650 (NanoGraf's M38, 270 Wh/kg datasheet) is only Li-ion-class, so it reaches no
farther than the Li-ion MAX row above (§6b). A
7 m/s headwind roughly **halves** every figure above, so these are optimistic ceilings,
not promises.

## 1c. A public "200-mile" claim — where it lands on these numbers

A widely-shared December 2026 post by Palmer Luckey (Anduril) about *this exact aircraft* —
the bright-orange Skywalker X8 — put its envelope at a **rated ~120 min at "a speed of one
mile per minute"** (≈ 27 m/s), with **"180+ minutes"** reported and a wager that a build
could be rigged for **"over 200 miles"**
([X, 28 Dec 2026](https://x.com/PalmerLuckey/status/2137694340617257270)). Setting the
rhetorical payload example aside and keeping only the flight params, each number has a
place on this study's own anchors:

- **180+ min endurance** — consistent. The logged anchor (§5) is **130 min on ~280 Wh**;
  180+ min is simply a larger pack or a slower cruise. No quarrel there.
- **~1 mile/min cruise (27 m/s)** — that is **~2× the X8's *measured* best-range cruise of
  14.5 m/s** (§5). In still air that speed is well past best-range, so it *shortens* range
  per Wh rather than extending it; carrying that much airspeed pays only when there is a
  headwind to punch through (§9–§11) — and the oracle already flies faster-than-best-range
  when wind demands it.
- **"over 200 miles" (≈ 322 km)** — this is the number that bites, and it lands in the
  **Homestead-to-Miami band** (288–332 km from the nearest coast, §1b; ~324 km to Homestead
  from Havana), i.e. ≈ 200 *statute* miles up the Florida peninsula.
  On this study's still-air reach table that sits **above a maxed-out, no-payload Li-ion
  build (261 km at the 6 kg structural ceiling)** and is cleared only by the **next-gen
  Si-anode pack (465 km)** — the cell this study flags as allocation-limited, *not* a
  hobby-shop part (§6). On buyable Li-ion a sane 2.0 kg pack reaches ~200 km (124 st.mi);
  322 km needs the frontier chemistry.

So the claim and this study do not actually disagree about whether an X8 can *cross* — the
short routes are only ~95–120 st.mi of water (§1a/§1b), well inside even off-the-shelf
Li-ion. They differ on the headline *range*: **"200+ miles" is this study's next-gen-battery
frontier, not today's Li-ion**, and it is a still-air, best-case ceiling — a 7 m/s headwind
roughly halves it (§1b). A genuine 200-mile-range X8 would indeed cross any of these routes
wind-and-all; the physics just pins down what it takes to *build* one.

## 1d. Launch method (issue #1)

The reference aircraft is **catapult-launched** — the photo shows the X8 on a
pneumatic/bungee catapult cradle, the standard way to get a heavily-loaded flying wing to
flying speed off a boat or a short beach. The logged 113 km *Icarus* X8 (§5) used a
**full-auto bungee launch** likewise.

For the energy budget the launch matters only at the margin: the catapult supplies the
initial kinetic energy and a few metres of height, after which the flight is the modelled
level cruise. The oracle already charges a **one-time climb to cruise altitude** up front
(`fly_leg`, ~3–4 Wh), so a catapult — which front-loads that energy mechanically — makes
these numbers *slightly conservative*, not optimistic. The minimal Gazebo pilot does
**not** model the launch transient itself (headwind/crosswind launch dynamics); that
limitation is stated in §12.

## 2. Two independent models (the "never trust one model" rule)

- **The oracle** — [`cross_sim.py`](cross_sim.py): a point-mass energy balance + exact
  wind triangle using the published NTNU/Gryte X8 drag polar. It answers the
  energy/wind frontier *exactly* (no simulation needed for kinematics).
- **Gazebo** — [`x8_build.py`](x8_build.py) + [`x8_pilot.py`](x8_pilot.py): a physical
  X8 flown in **Gazebo Harmonic** (gz-sim8, DART physics, the `AdvancedLiftDrag`
  wing plugin) to **check that the drag polar is real** — the one empirical input the
  verdict depends on — and to fly the crossing end-to-end.

The oracle is anchored to **two independent pieces of reality**: the NTNU **wind-tunnel
drag polar** (§4) and a **logged 113 km flight** (§5, which sets efficiency). Gazebo
independently flies the whole mission and lands within ~12 % — on the *leaner* side,
because the sim idealizes the surfaces (§8). So the sim is the optimistic bound and the
reality-anchored oracle is the figure we report.

## 3. The airframe: what an X8 actually is (and why the spec is slippery)

The Skywalker X8 is a 2.12 m EPO flying wing. Its *published* spec **varies a lot by
variant and vendor** — this is the weakest-sourced part of the whole question, so it
is laid out honestly rather than asserted:

| Variant | Span | Wing area | MTOW | Payload | Source |
|---|---|---|---|---|---|
| Stock EPO (manual) | 2120 mm | — | **3.2 kg** | — | [official manual](https://www.manualslib.com/manual/1036892/Skywalker-X-8.html) |
| Stock kit (retailer) | 2122 mm | 0.80 m² | **3.5 kg** | 1–2 kg | [RobotShop](https://www.robotshop.com/products/sonicmodell-skywalker-x8-2122-flying-wing-drone-fpv-complete-kit) |
| Integrated UAV brochure | 2120 mm | — | **4.2 kg** | up to 2 kg | [brochure](https://www.scribd.com/document/384820559/x8-brochure-pdf) |
| **"X8 Pro" (carbon-reinforced)** | 2120 mm | 0.80 / 1.09 m² | **3.5–4.5 kg normal, 6–8 kg max** | **1.0–2.0 kg** | [UAVModel X8 Pro guide](https://web.archive.org/web/20260409135146/https://www.uavmodel.com/blogs/news/the-ultimate-guide-to-skywalker-x8-pro-upgraded-version-the-best-fixed-wing-uav-for-long-range-missions) |

**Honest flags:**
- **Payload** is rated **1.0–2.0 kg** by the X8 Pro guide; no vendor publishes a precise
  "1.5 kg" number, so we **simulate 1.5 kg as a mid-range, conservative value** (clear of
  the 2.0 kg ceiling) and label it as a choice.
- **The X8 Pro's own weight envelope spans a wide range** — **3.5–4.5 kg normal** takeoff
  weight, **6–8 kg structural max** ([UAVModel X8 Pro guide](https://web.archive.org/web/20260409135146/https://www.uavmodel.com/blogs/news/the-ultimate-guide-to-skywalker-x8-pro-upgraded-version-the-best-fixed-wing-uav-for-long-range-missions)) —
  the *normal* and *max* ratings of one airframe. **All three flown loadings (AUW 3.66 /
  4.41 / 5.16 kg) fall inside the X8 Pro's own envelope** — base and half within normal,
  full within max. The guide's
  recommended power system (4255 KV500‑600, 6S 16–22 Ah Li‑Po/Li‑Ion, 15×10/16×8 folder)
  also matches the propulsion this study assumes.

## 4. The aerodynamics: the research-grade NTNU/Gryte X8 model

The drag polar comes from the peer-reviewed wind-tunnel + system-ID work on *this exact
airframe* at NTNU:

- **Gryte et al., "Aerodynamic Modeling of the Skywalker X8," ICUAS 2018**, DOI
  [10.1109/ICUAS.2018.8453370](https://doi.org/10.1109/ICUAS.2018.8453370) —
  [free PDF](https://folk.ntnu.no/torarnj/icuasX8.pdf). Wind-tunnel CD0 = 0.0197.
- **Reinhardt, Gryte, Johansen, "…Flight Tests and System Identification," ICUAS 2022**
  — [NTNU Open](https://hdl.handle.net/11250/3052344) /
  [PDF](https://torarnj.folk.ntnu.no/sysid_paper_icuas.pdf). Re-identified CD0 = 0.0236.
- Public community model + parameters: **[github.com/krisgry/x8](https://github.com/krisgry/x8)**
  — mass 3.364 kg, **S = 0.75 m², b = 2.1 m, c = 0.357 m, AR = 5.88**.

Two honest points about how we use it:
1. **NTNU publishes a *polynomial* drag model** `CD = CD0 + CDα·α + CDα²·α²`, **not a
   parabolic polar**, and **publishes no Oswald factor**. The oracle uses a parabolic
   polar `CD = 0.0236 + CL²/(πe·AR)`, so it needs an Oswald `e` — and rather than
   *assume* one, we **back-fit `e` from the wind-tunnel polynomial itself**.
2. [`aero_model_check.py`](aero_model_check.py) does that fit: over the cruise band the
   NTNU-implied effective Oswald is **e ≈ 0.61**, and that is the value the oracle uses.
   At e = 0.61 the parabola tracks the NTNU polynomial to a **mean ~2 %** — so the drag
   model is the wind tunnel, not a guess. The polar is then independently cross-checked by
   Gazebo (below), by an OpenFOAM RANS, and by a first-principles drag buildup (both in §4c):

![Drag-polar validation: oracle parabola and Gazebo cruise points vs the NTNU Gryte/Reinhardt polynomial models](plots/polar_validation.png)

The oracle parabola now lies right on the NTNU polynomial (the wind-tunnel fit). The
three coloured dots are the **measured Gazebo cruise points** from the three full
crossings (§8); they sit **~12 % leaner** than the wind-tunnel polar — the sim idealizes
the surfaces, so it is the optimistic bound, and we report the (higher) wind-tunnel-anchored
energy. **L/D max ≈ 10.9** at e = 0.61.

> **Source of truth.** The aero coefficients are used *verbatim* from Reinhardt, Gryte &
> Johansen, ICUAS 2022, **Table I** (CD0 = 0.023617, CL0 = 0.058192, CLα = 3.996278,
> CDα = 0.012051, CDα2 = 1.725632). The sim's mass properties use the paper's **measured
> bifilar-pendulum inertia**, eq (15): J = diag(0.335, 0.14, 0.40), Ixz = −0.029. See
> [`aero_model_check.py`](aero_model_check.py) and [`x8_build.py`](x8_build.py).

### 4a. "But it assumes a clean airframe!" — the external-hardware drag

A fair objection: a real crossing X8 carries externally mounted hardware — a dorsal
BRS recovery parachute pod, a GPS puck, a side service/arming port, an antenna whip and
the parachute's shroud-line anchors — none of which a clean wind-tunnel CD0 sees. So we
**model that hardware as geometry *and* as drag**, from a single hand-corrected layout
([`viewer/components_edited.json`](viewer/components_edited.json)) that feeds the figure,
the Gazebo SDF and the drag buildup alike (via [`component_model.py`](component_model.py),
so the three can never drift apart). The airframe below is a **3D scan of the real X8 EPO
parts** ([`assets/x8_airframe.obj`](assets/x8_airframe.obj), reoriented and scaled to the
published 2120 mm span by [`scan_to_model.py`](scan_to_model.py)) — the genuine airframe
shape, not a hand-lofted approximation — with that hardware fitted:

![The X8 with its dorsal BRS parachute pod, GPS puck, side service port, antenna and four shroud anchors fitted, and the parasite-drag buildup](plots/x8_model_dirty.png)

[`excrescence_drag.py`](excrescence_drag.py) does a flat-plate-equivalent (Hoerner)
drag-area buildup of each item:

| item (from the hand-corrected layout) | drag area f (cm²) |
|---|---|
| BRS parachute pod (white teardrop, mounted spanwise) | 22.1 |
| GPS puck (faired disc) | 4.2 |
| side service / arming port (knurled cap) | 1.2 |
| antenna whip (thin, in crossflow) | 3.9 |
| parachute shroud anchors ×4 (small studs) | 3.5 |
| covering seams / mount-step roughness | 6.0 |
| **Σ** → **ΔCD0 = +0.0054 (+23 %)** | **40.8** |

So **CD0 goes 0.0236 → 0.0290** and **L/Dmax 10.9 → 9.9**. On the actual flown
trajectories that is **≈ +11 % cruise energy** (an *upper bound* — see below):

| loading | clean Wh | dirty Wh | remaining vs 20 % reserve |
|---|---|---|---|
| BASE (0 kg) | 286 | 317 | **+79 Wh clear** |
| HALF (0.75 kg) | 344 | 382 | **+14 Wh** (thin) |
| FULL (1.5 kg) | 403 | 447 | **−51 Wh — into the reserve** |

**The wind-tunnel logic is *not* re-fitted.** The NTNU polar describes the *clean* aero
shape; excrescence drag is an **additive ΔCD0** (standard aircraft drag bookkeeping), so
Oswald **e = 0.61 is unchanged** — we add drag, we don't re-derive the polar. And this is
an **upper bound**: η = 0.48 is already anchored to a *real* 113 km flight that carried its
own GPS/antennas/wiring (§5), so most of this drag is *already inside the headline energy*.
Net effect: BASE and HALF still clear the reserve; **FULL digs deeper into it** — which only
**sharpens** the existing verdict that the heavy-payload crossing is calm-air-only (§11).

*Could CFD (OpenFOAM) back up the drag?* It does — see **§4c**, where an independent 3-D RANS
on the real scan reproduces the wind-tunnel `CD0` to under 1 %. It confirms the zero-lift drag
rather than the excrescence `ΔCD0`, which is exactly the part the component buildup already
right-sizes against the real-flight anchor; the two are complementary.

### 4b. "But it ignores air temperature/density!" — density-altitude

Also fair — and also already bounded. At a **fixed true airspeed**, cruise power does shift
with density. But the figure of merit for a crossing is **energy to cover a fixed distance**,
and for an electric aircraft flown at its best-glide CL the range is
`R = (η·E / m g)·(L/D)` — in which **air density does not appear**. Lower density raises TAS
and power but shortens the flight time in exact proportion. [`density_altitude.py`](density_altitude.py)
shows it across the realistic Straits band (ρ computed from `P/RT`):

| scenario | T (°C) | ρ (kg/m³) | density alt | energy to cross | flight time |
|---|---|---|---|---|---|
| cold front | 10 | 1.252 | −230 m | 347 Wh | 3.09 h |
| ISA ref | 15 | 1.225 | 0 | 347 Wh | 3.09 h |
| warm winter | 24 | 1.190 | +300 m | 347 Wh | 3.09 h |
| hot day | 30 | 1.163 | +540 m | 347 Wh | 2.98 h |

**Crossing energy is flat to 0 % across the whole band**; only the flight *time* (−4 %) and
stall speed move. The study reports ISA ρ = 1.225; the realistic warm-winter ρ ≈ 1.19 changes
crossing energy by **< 1 %**. The real weather risk over the Straits is the **wind** (already
modelled in full, §9–§11), not density-altitude.

**This is a distinct effect from thermals.** *Density-altitude* is temperature and pressure
setting the air's **density ρ** (`ρ = P/RT`) — the mechanism modelled here, which changes TAS,
power and stall speed but not energy-to-cross. *Thermals* are **convective updrafts that add
energy** to the airframe — a separate phenomenon, modelled separately in §9. The two are not
the same thing and are treated independently; neither is folded into the other. A `--rho` knob
is wired through [`cross_sim.py`](cross_sim.py) and [`x8_build.py`](x8_build.py) for anyone who
wants to vary the density directly.

### 4c. "Does CFD back it up?" — an OpenFOAM RANS cross-check

The oracle and Gazebo are the first two models; here is a **third, fully independent**
one. [`cfd/`](cfd/) is a runnable OpenFOAM (v2612) case: a steady incompressible RANS
(k-ω SST `simpleFoam`) around the **real 3-D scan** of the airframe
([`assets/x8_airframe.obj`](assets/x8_airframe.obj)), half-model with a symmetry plane,
at the cruise Reynolds number (≈ 3.3×10⁵). Two meshes were needed, and the reason is
itself part of the story (below).

![OpenFOAM RANS: CD0 matches the wind tunnel to <1%; lift curve physical; induced drag under-resolved](plots/cfd_openfoam.png)

- **The zero-lift drag lands on the nose: `CD0 = 0.0235` vs the wind tunnel's `0.0236`
  (−0.3 %).** An independent 3-D RANS reproducing the single most important drag number
  to under a percent is a real corroboration, not a coincidence. (`CD0` is read at `α=0`,
  where there is no lift and so no leading-edge-suction artifact; it converges fast on the
  0.8 M-cell mesh.)
- The **lift-curve slope** comes out `CLα ≈ 3.82 /rad` — below the thin-wing `~4.7 /rad`,
  exactly as a thick, blunt foam section should.
- **The induced-drag honesty — and why it took a second mesh.** The first 0.8 M-cell mesh
  had leading-edge cells (~6.25 mm) *coarser than the scanned foam's LE radius* (~2–5 mm),
  so it saw a sharp edge, over-predicted LE suction, and `CD` *fell with CL and even went
  slightly negative at α=6°* — a pure mesh artifact. A rebuilt **13.7 M-cell mesh** (LE
  resolved to 1.56 mm, with tip- and wake-refinement boxes to carry the trailing vortex)
  fixes the sign: the converged `α=6°` solve gives a **physical `CD = 0.0325` at `CL = 0.42`**
  (≈ 8.6 h wall-clock). That cruise-`CL` drag sits **~17 % *below* the study's own polar**
  (`0.0393` at the same `CL`), so the wind-tunnel polar is, if anything, *conservative* at
  cruise. But even at 13.7 M cells the drag-rise implies `e ≈ 1.06` — **above 1, i.e. below
  the elliptical-wing minimum** — so the RANS still under-predicts the trailing-vortex drag
  on this scanned geometry. **No Oswald `e` is fit from CFD; `e = 0.61` stays anchored to the
  wind tunnel, where it belongs.** A fully converged multi-angle polar on the 13.7 M mesh
  (≈ 8.6 h per angle) is tracked as [issue&nbsp;#3](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues/3);
  it would sharpen the curve but, for the reason just given, cannot be expected to pin `e`.

The induced-drag factor instead gets a **first-principles bound** from
[`cfd_crosscheck.py`](cfd_crosscheck.py) (a dependency-free drag buildup: turbulent skin
friction + form factor + induced drag):

![First-principles drag buildup: the measured polar sits on the draggier side of every idealized bound](plots/cfd_crosscheck.png)

The attached-flow buildup is an **idealized bound**, and the wind-tunnel polar sits on the
*draggier* side of every piece of it — above the `CD0` floor (`0.0173`, +37 % is real
pressure/separation/trim), below the `L/Dmax` ceiling (`16.1` → `10.9`), below the
near-elliptical inviscid span efficiency (`0.97` → `0.61`, the gap being viscous
drag-due-to-lift). All three in the physically expected direction: the polar is a *real*
airplane, not an optimistic one. Reproduce with `python3 cfd_crosscheck.py` (analytical,
instant) and the `cfd/` case (see [`cfd/README.md`](cfd/README.md)).

### 4d. "But it ignores leading-edge icing!" — the rime-ice drag penalty

A newer critique points to a UAV-icing study (system-identification of **leading-edge
rime-ice** effects on a small fixed-wing drone) and argues the crossing ignores the drag
and lift penalty ice would add. That study is sound — **for the environment it was flown
in.** Icing is not an airframe property; it is a *weather* property, and it requires two
things at once: **supercooled liquid cloud** and an **airframe surface at or below 0 °C**.
The Straits crossing cannot supply either at cruise altitude.

[`icing_margin.py`](icing_margin.py) → [`logs/icing_margin.csv`](logs/icing_margin.csv)
makes the margin explicit. The Gulf Stream core holds **~25 °C even in winter** (it is the
warmest western-boundary current and barely cools Dec–Feb); the marine air sitting on it is
heated from below. The X8 cruises at **120–300 m**.

![Why the Straits crossing cannot ice: the cruise band is kilometres below the freezing level](plots/icing_margin.png)

| Scenario | surface air | lapse | air T @ 300 m | freezing level |
|---|---|---|---|---|
| Winter mean (Key West Jan ~21 °C) | 21 °C | 6.5 °C/km | **+19 °C** | 3231 m |
| Severe cold-air outbreak | 10 °C | 9.8 °C/km (dry) | **+7 °C** | 1020 m |

Even in a **severe cold outbreak** — colder than the Key West land-station *record* low of
5 °C / 41 °F, and the open Stream runs warmer than the Keys — the air at the X8's ceiling is
**+7 °C**, and the freezing level never descends below **~1 km, over 3× the cruise ceiling.**
The aircraft skin never reaches 0 °C, so impinging droplets cannot freeze. Icing on this
route is not "low-risk"; it is **thermodynamically precluded.**

The icing study's own context makes the point: the **same Skywalker X8** surveying Greenland
glaciers ([Jouvet et al. 2019](https://doi.org/10.3389/feart.2019.00206)) flies in air
*near or below 0 °C* — **that** environment ices; the warm Gulf Stream at 300 m is the
opposite extreme. And even if one *granted* some hypothetical ice roughness here, the
dirty-airframe sensitivity in **§4a** already stress-tests a far draggier airframe
(`CD0` +23 %) and the verdict still holds on the clean baseline — so a drag source that
*cannot physically occur* is already inside the explored envelope. Reproduce with
`python3 icing_margin.py`.

### 4e. Independent cross-check: the DLR/NTNU 2025 flight-ID

A **2025** paper re-identifies the *same* X8 from flight data —
[Løw-Hansen, Hann, Gryte, Johansen & Deiler, *CEAS Aeronautical Journal* 16:501–523](https://doi.org/10.1007/s13272-025-00816-3)
— by the same group whose wind-tunnel (Gryte 2018) and inertia (Reinhardt 2022) work this
study already uses. [`dlr_crosscheck.py`](dlr_crosscheck.py) →
[`logs/dlr_crosscheck.csv`](logs/dlr_crosscheck.csv) tests our inputs against it.

**Mass & geometry — independently confirmed to the digit** (their Table 1):

| quantity | DLR 2025 | this study |
|---|---|---|
| wing area S | 0.75 m² | 0.75 m² |
| wingspan b | 2.10 m | 2.10 m |
| mean chord c̄ | 0.36 m | 0.357 m |
| aspect ratio AR | 5.88 | 5.88 |
| mass | 3.364 kg | ~3.2–3.4 kg standard X8 (§3) |

**Drag — not the same quantity, and the real flight arbitrates.** Their drag (Table 8,
Eq. 17b) is a **stability-frame dynamics model**, `C_D = C_D0 + C_Dq·q̂ + C_DCT·C_T +
C_Dk1·C_L + C_Dk2·C_L²`, identified at a **single airspeed (18 m/s)** around a **high trim
angle (α = 8°)** for control/wind-estimation — with a pitch-rate term and a propeller
**thrust-coupling** term (`C_DCT·C_T`, negative: a pusher's slipstream cuts base drag), and
the paper reports **no L/D.** So their `C_D0 = 0.058` is *not* a standalone cruise-drag
constant to set beside our wind-tunnel `C_D0 = 0.0236`. Read naively as a glide polar it
implies **L/Dmax ≈ 5** — which the logged **Icarus** flight (113 km on ~280 Wh, §5)
physically refutes: that flight *requires* **L/D ≈ 8.7**, so the arbiter of cruise drag is
the real flight, not an extrapolated dynamics model.

![The real flight sits on the study's polar band, far from the DLR dynamics-ID drag curve](plots/dlr_crosscheck.png)

The real-flight operating point lands inside our **clean→dirty polar band (L/Dmax
10.9 → 9.9)**, far to the left of the DLR dynamics curve. So the 2025 paper **reinforces**
the study (mass + geometry, independently) and does **not** challenge the drag, which stays
anchored where a range study should anchor it — the Gryte wind tunnel and the real flight,
both higher in the reality hierarchy than a single-speed dynamics ID. Reproduce with
`python3 dlr_crosscheck.py`.

## 5. Calibrated to a real flight: the logged 113 km X8 crossing

A [diydrones X8 distance/endurance thread](https://diydrones.com/group/x8/forum/x8-distance-endurance-records)
documents *Icarus*'s **logged 113 km** X8 flight (Apr 2014): full-auto bungee launch,
130 min, a 3S ~25 Ah LiPo (~280 Wh), AUW 3.8 kg, NTM 4238 motor, 14×8 folding prop.
That flight is the anchor for the one thing Gazebo cannot give — **installed
propulsion efficiency**:

- Its **average ground speed, 14.5 m/s, confirms the model's ~14 m/s cruise** dead-on.
- Backing the energy out of the flight gives installed **η ≈ 0.42–0.48**, so the
  textbook η = 0.55 was optimistic. We use **η = 0.48**.
- Its pack density, **280 Wh / ~1.9 kg ≈ 144–152 Wh/kg**, independently confirms the
  LiPo pack figure (§6).

The thread's "with li-ion cells, 150 km should be no problem" is exactly what this
study finds — see §6 and §10. (The "113 km" is the only *logged* figure on the page;
the "150 km no problem" is Icarus's own Li-ion extrapolation, consistent with ours.)

### 5a. "Your ~91 W cruise is lower than any published X8 — the glacier study said 100 W, others 170 W"

A fair challenge, and it has a clean answer: **cruise power scales with weight, so you
have to compare at equal mass.** Minimum-power cruise goes roughly as `W^1.5`; a lighter
aircraft *must* draw less.

The "glacier study" is **Jouvet et al. 2019** ([*Front. Earth Sci.* 7:206](https://www.frontiersin.org/articles/10.3389/feart.2019.00206/full)) —
and it flies the **same Skywalker X8 airframe**, so it is a welcome **second, fully
independent real-world anchor** (we did not use it to set any parameter). Its numbers:
**AUW ≈ 4.75 kg** (two 4S5P 16 Ah Li-ion ≈ 500 Wh plus a camera, "close to the upper
limit"), a motor/prop chosen *for climb rate and katabatic wind, not efficiency*, and
**"≈ 100 W during level flight in calm conditions."**

![Cruise power vs weight: our model brackets the real X8 flights](plots/power_validation.png)

Put the two real flights on our own curve ([`power_validation.py`](power_validation.py)):

| aircraft (same X8) | AUW | real power | our model at that mass |
|---|---|---|---|
| **this study, BASE** | 3.66 kg | ~91 W (cruise, 13 m/s) | 74–84 W (floor) |
| **Jouvet 2019 glacier** | 4.75 kg | **~100 W (cruise)** | **109–124 W** |
| **Icarus 2014** | 3.8 kg | 129 W (**flight average**) | 78–89 W (cruise floor) |

Three things fall out, every one of them *against* the objection:

- **At the glacier's 4.75 kg our model predicts 109–124 W — *more* than their measured
  100 W.** So compared like-for-like the model is **mildly conservative, not optimistic.**
  Our ~91 W is simply the **lighter 3.66 kg** base config; the ~9 W "gap" to the glacier's
  100 W is the 3.66 kg → 4.75 kg weight difference, nothing else. (Our own HALF config,
  4.41 kg, sits at ~96–111 W — right next to the glacier aircraft, as it should.)
- **Back η out of the glacier's own 100 W** through our drag polar and you get a powertrain
  **η ≈ 0.52–0.60 — above our 0.48.** Our efficiency assumption is on the *conservative*
  side of an independent measurement, and this is an aircraft whose motor was picked for
  climb, not cruise efficiency.
- **~91 W is steady level cruise — the minimum-power condition.** A real mission also
  climbs to altitude, loiters, maneuvers and holds reserve, so its **flight-average** power
  is always higher. Icarus's 129 W average at 3.8 kg sits *above* our 78–89 W cruise floor
  for exactly that reason; so does the glacier study's own ~500 Wh / up-to-3 h ≈ 150–167 W
  *mission average* vs its ~100 W cruise. Comparing a cruise number to someone else's
  mission-average number is the apples-to-oranges at the root of the "170 W" figure.

**The "≈ 170 W" other studies** are not a contradiction either — they are *heavier and/or
faster* configurations (full science payloads at 5.5–6 kg, higher survey airspeeds). Our
model reaches that band at ~6 kg or at 16–18 m/s cruise (the red zone in the figure); it is
a different operating point, not the 3.66 kg best-range crossing config. If you have the
specific efficiency study in mind, share it and we will drop its exact mass/speed point onto
this same plot.

**Net:** the external X8 data *confirms* the model. η = 0.48 stays — if anything it is
conservative — and nothing downstream changes.

### 5b. "Change the method of propulsion — a .35 glow would go miles" (issue #2)

[Issue #2](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues/2) (Gary
Mortimer) and a companion note from [@LankLindnos](https://x.com/LankLindnos/status/2138693535440244950)
("your motor and prop combination … capture motor and prop config plus velocity") make
the same two points: **(a)** the study hides the powertrain behind one lumped number, and
**(b)** a **.35-size glow engine carrying fuel = the battery weight "might go miles."** Both
are right, and [`powertrain.py`](powertrain.py) answers them directly — it **opens η = 0.48
into real hardware** and then swaps that hardware for the glow engine.

**First, η = 0.48 is not a fudge — it decomposes.** The lumped `Pelec = D·V/η` is replaced
by a velocity-dependent chain, `η_chain(V) = η_ESC · η_motor(rpm, torque) · η_prop(J)`, where
`J = V/(nD)` is the advance ratio and the prop coefficients (`C_T = T/ρn²D⁴`,
`C_P = P/ρn³D⁵`) are fit to the UIUC propeller database. For the X8's own **3530 520 Kv motor
+ 14×8 prop** at the best-range cruise point it lands at **ESC 0.95 × motor 0.83 × prop 0.58 =
0.46**, right on the study's measured **0.48**. So the single number was a faithful stand-in
for a believable motor+prop all along — and now thrust and efficiency move with airspeed
(panels 1–3 below), which is exactly what the tweet asked for.

![X8 powertrain: electric chain vs .35 glow, thrust/efficiency/range vs velocity](plots/powertrain.png)

**Then the glow swap.** The crux is specific energy. Glow fuel (methanol + ~15 % nitromethane
+ ~15 % lube oil) carries **≈ 21 MJ/kg ≈ 5 850 Wh/kg**, versus a **LiPo pack's 150 Wh/kg — about
39×**. A glow two-stroke is *far* less efficient (brake thermal ≈ 0.12–0.25, so overall
`η_thermal·η_prop ≈ 0.07–0.15 vs the electric 0.46`) — but a 39× energy advantage swamps a ~4×
efficiency penalty, **and the fuel burns off** (a Breguet log term the battery never gets). On
the **same airframe at MTOW 3.5 kg**, energy source = 1.5 kg:

| propulsion | energy source | spec. energy | overall η | still-air range | vs crossing |
|---|---|---|---|---|---|
| **electric** | LiPo 1.5 kg | 150 Wh/kg | 0.46 | **95 km** | short of 150 km |
| **.35 glow — full fuel** | fuel 1.5 kg | 5 850 Wh/kg | 0.12 | **1 468 km** (×15) | crosses, ~10× margin |
| **.35 glow — half fuel** | fuel 0.75 kg (+0.75 kg payload) | 5 850 Wh/kg | 0.12 | **791 km** (×8) | crosses, payload freed |

(The 95 km electric figure is for an **equal 1.5 kg pack** — deliberately the same mass as the
fuel, for an apples-to-apples read. It is *not* in tension with §8, where the LiPo *does* cross:
§8's BASE uses a **heavier ~2.4 kg big-pack** (286 Wh). That is exactly the point — electric
has to carry a heavy pack to reach 150 km, while **1.5 kg of fuel reaches 1 468 km**.)

The engine is the **O.S. 35AX** named in the issue: 1.3 PS (956 W) @ 16 000 rpm, 363 g with
muffler, an 11×6 prop. The verdict is robust to the one soft number — even at a pessimistic
brake thermal efficiency of **0.12** the glow still makes **~880 km (×9)**, and at a
well-tuned **0.25** it reaches **~1 830 km (×19)**. Halving the fuel (0.75 kg) still clears the
170 km Havana leg **four times over** while freeing **0.75 kg for payload** — precisely the
trade Gary suggested.

**So why does the rest of the study still stand on electric?** Because glow does not make the
crossing *easier* so much as it moves the binding constraint. With a ~39× energy source the
X8 is no longer **energy-limited** — it becomes limited by **MTOW, structure, wind penetration
and reliability**, which §7–§11 already govern and which a bigger fuel tank does nothing to
relax. And the reliability trade is real and goes the electric way: a glow two-stroke over
150 km of open water is a **single mechanical point of failure** (needle tuning, vibration,
fuel sloshing shifting CG as it empties, cold-soak at altitude, no restart-in-air), whereas
the electric stack has no moving part that can seize. The honest summary: **issue #2 is
correct that a .35 glow would cross with an enormous range margin and free payload — the
energy case is overwhelming — but range was never the only thing in the way, and on an
unmanned over-water leg the electric powertrain buys reliability the fuel burn can't.**

**Has anyone actually done it?** A public search turns up **no piston-engined X8** — no
petrol, glow or nitro build, not even a proposal. Real Skywalker X8s *have* flown on
combustion power, but only on small model **jet turbines**: a JetCat P20
[turbine maiden](https://www.youtube.com/watch?v=yHbmrCsfC40), Kolibri-turbine builds on
[RC-Network](https://www.rc-network.de/threads/skywalker-x8-mit-impeller.682628/), and an
[RC-Groups thread](https://www.rcgroups.com/forums/showthread.php?4313555-Heat-Shielding-in-EPO-aircraft)
on a Kingtech-K45 conversion (heat-shielding the foam). A turbine is thirsty by design and
says nothing about glow economy, and none of those reports lists a fuel load, takeoff weight
or endurance. The nearest real **piston** long-endurance datapoint from this community is
**CanberraUAV's** Outback Challenge aircraft — a Desert Aircraft DA-50, later a DLE-35 petrol
two-stroke ([debrief](https://discuss.ardupilot.org/t/canberrauav-outback-challenge-2016-debrief/12162)) —
but those are purpose-built **conventional** airframes at 16–22 kg, not a converted foam wing.
So Gary's .35-glow idea stands on first-principles energy math with **no X8 datapoint to
confirm it**, and a tailless EPO wing adds its own gotchas a fuselage doesn't: a tiny CG
window with no tail to trim a draining tank, the ~3.2 kg airframe load limit, and
vibration/heat on foam.

Reproduce: [`powertrain.py`](powertrain.py) (prints the table + `logs/powertrain_vs_speed.csv`),
[`powertrain_plot.py`](powertrain_plot.py) (the figure). Every input — engine rating, prop
sizes, fuel chemistry, motor constants — is a labelled constant with its source in the code.

## 6. Battery reality: pack-level, not cell-level

Specific energy is **pack-level** (as-flown, including wiring/BMS/holder), which is
well below the cell-level numbers often quoted:

| Chemistry | Figure used | Basis & source |
|---|---|---|
| **LiPo** | **150 Wh/kg** | the real X8 pack (Turnigy nano-tech 8400 3S, 615 g, 93.2 Wh) = **152 Wh/kg** — [HobbyKing](https://hobbyking.com/turnigy-nano-tech-8400mah-3s-30c-lipoly-battery-w-traxxas-connector.html); mainstream 6S packs 140–160 |
| **Li-ion** | **225 Wh/kg** | best 21700 **cells** are ~260–270 Wh/kg ([LG M50](https://www.batterydesign.net/lg-21700-m50/), [Molicel P50B 260 Wh/kg](https://www.fsaeonline.com/content/Molicel-TDS--INR-21700-P50B-80122.pdf)) but a real **pack** derates ~15–25 % → a [measured P50B 6S UAV build = **206 Wh/kg**](https://blog.uavmodel.com/6016-2/). 210–235 is the realistic pack range; **250 is cell-level and is *not* used.** |

> **This choice matters.** Using the honest **pack-level 225 Wh/kg** rather than a
> cell-level 250 — together with the wind-tunnel drag polar (§4) — is what puts the
> full-payload crossing on a fixed 2.2 kg pack at **~7 Wh inside the 20 % reserve** (§8)
> rather than comfortably clear. A ~10 % swing in assumed pack density flips that verdict.

Same pack mass, still-air range (oracle, [`logs/battery.csv`](logs/battery.csv)) — Li-ion
carries **~50 % more range per kg**, which is what unlocks wind and Havana:

| Pack | LiPo range | Li-ion range |
|---|---|---|
| 1.5 kg | 117 km | **176 km** |
| 2.0 kg | 133 km | **200 km** |
| 2.5 kg | 146 km | **219 km** |
| 3.0 kg | 155 km | **233 km** |

### Is LiPo or Li-ion the only choice?

No — but for a **weight-limited** crossing the only figure that decides a chemistry is its
**pack-level Wh/kg**. Cruise draws **< 0.5 C**, so a high C-rate buys nothing, and a pack
always derates below its cells. Ranked by what each actually delivers on the **same 2.0 kg
pack** ([`chemistry.py`](chemistry.py) → [`logs/chemistry.csv`](logs/chemistry.csv)):

| Chemistry | Pack Wh/kg | Availability | Range on 2.0 kg | Min pack to cross (calm) | For this crossing |
|---|---|---|---|---|---|
| **LiPo** | ~150 | off-the-shelf | 133 km | 2.80 kg | the hobby default — barely crosses even calm |
| **Li-ion** (NMC/NCA 21700) | **~225** | off-the-shelf | **200 km** | **1.15 kg** | **best buyable choice — what this study flies** |
| **LiFePO4** (LFP) | ~105 | off-the-shelf | 93 km | never (~9.5 kg, AUW > 11 kg) | safest + longest-lived, but ~⅓ less energy → **worse** |
| **Si-anode** (Amprius SiCore) | ~400 | allocation-limited | 356 km | 0.50 kg | the real range step-up — but you can't buy it |

![Still-air range of the X8 on the same 2.0 kg pack by battery chemistry, vs the 150 km crossing](plots/battery_chemistry.png)

- **LiFePO4 is the counter-intuitive one.** It is the *safest* chemistry (2,000–7,000 cycles,
  very thermally stable), which is why it owns solar/EV storage — but at **90–120 Wh/kg cell**
  it is *less* energy-dense than LiPo ([Wevolver engineering guide](https://www.wevolver.com/article/lifepo4-vs-lithium-ion-batteries-engineering-guide),
  [Ufine](https://www.ufinebattery.com/blog/lifepo4-battery-vs-lithium-ion-polymer-battery)).
  For a one-shot flight you'd trade ~30 % of your range for cycle-life you never use — and
  because the extra pack weight eats the extra energy, **no liftable LFP pack crosses at all**.
- **Silicon-anode Li-ion is the genuine frontier.** Amprius's SiCore cells are **450–500 Wh/kg**
  and already shipping to long-endurance UAV makers including Airbus's AALTO/Zephyr
  ([DroneLife — 450 Wh/kg SiCore](https://dronelife.com/2025/05/05/amprius-launches-450-wh-kg-sicore-lithium-ion-battery-targeting-aviation-and-defense/),
  [AIN — 500 Wh/kg](https://www.ainonline.com/aviation-news/futureflight/2026-09-09/amprius-boosts-energy-long-endurance-drones)) —
  ~400 Wh/kg at pack would let a 2 kg pack cross **~2.4× over**. The catch is **supply**: it is
  aerospace/defense allocation, not a hobby-shop part
  ([Aviation Week](https://aviationweek.com/defense/supply-chain/amprius-launches-energy-dense-drone-batteries-commercial-scale)).
- **Emerging / non-rechargeable, shown for honesty but not flyable here.** Lithium primaries
  (**Li-SOCl₂ ~300–700 Wh/kg**) are superb for trackers but are **single-use** and can't source
  cruise current ([Battery Design](https://www.batterydesign.net/chemistry/lithium-thionyl-chloride-lisocl%E2%82%82/));
  **lithium-sulfur** (Lyten) is entering drone propulsion — a Li-S-powered UAV flew **> 3 h** —
  but publishes **no firm pack Wh/kg** yet ([Lyten](https://lyten.com/batteries),
  [DroneLife](https://dronelife.com/2025/05/09/lyten-lithium-sulfur-drone-batteries-defense/)).
  Beyond batteries, a small **gas/EFI engine** or **H₂ fuel cell** is how X8s actually fly *very*
  long range (hydrocarbon fuel is ~100× any battery's Wh/kg) — a different airframe/system, out
  of scope here.

**Bottom line:** of what you can buy and bolt on today, **Li-ion is the crossing battery**; LiPo
works only heavy; **LiFePO4 is the wrong tool despite its virtues**; silicon-anode is the one to watch.

### 6b. Silicon-anode for real — specs, competition, and a DIY pack

The table above collapses silicon into one round **400 Wh/kg** bar. In reality silicon is now a
*ladder* of shipping products, so [`si_anode.py`](si_anode.py) opens that bar up and runs each
real cell through the same oracle → [`logs/si_anode.csv`](logs/si_anode.csv),
[`plots/si_anode.png`](plots/si_anode.png). Vendor headline Wh/kg are **cell-level**; the crossing
flies a **pack** (cells + BMS + wiring + holder), which always derates. This study's own Li-ion
anchor is cell 265 → pack 225 = **0.85**; silicon cells carry thicker electrodes/packaging, so
every silicon row below takes a slightly harder **×0.82 cell→pack derate** (stated in the code).

| Variant | Cell Wh/kg | Pack (×0.82) | Range on 2.0 kg | Min pack, calm | Min pack, ESE trade | Max payload @ 6 kg | Availability |
|---|---|---|---|---|---|---|---|
| LiPo *(ref)* | 150 | 150 | 133 km | 2.80 kg | never | 0.60 kg | off-the-shelf |
| Li-ion *(ref)* | 225 | 225 | 200 km | 1.15 kg | 2.05 kg | 1.91 kg | off-the-shelf |
| **NanoGraf M38** (18650) | 270\* | 221 | 197 km | 1.20 kg | 2.10 kg | 1.87 kg | **defense/B2B** |
| Amprius SiCore (3C pouch) | 346 | 284 | 252 km | 0.80 kg | 1.40 kg | 2.00 kg | commercial |
| Amprius SiCore 450 | 450 | 369 | 328 km | 0.55 kg | 1.00 kg | 2.00 kg | commercial |
| Amprius SiMaxx | 500 | 410 | 365 km | 0.50 kg | 0.85 kg | 2.00 kg | allocation-limited |
| Amprius (CES '26) | 520 | 426 | 379 km | 0.50 kg | 0.80 kg | 2.00 kg | flagship |

<sub>\* NanoGraf INR-18650-M38 figures are from its
[2025 product datasheet](https://stortronics.com/content/NanoGraf%20INR-18650-M38%20Datasheet%20%282025%29.pdf)
(hosted by distributor Stortronics): **3.8 Ah, 3.55 V, 777 Wh/L, 270 Wh/kg, 50 g**. **Note the datasheet
does *not* state a silicon anode** ("INR" is an NMC-cathode designation) — NanoGraf *markets* its 18650
as a silicon-graphene cell in press ([IEEE Spectrum](https://spectrum.ieee.org/nanograf-lithium-battery-silicon-anode-2653906623)),
but silicon isn't on the datasheet, and at 270 Wh/kg the pack (221) only *ties* Li-ion. Earlier drafts of
this study used NanoGraf's press figures (~300 Wh/kg / 810 Wh/L); the datasheet supersedes them.</sub>

![Silicon-anode landscape on the X8 crossing: still-air range on a 2.0 kg pack, and the smallest pack that crosses calm vs in the ESE trade](plots/si_anode.png)

- **The *real-energy* silicon cells flip the binding limit at MTOW from *energy* to the airframe's
  payload rating.** On Li-ion a 6 kg X8 needs a **2.63 kg** pack just for the *energy* to cross, so
  payload tops out at **1.91 kg** — energy-limited (§7). On an Amprius-class silicon cell a far
  smaller pack carries that energy, so you hit the X8 Pro's **2.0 kg rated payload** first — silicon
  buys *payload headroom*, not just range. (The one *buyable* "silicon" 18650, NanoGraf's M38, does
  **not** flip it: at its 221 Wh/kg pack it stays energy-limited at **1.87 kg**, Li-ion-class.)
- **The frontier is real but not buyable.** Amprius's
  [500 Wh/kg / 1,300 Wh/L cell is third-party-validated](https://www.businesswire.com/news/home/20250722309461/en/)
  and its [520 Wh/kg CES-2026 cell](https://www.ces.tech/ces-innovation-awards/2026/amprius-520-whkg-cell/)
  is billed as "the highest known of any commercial battery" — ~410–426 Wh/kg at pack (**~2.7× LiPo**),
  a 2.0 kg pack crossing **~2.4× over**. But the ultra-dense
  [SiMaxx nanowire line is allocation-limited aerospace/defense](https://www.businesswire.com/news/home/20240318850326/en/),
  not a hobby-shop part.
- **What is closer to reach** is Amprius's lower-density
  [SiCore line (silicon-carbon, 346–450 Wh/kg cell)](https://electrek.co/2025/01/14/amprius-unveils-high-power-sicore-cell-for-evs-drones-more/),
  [launched at 450 Wh/kg](https://www.businesswire.com/news/home/20250424560971/en/) and shipping
  to multiple drone customers from a U.S. pilot line — a commercial order, not a hobby-shop part.
  NanoGraf's 18650 (M38) is a finished cell NanoGraf *markets* as silicon-graphene, but its
  [2025 datasheet](https://stortronics.com/content/NanoGraf%20INR-18650-M38%20Datasheet%20%282025%29.pdf)
  lists only **270 Wh/kg / 777 Wh/L** (and doesn't state the anode at all) — **~221 at pack, which just
  *ties* Li-ion**, no silicon step-up. It ships mainly
  [defense/B2B](https://www.graphene-info.com/nanograf-begins-production-scale-provide-military-better-batteries)
  (military tactical radios); its datasheet is carried by a distributor (Stortronics), but hobby-quantity
  retail is unconfirmed.

**Who is Amprius's competition?** The split that matters is **cell-makers vs material-makers**:

| Maker | Approach | Sells | Relevance to a DIY pack |
|---|---|---|---|
| **Amprius SiMaxx** | Si nanowire (99.5–99.9 % Si) | finished **cells** | frontier density, allocation-limited → not buyable in qty |
| **Amprius SiCore** | Si-carbon ([Group14 SCC55](https://theevreport.com/group14-amprius-silicon-anode-supply-agreement)) | finished **cells** | SiCore pouch is buyable; SiMaxx Gen-1 users migrated here by end-2025 |
| **Enovix** | [3D 100 %-silicon architecture](https://www.sec.gov/Archives/edgar/data/1828318/000182831825000057/envx-20241229.htm) | finished **cells** | Amprius's primary named rival; smartphone-first form factors |
| **Sila** | Si-composite anode **material** | anode **powder** | [Mercedes G-Class design win](https://electrek.co/2023/04/04/mercedes-electric-g-wagon-will-feature-range-boosting-ev-battery/); sells powder, not cells |
| **Group14** | Si-carbon SCC55 **material** | anode **powder** | [supplies Amprius its SCC55](https://theevreport.com/group14-amprius-silicon-anode-supply-agreement) — a supplier to a rival |
| **NanoGraf** | Si-graphene (*marketed*) | finished **cells** | M38 [datasheet](https://stortronics.com/content/NanoGraf%20INR-18650-M38%20Datasheet%20%282025%29.pdf) is silent on anode & only 270 Wh/kg (~Li-ion); mainly [defense](https://www.graphene-info.com/nanograf-begins-production-scale-provide-military-better-batteries) (FAStBat/Thales) |

(Enevate, Nexeon, StoreDot and EnPower are mostly at the material/licensing stage — not buyable
finished cells today.)

**Could we source cells and build our own Si-anode pack?** You can only build a pack from finished
**cells**, never by "rolling" one — cell-makers (Amprius, Enovix, NanoGraf) sell finished cells;
material-makers (Sila, Group14) sell anode **powder** to cell factories, and you cannot turn powder
into a cell at home. **The pack *build* is not the wall** — spot-weld + BMS is standard RC practice.
**Cell sourcing is**, and two things block it:

1. **The real-energy silicon (Amprius, 450–520 Wh/kg)** is allocation-locked aerospace/defense — not
   buyable in quantity.
2. **The one "silicon" 18650 with a public datasheet, NanoGraf's M38, is barely silicon's promise on
   paper.** It is often *called* a silicon cell — but that comes from NanoGraf's marketing and press
   ([IEEE Spectrum](https://spectrum.ieee.org/nanograf-lithium-battery-silicon-anode-2653906623)), **not**
   from the [datasheet](https://stortronics.com/content/NanoGraf%20INR-18650-M38%20Datasheet%20%282025%29.pdf),
   which never states the anode chemistry and lists only **270 Wh/kg / 777 Wh/L**. At that spec the pack
   (~221 Wh/kg) just *ties* a good Li-ion 21700 — **no pack-level silicon step-up at all** — and it ships
   mainly defense/B2B (≈ 50,000 cells for military tactical radios under the DoD FAStBat program; Thales).

So the honest answer: **the building is easy; sourcing a cell that actually beats Li-ion is the wall, and
today there isn't one you can buy.** [`si_anode.py`](si_anode.py) sizes the M38 route anyway — a **6S4P /
24-cell pack** (≈ 324 Wh, ≈ 1.46 kg at ~221 Wh/kg pack) crosses 150 km calm with the 20 % reserve intact,
and a **6S6P / 36-cell, ~2.2 kg pack** clears the typical ESE trade — but that is **Li-ion-class
performance** from a hard-to-source cell, not the Amprius frontier (which you can't buy at all).

## 7. Mass & payload budget

**Dry mass** (everything that is *not* battery or mission payload):

| Item | Mass |
|---|---|
| Airframe (EPO, reinforced) | 1.00 kg |
| 2× elevon servos | 0.06 kg |
| Motor + ESC + folding prop | 0.28 kg |
| FC + GPS/compass + RX/telemetry + wiring | 0.12 kg |
| **DRY total** | **≈ 1.46 kg** |

So **AUW = 1.46 kg + battery + payload**, and under a fixed take-off weight the battery
and the payload trade directly against each other. The right move is to **size the
battery to the mission — the minimum that still crosses 150 km calm with the 20 %
reserve intact — and bank the freed weight as payload** ([`payload_plan.py`](payload_plan.py)):

![Right-size the battery to the mission and bank the freed weight as payload: max payload reaches ~1.9 kg at MTOW vs 0.84 kg on a fixed 2.2 kg pack](plots/payload_budget.png)

- **Don't fly one fixed pack.** A fixed 2.2 kg pack is *too much* battery when the payload
  is light — the base/half crossings land with **30–42 %** unused (§8), weight that could
  have been payload — and *too little* when the payload is heavy (the full 1.5 kg case
  dips into the reserve, §8). Right-sizing converts that slack into payload.
- At the X8 Pro's **normal 4.5 kg** weight, a right-sized **1.98 kg** Li-ion pack crosses
  calm and leaves **~1.06 kg of payload** — vs only **0.84 kg** if you haul the fixed
  2.2 kg pack. Shaving battery you don't need is worth ~0.2 kg of payload here.
- **Max payload across 150 km calm is ~1.9 kg**, reached at the X8 Pro's **6 kg structural
  max** with a right-sized **~2.6 kg** pack. The binding limit is **MTOW + energy**, not the
  2.0 kg payload rating — you run out of take-off weight about 0.1 kg short of the rating.
- Even the **base** crossing (no payload) needs **AUW ≥ 2.6 kg** of airframe-plus-battery,
  and the flown demo sits at 3.66 kg — a crossing X8 is a reinforced (Pro-class) machine no
  matter what; the *stock* 3.5 kg airframe is already below the flown loadings.

> **Shaving grams trades away bad-weather margin.** The flown crossings (§8) land with
> **19–42 % battery in hand** ([`logs/flight_stats.csv`](logs/flight_stats.csv)) — which looks
> like weight to cut. In *calm* air you can: the smallest Li-ion pack that still crosses 150 km
> with the 20 % reserve intact is just **1.15 kg** ([`logs/chemistry.csv`](logs/chemistry.csv)),
> about **1 kg** under the flown 2.2 kg pack, and right-sizing banks that kilogram as payload
> (above). **But that leftover margin *is* the wind buffer.** In the typical ESE trade (7 m/s)
> the minimum Li-ion pack jumps to **2.05 kg** — essentially the whole flown pack. So the "~25 %
> spare" you see on a calm day is exactly what the crossing *spends* on a normal winter
> trade-wind day (§9–§10). Right-sizing is real, but every gram you shave comes straight out of
> your ability to finish the crossing in weather — size for the trade, not the calm.

## 8. The three crossings, flown in Gazebo

Three **full 150 km calm crossings** were flown on the **same 2.2 kg Li-ion pack**
(495 Wh pack / 396 Wh usable at the honest 225 Wh/kg, 20 % reserve), at three payloads.
Each GIF is the actual flight; both coastlines, the path, the clock, airspeed, power and
the draining battery are on-screen. **All three reached Cuba.** Each crossing is shown as
two panels — southbound and northbound — from **one** Gazebo flight: a *calm* crossing is
**direction-symmetric** (identical energy, time and airspeed whichever way it points), so
the **Cuba → Key West** panel is that flight's data on a flipped map, an **exact**
equivalence for calm air. The two directions diverge **only in wind**, and those cases are
oracle-computed (§10–§11) because a wind-affected Gazebo *launch* is beyond the current
minimal pilot (§12).

### BASE — 0 kg payload, AUW 3.66 kg → **REACHED, 286 Wh, 42 % left**
| Key West → Cuba (southbound) | Cuba → Key West (northbound) |
|:--:|:--:|
| ![X8 base crossing southbound, no payload, reaching Cuba](plots/pl_base.gif) | ![X8 base crossing northbound, no payload, reaching Key West](plots/pl_base_north.gif) |
| [▶ full-resolution MP4](plots/pl_base.mp4) | [▶ full-resolution MP4](plots/pl_base_north.mp4) |

### HALF — 0.75 kg payload, AUW 4.41 kg → **REACHED, 344 Wh, 30 % left**
| Key West → Cuba (southbound) | Cuba → Key West (northbound) |
|:--:|:--:|
| ![X8 half-payload crossing southbound reaching Cuba](plots/pl_half.gif) | ![X8 half-payload crossing northbound reaching Key West](plots/pl_half_north.gif) |
| [▶ full-resolution MP4](plots/pl_half.mp4) | [▶ full-resolution MP4](plots/pl_half_north.mp4) |

### FULL — 1.5 kg payload, AUW 5.16 kg → **REACHED, 403 Wh, 19 % left (into the reserve)**
| Key West → Cuba (southbound) | Cuba → Key West (northbound) |
|:--:|:--:|
| ![X8 full-payload crossing southbound reaching Cuba](plots/pl_full.gif) | ![X8 full-payload crossing northbound reaching Key West](plots/pl_full_north.gif) |
| [▶ full-resolution MP4](plots/pl_full.mp4) | [▶ full-resolution MP4](plots/pl_full_north.mp4) |

The full-payload case on the fixed 2.2 kg pack crosses but **lands ~7 Wh *inside* the
20 % reserve** (cruising at the high-drag edge) — at the honest wind-tunnel drag, 1.5 kg
across 150 km is just *past* the comfortable edge on this pack. The fix is **§7:
right-size the pack** — a ~2.3 kg pack clears 1.5 kg with the reserve intact — or trim a
little payload. (The GIF's gauge shows this directly: it ends red, "−7 Wh" below reserve.)

![Energy budget for the three crossings vs pack, usable and 20% reserve](plots/energy_budget.png)

Energies below are the **real-world-calibrated** figures — the oracle's wind-tunnel polar
(e = 0.61) and the logged flight's η = 0.48, integrated over the *flown* Gazebo path — not
the sim's own leaner integration:

| Run | Payload | AUW | Cruise | Gazebo drag | Gazebo sim E | **Real-world E** | Battery left |
|---|---|---|---|---|---|---|---|
| **BASE** | 0 kg | 3.66 kg | 12.0 m/s | 2.91 N | 252 Wh | **286 Wh** | **42 %** |
| **HALF** | 0.75 kg | 4.41 kg | 13.2 m/s | 3.50 N | 304 Wh | **344 Wh** | **30 %** |
| **FULL** | 1.50 kg | 5.16 kg | 14.2 m/s | 4.09 N | 355 Wh | **403 Wh** | **19 %** |

The Gazebo sim's own integration reads **~12 % leaner** than the real-world model in every
run — it ran at the optimistic e = 0.70 and idealizes the wing surfaces. That gap is **sim
optimism, not spare margin**: the reality-anchored oracle (wind-tunnel e = 0.61 + the logged
flight's η) is the honest number, so the **Battery left** column — and the verdict in §11 —
uses it, not the sim's.

**Per-flight flight-log stats.** Pulled straight from each simulator run's telemetry
(`logs/pl_{base,half,full}.csv`, columns `t,x,y,z,Va,Vg,…,thrust,P,E_Wh`) by
[`flight_stats.py`](flight_stats.py) → [`logs/flight_stats.csv`](logs/flight_stats.csv):

| Run | AUW | Distance | Duration | Cruise Va | Cruise thrust (= drag) | Cruise pitch | Cruise power (sim) | Peak power | Energy sim → real | Reserve margin |
|---|---|---|---|---|---|---|---|---|---|---|
| **BASE** | 3.66 kg | 150 km | 208 min (3.47 h) | 12.0 m/s | 2.91 N | 8.1° | 73 W | 133 W | 252 → 286 Wh | **+110 Wh** |
| **HALF** | 4.41 kg | 150 km | 189 min (3.15 h) | 13.2 m/s | 3.50 N | 8.1° | 96 W | 179 W | 304 → 344 Wh | **+52 Wh** |
| **FULL** | 5.16 kg | 150 km | 176 min (2.93 h) | 14.2 m/s | 4.09 N | 8.2° | 121 W | 233 W | 355 → 403 Wh | **−7 Wh** |

(Cruise stats skip the first 120 s of launch/climb. **Reserve margin** is Wh left above the
usable/reserve line — positive is spare, negative is into the 20 % reserve, so FULL's **−7 Wh**
is the "lands just inside the reserve" result. Peak power is a brief launch/climb transient,
not a cruise load — and it is sample-rate-dependent (the full-rate re-fly below resolves a
sub-second ~0.8 kW catapult surge that the committed log's ~1 Hz telemetry steps over). The
**sim cruise power** is the sim's own leaner e = 0.70 integration — e.g. BASE's 73 W at 12 m/s
equals the oracle's min-power point for 3.66 kg, §5a; the real-world figures scale up ~12 %.)
The committed logs are faithful simulator output: a fresh headless re-fly of each leg at
rtf = 10 retraces the **cruise airspeed, thrust and power to ≤ 0.1 %** (BASE: 208.1→208.1 min,
252.3→252.6 Wh, 72.7→72.7 W cruise), differing only in log density
(`run_x8.sh <label> <mass> <vtas> 0 110 150000 10`).

## 9. Weather: winter winds, and the thermal correction

**Winds (Dec–Feb), sourced.** Two alternating regimes over the Straits:
- **Trade baseline** — ESE **~10–15 kt (5–8 m/s)**; winter is the windiest season at
  Key West ([NWS Key West climatology](https://www.weather.gov/key/wind_frequency)).
- **Post-frontal surge** — fronts every ~3–7 days back the wind to **NW 20–35 kt**
  ([NWS Straits marine zone GMZ074](https://forecast.weather.gov/shmrn.php?mz=GMZ074)).

On a ~190° course the trade is mostly **crosswind**: you crab, and fly farther through
the air — which is why wind, not energy, is the wall (§10).

**The thermal correction.** The glider rule "no thermals over water" is a *warm-season*
rule and is **wrong in winter**. In a **cold-air outbreak** — cold dry continental air
over the ~25 °C Gulf Stream, air–sea ΔT 10–20 °C — the marine boundary layer becomes
**convective**: cloud streets / roll vortices with organized updraft cores of **+1 to
+3 m/s** (convective velocity scale **w\* ≈ 2 m/s**, extremes to ~5 m/s), which glider
pilots actually soar. [`weather_model.py`](weather_model.py) encodes this:

![Gulf Stream cold-air-outbreak convective velocity scale, and the resulting cruise power swing](plots/weather_profile.png)

The energy nuance that matters for the crossing: over a 2–3 h flight the updrafts and
downdrafts roughly cancel, so the **net energy change is ~0** (it is *not* free range) —
but the **instantaneous power swing is large** (±80–100 W, a big fraction of cruise
power), so a real flight sees real current/ESC/airframe-load variance. The dominant
cold-air-outbreak *energy* term is the **stronger mean N/NW wind**, not the convection.
Sources: [Chou & Ferguson 1991 (western Gulf Stream CAO)](https://doi.org/10.1007/BF00122580),
[marine-CAO aircraft study (preprint)](https://doi.org/10.31223/X50Q2D),
[Gulf Stream wind enhancement](https://link.springer.com/article/10.1007/s00382-021-06098-9),
[Duscha et al. 2022](https://ueaeprints.uea.ac.uk/id/eprint/82487/),
[horizontal convective rolls](https://en.wikipedia.org/wiki/Horizontal_convective_rolls).

## 10. Season and direction: does either change the answer?

**Season — yes, through wind speed.** The crossing is wind-limited, and the Straits
trade varies ~50 % over the year: windiest **Oct–May** (peak **November ≈ 14 mph**),
calmest **Jul–Aug (≈ 9.5 mph)** — [WeatherSpark 1980–2016](https://weatherspark.com/y/17561/Average-Weather-in-Key-West-Florida-United-States-Year-Round),
shape confirmed by [NOAA 1991–2020 normals](https://www.climate-zone.com/climate/us/key-west).
Over open water that is ~**5.8 m/s (summer)** up to ~**7.6 m/s (winter)**. So **summer is
the easy window** — lightest crosswind, closest to the calm case — and the "typical
trade" used above is really the Oct–May value. The catch: summer is **hurricane season
(Jun–Nov)** with daily afternoon convection, so the calmest *average* hides the worst
*tail risk* — a light mean is not a safe day.

**Direction — yes, but the wind regime decides it, not geography.** The route is ~N–S
and the trades ~E–W, so the trade is almost pure **crosswind (~5.7 m/s even in summer)**
— a crab penalty **identical whichever way you fly**. The only asymmetry is the small
*along-track* component, and it **flips with direction**:

- In the **prevailing E/ESE trade**, **northbound Cuba → Key West** gets a slight
  **tailwind** and **southbound Key West → Cuba** a slight **headwind** — so north is
  consistently the easier leg (Li-ion needs ~0.5–0.7 kg less battery every season; LiPo,
  already on its structural cliff, swings a whole airframe class — it crosses north in a
  typical trade but **can't cross south at all**).
- In a **winter NW cold-front surge** it **reverses hard**: southbound KW → Cuba gets a
  ~9 m/s **tailwind and crosses on a ~0.95 kg pack**, while northbound Cuba → KW meets that
  as a headwind and **cannot cross at all**.

![Seasonal trade wind by month, and Li-ion minimum pack south vs north by season](plots/seasonal_direction.png)

[`seasonal.py`](seasonal.py) → [`logs/seasonal.csv`](logs/seasonal.csv). **Bottom line:**
fly in **summer** for the lightest wind (mind the storms); go **Cuba → Key West** on a
trade-wind day or **Key West → Cuba** behind a front. The energy answer is the same order
of magnitude both ways — **wind regime moves it far more than compass heading.**

### 10a. Month by month — the full grid

Four seasons smooth the shape. [`seasonal_monthly.py`](seasonal_monthly.py) →
[`logs/seasonal_monthly.csv`](logs/seasonal_monthly.csv) flies **all 12 months × both crossing
directions × both chemistries**, so the "~8 m/s winter trade" the study headlines is just **one
cell** — essentially the **November** peak; Jul–Aug sit ~2 m/s lower.

![Month-by-month wind and the minimum Li-ion pack to cross 150 km, by direction](plots/seasonal_monthly.png)

- **On Li-ion the crossing is feasible every month, both directions.** Northbound (Cuba → Key
  West) rides the ESE trade's slight tailwind and needs only ~1.3–1.5 kg of pack year-round;
  southbound (Key West → Cuba) needs ~1.75 kg in the calm summer, rising to ~2.3 kg in the two
  windiest months (Nov–Dec) — just over the 2.2 kg reference pack, i.e. a right-size-the-pack
  nudge (§7), not a wall.
- **LiPo stays wind-limited and direction-split all year:** it crosses northbound every month (on
  a heavy ~3 kg pack) but **southbound only in the calm summer window (May–Sep), never in the
  windy half** — exactly the §11 picture, resolved to the calendar.
- **Direction note.** The grid holds the trade at the study's canonical **E/ESE** heading, so it
  stays comparable to the §11 verdict table. The Key West station climatology shows the *winter*
  trade actually backs toward **NE/ENE** ([USDA wind-frequency file](https://infosys.ars.usda.gov/svn/code/third_party/climate/dat2par/fl/fl1283648.par);
  NE most frequent Oct–Dec), which would make winter favor **southbound** — the same way the NW
  cold fronts already do. That is **flagged, not applied**: propagating season-accurate wind
  direction into §10/§11 is an open refinement, since it would only strengthen the "winter favors
  Key West → Cuba" asymmetry the verdict already records.

## 11. The verdict, by condition — both directions

Minimum pack that still crosses the **150 km coast leg**, and the resulting AUW, for **each
direction** (oracle, wind-tunnel polar **e = 0.61**, η 0.48, 20 % reserve; [`verdict.py`](verdict.py) →
[`logs/verdict.csv`](logs/verdict.csv)). Calm is identical both ways; **wind is where the
directions split.** Two things to read correctly:
- **Every row is the _zero-payload_ feasibility floor** — the lightest pack that crosses *at
  all*. So in each row **AUW = 1.46 kg dry (§7) + that pack** (subtract and you get 1.46 kg
  every time, by construction); **any payload adds on top** and nudges the min pack up. This
  table answers *"what is the least battery that makes it,"* not *"how much can it haul"* —
  that is the payload budget in §7 (up to ~1.9 kg).
- **The calm row is Gazebo-proven (§8); the wind rows are the oracle's exact wind-triangle
  kinematics** — a wind-affected Gazebo crossing is beyond the current minimal pilot (§12),
  so the wind figures are analytic, not sim output.

| Chemistry | Condition | **KW → Cuba (south)** | **Cuba → KW (north)** |
|---|---|---|---|
| **LiPo** | calm | 2.80 kg · AUW 4.26 ✅ | *same (symmetric)* |
| LiPo | ESE trade (7 m/s) | ❌ never | **3.15 kg · 4.61 ⚠️ near max** |
| LiPo | strong trade (11 m/s) | ❌ never | 4.45 kg · 5.91 ⚠️ near max |
| LiPo | NW cold front (14 m/s) | **1.75 kg · 3.21 ✅** | ❌ never |
| **Li-ion** | calm | 1.15 kg · AUW 2.61 ✅ | *same (symmetric)* |
| Li-ion | ESE trade (7 m/s) | 2.05 kg · 3.51 ✅ | **1.40 kg · 2.86 ✅** |
| Li-ion | strong trade (11 m/s) | 3.45 kg · 4.91 ✅ | 2.05 kg · 3.51 ✅ |
| Li-ion | NW cold front (14 m/s) | **0.95 kg · 2.41 ✅** | ❌ never |

**Reading it:**
- **Calm is Gazebo-proven** (§8) and identical whichever way you fly — easy on Li-ion
  (1.15 kg pack), but already a heavy **2.8 kg** pack on LiPo (AUW 4.26, Pro-normal weight).
- **The prevailing ESE trade makes _north_ (Cuba → Key West) the easier leg** — a slight
  tailwind vs a slight headwind — worth ~0.6 kg of Li-ion, and for **LiPo it is the whole
  difference between crossing and not**: north on a 3.15 kg pack, south **impossible**.
- **A winter NW cold front flips it hard:** southbound KW → Cuba rides a ~9 m/s tailwind and
  crosses on a **0.95 kg** Li-ion pack, while that same front is a headwind the northbound leg
  **cannot cross at all.**
- **LiPo is wind-limited in every direction; Li-ion unlocks the hard cases** — wind, and the
  170 km **Havana** leg, which Li-ion makes in calm (1.45 kg) and even the ESE trade (2.6 kg),
  up to ~4.3 kg in a strong trade — while **LiPo reaches Havana only in dead calm** (a heavy
  4.2 kg pack) and **never in any wind**. That is exactly the real-flight thread's own
  conclusion — now shown to hold **both ways across the Straits.**

## 12. Honest limits

- **The wind cases are oracle-only** (exact wind triangle — pure kinematics, no sim
  needed). The throwaway autopilot that flies the calm Gazebo crossings is too fragile to
  hold cruise through a wind-affected launch, so wind crossings are not yet flown in
  Gazebo. This is a limitation of that minimal pilot, **not** the airframe physics (a real
  launch reaches flying speed regardless of wind, and a headwind only raises airspeed). The
  proper fix — flying the mission on the real fixed-wing flight controller in SITL — is in
  progress.
- **The drag polar is fit to the NTNU wind tunnel** (e = 0.61, ~2 % at cruise, §4) — tight,
  but still a parabola standing in for a polynomial, and the installed η = 0.48 carries its
  own ±few-% uncertainty from the single logged flight. The reinforced **MTOW/payload spec is
  genuinely uncertain** (§3).
- **Thermals net ~0 but add variance** (§9); a full gust/sea-state Monte-Carlo is not run.
- **External-hardware drag and density-altitude are modelled, not ignored** (§4a / §4b):
  the dirty-airframe ΔCD0 (+23 % CD0, upper bound) and the realistic Straits density band
  are bounded sensitivities that *sharpen* the verdict (FULL into reserve) rather than
  overturn it.
- **CFD cross-check (§4c):** an OpenFOAM RANS on the real scan reproduces `CD0` to −0.3 %
  (0.0235 vs 0.0236) and a physical lift curve; a steady coarse-mesh RANS on foam-scan
  geometry does **not** resolve induced drag, so `e` stays wind-tunnel-anchored (its
  physical bound is the `cfd_crosscheck.py` buildup). A mesh-converged CFD `e` match is the
  one remaining optional completeness item, not a prerequisite.
- The study answers **airframe/energy feasibility**, not regulatory, legal, or
  airspace questions (crossing international water into Cuba is obviously those too).

## 13. Reproduce it

```bash
python3 cross_sim.py          # oracle: frontier + battery tables -> logs/
python3 payload_plan.py       # right-size battery to the mission -> max payload
python3 chemistry.py          # LiPo/Li-ion/LiFePO4/Si-anode options -> logs/chemistry.csv
python3 aero_model_check.py   # parabola vs NTNU polynomial (the ~2% wind-tunnel fit)
python3 cfd_crosscheck.py     # first-principles drag buildup vs the polar (§4c) -> plots/cfd_crosscheck.png
python3 excrescence_drag.py   # dirty-airframe parasite drag (§4a) -> logs/excrescence.csv
python3 density_altitude.py   # density-altitude sensitivity (§4b) -> logs/density.csv
python3 distances.py          # crossing-distance provenance: haversine, nm/sm (§1a) -> logs/distances.csv
python3 reachability.py       # named-town reach + OSM map (§1b) -> logs/reachability.csv, plots/reachability_map.png
python3 render_model.py       # render the real X8 scan + hardware -> plots/x8_model_dirty.png, .obj (needs openscad)
python3 weather_model.py      # winter winds + Gulf Stream convection
python3 seasonal.py           # season x direction feasibility -> logs/seasonal.csv
python3 verdict.py            # min-pack by condition, BOTH directions -> logs/verdict.csv
python3 analysis_plots.py     # regenerate the figures in plots/
```

Agents: see [`AGENT.md`](AGENT.md) / [`CLAUDE.md`](CLAUDE.md) / [`SKILL.md`](SKILL.md) for
the full working guide, the reality hierarchy, and the fixed-parameter table.

The crossing visualizations render the flown CSV with the real-world (wind-tunnel e = 0.61)
energy via `--oracle-energy`; northbound is the same calm CSV with the map flipped:
`python3 make_crossing_video.py --csv logs/pl_base.csv --direction north --oracle-energy
--out plots/pl_base_north.mp4 --auw 3.66 --payload 0 --tag BASE` (likewise `pl_half`/`pl_full`,
and drop `--direction north` for the southbound pair).

The Gazebo crossings need Gazebo Harmonic (gz-sim8) + the Python gz-transport bindings;
[`run_x8.sh`](run_x8.sh) is the headless run harness and
[`make_crossing_video.py`](make_crossing_video.py) renders a crossing CSV to MP4.

The OpenFOAM CFD cross-check (§4c) lives in [`cfd/`](cfd/): `python3 cfd/make_stl.py` to
build the mesh surface, then `./Allrun` from a space-free copy in a shell that has sourced
`$WM_PROJECT_DIR/etc/bashrc`, then `python3 cfd/compare_to_polar.py <rundir>/polar.dat`.
Full instructions (and the macOS path/MPI gotchas) are in [`cfd/README.md`](cfd/README.md).

## 14. Sources

**Airframe:** [manual](https://www.manualslib.com/manual/1036892/Skywalker-X-8.html) ·
[RobotShop](https://www.robotshop.com/products/sonicmodell-skywalker-x8-2122-flying-wing-drone-fpv-complete-kit) ·
[UAVModel X8 Pro guide (archived)](https://web.archive.org/web/20260409135146/https://www.uavmodel.com/blogs/news/the-ultimate-guide-to-skywalker-x8-pro-upgraded-version-the-best-fixed-wing-uav-for-long-range-missions) ·
[UAVModel X8 Pro review](https://blog.uavmodel.com/?p=2263) ·
[UAV brochure](https://www.scribd.com/document/384820559/x8-brochure-pdf)
**Aerodynamics:** [Gryte 2018 (DOI)](https://doi.org/10.1109/ICUAS.2018.8453370) ·
[PDF](https://folk.ntnu.no/torarnj/icuasX8.pdf) ·
[Reinhardt 2022](https://hdl.handle.net/11250/3052344) ·
[Løw-Hansen 2025 flight-ID (CEAS, §4e)](https://doi.org/10.1007/s13272-025-00816-3) ·
[github.com/krisgry/x8](https://github.com/krisgry/x8)
**Real flight:** [diydrones X8 distance/endurance records](https://diydrones.com/group/x8/forum/x8-distance-endurance-records)
**Public claims (§1c):** [Palmer Luckey on the orange X8's endurance/range (X, 28 Dec 2026)](https://x.com/PalmerLuckey/status/2137694340617257270)
**Batteries:** [Molicel P50B TDS](https://www.fsaeonline.com/content/Molicel-TDS--INR-21700-P50B-80122.pdf) ·
[LG M50](https://www.batterydesign.net/lg-21700-m50/) ·
[real P50B 6S pack 206 Wh/kg](https://blog.uavmodel.com/6016-2/) ·
[Turnigy nano-tech 8400 3S](https://hobbyking.com/turnigy-nano-tech-8400mah-3s-30c-lipoly-battery-w-traxxas-connector.html)
**Battery chemistries:** [LiFePO4 vs Li-ion engineering guide (Wevolver)](https://www.wevolver.com/article/lifepo4-vs-lithium-ion-batteries-engineering-guide) ·
[LFP vs Li-polymer (Ufine)](https://www.ufinebattery.com/blog/lifepo4-battery-vs-lithium-ion-polymer-battery) ·
[Amprius 450 Wh/kg SiCore (DroneLife)](https://dronelife.com/2025/05/05/amprius-launches-450-wh-kg-sicore-lithium-ion-battery-targeting-aviation-and-defense/) ·
[Amprius 500 Wh/kg + AALTO/Zephyr (AIN)](https://www.ainonline.com/aviation-news/futureflight/2026-09-09/amprius-boosts-energy-long-endurance-drones) ·
[Amprius scale/supply (Aviation Week)](https://aviationweek.com/defense/supply-chain/amprius-launches-energy-dense-drone-batteries-commercial-scale) ·
[Li-SOCl₂ primary (Battery Design)](https://www.batterydesign.net/chemistry/lithium-thionyl-chloride-lisocl%E2%82%82/) ·
[Lyten Li-S](https://lyten.com/batteries) · [Lyten drone battery (DroneLife)](https://dronelife.com/2025/05/09/lyten-lithium-sulfur-drone-batteries-defense/)
**Weather:** [NWS Key West winds](https://www.weather.gov/key/wind_frequency) ·
[WeatherSpark Key West (monthly)](https://weatherspark.com/y/17561/Average-Weather-in-Key-West-Florida-United-States-Year-Round) ·
[NOAA normals (climate-zone)](https://www.climate-zone.com/climate/us/key-west) ·
[NWS Straits marine](https://forecast.weather.gov/shmrn.php?mz=GMZ074) ·
[Chou & Ferguson 1991](https://doi.org/10.1007/BF00122580) ·
[CAO aircraft preprint](https://doi.org/10.31223/X50Q2D) ·
[Gulf Stream VMM](https://link.springer.com/article/10.1007/s00382-021-06098-9) ·
[Duscha 2022](https://ueaeprints.uea.ac.uk/id/eprint/82487/) ·
[convective rolls](https://en.wikipedia.org/wiki/Horizontal_convective_rolls)
**Icing (§4d):** [UAV icing: leading-edge rime-ice system ID on a small fixed-wing drone (Aeronautical Journal)](https://www.cambridge.org/core/journals/aeronautical-journal/article/uav-icing-system-identification-of-leadingedge-rimeice-effects-on-a-small-fixedwing-drone/AD3B5D4E758CCF5A87B07ECF1C23EA0A) ·
[Jouvet 2019 (same X8, Greenland — an environment that *does* ice)](https://doi.org/10.3389/feart.2019.00206) ·
[NOAA Gulf Stream SST (warmest western-boundary current)](https://oceanservice.noaa.gov/facts/gulfstreamspeed.html) ·
[Key West climate normals + record lows](https://www.weather.gov/key/climate)

## 15. Repo layout

```
cross_sim.py           oracle: energy balance + wind triangle + battery tables
payload_plan.py        right-size battery to the mission -> max payload
chemistry.py           battery-chemistry options (LiPo/Li-ion/LiFePO4/Si-anode)
aero_model_check.py    parabolic polar vs the NTNU polynomial model
cfd_crosscheck.py      first-principles drag buildup vs the wind-tunnel polar (§4c)
cfd/                   runnable OpenFOAM RANS case: 3-D drag cross-check on the scan (§4c)
dlr_crosscheck.py      independent DLR/NTNU 2025 flight-ID: mass/geometry + drag note (§4e)
weather_model.py       winter winds + Gulf Stream cold-air-outbreak convection
seasonal.py            season x direction (both legs) feasibility sweep
seasonal_monthly.py    12-month x direction x chemistry min-pack sweep (§10a)
verdict.py             min-pack by condition x direction (both ways)
excrescence_drag.py    dirty-airframe parasite-drag buildup + clean/dirty re-run (§4a)
density_altitude.py    density-altitude sensitivity: range is ~ρ-independent (§4b)
icing_margin.py        leading-edge-icing rebuttal: freezing-level margin on the route (§4d)
flight_stats.py        per-flight stats from the Gazebo crossing logs (§8)
distances.py           crossing-distance provenance: haversine + nm/sm conversions (§1a)
render_model.py        render the real X8 scan + fitted hardware (OpenSCAD); export OBJ
scan_to_model.py       one-time: orient + scale a community X8 EPO scan -> assets/x8_airframe.obj
assets/x8_airframe.obj real X8 airframe (3D scan of the EPO parts), scaled to 2120 mm span
x8_planform.json       X8 outline measured from a photo; reference only — the 3D scan (x8_airframe.obj) is the model source
x8_build.py            parametric Gazebo world+model (SDF) generator (--dirty, --rho, --mesh-visual)
x8_pilot.py            sim-time fixed-wing autopilot (body-torque attitude + cruise)
run_x8.sh              headless accelerated Gazebo run harness
make_crossing_video.py render a crossing CSV to an annotated MP4 (--direction south|north)
analysis_plots.py      the static figures in plots/
AGENT.md / CLAUDE.md / SKILL.md   working guide for AI agents + humans
logs/                  oracle.csv, battery.csv, payload_plan.csv, chemistry.csv, excrescence.csv, density.csv, seasonal.csv, seasonal_monthly.csv, verdict.csv, icing_margin.csv, dlr_crosscheck.csv, distances.csv, reachability.csv, flight_stats.csv, pl_{base,half,full}.csv
plots/                 figures, x8_model_dirty.png, x8_model.obj, reachability_map.png, seasonal_monthly.png, icing_margin.png, dlr_crosscheck.png, power_validation.png, GIFs (south + _north), MP4s, arrival stills
```

---

*Simulation study of airframe/energy feasibility. The Gazebo model and oracle are
calibrated to published NTNU wind-tunnel data and a logged real X8 flight, but a
simulation is not a flight test — treat the numbers as well-anchored estimates.*
