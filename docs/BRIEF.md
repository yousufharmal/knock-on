# Knock-On: building resilience across a "system of systems" (NCSC Problem Book CP6)

**Classification:** Unclassified (public sources) · **Date:** 12 Dec 2026 · **Time:** 12:33 GMT
**For:** NCSC CP6 reviewers, LRFs and network operators · **Sources:** `docs/findings.md`; [Fn] means finding n there, graded A–C / 1–6

## BLUF
UK critical national infrastructure (CNI) is only as resilient as its weakest dependency, not its strongest asset. A power cut reaches telecoms within minutes to hours, because only about 20% of masts have 1 h or more of backup [F1]. Hospitals must hold 200 h of generator fuel [F23]. Payments, 999 access and coordination all depend on those same masts. Nobody owns the cascade as a whole: critical infrastructure has no priority in the electricity framework, and network operators generally don't know which of their customers are CNI [F17]. **We assess with moderate confidence** that mapping dependencies and modelling backup clocks is a practical, low-cost first step. Knock-On is our prototype of that step for Greater Manchester.

## Key judgements
1. **In a regional power outage longer than 1 h, it is highly likely (80–90%) that mobile telecoms is the first widespread cross-sector failure.** *Moderate confidence.* Ofcom reports that about 80% of masts have less than 1 h of backup and only about 5% have 6 h or more [F1]. Some operators keep only 10–15 min [F2]. In Lancaster in 2015, most mobile coverage was gone within an hour [F16]. During Storm Arwen, mast batteries were "depleted after a number of hours" [F11]. Confidence is moderate rather than high for three reasons: the backup figures are national, not specific to Greater Manchester; operators vary widely [F3]; and we read Ofcom's 2026 guidance only through press reporting [F8, C2]. Water booster pumps without backup can fail sooner (9 Aug 2019) [F15], but that failure is local, not widespread.
2. **In a large outage, it is almost certain (≥95%) that grid restoration will take longer than most dependent assets can run on backup.** *High confidence for telecoms; low for water.* The Electricity System Restoration Standard (ESRS) targets 60% of demand within 24 h and 100% within 5 days, with compliance due only on 31 Dec 2026 [F22]. The National Risk Register (NRR) 2025 allows up to 7 days for full restoration, and months for some services [F20]. Typical backup is 0.25 h for a mast, 4 h for a street cabinet, 3 h for hospital clinical UPS and 3 h for emergency lighting [F1, F6, F16, F23]. For water, the buffer before taps run dry is **our assumption** (12–24 h); there is no national standard for backup hours at pumping stations [F24].
3. **It is likely (55–75%) that the gap in cross-sector visibility persists until NESO's dependency mapping is delivered and shared with operators and LRFs.** *Moderate confidence.* NESO itself identified the gap [F17]. The mapping and the Energy Resilience Strategy were both announced for 2026 [F19], but we have not confirmed either has been delivered (see Gaps).
4. **It is likely (55–75%) that targeted loss of hub sites causes far more damage than the same number of random failures.** *Moderate confidence.* Network science shows that hub-dominated networks are robust to random loss but fragile to targeted loss [F28]. Interdependent networks cascade iteratively [F29]. A single power failure at one core telecoms site took down 582 mast sites [F30]. Confidence is moderate because UK CNI topology has not been shown to match the theoretical models.
5. **It is highly likely (80–90%) that even short outages cause long knock-on effects wherever failover is manual or untested.** *High confidence.* On 9 Aug 2019 the power was back within 45 min. But 22 trains needed a technician to restart them, 371 rail services were cancelled, and booster pumps failed to switch to backup [F13–F15]. At Heathrow, losing one supply point triggered a failover that takes 10–12 h [F17].

> **Case studies: how the cascade ran**
> - **Lancaster, Dec 2015 [F16, B2]:** flooded substation → 61k properties lose power → mobile coverage mostly gone within 1 h → card payments, fuel pumps and traffic lights fail → emergency lighting runs out at about 3 h → A&E overloaded as the main source of information.
> - **9 Aug 2019 [F13–15, A1]:** lightning → 1,990 MW lost against 1,000 MW of reserve → load shedding cuts 1.15m customers → power back in 45 min → trains needing a manual reset, 371 rail services cancelled, water pressure lost for 3,000 customers.
> - **Storm Arwen, Nov 2021 [F9–12, A1]:** more than 1m customers lose power, about 40k for over 3 days → thousands of mast sites lose power → mobile generators in use rise from 253 to 664 → 95% of emergency-services radio sites stay up on generators → 50k water customers at risk, 2k lose supply.
> - **North Hyde, Mar 2025 [F17, A1]:** substation fire → 71,655 customers lose power → Heathrow loses 1 of its 3 supply points → 10–12 h failover. About 270k journeys were disrupted [F18, **C3, press only**].

## Evidence (selected; full list in findings.md)
| # | Fact | Source | Grade |
|---|---|---|---|
| F1 | About 20% of masts have ≥1 h of backup; about 5% have ≥6 h | Ofcom technical report 2025 | A1 |
| F4 | Giving every feasible mast 1 h of backup would cost £0.9–1.8bn | Ofcom 2023 / 2025 | A1 |
| F5 | About 90% of power outages last 3 min to 3 h | Ofcom citing Ofgem | A2 |
| F17 | CNI has no priority; network operators don't know which customers are CNI; 12 recommendations | NESO North Hyde review 2025 | A1 |
| F20 / F22 | Grid restoration takes up to 7 days (NRR 2025); ESRS targets 24 h for 60% and 5 days for 100% | Cabinet Office; NESO | A1 |
| F23 | Hospitals: generators restore power in 15 s; 200 h of fuel | HTM 06-01 | A1 |
| F24 | Water: ≥10 L per person per day within 24 h; no national standard for pumping backup | Defra SEMD | A1/A2 |
| F28–29 | Hub fragility; cascades between interdependent networks | Nature 2000, 2010 | B1 |
| F30 | 25.3% of telecoms incidents were power-related; one core site took down 582 masts | Ofcom 2023 | A1 |

## Alternative hypotheses (lightweight ACH)
- **"The grid is reliable, so cascades are rare."** *Partly true.* About 90% of outages last under 3 h [F5]. But masts fail inside that window [F1], and the remaining 10% are the events that do the damage [F9, F16]. Reliability lowers how often cascades happen, not how bad they are.
- **"Each sector's own resilience rules are enough."** *Weaker.* Each sector's standard covers its own assets: hospitals 200 h [F23], 999 on digital landlines ≥1 h [F7]. None covers the links between sectors. A Lancaster hospital with 14 days of fuel was still overloaded once the networks around it failed [F16].
- **"Put batteries everywhere."** *Partial.* Giving every feasible mast 1 h would cost £0.9–1.8bn [F4] and still falls short of the 24 h–5 day restoration targets [F22]. Targeting hubs [F28, F30] is very likely to buy more resilience per pound. That is the case for Knock-On's optimiser, but we have not yet quantified it.

## Intelligence gaps
- **Water storage hours** and the share of pumping stations with generators are **unverified**, so Knock-On treats them as assumptions.
- **Ofcom's 2026 guidance** was read via ISPreview only [F8, C2], and the primary PDF is needed.
- The grid-failure entry in **NRR 2026** is unverified [F21], so the 2025 figures are used.
- **Rail signalling and data centres** have proxy figures only [F26 C3, F27].
- **Payments** evidence is anecdotal [F16].
- **Specific to Greater Manchester:** we have no site-level backup data. Knock-On's links are *inferred* from OpenStreetMap proximity and asset type, not confirmed by operators.
- **Not yet read:** Electricity North West's work on infrastructure dependencies (Greater Manchester's network operator), and the Oxford ITRC and RAEng reports. Whether NESO's mapping has been delivered is also unknown.

## Recommendations (prioritised)
1. **NESO and network operators (including Electricity North West):** build a register of critical customers with restoration priority, as NESO itself identified [F17, F19]. *Knock-On's dependency map* shows the format: assets, who feeds whom, and how confident each link is.
2. **Ofcom and mobile operators:** focus backup on hubs and on masts serving critical sites rather than applying one uniform figure [F4, F30]. *Knock-On's hardening optimiser* ranks sites for a fixed budget.
3. **Water companies:** share pumping and storage autonomy hours with local resilience forums (LRFs), and test that booster pumps fail over to backup [F15, F24]. Each real figure replaces one of *Knock-On's assumed backup clocks*.
4. **LRFs (for example Greater Manchester):** run exercises against the *backup-clock timeline* (which asset fails at which hour) using *tabletop injects* from the four case studies. Use a *live flood trigger* to pre-position generators before the clocks run out, as the jump from 253 to 664 generators in Arwen illustrates [F10].
5. **NCSC:** use Knock-On as a reference for CP6. The dependency graph and backup clocks address *modelling*; single points of failure and the optimiser address *risk*; the real-event presets address *other disciplines*.

**What Knock-On does (prototype, in build; no results claimed):** it maps Greater Manchester infrastructure from public OpenStreetMap data, infers the dependencies between assets, gives each asset a sourced backup clock, and replays outage scenarios hour by hour.
**Ethics:** we use public data only, label inferred links as inferred, and produce no target lists. We publish no ranking of vulnerable sites; any hub analysis stays aggregate unless an authorised operator is involved.

---
*Scales: PHIA: remote chance ≤5% · highly unlikely 10–20% · unlikely 25–35% · realistic possibility 40–50% · likely 55–75% · highly likely 80–90% · almost certain ≥95%. Admiralty: reliability A–F, credibility 1–6 (C means press or vendor).*

## 5-bullet speaking version (3-minute pitch)
1. **The problem:** UK infrastructure is as strong as its weakest dependency. Hospitals must hold 200 h of fuel, but only about 1 in 5 of the masts patients use to call 999 can run for an hour without mains power (Ofcom).
2. **It has happened:** in Lancaster, mobile coverage was mostly gone within an hour. On 9 Aug 2019 power was back in 45 min, but 371 rail services were cancelled. At Heathrow, losing one supply point meant a 10–12 h failover.
3. **Nobody owns the cascade:** NESO found that critical infrastructure has no priority and network operators don't know which customers are critical. Restoration standards allow 24 h to 5 days.
4. **Knock-On:** a map of Greater Manchester dependencies built from public OpenStreetMap data, with a sourced backup clock on each asset. It shows what fails at which hour and where a fixed hardening budget buys the most resilience.
5. **The ask:** NESO and network operators register critical customers; Ofcom targets hubs, not a uniform battery rule; water companies share their autonomy hours; LRFs exercise against the clock. Public data only, inferred links labelled, no target lists.
