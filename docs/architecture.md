# Architecture

Quarterdeck is a single Python package with three front doors (CLI, FastAPI, Streamlit) and one engine. The README section "How it works" is the short version of this page. Why the pipeline is shaped this way is in `docs/decisions.md`.

## Flow

1. A connector returns typed records: `Account`, `UsageQuarter`, `SupportQuarter`, `BillingQuarter`.
2. `build_qbr` writes a `MetricLedger`. Raw fields go in first. Computed fields carry `formula` and `inputs`.
3. Rules read the ledger and emit wins, risks, opportunities, and up to four recommendations. The statements are built with `format_metric`, so the only digits in them are canonical displays.
4. The template narrative adds the executive bullets and the notes under each chart.
5. The grounding guard parses the prose. If a template number is ungrounded, generation raises. That is a bug, not a warning.
6. Optional polish rewrites the prose. `novel_numbers` requires every numeric token in the rewrite to already appear in the template. A failure keeps the template.
7. matplotlib draws four charts at the exact inch size of the slide slot, at 200 DPI.
8. python-pptx and the HTML renderer place the same cards, the same sentences, and those images.
9. A layout audit rejects shapes that leave the 13.333 by 7.5 inch slide or that overlap a sibling. A shape fully inside another (a panel that holds a monogram) is containment, not a collision.
10. `slides.json` records a Slides API-shaped payload. With a bearer token, the exporter also creates an empty presentation.

## Connectors

Default mode reads `data/fixtures`. Each file sets `synthetic: true`. The loader refuses a file that omits that flag, and it checks capacity: active users cannot exceed licensed seats, seat-weeks cannot exceed seats times 13, SLA met cannot exceed eligible tickets.

Live mode is a thin HTTP client:

| Connector | Request | Body |
| --- | --- | --- |
| Usage | `GET {USAGE_API_BASE_URL}/v1/accounts/{id}/usage?quarter=2026Q3` | Native `UsageQuarter` JSON |
| CRM native | `GET {CRM_API_BASE_URL}/v1/accounts/{id}` and `.../billing?quarter=` | Native account and billing JSON |
| CRM salesforce | Same paths, `CRM_PROVIDER=salesforce` | Simplified Salesforce field names, mapped in `mappers.py` |
| CRM hubspot | Account path, `CRM_PROVIDER=hubspot` | HubSpot `properties` object |
| Support native | `GET {SUPPORT_API_BASE_URL}/v1/accounts/{id}/support?quarter=` | Native `SupportQuarter` JSON |
| Support zendesk | Same path, provider `zendesk` | Pre-aggregated Zendesk metric names |

Zendesk's ticket API is event-level. The mapper accepts the rollup a sync job would write (`tickets_solved`, `sla_met`, `priority_urgent`, `reply_time_median_hours`). Quarterdeck does not page through tickets.

Salesforce and HubSpot field maps are pure functions with tests. They are the adapter. The demo does not call those APIs.

Benchmarks stay on the fixture curves even when the other connectors are live. A cohort built from a handful of live accounts would be a different product decision, and it is not implied here.

## Ledger

A record id is `{account_id}:{period}:{name}`. Periods are the quarter (`2026Q3`), `assumption`, `policy`, or `calendar`.

Assumption records are the three CSM inputs. Policy records are conversion constants (`minutes_per_hour`, `quarters_per_year`, `months_per_quarter`, `percent_scale`, `seat_expansion_rate`). They exist so a formula can name them instead of burying a bare `60` in the appendix.

## Deck

Widescreen 13.333 by 7.5 inches. Content inset is 0.48 inch. Charts are placed in a slot whose aspect ratio matches the figure, so the picture is not stretched.

| Slide | Content |
| --- | --- |
| 1 | Cover, monogram, contract facts, synthetic line |
| 2 | Four executive bullets and four KPIs |
| 3 | Adoption, utilization, breadth, workflows, grouped bars |
| 4 | Hours, value, quarterly cost, payback, value-versus-cost bars, assumptions |
| 5 | SLA, CSAT, P1 count, resolution, SLA line |
| 6 | Percentile bars against the synthetic curve |
| 7 | Risks and opportunities |
| 8 | Up to four recommendations |
| 9 | Headline metric trace: value, source, formula |

The HTML deck is one file. Images are base64. There is no CDN and no web font. Arrow keys flip slides. Print uses a 13.333 by 7.5 inch page.

Chart axis ticks (0, 25, 50, 75, 100, or dollar thousands) are scale marks drawn by matplotlib. They are not claims. The claims are the KPI cards and the sentences, which the guard checks. Percentile labels on the benchmark chart are the formatted percentile records, and the deck test checks those strings.

## Themes

`bramble` is ink, paper, and copper. `slate` swaps the copper for a blue-gray. An account `accent` replaces the copper for that deck only. Vesper Freight uses `1F4E5A`.

## Processes

The package does not start a database. Output is files under `out/`. The API keeps a process-local map of job id to directory and can also resolve `out/jobs/{id}` after a restart if the files are still there.
