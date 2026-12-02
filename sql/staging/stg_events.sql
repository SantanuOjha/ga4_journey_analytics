-- Grain: one row per raw GA4 event. Flattens the event_params we use.
-- Not partitioned: BigQuery sandbox expires partitions 60 days after the partition
-- DATE, which would drop this 2020-21 data immediately. Clustering is safe.
CREATE OR REPLACE TABLE stg_events
CLUSTER BY event_name, session_key AS
WITH flattened AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS event_date,
    event_timestamp AS event_ts_us,
    event_name,
    user_pseudo_id,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS ga_session_id,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_number') AS ga_session_number,
    -- read both types: session_engaged may be logged as a string or an int
    (SELECT COALESCE(value.string_value, CAST(value.int_value AS STRING))
     FROM UNNEST(event_params) WHERE key = 'session_engaged') AS session_engaged,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') AS engagement_time_msec,
    (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location') AS page_location,
    (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'search_term') AS search_term,
    (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'source') AS event_source,
    (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'medium') AS event_medium,
    -- traffic_source is the USER's first touch, not the session's source
    traffic_source.source AS first_touch_source,
    traffic_source.medium AS first_touch_medium,
    device.category AS device_category,
    geo.country AS country,
    ecommerce.transaction_id AS transaction_id,
    ecommerce.purchase_revenue_in_usd AS purchase_revenue_usd
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
)
SELECT
  -- ga_session_id is a start time, so it is only unique within a user.
  -- NULL when either part is missing; tests/data_quality.sql counts those.
  CONCAT(user_pseudo_id, '-', CAST(ga_session_id AS STRING)) AS session_key,
  *
FROM flattened;
