-- Grain: ISO week x feature. Adoption of on-site search and promotions.
-- Adopter vs non-adopter conversion is descriptive, not causal.
CREATE OR REPLACE VIEW journey_analytics.kpi_feature_adoption AS
WITH long AS (
  SELECT
    DATE_TRUNC(s.session_date, ISOWEEK) AS week,
    s.user_pseudo_id,
    s.orders > 0 AS purchased,
    f.feature,
    f.used
  FROM journey_analytics.int_sessions AS s
  CROSS JOIN UNNEST([
    STRUCT('search' AS feature, s.searches > 0 AS used),
    STRUCT('promotion_view', s.promo_views > 0),
    STRUCT('promotion_click', s.promo_clicks > 0)
  ]) AS f
)
SELECT
  week,
  feature,
  COUNT(*) AS sessions,
  COUNTIF(used) AS adopting_sessions,
  SAFE_DIVIDE(COUNTIF(used), COUNT(*)) AS session_adoption,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNT(DISTINCT IF(used, user_pseudo_id, NULL)) AS adopting_users,
  SAFE_DIVIDE(COUNT(DISTINCT IF(used, user_pseudo_id, NULL)), COUNT(DISTINCT user_pseudo_id)) AS user_adoption,
  SAFE_DIVIDE(COUNTIF(used AND purchased), COUNTIF(used)) AS adopter_conversion,
  SAFE_DIVIDE(COUNTIF(NOT used AND purchased), COUNTIF(NOT used)) AS non_adopter_conversion
FROM long
GROUP BY week, feature;
