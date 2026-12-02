-- Grain: one row per order. A reloaded confirmation page can re-fire `purchase`;
-- keep the first event per user + transaction so it is not a second conversion.
-- Purchases without a usable transaction_id are kept, keyed by timestamp.
CREATE OR REPLACE TABLE int_orders AS
WITH purchases AS (
  SELECT
    session_key,
    user_pseudo_id,
    event_date,
    event_ts_us,
    COALESCE(purchase_revenue_usd, 0) AS revenue_usd,
    COALESCE(
      NULLIF(NULLIF(transaction_id, '(not set)'), ''),
      CONCAT('ts-', CAST(event_ts_us AS STRING))
    ) AS order_id
  FROM stg_events
  WHERE event_name = 'purchase' AND session_key IS NOT NULL
)
SELECT *
FROM purchases
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY user_pseudo_id, order_id ORDER BY event_ts_us, revenue_usd DESC
) = 1;
