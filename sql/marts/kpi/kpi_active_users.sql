-- Grain: day. Active = at least one session. WAU/MAU are trailing 7/28 days,
-- NULL until the full lookback exists.
CREATE OR REPLACE VIEW journey_analytics.kpi_active_users AS
WITH user_days AS (
  SELECT DISTINCT session_date, user_pseudo_id FROM journey_analytics.fct_funnel
),
daily AS (
  SELECT
    day,
    COUNT(DISTINCT IF(u.session_date = day, u.user_pseudo_id, NULL)) AS dau,
    COUNT(DISTINCT IF(u.session_date > DATE_SUB(day, INTERVAL 7 DAY), u.user_pseudo_id, NULL)) AS wau,
    COUNT(DISTINCT u.user_pseudo_id) AS mau
  FROM UNNEST(GENERATE_DATE_ARRAY('2020-11-01', '2021-01-31')) AS day
  JOIN user_days AS u ON u.session_date BETWEEN DATE_SUB(day, INTERVAL 27 DAY) AND day
  GROUP BY day
)
SELECT
  day,
  dau,
  IF(day >= '2020-11-07', wau, NULL) AS wau,
  IF(day >= '2020-11-28', mau, NULL) AS mau,
  IF(day >= '2020-11-28', SAFE_DIVIDE(dau, mau), NULL) AS stickiness
FROM daily;
