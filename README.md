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
| `data/annual.csv` | Amnesty yearly counts 1985-2015 (read from its chart; sum 2,208), NGO totals since | hand |
| `data/deathrow.csv` | death-row cases known to ESOHR; no official total exists | hand |
| `data/demands.csv` | protests, appeals and condemnations, with sources | hand |
| `data/children.csv` | people executed for offenses as children, named by NGOs | hand |
| `data.js` | all of the above for the page | `python3 tools/build.py` |

`raw/` (git-ignored) holds SPA's statement texts; only extracted facts are published.

## Open

SPA's search API stopped answering scripted requests after the first page, so
only 10 statements are harvested. Years 2009-2026 need a record source.
