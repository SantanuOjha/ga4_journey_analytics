"""Download results from BigQuery.

results/kpi/*.csv        KPI views, funnel summary, tracking health (committed)
data/sessions.parquet    one row per session, for the Python analyses (git-ignored)
data/events_sample.parquet  all events of a 10% user sample, for Databricks (git-ignored)

Usage: python export.py PROJECT_ID
"""
import sys

import pyarrow.parquet as pq

from run_sql import ROOT, connect, read_sql

VIEWS = ["clean_window", "kpi_active_users", "kpi_activation", "kpi_funnel_weekly", "kpi_feature_adoption",
         "kpi_retention", "kpi_revenue_per_user", "dq_results"]


def main(project):
    client = connect(project)
    kpi, data = ROOT / "results" / "kpi", ROOT / "data"
    kpi.mkdir(parents=True, exist_ok=True)
    data.mkdir(exist_ok=True)

    queries = {v: f"SELECT * FROM {v} ORDER BY 1, 2" for v in VIEWS}
    queries |= {n: read_sql(f"analysis/{n}") for n in ("funnel_summary", "tracking_health")}
    for name, sql in queries.items():
        df = client.query(sql).to_dataframe()
        df.to_csv(kpi / f"{name}.csv", index=False)
        print(name, len(df))

    sessions = client.query("""
        SELECT f.*, s.is_engaged, s.engagement_sec, s.page_views, s.searches, s.promo_views, s.promo_clicks
        FROM fct_funnel AS f JOIN int_sessions AS s ON f.session_key = s.session_key
        ORDER BY f.session_key  -- fixed row order, so seeded analyses are reproducible
    """).to_arrow()
    pq.write_table(sessions, data / "sessions.parquet")  # Arrow, not pandas: keeps plain types for Spark
    print("sessions", len(sessions))

    # sample whole users, so every sampled session is complete
    events = client.query("""
        SELECT * FROM stg_events
        WHERE MOD(ABS(FARM_FINGERPRINT(user_pseudo_id)), 10) = 0
    """).to_arrow()
    pq.write_table(events, data / "events_sample.parquet")
    print("events_sample", len(events))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
