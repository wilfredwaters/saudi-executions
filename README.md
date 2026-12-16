# Put to Death: Saudi Arabia's executions

Every execution Saudi Arabia announced, one dot per person, on a globe and a
timeline, with the protests and appeals that tried to stop them as arcs to the
Royal Court. Static page, CesiumJS from a CDN: `python3 -m http.server`, open
`index.html`; `index.html#2019` opens at 2019.

## Data

| File | What | Made by |
|---|---|---|
| `data/executions.csv` | one row per person, from Interior Ministry statements on SPA | `tools/harvest_spa.py`, `tools/parse_spa.py` |
| `data/alqst_2019.csv` | ALQST's named list for 2019 | hand, from alqst.org |
| `data/annual.csv` | Amnesty yearly counts 1985-2015 (approximate, read from its chart; 2007 from its 2008 report), NGO totals since | hand |
| `data/deathrow.csv` | death-row cases known to ESOHR; no official total exists | hand |
| `data/demands.csv` | protests, appeals and condemnations, with sources | hand |
| `data/children.csv` | people executed for offenses as children, named by NGOs | hand |
| `data/moments.csv` | plain-language captions for key moments; `{y:YYYY}`-style counts filled from the records | hand |
| `data.js` | all of the above for the page | `python3 tools/build.py` |

The guided tour: `tour.js` (engine, from DeKalb's Empty Seats, with its pointer tip fixed) and `tour-steps.js` (one step per control).

`raw/` (git-ignored) holds SPA's statement texts; only extracted facts are published.

## Records

`tools/harvest_spa.py "<phrase>" <tag>` pages SPA's search API (start=0, rows=50)
into `raw/spa/`. Seven phrases cover 2,700+ items; `tools/parse_spa.py` keeps
2,081 execution statements, 2,619 people (2004-2026). The archive is nearly
empty for 2010-2013. Yearly records match rights-group totals within ~2% for
2019 and 2023-2025; the chart draws any shortfall against a full-year count in gray.
`data/Manus data from SPA/` (git-ignored) is a second, single-phrase harvest
used as a cross-check.
