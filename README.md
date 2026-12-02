# journey-analytics

Product analytics on Google's public GA4 e-commerce sample (4,295,584 events, Nov 2020 to Jan 2021):
KPIs, funnel, friction sizing, an A/B testing toolkit, segmentation and impact scenarios.

[One-page memo](docs/readout.md) · [KPI definitions](docs/metrics.md) · [Stage 1 run log](results/stage1_funnel.md) · [Tableau build guide](docs/tableau.md)

**Dashboard:** not published yet. The extracts and build guide are ready; the link and screenshots go here.

## Architecture

```mermaid
flowchart LR
  GA4[(GA4 public sample)] --> STG[stg_events]
  STG --> ORD[int_orders]
  STG --> SES[int_sessions]
  ORD --> SES
  SES --> USR[dim_users]
  SES --> FCT[fct_funnel]
  USR --> KPI[KPI views]
  FCT --> KPI
  STG & SES & FCT --> DQ[dq_results]
  FCT --> PQ[sessions.parquet]
  STG --> SMP[events_sample.parquet]
  PQ --> PY[Python: friction, experiment, segments, impact]
  AB[abkit] --> PY
  SMP --> SPK[PySpark + Spark SQL]
  KPI & PY --> TAB[Tableau extracts]
```

## Data quality comes first

[`tracking_health`](sql/analysis/tracking_health.sql) found tracking breaks that look like user behaviour:

- `add_to_cart` barely fires before 16 Nov 2020 and is zero on 21-24 Nov.
- From 26 Jan 2021 most purchases lose their transaction ID, and recorded revenue collapses.
- `begin_checkout` and `add_shipping_info` fire in almost the same sessions, so they count as one step.

Funnel and revenue results therefore use a **clean window, 1 Dec 2020 to 25 Jan 2021** (56 days, includes the holidays).
All 7 data quality tests pass (unique keys, no orphan events, revenue and row-count reconciliation).

## Results

Rates have 95% bootstrap CIs, resampling users.

### KPIs (clean window unless noted; `results/kpi_summary.json`)

| KPI | Value | 95% CI |
|---|---:|---:|
| Average DAU / WAU / MAU | 3,660 / 23,897 / 88,748 | |
| Stickiness (DAU/MAU) | 4.2% | |
| Activation (add to cart within 7 days of first visit) | 4.8% | 4.7 to 5.0% |
| 7-day retention (all fully observed cohorts from Nov) | 7.8% | 7.7 to 7.9% |
| 28-day retention (all fully observed cohorts from Nov) | 10.3% | 10.2 to 10.4% |
| End-to-end conversion, closed funnel | 0.98% | 0.94 to 1.02% |
| Sessions with an order | 1.30% | 1.25 to 1.35% |
| Search adoption (sessions) | 4.3% | 4.2 to 4.4% |
| Promotion view / click (sessions) | 33.7% / 2.3% | 33.5 to 33.9% / 2.2 to 2.4% |
| Revenue per user | $1.19 | $1.12 to $1.27 |

### Funnel (`results/friction_segments.csv`)

| Step (closed funnel) | Sessions | Step rate | 95% CI |
|---|---:|---:|---:|
| session_start | 226,626 | | |
| view_item | 45,080 | 19.9% | 19.7 to 20.1% |
| add_to_cart | 11,866 | 26.3% | 25.9 to 26.8% |
| begin_checkout (with shipping) | 4,521 | 38.1% | 37.2 to 39.0% |
| add_payment_info | 3,008 | 66.5% | 65.2 to 68.0% |
| purchase | 2,222 | 73.9% | 72.4 to 75.5% |

- **Top opportunity: view_item to add_to_cart.** Closing half the gap to its best full week (33.3%, week of 7 Dec)
  = **+178 orders/month (CI 153 to 204) = $11,725/month (CI $9,988 to $13,514)**, if later steps hold their rates.
  The best week is a holiday peak, so treat this as optimistic; see the impact scenarios below.
- New visitors convert end to end at 0.51%, returning visitors at 2.40%.
- Desktop (0.97%), mobile (0.99%) and tablet (1.01%) are nearly identical. The sample is obfuscated, so do not read much into that.
- Channel is the user's first-touch medium. Session-level medium is missing on 28% of sessions, mostly shallow ones, which biases it.

### Experiment framework (`abkit`, `results/experiment.json`)

**The experiment is simulated**: 9,305 real checkout users, randomized by this repo, with a known lift injected into B.
Baseline conversion 40.1%; the smallest lift detectable with 80% power is 2.9 points.

| | True lift +3 points | True lift +3% relative (+1.2 points) |
|---|---:|---:|
| Single readout (seed fixed in advance) | +3.16 (CI 1.16 to 5.17), p = 0.002 | +1.65 (CI -0.35 to 3.65), p = 0.105 |
| Mean estimate, 2,000 re-randomizations | +2.96 | +1.20 |
| 95% CI coverage | 95.4% | 95.1% |
| Share of runs significant (planned power) | 83.7% (83.6%) | 21.6% (21.8%) |

- A +3% *relative* lift needs 26,206 users per arm. This site has too few checkout users to detect it.
- **CUPED reduces variance by 7.2%**, cutting the +3 point sample from 4,236 to 3,931 per arm. The gain is small because
  only 32% of checkout users had an earlier session.
- SRM check p = 0.49 (pass). Guardrails on revenue per user and AOV pass (CI rules out a drop over 5%).
- With no injected effect, 5.5% of runs are significant (nominal 5%).

### Segments (K-means, k = 3 by silhouette 0.47; `results/segments.csv`)

| Segment | Users | Share of revenue | Product action |
|---|---:|---:|---|
| Buyers | 4,002 (1.6%) | 99.9% | Win back with a post-purchase email showing related items |
| Engaged browsers | 45,379 (17.9%) | 0.1% | Show shipping cost and returns beside add-to-cart |
| One-visit passers-by | 204,228 (80.5%) | 0.0% | Send first visits to a category or item, not a generic page |

The split mostly separates buyers from everyone else, because spend is one of the features. Actions are hypotheses to test.

### Impact scenarios, per month (`results/impact_scenarios.csv`)

| Scenario | Fix add_to_cart | Roll out B (simulated lift) |
|---|---:|---:|
| Low (January volume) | +14 orders, $869 | +12 purchase sessions, $845 |
| Base | +89 orders, $5,863 | +83 purchase sessions, $5,949 |
| High | +178 orders, $11,725 | +169 purchase sessions, $12,136 |

Assumptions are in [`analysis/impact.py`](analysis/impact.py). The two columns overlap, so do not add them, and do not
annualize: the window includes the holidays. The rollout column only shows the method, because its lift was injected.

## Two stacks

[`databricks/journey_funnel.py`](databricks/journey_funnel.py) rebuilds the funnel with PySpark and Spark SQL on a 10% user
sample (420,061 events, 35,747 sessions). Run locally on PySpark 4.3.0, it matches BigQuery exactly on all seven steps
([expected output](databricks/expected_sample_funnel.csv)). It has **not** been run on Databricks itself yet.

## Reproduce

1. Create a free BigQuery sandbox project (no billing). Use Python 3.13.
2. `make install`, then `make all PROJECT=your-project-id`. The first run opens a Google sign-in page.
3. Without `make` (Windows), run the commands in the [Makefile](Makefile) in order.
4. Databricks: upload `data/events_sample.parquet` to a volume, import `databricks/journey_funnel.py` as a notebook, set `EVENTS_PATH`.

Sandbox tables expire after 60 days; rerun `run_sql.py` to rebuild them. Tables are not partitioned on purpose:
the sandbox would expire 2020 partitions immediately.

## Layout

| Path | Contents |
|---|---|
| `sql/` | staging, intermediate, marts (with KPI views), tests, analysis |
| `abkit/`, `tests/` | experimentation package and its tests |
| `analysis/` | friction, experiment, segmentation, impact, dashboard extracts |
| `results/`, `dashboard/` | outputs of the last run |
