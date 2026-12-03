# Quarterdeck

[![CI](https://github.com/subash-gtm-pm/quarterdeck-qbr-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/subash-gtm-pm/quarterdeck-qbr-builder/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64)
![License MIT](https://img.shields.io/badge/license-MIT-yellow)

Quarterdeck builds a quarterly business review from the customer book so a customer success manager walks into the meeting as an advisor, not as the person who spent the week copying numbers into slides.

It reads usage, CRM, and support facts, computes a deterministic ROI pack, writes the narrative from those figures, and renders a branded 9-slide deck as PowerPoint and as a self-contained HTML preview. A CSM can change the hourly rate and download a new deck from the portal. Every figure on the deck is a fixture or a formula, and the narrative is rejected if a number cannot be traced to the metric ledger.

The bundled book is **synthetic**. The vendor is Bramble, a fictional operations platform. The six accounts are fictional. Nothing in `data/fixtures` is a real customer, contract, or ticket history.

## The business problem

A QBR still starts in spreadsheets. The CSM pulls MAU from the product admin, ARR from Salesforce, SLA from Zendesk, then rebuilds the same ROI story in a slide template. The meeting that should be about the renewal becomes a meeting about whether the spreadsheet matches the deck.

Quarterdeck takes that assembly step. The CSM still owns the judgment: the hourly rate, the minutes a workflow saves, and what to ask for next. The deck is the leave-behind, not the job.

## Results at a glance

Measured on the authoring run (Python 3.12, fixture connectors, PNG export off because LibreOffice was not on `PATH` for that run). `make demo` wrote six decks. The layout audit reported **0 issues**. Re-run `make demo` to write a fresh `out/demo/summary.json`. Times move a little between machines. The ROI figures do not, for the same assumptions.

Assumptions for this run: **$92 / hour**, **18 minutes** saved per completed workflow, **22 minutes** saved per deflected ticket. Quarter: **Q3 2026**, prepared **2026-10-06**.

| Account | Health | ARR | Value delivered | ROI | Payback | Adoption | SLA | Generation |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vesper Freight | expanding | $186,000 | $128,585 | 2.77x | 4.3 mo | 93.3% | 100.0% | 438 ms |
| Marlow Health | steady | $132,000 | $51,091 | 1.55x | 7.8 mo | 77.5% | 100.0% | 379 ms |
| Cinder Retail | at_risk | $240,000 | $18,326 | 0.31x | 39.3 mo | 29.0% | 84.4% | 385 ms |
| Pellucid Payments | expanding | $410,000 | $242,328 | 2.36x | 5.1 mo | 88.8% | 96.3% | 383 ms |
| Hartwell Manufacturing | steady | $275,000 | $92,644 | 1.35x | 8.9 mo | 76.0% | 100.0% | 373 ms |
| Lowcountry Grocers | at_risk | $54,000 | $5,238 | 0.39x | 30.9 mo | 27.5% | 73.7% | 390 ms |

- Accounts processed: **6**
- Decks written: **6**
- Slide count per deck: **9**
- Layout issues: **0**
- Total wall time: **2.35 s**
- Mean per deck: **392 ms** (fastest 373 ms, slowest 438 ms)
- Tests on that tree: **33 passed** (`pytest`)

A later check with LibreOffice and `pdftoppm` rendered Vesper Freight, Cinder Retail, and Hartwell Manufacturing to 9 PNGs each. Those PNGs are how the slide layout was inspected. They are not committed.

## Architecture

```mermaid
flowchart LR
  subgraph sources [Facts]
    U[Usage API or fixture]
    C[CRM native, Salesforce, or HubSpot]
    S[Support API or Zendesk-style aggregate]
    B[Synthetic peer curves]
  end
  subgraph core [Quarterdeck]
    CON[Connectors]
    ROI[ROI engine and ledger]
    RULES[Health, risks, opportunities]
    NAR[Template narrative]
    GRD[Number grounding guard]
    POL[Optional LLM polish]
    PPT[PPTX plus charts]
    HTM[HTML deck]
    GSL[Slides payload]
  end
  U --> CON
  C --> CON
  S --> CON
  B --> ROI
  CON --> ROI
  ROI --> RULES
  RULES --> NAR
  NAR --> GRD
  GRD --> POL
  POL --> GRD
  GRD --> PPT
  GRD --> HTM
  PPT --> GSL
  CLI[CLI make demo] --> core
  API[FastAPI POST /v1/qbr/generate] --> core
  POR[Streamlit portal] --> core
```

The ledger is the contract. Connectors only contribute raw counts and contract fields. The engine appends computed records with a formula and the ids of the inputs. Slides format those records. The guard parses the prose and rejects any numeric token that no record's canonical format produces.

## Quickstart

```bash
python3 -m pip install -e ".[dev]"
make demo
```

Decks land in `out/demo/<account-id>/`:

- `deck.pptx` — the leave-behind
- `deck.html` — open in a browser, arrow keys flip slides, print saves a PDF
- `ledger.json` — every metric record
- `slides.json` — the mock Google Slides payload

Open one HTML deck:

```bash
python3 -m http.server 8843 --directory out/demo/vesper-freight
```

Then visit `http://127.0.0.1:8843/deck.html`.

One account, with a different hourly rate:

```bash
python3 -m quarterdeck generate --account cinder-retail --quarter 2026Q3 --hourly-rate 110 --out out/cinder
```

API and portal, in two terminals:

```bash
make api      # http://127.0.0.1:8841/docs
make portal   # http://127.0.0.1:8842
```

```bash
curl -s http://127.0.0.1:8841/health
curl -s -X POST http://127.0.0.1:8841/v1/qbr/generate \
  -H 'content-type: application/json' \
  -d '{"account_id":"vesper-freight","hourly_rate_usd":100}'
```

Docker:

```bash
docker compose up --build
```

The API listens on port **8841** and the portal on **8842**.

## What is mocked, and what is real

| Piece | Default | Live path |
| --- | --- | --- |
| Usage, CRM, support | Synthetic fixtures in `data/fixtures` | Set `USAGE_API_BASE_URL`, `CRM_API_BASE_URL`, `SUPPORT_API_BASE_URL` |
| CRM shape | Native JSON, same as the fixture | `CRM_PROVIDER=salesforce` or `hubspot` runs the tested mappers |
| Support shape | Native JSON | `SUPPORT` provider `zendesk` maps an aggregated Zendesk-style payload |
| Peer benchmarks | Synthetic curves shipped with the book | Not a live industry feed |
| Narrative | Deterministic templates | `QUARTERDECK_NARRATIVE_POLISH=openai`, `anthropic`, or `ollama` |
| Google Slides | `slides.json` mock on every generate | `GOOGLE_SLIDES_ACCESS_TOKEN` creates an empty presentation and returns its id |
| Charts | matplotlib PNGs at 200 DPI | No external chart service |

The polish step may rephrase sentences. It may not add a number. If it does, Quarterdeck keeps the template and records `narrative_mode=rejected_ungrounded`. With no API key, polish stays on the template and records `template_no_credentials`.

The live Google Slides call creates the presentation shell. Inserting body text needs the placeholder ids returned by that create call. The mock file is the reviewable payload. See `docs/runbook.md`.

## Configuration

Copy `.env.example` to `.env` only if you need to override a default. The demo runs with an empty environment.

| Variable | Default | Purpose |
| --- | --- | --- |
| `QUARTERDECK_ENV` | `local` | Label only |
| `QUARTERDECK_FIXTURE_DIR` | `data/fixtures` | Fixture root |
| `QUARTERDECK_OUTPUT_DIR` | `out` | Deck output |
| `QUARTERDECK_DEFAULT_QUARTER` | `2026Q3` | Demo quarter |
| `QUARTERDECK_HOURLY_RATE_USD` | `92` | Assumption |
| `QUARTERDECK_MINUTES_PER_WORKFLOW` | `18` | Assumption |
| `QUARTERDECK_MINUTES_PER_DEFLECTED_TICKET` | `22` | Assumption |
| `QUARTERDECK_NARRATIVE_POLISH` | `off` | `off`, `openai`, `anthropic`, `ollama` |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | empty / `gpt-4o-mini` | Optional polish |
| `ANTHROPIC_API_KEY` / `ANTHROPIC_MODEL` | empty | Optional polish |
| `OLLAMA_HOST` / `OLLAMA_MODEL` | empty / `llama3.2` | Optional polish |
| `USAGE_API_BASE_URL` / `USAGE_API_TOKEN` | empty | Live usage |
| `CRM_API_BASE_URL` / `CRM_API_TOKEN` / `CRM_PROVIDER` | empty / `native` | Live CRM |
| `SUPPORT_API_BASE_URL` / `SUPPORT_API_TOKEN` | empty | Live support |
| `GOOGLE_SLIDES_ACCESS_TOKEN` | empty | Live Slides create |
| `QUARTERDECK_API_HOST` / `QUARTERDECK_API_PORT` | `127.0.0.1` / `8841` | API |
| `QUARTERDECK_PORTAL_PORT` | `8842` | Streamlit |

## Project tree

```
.
├── data/fixtures/          # synthetic book: accounts, usage, support, billing, benchmarks
├── docs/                   # architecture, data dictionary, ROI method, runbook, build guide
├── src/quarterdeck/
│   ├── api/                # FastAPI
│   ├── connectors/         # fixtures, live HTTP, Salesforce / HubSpot / Zendesk mappers
│   ├── deck/               # charts, PPTX, HTML, layout audit, Slides payload
│   ├── narrative/          # templates, grounding guard, optional polish
│   ├── portal/             # Streamlit CSM portal
│   ├── roi/                # engine, percentiles, health and insight rules
│   ├── cli.py
│   └── service.py
├── tests/
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

## Tests

```bash
make test
make lint
make ci
```

| Module | What it locks |
| --- | --- |
| `tests/test_roi.py` | Vesper Q3 hours, dollars, ROI, payback against the formula; rate scaling; health labels |
| `tests/test_qoq.py` | Absolute, relative, and percentage-point deltas; Q1 has no prior |
| `tests/test_benchmarks.py` | Percentile knots, midpoint, tails |
| `tests/test_grounding.py` | Template prose for every account and quarter; a fake 99.4% is rejected; a rephrase is kept |
| `tests/test_deck.py` | 9 slides, layout audit, chart pixel size, PPTX and HTML numbers, accent override |
| `tests/test_api.py` | Health, account list, 404, 422, generate and download |
| `tests/test_connectors.py` | Fixture miss, Salesforce, HubSpot, Zendesk aggregate, live HTTP with a mock transport |

CI on GitHub Actions runs ruff and pytest on Python 3.12. See `.github/workflows/ci.yml`.

## Troubleshooting

**`Fixture directory does not exist`.** Run commands from the repo root, or set `QUARTERDECK_FIXTURE_DIR`.

**Port already in use.** `make api PORT_API=8847` or `make portal PORT_PORTAL=8848`.

**`make demo` is slow the second time.** LibreOffice is on `PATH`, so the demo also converts each deck to PNG. That time is conversion, not the ROI math. The generation row in the table above is the run without that conversion.

**Polish did nothing.** No key was set, or the model returned a number that was not in the template. The deck still ships. Check `narrative_mode` on the API response.

**A slide number failed the guard.** The template inserted a digit that no metric formats to. Dates (`YYYY-MM-DD`), quarter labels (`Q3`), years, and the incident class `P1` are stripped before the check. Anything else has to be a formatted metric.

**Streamlit asks for an email.** `STREAMLIT_BROWSER_GATHER_USAGE_STATS=false` is set by the Makefile and `.streamlit/config.toml`.

## FAQ

**Are these real customers?** No. The fixture files set `synthetic: true`. The cover and the portal say so.

**Why is ROI a multiple of quarterly cost, not a magic percent?** Quarterly value divided by ARR/4 is the same ratio as annualized value divided by ARR, if this quarter repeated. The methodology page says that out loud so the multiple is not double-counted.

**Can the model invent a percentile?** Not on the default path. Percentiles are linear interpolation on the synthetic knots in `benchmarks.json`. The polish adapter is not allowed to introduce a new numeric token.

**Why matplotlib and not Plotly?** The deck needs a PNG at a known size so the slide slot does not stretch it. Plotly's static export needs a browser. Matplotlib writes the PNG with the Agg backend and no network.

**Where do I change the brand?** `src/quarterdeck/deck/theme.py` has `bramble` and `slate`. An account may set `accent` to override the copper. Vesper Freight does.

## Roadmap

- A sync job that rolls raw product events up into the usage quarter, instead of accepting a pre-aggregate.
- Renewal-cohort benchmarks computed from the live book, beside the shipped curves.
- Slides batchUpdate that fills placeholders after the presentation is created.
- A second value driver only when a real event count exists for it. No new driver without a source field.

## License

MIT. Copyright 2026 Subash S. See [LICENSE](LICENSE).

Built by Subash S as a GTM engineering portfolio project.
