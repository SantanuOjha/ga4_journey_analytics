# Databricks notebook source
# MAGIC %md
# MAGIC # Journey funnel in PySpark + Spark SQL
# MAGIC Same transforms as `sql/`, on a 10% user sample exported by `export.py`.
# MAGIC Upload `data/events_sample.parquet` to a volume and set `EVENTS_PATH` if it differs.
# MAGIC Compare the output with `databricks/expected_sample_funnel.csv` (from BigQuery).

# COMMAND ----------

import os

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

EVENTS_PATH = os.environ.get("EVENTS_PATH", "/Volumes/workspace/default/journey/events_sample.parquet")
spark = SparkSession.builder.getOrCreate()
events = spark.read.parquet(EVENTS_PATH)
events.createOrReplaceTempView("stg_events")

# COMMAND ----------

# int_orders (PySpark): first purchase event per user + transaction
tx = F.when(F.col("transaction_id").isin("(not set)", ""), None).otherwise(F.col("transaction_id"))
order_id = F.coalesce(tx, F.concat(F.lit("ts-"), F.col("event_ts_us").cast("string")))
first = Window.partitionBy("user_pseudo_id", "order_id").orderBy("event_ts_us", F.desc("purchase_revenue_usd"))
(
    events.where("event_name = 'purchase' AND session_key IS NOT NULL")
    .withColumn("order_id", order_id)
    .withColumn("rn", F.row_number().over(first))
    .where("rn = 1")
    .createOrReplaceTempView("int_orders")
)

# COMMAND ----------

# fct_funnel (Spark SQL): one row per session, one flag per step
STEPS = ["session_start", "view_item", "add_to_cart", "begin_checkout", "add_shipping_info", "add_payment_info", "purchase"]
flags = ", ".join(f"MAX(e.event_name = '{s}') AS did_{s}" for s in STEPS[:-1])
funnel = spark.sql(f"""
    SELECT e.session_key, {flags}, MAX(o.session_key IS NOT NULL) AS did_purchase
    FROM stg_events e
    LEFT JOIN (SELECT DISTINCT session_key FROM int_orders) o ON e.session_key = o.session_key
    WHERE e.session_key IS NOT NULL
    GROUP BY e.session_key
""")
for i, step in enumerate(STEPS):
    funnel = funnel.withColumn(f"reached_{step}", F.expr(" AND ".join(f"did_{s}" for s in STEPS[: i + 1])))
funnel.createOrReplaceTempView("fct_funnel")

# COMMAND ----------

assert funnel.count() == funnel.select("session_key").distinct().count(), "duplicate session keys"
summary = spark.sql(" UNION ALL ".join(
    f"SELECT {i} AS step_no, '{s}' AS step, COUNT_IF(did_{s}) AS open_sessions, "
    f"COUNT_IF(reached_{s}) AS closed_sessions FROM fct_funnel"
    for i, s in enumerate(STEPS, 1)
)).orderBy("step_no")
summary.show()
