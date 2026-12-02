"""Build the models in order, then fail if any data-quality test fails.

Usage: python run_sql.py PROJECT_ID
First run opens a Google sign-in page; the token is cached in your user profile.
"""
import sys
from pathlib import Path

import pydata_google_auth
from google.cloud import bigquery

ROOT = Path(__file__).parent
MODELS = [
    "staging/stg_events",
    "intermediate/clean_window",
    "intermediate/int_orders",
    "intermediate/int_sessions",
    "marts/dim_users",
    "marts/fct_funnel",
    "marts/kpi/kpi_active_users",
    "marts/kpi/kpi_activation",
    "marts/kpi/kpi_funnel_weekly",
    "marts/kpi/kpi_feature_adoption",
    "marts/kpi/kpi_retention",
    "marts/kpi/kpi_revenue_per_user",
    "tests/data_quality",
]


def connect(project):
    creds = pydata_google_auth.get_user_credentials(["https://www.googleapis.com/auth/bigquery"])
    # default_dataset lets the SQL use bare table names, so no templating is needed
    config = bigquery.QueryJobConfig(default_dataset=f"{project}.journey_analytics")
    return bigquery.Client(project=project, credentials=creds, location="US", default_query_job_config=config)


def read_sql(name):
    return (ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")


def main(project):
    client = connect(project)
    client.create_dataset("journey_analytics", exists_ok=True)
    for name in MODELS:
        client.query(read_sql(name)).result()
        print("built", name)
    checks = list(client.query("SELECT * FROM dq_results ORDER BY kind, check_name").result())
    for c in checks:
        print(f"{c.status:7} {c.check_name:45} {c.n:>12,}")
    if any(c.status == "FAIL" for c in checks):
        sys.exit("data quality tests failed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
