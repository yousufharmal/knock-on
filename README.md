# Knock-On

**One-liner:** Knock-On shows what fails next, and when, after a piece of Greater Manchester's critical
infrastructure goes down: power, telecoms, water, health, emergency services, rail and payments. It is built on
public OpenStreetMap data and live hazard feeds, and it includes an optimiser that picks the few interventions
that prevent the most harm.

## The problem
Knock-On answers **NCSC Problem Book CP6: "How do we build resilience across a 'system of systems'?"**
(https://www.ncsc.gov.uk/collection/problem-book/cyber-physical/cp6-build-resilience).

The UK's critical services are not separate systems. They are one "system of systems": telecoms needs power,
payments and 999 calls need telecoms, and hospitals need power, telecoms and water. Each operator builds
resilience for its own assets, but failures travel along the links between sectors, and no single organisation
can see the whole chain. CP6 asks for three things: **modelling** how these systems interoperate so cause and
effect can be predicted; understanding the **risk** (the scale, severity and likelihood of knock-on failures, and
how risk aggregates through shared components); and learning from **other disciplines** such as natural-disaster
and major-outage research.

### Why it matters
Critical services fail together because they depend on each other. A flooded substation takes out mobile masts
within minutes or hours, depending on their batteries. Without masts, card payments, 999 access and rail
signalling go next. Water pumping and hospitals follow later as their backup runs down. Each sector plans for its
own resilience, but nobody sees the cascade.

- **North Hyde, 2025:** NESO found that network operators generally don't know which of their customers are
  critical infrastructure, and that critical infrastructure gets no priority when power is restored.
- **Lancaster, 2015:** most mobile coverage was lost within an hour of a substation flooding.

## How Knock-On addresses CP6
| CP6 strand | What Knock-On does |
|---|---|
| **Modelling** how systems interoperate, so cause and effect can be predicted | It builds a cross-sector dependency graph from public data. Each asset has a backup clock for each input it needs. Exact failure times come from an event queue. |
| **Risk**: the scale, severity and likelihood of knock-on failures, and risk aggregation | It reports impact-hours over 72 h, counts by sector, and compares random failures with loss of high-reach nodes. The greedy optimiser shows where shared components concentrate risk. |
| **Other disciplines**: lessons from natural-disaster and outage research | It uses live Environment Agency flood warnings as triggers. Outage presets are calibrated on real UK events (9 Aug 2019, North Hyde 2025, Lancaster 2015, Storm Arwen 2021). It can export tabletop-exercise injects. |

## What we built
1. **Map of about 2,400 real assets** from OSM, coloured by sector: substations in three tiers (transmission/grid
   ≥132 kV, primary 33 kV, distribution), 835 power lines, generation ≥1 MW, comms masts, exchanges, data
   centres, pumping stations, wastewater plants, water works, covered reservoirs, hospitals, fire and police stations
   and rail stations. It also has 16 **synthetic** card-payment clusters.
2. **Four ways to trigger a scenario:**
   - live EA flood warnings: substations inside a warning polygon, or within a buffer around it, fail;
   - a single substation;
   - every substation of chosen tiers in an area;
   - a postcode, looked up through postcodes.io, which fails the nearest primary substation.
3. **Time slider** at T0, 15 min, 1 h, 2 h, 4 h, 8 h, 24 h and 72 h. It updates the map (down, on backup, and arcs for
   inferred dependencies), the counters by sector, the impact score and a neutral **knock-on timeline**, for example
   "26 x Mobile/radio mast lose power, running on backup (0.02-110h clocks, median 0.41h)".
4. **Hardening optimiser:** you set a budget of N interventions. A greedy search picks "add a second feed" or
   "extend backup +24 h" actions to cut impact-hours for the current scenario, and shows before and after. The
   sidebar can show the hardened network on the map.
5. **Outage duration presets** based on real events, and a **low/typical/high backup-clock sensitivity** toggle.
   Mobile masts each get their own battery time, drawn from Ofcom's 2025 distribution.
6. **Random failures vs targeted loss** chart. It shows aggregate figures only and lists no sites.
7. **Storm and grid context:** an Open-Meteo gust forecast with an overhead-line threshold (lines turn red on the
   map if the threshold is crossed), and live GB system frequency from Elexon.
8. **Tabletop-exercise injects** export as a markdown download.
9. **Decision clock:** a row of countdown cards, one per sector, showing how long power can stay off before that
   sector starts failing (for example water at T+8h, hospitals at T+24h). Each card turns green if the chosen
   outage duration brings power back in time ("power back in time") and red if it does not ("fails before power
   returns"). Each card also says how many sites fail if power stays off, and how many failures the chosen duration prevents.
10. **One-click SITREP:** an intelligence-style situation report for the current slider time, with a BLUF, key
    judgements in UK PHIA probability language, the decision clock, recommended actions, caveats and sources.
    Likelihood is taken from how many of the low/typical/high backup profiles show the outcome
    (3 = highly likely, 2 = likely, 1 = a realistic possibility). It downloads as markdown.
11. **"Liquid glass" interface** (`style.py`) in the Deep Sea palette (#0D1B2A, #1B263B, #415A77, #778DA9,
    #E0E1DD): frosted-glass cards, a sliding segmented tab control, and sections that fade in as you scroll with
    numbers that count up. Motion is switched off for users who set reduced motion. Red, amber and green keep their
    meaning (down, on backup, power back in time).
12. **Scenario player** (first tab): an interactive, self-playing walkthrough of the scenario. Press **Play** and
    it steps from T0 to T+72h and a summary, about 3 seconds per step, with a caption card and the live map for each
    moment. Pause, step back and forward, or jump to the end. The captions are generated from the simulation
    ("Phone masts go dark: 31 telecoms sites down"), so changing the scenario, outage duration or hardening
    rewrites the story; a short outage ends with "Power is back".
    The power-line layer is off by default, because some WebGL renderers draw it as stray streaks.

## Run it
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py                  # add --server.port 8611 to pin the port
KNOCKON_OFFLINE=1 .venv/bin/streamlit run app.py  # fully offline: cached/bundled feeds only
.venv/bin/python -m pytest -q tests             # 27 tests
```
To rebuild the data from a fresh OSM extract (Geofabrik Greater Manchester, filtered with osmium-tool), run
`.venv/bin/python -I build_data.py path/to/infra.geojson`.

Docs: [intelligence brief](docs/BRIEF.md) · [graded evidence](docs/findings.md) · [pitch script](PITCH.md) ·
[slides](SLIDES.md) · [data licences](DATA_LICENSE.md)

## How it works
```
OSM GeoJSON ──build_data.py──> data/assets.json (assets + inferred deps + second-nearest "alt" feeds), data/lines.json
                                     │
config.py (types, dependency rules, BACKUP_TABLE with sources, impact weights, presets)
                                     │
trigger (EA flood polygons | substation | area | postcode) ──> engine.simulate()
   event queue: an input is lost when ALL its feeds are down → backup clock starts → asset fails at
   loss time + clock → its dependents are checked. Optional restoration at R hours: no failures after R,
   and recovery at R + restart lag.
                                     │
   summary by step, timeline events, impact-hours → optimise() (greedy, about 60 candidates per round)
                                     │
                               app.py (Streamlit + pydeck)
```
- **Inferred dependencies** (these are not real wiring):
  - Distribution substations draw power from the nearest primary, and primaries from the nearest
    transmission/grid substation.
  - Other assets draw power from the nearest distribution or primary substation.
  - Masts get backhaul from the nearest exchange.
  - Hospitals need power, telecoms (exchange) and water.
  - Police and fire need power and a mast.
  - Rail needs power and telecoms.
  - Payments need power, an exchange and a mast.
  - Covered reservoirs draw water from works or pumping stations.
- **Backup clocks are sourced** where a source exists. Each entry has a source string and a grade; the full table,
  with URLs, is in `docs/findings.md` §2. Examples:
  - mast: typical 0.25 h, with per-mast draws giving about 80% under 1 h (Ofcom 2025, A1);
  - exchange: 120 h (Ofcom 2023, A1);
  - hospital generator fuel: 200 h (HTM 06-01, A1);
  - emergency services: 72 h (E3C Arwen 2022, A1);
  - rail traction: 0 h, and signalling 3.5 h (Crossrail proxy, B2).
- Entries graded ASSUMPTION have no primary source: the water network buffer of 12 h, the hospital water and
  telecoms clocks, fallback comms for emergency services, reservoir drawdown and the 2 h rail restart lag.
- **Impact weights** are ILLUSTRATIVE proxies (people affected × criticality). Distribution substations are
  weighted as GM population divided by the number of mapped substations.
- **Dedupe:** the extract has no OSM ids, and closed ways appear twice. Knock-On ignores LineString copies for area
  assets, then merges same-type assets that are close together. Lighting masts, poles, towers, switches, rooftop
  solar and heritage railways are dropped.

## Live feeds, caching and offline fallback
Every feed tries live data first with a 6 s timeout. If that fails, it uses the last response cached in
`data/cache/`. If there is no cache, it uses a bundled **synthetic** sample in `data/samples/`. The app shows which
source it used.
- **EA flood-monitoring** (`/id/floods`, filtered to 30 km around Manchester, with each warning's polygon). When
  there are no active warnings, which was the case at build time, the app says so and uses the labelled SAMPLE
  Irwell/Mersey corridor scenario.
- **Open-Meteo** gusts for the next 72 h.
- **Elexon BMRS FREQ**, the last 30 minutes.
- **postcodes.io**, cached per postcode. M13 9PL is pre-cached.

## Limits and ethics
- **Public data only:** OSM (© OpenStreetMap contributors, ODbL), EA (OGL), Open-Meteo, Elexon and postcodes.io.
  No personal data is used. Payment clusters are synthetic.
- **The dependencies are inferred** from proximity and are not real network topology. OSM coverage of distribution
  substations is incomplete, and real grids have meshed and N-1 redundancy that a nearest-neighbour model can't
  capture.
- **No target lists:**
  - The UI uses neutral labels (asset type, a generated id and a town-level area) and shows no OSM site names.
  - The random-vs-targeted comparison is aggregate only.
  - The timeline groups events by type and area.
- **Defensive purpose:** the tool is for resilience planning and tabletop exercises.
- **Impact is a proxy, not a casualty estimate.** Restoration is all-or-nothing at R hours. Sectors don't degrade
  partially. Load transfer and mutual aid, such as mobile generators and tankers, aren't modelled.

## Next steps
- Use authoritative DNO network data (for example, Electricity North West's open data portal) instead of
  nearest-neighbour inference, and add sector-provided backup registers.
- Model partial degradation and mutual-aid logistics: generator fleets, refuelling and water tankers.
- Run a Monte Carlo over the backup distributions to report impact ranges rather than single numbers.
- Give the optimiser intervention costs, for example £20–25k per mast-hour site (Ofcom), so it works to a £ budget.
