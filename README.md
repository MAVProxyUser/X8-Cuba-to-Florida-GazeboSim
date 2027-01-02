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
> on a real flight-controller autopilot (**NinjaPilot SITL, §8a**), which will supersede the earlier hand-flown runs.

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
roughly **twice** the range. The 465 km row is the **allocation-locked Amprius SiMaxx pouch** frontier —
not a cell you can buy (§6b). But a *buyable* silicon closes much of the gap: a max-size pack of **Amprius
SA10 cells** (the retail cylindrical SiCore, ~285 Wh/kg pack — Lumenier et al., §6b) reaches **332 km** at
6 kg AUW (its `max_pack_reach_km`, [`si_anode.py`](si_anode.py) → [`logs/si_anode.csv`](logs/si_anode.csv);
same method reproduces the Li-ion 262 km and frontier 466 km rows above to ±1 km), enough to reach
**Homestead (288 km)** and graze **Miami (332)** without the pouch frontier. A 7 m/s headwind roughly **halves** every figure above, so these are optimistic ceilings, not
promises.

### With a fuel engine instead (optional)

The study's powertrain is electric. A fuel engine is an option you select at run time
(§5e); the figures above do not change. Here each engine flies at the same all-up weights
and payloads as the electric builds, with fuel in the battery's place: **base** 3.66 kg,
**half** 4.41 kg, **full** 5.16 kg with 1.5 kg payload, **max** 6.0 kg with no payload and
all the rest in fuel. Still-air reach, with the 7 m/s headwind figure in brackets, 20 %
reserve (`python3 reachability.py --engine turbine` or `--engine glow` →
[turbine](logs/reachability_turbine.csv), [glow](logs/reachability_glow.csv)):

| engine | base | half | full | max |
|---|---|---|---|---|
| turbine, JetCat P20-SX (1.33 kg kerosene; max 3.67) | 52 (36) | 51 (35) | 49 (34) | 143 (100) |
| **.35 glow + prop, idle 6 ml/min** (1.77 kg fuel; max 4.11) | **138 (81)** | **132 (80)** | **127 (78)** | **300 (183)** |
| .35 glow + prop, idle 4 | 169 (93) | 159 (90) | 150 (87) | 355 (205) |
| .35 glow + prop, idle 2 | 228 (113) | 206 (107) | 186 (102) | 447 (241) |
| .35 glow + prop, idle 0 (no part-throttle penalty) | 389 (158) | 309 (141) | 256 (128) | 639 (307) |

The "small engine" is the .35 glow of §5b. **Nothing about its fuel use has been measured**,
and the number that matters most is what it burns just to keep turning at light load. So its
rows are listed by that idle flow, at a full-throttle fuel use (BSFC) of 3000 g/kWh, and
**6 ml/min, the worst of the what-if values, is the one to quote**. BSFC matters too: at
6 ml/min, going from 1400 to 6000 g/kWh takes the base build from 196 km down to 96 km. §5d
says where these come from. Running the engine at cruise rpm off a weighed tank would
settle the idle flow.

Which builds reach each named town in still air:

| destination (km) | turbine | glow, idle 6 | idle 4 | idle 2 | idle 0 |
|---|---|---|---|---|---|
| Key West (153) | ❌ | max | base, half, max | ✅ all | ✅ all |
| Big Pine Key (174) | ❌ | max | max | ✅ all | ✅ all |
| Marathon (187) | ❌ | max | max | base, half, max | ✅ all |
| Islamorada, Key Largo (230–255) | ❌ | max | max | max | ✅ all |
| Florida City, Homestead (288–290) | ❌ | max | max | max | base, half, max |
| Marco Island (308) | ❌ | ❌ | max | max | base, half, max |
| Key Biscayne, Naples, Miami (327–332) | ❌ | ❌ | max | max | base, max |

| ![Still-air reach of the turbine X8 from the Cuban north coast](plots/reachability_map_turbine.png) | ![Still-air reach of the .35 glow X8 from the Cuban north coast](plots/reachability_map_glow.png) |
|---|---|

- **Turbine: no named town.** Even at 6 kg it stops 10 km short of Key West.
- **.35 glow: it hangs on a number nobody has measured.** At 6 ml/min, 1.77 kg of fuel
  reaches no named town; only the 4.11 kg fill at 6 kg all-up does, as far as Homestead. With
  no part-throttle penalty the same engine would reach Miami.
- At 6 ml/min, reaching a town takes about **2½ to 5 hours** over water on one engine run
  (with less idle flow the longer trips take up to 9).
- The **max** column assumes room for over 4 L of tank, which nobody has shown.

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
  build (261 km at the 6 kg structural ceiling)** and, among batteries, is cleared only by the **next-gen
  Si-anode pack (465 km)** — the cell this study flags as allocation-limited, *not* a
  hobby-shop part (§6). On buyable Li-ion a sane 2.0 kg pack reaches ~200 km (124 st.mi);
  322 km needs the frontier chemistry (or a .35 glow carrying over 4 kg of fuel that idles on
  4 ml/min or less, §1b).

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
on the real scan corroborates the wind-tunnel `CD0` to within steady-RANS accuracy (~8 %). It
confirms the zero-lift drag rather than the excrescence `ΔCD0`, which is exactly the part the
component buildup already right-sizes against the real-flight anchor; the two are complementary.

**You can also *see* it.** A full-span OpenFOAM RANS ([`cfd/flowviz/`](cfd/flowviz/)) pictures how the
hardware disturbs the flow — surface pressure coefficient `Cp` and velocity streamlines over the real
scan plus the fitted hardware. It is a **visualization only**: a coarse mesh with no boundary layers, so
it deliberately quotes **no drag number** (the quantitative penalty stays with the buildup above and the
§4c `CD0` match) — it just lets you see the excrescence drag that is otherwise only a number.

| ![Top-view surface pressure, clean airframe over the same airframe with hardware — the GPS puck, parachute pod, antenna and shroud anchors each add their own pressure signature](plots/cfd_flowviz_clean_vs_dirty.png) |
|:--:|
| **Clean (top) vs hardware-dirty (bottom)**, top-view `Cp` — the stagnation and suction each item adds is the excrescence drag made visible. |

| ![Side-view Cp with a red high-pressure stagnation face on the front of the dorsal parachute pod](plots/cfd_flowviz_cp_side.png) | ![Velocity streamlines coloured by speed, slowing and separating into the wake behind the puck and pod](plots/cfd_flowviz_streamlines.png) |
|:--:|:--:|
| Side `Cp`: the pod's red stagnation face. | Streamlines: the slowed wake behind the puck and pod. |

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

**"But on the margins — can it still *sustain altitude*?"** That is the sharper version of the
critique, and it is a **power** question, not an energy one. So [`density_altitude.py`](density_altitude.py)
answers it at the worst case — **MTOW, 6.0 kg** — computing the minimum electrical power to hold level
flight across the same density band and comparing it to the **400–800 W** electric powertrain envelope
(§5b) → [`logs/density_power_margin.csv`](logs/density_power_margin.csv):

| scenario | ρ (kg/m³) | density alt | min power to hold altitude | vs 400 W | vs 800 W |
|---|---|---|---|---|---|
| cold front | 1.252 | −230 m | 154 W | 2.6× | 5.2× |
| ISA ref | 1.225 | 0 | 155 W | 2.6× | 5.2× |
| warm winter | 1.190 | +300 m | 158 W | 2.5× | 5.1× |
| hot day | 1.163 | +540 m | 159 W | 2.5× | 5.0× |
| very hot | 1.142 | +730 m | 161 W | 2.5× | 5.0× |

Even at MTOW the altitude-hold floor is **≈ 154–161 W** — density-altitude moves it only **+5 %** from
the coldest to the hottest realistic air, and it stays **2.5–5×** under the powertrain the whole way. So
density-altitude cannot "starve" altitude-hold on this airframe: the headroom it eats into is a factor of
several, not a sliver. (The `--rho` knob below lets you re-check any density directly.)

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
at the cruise Reynolds number (≈ 3.3×10⁵). What a steady RANS on this geometry can and
cannot resolve is itself part of the story (below).

![OpenFOAM RANS: CD0 within ~8% of the wind tunnel; lift curve physical; induced-drag sign not resolved even at 13.7 M cells](plots/cfd_openfoam.png)

- **The zero-lift drag corroborates the wind tunnel to within RANS accuracy: `CD0 = 0.0216`
  vs the wind tunnel's `0.0236` (−8.4 %).** `CD0` is read at `α=0`, where there is no lift and
  so no leading-edge-suction artifact. An earlier coarse 0.8 M-cell realization had landed at
  `0.0235`; the converged 13.7 M-cell mesh lands at `0.0216`. Across both, the independent 3-D
  RANS brackets the wind-tunnel `CD0` to **within ~8 %** — a real, model-independent
  corroboration of the single most important drag number, to the accuracy a steady RANS on
  scanned foam can honestly claim. (It is *not* the sub-percent match an earlier write-up
  reported from one lucky mesh realization; a full-mesh re-run corrected that — see the
  provenance note below.)
- The **lift-curve slope** comes out `CLα ≈ 3.67 /rad` — below the thin-wing `~4.7 /rad`,
  exactly as a thick, blunt foam section should.
- **The induced-drag honesty — the one thing CFD cannot pin here.** The drag at incidence is
  the small residual of two near-canceling pressure integrals (leading-edge suction vs
  pressure recovery), and on this scanned-foam geometry a steady RANS does not resolve it —
  **not even at 13.7 M cells**. A coarse 0.8 M-cell mesh gave `CD` *falling with CL and going
  slightly negative at α=6°*; a rebuilt **13.7 M-cell mesh** (LE resolved to 1.56 mm, with
  tip- and wake-refinement boxes to carry the trailing vortex), fully converged to 4000
  iterations, gives the **same `CL = 0.42`** but `CD = −0.011` — *still negative*. The sign is
  **mesh-fragile**: `CD` is the residual of front/rear pressure forces ±0.54 in magnitude, so
  it flips between realizations of the very same 13.7 M-cell mesh. The honest conclusion is
  that a steady RANS on this geometry **cannot give a trustworthy drag-due-to-lift**, which is
  exactly why **no Oswald `e` is fit from CFD; `e = 0.61` stays anchored to the wind tunnel,
  where it belongs.** A fully converged multi-angle polar on the 13.7 M mesh (≈ 8.6 h per
  angle) is tracked as [issue&nbsp;#3](https://github.com/MAVProxyUser/X8-Cuba-to-Florida-GazeboSim/issues/3);
  it would sharpen the lift curve but, for the reason just given, cannot be expected to pin `e`.

> *Provenance (2027-01-01 full-mesh re-run): an earlier version of this section reported
> `CD0 = 0.0235` (−0.3 %) and a sign-fixed `CD = 0.0325` at `α=6°`, each from a single mesh
> realization. Rebuilding the 13.7 M-cell mesh and converging both angles to 4000 iterations
> reproduced neither: `CD0` came in at `0.0216` (−8.4 %) and the `α=6°` drag came back
> negative. The numbers here and in [`logs/cfd_openfoam.csv`](logs/cfd_openfoam.csv) are that
> re-run. No calibrated parameter (`CD0 = 0.0236`, `e = 0.61`, `η = 0.48`) was touched, and the
> crossing verdict — which uses the wind-tunnel polar, never the CFD — is unchanged.*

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
39×**. A small glow two-stroke throws most of that away. On dynamometers, engines of
0.16–7.5 cm³ (the .35 is 5.8 cm³) reach only **3–12 %** overall efficiency
([Menon & Cadou 2013](https://doi.org/10.2514/1.B34638)), and a .15 measured about **6 %** as
delivered ([Menon 2006](https://api.drum.lib.umd.edu/server/api/core/bitstreams/1e1717da-e90f-43f2-97a4-b5f6c8762e3f/content)).
BSFC 3000 g/kWh, used below, is 5.7 % engine efficiency **at full throttle**. A cruise asks
the .35 for only about 7 % of its rated power, and a throttled engine still burns fuel just to
keep turning; that idle flow is charged on top (§5d). At 6 ml/min, the worst of the what-if
values, the fuel-to-thrust efficiency at cruise falls to 1.6 %, about 28× worse than the
electric chain. The 39× energy advantage only just beats that, **and the fuel burns off** (a
bonus the battery never gets). On the **same airframe at MTOW 3.5 kg**, energy source = 1.5 kg:

| propulsion | energy source | spec. energy | overall η | still-air range | vs crossing |
|---|---|---|---|---|---|
| **electric** | LiPo 1.5 kg | 150 Wh/kg | 0.46 | **95 km** | short of 150 km |
| **.35 glow — full fuel, idle 6** | fuel 1.5 kg | 5 850 Wh/kg | 0.016 | **119 km** (×1.3) | short of 150 km |
| **.35 glow — half fuel, idle 6** | fuel 0.75 kg (+0.75 kg payload) | 5 850 Wh/kg | 0.016 | **59 km** (×0.6) | short, and short of the battery |

*Correction:* earlier versions showed 1 468 / 791 km, then 324 / 177 km. The first burned the
whole tank while the battery kept a 20 % reserve, and assumed a 20 % efficient engine. The
second charged nothing for part throttle, and computed the half-fuel case without the weight
of the payload its label claimed.

(The 95 km electric figure is for an **equal 1.5 kg pack** — deliberately the same mass as the
fuel, for an apples-to-apples read. It is *not* in tension with §8, where the LiPo *does* cross:
§8's BASE uses a **heavier ~2.4 kg big-pack** (286 Wh). That is exactly the point — electric
has to carry a heavy pack to reach 150 km. **1.5 kg of fuel reaches 119 km** at the worst-case idle
flow and 340 km with none.)

The engine is the **O.S. 35AX** named in the issue: 1.3 PS (956 W) @ 16 000 rpm, 363 g with
muffler, an 11×6 prop. **The two soft numbers are the fuel it burns per unit of work at full
throttle (BSFC) and its idle flow.** Nobody has measured either for this engine. Still-air
range in km against both (1.5 kg fuel, 20 % reserve; `powertrain.py` →
[`logs/powertrain_glow.csv`](logs/powertrain_glow.csv)):

| BSFC, g/kWh | 1400 | 2000 | 3000 | 6000 |
|---|---|---|---|---|
| engine efficiency, full throttle | 12 % | 8.6 % | 5.7 % | 2.9 % |
| what it is | best of nine engines up to 7.5 cm³ | .15, mixture leaned | .15 as delivered | low end of the nine |
| idle 0 ml/min (no penalty) | 728 | 509 | 340 | 170 |
| idle 2 ml/min | 303 | 251 | 198 | 124 |
| idle 4 ml/min | 211 | 179 | 146 | 99 |
| **idle 6 ml/min** | **170** | **144** | **119** | **84** |

So whether Gary's idea works turns on the idle flow. At BSFC 3000 a full 1.5 kg tank crosses
150 km with 2 ml/min, falls just short with 4 and is well short with 6. A bench run at cruise
rpm off a weighed tank should come before anyone believes a range figure.

**So why does the rest of the study still stand on electric?** First, the fuel burn above is
unmeasured. Second, even if it is low enough, glow moves the binding constraint: the X8 is
limited by **MTOW, structure, wind penetration and reliability**, which §7–§11 already govern and which a bigger fuel tank does nothing to
relax. And the reliability trade is real and goes the electric way: a glow two-stroke over
150 km of open water is a **single mechanical point of failure** (needle tuning, vibration,
fuel sloshing shifting CG as it empties, cold-soak at altitude, no restart-in-air), whereas
the electric stack has no moving part that can seize. The honest summary: **issue #2 is
right that fuel holds far more energy than a battery, and a .35 that idles on 2 ml/min or less
would cross with margin. What a stock .35 burns at light load is not established here,
and on an unmanned over-water leg the electric powertrain also buys reliability.**

**Has anyone actually done it?** A public search turns up **no piston-engined X8** — no
petrol, glow or nitro build, not even a proposal. Real Skywalker X8s *have* flown on
combustion power, but on small model **jet turbines**:

- [UsaRCJets maiden flight video](https://www.youtube.com/watch?v=shfzILLz3VI) (2013):
  runway takeoff on wheels, twin exhaust pipes, a few minutes of flying. It looks like the
  same airframe and day as their
  [short clip](https://www.youtube.com/watch?v=yHbmrCsfC40), which is tagged JetCat P20.
- Kolibri and P20 turbine builds on
  [RC-Network](https://www.rc-network.de/threads/skywalker-x8-mit-impeller.682628/).
- An [RC-Groups thread](https://www.rcgroups.com/forums/showthread.php?4313555-Heat-Shielding-in-EPO-aircraft)
  on heat-shielding the foam for a Kingtech K45.

None of them states a fuel load, takeoff weight or endurance. All are **jets**, though;
Gary's idea is a piston engine turning a propeller, which §5d models. The nearest real **piston**
long-endurance datapoint from this community is **CanberraUAV's** Outback Challenge aircraft —
a Desert Aircraft DA-50, later a DLE-35 petrol two-stroke
([debrief](https://discuss.ardupilot.org/t/canberrauav-outback-challenge-2016-debrief/12162)) —
but those are purpose-built **conventional** airframes at 16–22 kg. So Gary's .35-glow idea
still has **no X8 datapoint**, and a tailless EPO wing adds its own gotchas: a tiny CG window
with no tail to trim a draining tank, the airframe load limit, and vibration/heat on foam.

#### 5c. The turbine X8 flies, but not far

Since turbine X8s are real, here is what one could do, using the maker's sheet for the
[**JetCat P20-SX**](https://www.jetcat.de/en/productdetails/produkte/jetcat/produkte/Eingestellte%20Produkte%20Zubehoer/p20_sx)
(a discontinued model):

| P20-SX | full throttle | idle |
|---|---|---|
| thrust | 24 N | 0.3 N |
| fuel | 90 ml/min | 12 ml/min |

Engine 350 g, air flow 0.05 kg/s, exhaust 1 674 km/h, 2S ECU battery.

![Powertrain figure with the turbine added](plots/powertrain_turbine.png)

At the X8's cruise the engine uses under a quarter of its thrust, yet still drinks
**~30 ml/min**. **Under 1.2 %** of the fuel's energy becomes thrust power. The model
(`Turbine` in [`engines.py`](engines.py)) takes fuel flow as linear in thrust between
the sheet's two end points, a shape borrowed from a
[bench test of a larger JetCat](https://doi.org/10.1088/1757-899X/986/1/012052), and subtracts
the thrust lost to swallowing oncoming air.

[`engine_flights.py`](engine_flights.py) then flies it with its **own dry weight**: 2.33 kg
against the electric X8's 1.46 kg (engine, ECU, pump, pipes, tank and ECU battery; all but
the engine are estimates, itemised in the code). Southbound, wind from 110°, 20 % reserve,
airspeed kept within the X-8 manual's 85 km/h:

| all-up weight | kerosene / LiPo | turbine, calm | turbine, 7 m/s | turbine, 11 m/s | LiPo, calm | LiPo, 7 m/s | LiPo, 11 m/s |
|---|---|---|---|---|---|---|---|
| 3.5 kg | 1.17 / 2.04 kg | **45 km** | 40 km | 36 km | 133 km | 100 km | 71 km |
| 4.5 kg | 2.17 / 3.04 kg | **86 km** | 76 km | 68 km | 155 km | 123 km | 93 km |
| 6.0 kg | 3.67 / 4.54 kg | **143 km** | 128 km | 114 km | 173 km | 144 km | 117 km |

Kerosene needed to reach 150 km in calm air: **3.9 kg (4.8 L)**, for a **6.2 kg** aircraft.
In a 7 m/s wind it is 4.35 kg (6.7 kg all-up), and Havana's 170 km needs 4.45 kg calm. That
is past the 6 kg this study uses as its ceiling, inside the 6–8 kg maximum one vendor quotes
for the reinforced X8 Pro (§3), and nobody has shown where 5 litres of tank would go. The
LiPo column is an equal-weight comparison, not a build: it is a bare energy calculation and
says nothing about whether that pack fits.

The estimates do not rescue it. At 6 kg in calm air, 10 % installation thrust loss gives
132 km, fuel flow 14 % over the sheet (as one
[Princeton bench test](https://theses-dissertations.princeton.edu/handle/88435/dsp012n49t189z)
of a P20-SX found) gives 125 km, and a dirty airframe gives 127 km.

**Flown in Gazebo** ([`logs/gazebo_turbine.csv`](logs/gazebo_turbine.csv)), with the fuel
burning off along the way:

| all-up | kerosene | result | 20 % reserve reached | flame-out | point-mass at reserve |
|---|---|---|---|---|---|
| 3.5 kg | 1.17 kg | glided into the sea at 62 km | 47 km | 59 km | 45 km |
| 4.5 kg | 2.17 kg | glided into the sea at 115 km | 88 km | 111 km | 86 km |
| 6.0 kg | 3.67 kg | glided into the sea at 190 km | 146 km | 186 km | 143 km |
| 6.23 kg | 3.90 kg | **reached 150 km**, 0.88 kg (22 %) left | — | — | 151 km |

The flights agree with the point-mass figures to within 3 % (the simulated wing has about 4 %
less drag than the wind-tunnel polar). At the battery crossings' weights (3.66 to 5.16 kg,
1.33 kg of kerosene) the tank is dry at 63–66 km.

**What this changes:** it confirms that fuel-burning X8s exist and that the foam survives a
hot engine at least for short flights. It does **not** support the range argument: a turbine
is the wrong engine for distance, and these videos say nothing about a .35.

#### 5d. Gary's case: the .35 turning a propeller

`GlowProp` in [`engines.py`](engines.py) is the O.S. 35AX driving an 11×6 pusher through the
same propeller model as the electric chain, held to the engine's rated power and rpm. Dry
weight 1.89 kg (estimates itemised in the code).

**How the fuel is simulated.** At full throttle the engine burns BSFC × shaft power. Throttled
back it still burns fuel just to keep turning, so the flow is a Willans line, a fixed idle flow
plus a straight line up to that same full-power figure, worked out at every step:

`flow = idle + (1 − idle / full) × BSFC × P`, where `full = BSFC × 956 W`.

The tank drains, the aircraft gets lighter, the wing needs less lift, and drag and
power fall with it. In Gazebo the burned fuel's weight is cancelled by an upward force at the
centre of gravity (inertia stays at its take-off value, which does not affect cruise energy).
A flight ends on reaching the leg, or the engine stops when the tank is dry and the aircraft
glides. These flights use sea-level standard air (1.225 kg/m³); §4b treats air density
separately.

**Where the two numbers come from.** Neither is **measured for this engine**. What has been
measured on small glow engines:

- 3–12 % overall efficiency across nine engines of 0.16–7.5 cm³
  ([Menon & Cadou 2013](https://doi.org/10.2514/1.B34638); from the abstract, full text not read);
- a .15 at full throttle: about 6 % at peak power as delivered, and 2 kg/kWh (8.3 %) with the
  mixture leaned ([Menon, 2006 thesis](https://api.drum.lib.umd.edu/server/api/core/bitstreams/1e1717da-e90f-43f2-97a4-b5f6c8762e3f/content)).

Those are full-throttle figures, so four BSFC values fly: 1400, 2000, **3000** and 6000 g/kWh.
The idle flow is a what-if band of **0, 2, 4 and 6 ml/min**; nothing here measures it, and
**6, the worst, is used wherever one number is given**. For scale only: a .40 ran 6 oz of fuel
in 20 minutes at mixed throttle, about 9 ml/min averaged over the flight (Joe Wagner,
[Model Aviation, December 2004](https://library.modelaviation.com/article/engine-shop-200412)).
Km southbound with 20 % reserve, **calm / 7 m/s / 11 m/s**:

| BSFC g/kWh, idle ml/min (cruise ml/min at 3.5 kg) | 3.5 kg (1.61 kg fuel) | 4.5 kg (2.61 kg) | 6.0 kg (4.11 kg) |
|---|---|---|---|
| 3000, idle 0 (3.3) | 364 / 243 / 150 | 500 / 352 / 230 | 639 / 476 / 332 |
| 3000, idle 2 (5.7) | 210 / 158 / 114 | 317 / 243 / 181 | 447 / 354 / 270 |
| 3000, idle 4 (8.3) | 154 / 123 / 96 | 241 / 194 / 154 | 355 / 291 / 234 |
| **3000, idle 6** (11.0) | 125 / 104 / 84 | 199 / 166 / 136 | 300 / 252 / 209 |
| 1400, idle 6 (9.6) | 179 / 157 / 138 | 289 / 255 / 224 | 449 / 397 / 350 |
| 2000, idle 6 (10.1) | 151 / 130 / 110 | 243 / 209 / 178 | 373 / 322 / 276 |
| 6000, idle 6 (14.0) | 88 / 69 / 52 | 136 / 108 / 83 | 197 / 159 / 125 |
| *LiPo at the same weight* | 133 / 100 / 71 | 155 / 123 / 93 | 173 / 144 / 117 |

Fuel needed to cross 150 km southbound:

| BSFC, idle | calm | 7 m/s | 11 m/s |
|---|---|---|---|
| 3000, idle 0 | 0.60 kg | 0.95 kg | 1.65 kg |
| 3000, idle 2 | 1.15 kg | 1.55 kg | 2.15 kg |
| 3000, idle 4 | 1.60 kg | 2.00 kg | 2.55 kg |
| **3000, idle 6** | 1.95 kg | 2.40 kg | 2.90 kg |
| 1400, idle 6 | 1.40 kg | 1.55 kg | 1.75 kg |
| 2000, idle 6 | 1.60 kg | 1.90 kg | 2.20 kg |
| 6000, idle 6 | 2.95 kg | 3.85 kg | 5.10 kg |

**Fuel budget for the 150 km crossing**, alongside the battery crossings of §8: same weights and
payloads, calm air, 1.77 kg of fuel loaded (about 2 L), of which 0.35 kg is the 20 % reserve.
Each cell is **kg used / kg over the reserve**; a negative figure eats into the reserve
([`logs/flights_glow.csv`](logs/flights_glow.csv), which also has the 170 km Havana rows):

| BSFC 3000, idle ml/min | base, 3.66 kg, no payload | half, 4.41 kg, 0.75 kg | full, 5.16 kg, 1.5 kg |
|---|---|---|---|
| 0 | 0.64 / +0.77 | 0.77 / +0.65 | 0.89 / +0.52 |
| 2 | 0.97 / +0.45 | 1.06 / +0.35 | 1.16 / +0.25 |
| 4 | 1.27 / +0.15 | 1.34 / +0.08 | 1.42 / 0.00 |
| **6** | 1.53 / **−0.12** | 1.59 / **−0.18** | 1.65 / **−0.24** |

At 6 ml/min every build still reaches 150 km in calm air, but only on the reserve. Havana's
170 km leaves the base build almost nothing and runs the other two dry short of it. The same
6 ml/min at other BSFC values, kg over the reserve for base, half, full: 1400: +0.33, +0.31,
+0.29; 2000: +0.13, +0.10, +0.07; 6000: all three run dry, at 106–123 km.

**Flown in Gazebo** ([`logs/gazebo_glow.csv`](logs/gazebo_glow.csv)), the idle flow charged and
the fuel burning off as it goes. All three reached 150 km; the two at 6 ml/min did so by eating
into the reserve:

| flight | all-up | idle, ml/min | time | fuel used | fuel left | over reserve | point-mass fuel used |
|---|---|---|---|---|---|---|---|
| base, 0 kg payload | 3.66 kg | 6 | 2.8 h | 1.52 kg | 0.25 kg (14 %) | **−0.10 kg** | 1.53 kg |
| base, 0 kg payload | 3.66 kg | 4 | 3.1 h | 1.25 kg | 0.53 kg (30 %) | +0.17 kg | 1.27 kg |
| full, 1.5 kg payload | 5.16 kg | 6 | 2.6 h | 1.62 kg | 0.15 kg (8 %) | **−0.21 kg** | 1.65 kg |

The weight loss shows in the logs: from start to finish the fuel flow falls by 11 to 14 % (the
idle part does not fall) and the aircraft slows by about 1 m/s as it lightens. The flights use
1–2 % less fuel than the point-mass figures.

So what a propeller buys Gary's idea depends on the idle flow. **At 6 ml/min a .35 X8 is no
better than a LiPo at 3.5 kg** (125 against 133 km in calm air) and pulls ahead only with more
fuel aboard (300 against 173 km at 6 kg). With no part-throttle penalty it would go nearly three
times as far as the LiPo at 3.5 kg (364 km). What remains open is that measurement, the hours of
single-engine running, and the installation on a tailless foam wing.

##### Flown by the real flight code (SITL) → §8a

The throttle these fuel numbers assume can instead come from the **actual flight-controller
firmware** flying the mission — the real autopilot picks the throttle itself, and its own onboard
log gives the same crossing picture. That has its own section now, with the NinjaPilot/OpenPilot
SITL setup, the logs pulled from the flight controller, and a stats-by-flight-type summary:
**§8a**.

#### 5e. Choosing the engine

Electric is the default everywhere. A fuel engine is used only when asked for:

| to get | electric (default) | turbine | .35 glow + prop |
|---|---|---|---|
| crossing flights, point-mass | `cross_sim.py` | `engine_flights.py --engine turbine` | `engine_flights.py --engine glow` |
| named-town reach and map | `reachability.py` | `reachability.py --engine turbine` | `reachability.py --engine glow` |
| powertrain table and figure | `powertrain.py`, `powertrain_plot.py` | add `--engine turbine` | in the default output |
| Gazebo flight | `run_x8.sh …` | `… --engine turbine --fuel-kg 1.17` | `… --engine glow --fuel-kg 1.77 --glow-bsfc 3000 --glow-idle 6` |

[`run_engine_flights.sh`](run_engine_flights.sh) `turbine|glow` flies the Gazebo set. For
engine flights it also gives the simulated wing the wind-tunnel e = 0.61 (`--eff`).
[`check_electric_default.py`](check_electric_default.py) verifies that without `--engine`
the oracle and reach CSVs, the Gazebo world files and the autopilot's commands are
byte-identical to the revision before the option was added, and that the powertrain CSV
differs only in its glow fuel column (the efficiency correction of §5b).

Reproduce: [`powertrain.py`](powertrain.py) (prints the table + `logs/powertrain_vs_speed.csv`
and `logs/powertrain_glow.csv`),
[`powertrain_plot.py`](powertrain_plot.py) (the figure),
[`engine_flights.py`](engine_flights.py) (the fuel-engine flights,
`logs/flights_{turbine,glow}.csv`).
Every input — engine rating, prop sizes, fuel chemistry, motor constants — is a labelled
constant with its source or "estimate" in the code.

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

### 6b. Silicon-anode for real — specs, competition, and the DIY question

The table above collapses silicon into one round **400 Wh/kg** bar. In reality silicon is now a
*ladder* of shipping products, so [`si_anode.py`](si_anode.py) opens that bar up and runs each
real cell through the same oracle → [`logs/si_anode.csv`](logs/si_anode.csv),
[`plots/si_anode.png`](plots/si_anode.png). Vendor headline Wh/kg are **cell-level**; the crossing
flies a **pack** (cells + BMS + wiring + holder), which always derates. This study's own Li-ion
anchor is cell 265 → pack 225 = **0.85**; the **pouch** silicon rows (no hobby pack to weigh) take a
slightly harder **×0.82** derate, while **SA10 is anchored to a real pack** — the Lumenier NAV 4S2P
(118.4 Wh / 415 g) **measures 285 Wh/kg** from a ~300 Wh/kg cell (×0.95).

| Variant | Cell Wh/kg | Pack | Range on 2.0 kg | Min pack, calm | Min pack, ESE trade | Max payload @ 6 kg | Availability |
|---|---|---|---|---|---|---|---|
| LiPo *(ref)* | 150 | 150 | 133 km | 2.80 kg | never | 0.60 kg | off-the-shelf |
| Li-ion *(ref)* | 225 | 225 | 200 km | 1.15 kg | 2.05 kg | 1.91 kg | off-the-shelf |
| **Amprius SA10** (18650 cyl.) | 300 | **285** | **254 km** | 0.80 kg | 1.40 kg | 2.00 kg | **retail (FPV)** |
| Amprius SiCore (3C pouch) | 346 | 284 | 252 km | 0.80 kg | 1.40 kg | 2.00 kg | B2B (drone OEM) |
| Amprius SiCore 450 | 450 | 369 | 328 km | 0.55 kg | 1.00 kg | 2.00 kg | B2B (drone OEM) |
| Amprius SiMaxx | 500 | 410 | 365 km | 0.50 kg | 0.85 kg | 2.00 kg | allocation-limited |
| Amprius (CES '26) | 520 | 426 | 379 km | 0.50 kg | 0.80 kg | 2.00 kg | flagship |

![Silicon-anode landscape on the X8 crossing: still-air range on a 2.0 kg pack, and the smallest pack that crosses calm vs in the ESE trade](plots/si_anode.png)

- **A buyable silicon already beats Li-ion — and it's in the FPV shopping cart.** Amprius's **SA10**
  (an 18650 cylindrical SiCore cell, 4 Ah / 14.4 Wh / 48 g, ~300 Wh/kg) ships as loose cells *and*
  finished packs through the ordinary hobby channel — [Lumenier's whole NAV
  line](https://www.lumenier.com/collections/batteries), Green/Upgrade Energy, RaceDayQuads/GetFPV,
  UAVcells, Master Instruments. A measured Lumenier NAV pack is **285 Wh/kg**, **~25–30 % over graphite
  Li-ion** (225), good for **254 km** on a 2.0 kg pack (vs 200 on Li-ion). Not the frontier, but a
  *real, orderable* silicon step-up today.
- **Silicon flips the binding limit at MTOW from *energy* to payload.** On Li-ion a 6 kg X8 needs a
  **2.63 kg** pack just for the *energy* to cross, so payload tops out at **1.91 kg** — energy-limited
  (§7). On SA10 (or any denser silicon) a far smaller pack carries that energy, so you hit the X8 Pro's
  **2.0 kg rated payload** first — silicon buys *payload headroom*, not just range.
- **The *frontier* is the part that's still not buyable.** Amprius's
  [500 Wh/kg / 1,300 Wh/L cell is third-party-validated](https://www.businesswire.com/news/home/20250722309461/en/)
  and its [520 Wh/kg CES-2026 cell](https://www.ces.tech/ces-innovation-awards/2026/amprius-520-whkg-cell/)
  is billed as "the highest known of any commercial battery" — ~410–426 Wh/kg at pack (**~2.7× LiPo**),
  a 2.0 kg pack crossing **~2.4× over**. But that ultra-dense
  [SiMaxx nanowire line is allocation-limited aerospace/defense](https://www.businesswire.com/news/home/20240318850326/en/),
  and the high-energy
  [SiCore *pouch* (silicon-carbon, 346–450 Wh/kg)](https://electrek.co/2025/01/14/amprius-unveils-high-power-sicore-cell-for-evs-drones-more/),
  [launched at 450 Wh/kg](https://www.businesswire.com/news/home/20250424560971/en/), ships as B2B
  orders to drone OEMs from a U.S. pilot line — neither is a hobby-shop part. The **cylindrical**
  SA-series is.

**Who is Amprius's competition?** The split that matters is **cell-makers vs material-makers**:

| Maker | Approach | Sells | Relevance to a DIY pack |
|---|---|---|---|
| **Amprius SiMaxx** | Si nanowire (99.5–99.9 % Si) | finished **cells** | frontier density, allocation-limited → not buyable in qty |
| **Amprius SiCore** | Si-carbon ([Group14 SCC55](https://theevreport.com/group14-amprius-silicon-anode-supply-agreement)) | finished **cells** | SiCore pouch is buyable; SiMaxx Gen-1 users migrated here by end-2025 |
| **Enovix** | [3D 100 %-silicon architecture](https://www.sec.gov/Archives/edgar/data/1828318/000182831825000057/envx-20241229.htm) | finished **cells** | Amprius's primary named rival; smartphone-first form factors |
| **Sila** | Si-composite anode **material** | anode **powder** | [Mercedes G-Class design win](https://electrek.co/2023/04/04/mercedes-electric-g-wagon-will-feature-range-boosting-ev-battery/); sells powder, not cells |
| **Group14** | Si-carbon SCC55 **material** | anode **powder** | [supplies Amprius its SCC55](https://theevreport.com/group14-amprius-silicon-anode-supply-agreement) — a supplier to a rival |

(Enevate, Nexeon, StoreDot and EnPower are mostly at the material/licensing stage — not buyable
finished cells today.)

**Could we source cells and build our own Si-anode pack?** You can only build a pack from finished
**cells**, never by "rolling" one — cell-makers (Amprius, Enovix) sell finished cells; material-makers
(Sila, Group14) sell anode **powder** to cell factories, and you cannot turn powder into a cell at home.
**The pack *build* is not the wall** — spot-weld + BMS is standard RC practice. And cell sourcing is only
**half**-walled:

- **Buyable today:** the **cylindrical SiCore SA-series** — Amprius **SA10** (18650, 4 Ah) and its 21700
  6 Ah sibling, ~285–300 Wh/kg pack — sells retail as cells *and* finished packs (Lumenier, Green,
  UAVcells, RaceDayQuads/GetFPV, SHLIZONE, Master Instruments). A real ~25–30 % pack step-up over Li-ion,
  in the same cart as LiPo. (A ~24-cell 6S4P SA10 pack ≈ the study's calm-air DIY crossing pack.)
- **Still walled:** the **frontier pouch** — SiMaxx (500–520 Wh/kg) is allocation-locked aerospace/defense,
  and the high-energy SiCore *pouch* (346–450) ships as B2B drone-OEM orders from a U.S. pilot line. The
  **material-makers** (Sila, Group14) sell anode *powder*, not cells — no home route to a silicon cell.

So the honest answer: **the building is easy, and a *modest* silicon step-up is now buyable** — the
cylindrical SA10 (~285 Wh/kg pack) beats Li-ion ~25–30 % and you can order it today. What stays out of
reach is the **2–3× frontier**: the pouch cells (SiMaxx/520) are allocation-locked, so cell *sourcing* is
the wall only for the frontier, not for silicon as such. [`si_anode.py`](si_anode.py) runs every row
through the oracle.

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

## 8a. Flown on the real flight controller (NinjaPilot SITL)

Everything in §8 is flown by the study's own throwaway autopilot ([`x8_pilot.py`](x8_pilot.py)).
The stronger check is to hand the mission to the **actual flight-controller firmware** and read
its own telemetry back. **NinjaPilot** — a fork of **OpenPilot 15.02** — runs
software-in-the-loop (SITL) against the same Gazebo X8: its `FixedWingPathFollower` flies the
aircraft and sets the motor pulse and elevons itself, in place of `x8_pilot.py`. Every number
here is read from the **flight controller's own onboard log** (its `DebugLog`, pulled out of the
running firmware), not from the simulator's truth state.

- **Run it:** [`sitl/run_fixedwing.sh`](sitl/run_fixedwing.sh) — simulation aids and current
  limits in [`sitl/DESIGN.md`](sitl/DESIGN.md).
- **The raw log off the FC:** [`logs/sitl_cruise_19.fclog.jsonl`](logs/sitl_cruise_19.fclog.jsonl)
  and [`logs/sitl_cruise_22.fclog.jsonl`](logs/sitl_cruise_22.fclog.jsonl) — the flight
  controller's own onboard `DebugLog`, pulled out of the firmware and decoded to one JSON object
  per sample (`AttitudeState`, `AirspeedState`, `ActuatorCommand`, `GPSPositionSensor`, …) exactly
  as it recorded them in flight.
- **Reduced to a cruise trace:** `sitl/fc_fuel.py --extract <log>.fclog.jsonl logs/sitl_cruise_NN.csv`
  keeps the throttle pulse and airspeed the autopilot held through the steady cruise →
  [`logs/sitl_cruise_19.csv`](logs/sitl_cruise_19.csv),
  [`logs/sitl_cruise_22.csv`](logs/sitl_cruise_22.csv) (`t_s, throttle_us, airspeed_ms`), one cruise
  each at 19 and 22 m/s.
- **What reads those:** [`sitl/fc_fuel.py`](sitl/fc_fuel.py) turns the logged throttle + airspeed
  into the .35 glow engine's fuel at each idle-flow assumption →
  [`logs/sitl_fuel.csv`](logs/sitl_fuel.csv),
  [`logs/sitl_fuel_crossing.csv`](logs/sitl_fuel_crossing.csv).

### Every flight type we flew, at a glance

One row per thing actually flown in Gazebo, with its headline result. Electric is Wh on the fixed
2.2 kg Li-ion pack; the .35 glow is kg of fuel on a 1.77 kg tank; the SITL rows are the real
autopilot's own cruise, with the .35 fuel read from its log. Full **150 km calm crossing, 20 %
reserve**, unless noted. Sources: [`logs/flight_stats.csv`](logs/flight_stats.csv),
[`logs/gazebo_glow.csv`](logs/gazebo_glow.csv), [`logs/sitl_fuel.csv`](logs/sitl_fuel.csv).

| Flight type | Flown by | Payload → AUW | Cruise | Used | Over 20 % reserve | 150 km? |
|---|---|---|---|---|---|---|
| **Electric — BASE** | `x8_pilot.py` (§8) | 0 kg → 3.66 kg | 12.0 m/s | 286 Wh | **+110 Wh** | ✅ |
| **Electric — HALF** | `x8_pilot.py` (§8) | 0.75 kg → 4.41 kg | 13.2 m/s | 344 Wh | **+52 Wh** | ✅ |
| **Electric — FULL** | `x8_pilot.py` (§8) | 1.5 kg → 5.16 kg | 14.2 m/s | 403 Wh | **−7 Wh** | ✅ into reserve |
| **.35 glow — idle 4** | glow harness (§5d) | 0 kg → 3.66 kg | 13.6 m/s | 1.25 kg | **+0.17 kg** | ✅ |
| **.35 glow — idle 6** | glow harness (§5d) | 0 kg → 3.66 kg | 14.9 m/s | 1.52 kg | **−0.10 kg** | ✅ into reserve |
| **.35 glow — idle 6** | glow harness (§5d) | 1.5 kg → 5.16 kg | 16.0 m/s | 1.62 kg | **−0.21 kg** | ✅ into reserve |
| **SITL cruise** | **NinjaPilot FW follower** | cruise hold | 19.0 m/s | throttle 0.21 → 158 W (16 % rated) | 9.1–14.1 ml/min\* | cruise point |
| **SITL cruise** | **NinjaPilot FW follower** | cruise hold | 22.0 m/s | throttle 0.26 → 233 W (24 %) | 13.4–17.9 ml/min\* | cruise point |

\*The SITL rows are the autopilot holding a steady cruise, not a full leg — the sim motor is
electric and burns no fuel, so the fuel figure is the .35's flow at **BSFC 3000, idle 0→6 ml/min**
computed from the logged throttle. The autopilot has **not yet held the slower 11.5–15.5 m/s
best-range cruise**, so the end-to-end crossing fuel is taken point-mass from the same fuel line
(below), not flown leg-length. The three electric and three glow rows **are** full flown 150 km
crossings.

### The throttle the autopilot actually used

Holding cruise, the real flight code sets these — and the .35's fuel the logged throttle implies
at BSFC 3000 ([`logs/sitl_fuel.csv`](logs/sitl_fuel.csv)):

| flown by the flight code | throttle (sim motor) | .35 power | idle 0 | 2 | 4 | 6 ml/min |
|---|---|---|---|---|---|---|
| 19.0 m/s | 0.21 | 158 W (16 % of rated) | 9.1 | 10.8 | 12.4 | 14.1 ml/min |
| 22.0 m/s | 0.26 | 233 W (24 %) | 13.4 | 14.9 | 16.4 | 17.9 ml/min |

This is arithmetic on the log: the simulated wing's drag runs **7 % under the oracle's**, and the
throttle is held steady, so both are plain cruise points.

### The same crossing, from the flight code's log

The 150 km crossing read straight off the autopilot's log — **kg used / kg left over the 20 %
reserve**, BSFC 3000 — agrees with the §5d crossing table and adds the 7 m/s wind and tank-dry
cases ([`logs/sitl_fuel_crossing.csv`](logs/sitl_fuel_crossing.csv), which also carries BSFC 2000):

| build, wind | idle 0 | 2 ml/min | 4 ml/min | 6 ml/min |
|---|---|---|---|---|
| base, calm | 0.64 / +0.77 | 0.97 / +0.45 | 1.27 / +0.15 | 1.54 / **−0.12** |
| half, calm | 0.77 / +0.65 | 1.06 / +0.35 | 1.34 / +0.08 | 1.59 / **−0.18** |
| full, calm | 0.89 / +0.52 | 1.16 / +0.25 | 1.42 / 0.00 | 1.65 / **−0.24** |
| base, 7 m/s | 0.87 / +0.54 | 1.25 / +0.17 | 1.56 / **−0.15** | tank dry |
| full, 7 m/s | 1.12 / +0.29 | 1.43 / **−0.01** | 1.70 / **−0.29** | tank dry |

- **Idle flow is the number that decides the crossing.** At 4 ml/min the calm crossing holds with
  almost nothing spare; at 6 it eats into the reserve; in the 7 m/s wind it needs about 2 ml/min
  or less.
- The airplane should also cruise faster than before (base build: 11.5 m/s with no idle flow,
  15.5 m/s at 6 ml/min), since every extra minute in the air costs idle fuel.
- At 6 ml/min the .35 still **matches or beats a LiPo of the same weight and payload**: calm-air
  range 138 / 132 / 127 km (base / half / full) against the LiPo's 138 / 114 / 97 km.
- **Measure it:** run the engine at cruise rpm with the prop on, on a weighed tank. That one
  bench test replaces both the idle-flow assumption and the BSFC range.

### Limits of the SITL runs so far

The autopilot flies and logs a steady cruise, but **has not yet held 17 m/s or slower** (where
most of the fuel budget actually cruises), and the wind-affected and full best-range legs are not
yet flown end-to-end on it — so those still use the oracle/point-mass model with the same fuel
line. Flying the **M5 crossing and M6 wind** missions entirely under the autopilot is the open
follow-on (§12); the firmware itself is unchanged (the prebuilt SITL binary serves).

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

## 11a. Bonus round: *"What is the airspeed velocity of an unladen X8?"*

And now for something completely different. One pundit answered the verdict with the
bridgekeeper from *Monty Python and the Holy Grail*:

> **"What is the airspeed velocity of an unladen X8 — with LiPo's or with Li-ion?"**

[![Monty Python and the Holy Grail — "What is the airspeed velocity of an unladen swallow?" ("African or European?")](https://img.youtube.com/vi/uio1J2PKzLI/hqdefault.jpg)](https://www.youtube.com/watch?v=uio1J2PKzLI)

Like "African or European swallow?", it sounds like a trap and actually has a number. An
*unladen* X8 (no payload) still has to carry a battery, and best-range cruise speed goes as
√(wing loading) — so the chemistry enters **only through the pack's weight**:

| same 2.2 kg pack | cruise airspeed | stall | still-air range |
|---|---|---|---|
| LiPo (150 Wh/kg) | **12.3 m/s** (44 km/h) | 8.8 m/s | 139 km |
| Li-ion (225 Wh/kg) | **12.3 m/s** (44 km/h) | 8.8 m/s | **208 km** |

At equal pack weight the airspeed is **identical** — same weight, same speed. What the
chemistry changes is how *far* that speed carries you (Li-ion's 50 % higher Wh/kg → 208 vs
139 km), not how fast. So the honest answer to the bridgekeeper is: *"What do you mean? The
velocity's the same — it's the **range** that cares which cell."*

(If you pedantically hold the mission *energy* fixed instead of the pack weight, the heavier
LiPo pack — 2.92 kg vs 1.94 kg for the same 350 Wh — nudges cruise to **13.5 vs 11.9 m/s**,
about 13 % faster but shorter-legged. Either way it's ~12–13 m/s.)

And the punchline writes itself: **~12 m/s is almost exactly the cruise of a real unladen
European swallow (~11 m/s)** — so an unladen X8 very nearly *is* a laden swallow. Whether it
can carry a one-kilo coconut across the Straits is the *laden* question — that's §6b/§7, and
the answer there is "yes, on Li-ion."

Numbers trace to [`airspeed_swallow.py`](airspeed_swallow.py) → [`logs/airspeed_swallow.csv`](logs/airspeed_swallow.csv).

## 12. Honest limits

- **The wind cases are oracle-only** (exact wind triangle — pure kinematics, no sim
  needed). The throwaway autopilot that flies the calm Gazebo crossings is too fragile to
  hold cruise through a wind-affected launch, so wind crossings are not yet flown in
  Gazebo. This is a limitation of that minimal pilot, **not** the airframe physics (a real
  launch reaches flying speed regardless of wind, and a headwind only raises airspeed). The
  proper fix — flying the mission on the real fixed-wing flight controller in SITL (**§8a**) —
  is under way: it holds a steady cruise and logs its own throttle, but has not yet flown the
  slower best-range or wind legs end-to-end.
- **The drag polar is fit to the NTNU wind tunnel** (e = 0.61, ~2 % at cruise, §4) — tight,
  but still a parabola standing in for a polynomial, and the installed η = 0.48 carries its
  own ±few-% uncertainty from the single logged flight. The reinforced **MTOW/payload spec is
  genuinely uncertain** (§3).
- **Thermals net ~0 but add variance** (§9); a full gust/sea-state Monte-Carlo is not run.
- **External-hardware drag and density-altitude are modelled, not ignored** (§4a / §4b):
  the dirty-airframe ΔCD0 (+23 % CD0, upper bound) and the realistic Straits density band
  are bounded sensitivities that *sharpen* the verdict (FULL into reserve) rather than
  overturn it.
- **CFD cross-check (§4c):** an OpenFOAM RANS on the real scan reproduces `CD0` to within
  ~8 % (0.0216 vs 0.0236) and a physical lift curve; a steady RANS on foam-scan geometry does
  **not** resolve induced drag — even a faithful 13.7 M-cell rebuild gives a mesh-fragile,
  sign-flipping drag at `α=6°` — so `e` stays wind-tunnel-anchored (its physical bound is the
  `cfd_crosscheck.py` buildup). The multi-angle-polar item is closed (issue #3): the full-mesh
  re-run showed more angles cannot pin `e`.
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
python3 airspeed_swallow.py   # "airspeed velocity of an unladen X8?" (§11a) -> logs/airspeed_swallow.csv
python3 distances.py          # crossing-distance provenance: haversine, nm/sm (§1a) -> logs/distances.csv
python3 reachability.py       # named-town reach + OSM map (§1b) -> logs/reachability.csv, plots/reachability_map.png
python3 powertrain.py         # motor+prop+velocity; electric vs glow vs turbine (§5b)
python3 powertrain_plot.py    # the powertrain figure -> plots/powertrain.png
python3 check_electric_default.py   # electric default unchanged by the engine option (§5e)
# optional fuel engines (§5e); replace turbine with glow for the .35:
python3 engine_flights.py --engine turbine     # -> logs/flights_turbine.csv
python3 reachability.py --engine turbine       # -> logs/reachability_turbine.csv + map
python3 powertrain.py --engine turbine && python3 powertrain_plot.py --engine turbine
X8_PY=python3 ./run_engine_flights.sh turbine  # Gazebo -> logs/gazebo_turbine.csv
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
The full-span hardware **flow-visualization** (§4a) is a separate case in
[`cfd/flowviz/`](cfd/flowviz/): `./run.sh` builds the clean/dirty STLs, solves both, and writes
`plots/cfd_flowviz_*.png`. It is picture-only and quotes no drag number — see
[`cfd/flowviz/README.md`](cfd/flowviz/README.md).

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
**Turbine and glow (§5b, §5c):** [JetCat P20-SX specifications](https://www.jetcat.de/en/productdetails/produkte/jetcat/produkte/Eingestellte%20Produkte%20Zubehoer/p20_sx) ·
[turbine part-load bench test, JetCat P200-RX](https://doi.org/10.1088/1757-899X/986/1/012052) ·
[P20-SX static test (Princeton thesis, abstract)](https://theses-dissertations.princeton.edu/handle/88435/dsp012n49t189z) ·
turbine X8 videos [1](https://www.youtube.com/watch?v=shfzILLz3VI), [2](https://www.youtube.com/watch?v=yHbmrCsfC40) ·
[RC-Network turbine X8 thread](https://www.rc-network.de/threads/skywalker-x8-mit-impeller.682628/) ·
small glow engine efficiency: [Menon & Cadou 2013](https://doi.org/10.2514/1.B34638),
[Menon 2006 thesis](https://api.drum.lib.umd.edu/server/api/core/bitstreams/1e1717da-e90f-43f2-97a4-b5f6c8762e3f/content)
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
cfd/flowviz/           full-span OpenFOAM RANS, picture-only: clean-vs-dirty hardware Cp + streamlines (§4a)
dlr_crosscheck.py      independent DLR/NTNU 2025 flight-ID: mass/geometry + drag note (§4e)
weather_model.py       winter winds + Gulf Stream cold-air-outbreak convection
seasonal.py            season x direction (both legs) feasibility sweep
seasonal_monthly.py    12-month x direction x chemistry min-pack sweep (§10a)
verdict.py             min-pack by condition x direction (both ways)
powertrain.py          electric chain vs .35 glow (§5b); --engine turbine adds the jet
powertrain_plot.py     the powertrain figure
engines.py             OPTIONAL fuel engines: JetCat P20-SX turbine, .35 glow + prop (§5c, §5d)
engine_flights.py      crossing flights with a fuel engine; summarises its Gazebo logs
run_engine_flights.sh  Gazebo flights of the fuel engines
check_electric_default.py  regression check: electric default unchanged (§5e)
excrescence_drag.py    dirty-airframe parasite-drag buildup + clean/dirty re-run (§4a)
density_altitude.py    density-altitude sensitivity: range is ~ρ-independent (§4b)
airspeed_swallow.py    the "unladen X8" airspeed: LiPo vs Li-ion at equal pack weight (§11a)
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
sitl/                  X8 flown by the real NinjaPilot (OpenPilot 15.02) flight controller in SITL (§8a): run_fixedwing.sh, fc_fuel.py, DESIGN.md
make_crossing_video.py render a crossing CSV to an annotated MP4 (--direction south|north)
analysis_plots.py      the static figures in plots/
AGENT.md / CLAUDE.md / SKILL.md   working guide for AI agents + humans
logs/                  oracle.csv, battery.csv, payload_plan.csv, chemistry.csv, excrescence.csv, density.csv, airspeed_swallow.csv, seasonal.csv, seasonal_monthly.csv, verdict.csv, icing_margin.csv, dlr_crosscheck.csv, distances.csv, reachability{,_turbine,_glow}.csv, flight_stats.csv, powertrain_vs_speed.csv, powertrain_glow.csv, powertrain_turbine.csv, flights_{turbine,glow}.csv, gazebo_{turbine,glow}.csv, pl_{base,half,full}.csv, sitl_cruise_{19,22}.fclog.jsonl, sitl_cruise_{19,22}.csv, sitl_fuel{,_crossing}.csv
plots/                 figures, x8_model_dirty.png, x8_model.obj, reachability_map{,_turbine,_glow}.png, powertrain{,_turbine}.png, seasonal_monthly.png, icing_margin.png, dlr_crosscheck.png, power_validation.png, GIFs (south + _north), MP4s, arrival stills
```

---

*Simulation study of airframe/energy feasibility. The Gazebo model and oracle are
calibrated to published NTNU wind-tunnel data and a logged real X8 flight, but a
simulation is not a flight test — treat the numbers as well-anchored estimates.*
