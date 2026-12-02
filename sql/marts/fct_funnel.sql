-- Grain: one row per session.
-- did_*     = OPEN funnel: the event happened in the session.
-- reached_* = CLOSED funnel: this step and every earlier step happened.
-- Closed checks presence, not order: GA4 batches events, so steps can share a
-- timestamp. Raw step timestamps are kept for time-between-step analysis.
CREATE OR REPLACE TABLE fct_funnel AS
WITH flags AS (
  SELECT
    session_key,
    user_pseudo_id,
    session_date,
    device_category,
    country,
    first_touch_source,
    first_touch_medium,
    session_source,
    session_medium,
    CASE
      WHEN ga_session_number = 1 THEN 'new'
      WHEN ga_session_number > 1 THEN 'returning'
      ELSE 'unknown'
    END AS visitor_type,
    session_start_events > 0 AS did_session_start,
    view_item_ts_us IS NOT NULL AS did_view_item,
    add_to_cart_ts_us IS NOT NULL AS did_add_to_cart,
    begin_checkout_ts_us IS NOT NULL AS did_begin_checkout,
    add_shipping_info_ts_us IS NOT NULL AS did_add_shipping_info,
    add_payment_info_ts_us IS NOT NULL AS did_add_payment_info,
    purchase_ts_us IS NOT NULL AS did_purchase,
    session_start_ts_us,
    view_item_ts_us,
    add_to_cart_ts_us,
    begin_checkout_ts_us,
    add_shipping_info_ts_us,
    add_payment_info_ts_us,
    purchase_ts_us,
    orders,
    revenue_usd
  FROM int_sessions
)
SELECT
  *,
  did_session_start AS reached_session_start,
  did_session_start AND did_view_item AS reached_view_item,
  did_session_start AND did_view_item AND did_add_to_cart AS reached_add_to_cart,
  did_session_start AND did_view_item AND did_add_to_cart AND did_begin_checkout AS reached_begin_checkout,
  did_session_start AND did_view_item AND did_add_to_cart AND did_begin_checkout
    AND did_add_shipping_info AS reached_add_shipping_info,
  did_session_start AND did_view_item AND did_add_to_cart AND did_begin_checkout
    AND did_add_shipping_info AND did_add_payment_info AS reached_add_payment_info,
  did_session_start AND did_view_item AND did_add_to_cart AND did_begin_checkout
    AND did_add_shipping_info AND did_add_payment_info AND did_purchase AS reached_purchase
FROM flags;
