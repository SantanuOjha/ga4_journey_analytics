-- Grain: one row per session. Attributes are the first non-null value in the session.
CREATE OR REPLACE TABLE int_sessions AS
WITH session_orders AS (
  SELECT
    session_key,
    COUNT(*) AS order_count,
    SUM(revenue_usd) AS order_revenue_usd,
    MIN(event_ts_us) AS purchase_ts_us
  FROM int_orders
  GROUP BY session_key
),
sessions AS (
  SELECT
    session_key,
    MIN(user_pseudo_id) AS user_pseudo_id,
    MIN(event_date) AS session_date,
    MIN(event_ts_us) AS session_start_ts_us,
    MAX(event_ts_us) AS session_end_ts_us,
    COUNT(*) AS event_count,
    MIN(ga_session_number) AS ga_session_number,
    COALESCE(MAX(session_engaged) = '1', FALSE) AS is_engaged,
    SUM(COALESCE(engagement_time_msec, 0)) / 1000 AS engagement_sec,
    ARRAY_AGG(device_category IGNORE NULLS ORDER BY event_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS device_category,
    ARRAY_AGG(country IGNORE NULLS ORDER BY event_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS country,
    ARRAY_AGG(first_touch_source IGNORE NULLS ORDER BY event_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS first_touch_source,
    ARRAY_AGG(first_touch_medium IGNORE NULLS ORDER BY event_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS first_touch_medium,
    ARRAY_AGG(event_source IGNORE NULLS ORDER BY event_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS session_source,
    ARRAY_AGG(event_medium IGNORE NULLS ORDER BY event_ts_us LIMIT 1)[SAFE_OFFSET(0)] AS session_medium,
    COUNTIF(event_name = 'session_start') AS session_start_events,
    COUNTIF(event_name = 'page_view') AS page_views,
    COUNTIF(event_name = 'view_search_results') AS searches,
    COUNTIF(event_name = 'view_promotion') AS promo_views,
    COUNTIF(event_name = 'select_promotion') AS promo_clicks,
    MIN(IF(event_name = 'view_item', event_ts_us, NULL)) AS view_item_ts_us,
    MIN(IF(event_name = 'add_to_cart', event_ts_us, NULL)) AS add_to_cart_ts_us,
    MIN(IF(event_name = 'begin_checkout', event_ts_us, NULL)) AS begin_checkout_ts_us,
    MIN(IF(event_name = 'add_shipping_info', event_ts_us, NULL)) AS add_shipping_info_ts_us,
    MIN(IF(event_name = 'add_payment_info', event_ts_us, NULL)) AS add_payment_info_ts_us
  FROM stg_events
  WHERE session_key IS NOT NULL
  GROUP BY session_key
)
SELECT
  s.*,
  o.purchase_ts_us,
  COALESCE(o.order_count, 0) AS orders,
  COALESCE(o.order_revenue_usd, 0) AS revenue_usd
FROM sessions AS s
LEFT JOIN session_orders AS o ON s.session_key = o.session_key;
