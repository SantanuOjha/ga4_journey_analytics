"""Tidy CSVs for Tableau Public, plus the expected funnel for the Spark parity check."""
import json

import pandas as pd

from common import CLEAN_END, CLEAN_START, RESULTS, ROOT, load_sessions

STEPS = ["session_start", "view_item", "add_to_cart", "begin_checkout", "add_shipping_info", "add_payment_info", "purchase"]
out = ROOT / "dashboard"
out.mkdir(exist_ok=True)
s = load_sessions()

d = s[s.session_date.between(CLEAN_START, CLEAN_END)].copy()
top = d.country.value_counts().index[:8]
d["country"] = d.country.where(d.country.isin(top), "Other")
keys = ["session_date", "device_category", "country", "first_touch_medium", "visitor_type"]
shown = [k for k in STEPS if k != "add_shipping_info"]  # same sessions as begin_checkout
agg = d.groupby(keys, dropna=False)[[f"reached_{k}" for k in shown]].sum().reset_index()
agg = agg.melt(keys, var_name="step", value_name="sessions")
agg["step"] = agg.step.str.replace("reached_", "")
agg["step_no"] = agg.step.map({k: i for i, k in enumerate(shown, 1)})
agg = agg[agg.sessions > 0]
agg.to_csv(out / "funnel_drilldown.csv", index=False)

e = json.loads((RESULTS / "experiment.json").read_text())
rows = []
for name in ("readout_plus_3_points", "readout_plus_3_percent_relative"):
    r = e[name]
    for metric, control in (("ztest", r["conv_a"]), ("cuped", r["conv_a"]),
                            ("revenue_per_user", r["revenue_per_user_a"]), ("aov", r["aov_a"])):
        rows.append({"experiment": name, "metric": metric, "control": control, **r[metric],
                     "true_lift": r["true_lift"] if metric in ("ztest", "cuped") else None,
                     "n_a": r["n_a"], "n_b": r["n_b"], "srm_p": r["srm_p"]})
pd.DataFrame(rows).to_csv(out / "experiment_readout.csv", index=False)

users = pd.read_parquet(ROOT / "data" / "events_sample.parquet", columns=["user_pseudo_id"]).user_pseudo_id.unique()
x = s[s.user_pseudo_id.isin(users)]
pd.DataFrame({
    "step": STEPS,
    "open_sessions": [x[f"did_{k}"].sum() for k in STEPS],
    "closed_sessions": [x[f"reached_{k}"].sum() for k in STEPS],
}).to_csv(ROOT / "databricks" / "expected_sample_funnel.csv", index=False)
print("drilldown rows", len(agg), "| sample sessions", len(x))
