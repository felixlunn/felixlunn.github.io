# Data Dashboard

Constituency analytics for MPs' offices, researchers and political consultancies. Open the map, pick a seat
(click it, or search by name, MP or postcode) and see how it compares with every other seat in the country,
theme by theme. The homepage opens on the electoral map, with every seat in its MP's party colour.

| Tool | What it answers |
|---|---|
| **Debates** | Upcoming Commons debates (not questions, statements or Private Members' Bills) from the UK Parliament calendar, tagged by topic. With an MP chosen in the toolbar, a debate is flagged only when that MP is leading it or their seat is in the most extreme tenth of seats on a figure the debate touches (e.g. a policing debate and unusually high burglary), with a filter to show just those. Opening a debate shades the map by its figures. |
| **Your office** (header) | The single search bar: choose the MP's office using the dashboard (search by MP, seat or postcode). It opens that seat's briefing (now headed by the upcoming debates where the seat stands out and a neighbourhoods summary), and does so on every later visit. The map outlines and zooms to that seat, Debates ranks it on each debate, and Themes starts from it. Saved per browser; share `…/#office=<GSS code>` ("Copy link for this office") to set up a colleague's browser in one click. |
| **Neighbourhoods** | For seats held by Lib Dem MPs in England & Wales: every LSOA (about 1,500 residents each) in the seat, labelled with its ward and council, mapped and ranked on any Census 2021 metric, with badges where it is in the top or bottom 10% of all 35,672 LSOAs in England & Wales, and a CSV of every metric. One small file per seat (`data/lsoa/<code>.json`), loaded on demand. |
| **Themes** (thematic organiser) | How does this seat compare on people, households, housing, economy, jobs & pay, health, education, transport, policing and politics? About 150 metrics in all. Every metric shades the map, shows the seat's rank ("42nd highest of 575"), the national figure, and a distribution strip. Full rankings download as CSV. |
| **Constituency dossier** | One-click briefing for a seat: MP and party, 2024 majority and turnout, peer group, the metrics where the seat is most unusual, per-theme tables against national and peer-group averages, and what has changed against the national trend. Exports to CSV or prints as a PDF briefing sheet. |
| **Peer groups** | Every seat is clustered (k-means on its census profile) into one of 8 peer groups, so "national average" isn't the only benchmark. |

## Data

All data are open, refreshed automatically **every day** by GitHub Actions (a full re-download every Monday; sources that stop picking up new releases raise an alert), and keyed by GSS code to the
**July 2024 Westminster constituencies** (650 seats).

| Source | Used for | Coverage | Refresh |
|---|---|---|---|
| [ONS Open Geography Portal](https://geoportal.statistics.gov.uk/) | Constituency boundaries (ultra-generalised, web-optimised) | UK | Static |
| [Census 2021 via Nomis](https://www.nomisweb.co.uk/) | ~100 metrics across people, households, housing, economy, health, education, transport | England & Wales | Static (2021) |
| [ONS ASHE via Nomis](https://www.nomisweb.co.uk/sources/ashe) | Median pay of residents and of jobs based in the seat | Great Britain | Annual |
| [ONS Annual Population Survey via Nomis](https://www.nomisweb.co.uk/sources/aps) | Employment and inactivity rates, share in managerial/professional jobs | Great Britain | Quarterly (12-month) |
| [ONS BRES via Nomis](https://www.nomisweb.co.uk/sources/bres) | Jobs located in the seat by industry; jobs per working-age resident | Great Britain | Annual |
| [ONS UK Business Counts via Nomis](https://www.nomisweb.co.uk/sources/ukbc) | Business sites per resident, micro-business share | UK | Annual |
| [ONS small-area population estimates via Nomis](https://www.nomisweb.co.uk/sources/pest) | Population change since 2021 | England & Wales | Annual |
| [ONS Claimant Count via Nomis](https://www.nomisweb.co.uk/sources/cc) | Claimant rate (16-64) | UK | Monthly |
| [police.uk API](https://data.police.uk/docs/) | Crime rates by type, share of crimes closed with no suspect identified, share charged or sent to court | England, Wales, NI | Monthly |
| [House of Commons Library CBP-10009](https://commonslibrary.parliament.uk/research-briefings/cbp-10009/) | 2024 result, majority, turnout, party vote shares | UK | Static |
| [ONS electoral statistics](https://www.ons.gov.uk/peoplepopulationandcommunity/elections/electoralregistration/datasets/electoralstatisticsforuk) | Registered electors, change since the 2024 election, young people registered early | UK | Annual (1 December register) |
| [ONS Open Geography Portal](https://geoportal.statistics.gov.uk/) | LSOA 2021 boundaries and LSOA to ward lookup for the Neighbourhoods view | England & Wales | Static |
| [English Indices of Deprivation 2025](https://www.gov.uk/government/statistics/english-indices-of-deprivation-2025) (MHCLG) | Deprivation theme (share of residents in the most deprived 10%/20% of neighbourhoods, average IMD score, income, employment, child and pensioner deprivation), built from LSOAs with population weights; IMD decile and scores per neighbourhood | England | Static (2025) |
| [Energy Performance Certificates](https://get-energy-performance-data.communities.gov.uk/) (MHCLG) | Share of homes rated EPC A-C and F-G (domestic certificates lodged in the last 10 years). Needs a free bearer token as the `EPC_TOKEN` repository secret | England & Wales | Every run |
| [DfE Get Information about Schools](https://get-information-schools.service.gov.uk/) | Pupils eligible for free school meals, at academies, at independent schools (schools located in the seat) | England | Every run |
| [DfE Key stage 4 performance](https://explore-education-statistics.service.gov.uk/find-statistics/key-stage-4-performance) | GCSE English & maths grade 4+/5+ and Attainment 8, by pupils' constituency of residence | England | Annual |
| [OHID Fingertips](https://fingertips.phe.org.uk/profile/general-practice): NHS QOF disease registers and GP Patient Survey | Cancer screening coverage (bowel, cervical); diagnosed conditions (diabetes, high blood pressure, depression, asthma, COPD, dementia, heart disease, stroke, cancer, serious mental illness, obesity, kidney disease, AF, learning disability, smoking) and GP access, summed over GP practices located in the seat (by postcode, via postcodes.io) | England | Annual |
| [DESNZ sub-regional fuel poverty](https://www.gov.uk/government/collections/fuel-poverty-sub-regional-statistics) | Households in fuel poverty, by constituency and (in Neighbourhoods) by LSOA | England | Annual |
| [MoJ criminal court statistics](https://www.gov.uk/government/collections/criminal-court-statistics) | Crown Court open cases per 1,000 residents and the backlog's change over the year, for the seat's police force area (London combined; South Wales includes Gwent and Dyfed-Powys) | England & Wales | Quarterly |
| [ORR estimates of station usage](https://dataportal.orr.gov.uk/statistics/usage/estimates-of-station-usage/) with DfT NaPTAN station locations | Rail journeys (entries and exits) per resident and number of stations, stations placed in seats by location | Great Britain | Annual |
| [UK Parliament written questions API](https://questions-statements.parliament.uk/written-questions) | Written questions tabled by each current MP in the last 12 months | UK | Every run |
| [UK Parliament petitions](https://petition.parliament.uk/) | Signatures to open petitions per 1,000 voters, and in each seat's briefing the most-signed petitions and those signed far more there than nationally | UK | Every run |
| [Environment Agency storm overflow returns](https://www.data.gov.uk/dataset/19f6064d-7356-466f-844e-d20ea10ae9fd/event-duration-monitoring-storm-overflows-annual-returns) (EDM) | Sewage spills and spill hours from storm overflows, placed in seats by outlet location (new Environment theme) | England & Wales | Annual |
| [DfT EV charging infrastructure statistics](https://www.gov.uk/government/statistical-data-sets/electric-vehicle-charging-infrastructure-statistics-data-tables-evci) (from Zapmap) | Public EV chargers, per 10,000 voters, and rapid (50kW+) share, by constituency | UK | Quarterly |
| [ONS housing affordability](https://www.ons.gov.uk/peoplepopulationandcommunity/housing/datasets/ratioofhousepricetoworkplacebasedearningslowerquartileandmedian) | Median house price and house price to earnings ratio, by council, averaged over the councils each seat covers | England & Wales | Annual |
| [MHCLG statutory homelessness](https://www.gov.uk/government/statistical-data-sets/live-tables-on-homelessness) | Households in temporary accommodation and owed a homelessness duty per 1,000, by council, shared out across seats | England | Quarterly |
| [OHID Fingertips](https://fingertips.phe.org.uk/) life expectancy | Life expectancy at birth (male and female, latest three-year period), by council, averaged over the councils each seat covers | England | Annual |
| [NHSBSA Open Data](https://opendata.nhsbsa.net/) English Prescribing Dataset | Monthly prescription items per 1,000 patients (antidepressants, opioids, anxiolytics, antibiotics), summed over GP practices in the seat | England | Monthly |
| [NHSBSA Open Data](https://opendata.nhsbsa.net/) dental activity | Adults (24 months) and children (12 months) seen by an NHS dentist at practices in the seat, per 1,000 residents | England | Monthly |
| [UK Parliament What's On](https://whatson.parliament.uk/) | Upcoming Commons debates for the Debates panel (next 3 weeks) | UK | Every run |
| [UK Parliament Members API](https://members-api.parliament.uk/) | Current MP and party (picks up by-elections and defections) | UK | Every run |
| [DWP Children in low income families](https://www.gov.uk/government/collections/children-in-low-income-families-local-area-statistics) | Children in relative low income families, after and before housing costs, by constituency | UK | Annual |
| [MHCLG Council Taxbase](https://www.gov.uk/government/collections/council-taxbase-statistics) and [Live Table 122](https://www.gov.uk/government/statistical-data-sets/live-tables-on-net-supply-of-housing) | Second homes, homes empty 6+ months, and net new homes a year (3-year average), by council, shared out across seats | England | Annual |
| [DfT road safety data](https://www.gov.uk/government/statistics/road-safety-data) (STATS19) | Injury and fatal/serious road collisions over five years, placed in seats by neighbourhood or coordinates, per 10,000 voters | Great Britain | Annual |
| [CQC care directory](https://www.cqc.org.uk/about-us/transparency/using-cqc-data) | Share of care homes, home care services and GP practices rated Requires improvement or Inadequate; care home beds per 1,000 aged 65+ | England | Monthly |
| [DfT bus statistics](https://www.gov.uk/government/statistical-data-sets/bus-statistics-data-tables) | Bus journeys per person (BUS01f) and change in bus service miles since 2010 (BUS02d), by local transport authority, averaged across seats | England | Annual |
| [DfT vehicle licensing statistics](https://www.gov.uk/government/statistical-data-sets/vehicle-licensing-statistics-data-files) | Privately kept cars per household and plug-in share of private cars, summed from neighbourhoods (VEH0125, VEH0145) | England & Wales | Quarterly |
| [DfE explore education statistics](https://explore-education-statistics.service.gov.uk/) API | Pupils with EHC plans and on SEN support (by constituency); EHC plans issued within 20 weeks and funded childcare take-up by eligible 2-year-olds (by council, shared out across seats) | England | Annual |
| [OHID Fingertips](https://fingertips.phe.org.uk/) air pollution | Share of adult deaths attributable to PM2.5 air pollution, by council, averaged across seats | England | Annual |
| [DESNZ renewable electricity by local authority](https://www.gov.uk/government/statistics/regional-renewable-statistics) | Solar PV installations per 100 households, by council, shared out across seats | England & Wales | Annual |
| [DfT journey time statistics](https://www.gov.uk/government/collections/journey-time-statistics) | Minutes to the nearest GP, hospital, secondary school, food store and town centre by public transport or walking (2019), averaged over neighbourhoods | England | Occasional |
| [DESNZ sub-national energy consumption](https://www.gov.uk/government/statistics/lower-and-middle-super-output-areas-gas-consumption) | Homes off the gas grid (gas vs electricity meters), and average gas and electricity use per home, summed from neighbourhoods | England & Wales | Annual |
| [ONS Price Index of Private Rents](https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/priceindexofprivaterentsukmonthlypricestatistics) | Average monthly private rent and annual change, by council, averaged across seats | England & Wales | Monthly |
| [DfT road condition statistics](https://www.gov.uk/government/statistical-data-sets/road-condition-statistics-data-tables-rdc) | Share of A, B/C and unclassified council roads needing repair (red), by highway authority, averaged across seats | England | Annual |
| [Home Office immigration statistics](https://www.gov.uk/government/statistical-data-sets/immigration-system-statistics-regional-and-local-authority-data) | People in asylum support (and in contingency accommodation such as hotels), and Homes for Ukraine arrivals, per 10,000 residents, by council | England & Wales | Quarterly |
| [HMRC income and tax by constituency](https://www.gov.uk/government/statistics/income-and-tax-by-parliamentary-constituency-2010-to-2011) (Table 3.15) | Median taxpayer income and share paying higher or additional rate, by constituency | UK | Annual |
| [OHID Fingertips](https://fingertips.phe.org.uk/) public health | MMR vaccination by age 5, Year 6 obesity, adult smoking, alcohol-related admissions and suicide rate, by council, averaged across seats | England | Annual |
| [NHSBSA consolidated pharmaceutical list](https://opendata.nhsbsa.net/dataset/consolidated-pharmaceutical-list) | Community pharmacies per 10,000 residents, and change since 2022, placed by postcode | England | Quarterly |
| [DfE explore education statistics](https://explore-education-statistics.service.gov.uk/) API | Persistent and severe pupil absence (by education authority) and year 11 leavers not in sustained education or work (by district), shared out across seats | England | Annual |
| [Ofsted school inspection management information](https://www.gov.uk/government/statistical-data-sets/monthly-management-information-ofsteds-school-inspections-outcomes) | Pupils at schools last graded Good or Outstanding, and schools in a category of concern, by constituency | England | Monthly |
| [Office for Students TUNDRA](https://www.officeforstudents.org.uk/data-and-analysis/young-participation-by-area/about-tundra/) | Share of state-school pupils going on to higher education by 19 (cohorts aged 16 in 2012-16), averaged over neighbourhoods | England | Occasional |
| [Insolvency Service](https://www.gov.uk/government/collections/individual-insolvency-statistics-releases) | Personal insolvencies and debt relief orders per 10,000 adults, by constituency | England & Wales | Annual |
| [MHCLG council tax live tables](https://www.gov.uk/government/statistical-data-sets/live-tables-on-council-tax) | Area Band D council tax and this year's rise, by billing authority, averaged across seats | England | Annual |
| [ONS business demography](https://www.ons.gov.uk/businessindustryandtrade/business/activitysizeandlocation/datasets/businessdemographyreferencetable) | Business start-ups and closures as a share of active businesses, by council, shared out across seats | England & Wales | Annual |
| [Environment Agency flood monitoring API](https://environment.data.gov.uk/flood-monitoring/doc/reference) | Flood warning areas centred in each seat | England | Live |
| [ONS access to gardens and green space](https://www.ons.gov.uk/economy/environmentalaccounts/datasets/accesstogardensandpublicgreenspaceingreatbritain) | Homes without a garden, and homes within 300m of a park (2020), summed from neighbourhoods | England & Wales | Occasional |
| [Boiler Upgrade Scheme statistics](https://www.gov.uk/government/collections/boiler-upgrade-scheme-statistics) | Heat pump grants paid since May 2022 per 10,000 households, by constituency | England & Wales | Monthly |
| [Home Office police workforce](https://www.gov.uk/government/collections/police-workforce-england-and-wales) | Police officers (FTE) per 100,000 people in the seat's police force area | England & Wales | Twice yearly |
| [Home Office fire statistics](https://www.gov.uk/government/statistical-data-sets/fire-statistics-data-tables) (FIRE1001) | Average response times to dwelling fires and all primary fires, by fire and rescue authority, averaged across seats | England | Quarterly |
| [Scotland's Census 2022](https://www.scotlandscensus.gov.uk/) (National Records of Scotland) | 72 census figures for Scottish seats (age, ethnicity, religion, tenure, housing, heating, cars, health, care, work, commuting, households), summed from output areas | Scotland | Once (2022) |
| [Open Council Data UK](https://opencouncildata.co.uk/) | Councils covering each seat (district, unitary and county): who controls them, seats by party, and the next election. Shown in the seat briefing | Great Britain | Yearly (after May elections) |

Every figure on the dashboard has an (i) link to its publisher's page for the dataset (`SOURCE_LINKS` in `datadash/metrics.py`; a test fails if a metric's source has no link).

Where a source publishes earlier years, the build also keeps up to 12 past periods per figure in `history.json` (loaded only when needed). The app shows the change since the previous period next to each figure, a trend line with the national figure, a quotable sentence, a "What's changed" list in each seat briefing, and a map of change. Councils created since 2019 take their predecessors' figures for earlier years (`SUCCESSORS` in `datadash/history.py`).

**Refresh speed and alerts.** Slow sources that change rarely (police.uk, EPC, NHS and others, see `datadash/cache.py`) are reused for a few days between refreshes; any change to the pipeline code discards the saved copies. If a source fails to update, its last saved copy is shown and flagged. The deploy workflow opens a GitHub issue when the refresh fails, when a source fails, or when a figure vanishes or loses more than a fifth of its seats compared with the live site, and closes it when everything updates again.

Census 2021 covers England and Wales; Scottish seats use Scotland's Census 2022 for the 72 figures defined the same way, and Northern Irish seats show "No data" for census metrics. Wherever a metric is a ratio,
the national figure is the true combined rate (total numerator / total denominator), not an average of seat
averages.

Boundaries and Census are required: if either fails, the run fails and the live site keeps the last good
version. The other sources are optional: if one fails, the site still updates and the **Data updated** link in
the header shows which source failed.

## Architecture

```
Refresh data (daily)
  └─ python -m datadash.build      fetch every source in datadash/registry.py → metrics, peer groups
       └─ frontend/public/data/  data.json · boundaries.geojson · constituencies.csv · lsoa/ · foi/
  └─ Publish site
Publish site (every push, ~2 minutes)
  └─ npm run build               React + MapLibre static site, with the latest refreshed data
  └─ deploy to GitHub Pages
```

The site is fully static and the analytics run in the browser. For 650 seats × ~270 metrics, ranking and
summarising takes well under a millisecond, so no server or cache is needed. The whole dataset is about 120 kB gzipped, and
MapLibre loads in parallel as its own chunk.

```
datadash/                Python package
  metrics.py          catalogue of themes and metrics (add new census metrics here)
  sources/            one adapter per data source
  registry.py         every source: name, link, metrics, loader, update cycle, cache period, --skip name
  context.py          what loaders can use during a build (session, boundaries, lookups), and how results are recorded
  peers.py            peer groups: seats clustered on their census profile
  build.py            pipeline entry point: required steps, then each source in registry order
  demo.py             synthetic offline dataset for UI development
frontend/             Vite + React + TypeScript + MapLibre GL
  src/lib/analytics.ts  ranks, summaries and peer-group averages in the browser
.github/workflows/    ci.yml (tests + build) · refresh.yml (rebuild the data daily, then publish) · publish.yml (publish the site)
```

### Adding a data source

1. Write `datadash/sources/<name>.py` with its `MetricMeta` list and a loader returning `({metric id: num/den frame}, period)`.
2. Add one `Source(...)` entry to `SOURCES` in `datadash/registry.py`: name, link, detail, metrics, loader (it can use
   the build context: `c.s`, `c.geo`, `c.population`, `c.lsoa_lookup()`, `c.council_weights()`…), and optionally
   `every` (publisher's update cycle, for the overdue check) and `keep` (days a download may be reused).

That's all: the build, the demo data, `--skip` (and the refresh workflow's skip list), the freshness check and the
cache all pick it up. `tests/test_registry.py` and `tests/test_build_wiring.py` check the entry.

## Map style

Choropleths use a temperature scale (cool blue for low values, through pale yellow, to hot red for high;
ColorBrewer RdYlBu), set in `frontend/src/lib/colors.ts`. Underneath is the standard OpenStreetMap map (no API key;
used within the [OSM tile usage policy](https://operations.osmfoundation.org/policies/tiles/), with attribution), which shows
through as you zoom in. The "Base map: on/off" button at the top left of the map hides or shows it, remembered per browser.

## Running it

```bash
pip install -e ".[dev]"
```

```bash
python -m datadash.build --out frontend/public/data
```

This fetches real data from the live APIs and takes about 10-20 minutes, mostly police.uk. Add `--skip police`
to skip the slowest source. For offline UI work, use `--demo` instead, which writes clearly labelled synthetic
data.

```bash
cd frontend && npm install && npm run dev
```

Tests:

```bash
pytest
```

```bash
cd frontend && npm test
```

### Deploying to GitHub Pages

1. In the repository go to **Settings → Pages** and set **Source** to **GitHub Actions**.
2. Run **Actions → Refresh data → Run workflow** once to build the first data.
3. Optional: add a `NOMIS_UID` repository secret ([free Nomis account](https://www.nomisweb.co.uk/myaccount/userjoin.asp)) for higher API limits.

Two workflows keep the site up to date:

- **Refresh data** (`refresh.yml`) rebuilds every dataset daily at 03:17 UTC, on demand, and whenever the pipeline
  code (`datadash/`) changes. It saves the result as the `dashboard-data` artifact (kept 30 days), raises an issue for
  sources that failed or stopped updating, then publishes.
- **Publish site** (`publish.yml`) runs on every push to `main`: it builds the latest code with the most recent
  refreshed data and publishes it in about two minutes. Site-only changes never wait for a data refresh.

The site will be at `https://<owner>.github.io/<repo>/`. Generated data are not committed, so the git history stays small.

### FOI research section

`foi.html` (linked as **FOI research** in the dashboard header) is a login-only area for FOI research. The team
uploads FOI responses (CSV or Excel). Each response is matched to police force areas, courts and tribunals, NHS trusts
or NHS areas, then mapped and ranked. Choosing a seat shows the force or trusts that serve it. It has two tabs:
**Policing** (by force) and **Health**, with four map layers: hospital **Trusts** (acute catchments), **ICBs** (and
Welsh health boards), **Mental health trusts** and **Ambulance trusts**.

- **Which trust is on which Health layer** comes from the team's list, `datadash/sources/foi_geo/trust_groups.json`
  (edit it to move a trust; old names are matched to today's trusts). Mental health and ambulance trusts publish no
  boundaries, so their areas are built from councils: ambulance services follow regions and counties; each council goes
  to the mental health trust running the most sites there (NHS ODS), with corrections in the same file.

- **Public reference data:** the boundaries and organisation lists it matches against are public. They include OHID's acute trust catchment areas (each neighbourhood is assigned to the trust most of its residents are admitted to). Courts have no published catchments, so each court in a response is drawn over the land nearest to it among the courts in that response, marked as approximate. The pipeline writes
  them to `data/foi/` (step `foi`).
- **Private uploads:** the uploads themselves are private. They live in a [Supabase](https://supabase.com) project,
  protected by its logins and row-level security:
  - Only people on the team list can read or add data.
  - Only the uploader or an admin can delete a dataset.
  - Original files are kept in a private bucket.

GitHub Pages only serves public files, so a password on the page alone could not protect anything. The protection is
in the database.

One-off setup (about 15 minutes, free tier):

1. **Create the project:** create a Supabase project. Choose a UK or EU region, such as London (eu-west-2).
2. **Create the tables:** open **SQL Editor → New query**, paste `supabase/schema.sql` and click **Run**. When a later update changes
   the schema, its pull request says so: paste and run the file again (it is safe to re-run, and upgrades existing tables).
3. **Lock down sign-in.** Under **Authentication → Sign In / Providers**:
   - Turn off **Allow new users to sign up**, so only invited people get accounts.
   - Keep **Email** enabled.
4. **Set the return address.** Under **Authentication → URL Configuration**, set **Site URL** to
   `https://<owner>.github.io/<repo>/foi.html` and add the same address under **Redirect URLs**. This is the page
   people land on from invite and password-reset emails.
5. **Add your team.** For each person:
   - In **Authentication → Users → Invite user**, enter their email. They get a link to choose a password.
   - Add them to the team list in **SQL Editor**:
     ```sql
     insert into foi_members (email, name, role) values ('name@example.org', 'Their Name', 'admin');  -- or 'member'
     ```
   - To remove someone: `delete from foi_members where email = '...';`. This takes effect immediately.
6. **Connect the site.** In **Project Settings → API**, copy the **Project URL** and the **anon public** key.
   - In GitHub, go to **Settings → Secrets and variables → Actions → Variables**.
   - Add them as repository *variables* named `SUPABASE_URL` and `SUPABASE_ANON_KEY`. The anon key is designed to
     be public; row-level security does the protecting. Never put the `service_role` key anywhere in the site.
   - Re-run the deploy.

Locally, `npm run dev` opens `/foi.html` in demo mode: any login works and uploads stay in that browser. To use the
real database, put the two values in `frontend/.env.local` as `VITE_SUPABASE_URL=...` and `VITE_SUPABASE_ANON_KEY=...`.

**Upload format:** one row per force, court, trust or NHS area, with its name (or ONS / ODS code) in one column and
figures in the others.
- Title lines above the header and total rows are skipped.
- Common name variants are recognised, e.g. "Avon & Somerset Constabulary" or "Newcastle upon Tyne Hospitals NHS FT".
- Close matches and unmatched rows are shown for checking before anything is saved.
- Withheld figures such as `<5` or `*` are kept as withheld, never as zero.
- Several years are recognised either as year columns ("2023", "2023/24", "Q2 2024"…) or as one row per area per year with a Year column, which is reshaped. Each measure then gets two standard maps, made automatically: **average per year** and **% change** from the first year to the last, alongside each single year; clicking an area shows its figures by year as a small chart.
- Count columns on force or NHS-area datasets can be shown per 100,000 residents. Residents are estimated from the
  seats each area covers.

**Ready-made datasets.** Some public data appears in the FOI section without anyone uploading it, tagged with its
source and linking to the page its figures were taken from (under the dataset's title, and in its About tab).
These datasets can't be edited or deleted, and they are rebuilt with each refresh:
- **police.uk** (Policing): crime by force, from the seat figures.
- **Official statistics by force, council and youth justice service** (Policing/Justice; `datadash/sources/foi_police_stats.py`), each with every year so the
  % change and trend views work:
  - **Home Office police workforce**, 2007 onwards: officers, PCSOs, police staff and designated officers (FTE).
  - **Home Office crime outcomes**, the last 10 years: the share of crimes recorded in each year that were charged or
    summonsed, for all crime and the main offence groups (including rape, burglary and shoplifting), and the share
    closed with no suspect identified.
  - **MHCLG council tax**, the last 10 years: the police part of a Band D bill. This covers England only, because
    Welsh precepts are set separately.
  - **ONS domestic abuse data tool**, from 2018/19: domestic abuse crimes and incidents per 1,000 people, and how
    those crimes were closed.
  - **Home Office police misconduct**, from 2021/22: officers and staff referred to misconduct proceedings (and per
    1,000 officers), and complaints about officers.
  - **Ministry of Justice Crown Court backlog**, from 2016, by **police force area**: open cases at the end of each
    year and in the latest quarter (and per 1,000 residents), open violence, sexual offence and rape cases, and cases
    received and completed each year. London's court areas add up to the Met and City of London, and one South
    Wales area covers South Wales, Gwent and Dyfed-Powys.
  - **Ministry of Justice proven reoffending**, from 2014: adults reoffending within a year by **council**, and
    children by **youth justice service**. It is published on 2019 council boundaries, so councils merged since are
    added into their successor.
  - **Youth Justice Board local level data**, from 2014/15, by **youth justice service**: children cautioned or
    sentenced, proven offences, and custodial sentences.
  - The Policing/Justice tab maps police force areas, councils (England and Wales) and youth justice
    services. Youth justice services are built from councils (county and unitary), with the services councils run
    together merged (see `datadash/sources/foi_geo/council_layers.py`).
  - They take about two minutes to download, mostly the outcomes files (about 40 MB a year), so a copy is reused for
    up to six days between refreshes.
- **ERIC** (Health): NHS England's Estates Returns Information Collection, trust-level, 2016/17 to 2025/26.
  - It covers car parking income, capital investment, fire safety, estates incidents, sites, energy and waste, income, and more.
  - There is one dataset per theme on each layer (Trusts, Mental health, Ambulance), with every year in each.
  - Merged trusts' figures are added to the trust that took them over.
  - digital.nhs.uk blocks automated downloads, so the returns are kept in `datadash/sources/eric/eric_trusts.csv.gz`
    (one row per trust per year).
  - To add a year, append that year's trust-level CSV rows to it, with the column names used there.
  - The source status turns "overdue" about a year after the latest year was added, as a reminder.
- **Removing them:** admins can remove a ready-made dataset for the whole team from its ⋯ menu ("Remove this dataset",
  or "Remove all … datasets" for every one from that source on the tab). This needs `supabase/schema.sql` to have
  been run since this was added, which creates the `foi_hidden_builtins` table. To bring datasets back, run in the
  Supabase SQL Editor `delete from foi_hidden_builtins;` (all of them), or for some only, e.g.
  `delete from foi_hidden_builtins where id like 'eric-parking%';`.

## Method notes

- **Standardisation**: "Where it stands out" and peer groups work on z-scores (seat value minus the mean
  across seats, divided by the standard deviation), so a percentage-point gap in a rare characteristic counts
  as much as a larger gap in a common one.
- **Policing**: each constituency's boundary polygon is queried against police.uk for the latest 3 months
  (`POLICE_MONTHS` to change it), then annualised per 1,000 residents. Crimes are located to anonymised map
  points, so seat-edge attribution is approximate. Outcome shares only count crimes with a final outcome;
  recent months are still being investigated, so treat them as provisional.
- **Census 2021 travel to work** was collected during lockdown (March 2021), so work-from-home figures are
  elevated.

## Roadmap

These parts of the original plan are not built yet:

- **Rail performance** (station delays and cancellations; station usage is included). Needs Rail Data Marketplace / HSP credentials; add
  them as a repository secret and write a `datadash/sources/rail.py` adapter.
- **Schools**: DfE Explore Education Statistics (KS4 / Progress 8) and Ofsted. Most data are school- or
  local-authority-level, so they need a school → constituency lookup.
- **Health services**: NHS GP access and waiting lists by ICB, apportioned to constituencies.
- **Energy**: DESNZ EPC ratings and fuel poverty (sub-regional fuel poverty is published by LSOA → best-fit to
  constituencies).
- **Small-area view**: LSOA/MSOA layer (PMTiles) with drill-down from constituency.
- **Ward-level and local-election data** (Democracy Club), swing/marginality modelling and MRP integration.
- **Hansard / written questions** matched to the seat's outlier metrics (a count of each MP's written questions is included).
