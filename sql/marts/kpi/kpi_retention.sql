-- Grain: first-visit week. Retained = any session on days 1-7 / 1-28 after first visit.
-- NULL unless every user in the cohort has the full follow-up by 2021-01-31.
CREATE OR REPLACE VIEW journey_analytics.kpi_retention AS
WITH per_user AS (
  SELECT
    u.user_pseudo_id,
    u.first_seen_date,
    COUNTIF(DATE_DIFF(f.session_date, u.first_seen_date, DAY) BETWEEN 1 AND 7) > 0 AS d7,
    COUNTIF(DATE_DIFF(f.session_date, u.first_seen_date, DAY) BETWEEN 1 AND 28) > 0 AS d28
  FROM journey_analytics.dim_users AS u
  JOIN journey_analytics.fct_funnel AS f ON u.user_pseudo_id = f.user_pseudo_id
  WHERE u.is_first_visit_observed
  GROUP BY u.user_pseudo_id, u.first_seen_date
),
cohorts AS (
  SELECT
    DATE_TRUNC(first_seen_date, ISOWEEK) AS cohort_week,
    MAX(first_seen_date) AS last_first_seen,
    COUNT(*) AS new_users,
    COUNTIF(d7) AS d7_users,
    COUNTIF(d28) AS d28_users
  FROM per_user
  GROUP BY cohort_week
)
SELECT
  cohort_week,
  new_users,
  IF(DATE_ADD(last_first_seen, INTERVAL 7 DAY) <= '2021-01-31', d7_users, NULL) AS d7_users,
  IF(DATE_ADD(last_first_seen, INTERVAL 7 DAY) <= '2021-01-31', SAFE_DIVIDE(d7_users, new_users), NULL) AS d7_retention,
  IF(DATE_ADD(last_first_seen, INTERVAL 28 DAY) <= '2021-01-31', d28_users, NULL) AS d28_users,
  IF(DATE_ADD(last_first_seen, INTERVAL 28 DAY) <= '2021-01-31', SAFE_DIVIDE(d28_users, new_users), NULL) AS d28_retention
FROM cohorts;
