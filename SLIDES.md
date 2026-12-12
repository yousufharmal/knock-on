# Knock-On: slide content for Canva (7 slides)

**Style:** Deep Sea palette, matching the app: background #0D1B2A, panels #1B263B / #415A77, accent #778DA9,
text #E0E1DD. Keep red for "down" and amber for "on backup". Use big numbers and one
idea per slide. Images are in `screenshots/`.

---
**1 · Title**
- KNOCK-ON
- *See the knock-on before it knocks you out.*
- Answering NCSC Problem Book CP6: "How do we build resilience across a 'system of systems'?"

**2 · Nobody owns the cascade**
- **1 in 5** UK mobile masts can run 1 hour without mains power. Only **1 in 20** can run 6 hours. (Ofcom 2025)
- Hospitals hold **200 h** of fuel. 999 masts hold **minutes**. (NHS power standard HTM 06-01; Ofcom)
- Quote: Critical infrastructure has "no priority" in the electricity framework. (NESO, North Hyde review 2025)

**3 · It has already happened** (timeline graphic)
- **Lancaster 2015:** substation flooded → mobile coverage gone within 1 h → card payments, fuel pumps, traffic lights
- **9 Aug 2019:** 45-minute outage → 22 trains needed a technician to restart them → 371 services cancelled
- **Storm Arwen 2021:** >1M customers lost power → mast batteries "depleted after a number of hours"
- **North Hyde 2025:** 1 of Heathrow's 3 supply points lost → its failover takes 10–12 h

**4 · What Knock-On does** (screenshots: 01_overview.jpg, 02_decision_clock.jpg)
1. **Maps** about 2,400 real Greater Manchester assets across 7 sectors (public OpenStreetMap data)
2. **Simulates** failure hour by hour with sourced backup clocks (time slider from T0 to T+72h)
3. **Triggers** from live Environment Agency flood warnings
4. **Optimises:** where do 5 fixes buy the most resilience?

**5 · What we found** (screenshots: 04_hardening_optimiser.jpg, 05_random_vs_targeted.jpg)
- **Duration beats trigger:** a 45-minute outage scores about 0.6M impact-hours; a 30-hour one scores about 35M
- **5 targeted second feeds cut impact by about 51%** in the flood scenario
- **Losing hubs is about 43× worse than random failures:** spend should follow dependency reach
- Water storage hours have **no public source**, which is itself a resilience gap

**6 · Who uses it, and what's next**
- **Local resilience forums:** tabletop exercises with exported injects
- **Network operators and regulators:** prioritise backup and second feeds
- **NCSC:** covers CP6's 3 strands (modelling, aggregated risk, lessons from disaster research)
- **Next:** replace inferred links with real data from network operators (e.g. Electricity North West), and add
  partial degradation and mutual-aid generators

**7 · Thank you / Q&A**
- Public data only · inferred links · no target lists
- Knock-On · QR code to the repo
