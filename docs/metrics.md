# KPI definitions

Users are `user_pseudo_id` (a browser cookie, not a person). The clean window is 2020-12-01 to 2021-01-25
(`clean_window` view): `add_to_cart` is under-tracked before it and revenue collapses after it.

| KPI | Formula | Grain | Owner question it answers | View |
|---|---|---|---|---|
| DAU | Distinct users with a session that day | Day | Growth: how many people use the store today? | `kpi_active_users` |
| WAU / MAU | Distinct users over the trailing 7 / 28 days (NULL until the lookback is full) | Day | Growth: is the active base growing? | `kpi_active_users` |
| Stickiness | DAU / MAU | Day | Growth: how often do active users come back? | `kpi_active_users` |
| Activation rate | New users with `add_to_cart` on days 0-6 / new users | First-visit week, clean window | Onboarding: do new visitors reach a first moment of intent? | `kpi_activation` |
| Step conversion | Sessions reaching step N / sessions reaching step N-1 (closed funnel) | Week | Checkout: where do we lose people? | `kpi_funnel_weekly` |
| End-to-end conversion (closed) | Sessions completing every step / sessions with `session_start` | Week | Checkout: does the full journey work? | `kpi_funnel_weekly` |
| Session conversion (open) | Sessions with an order / all sessions | Week | Commerce: how many visits produce an order? | `kpi_funnel_weekly` |
| Feature adoption | Sessions (or users) using the feature / all sessions (or users); features are search, promotion view and promotion click | Week x feature | Discovery: are search and promotions used? (Adopter conversion is not causal.) | `kpi_feature_adoption` |
| 7 / 28-day retention | New users with any session on days 1-7 / 1-28 / new users (NULL until fully observed) | First-visit week | Lifecycle: do new visitors return? | `kpi_retention` |
| Revenue per user | Revenue / active users | Week | Commerce: what is a visitor worth? | `kpi_revenue_per_user` |
| Revenue per buyer, AOV | Revenue / buyers, revenue / orders | Week | Commerce: is basket size or buyer count moving revenue? | `kpi_revenue_per_user` |

Step conversion treats `begin_checkout` and `add_shipping_info` as one step, because they occur in almost the same sessions.
Orders are deduplicated by user and transaction ID (`int_orders`).
