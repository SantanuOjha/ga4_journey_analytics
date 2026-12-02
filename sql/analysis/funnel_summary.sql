-- Funnel by step, for the full period and the clean-tracking window.
-- Open = event occurred; closed = all earlier steps occurred too.
-- Open step rates can exceed 1 because sessions may skip a step.
-- Clean window: analysis/tracking_health.sql shows add_to_cart barely firing before
-- 2020-11-26 and purchase revenue / transaction ids collapsing from 2021-01-26.
WITH windows AS (
  SELECT 'full' AS period, DATE '2020-11-01' AS d0, DATE '2021-01-31' AS d1
  UNION ALL SELECT 'clean', d0, d1 FROM journey_analytics.clean_window
),
steps AS (
  SELECT w.period, s.step_no, s.step, COUNTIF(s.did) AS open_sessions, COUNTIF(s.reached) AS closed_sessions
  FROM fct_funnel AS f
  JOIN windows AS w ON f.session_date BETWEEN w.d0 AND w.d1
  CROSS JOIN UNNEST([
    STRUCT(1 AS step_no, 'session_start' AS step, did_session_start AS did, reached_session_start AS reached),
    STRUCT(2, 'view_item', did_view_item, reached_view_item),
    STRUCT(3, 'add_to_cart', did_add_to_cart, reached_add_to_cart),
    STRUCT(4, 'begin_checkout', did_begin_checkout, reached_begin_checkout),
    STRUCT(5, 'add_shipping_info', did_add_shipping_info, reached_add_shipping_info),
    STRUCT(6, 'add_payment_info', did_add_payment_info, reached_add_payment_info),
    STRUCT(7, 'purchase', did_purchase, reached_purchase)
  ]) AS s
  GROUP BY w.period, s.step_no, s.step
)
SELECT
  period,
  step_no,
  step,
  open_sessions,
  closed_sessions,
  SAFE_DIVIDE(open_sessions, LAG(open_sessions) OVER w) AS open_step_rate,
  SAFE_DIVIDE(closed_sessions, LAG(closed_sessions) OVER w) AS closed_step_rate,
  SAFE_DIVIDE(closed_sessions, FIRST_VALUE(closed_sessions) OVER w) AS closed_rate_from_start
FROM steps
WINDOW w AS (PARTITION BY period ORDER BY step_no)
ORDER BY period, step_no;
