# Knock-On: research findings (NCSC Problem Book CP6)
Compiled 12 Dec 2026. All sources accessed 12 Dec 2026.

**Grades:** A means government, regulator or standards body. B means peer-reviewed or official industry. C means press or vendor.
The number after the letter is credibility from 1 to 6. UNVERIFIED means not confirmed from a primary source.

## 0. CP6 itself
NCSC CP6, published 10 Jul 2024 and reviewed 20 Oct 2026:
https://www.ncsc.gov.uk/collection/problem-book/cyber-physical/cp6-build-resilience (A1)

It has three strands:
- **Modelling:** how systems interoperate, so that cause and effect across sectors can be predicted.
- **Risk:** the scale, severity and likelihood of knock-on failures, including risk aggregation through shared components.
- **Other disciplines:** lessons from natural-disaster and major-outage research.

Knock-On covers the strands as follows:

| Knock-On element | Strand |
|---|---|
| Dependency graph and backup clocks | Modelling |
| Single points of failure and the optimiser | Risk |
| Real storm and outage presets | Other disciplines |

## 1. Findings
| # | Finding | Source | Grade |
|---|---|---|---|
| 1 | About **20% of UK mast sites have ≥1 h power backup**, and only about **5% have ≥6 h** | Ofcom, Mobile RAN power resilience technical report, 6 Feb 2025. https://www.ofcom.org.uk/siteassets/resources/documents/consultations/category-1-10-weeks/272921-resilience-guidance-and-mobile-ran-power-back-up/associated-documents/mobile-ran-power-resilience-technical-report-cfi-update.pdf | A1 |
| 2 | Some mobile operators keep a minimum of **10–15 min** backup at all sites; not all operators do | Ofcom consultation, 8 Dec 2023, §5.8. https://www.ofcom.org.uk/__data/assets/pdf_file/0023/272930/Consultation-Resilience-guidance-and-mobile-RAN-power-back-up.pdf | A1 |
| 3 | Backup across the 4 mobile operators "ranges from 5 days to 15 mins to nothing" | Ofcom BEREC slides, Nov 2024 (quoted by ISPreview) | A2 via C |
| 4 | 1 h of backup at all feasible mast sites would cost **£0.9–1.8bn** (about £20–25k per site). Up to 4 h of 999 access for nearly everyone would cost about **£1bn** | Ofcom consultation 2023 §5.45–5.48; Ofcom technical report 2025 §1.8 | A1 |
| 5 | About **90% of power outages last 3 min to 3 h** (Ofgem data) | Ofcom technical report 2025 §1.8 | A2 |
| 6 | Core telecom sites: **5 days** backup is "typical practice". Street cabinets: **4 h** good practice for new kit | Ofcom consultation 2023 §4.57; Ofcom statement, 6 Sep 2024 | A1 / C2 |
| 7 | Digital landlines must give **≥1 h** of 999 access in a power cut (General Condition A3.2(b)) | Ofcom consultation 2023 §5.11 | A1 |
| 8 | Ofcom resilience guidance (Jun 2026) is risk-based and sets **no prescriptive number of hours** of mast backup | ISPreview, 16 Jun 2026 (primary PDF not read) | C2 |
| 9 | **Storm Arwen (Nov 2021):** >1m customers lost power, about **40k were off >3 days** and nearly **4k off >1 week**. Full restoration took 13 days; £29.64m compensation | Ofgem final report, Jun 2022. https://www.ofgem.gov.uk/sites/default/files/2022-06/Final%20report%20on%20the%20review%20into%20the%20networks'%20response%20to%20Storm%20Arwen.pdf | A1 |
| 10 | Arwen: 59,101 off >48 h. Mobile generators in use rose from 253 to 664 | E3C Arwen interim report, Feb 2022. https://assets.publishing.service.gov.uk/media/620d86fbd3bf7f4f0981a129/arwen-review-interim-report.pdf | A1 |
| 11 | Arwen: "thousands of mobile cell sites were disrupted", and batteries were "depleted after a number of hours" | EC-RRG post-incident report, May 2022. https://assets.publishing.service.gov.uk/media/62828be08fa8f556165a1dec/GOV.UK_ECRRG_Post_Incident_Report_-_2021_2022_Severe_Storms.pdf | A1 |
| 12 | Arwen, emergency services radio: **376 key sites lost mains and 359 (about 95%) stayed up on generators**. Water: **50k customers were at risk from pumping-power loss, but only 2k lost supply** (tankers, generators, mutual aid) | E3C Arwen final report, Jun 2022. https://assets.publishing.service.gov.uk/media/629fa8b1d3bf7f0371a9b0ca/storm-arwen-review-final-report.pdf | A1 |
| 13 | **9 Aug 2019:** lightning at 16:52, then about 1,990 MW lost against 1,000 MW of reserve. Frequency fell to **48.8 Hz** and automatic load shedding cut **892 MW (about 4%), 1.15m customers**. Supplies were restored in **45 min** | Ofgem report, Jan 2020. https://www.ofgem.gov.uk/sites/default/files/docs/2020/01/9_august_2019_power_outage_report.pdf | A1 |
| 14 | 9 Aug rail: 29 trains tripped below 49 Hz, and **22 needed a technician to reset them**. **371 services were cancelled**, 220 part-cancelled and 873 delayed | Ofgem Jan 2020; E3C final report, Jan 2020. https://assets.publishing.service.gov.uk/media/5e0e1fa9e5274a0fa7b4d96a/e3c-gb-power-disruption-9-august-2019-final-report.pdf | A1 |
| 15 | 9 Aug: **4 hospitals** were affected and went to backup. **Water pressure fell for 3,000 customers** because booster pumps didn't switch to backup. Newcastle airport was briefly cut off. A refinery took weeks to recover | E3C Jan 2020; Ofgem Jan 2020 | A1 |
| 16 | **Lancaster, Storm Desmond (Dec 2015):** a flooded substation cut **61k properties**. "**Most mobile phone coverage was lost within an hour**", but landlines on exchange batteries kept working. Card payments, tills, fuel pumps and traffic lights failed. Emergency lighting ran out after about 3 h. The hospital held **14 days of fuel**, and A&E was overloaded as the main source of information | RAEng/Lancaster Univ., "Living without electricity", May 2016. https://wp.lancs.ac.uk/floodarchive/files/2019/09/Accessible-LU-2016-Living-without-electricity.pdf | B2 |
| 17 | **North Hyde / Heathrow (Mar 2025):** **71,655 customers** lost supply. Heathrow lost 1 of its 3 supply points, and its failover **takes 10–12 h**. NESO found network operators generally don't know which customers are critical infrastructure, and that **critical infrastructure has no priority** in the electricity framework. NESO made 12 recommendations | NESO, 2 Jul 2025. https://www.neso.energy/national-energy-system-operator-publishes-final-report-review-north-hyde-substation-outage | A1 |
| 18 | More than 270k Heathrow passenger journeys were disrupted | City AM, 2025 | C3 |
| 19 | An Energy Resilience Strategy is due in 2026. NESO is to map critical-infrastructure–energy dependencies | DESNZ, 18 Nov 2025. https://www.gov.uk/government/news/new-energy-resilience-strategy-to-better-protect-infrastructure | A1 |
| 20 | National Risk Register (NRR) 2025, national grid failure: secondary impacts on telecoms, water, sewage, fuel and gas. Full restoration takes **up to 7 days**, and some critical services could take **months** | NRR 2025. https://assets.publishing.service.gov.uk/media/6787ea8e1124a2c3ceb646bf/National_Risk_Register_2025.pdf | A1 |
| 21 | NRR 2026 was published 14 Jul 2026, but its grid-failure entry wasn't extracted | gov.uk | A1 (content UNVERIFIED) |
| 22 | Electricity System Restoration Standard: **60% of demand within 24 h, 100% within 5 days**, compliance due **31 Dec 2026** | https://www.neso.energy/industry-information/balancing-services/electricity-system-restoration-standard | A1 |
| 23 | Hospital power standard HTM 06-01: generators restore supply in **15 s**. Clinical battery backup (UPS) lasts **3 h** (1 h with a 15 s secondary supply). Main fuel reserve must cover **200 h at full load** | HTM 06-01 (2017). https://www.england.nhs.uk/wp-content/uploads/2021/05/Health_tech_memo_0601.pdf | A1 |
| 24 | Water: if supply fails, companies must provide **≥10 L per person per day within 24 h** (SEMD 2022). There is **no national standard for pumping-station backup hours** | Defra SEMD; Ofwat | A1/A2 |
| 25 | Storm Bert power cuts hit 50 of Dŵr Cymru's 64 treatment works. Southern Water is installing battery storage giving up to 8 h at 10 wastewater sites | Senedd paper; Water Magazine, Dec 2026 | C3 |
| 26 | Data centres: the Uptime Tier Standard sets a minimum of **12 h** on-site fuel; many sites hold 48–96 h | Secondary sources | C3 UNVERIFIED |
| 27 | Rail signalling: no published runtime. Crossrail specified 3 h UPS for emergency lighting and 4 h for comms | Network Rail; Crossrail Learning Legacy | A2/B2 |
| 28 | Scale-free networks are robust to random failure but fragile to targeted removal of hubs | Albert, Jeong & Barabási, Nature 406 (2000) doi:10.1038/35019019 | B1 |
| 29 | Interdependent networks cascade iteratively and are more fragile than single networks (the Italy 2003 blackout as the example) | Buldyrev et al., Nature 464 (2010) doi:10.1038/nature08932 | B1 |
| 30 | **25.3%** of telecom incidents in 2020–22 were power-related. One core-site power failure took down **582 mast sites** | Ofcom consultation 2023 §4.43, §5.7 | A1 |

## 2. Model parameters (backup autonomy, hours)
| Asset | Low | Typical | High | Source |
|---|---|---|---|---|
| Mobile mast | 0 | 0.25 (80% of sites <1 h) | 1 (15% of sites 1–6 h; 5% ≥6 h; hubs 72–120) | Ofcom 2023, 2025 |
| Mast, observed in real events | <1 | 1–2 | "a number of hours" | RAEng 2016; EC-RRG 2022 |
| Street cabinet (FTTC) | UNVERIFIED | 3–4 | 4 | Ofcom 2023/2024 |
| Telephone exchange / core site | 30+ | 120 | 120+ with refuelling | Ofcom 2023; RAEng 2016 |
| Home digital landline battery | 1 | 1 | several | Ofcom GC A3.2(b) |
| Emergency services radio key site | 0 (the ~5% without generators) | generator (days) | days | E3C 2022 |
| Data centre (generator fuel) | 12 | 24–48 | 96 | Uptime (C3) |
| Hospital, clinical UPS | 1 | 3 | 3 | HTM 06-01 |
| Hospital, generator fuel | 10 | 200 | 336 | HTM 06-01; RAEng 2016 |
| Water booster or pumping station, no backup | 0 | 0 | 0 | E3C 2020 |
| Water site with battery or generator | 0 | 8 | days | Southern Water (C3); E3C 2022 |
| Water network buffer before taps run dry | — | 12–24 **(ASSUMPTION)** | — | No primary source |
| Rail traction | 0 | 0 | 0 | Ofgem 2020 |
| Rail signalling UPS | UNVERIFIED | 3–4 (Crossrail proxy) | UNVERIFIED | Crossrail (B2) |
| Payments (card terminals/ATMs) | 0 | inherits telecoms + site power | — | RAEng 2016 |
| Emergency lighting | — | 3 | 3 | RAEng 2016; HTM 06-01 |
| Grid restoration | 24 h for 60% of demand | 5 days for 100% | 7 days (NRR); months for some services | NESO; NRR 2025 |

**Scenario presets:**
- **9-Aug-type:** 45 min load shedding. About 76% of the affected trains need a technician to restart them.
- **Lancaster-type:** a 30–96 h local outage.
- **Arwen-type:** a 2–13 day outage.
- **North-Hyde-type:** one supply point lost, with a 10–12 h failover.
- **National black start:** 60% of demand back at 24 h, 100% at 5–7 days.

## 3. Pitch-ready stats
1. **Only about 1 in 5 UK mobile masts can run an hour without mains power, and about 1 in 20 for six hours.** (Ofcom, 2025)
2. **Hospitals must hold 200 hours of generator fuel. The masts patients use to call 999 often hold minutes.** (HTM 06-01; Ofcom 2023)
3. **9 Aug 2019:** 1.15m customers were cut off within about a minute and power was back in 45 min. But 22 trains needed a technician to restart them, and 371 services were cancelled. (Ofgem, 2020)
4. **Lancaster 2015:** most mobile coverage was gone within an hour of a flooded substation. Card payments, fuel pumps and traffic lights followed. (RAEng, 2016)
5. **Heathrow 2025:** losing 1 of 3 supply points closed it for most of a day, because its failover takes 10–12 h. NESO found that critical infrastructure has **no priority** in the electricity framework. (NESO, 2025)

## 4. Gaps
- **Mast backup:** the UK has no mandated mast backup hours. The 2026 Ofcom guidance was read via ISPreview only.
- **Water:** storage hours and the share of pumping stations with generators are **unverified**, so the model treats them as an assumption.
- **Rail signalling and data centres:** the only figures are proxies or secondary sources.
- **Payments:** the evidence is anecdotal (Lancaster).
- **NRR 2026:** its grid-failure entry wasn't extracted, so the 2025 figures are used.
- **Figures that differ by source:**
  - Arwen: "over 1m" (Ofgem) vs "just under 1m households" (E3C).
  - North Hyde: 66,919 SSEN customers vs 71,655 in total.
- **Press-only figures** are grade C and should be flagged if used: Heathrow's 270k passengers, Uptime's 12 h, and Welsh Water's 50 of 64 works.
- **Not yet read:** the Oxford ITRC and RAEng critical-services reports, and Electricity North West's work on dependencies between infrastructure.
