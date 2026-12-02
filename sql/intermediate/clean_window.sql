-- Single source for the clean-tracking analysis window (evidence: analysis/tracking_health.sql).
CREATE OR REPLACE VIEW journey_analytics.clean_window AS
SELECT DATE '2020-12-01' AS d0, DATE '2021-01-25' AS d1;
