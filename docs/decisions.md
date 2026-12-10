# Design decisions

Short record of choices that are easy to misread as accidents. The README is the tour. This page is why.

## The ledger comes before the sentence

A QBR that "uses AI to write the slides" will invent a percentile. Customer success cannot take that into a renewal. Every number is a `MetricRecord` with a source and, when it is computed, a formula and the ids of its inputs. The narrative is a formatting pass over that ledger. `narrative/guard.py` rejects a token the canonical format did not produce.

## Fixtures are written, not sampled

`data/fixtures/` is hand-authored JSON. There is no random generator. A generator would make the tests flaky and would hide the story of each account. The six accounts are specific shapes a CSM recognizes: expansion after a seat add, a calm renewal, a large logo going quiet, a module that never landed.

The loader in `connectors/fixtures.py` refuses a file that is not marked `synthetic: true`.

## Two value drivers, both from counts

Hours saved are workflows times an assumed minutes-saved, plus deflected tickets times another assumption. No third driver. A driver without a source count would be a made-up dollar figure. The assumptions are ledger records so the deck can show them as inputs, not as measurements.

## ROI is one ratio, said once

Quarterly value divided by ARR/4 equals annualized value divided by ARR if the quarter repeated. The engine stores one multiple so the slide cannot present those as two different wins.

Relative quarter-over-quarter change is omitted when the prior value is zero. Dividing by zero would print an infinity.

## Health is a scorecard, not a model

`roi/rules.py` adds and subtracts points. Expanding starts at 5 so one strong metric cannot carry the account. Steady starts at 2. The label is for the cover of the meeting, not a churn probability. There is no trained model, which is why this repo does not claim data-science work.

## Percentiles use the five published knots

The peer file stores p10, p25, p50, p75, and p90. The rank is linear between those knots and capped inside 1 and 99. That is the whole method. The curves are synthetic and say so, including the cohort size, which is itself a metric so the sentence "cohort of 48" is grounded.

Benchmarks stay on this file even if usage or CRM is switched to a live API. A percentile computed from a handful of live accounts would pretend to be a market.

## Recommendations are capped at four

The diagnosis slide lists every fired risk and opportunity. The ask slide keeps four, in a fixed priority (renewal, adoption, support, value, then expansion). The cap is slide space. It does not delete the underlying rules.

## Charts are matplotlib at a fixed size

The PNG is drawn at the inch size of the hole it sits in, at 200 DPI. Plotly's static export needs a browser. `bbox_inches="tight"` changes the aspect ratio and then the slide stretches the picture, which clips labels.

## The language model is optional and lossy on purpose

Default narrative mode is the template. OpenAI, Anthropic, or Ollama may rephrase. The rewrite may drop a sentence. It may not add a numeric token, even one that exists elsewhere in the ledger. If it does, or if the call fails, the template ships. The deck KPIs are rendered from the ledger in code, not from the model.

## Live HTTP does not retry

`connectors/live.py` issues one GET. A timeout fails the deck. Silent retries would leave a CSM waiting and would hide a broken upstream. The demo does not call these clients.

## Google Slides writes a payload, and creates a shell only when asked

Every generate writes `slides.json`. A bearer token also POSTs a create-presentation call and returns an id. Filling placeholders needs the object ids from that response. The mock does not pretend the upload finished.

## OpenTelemetry is pinned below 1.46

FastAPI 0.165 calls `get_logger` with positional arguments. opentelemetry-api 1.46 made those arguments keyword-only, and every API test then raised `TypeError`. The dependency is `opentelemetry-api>=1.44,<1.46`. When this FastAPI build accepts a `telemetry` argument, the app turns tracing, metrics, logs, and operation spans off. Quarterdeck does not export telemetry of its own.
