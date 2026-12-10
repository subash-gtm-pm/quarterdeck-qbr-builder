# Data dictionary

The files in `data/fixtures/` are hand-written. There is no generator script. Each file sets `synthetic: true`. Emails use the `.example` domain. Dates are ISO. Rates that are shares of a whole are stored as fractions from 0 to 1, and displayed as percents. See the README section "Data" for what is realistic and what is simplified. Design notes are in `docs/decisions.md`.

The review calendar lives in `data/fixtures/manifest.json`.

| Quarter | Start | End | Prepared | Prior |
| --- | --- | --- | --- | --- |
| 2026Q1 | 2026-01-01 | 2026-03-31 | 2026-04-06 | none |
| 2026Q2 | 2026-04-01 | 2026-06-30 | 2026-07-06 | 2026Q1 |
| 2026Q3 | 2026-07-01 | 2026-09-30 | 2026-10-06 | 2026Q2 |

`weeks_in_quarter` is 13 for each. Bramble's modules are Floorboard (daily operating workflows) and Gauge (quality checks).

## Account (`accounts.json`)

| Field | Type | Meaning |
| --- | --- | --- |
| `account_id` | string | Stable key |
| `name` | string | Display name |
| `monogram` | string | Two-letter badge on the cover |
| `segment` | `smb`, `mid_market`, `enterprise` | Picks the peer curve |
| `industry` | string | Display only |
| `region` | string | Display only |
| `csm_name` | string | Bramble CSM on the account |
| `csm_email` | string | `.example` address |
| `buyer_role` | string | Economic buyer role, used in recommendations |
| `contract_start` | date | Contract start |
| `renewal_date` | date | Next renewal |
| `accent` | hex or null | Overrides the theme copper |

## Usage (`usage.json`)

Pre-aggregated by a usage API. Quarterdeck does not re-count events. An active user had at least one Floorboard or Gauge key action in the quarter. Module active counts can overlap, so they do not sum to `active_users`.

| Field | Unit | Meaning |
| --- | --- | --- |
| `licensed_seats` | count | Seats on the contract that quarter |
| `active_users` | count | Users with at least one key action |
| `weekly_active_user_weeks` | count | Sum of weekly active users across the 13 weeks |
| `provisioned_teams` | count | Teams given access |
| `active_teams` | count | Teams with at least one active user |
| `workflows_completed` | count | Floorboard workflows completed |
| `deflected_tickets` | count | In-product resolutions that never became a ticket |
| `floorboard_active_users` | count | Users active in Floorboard |
| `gauge_active_users` | count | Users active in Gauge |

## Support (`support.json`)

| Field | Unit | Meaning |
| --- | --- | --- |
| `tickets_opened` | count | Tickets opened in the quarter |
| `tickets_closed` | count | Tickets closed in the quarter. Carry-over means this can differ from opened |
| `sla_met_count` | count | Eligible tickets that met the SLA |
| `sla_eligible` | count | Tickets with an SLA target |
| `p1_incidents` | count | Urgent incidents. The word P1 is the class name |
| `csat_sum` | score | Sum of CSAT responses on a 1 to 5 scale |
| `csat_responses` | count | How many responses were summed |
| `median_first_response_hours` | hours | Median first response |
| `median_resolution_hours` | hours | Median full resolution |

## Billing (`billing.json`)

| Field | Unit | Meaning |
| --- | --- | --- |
| `arr_usd` | USD | Annual contract value in force that quarter |
| `expansion_pipeline_usd` | USD | Open expansion opportunity on the account |
| `discount_pct` | ratio | Contract discount |
| `billing_status` | `current` or `past_due` | Invoice standing |

## Benchmarks (`benchmarks.json`)

Synthetic peer curves. Not an outside research panel. Each segment has `cohort_n` and knots at p10, p25, p50, p75, and p90 for adoption, seat utilization, team breadth, ROI multiple, and SLA attainment.

| Segment | Label | Cohort size |
| --- | --- | --- |
| `smb` | SMB | 60 |
| `mid_market` | mid-market | 48 |
| `enterprise` | enterprise | 36 |

## Computed metrics

| Name | Unit | Formula |
| --- | --- | --- |
| `adoption_rate` | ratio | `active_users / licensed_seats` |
| `seat_utilization` | ratio | `weekly_active_user_weeks / (licensed_seats * weeks_in_quarter)` |
| `team_breadth` | ratio | `active_teams / provisioned_teams` |
| `workflow_hours` | hours | `workflows_completed * minutes_saved_per_workflow / minutes_per_hour` |
| `deflection_hours` | hours | `deflected_tickets * minutes_saved_per_deflected_ticket / minutes_per_hour` |
| `hours_saved` | hours | `workflow_hours + deflection_hours` |
| `value_delivered_usd` | USD | `hours_saved * hourly_rate_usd` |
| `quarterly_cost_usd` | USD | `arr_usd / quarters_per_year` |
| `roi_multiple` | multiple | `value_delivered_usd / quarterly_cost_usd` |
| `net_value_usd` | USD | `value_delivered_usd - quarterly_cost_usd` |
| `payback_months` | months | `arr_usd / (value_delivered_usd / months_per_quarter)` |
| `sla_attainment` | ratio | `sla_met_count / sla_eligible` |
| `csat` | score | `csat_sum / csat_responses` |
| `proposed_seat_expansion` | count | `round(licensed_seats * seat_expansion_rate)` |
| `days_to_renewal` | days | `renewal_date - prepared_on` |
| `{metric}__qoq_abs` | same unit | current minus prior |
| `{metric}__qoq_pct` | ratio | absolute delta divided by the prior value, omitted when the prior is 0 |
| `{metric}__qoq_pp` | percentage points | absolute delta of a ratio, times 100 |
| `{metric}__percentile` | percentile | interpolation on the segment curve |
| `{metric}__p10` through `__p90` | curve unit | the knot itself |
| `cohort_n` | count | synthetic cohort size |
| `health_score` | count | sum of the health rules |

## Assumptions and policy

| Name | Default | Source |
| --- | --- | --- |
| `hourly_rate_usd` | 92 | assumption |
| `minutes_saved_per_workflow` | 18 | assumption |
| `minutes_saved_per_deflected_ticket` | 22 | assumption |
| `weeks_in_quarter` | 13 | calendar |
| `minutes_per_hour` | 60 | policy |
| `quarters_per_year` | 4 | policy |
| `months_per_quarter` | 3 | policy |
| `percent_scale` | 100 | policy |
| `seat_expansion_rate` | 0.15 | policy |

Seat expansion uses Python's round-half-even. 150 seats times 0.15 is 22.5, which rounds to 22. The recommendation only cites the count when the seat rule fires.
