-- kind='test' must be 0; kind='row_count' is logged only.
-- Rebuilt as a table because the sandbox does not allow INSERT.
CREATE OR REPLACE TABLE dq_results AS
WITH checks AS (
  SELECT 'row_count' AS kind, 'raw_events' AS check_name, COUNT(*) AS n
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
  UNION ALL SELECT 'row_count', 'stg_events', COUNT(*) FROM stg_events
  UNION ALL SELECT 'row_count', 'raw_purchase_events', COUNTIF(event_name = 'purchase') FROM stg_events
  UNION ALL SELECT 'row_count', 'int_orders', COUNT(*) FROM int_orders
  UNION ALL SELECT 'row_count', 'int_sessions', COUNT(*) FROM int_sessions
  UNION ALL SELECT 'row_count', 'dim_users', COUNT(*) FROM dim_users
  UNION ALL SELECT 'row_count', 'fct_funnel', COUNT(*) FROM fct_funnel
  UNION ALL SELECT 'row_count', 'sessions_without_session_start', COUNTIF(NOT did_session_start) FROM fct_funnel
  UNION ALL SELECT 'test', 'duplicate_session_keys_int_sessions', COUNT(*) - COUNT(DISTINCT session_key) FROM int_sessions
  UNION ALL SELECT 'test', 'duplicate_session_keys_fct_funnel', COUNT(*) - COUNT(DISTINCT session_key) FROM fct_funnel
  UNION ALL SELECT 'test', 'duplicate_users', COUNT(*) - COUNT(DISTINCT user_pseudo_id) FROM dim_users
  UNION ALL SELECT 'test', 'orphan_events_no_session_key', COUNTIF(session_key IS NULL) FROM stg_events
  UNION ALL
  SELECT 'test', 'orphan_events_session_not_in_funnel', COUNT(*)
  FROM stg_events AS e
  LEFT JOIN fct_funnel AS f ON e.session_key = f.session_key
  WHERE e.session_key IS NOT NULL AND f.session_key IS NULL
  UNION ALL
  SELECT 'test', 'revenue_mismatch_orders_vs_funnel_cents',
    CAST(ABS(ROUND(100 * (
      (SELECT COALESCE(SUM(revenue_usd), 0) FROM int_orders)
      - (SELECT COALESCE(SUM(revenue_usd), 0) FROM fct_funnel)
    ))) AS INT64)
)
SELECT
  CURRENT_TIMESTAMP() AS run_at, kind, check_name, n,
  CASE WHEN kind = 'row_count' THEN 'logged' WHEN n = 0 THEN 'pass' ELSE 'FAIL' END AS status
FROM checks
UNION ALL
SELECT
  CURRENT_TIMESTAMP(), 'test', 'stg_row_count_differs_from_raw', ABS(r.n - s.n),
  CASE WHEN r.n = s.n THEN 'pass' ELSE 'FAIL' END
FROM checks AS r
CROSS JOIN checks AS s
WHERE r.check_name = 'raw_events' AND s.check_name = 'stg_events';
