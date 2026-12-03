# Build guide

This is the order Quarterdeck was built, and why each step is there. You can replay it in a fresh directory. The commands assume Python 3.11+ and a shell.

The product decision came first. A QBR tool that "uses AI to write slides" will invent a percentile. A CSM cannot take that into a renewal. So the first object in the system is a metric record, and the last check before a file is written is "does every number on this page match a record."

## 1. Name the thing and the book

The project is **Quarterdeck**: the deck a CSM stands on for the quarterly review. The fictional vendor whose book we generate is **Bramble**, an operations platform with two modules, Floorboard and Gauge. Six accounts cover the states a CSM actually manages:

- Vesper Freight and Pellucid Payments are expanding.
- Marlow Health and Hartwell Manufacturing are steady. Hartwell uses Floorboard and barely uses Gauge, which is a cross-sell, not a celebration.
- Cinder Retail is a large renewal that is going badly. Lowcountry Grocers is a small logo that never activated.

They are labelled synthetic in the fixture file and on the cover. Emails end in `.example`.

## 2. Start the package

```bash
mkdir -p src/quarterdeck data/fixtures tests docs
python3 -m venv .venv && source .venv/bin/activate
```

`pyproject.toml` uses a `src` layout and setuptools. Dependencies are the ones the deck needs and no others: FastAPI, uvicorn, pydantic, python-pptx, matplotlib, streamlit, httpx. Dev extras are pytest and ruff.

```bash
pip install -e ".[dev]"
```

Editable install means `import quarterdeck` works from the repo, and `Path(__file__).parents[2]` in `config.py` still points at the repo root where `data/fixtures` lives. That path is what Docker uses too, with `WORKDIR /app`.

## 3. Write the fixtures before the math

The usage file is a JSON object keyed by account, then quarter. Same for support and billing. A manifest holds the calendar: Q1, Q2, Q3 of 2026, each with a `prepared_on` date the day the pack would have been built. Days-to-renewal uses that date, not `date.today()`, so a deck generated in December still says Cinder has 75 days. The demo is reproducible.

Why pre-aggregated counts instead of fake event logs: the product boundary is honest. Quarterdeck does not pretend to be the warehouse. A usage API would already have rolled the quarter up. The connector validates the rollup (active users cannot exceed seats, seat-weeks cannot exceed seats times 13).

Replay the load:

```bash
python3 -c "from quarterdeck.config import Settings; from quarterdeck.connectors.bundle import load_bundle; b=load_bundle(Settings()); print(len(b.crm.list_accounts()))"
```

You should see `6`.

## 4. Put every number in a ledger

`MetricRecord` is the whole idea. Fields: `metric_id`, `name`, `period`, `value`, `unit`, `source`, `formula`, `inputs`. The id is `{account}:{period}:{name}`.

`compute_quarter` in `roi/engine.py` does this in order:

1. Copy raw counts in, source `usage_api`, `support_api`, or `crm`.
2. Compute ratios and the value stack. Each computed record lists the input ids.
3. After all quarters in the history are in, add quarter-over-quarter records for the selected quarter only.
4. Interpolate percentiles against the segment curve.
5. Score health.

Policy constants (60 minutes, 4 quarters, 3 months, the 15% seat proposal) are records too. The appendix formula says `arr_usd / quarters_per_year` instead of `arr_usd / 4`, so a stray digit does not sneak onto the slide.

Try the worked example:

```bash
python3 - <<'PY'
from quarterdeck.config import Settings
from quarterdeck.connectors.bundle import load_bundle
from quarterdeck.models import ValueAssumptions
from quarterdeck.roi.engine import build_qbr
pkg = build_qbr("vesper-freight", "2026Q3", ValueAssumptions(), load_bundle(Settings()))
for name in ("hours_saved", "value_delivered_usd", "roi_multiple", "payback_months"):
    rec = pkg.ledger.get(name, "2026Q3")
    print(f"{name:24} {rec.value:.4f}  {rec.formula}")
PY
```

Vesper's ROI should print near `2.7653`. The slide will say `2.77x`. The test locks the raw float, and the formatter locks the display.

## 5. Percentiles are interpolation, not a vibe

`roi/benchmarks.py` walks the knots. Halfway between p50 and p75 is the 62.5th percentile. Below p10 scales down toward 1. Above p90 walks toward 99 and stops. The curve is in the fixture, with a cohort size, and the narrative says "synthetic mid-market curve, a cohort of 48 accounts." That sentence is allowed to contain 48 because `cohort_n` is a metric.

```bash
python3 -m pytest tests/test_benchmarks.py -q
```

## 6. Health and the sentences come from rules

`roi/rules.py` is a scorecard. Thresholds are named constants and documented in `docs/roi-methodology.md`. The label is not stored in the fixture. If you change a threshold, the health test will move, and you update both.

Sentences are f-strings around `format_metric`. They do not mention the threshold number. "Adoption is 29.0% of 200 seats" is grounded. "Adoption is below the 45% floor" would fail the guard unless 45 were a metric you intended to print.

Recommendations are the fired rules, capped at four, because the slide has room for four cards and a CSM will not read twelve.

## 7. One formatter, then a guard

`formatting.py` is the only function that turns a float into text. Ratios become `93.3%`. Dollars become `$128,585`. The guard does not reimplement rounding. It formats every record, parses the numeric tokens out of those strings, and requires the prose to use that same set.

Tokens that are not claims get stripped first: ISO dates, `Q3`, the year, and the incident class `P1`. The count in "0 P1 incidents" remains, and it has to match the `p1_incidents` record.

The polish adapter is optional and off by default. It may call OpenAI, Anthropic, or Ollama. Afterwards, `novel_numbers` demands that every token in the rewrite already appeared in the template. A test feeds a rewriter that appends "99.4%" and asserts the mode is `rejected_ungrounded` and the template was kept.

```bash
python3 -m pytest tests/test_grounding.py tests/test_roi.py tests/test_qoq.py -q
```

## 8. Charts at the size of the hole they sit in

A common failure is a chart exported with `bbox_inches="tight"` and then stretched into a rectangle. Labels clip, or the picture looks soft. Here the slide slot is decided first (`8.0` by `4.2` inches for the trend charts, `12.3` by `4.8` for the percentile bars). The figure uses that figsize at 200 DPI, and `subplots_adjust` keeps the legend inside the figure. The PNG is placed in a box of the same inches.

Y-axis ticks on the rate charts are 0, 25, 50, 75, 100 with headroom to 112 so the 100 line is not the edge of the image. Bar charts do not also print a number on every bar. The KPI cards carry the quarter's figures, and nine labels on three groups collide. The benchmark chart does label each bar with the formatted percentile, and the test checks those strings against the ledger.

```bash
python3 -m pytest tests/test_deck.py::test_chart_pixels_match_the_slide_slot -q
```

## 9. The PowerPoint

`pptx_renderer.py` uses a blank layout on a 13.333 by 7.5 inch slide. Helpers place rectangles and text boxes in inches, converted to EMU with rounding. Text lives inside the card shape rather than in a second box on top of it, which removes a whole class of overlap.

The layout audit then opens the file and checks every shape:

- It stays inside the slide.
- If two shapes overlap and neither contains the other, that is a bug.
- A picture is at least an inch on a side.
- A slide has some text.

Containment is what lets the ink panel hold the account name. A partial overlap is what would catch a chart sitting on a title.

```bash
python3 -m pytest tests/test_deck.py -q
```

With LibreOffice and poppler installed, you can also look:

```bash
python3 -m quarterdeck generate --account vesper-freight --png --out out/vesper
# PNGs land in out/vesper/png/ if soffice and pdftoppm exist
```

## 10. The HTML twin

The HTML renderer prints the same cards and the same sentences. Images are base64, so the file opens with no server and no font CDN. The grounding test strips `<style>`, `<script>`, and `src` attributes before it looks for numbers, because CSS pixel values are not claims. Arrow keys flip slides. `@page` is 13.333in by 7.5in so the browser's print dialog is the PDF path.

## 11. Slides payload

`build_slides_document` writes the nine sections and a `requests` array shaped like the Slides API. That file is always written. `GoogleSlidesExporter` POSTs a create-presentation call only when `GOOGLE_SLIDES_ACCESS_TOKEN` is set, and only creates the shell. Placeholder ids come back from Google, so filling text is a second step documented in the runbook. Shipping a mock that pretends to have uploaded the deck would be a lie. The mock is labelled.

## 12. Three ways in

The service function `generate_deck` is what all three call.

- `python3 -m quarterdeck demo` loops the book, times each deck, and prints the ROI table. `make demo` is that command.
- FastAPI exposes `/health`, `/v1/accounts`, a preview, `POST /v1/qbr/generate`, and a download route. Tests use `TestClient` and a mock transport for the live connectors, so CI does not need a network.
- Streamlit is a thin CSM screen: pick the account, move the hourly rate, read the trace, build, download. It calls the engine in-process. It does not need the API to be up, which keeps the offline demo one command.

```bash
make api      # 127.0.0.1:8841
make portal   # 127.0.0.1:8842
```

## 13. CI, Docker, and the audit

`.github/workflows/ci.yml` installs the package and runs ruff and pytest on Python 3.12. The Dockerfile does the same install and starts uvicorn. Compose adds the portal on 8842.

```bash
make ci
docker compose build
```

`make ci` is the check to trust. The badge in the README is a static label, not a live status from a hosting site, because this tree does not assume a particular GitHub URL.

## 14. What I would not add next

A chatbot on top of the deck. A database for six JSON files. An auth wall for a local CSM tool. Another value driver that is not backed by a count. Each of those makes the demo look bigger and the numbers less defensible.

If you extend it, add the source field first, then the formula, then the sentence, then the test that fails when the sentence contains `99.4%`.
