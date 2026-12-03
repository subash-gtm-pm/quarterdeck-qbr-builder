# ROI methodology

The point of the method is that a CSM can recompute any figure on the deck with a calculator and the ledger. There is no residual "impact factor."

## Value

Two drivers, both from usage counts times an assumption the CSM can edit.

```
workflow_hours   = workflows_completed * minutes_saved_per_workflow / 60
deflection_hours = deflected_tickets * minutes_saved_per_deflected_ticket / 60
hours_saved      = workflow_hours + deflection_hours
value_delivered  = hours_saved * hourly_rate_usd
```

Defaults are $92 per hour, 18 minutes per workflow, and 22 minutes per deflected ticket. They are stamped on the value slide and stored as assumption records. Changing the hourly rate scales dollars and the ROI multiple. It does not change hours. `tests/test_roi.py` locks that.

Hours are not a measurement of a stopwatch. They are count times a stated minutes-saved assumption. The deck says so.

## Cost, multiple, payback

```
quarterly_cost = ARR / 4
roi_multiple   = value_delivered / quarterly_cost
net_value      = value_delivered - quarterly_cost
payback_months = ARR / (value_delivered / 3)
```

`roi_multiple` is quarterly value divided by quarterly contract cost. That ratio equals annualized value divided by ARR only if the quarter repeated for a year. The engine does not present those as two different results.

Payback assumes the quarter's monthly value continues. It is a run-rate, not a promise.

### Worked example, Vesper Freight, Q3 2026, default assumptions

```
workflows 4,280 * 18 / 60 = 1,284.0 hours
deflected   310 * 22 / 60 =   113.666... hours
hours saved                = 1,397.666...  displayed 1,397.7
value                      = 1,397.666... * 92 = 128,585.333... displayed $128,585
quarterly cost             = 186,000 / 4 = $46,500
ROI                        = 128,585.333... / 46,500 = 2.765... displayed 2.77x
payback                    = 186,000 / (128,585.333... / 3) = 4.34... displayed 4.3 months
```

The test compares the raw floats, not the display rounding.

## Adoption, utilization, breadth

```
adoption_rate    = active_users / licensed_seats
seat_utilization = weekly_active_user_weeks / (licensed_seats * 13)
team_breadth     = active_teams / provisioned_teams
```

Adoption is "did this person do the thing at least once this quarter." Utilization is "what share of seat-weeks had a weekly active user." A team that logs in once inflates adoption and barely moves utilization. That split is intentional.

Vesper Q3: 112 / 120 = 93.3% adoption, 1,404 / 1,560 = 90.0% utilization, 13 / 14 = 92.9% breadth.

## Quarter over quarter

For each headline metric that exists in both quarters:

```
qoq_abs = current - prior
qoq_pct = qoq_abs / prior          # omitted when prior is 0
qoq_pp  = qoq_abs * 100            # ratios only
```

Q1 has no prior in the fixture, so those records are absent and the narrative does not cite them.

## Percentiles

Knots at 10, 25, 50, 75, and 90. Between knots, linear interpolation. Below p10, `max(1, 10 * value / p10)`. Above p90, extend one more knot-width toward 99 and cap at 99. An exact knot returns that percentile. Tests cover the midpoint (0.74 on the mid-market adoption curve is 62.5), the low tail, and the cap.

The curves are synthetic and labelled with a cohort size. They are not a third-party benchmark.

## Health

The label is the score, not a hand-set tag.

| Condition | Points |
| --- | --- |
| Adoption ≥ 0.80 | +2 |
| Adoption ≥ 0.60 | +1 |
| Adoption < 0.45 | −1 |
| ROI ≥ 2.0 | +2 |
| ROI ≥ 1.0 | +1 |
| ROI < 0.6 | −2 |
| SLA ≥ 0.97 | +1 |
| SLA < 0.93 | −1 |
| Adoption QoQ relative ≤ −0.10 | −2 |
| Adoption QoQ relative ≤ −0.04 | −1 |
| Adoption QoQ relative ≥ 0.08 | +1 |
| P1 count ≥ 3 | −2 |
| P1 count ≥ 1 | −1 |
| Utilization ≥ 0.75 | +1 |
| Utilization < 0.40 | −1 |
| Renewal within 90 days and ROI < 1 | −1 |

Score ≥ 5 is `expanding`. Score ≥ 2 is `steady`. Otherwise `at_risk`.

On the authoring book, Q3 labels are: Vesper Freight expanding, Pellucid Payments expanding, Marlow Health steady, Hartwell Manufacturing steady, Cinder Retail at-risk, Lowcountry Grocers at-risk.

## Rules that become sentences

A rule fires or it does not. The sentence cites measured values, not the threshold. Thresholds live here so the slide does not grow a stray "45%".

Risks include low adoption, a relative adoption drop of 8% or more, utilization under 0.40, SLA under 0.95, two or more P1 incidents, ROI under 1, and a renewal inside 120 days when ROI is under 1.2 or adoption is under 0.60.

Opportunities include seats when utilization and adoption are both at least 0.85 (the proposal is 15% more seats), Gauge when Gauge active users are under 20% of seats and Floorboard is at least 55%, an executive value review when ROI is at least 2, and an open pipeline of at least $20,000.

Recommendations are the fired items, in that priority order, capped at four so the slide holds them. If nothing fired, the recommendation is to hold the cadence, and it cites ROI and adoption.

## Display

`format_metric` is the only way a number becomes text. Ratios render as percents with one decimal. Dollars render as whole dollars. Multiples render with two decimals and an `x`. Hours and months render with one decimal. The guard parses that same string, so display rounding cannot drift from what the check allows.

## What this method will not do

- It will not add a third value driver without a new source count.
- It will not treat the peer curve as an industry statistic.
- It will not let a language model introduce a figure and then "sound right."
