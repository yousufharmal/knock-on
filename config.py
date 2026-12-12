"""Knock-On model configuration.

EVERY number in this file is ILLUSTRATIVE. None of it describes the real network.
Backup clocks are now sourced where a source exists (BACKUP_TABLE, with source + grade
per entry, from docs/findings.md); entries graded ASSUMPTION have no primary
source. Impact weights remain ILLUSTRATIVE. Edit in place; the app picks changes up on rerun.
"""

# ---------------------------------------------------------------------------
# Asset types: label, sector, owner class, map colour (RGB)
# ---------------------------------------------------------------------------
ASSET_TYPES = {
    "sub_transmission": {"label": "Transmission/grid substation (>=132kV)", "sector": "Electricity", "owner": "Electricity TO/DNO", "color": [255, 196, 0]},
    "sub_primary":      {"label": "Primary substation (33kV)",              "sector": "Electricity", "owner": "Electricity DNO",    "color": [255, 160, 0]},
    "sub_distribution": {"label": "Distribution substation",                "sector": "Electricity", "owner": "Electricity DNO",    "color": [240, 210, 90]},
    "power_plant":      {"label": "Generation (>=1 MW)",                    "sector": "Electricity", "owner": "Generator",          "color": [200, 120, 0]},
    "mobile_mast":      {"label": "Mobile/radio mast",                      "sector": "Telecoms",    "owner": "Mobile telecoms",    "color": [170, 90, 255]},
    "exchange":         {"label": "Telephone exchange",                     "sector": "Telecoms",    "owner": "Fixed telecoms",     "color": [120, 60, 220]},
    "data_centre":      {"label": "Data centre",                            "sector": "Telecoms",    "owner": "Fixed telecoms",     "color": [90, 40, 180]},
    "water_pumping":    {"label": "Pumping station",                        "sector": "Water",       "owner": "Water utility",      "color": [0, 150, 255]},
    "wastewater":       {"label": "Wastewater treatment",                   "sector": "Water",       "owner": "Water utility",      "color": [0, 110, 200]},
    "water_works":      {"label": "Water treatment works",                  "sector": "Water",       "owner": "Water utility",      "color": [0, 190, 230]},
    "water_storage":    {"label": "Covered reservoir / water tower",        "sector": "Water",       "owner": "Water utility",      "color": [100, 210, 255]},
    "hospital":         {"label": "Hospital",                               "sector": "Health",      "owner": "NHS / health",       "color": [255, 60, 90]},
    "fire_station":     {"label": "Fire station",                           "sector": "Emergency",   "owner": "Emergency services", "color": [255, 100, 40]},
    "police":           {"label": "Police station",                         "sector": "Emergency",   "owner": "Emergency services", "color": [60, 90, 255]},
    "rail_station":     {"label": "Rail station",                           "sector": "Rail",        "owner": "Rail",               "color": [0, 200, 120]},
    "payments":         {"label": "Card-payment cluster (SYNTHETIC)",       "sector": "Payments",    "owner": "Payments/retail",    "color": [255, 120, 200]},
}

SECTORS = ["Electricity", "Telecoms", "Water", "Health", "Emergency", "Rail", "Payments"]

# ---------------------------------------------------------------------------
# INFERRED dependencies (ILLUSTRATIVE). Not real wiring.
# For each asset type: {input kind: [provider asset types, search radius km]}.
# The asset depends on the NEAREST provider of that kind within the radius
# (falls back to nearest anywhere). A second-nearest provider is stored as the
# candidate "second feed" for the hardening optimiser.
# ---------------------------------------------------------------------------
LOCAL_POWER = ["sub_distribution", "sub_primary"]
DEPENDENCY_RULES = {
    "sub_transmission": {},
    "sub_primary":      {"power": [["sub_transmission"], 25]},
    "sub_distribution": {"power": [["sub_primary"], 10]},
    "power_plant":      {"grid": [["sub_transmission", "sub_primary"], 15]},
    "mobile_mast":      {"power": [LOCAL_POWER, 3], "backhaul": [["exchange"], 10]},
    "exchange":         {"power": [LOCAL_POWER, 3]},
    "data_centre":      {"power": [["sub_primary", "sub_transmission"], 8]},
    "water_pumping":    {"power": [LOCAL_POWER, 3]},
    "wastewater":       {"power": [LOCAL_POWER, 3]},
    "water_works":      {"power": [LOCAL_POWER, 3]},
    "water_storage":    {"water": [["water_works", "water_pumping"], 10]},
    "hospital":         {"power": [LOCAL_POWER, 3], "telecoms": [["exchange"], 10], "water": [["water_storage", "water_pumping"], 8]},
    "fire_station":     {"power": [LOCAL_POWER, 3], "telecoms": [["mobile_mast"], 5]},
    "police":           {"power": [LOCAL_POWER, 3], "telecoms": [["mobile_mast"], 5]},
    "rail_station":     {"power": [LOCAL_POWER, 3], "telecoms": [["exchange"], 10]},
    "payments":         {"power": [LOCAL_POWER, 3], "telecoms": [["exchange"], 10], "mobile": [["mobile_mast"], 5]},
}

# ---------------------------------------------------------------------------
# BACKUP CLOCKS: hours an asset keeps working after losing each input.
# ONE table, edit freely: {type: {input: (low, typical, high, source, grade)}}.
# 0 = fails immediately. "typical" is the default profile; low/high drive the
# sensitivity toggle. Sources: docs/findings.md section 2 (accessed 12 Dec 2026).
# Grades: A = government/regulator/standard, B = peer-reviewed/official industry,
# C = press/vendor; ASSUMPTION = no primary source, our modelling choice.
# ---------------------------------------------------------------------------
OFCOM23 = "Ofcom consultation on RAN power back-up, Dec 2023"
OFCOM25 = "Ofcom mobile RAN power resilience technical report, Feb 2025"
BACKUP_TABLE = {
    "sub_transmission": {},
    "sub_primary":      {"power": (0, 0, 0, "No load to serve without upstream supply (modelling choice)", "ASSUMPTION")},
    "sub_distribution": {"power": (0, 0, 0, "No load to serve without upstream supply (modelling choice)", "ASSUMPTION")},
    "power_plant":      {"grid": (0, 0, 0, "Cannot export without a grid connection (modelling choice)", "ASSUMPTION")},
    "mobile_mast":      {"power": (0, 0.25, 1, f"{OFCOM25}: ~80% of sites <1h, ~20% >=1h, ~5% >=6h; {OFCOM23}. "
                                               "Typical profile draws per-mast hours from MAST_BATTERY_DISTRIBUTION", "A1"),
                         "backhaul": (0, 0, 0, "Mast is useless without backhaul (modelling choice)", "ASSUMPTION")},
    "exchange":         {"power": (30, 120, 168, f"{OFCOM23} s4.57: 5 days typical practice at core sites "
                                                 "(high = 7 days with refuelling, ASSUMPTION)", "A1")},
    "data_centre":      {"power": (12, 24, 96, "Uptime Tier Standard 12h minimum on-site fuel; many hold 48-96h (secondary sources)", "C3")},
    "water_pumping":    {"power": (0, 12, 24, "Pumps stop at T0 with no backup (E3C 9 Aug 2019 report); customer impact after a "
                                              "12-24h network buffer (ASSUMPTION, no primary source)", "A1 + ASSUMPTION")},
    "wastewater":       {"power": (0, 8, 48, "Southern Water battery storage up to 8h at 10 wastewater sites (press); E3C 2022", "C3")},
    "water_works":      {"power": (0, 8, 48, "Water sites with battery/generator: typical 8h, high = days (Southern Water, press; E3C 2022)", "C3")},
    "water_storage":    {"water": (12, 24, 48, "Network/reservoir drawdown buffer (no primary source)", "ASSUMPTION")},
    "hospital":         {"power": (10, 200, 336, "HTM 06-01: main fuel reserve 200h at full load (clinical UPS 3h, gens in 15s); "
                                                 "high = 14 days held at Lancaster 2015 (RAEng 2016)", "A1"),
                         "telecoms": (8, 24, 48, "Fallback comms/radio (no primary source)", "ASSUMPTION"),
                         "water": (6, 12, 24, "On-site water storage (no primary source)", "ASSUMPTION")},
    "fire_station":     {"power": (0, 72, 168, "E3C Arwen 2022: 359 of 376 (~95%) emergency radio key sites stayed up on "
                                               "generators; low = the ~5% without", "A1"),
                         "telecoms": (2, 8, 24, "Fallback to radio/other masts (no primary source)", "ASSUMPTION")},
    "police":           {"power": (0, 72, 168, "E3C Arwen 2022: ~95% of emergency key sites generator-backed", "A1"),
                         "telecoms": (2, 8, 24, "Fallback to radio/other masts (no primary source)", "ASSUMPTION")},
    "rail_station":     {"power": (0, 0, 0, "Ofgem 9 Aug 2019 report: traction trips instantly; 22 of 29 tripped trains "
                                            "needed a technician reset", "A1"),
                         "telecoms": (3, 3.5, 4, "Signalling/comms UPS: Crossrail spec 3h lighting / 4h comms (proxy)", "B2")},
    "payments":         {"power": (0, 0, 0, "Card terminals/tills failed with power at Lancaster 2015 (RAEng 2016)", "B2"),
                         "telecoms": (0, 0, 0, "Inherits telecoms (RAEng 2016)", "B2"),
                         "mobile": (0, 0, 0, "Inherits telecoms (RAEng 2016)", "B2")},
}
BACKUP_PROFILES = ["low", "typical", "high"]


def backup_hours(profile="typical"):
    i = BACKUP_PROFILES.index(profile)
    return {t: {k: v[i] for k, v in d.items()} for t, d in BACKUP_TABLE.items()}


BACKUP_HOURS = backup_hours("typical")

# Per-mast battery autonomy, typical profile only (Ofcom 2025 distribution, A1):
# (share of sites, min hours, max hours). Drawn deterministically per mast id with MAST_SEED.
MAST_BATTERY_DISTRIBUTION = [(0.80, 0.0, 0.75), (0.15, 1.0, 6.0), (0.05, 6.0, 120.0)]
MAST_SEED = 2026
# high profile: every mast gets at least this many hours, plus the same tail
MAST_HIGH_FLOOR_H = 1.0

# ---------------------------------------------------------------------------
# OUTAGE DURATION PRESETS: power to the trigger assets is restored after R hours.
# Assets whose backup clock has not expired by R never fail; failed assets recover
# at R + RESTART_LAG_H[type]. None = no restoration inside the 72h horizon.
# ---------------------------------------------------------------------------
OUTAGE_PRESETS = {
    "No restoration within 72h (worst case)": {"restore_h": None, "note": "Stress test: nothing comes back inside the horizon."},
    "9-Aug-2019-type (45 min)": {"restore_h": 0.75, "note": "9 Aug 2019: lightning, 1.15m customers load-shed, supplies back in 45 min; "
                                 "22 of 29 tripped trains needed a technician reset (Ofgem, Jan 2020, A1)."},
    "North-Hyde-type (11h)": {"restore_h": 11, "note": "North Hyde, Mar 2025: 71,655 customers lost supply; Heathrow's failover "
                              "took 10-12h; critical infrastructure had no priority (NESO, Jul 2025, A1)."},
    "Lancaster-2015-type (30h)": {"restore_h": 30, "note": "Storm Desmond, Dec 2015: flooded substation cut 61k properties; most mobile "
                                  "coverage lost within an hour; card payments failed (RAEng/Lancaster Univ. 2016, B2)."},
    "Arwen-type (2-13 days)": {"restore_h": None, "note": "Storm Arwen, Nov 2021: >1m customers off, ~40k for >3 days, full restoration "
                               "13 days (Ofgem Jun 2022, A1). Beyond the 72h horizon."},
}
RESTART_LAG_H = {   # ASSUMPTION unless stated
    "rail_station": 2.0,   # technician resets after 9 Aug 2019 (Ofgem 2020, A1); 2h duration is an ASSUMPTION
}

# ---------------------------------------------------------------------------
# IMPACT WEIGHTS (ILLUSTRATIVE): people-affected proxy x criticality.
# Impact score at time t = sum of weights of assets DOWN at t.
# Impact-hours = that score integrated over the horizon.
# sub_distribution weight is derived from population / mapped substations.
# ---------------------------------------------------------------------------
GM_POPULATION = 2_870_000            # ILLUSTRATIVE (approx. Greater Manchester population)
IMPACT = {
    "sub_transmission": {"people": 0,     "criticality": 1},   # counted via downstream substations
    "sub_primary":      {"people": 0,     "criticality": 1},   # counted via downstream substations
    "sub_distribution": {"people": None,  "criticality": 1},   # None -> GM_POPULATION / count
    "power_plant":      {"people": 0,     "criticality": 1},
    "mobile_mast":      {"people": 3000,  "criticality": 1},   # coverage proxy
    "exchange":         {"people": 15000, "criticality": 1},   # lines served proxy
    "data_centre":      {"people": 20000, "criticality": 1},
    "water_pumping":    {"people": 5000,  "criticality": 1},
    "wastewater":       {"people": 20000, "criticality": 0.5},
    "water_works":      {"people": 50000, "criticality": 1},
    "water_storage":    {"people": 10000, "criticality": 1},
    "hospital":         {"people": 500,   "criticality": 20},  # beds proxy x criticality
    "fire_station":     {"people": 30000, "criticality": 1},   # station area population proxy
    "police":           {"people": 30000, "criticality": 0.5},
    "rail_station":     {"people": 3000,  "criticality": 1},   # daily footfall proxy
    "payments":         {"people": 20000, "criticality": 0.5},  # SYNTHETIC
}

# ---------------------------------------------------------------------------
# Simulation timeline
# ---------------------------------------------------------------------------
TIME_STEPS_H = [0, 0.25, 1, 2, 4, 8, 24, 72]
HORIZON_H = 72

def step_label(h):
    if h == 0:
        return "T0"
    if h < 1:
        return f"T+{int(round(h * 60))}m"
    return f"T+{h:g}h"

# ---------------------------------------------------------------------------
# Hardening options (ILLUSTRATIVE)
# ---------------------------------------------------------------------------
HARDEN_EXTRA_BACKUP_H = 24     # "extend backup": adds this many hours to every input clock of the asset
OPTIMISER_CANDIDATES = 60      # pre-filter: evaluate the top-N candidates by downstream reach

# ---------------------------------------------------------------------------
# Hazards
# ---------------------------------------------------------------------------
FLOOD_BUFFER_M = 300           # ILLUSTRATIVE: substations within this distance of a warning polygon fail
GUST_THRESHOLD_KMH = 80        # ILLUSTRATIVE: overhead line risk threshold for the storm outlook
GM_CENTRE = (53.4808, -2.2426)
GM_RADIUS_KM = 30

# Neutral area labels (town centres, approximate)
AREAS = {
    "Manchester city centre": (53.4794, -2.2453), "Salford": (53.4875, -2.2901), "Stockport": (53.4106, -2.1575),
    "Bolton": (53.5769, -2.4282), "Bury": (53.5933, -2.2966), "Oldham": (53.5409, -2.1114),
    "Rochdale": (53.6097, -2.1561), "Wigan": (53.5450, -2.6325), "Ashton-under-Lyne": (53.4880, -2.0980),
    "Altrincham": (53.3878, -2.3490), "Stretford": (53.4466, -2.3086), "Sale": (53.4242, -2.3220),
    "Leigh": (53.4976, -2.5150), "Hyde": (53.4510, -2.0790), "Wythenshawe": (53.3920, -2.2640),
    "Trafford Park": (53.4680, -2.3200), "Eccles": (53.4830, -2.3340), "Middleton": (53.5550, -2.2010),
    "Prestwich": (53.5330, -2.2840), "Didsbury": (53.4166, -2.2310), "Heywood": (53.5920, -2.2190),
    "Denton": (53.4560, -2.1150), "Cheadle": (53.3930, -2.2140), "Farnworth": (53.5450, -2.4000),
    "Westhoughton": (53.5480, -2.5240), "Horwich": (53.6010, -2.5500), "Radcliffe": (53.5610, -2.3260),
    "Ramsbottom": (53.6480, -2.3170), "Swinton": (53.5120, -2.3460), "Walkden": (53.5230, -2.3990),
    "Urmston": (53.4480, -2.3540), "Stalybridge": (53.4840, -2.0560), "Marple": (53.3940, -2.0620),
    "Hazel Grove": (53.3770, -2.1110), "Atherton": (53.5230, -2.4930), "Hindley": (53.5340, -2.5750),
    "Littleborough": (53.6440, -2.0980), "Shaw": (53.5770, -2.0940), "Failsworth": (53.5080, -2.1650),
    "Gorton": (53.4650, -2.1800), "Cheetham Hill": (53.5050, -2.2370), "Moss Side": (53.4580, -2.2480),
    "Chorlton": (53.4420, -2.2770), "Partington": (53.4190, -2.4290), "Irlam": (53.4430, -2.4230),
    "Mossley": (53.5150, -2.0410), "Romiley": (53.4140, -2.0900), "Bramhall": (53.3600, -2.1640),
    "Golborne": (53.4770, -2.5960), "Standish": (53.5860, -2.6640), "Tyldesley": (53.5130, -2.4680),
}

# SYNTHETIC payment clusters: placed at these town centres (not real sites)
PAYMENT_CLUSTER_TOWNS = [
    "Manchester city centre", "Salford", "Stockport", "Bolton", "Bury", "Oldham", "Rochdale", "Wigan",
    "Ashton-under-Lyne", "Altrincham", "Trafford Park", "Sale", "Leigh", "Hyde", "Middleton", "Eccles",
]

ATTRIBUTION = "Map data (c) OpenStreetMap contributors, ODbL. Flood warnings: Environment Agency (OGL). Weather: Open-Meteo. Frequency: Elexon BMRS."
DISCLAIMER = ("Dependencies are inferred from public data for illustration; they are not real network topology. "
              "Backup clocks are sourced where possible (see Model & assumptions); impact weights are illustrative.")
