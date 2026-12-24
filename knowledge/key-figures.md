# Key figures (verify before relying on them)

Status: partly read from statute texts (marked verified in `data/key_figures.json`), partly from consumer guides (reported) or memory (unverified). Confirm against the official sources linked at the bottom. Add a new year column when a year changes; never overwrite old years. Re-check filing deadlines each year too.

| Item | 2023 | 2024 | 2025 | 2026 | Note |
|---|---|---|---|---|---|
| Regular filing deadline (mandatory filers), no advisor | 2 Sep 2024 | 31 Jul 2025 | 31 Jul 2026 | 31 Jul 2027 (Saturday, so 2 Aug 2027 under § 108 Abs. 3 AO) | Reported. With Steuerberater or Lohnsteuerhilfeverein: 2 Jun 2025 / 30 Apr 2026 / 1 Mar 2027 / 29 Feb 2028 for 2023 / 2024 / 2025 / 2026. `python -m taxhelper deadline` applies the weekend and holiday shift |
| Voluntary filing deadline (4 calendar years) | 31 Dec 2027 | 31 Dec 2028 | 31 Dec 2029 | 31 Dec 2030 | Tax year 2022 ends 31 Dec 2026. One source gives 2 Jan 2029 for 2024 because 31 Dec 2028 is a Sunday; verify |
| Late filing penalty (Verspätungszuschlag) | at least 25 EUR per month | same | same | same | Per sources |
| Grundfreibetrag | 10,908 EUR | 11,784 EUR | 12,096 EUR | 12,348 EUR | Verified (§ 32a). 2024 was raised retroactively from 11,604 to 11,784. Double for joint filing |
| Arbeitnehmer-Pauschbetrag (Werbungskosten) | 1,230 EUR | 1,230 EUR | 1,230 EUR | 1,230 EUR | Verified (§ 9a EStG). Applied automatically if actual costs are lower |
| Sonderausgaben-Pauschbetrag | 36 EUR | 36 EUR | 36 EUR | 36 EUR | 72 EUR joint. Verified (§ 10c EStG) |
| Home office flat rate | 6 EUR/day, max 1,260 EUR (210 days) | same | same | same | Reported. Conditions apply. (Before 2023: 5 EUR, 120 days) |
| Commuting allowance (Entfernungspauschale) | 0.30 EUR/km first 20 km, 0.38 from km 21 | same | same | 0.38 EUR/km from km 1 | 0.30 for the first 20 km is reported. 0.38 from km 21 for 2023/2024 is from memory (not found in the sources checked); 2026 rule (0.38 EUR from km 1) verified in the current § 9 EStG text. Verify 2023 to 2025 |
| Single-parent relief (§ 24b EStG) | 4,260 EUR + 240 EUR per further child | same | same | same | 2026 verified; 2023 to 2025 reported. One twelfth less per full month without the conditions |
| Childcare costs, child under 14 (§ 10 Abs. 1 Nr. 5 EStG) | 2/3, max 4,000 EUR per child | same as 2023 | 80%, max 4,800 EUR per child | same as 2025 | 2026 verified; 2023 to 2025 reported. Invoice and bank transfer required |
| School fees, recognised private school (§ 10 Abs. 1 Nr. 9 EStG) | 30%, max 5,000 EUR per child | same | same | same | 2026 verified; earlier reported. Not for boarding, care or meals |
| Medical and similar costs: own burden (§ 33 Abs. 3 EStG) | in steps up to 15,340 / 51,130 / above: single 5/6/7%, joint 4/5/6%, 1 to 2 children 2/3/4%, 3 or more 1/1/2% | same | same | same | 2026 verified; earlier reported. Applied step by step (Federal Fiscal Court, reported) |
| Disability allowance (§ 33b Abs. 3 EStG) | degree 20 to 100: 384, 620, 860, 1,140, 1,440, 1,780, 2,120, 2,460, 2,840 EUR; helpless or blind 7,400 EUR | same | same | same | 2026 verified; earlier reported. Travel flat rate 900 or 4,500 EUR (§ 33 Abs. 2a) |
| Care allowance (§ 33b Abs. 6 EStG) | care grade 2: 600, 3: 1,100, 4 or 5: 1,800 EUR | same | same | same | 2026 verified; earlier reported. Shared between carers; no payment received for the care |
| Second household in Germany (§ 9 Abs. 1 Nr. 5 EStG) | rent max 1,000 EUR per month; one trip home per week at the commute rate; meals 28 / 14 EUR per day for the first 3 months | same | same | same | 2026 verified; earlier reported |
| Second household abroad, rent limit | no fixed limit, necessary costs | same | same | 2,000 EUR per month | 2026 verified (§ 9 Abs. 1 Nr. 5 EStG); earlier reported. In the JSON 0 means no fixed limit |
| Business trips (§ 9 Abs. 1 Nr. 4a, Abs. 4a EStG, § 5 BRKG) | 0.30 EUR/km car, 0.20 other motor vehicle; meals 28 / 14 EUR in Germany; a meal provided cuts 20% (breakfast) or 40% (lunch, dinner) of the full rate | same | same | same | 2026 verified; earlier reported. Rates abroad: yearly BMF list |
| Union fees (§ 9a Satz 3 EStG) | part of the Werbungskosten | same | same | on top of the Pauschbetrag | 2026 verified; earlier reported |
| Alimony to a divorced or separated spouse (§ 10 Abs. 1a Nr. 1 EStG) | max 13,805 EUR plus their basic health and care insurance | same | same | same | 2026 verified; earlier reported. The recipient must agree and pays tax on it |
| First training or degree (§ 10 Abs. 1 Nr. 7 EStG) | max 6,000 EUR per person | same | same | same | 2026 verified; earlier reported |
| Taxable share of a state pension, by start year (§ 22 Nr. 1 EStG) | 2022: 82%, 2023: 82.5%, 2024: 83%, 2025: 83.5%, 2026: 84% | same | same | same | Verified. The tax-free amount in EUR is fixed in the year after the start |
| Flat amount for pension and alimony income (§ 9a Satz 1 Nr. 3 EStG) | 102 EUR per person | same | same | same | 2026 verified; earlier reported |
| Wage replacement, or other income without wage tax, above which filing is mandatory (§ 46 Abs. 2 Nr. 1 EStG) | 410 EUR per year | same | same | same | 2026 verified; earlier reported |
| Household help in a minijob (§ 35a Abs. 1 EStG) | 20%, max 510 EUR off the tax | same | same | same | 2026 verified; earlier reported |
| Adult child in training living away from home (§ 33a Abs. 2 EStG) | 1,200 EUR per year, one twelfth per month | same | same | same | 2026 verified; earlier reported. Half per parent if they file alone |
| Tax filing costs fully as Werbungskosten (simplification) | up to 100 EUR per year | same | same | same | Reported (BMF letter of 21.12.2007 on Steuerberatungskosten); above that only the work-related part counts. Counted in the year paid |
| Work equipment immediate write-off | up to 800 EUR net per item | same | same | same | Verified (§ 6 Abs. 2 EStG, applies via § 9) |
| Commute cap without own car | 4,500 EUR per year | same | same | same | Verified (§ 9 Abs. 1 Nr. 4 EStG; higher if own car is used) |
| Household services / craftsman tax reduction | 20% of labour cost; max 4,000 EUR (services), 1,200 EUR (craftsman) | same | same | same | Verified (§ 35a EStG). Labour cost only, bank transfer required |
| Maintenance cap per supported person (§ 33a Abs. 1 EStG) | 10,908 EUR | 11,784 EUR | 12,096 EUR | 12,348 EUR | Equals the Grundfreibetrag; reported by consumer guides |
| Recipient's own-income threshold | 624 EUR | 624 EUR | 624 EUR | 624 EUR | Verified (§ 33a Abs. 1 Satz 5 EStG); for abroad also reduced by the group factor here (verify this reading) |
| Ländergruppe factors | 1 = 100%, 2 = 75%, 3 = 50%, 4 = 25% | same | same | same, assumed | 2025 verified from the BMF letter of 2 Dec 2025; other years follow the same system, unverified. A newer BMF letter may exist for 2026 |
| Country group (any country) | see `taxhelper/laender.py` | 2024 and 2025 from the BMF lists | 2025 verified in the BMF letter of 2 Dec 2025; 2024 derived from its change list | 2026 assumed equal to 2025; 2023 not built in, pass `--group` |
| Income tax tariff (§ 32a EStG) | zones to 10,908; 15,999; 62,809; 277,825 | zones to 11,784; 17,005; 66,760; 277,825 | zones to 12,096; 17,443; 68,480; 277,825 | zones to 12,348; 17,799; 69,878; 277,825 | All four years verified from the statute text (consolidated versions). Full coefficients in `data/key_figures.json` |
| Solidaritätszuschlag Freigrenze (income tax) | 17,543 EUR (35,086 joint) | 18,130 EUR (36,260 joint) | 19,950 EUR (39,900 joint) | 20,350 EUR (40,700 joint) | 2026 verified (§ 3 SolzG). 2023 to 2025 reported (Finanztip, one source says 19,450 for 2025). Soli is 5.5%, at most 11.9% of the excess over the Freigrenze (§ 4 SolzG, verified) |
| Splitting (joint filing) | tax = 2 × tax on half the joint taxable income | same | same | same | § 32a Abs. 5 EStG, verified |
| Kindergeld per child per month / Kinderfreibetrag per child (both parents, incl. BEA 2,928) | 250 / 8,952 EUR | 250 / 9,312 EUR | 255 / 9,600 EUR | 259 / 9,756 EUR | 2026 verified (§ 32 Abs. 6, § 66 EStG, read Dec 2026); 2023 to 2025 reported |
| Sparer-Pauschbetrag (capital income allowance) | 1,000 EUR (2,000 joint) | same | same | same | verified (§ 20 Abs. 9 EStG). Capital income tax 25% plus 5.5% Soli on it (§ 32d, § 4 SolzG), verified |
| Vorsorge rules used by `calc vorsorge` | RV 100% of employee plus employer share minus employer share; KV reduced by 4%; cap for health, care and other premiums 2,800 (1,900 with employer subsidy) per person | same | same | same | verified from § 10 EStG (read Dec 2026); the way the tool combines the lines is an unverified reading, ELSTER decides |
| Home-office flat rate (Tagespauschale) | 6 EUR per day, max 1,260 EUR (210 days) | same | same | same | 2026 verified (§ 4 Abs. 5 Nr. 6c EStG): work mainly at home and no first workplace visited that day, or no other workplace available; 2023 to 2025 reported |

These rows mirror `data/key_figures.json`, which the calculators use. Keep both in sync.

## Earlier years
- The calculators support 2023 to 2026. Tax year 2022 and earlier are not covered (for example the home office flat rate was 5 EUR for at most 120 days in 2022).
- Rules that changed in 2025 and so differ for 2023/2024: maintenance paid abroad must be sent by bank transfer to the recipient's own account since 2025; before that, other payment methods needed strict proof.
- Check which filing deadline applies to you: mandatory filers (§ 46 EStG, for example both spouses with wages and Steuerklasse III/V) have the regular deadline, voluntary filers the 4-year window.

## Official sources to check
- https://www.elster.de
- https://www.bundesfinanzministerium.de
- https://www.gesetze-im-internet.de (EStG)
- https://www.buzer.de/32a_EStG.htm (consolidated versions of § 32a by year)

## Researched from
- https://www.zdfheute.de/ratgeber/steuererklaerung-2025-frist-elster-tipps-100.html
- https://www.steuertipps.de/finanzamt-formalitaeten/pauschbetraege-freibetraege-und-hoechstbetraege-fuer-die-steuererklaerung
- https://wundertax.de/ratgeber-steuern/steueraenderungen-2026/
- https://www.finanztip.de/steuererklaerung-anlage-unterhalt/
- https://finanzamt-bw.fv-bwl.de/9361700 (filing deadlines 2023 to 2027)
