#!/usr/bin/env python3
"""
Which named towns can the payload actually reach?  (issue #1)

Gary's question on the repo: "is it possible to include the launch method?" and
"get a list of named towns that the payload could theoretically reach" -- not just
the single closest point in Florida.  He also pinned the geometry down: ~153 km is
the closest Cuba->Florida crossing he can measure, and ~304 km Cuba->Homestead.

This script turns the oracle's energy budget into a REACH radius for each flown
configuration, then lists every named coastal town inside that radius from a Cuban
launch point (northbound) and from Key West (the return leg).  It is "theoretical"
in exactly one sense: it is the STILL-AIR maximum range at the best-range speed.
The Straits are wind-limited, so a realistic typical-headwind reach is shown too.

Grounding:
  * distances are great-circle (haversine) between real coordinates -- the same
    number you get measuring over water in Google Maps.
  * ranges come from cross_sim.fly_leg (the study oracle: CD0=0.0236, e=0.61,
    eta=0.48), flying a very long calm leg and reading how far the usable Wh lasts.
  * the three flown configs share the SAME 2.2 kg Li-ion pack (396 Wh usable); only
    payload changes (0 / 0.75 / 1.5 kg), so heavier = more drag = shorter reach.

Out: logs/reachability.csv, plots/reachability_map.png
Run: python3 reachability.py           (needs numpy + matplotlib for the map)

OPTIONAL fuel engines (engines.py), at the SAME all-up weights and payloads as the
electric builds with fuel in the battery's place:
     python3 reachability.py --engine turbine|glow
writes logs/reachability_<engine>.csv and plots/reachability_map_<engine>.png and
leaves the electric outputs alone.
"""
import os, csv, math, argparse
import cross_sim as cs
from distances import haversine_km, KM_PER_NM, KM_PER_SM

# ---- launch points & named destinations (decimal degrees) --------------------
# Cuban launch: Havana city, plus the TRUE closest north-coast point to Key West.
# Havana is NOT the shortest launch -- it sits ~45 km west of the nearest coast, so
# the Havana leg is ~170 km while the nearest-coast point is ~153 km (Gary's "closest
# crossing", issue #1).  That point is the north-central coast at Playa Jibacoa /
# Santa Cruz del Norte -- the same NEAREST_COAST used in distances.py.
HAVANA        = (23.1136, -82.3666)
CUBA_COAST    = (23.1700, -81.8300)     # Playa Jibacoa, Mayabeque: nearest Cuban land to Key West (~153 km)
KEY_WEST      = (24.5465, -81.7975)     # Southernmost Point buoy (same coordinate as distances.py)

# Florida targets, south -> north (the Keys, then Homestead / Miami).
FL_TOWNS = [
    ("Key West, FL",        24.5465, -81.7975),
    ("Big Pine Key, FL",    24.6698, -81.3531),
    ("Marathon, FL",        24.7137, -81.0905),
    ("Islamorada, FL",      24.9243, -80.6276),
    ("Key Largo, FL",       25.0865, -80.4473),
    ("Homestead, FL",       25.4687, -80.4776),
    ("Florida City, FL",    25.4479, -80.4792),
    ("Key Biscayne, FL",    25.6937, -80.1626),
    ("Miami, FL",           25.7617, -80.1918),
    ("Marco Island, FL",    25.9412, -81.7184),
    ("Naples, FL",          26.1420, -81.7948),
]
# Cuban targets for the return leg (from Key West, south).
CU_TOWNS = [
    ("Santa Cruz del Norte", 23.1550, -81.9280),
    ("Havana, Cuba",         23.1136, -82.3666),
    ("Mariel, Cuba",         23.0020, -82.7540),
    ("Matanzas, Cuba",       23.0411, -81.5775),
    ("Varadero, Cuba",       23.1394, -81.2890),
]

# ---- flown configurations: same 2.2 kg Li-ion pack, three payloads -----------
PACK_KG = 2.2
WHKG    = cs.CHEM['Li-ion']['whkg']            # 225 Wh/kg (pack-level)
USABLE  = cs.usable_wh(PACK_KG, WHKG)          # 396 Wh usable (20% reserve)
CONFIGS = [
    # label,            AUW kg, usable Wh,  note
    ("base  (payload 0.0 kg)", 3.66, USABLE, "no payload"),
    ("half  (payload 0.75 kg)",4.41, USABLE, "half payload"),
    ("full  (payload 1.5 kg)", 5.16, USABLE, "full payload"),
]
# Frontier configs: what it takes to reach Homestead / Miami.
SI_WHKG = cs.CHEM['Si-anode']['whkg']
FRONTIER = [
    ("MAX Li-ion pack (AUW 6.0, no payload)", 6.00,
     cs.usable_wh(6.00-cs.DRY_MASS, WHKG), "biggest structurally-allowed pack"),
    ("Si-anode pack 2.2 kg (full payload)",   5.16,
     cs.usable_wh(PACK_KG, SI_WHKG), "advanced chemistry, same mass"),
    ("Si-anode MAX pack (AUW 6.0, no payload)", 6.00,
     cs.usable_wh(6.00-cs.DRY_MASS, SI_WHKG), "absolute frontier (future chemistry)"),
]

def still_air_range_km(m, usable_wh):
    """Farthest the usable Wh carries AUW m in calm air at the best-range speed."""
    best = 0.0
    V = cs.best_range_V_still(m, cs.CD0_DEF, cs.E_DEF)
    for Vt in [V*0.9, V, V*1.1, V*1.25]:       # scan around best-range speed
        r = cs.fly_leg(m, Vt, usable_wh, 10000.0, cs.CD0_DEF, cs.E_DEF, 0.48, 0.0, 0.0)
        best = max(best, r.get('reach_km', 0.0))
    return best

def headwind_range_km(m, usable_wh, wind=7.0):
    """Reach against a pure 7 m/s HEADWIND (wind from dead ahead on the course)."""
    best = 0.0
    V = cs.best_range_V_still(m, cs.CD0_DEF, cs.E_DEF)
    for Vt in [V, V*1.1, V*1.25, V*1.4, V*1.6]:      # fly faster to claw back ground range
        r = cs.fly_leg(m, Vt, usable_wh, 10000.0, cs.CD0_DEF, cs.E_DEF, 0.48,
                       cs.COURSE_DEG, wind)          # wind_from == course => headwind
        best = max(best, r.get('reach_km', 0.0))
    return best

# ---- OPTIONAL fuel engines ----------------------------------------------------
ENGINE_CONFIGS = [        # key, AUW kg, payload kg
    ("base", 3.66, 0.0), ("half", 4.41, 0.75), ("full", 5.16, 1.5), ("max", 6.00, 0.0)]
HEADWIND = 7.0

def engine_report(key):
    import engines
    if key == "turbine":
        variants = [("turbine", engines.Turbine())]
    else:           # this engine's fuel use is unmeasured: idle-flow and BSFC bands
        variants = [("glow " + label, eng) for label, eng in engines.glow_variants()]
    towns = [(n, haversine_km(CUBA_COAST, (la, lo))) for n, la, lo in FL_TOWNS]
    print(f"== {key} from the Cuban N coast (calm / {HEADWIND:.0f} m/s headwind) ==")
    rows = []
    for name, eng in variants:
        for cfg, auw, pay in ENGINE_CONFIGS:
            fuel = auw - eng.dry_kg - pay
            rc = engines.fly(eng, auw, fuel)["km"]
            rw = engines.fly(eng, auw, fuel, HEADWIND, course=engines.WFROM)["km"]
            calm = [n.split(",")[0] for n, d in towns if rc >= d]
            head = [n.split(",")[0] for n, d in towns if rw >= d]
            print(f"  {name:16s} {cfg:5s} AUW {auw:4.2f} fuel {fuel:4.2f} kg: "
                  f"{rc:5.0f} / {rw:4.0f} km   {len(calm):2d} / {len(head):2d} towns")
            rows.append(dict(engine=name, config=cfg, auw=auw, fuel_kg=round(fuel, 2),
                             calm_km=round(rc, 1), headwind_km=round(rw, 1),
                             towns_calm="; ".join(calm) or "none",
                             towns_headwind="; ".join(head) or "none"))
    os.makedirs("logs", exist_ok=True)
    with open(f"logs/reachability_{key}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"  wrote logs/reachability_{key}.csv")

    km = {(r["engine"], r["config"]): r["calm_km"] for r in rows}
    def ring(label, name, cfg, colour):
        return ((label, 0, 0, km[(name, cfg)], 0, ""), colour)
    if key == "turbine":
        rings = [ring("turbine, base (no payload)", "turbine", "base", "#7b3fa0"),
                 ring("turbine, 6 kg max fuel", "turbine", "max", "#c994c7")]
        title = "Turbine X8 (JetCat P20-SX)"
    else:
        rings = [ring("idle 6 ml/min, 1.5 kg payload", "glow BSFC 3000, idle 6", "full", "#fc9272"),
                 ring("idle 6 ml/min, no payload", "glow BSFC 3000, idle 6", "base", "#de2d26"),
                 ring("idle 2 ml/min, no payload", "glow BSFC 3000, idle 2", "base", "#67000d")]
        title = ".35 glow X8, 1.77 kg fuel, BSFC 3000 (idle flow of this engine not measured)"
    make_map(None, out=f"plots/reachability_map_{key}.png", ring=rings,
             title=title + "\ndashed = still-air max-range rings from the Cuban N coast")

def main():
    ap = argparse.ArgumentParser(description="named-town reach")
    ap.add_argument("--engine", choices=("turbine", "glow"),
                    help="report an optional fuel engine instead of the electric builds")
    engine = ap.parse_args().engine
    if engine:
        engine_report(engine)
        return
    allcfg = CONFIGS + FRONTIER
    ranges = []
    print("Still-air max range (and typical 7 m/s headwind reach) by configuration")
    print(f"  pack {PACK_KG} kg Li-ion = {USABLE:.0f} Wh usable; oracle CD0={cs.CD0_DEF}, e={cs.E_DEF}, eta=0.48\n")
    print(f"  {'configuration':40s} {'AUW':>5} {'Wh':>5} {'calm km':>8} {'7 m/s km':>9}")
    for label, auw, whu, note in allcfg:
        rc = still_air_range_km(auw, whu); rw = headwind_range_km(auw, whu)
        ranges.append((label, auw, whu, rc, rw, note))
        print(f"  {label:40s} {auw:5.2f} {whu:5.0f} {rc:8.0f} {rw:9.0f}")

    # reachability table: distance to each town, and which configs clear it (calm)
    rows = []
    def reach_block(launch, launch_name, towns, hemi):
        print(f"\n== From {launch_name} {launch} -> {hemi} ==")
        print(f"  {'town':24s} {'km':>6} {'nmi':>6}   reachable by (still air)")
        for name, la, lo in towns:
            d = haversine_km(launch, (la, lo))
            ok = [lab.split()[0] for lab, auw, whu, rc, rw, nt in ranges if rc >= d]
            oks = ", ".join(ok) if ok else "— none (beyond every config) —"
            print(f"  {name:24s} {d:6.1f} {d/KM_PER_NM:6.1f}   {oks}")
            rows.append(dict(launch=launch_name, town=name, km=round(d,1),
                             nmi=round(d/KM_PER_NM,1), smi=round(d/KM_PER_SM,1),
                             reachable_calm=oks))
    reach_block(CUBA_COAST, "Cuban N coast", FL_TOWNS, "Florida (northbound)")
    reach_block(HAVANA,     "Havana",        FL_TOWNS, "Florida (northbound)")
    reach_block(KEY_WEST,   "Key West",      CU_TOWNS, "Cuba (southbound/return)")

    os.makedirs("logs", exist_ok=True)
    with open("logs/reachability.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=['launch','town','km','nmi','smi','reachable_calm'])
        w.writeheader(); w.writerows(rows)
    print("\n  wrote logs/reachability.csv")

    make_map(ranges)

# ---- accurate basemap: OpenStreetMap tiles + geodesic range rings -------------
R_EARTH = 6371.0088
def _gpx(lon, lat, z):
    """lon/lat -> global Web-Mercator pixel at zoom z."""
    n = 2**z; world = 256*n
    x = (lon+180.0)/360.0*world
    y = (1.0 - math.asinh(math.tan(math.radians(lat)))/math.pi)/2.0*world
    return x, y
def _dest(lat1, lon1, brg_deg, d_km):
    """Point d_km from (lat1,lon1) on bearing brg (spherical forward geodesic)."""
    ad = d_km/R_EARTH; la1 = math.radians(lat1); lo1 = math.radians(lon1); b = math.radians(brg_deg)
    la2 = math.asin(math.sin(la1)*math.cos(ad)+math.cos(la1)*math.sin(ad)*math.cos(b))
    lo2 = lo1+math.atan2(math.sin(b)*math.sin(ad)*math.cos(la1),
                         math.cos(ad)-math.sin(la1)*math.sin(la2))
    return math.degrees(la2), math.degrees(lo2)

def make_map(ranges, z=8, ring=None, title=None, out="plots/reachability_map.png"):
    """Overhead OSM basemap of the Straits with reach rings + named towns."""
    try:
        import subprocess, tempfile
        import numpy as np
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from PIL import Image
        lon0, lon1, lat0, lat1 = -83.5, -79.5, 22.5, 26.6     # bbox around the Straits
        xt0 = int(_gpx(lon0, lat1, z)[0]//256); xt1 = int(_gpx(lon1, lat0, z)[0]//256)
        yt0 = int(_gpx(lon0, lat1, z)[1]//256); yt1 = int(_gpx(lon1, lat0, z)[1]//256)
        cache = os.path.join(tempfile.gettempdir(), "osm_tiles")
        os.makedirs(cache, exist_ok=True)
        W = (xt1-xt0+1)*256; H = (yt1-yt0+1)*256
        canvas = Image.new("RGB", (W, H))
        UA = "X8-crossing-study/1.0 (research reachability map; OpenStreetMap)"
        for xt in range(xt0, xt1+1):
            for yt in range(yt0, yt1+1):
                fp = os.path.join(cache, f"{z}_{xt}_{yt}.png")
                if not os.path.exists(fp):
                    subprocess.run(["curl","-sS","-A",UA,"-o",fp,
                                    f"https://tile.openstreetmap.org/{z}/{xt}/{yt}.png"],
                                   check=True, timeout=30)
                canvas.paste(Image.open(fp).convert("RGB"), ((xt-xt0)*256, (yt-yt0)*256))
        gx0 = xt0*256; gy0 = yt0*256                           # global px of canvas top-left
        img = np.asarray(canvas)
        fig, ax = plt.subplots(figsize=(9.6, 9.0), facecolor="white")
        ax.imshow(img, extent=[gx0, gx0+W, -(gy0+H), -gy0], origin="upper")
        def P(lon, lat):                                        # lon/lat -> plot coords (y up)
            x, y = _gpx(lon, lat, z); return x, -y
        launches = [(CUBA_COAST, "launch: Cuban N coast", "r^", 13)]
        # reach rings (calm still-air) for 3 flown configs + the max-pack frontier
        optional = ring is not None           # fuel-engine map
        ring = ring or [(ranges[0], "#1b7837"), (ranges[1], "#2b8cbe"),
                        (ranges[2], "#d95f0e"), (ranges[3], "#444444")]
        for (lab, auw, whu, rc, rw, nt), col in ring:
            pts = [P(*( _dest(CUBA_COAST[0], CUBA_COAST[1], b, rc)[::-1] )) for b in range(0,361,3)]
            xs, ys = zip(*pts); ax.plot(xs, ys, ls="--", lw=1.7, color=col,
                                        label=f"{lab.split('(')[0].strip()}  {rc:.0f} km")
        for (ll, txt, mk, ms) in launches:
            ax.plot(*P(ll[1], ll[0]), mk, ms=ms, zorder=5)
        for name, la, lo in FL_TOWNS + [("Havana, Cuba",)+HAVANA, ("Key West, FL",)+KEY_WEST]:
            d = haversine_km(CUBA_COAST, (la, lo))
            col = "#333333" if optional else "#08306b" if d <= ranges[0][3] else "#777777"
            x, y = P(lo, la)
            ax.plot(x, y, "o", ms=5, color=col, zorder=4)
            ax.annotate(f"{name.split(',')[0]} ({d:.0f} km)", (x, y),
                        textcoords="offset points", xytext=(5,2), fontsize=7.6, color=col, zorder=6)
        ax.set_xticks([]); ax.set_yticks([])
        if optional:                                  # big rings must not zoom out
            ax.set_xlim(gx0, gx0+W); ax.set_ylim(-(gy0+H), -gy0)
        ax.set_title(title or "X8 reachability across the Straits of Florida\n"
                     "OSM basemap; dashed = still-air max-range rings from the Cuban N coast; "
                     "blue towns = inside the no-payload reach", fontsize=10.5)
        ax.legend(loc="lower right", fontsize=7.5, framealpha=0.9, title="still-air reach")
        ax.text(0.01, 0.01, "© OpenStreetMap contributors", transform=ax.transAxes,
                fontsize=7, color="#333", va="bottom",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.7))
        fig.tight_layout(); os.makedirs("plots", exist_ok=True)
        fig.savefig(out, dpi=135); plt.close(fig)
        print(f"  wrote {out} (OSM basemap)")
    except Exception as ex:
        print(f"  (map skipped: {ex})")

if __name__ == "__main__":
    main()
