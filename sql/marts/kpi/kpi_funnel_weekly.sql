-- Grain: ISO week. Step and end-to-end conversion (closed funnel).
-- add_shipping_info is omitted: it fires in the same sessions as begin_checkout.
CREATE OR REPLACE VIEW journey_analytics.kpi_funnel_weekly AS
WITH weekly AS (
  SELECT
    DATE_TRUNC(session_date, ISOWEEK) AS week,
    LOGICAL_AND(session_date BETWEEN w.d0 AND w.d1) AS is_clean,
    COUNT(*) AS sessions,
    COUNTIF(reached_session_start) AS started,
    COUNTIF(reached_view_item) AS viewed_item,
    COUNTIF(reached_add_to_cart) AS added_to_cart,
    COUNTIF(reached_begin_checkout) AS began_checkout,
    COUNTIF(reached_add_payment_info) AS added_payment,
    COUNTIF(reached_purchase) AS purchased,
    COUNTIF(did_purchase) AS purchase_sessions_open
  FROM journey_analytics.fct_funnel
  CROSS JOIN journey_analytics.clean_window AS w
  GROUP BY week
)
SELECT
  *,
  SAFE_DIVIDE(viewed_item, started) AS view_item_rate,
  SAFE_DIVIDE(added_to_cart, viewed_item) AS add_to_cart_rate,
  SAFE_DIVIDE(began_checkout, added_to_cart) AS begin_checkout_rate,
  SAFE_DIVIDE(added_payment, began_checkout) AS add_payment_rate,
  SAFE_DIVIDE(purchased, added_payment) AS purchase_rate,
  SAFE_DIVIDE(purchased, started) AS end_to_end_closed,
  SAFE_DIVIDE(purchase_sessions_open, sessions) AS session_conversion_open
FROM weekly;
