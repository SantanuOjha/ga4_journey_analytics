-- Grain: ISO week. is_clean = whole week inside the clean window; revenue collapses after it.
CREATE OR REPLACE VIEW journey_analytics.kpi_revenue_per_user AS
SELECT
  DATE_TRUNC(session_date, ISOWEEK) AS week,
  LOGICAL_AND(session_date BETWEEN w.d0 AND w.d1) AS is_clean,
  COUNT(DISTINCT user_pseudo_id) AS active_users,
  COUNT(DISTINCT IF(orders > 0, user_pseudo_id, NULL)) AS buyers,
  SUM(orders) AS orders,
  SUM(revenue_usd) AS revenue_usd,
  SAFE_DIVIDE(SUM(revenue_usd), COUNT(DISTINCT user_pseudo_id)) AS revenue_per_user,
  SAFE_DIVIDE(SUM(revenue_usd), COUNT(DISTINCT IF(orders > 0, user_pseudo_id, NULL))) AS revenue_per_buyer,
  SAFE_DIVIDE(SUM(revenue_usd), SUM(orders)) AS average_order_value
FROM journey_analytics.fct_funnel
CROSS JOIN journey_analytics.clean_window AS w
GROUP BY week;
