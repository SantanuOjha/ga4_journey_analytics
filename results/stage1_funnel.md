# Stage 1 run log

Run in a BigQuery sandbox project (dataset `journey_analytics`), 2026-12-02.
Sources: `sql/tests/data_quality.sql`, `sql/analysis/funnel_summary.sql`, `sql/analysis/tracking_health.sql`,
plus ad-hoc checks where noted.

## Row counts and tests

| Table | Rows |
|---|---:|
| raw events | 4,295,584 |
| stg_events | 4,295,584 |
| int_sessions / fct_funnel | 360,129 |
| dim_users | 270,154 |
| int_orders (from 5,692 raw purchase events) | 5,372 |

All 7 tests pass: unique session keys (2), unique users, no orphan events (2), revenue reconciles, staging = raw.
5,272 sessions have no `session_start` event; they are outside the closed funnel.

## Funnel, clean window (2020-12-01 to 2021-01-25)

| Step | Open sessions | Closed sessions | Closed step rate | Closed from start |
|---|---:|---:|---:|---:|
| session_start | 226,626 | 226,626 | | 100.00% |
| view_item | 45,831 | 45,080 | 19.89% | 19.89% |
| add_to_cart | 12,046 | 11,866 | 26.32% | 5.24% |
| begin_checkout | 6,024 | 4,521 | 38.10% | 1.99% |
| add_shipping_info | 6,025 | 4,521 | 100.00% | 1.99% |
| add_payment_info | 4,065 | 3,008 | 66.53% | 1.33% |
| purchase | 2,978 | 2,222 | 73.87% | 0.98% |

## Funnel, full period (2020-11-01 to 2021-01-31)

| Step | Open sessions | Closed sessions | Closed step rate | Closed from start |
|---|---:|---:|---:|---:|
| session_start | 354,857 | 354,857 | | 100.00% |
| view_item | 77,020 | 75,271 | 21.21% | 21.21% |
| add_to_cart | 15,188 | 14,897 | 19.79% | 4.20% |
| begin_checkout | 11,106 | 5,868 | 39.39% | 1.65% |
| add_shipping_info | 11,105 | 5,868 | 100.00% | 1.65% |
| add_payment_info | 6,815 | 3,810 | 64.93% | 1.07% |
| purchase | 4,848 | 2,816 | 73.91% | 0.79% |

## Data caveats

- `add_to_cart` barely fires before 2020-11-16 and is zero on 2020-11-21 to 24; steady from about 2020-11-26.
- Transaction IDs are missing on all purchases 2020-11-01 to 10, and on most from 2021-01-26, when recorded revenue also collapses.
- `begin_checkout` and `add_shipping_info` occur in almost the same sessions, so they carry one step of information.
- Clean window (ad hoc): 1,444 of 6,024 checkout sessions have no `add_to_cart`; 305 of those users added to cart in an earlier session.
- Clean window (ad hoc): session-level medium is present on 164,471 of 229,292 sessions.
- Clean window (ad hoc): 3,323 orders and $213,685 revenue by session date; 144 purchase sessions have zero revenue.
- Clean window (ad hoc): 343 orders are repeats within a session. 178 match the previous order's non-zero amount
  ($6,604 in total). IDs differ, so all are kept.
