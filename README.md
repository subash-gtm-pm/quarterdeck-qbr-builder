# Quarterdeck

[![CI](https://github.com/subash-gtm-pm/quarterdeck-qbr-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/subash-gtm-pm/quarterdeck-qbr-builder/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64)
![License MIT](https://img.shields.io/badge/license-MIT-yellow)

## In plain English

Quarterdeck writes the quarterly business review a customer success manager used to build by hand. It reads how a customer uses the product, what they pay, and how support treated them, then turns that into a short slide deck with an ROI story. The person in the meeting still decides what to recommend. The tool stops them spending the week copying numbers between a spreadsheet and PowerPoint. Every figure in the deck comes from a recorded input or a formula you can recompute. The customers in this repository are fictional, so the project can be cloned and run without anyone's real data.

## The business problem

A quarterly business review (QBR) is the meeting where a software company and a customer look at the last three months and decide whether to renew, expand, or fix something. The customer success manager (CSM) is supposed to be the advisor in that room. In practice they spend the days before the meeting pulling usage out of an admin tool, contract value out of the CRM, and ticket performance out of the support desk, then rebuilding the same story in a slide template. The meeting becomes a debate about whether the spreadsheet matches the deck.

This is a go-to-market (GTM) problem. GTM is everything between the product and revenue: marketing, sales, and customer success. GTM engineering is the work of wiring those teams to product data so a renewal conversation starts from facts. Quarterdeck is that wire for the QBR. The CSM still owns the judgment: the hourly rate, how many minutes a workflow saves, and what to ask for next. The deck is the leave-behind, not the job.

The demo vendor is Bramble, a fictional operations platform with two modules, Floorboard (daily workflows) and Gauge (quality checks). Nothing in `data/fixtures` is a real customer, contract, or ticket history.

## Roles this demonstrates

| Role | What in this repo is that work |
| --- | --- |
| GTM Engineer | The product itself: CRM, usage, and support joined into a renewal deck a CSM can run |
| Data Engineer | Typed connectors, a metric ledger with formula and input ids, and checks that reject impossible counts |
| Data Analyst | Adoption versus utilization, quarter-over-quarter change, peer percentiles, and the ROI write-up |
| AI Engineer | An optional language-model rewrite that is rejected if it adds a number the template did not already use |

Data scientist does not apply. There is no trained model and no statistical fit. The health label is a point score. The percentile is linear interpolation on five published knots. Both are documented in `docs/roi-methodology.md`.

## How it works

```mermaid
flowchart LR
  subgraph sources [Facts]
    U[data/fixtures/usage.json]
    C[accounts.json and billing.json]
    S[support.json]
    B[benchmarks.json]
  end
  subgraph core [src/quarterdeck]
    CON[connectors/fixtures.py]
    ROI[roi/engine.py]
    RULES[roi/rules.py]
    NAR[narrative/templates.py]
    GRD[narrative/guard.py]
    PPT[deck/pptx_renderer.py]
    HTM[deck/html_renderer.py]
  end
  U --> CON
  C --> CON
  S --> CON
  B --> ROI
  CON --> ROI
  ROI --> RULES
  RULES --> NAR
  NAR --> GRD
  GRD --> PPT
  GRD --> HTM
```

Walkthrough for one account, for example Vesper Freight in Q3 2026:

1. `connectors/fixtures.py` reads the JSON book. `connectors/bundle.py` chooses those files unless a live API URL is set.
2. `roi/engine.py` `build_qbr` copies raw counts into a `MetricLedger`, then appends computed records (adoption, hours, dollars, ROI, payback). Each computed record stores its formula and the ids of its inputs.
3. The same module adds quarter-over-quarter deltas against Q2, and `roi/benchmarks.py` places five metrics on the synthetic peer curve for that account's segment.
4. `roi/rules.py` scores health and writes wins, risks, opportunities, and at most four recommendations. The sentences only contain numbers produced by `formatting.py`.
5. `narrative/templates.py` builds the executive bullets and the notes under the charts. `narrative/guard.py` parses the prose and raises if any number is not one of those formats.
6. If a polish provider is configured, `narrative/polish.py` may rephrase. A new number is discarded and the template is what ships.
7. `deck/charts.py` draws four PNGs at the exact inch size of the slide slot. `deck/pptx_renderer.py` and `deck/html_renderer.py` place the same cards and sentences. `deck/layout_audit.py` rejects a shape that leaves the slide or overlaps another.
8. `deck/slides_exporter.py` writes `slides.json`. `service.py` is what `cli.py`, `api/app.py`, and `portal/streamlit_app.py` call.

## Data

All customer data in this repository is synthetic and hand-written. There is no generator and no sample drawn from a real book. The files live in `data/fixtures/` and each one sets `"synthetic": true`. Emails use the `.example` domain. The field list is `docs/data-dictionary.md`.

| File | What it holds |
| --- | --- |
| `manifest.json` | Vendor, modules, and the Q1–Q3 2026 calendar, including the day each pack was "prepared" |
| `accounts.json` | Six fictional accounts: name, segment, CSM, buyer role, contract start, renewal |
| `usage.json` | Seats, active users, seat-weeks, teams, workflows, deflected tickets, module actives |
| `support.json` | Tickets, SLA counts, P1 incidents, CSAT sum and responses, response and resolution hours |
| `billing.json` | ARR, open expansion pipeline, discount, billing status, by quarter |
| `benchmarks.json` | Synthetic peer knots (p10, p25, p50, p75, p90) and a cohort size per segment |

Realistic on purpose: Vesper adds seats and still has to activate them. Hartwell uses Floorboard and barely uses Gauge. Cinder is a large contract with falling adoption and a near renewal. Lowcountry never really launched. Support can miss an SLA. ARR can change between quarters.

Simplified on purpose: counts are already rolled up for the quarter (no event log). Every quarter is 13 weeks. Value has two drivers only. The peer "cohort" is a table of knots, not 48 real companies. Health is a point score. Six accounts. One currency. Every invoice in the fixture is `current`. CSAT is a sum divided by a response count, not a survey export.

## Run it in 5 minutes

From the repository root, with Python 3.11 or newer. These are the commands the CI workflow runs, plus the demo:

```bash
python3 -m venv /tmp/qd-ci-venv
/tmp/qd-ci-venv/bin/pip install -e ".[dev]"
/tmp/qd-ci-venv/bin/ruff check src tests
/tmp/qd-ci-venv/bin/ruff format --check src tests
/tmp/qd-ci-venv/bin/pytest -q
/tmp/qd-ci-venv/bin/python -m quarterdeck demo --out /tmp/qd-demo
```

`pytest` is the test gate. `python -m quarterdeck demo` writes six decks under `out/demo/<account-id>/`: `deck.pptx`, `deck.html`, `ledger.json`, and `slides.json`. Open the HTML deck in a browser. Arrow keys flip slides. Print is the PDF path.

One account, different hourly rate:

```bash
/tmp/qd-ci-venv/bin/python -m quarterdeck generate \
  --account cinder-retail --quarter 2026Q3 --hourly-rate 110 --out out/cinder
```

API and portal, if you want them:

```bash
make api      # http://127.0.0.1:8841/docs
make portal   # http://127.0.0.1:8842
```

Docker: `docker compose up --build` serves the API on port 8841 and the portal on 8842.

## Results

Business figures below are the default assumptions: **$92 per hour**, **18 minutes** per completed workflow, **22 minutes** per deflected ticket, quarter **2026Q3** prepared **2026-10-06**. They come from the fixtures and the formulas in `roi/engine.py`. `python -m quarterdeck demo` prints them. `tests/test_roi.py` locks Vesper Freight's raw hours, dollars, ROI, and payback against that formula. Re-running the demo does not change these business figures. It does change the milliseconds, which depend on the machine, so those are not listed here.

| Account | Health | ARR | Value delivered | ROI | Payback | Adoption | SLA |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Vesper Freight | expanding | $186,000 | $128,585 | 2.77x | 4.3 mo | 93.3% | 100.0% |
| Marlow Health | steady | $132,000 | $51,091 | 1.55x | 7.8 mo | 77.5% | 100.0% |
| Cinder Retail | at_risk | $240,000 | $18,326 | 0.31x | 39.3 mo | 29.0% | 84.4% |
| Pellucid Payments | expanding | $410,000 | $242,328 | 2.36x | 5.1 mo | 88.8% | 96.3% |
| Hartwell Manufacturing | steady | $275,000 | $92,644 | 1.35x | 8.9 mo | 76.0% | 100.0% |
| Lowcountry Grocers | at_risk | $54,000 | $5,238 | 0.39x | 30.9 mo | 27.5% | 73.7% |

Each deck is 9 slides. The layout audit in `deck/layout_audit.py` runs inside `python -m quarterdeck demo` and inside `tests/test_deck.py`.

The same demo command, run on this checkout with Python 3.12, fixture connectors, and LibreOffice not installed (so PNG export was skipped), printed:

- Accounts: 6. Decks: 6. Layout issues: 0.
- Total: 2.18 s. Mean per deck: 364 ms.
- Per deck: Vesper Freight 403 ms, Marlow Health 373 ms, Cinder Retail 354 ms, Pellucid Payments 341 ms, Hartwell Manufacturing 346 ms, Lowcountry Grocers 363 ms.

Those milliseconds are this machine only. The business columns above matched that run exactly. `pytest -q` in the same virtualenv reported 33 passed.

Vesper's worked arithmetic, also in `docs/roi-methodology.md`: 4,280 workflows at 18 minutes and 310 deflected tickets at 22 minutes are 1,397.7 hours. At $92 an hour that is $128,585. Quarterly contract cost is $186,000 / 4 = $46,500. The multiple is 2.77x. Payback is 4.3 months.

Changing Cinder's hourly rate from $92 to $150 scales the ROI multiple from 0.31x to 0.50x and does not change hours. That is what `tests/test_roi.py` asserts for a doubled rate, and what the portal slider does.

## Design decisions and tradeoffs

The long form is `docs/decisions.md`. The short form:

- The ledger is the product. Prose is a view. A language model may rephrase and may not add a number.
- Fixtures are edited JSON, not a random generator, so each account's story stays stable and the tests stay exact.
- Two value drivers only. A third dollar figure with no source count would be fiction.
- One ROI ratio. Saying "value versus quarterly cost" and "annualized value versus ARR" as if they were different wins would double-count the same math.
- Health is a scorecard a CSM can explain, not a churn model nobody can defend in the room.
- Peer percentiles use five knots. Inventing a smoother curve would pretend the fixture held more information than it does.
- Charts are matplotlib at a fixed size. Plotly's static export needs a browser, and a tight bounding box gets stretched on the slide.
- Live HTTP does not retry. The deck should fail visibly.
- OpenTelemetry is pinned below 1.46 because FastAPI 0.165 calls `get_logger` positionally and 1.46 rejects that. FastAPI's own telemetry is turned off when the constructor allows it.

## Limitations

- The book is six fictional accounts. A percentile against "48 mid-market accounts" is a labelled synthetic curve, not a study.
- Usage arrives pre-aggregated. Quarterdeck does not rebuild a quarter from events.
- Hours saved are count times an assumption. They are not a measured time study. The deck says so.
- The health score is not a probability of renewal.
- The language-model guard checks numeric tokens. It does not prove a surviving number still refers to the same noun. Default mode never calls a model. KPIs are drawn from the ledger in code.
- The Google Slides path writes a JSON payload. With a token it creates an empty presentation. It does not fill the slides.
- Live connectors are adapters with tests against sample payloads. The demo does not call Salesforce, HubSpot, or Zendesk.
- Wall-clock time varies by machine and by whether LibreOffice is installed to render PNGs. Do not quote a millisecond from an old run as if it were a property of the math.

## What I'd build next

- A sync job that rolls raw product events up into the usage quarter, instead of accepting a pre-aggregate.
- Peer curves computed from a real book, kept beside the synthetic knots and labelled as such.
- The Slides `batchUpdate` that fills placeholders after the presentation id comes back.
- Another value driver only when a new source count exists. No driver without a field.

## Glossary

| Term | Meaning here |
| --- | --- |
| QBR | Quarterly business review. The customer meeting this deck is for |
| CSM | Customer success manager. The user of the portal |
| GTM | Go to market. Marketing, sales, and customer success, and the data they share |
| ARR | Annual recurring revenue. The contract value in force that quarter |
| ROI multiple | Value delivered this quarter divided by ARR/4 |
| Payback | How many months of this quarter's value it takes to cover one year of ARR, if the quarter repeated |
| Adoption | Share of licensed seats with at least one key action in the quarter |
| Seat utilization | Share of seat-weeks that had a weekly active user. Harder to inflate than adoption |
| Team breadth | Share of provisioned teams that were active |
| SLA | Service level agreement. Here, the share of eligible tickets that met it |
| P1 | The urgent incident class. The count is separate from the name |
| QoQ | Quarter over quarter. This quarter compared with the prior one |
| Pipeline | Open expansion dollars on the account in the CRM, not a computed wish |
| Ledger | The list of metric records. The only legal source of a number on a slide |
| Grounding | The check that prose numbers match the ledger's formatted values |
| Floorboard / Gauge | Bramble's two fictional modules: daily workflows, and quality checks |

## Configuration

Copy `.env.example` to `.env` only to override a default. The demo runs with an empty environment.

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
├── data/fixtures/          # hand-written synthetic book
├── docs/                   # architecture, decisions, data dictionary, ROI method, runbook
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

**`python -m quarterdeck demo` is slow.** LibreOffice is on `PATH`, so the demo also converts each deck to PNG. That time is conversion, not the ROI math.

**Polish did nothing.** No key was set, or the model returned a number that was not in the template. The deck still ships. Check `narrative_mode` on the API response.

**A slide number failed the guard.** The template inserted a digit that no metric formats to. Dates (`YYYY-MM-DD`), quarter labels (`Q3`), years, and the incident class `P1` are stripped before the check. Anything else has to be a formatted metric.

**Streamlit asks for an email.** `STREAMLIT_BROWSER_GATHER_USAGE_STATS=false` is set by the Makefile and `.streamlit/config.toml`.

## License

MIT. Copyright 2026 Subash S. See [LICENSE](LICENSE).

Built by Subash S as a GTM engineering portfolio project.
