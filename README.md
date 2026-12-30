# Can a Skywalker X8 cross the Straits of Florida?

**A physics + Gazebo study of a Skywalker X8 flying wing crossing Key West → Cuba (~150 km).**

> **Short answer — yes, with caveats that matter.** A *calm-air* 150 km crossing is
> real: it was flown **end-to-end in Gazebo** and the energy model is **calibrated
> against a logged 113 km X8 flight**. But it is a **reinforced, battery-heavy**
> build; it is **wind-limited, not range-limited**; the honest **payload for the
> crossing is ~0.8–1.5 kg** depending on which airframe you believe; and the
> **typical winter trade wind — and Havana — need Li-ion, not LiPo.**

| | |
|---|---|
| **Distance** | Key West → nearest Cuban coast ≈ **150 km** (Havana ≈ 170 km) |
| **Calm crossing, flown in Gazebo** | AUW **3.66–5.16 kg**, **252–355 Wh** used, **28–49 %** battery left |
| **Cruise** | ~**12–14 m/s** TAS, **L/D ≈ 11.7**, ~**3.0–3.5 h** airborne |
| **Battery to make it** | ~**2.2 kg** pack — LiPo works only in calm; **Li-ion** for wind/Havana |
| **Which chemistry** | **Li-ion** (~225 Wh/kg pack) is the buyable best; **LiFePO4 is *worse*** (~105, weight-limited); silicon-anode (~400) is the real frontier but allocation-only |
| **Usable payload (150 km)** | **~0.84 kg** at the X8 Pro's 4.5 kg normal weight; **1.5 kg** (AUW 5.16) within its 6–8 kg max |
| **The wall** | the **crosswind trade** — worst Oct–May, calmest in summer — not energy |
| **Direction** | ~symmetric; **Cuba→KW easier in the trade**, **KW→Cuba easier behind a cold front** |

Everything below is sourced, and every talking point has the Gazebo video or the
figure that backs it rendered inline. Numbers come from two independent models that
agree, cross-checked against a real flight.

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

## 2. Two independent models (the "never trust one model" rule)

- **The oracle** — [`cross_sim.py`](cross_sim.py): a point-mass energy balance + exact
  wind triangle using the published NTNU/Gryte X8 drag polar. It answers the
  energy/wind frontier *exactly* (no simulation needed for kinematics).
- **Gazebo** — [`x8_build.py`](x8_build.py) + [`x8_pilot.py`](x8_pilot.py): a physical
  X8 flown in **Gazebo Harmonic** (gz-sim8, DART physics, the `AdvancedLiftDrag`
  wing plugin) to **check that the drag polar is real** — the one empirical input the
  verdict depends on — and to fly the crossing end-to-end.

They agree to ~5 %, and both are calibrated to a logged real flight (§5).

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
  weight, **6–8 kg structural max** ([UAVModel X8 Pro guide](https://web.archive.org/web/20260409135146/https://www.uavmodel.com/blogs/news/the-ultimate-guide-to-skywalker-x8-pro-upgraded-version-the-best-fixed-wing-uav-for-long-range-missions)).
  That reconciles the earlier "4.5 vs 8 kg" confusion (they're the *normal* vs *max* of one
  airframe), and it means **all three flown loadings (AUW 3.66 / 4.41 / 5.16 kg) fall inside
  the X8 Pro's own envelope** — base and half within normal, full within max. The guide's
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
   polar `CD = 0.0236 + CL²/(πe·AR)` with an **assumed e = 0.70** for speed.
2. [`aero_model_check.py`](aero_model_check.py) validates that approximation: over the
   cruise band the parabola matches the NTNU polynomial to a **mean ~7 %**, and the
   NTNU-implied effective Oswald is **~0.61** (so e = 0.70 is *mildly optimistic*). Any
   residual optimism is absorbed by the efficiency calibration to the real flight (§5),
   and the polar is independently cross-checked by Gazebo:

![Drag-polar validation: oracle parabola and Gazebo cruise points vs the NTNU Gryte/Reinhardt polynomial models](plots/polar_validation.png)

The three coloured dots are the **measured Gazebo cruise points** from the three full
crossings (§8). They sit on the oracle parabola and slightly *leaner* than the NTNU
polynomial — i.e. the model is conservative, not optimistic, at cruise. **L/D max ≈ 11.7.**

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

## 6. Battery reality: pack-level, not cell-level

Specific energy is **pack-level** (as-flown, including wiring/BMS/holder), which is
well below the cell-level numbers often quoted:

| Chemistry | Figure used | Basis & source |
|---|---|---|
| **LiPo** | **150 Wh/kg** | the real X8 pack (Turnigy nano-tech 8400 3S, 615 g, 93.2 Wh) = **152 Wh/kg** — [HobbyKing](https://hobbyking.com/turnigy-nano-tech-8400mah-3s-30c-lipoly-battery-w-traxxas-connector.html); mainstream 6S packs 140–160 |
| **Li-ion** | **225 Wh/kg** | best 21700 **cells** are ~260–270 Wh/kg ([LG M50](https://www.batterydesign.net/lg-21700-m50/), [Molicel P50B 260 Wh/kg](https://www.fsaeonline.com/content/Molicel-TDS--INR-21700-P50B-80122.pdf)) but a real **pack** derates ~15–25 % → a [measured P50B 6S UAV build = **206 Wh/kg**](https://blog.uavmodel.com/6016-2/). 210–235 is the realistic pack range; **250 is cell-level and is *not* used.** |

> **This correction matters.** An earlier draft used 250 Wh/kg (cell-level) for Li-ion.
> Dropping to the honest **225 Wh/kg** is what puts the full-payload crossing *at the
> edge* (§8) instead of comfortably clear — the kind of optimism worth catching.

Same pack mass, still-air range (oracle, [`logs/battery.csv`](logs/battery.csv)) — Li-ion
carries **~50 % more range per kg**, which is what unlocks wind and Havana:

| Pack | LiPo range | Li-ion range |
|---|---|---|
| 1.5 kg | 125 km | **188 km** |
| 2.0 kg | 143 km | **214 km** |
| 2.5 kg | 156 km | **234 km** |
| 3.0 kg | 166 km | **250 km** |

### Is LiPo or Li-ion the only choice?

No — but for a **weight-limited** crossing the only figure that decides a chemistry is its
**pack-level Wh/kg**. Cruise draws **< 0.5 C**, so a high C-rate buys nothing, and a pack
always derates below its cells. Ranked by what each actually delivers on the **same 2.0 kg
pack** ([`chemistry.py`](chemistry.py) → [`logs/chemistry.csv`](logs/chemistry.csv)):

| Chemistry | Pack Wh/kg | Availability | Range on 2.0 kg | Min pack to cross (calm) | For this crossing |
|---|---|---|---|---|---|
| **LiPo** | ~150 | off-the-shelf | 143 km | 2.35 kg | the hobby default |
| **Li-ion** (NMC/NCA 21700) | **~225** | off-the-shelf | **214 km** | **1.05 kg** | **best buyable choice — what this study flies** |
| **LiFePO4** (LFP) | ~105 | off-the-shelf | 100 km | never (~9.5 kg, AUW > 11 kg) | safest + longest-lived, but ~⅓ less energy → **worse** |
| **Si-anode** (Amprius SiCore) | ~400 | allocation-limited | 381 km | 0.50 kg | the real range step-up — but you can't buy it |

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
  ~400 Wh/kg at pack would let a 2 kg pack cross **~2.5× over**. The catch is **supply**: it is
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

## 7. Mass & payload budget

**Dry mass** (everything that is *not* battery or mission payload):

| Item | Mass |
|---|---|
| Airframe (EPO, reinforced) | 1.00 kg |
| 2× elevon servos | 0.06 kg |
| Motor + ESC + folding prop | 0.28 kg |
| FC + GPS/compass + RX/telemetry + wiring | 0.12 kg |
| **DRY total** | **≈ 1.46 kg** |

So **AUW = 1.46 kg + battery + payload**. For the 150 km crossing you need ~2.2 kg of
battery, and **what's left under MTOW is the payload** — which is why the payload is set
by **take-off weight, not by the structural payload rating** ([`payload_plan.py`](payload_plan.py)):

![Usable payload vs airframe MTOW, with sourced spec variants and the three flown loadings](plots/payload_budget.png)

- At the X8 Pro's **normal** take-off weight (4.5 kg), the ~2.2 kg crossing battery leaves
  **~0.84 kg of payload** — a camera-and-sensor load that crosses comfortably.
- Carrying the **full 1.5 kg** payload means **AUW 5.16 kg** — above *normal* weight but
  **well inside the X8 Pro's 6–8 kg structural max**, so it needs no custom airframe, just
  the Pro flown toward the top of its envelope.
- Even the **base** crossing (no payload, **AUW 3.66 kg**) exceeds the *stock* 3.5 kg
  airframe — a crossing X8 is a reinforced (Pro-class) machine no matter what.

## 8. The three crossings, flown in Gazebo

Three **full 150 km calm crossings** were flown on the **same 2.2 kg Li-ion pack**
(495 Wh pack / 396 Wh usable at the honest 225 Wh/kg, 20 % reserve), at three payloads.
Each GIF is the actual flight; both coastlines, the path, the clock, airspeed, power and
the draining battery are on-screen. **All three reached Cuba** — and all three are shown
**both directions**. A *calm* crossing is direction-symmetric (identical energy, time and
airspeed), so the **Cuba → Key West** run reuses the same flight data with the map flipped;
the directions only diverge **in wind**, which §10–§11 quantify.

### BASE — 0 kg payload, AUW 3.66 kg → **REACHED, 252 Wh, 49 % left**
| Key West → Cuba (southbound) | Cuba → Key West (northbound) |
|:--:|:--:|
| ![X8 base crossing southbound, no payload, reaching Cuba](plots/pl_base.gif) | ![X8 base crossing northbound, no payload, reaching Key West](plots/pl_base_north.gif) |
| [▶ full-resolution MP4](plots/pl_base.mp4) | [▶ full-resolution MP4](plots/pl_base_north.mp4) |

### HALF — 0.75 kg payload, AUW 4.41 kg → **REACHED, 304 Wh, 39 % left**
| Key West → Cuba (southbound) | Cuba → Key West (northbound) |
|:--:|:--:|
| ![X8 half-payload crossing southbound reaching Cuba](plots/pl_half.gif) | ![X8 half-payload crossing northbound reaching Key West](plots/pl_half_north.gif) |
| [▶ full-resolution MP4](plots/pl_half.mp4) | [▶ full-resolution MP4](plots/pl_half_north.mp4) |

### FULL — 1.5 kg payload (rated cap), AUW 5.16 kg → **REACHED, 355 Wh, 28 % left**
| Key West → Cuba (southbound) | Cuba → Key West (northbound) |
|:--:|:--:|
| ![X8 full-payload crossing southbound reaching Cuba](plots/pl_full.gif) | ![X8 full-payload crossing northbound reaching Key West](plots/pl_full_north.gif) |
| [▶ full-resolution MP4](plots/pl_full.mp4) | [▶ full-resolution MP4](plots/pl_full_north.mp4) |

The full-payload case crosses but **lands near the reserve** (cruising at 8.2° AoA, the
high-drag edge) — honest confirmation that 1.5 kg across 150 km is the *edge* of what a
realistic Li-ion pack does:

![Energy budget for the three crossings vs pack, usable and 20% reserve](plots/energy_budget.png)

| Run | Payload | AUW | Cruise | Gazebo drag | Oracle E | **Gazebo E** | Battery left |
|---|---|---|---|---|---|---|---|
| **BASE** | 0 kg | 3.66 kg | 12.0 m/s | 2.91 N | 269 Wh | **252 Wh** | **49 %** |
| **HALF** | 0.75 kg | 4.41 kg | 13.2 m/s | 3.50 N | 324 Wh | **304 Wh** | **39 %** |
| **FULL** | 1.50 kg | 5.16 kg | 14.2 m/s | 4.09 N | 379 Wh | **355 Wh** | **28 %** |

Gazebo burns **~6 % less** than the oracle in every run (same gap seen in the polar
sweep) — the oracle is mildly conservative, so the real margin is a touch better.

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
  consistently the easier leg (Li-ion needs ~0.5 kg less battery every season; LiPo,
  already on its structural cliff, swings a whole airframe class).
- In a **winter NW cold-front surge** it **reverses hard**: southbound KW → Cuba gets a
  ~9 m/s **tailwind and crosses on a 0.9 kg pack**, while northbound Cuba → KW meets that
  as a headwind and **cannot cross at all**.

![Seasonal trade wind by month, and Li-ion minimum pack south vs north by season](plots/seasonal_direction.png)

[`seasonal.py`](seasonal.py) → [`logs/seasonal.csv`](logs/seasonal.csv). **Bottom line:**
fly in **summer** for the lightest wind (mind the storms); go **Cuba → Key West** on a
trade-wind day or **Key West → Cuba** behind a front. The energy answer is the same order
of magnitude both ways — **wind regime moves it far more than compass heading.**

## 11. The verdict, by condition — both directions

Minimum pack that still crosses the **150 km coast leg**, and the resulting AUW, for **each
direction** (oracle, η 0.48, 20 % reserve; [`verdict.py`](verdict.py) →
[`logs/verdict.csv`](logs/verdict.csv)). Calm is identical both ways; **wind is where the
directions split.**

| Chemistry | Condition | **KW → Cuba (south)** | **Cuba → KW (north)** |
|---|---|---|---|
| **LiPo** | calm | 2.35 kg · AUW 3.81 ✅ | *same (symmetric)* |
| LiPo | ESE trade (7 m/s) | 4.30 kg · 5.76 ⚠️ near max | **2.70 kg · 4.16 ✅** |
| LiPo | strong trade (11 m/s) | ❌ never | 3.95 kg · 5.41 ⚠️ near max |
| LiPo | NW cold front (14 m/s) | **1.60 kg · 3.06 ✅** | ❌ never |
| **Li-ion** | calm | 1.05 kg · AUW 2.51 ✅ | *same (symmetric)* |
| Li-ion | ESE trade (7 m/s) | 1.90 kg · 3.36 ✅ | **1.30 kg · 2.76 ✅** |
| Li-ion | strong trade (11 m/s) | 3.25 kg · 4.71 ✅ | 1.95 kg · 3.41 ✅ |
| Li-ion | NW cold front (14 m/s) | **0.90 kg · 2.36 ✅** | ❌ never |

**Reading it:**
- **Calm is comfortable** and Gazebo-proven (§8), identical whichever way you fly.
- **The prevailing ESE trade makes _north_ (Cuba → Key West) the easier leg** — a slight
  tailwind vs a slight headwind — worth ~0.6 kg of Li-ion, or a whole airframe class for
  LiPo, which is already on its structural cliff.
- **A winter NW cold front flips it hard:** southbound KW → Cuba rides a ~9 m/s tailwind and
  crosses on a **0.9 kg** Li-ion pack, while that same front is a headwind the northbound leg
  **cannot cross at all.**
- **LiPo is wind-limited in every direction; Li-ion unlocks the hard cases** — wind, and (one
  row harder across the board) the 170 km **Havana** leg, which Li-ion still makes southbound in
  a strong trade (~4 kg pack) and LiPo never does. That is exactly the real-flight thread's own
  conclusion — now shown to hold **both ways across the Straits.**

## 12. Honest limits

- **The wind cases are oracle-only** (exact wind triangle — pure kinematics, no sim
  needed). A full Gazebo crossing *in* wind was attempted, but the throwaway autopilot
  cannot establish cruise through a wind-affected **launch** (headwind launch stalls,
  crosswind launch weathervanes). That is a limitation of the minimal pilot, **not**
  the airframe physics — flying it properly is a fixed-wing-firmware job.
- **The parabolic polar is a ~7 % approximation** to the NTNU polynomial (§4), and the
  reinforced **MTOW/payload spec is genuinely uncertain** (§3). Both are shown, not
  hidden.
- **Thermals net ~0 but add variance** (§9); a full gust/sea-state Monte-Carlo is not run.
- The study answers **airframe/energy feasibility**, not regulatory, legal, or
  airspace questions (crossing international water into Cuba is obviously those too).

## 13. Reproduce it

```bash
python3 cross_sim.py          # oracle: frontier + battery tables -> logs/
python3 payload_plan.py       # mass/payload budget at the honest densities
python3 chemistry.py          # LiPo/Li-ion/LiFePO4/Si-anode options -> logs/chemistry.csv
python3 aero_model_check.py   # parabola vs NTNU polynomial (the ~7% check)
python3 weather_model.py      # winter winds + Gulf Stream convection
python3 seasonal.py           # season x direction feasibility -> logs/seasonal.csv
python3 verdict.py            # min-pack by condition, BOTH directions -> logs/verdict.csv
python3 analysis_plots.py     # regenerate the figures in plots/
```

The northbound crossing visualizations are the same calm flight CSVs rendered with the
map flipped: `python3 make_crossing_video.py --csv logs/pl_base.csv --direction north
--out plots/pl_base_north.mp4 --auw 3.66 --payload 0 --pack-wh 495 --whkg 225 --tag BASE`
(likewise `pl_half`/`pl_full`).

The Gazebo crossings need Gazebo Harmonic (gz-sim8) + the Python gz-transport bindings;
[`run_x8.sh`](run_x8.sh) is the headless run harness and
[`make_crossing_video.py`](make_crossing_video.py) renders a crossing CSV to MP4.

## 14. Sources

**Airframe:** [manual](https://www.manualslib.com/manual/1036892/Skywalker-X-8.html) ·
[RobotShop](https://www.robotshop.com/products/sonicmodell-skywalker-x8-2122-flying-wing-drone-fpv-complete-kit) ·
[UAVModel X8 Pro guide (archived)](https://web.archive.org/web/20260409135146/https://www.uavmodel.com/blogs/news/the-ultimate-guide-to-skywalker-x8-pro-upgraded-version-the-best-fixed-wing-uav-for-long-range-missions) ·
[UAVModel X8 Pro review](https://blog.uavmodel.com/?p=2263) ·
[UAV brochure](https://www.scribd.com/document/384820559/x8-brochure-pdf)
**Aerodynamics:** [Gryte 2018 (DOI)](https://doi.org/10.1109/ICUAS.2018.8453370) ·
[PDF](https://folk.ntnu.no/torarnj/icuasX8.pdf) ·
[Reinhardt 2022](https://hdl.handle.net/11250/3052344) ·
[github.com/krisgry/x8](https://github.com/krisgry/x8)
**Real flight:** [diydrones X8 distance/endurance records](https://diydrones.com/group/x8/forum/x8-distance-endurance-records)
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

## 15. Repo layout

```
cross_sim.py           oracle: energy balance + wind triangle + battery tables
payload_plan.py        mass & payload budget (hard-cap aware)
chemistry.py           battery-chemistry options (LiPo/Li-ion/LiFePO4/Si-anode)
aero_model_check.py    parabolic polar vs the NTNU polynomial model
weather_model.py       winter winds + Gulf Stream cold-air-outbreak convection
seasonal.py            season x direction (both legs) feasibility sweep
verdict.py             min-pack by condition x direction (both ways)
x8_build.py            parametric Gazebo world+model (SDF) generator
x8_pilot.py            sim-time fixed-wing autopilot (body-torque attitude + cruise)
run_x8.sh              headless accelerated Gazebo run harness
make_crossing_video.py render a crossing CSV to an annotated MP4 (--direction south|north)
analysis_plots.py      the static figures in plots/
logs/                  oracle.csv, battery.csv, payload_plan.csv, chemistry.csv, seasonal.csv, verdict.csv, pl_{base,half,full}.csv
plots/                 figures, GIFs (south + _north), MP4s, arrival stills
```

---

*Simulation study of airframe/energy feasibility. The Gazebo model and oracle are
calibrated to published NTNU wind-tunnel data and a logged real X8 flight, but a
simulation is not a flight test — treat the numbers as well-anchored estimates.*
