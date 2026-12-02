-- Grain: one row per user_pseudo_id (a browser/device cookie, not a person).
CREATE OR REPLACE TABLE dim_users AS
SELECT
  user_pseudo_id,
  MIN(session_date) AS first_seen_date,
  MAX(session_date) AS last_seen_date,
  -- FALSE = already a returning visitor when the data window opened
  MIN(ga_session_number) = 1 AS is_first_visit_observed,
  COUNT(*) AS sessions,
  COUNT(DISTINCT session_date) AS active_days,
  COUNTIF(is_engaged) AS engaged_sessions,
  SUM(engagement_sec) AS engagement_sec,
  SUM(orders) AS orders,
  SUM(revenue_usd) AS revenue_usd,
  ARRAY_AGG(device_category IGNORE NULLS ORDER BY session_start_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS first_device_category,
  ARRAY_AGG(country IGNORE NULLS ORDER BY session_start_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS first_country
FROM int_sessions
GROUP BY user_pseudo_id;
