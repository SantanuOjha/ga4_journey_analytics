-- Daily event counts per funnel step: shows when tracking was broken, not user behaviour.
SELECT
  event_date,
  COUNTIF(event_name = 'view_item') AS view_item,
  COUNTIF(event_name = 'add_to_cart') AS add_to_cart,
  COUNTIF(event_name = 'begin_checkout') AS begin_checkout,
  COUNTIF(event_name = 'add_shipping_info') AS add_shipping_info,
  COUNTIF(event_name = 'add_payment_info') AS add_payment_info,
  COUNTIF(event_name = 'purchase') AS purchase,
  COUNTIF(event_name = 'purchase' AND (transaction_id IS NULL OR transaction_id = '(not set)')) AS purchase_no_transaction_id,
  ROUND(SUM(IF(event_name = 'purchase', purchase_revenue_usd, 0))) AS revenue_usd
FROM stg_events
GROUP BY event_date
ORDER BY event_date;
