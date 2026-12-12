# Knock-On: 3-minute pitch script

**Speakers:** an engineer opens (hook) and closes (impact). The coder drives the demo and explains how it works.
Before you start: the app is open on the flood scenario at T0, the "No restoration within 72h" preset is selected,
and `screenshots/` is open in a second window as a backup. If the venue Wi-Fi is bad, run it with
`KNOCKON_OFFLINE=1`.

---

### 0:00–0:25 · Hook (engineer) · Slides 1 → 2
> "In Lancaster in 2015, one flooded substation took out power to 61,000 properties, and **most mobile coverage was
> gone within an hour**. Card payments, petrol pumps and traffic lights went next. Why? Ofcom says only about **one
> UK mast in five** can run for an hour without mains power. Hospitals must hold **200 hours** of fuel; the masts
> patients use to call 999 often hold minutes. Every sector plans for itself. **Nobody owns the cascade.**
> That's NCSC problem CP6. So which of Greater Manchester's services fail when the Irwell floods, and in what order?"

### 0:25–1:55 · Demo (coder) · live app
Follow the README's **90-second demo path**:
1. Flood scenario, then read the amber "inferred dependencies" banner aloud. (15s)
2. Drag the time slider to T+15m, T+2h and T+24h. The cascade spreads from substations to masts, rail and water.
   (25s)
3. Outage preset: 9-Aug-2019 (45 min) gives about 0.6M impact-hours, and Lancaster-type (30h) gives about 35M.
   "**Duration beats trigger.**" (15s)
4. Hardening optimiser, budget 5: impact-hours drop by **about 51%**. Tick "Show the hardened network". (20s)
5. Random vs targeted: about **43×**. Then click Export injects for the tabletop exercise. (15s)

### 1:55–2:25 · How it works (coder) · Slide 4
> "About 2,400 real assets come from OpenStreetMap: substations, masts, exchanges, water sites, hospitals and rail.
> We linked them into a cross-sector dependency graph. Every asset gets a **sourced backup clock**: Ofcom for masts,
> the NHS power standard (HTM 06-01) for hospitals, and Ofcom's 5-day figure for exchanges. Live Environment Agency
> flood warnings can start the cascade. A greedy optimiser finds where five interventions buy the most resilience.
> All data feeds are cached, so it runs offline."

### 2:25–2:50 · Impact (engineer) · Slide 5
> "It covers CP6's three strands: modelling, aggregated risk, and lessons from Lancaster, 9 August 2019 and Storm
> Arwen. A local resilience forum can run it as a tabletop exercise today. The policy lesson: **spend should follow
> dependency reach, not asset count.** Losing a few high-reach hubs is many times worse than random failures."

### 2:50–3:00 · Close (engineer) · Slide 6
> "Public data only, the links are inferred, and there are no target lists. We'd love a network operator such as
> Electricity North West to swap our inferred links for real ones. Knock-On: see the knock-on
> before it knocks you out."

---
## Likely judge questions
- **"Are these real dependencies?"** No. They're inferred from geography (nearest supplying asset). The method is
  the contribution. Real topology from operators would replace the inferred links. NESO is now mapping these
  dependencies (DESNZ, Nov 2025).
- **"Where do the backup hours come from?"** The Model & assumptions tab lists every value with its source and
  Admiralty grade. Masts: Ofcom (about 20% of sites ≥1h, about 5% ≥6h). Hospitals: HTM 06-01 (200h of fuel).
  Water storage has **no published source**, so it's marked as an ASSUMPTION, and that's a finding in itself.
- **"Isn't a map of weak points dangerous?"** The app uses public OSM data only. Links are inferred, IDs are
  generated, and it doesn't rank real named sites. The random-vs-targeted view is aggregate only.
- **"Why not just add batteries everywhere?"** Ofcom estimates £0.9–1.8bn for 1h at every mast. The optimiser
  shows *where* the money matters most.
- **"How is impact measured?"** It's an illustrative weighted proxy (impact-hours), not casualties. We compare
  scenarios relative to each other, not as absolute numbers.

Sources: `docs/findings.md` items 1, 4, 16, 17, 19, 23, 28 and 29.
