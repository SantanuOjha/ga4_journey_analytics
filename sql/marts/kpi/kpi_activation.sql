-- Grain: first-visit week. Activated = add_to_cart within 7 days (day 0-6) of first visit.
-- Only new users whose 7 days sit inside the clean window (add_to_cart is unreliable outside it).
CREATE OR REPLACE VIEW journey_analytics.kpi_activation AS
WITH per_user AS (
  SELECT
    u.user_pseudo_id,
    u.first_seen_date,
    COUNTIF(f.did_add_to_cart AND f.session_date <= DATE_ADD(u.first_seen_date, INTERVAL 6 DAY)) > 0 AS activated
  FROM journey_analytics.dim_users AS u
  JOIN journey_analytics.fct_funnel AS f ON u.user_pseudo_id = f.user_pseudo_id
  CROSS JOIN journey_analytics.clean_window AS w
  WHERE u.is_first_visit_observed
    AND u.first_seen_date BETWEEN w.d0 AND DATE_SUB(w.d1, INTERVAL 6 DAY)
  GROUP BY u.user_pseudo_id, u.first_seen_date
)
SELECT
  DATE_TRUNC(first_seen_date, ISOWEEK) AS cohort_week,
  COUNT(*) AS new_users,
  COUNTIF(activated) AS activated_users,
  SAFE_DIVIDE(COUNTIF(activated), COUNT(*)) AS activation_rate
FROM per_user
GROUP BY cohort_week;
