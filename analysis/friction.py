"""Step drop-off by segment, time between steps, and the size of the worst step.

Closed funnel, clean window. begin_checkout and add_shipping_info are one step (same sessions).
CIs: Poisson bootstrap over USERS, because one user can have several sessions.
"""
import numpy as np
import pandas as pd

from common import CLEAN_END, CLEAN_START, RESULTS, load_sessions, save_json

STEPS = ["session_start", "view_item", "add_to_cart", "begin_checkout", "add_payment_info", "purchase"]
B = 1000
DAYS_PER_MONTH = 365.25 / 12

s = load_sessions()
s = s[s.session_date.between(CLEAN_START, CLEAN_END)].reset_index(drop=True)
days = (CLEAN_END - CLEAN_START).days + 1
user = s.user_pseudo_id.factorize()[0]
W = np.random.default_rng(42).poisson(1, (user.max() + 1, B)).astype(np.uint8)
reached = {k: s[f"reached_{k}"].to_numpy() for k in STEPS}


def weighted(mask, values=None):
    """Bootstrap replicates of the count (or sum of values) over the masked sessions."""
    rows = np.flatnonzero(mask)
    if values is None:
        return W[user[rows]].sum(axis=0, dtype=np.int64).astype(float)
    return values[rows] @ W[user[rows]].astype(float)


def ci(x):
    return np.nanquantile(x, [0.025, 0.975])


# --- drop-off by segment
# First-touch medium, not session_medium: the latter is missing on 28% of sessions, and those
# are mostly shallow visits, so session_medium rates partly measure session depth.
s["channel"] = s.first_touch_medium.fillna("unknown")
top = s.country.value_counts().index[:8]
s["country_group"] = s.country.where(s.country.isin(top), "Other")
s["all"] = "all"
rows = []
for dim in ["all", "device_category", "channel", "country_group", "visitor_type"]:
    for seg, n in s[dim].value_counts().items():
        in_seg = (s[dim] == seg).to_numpy()
        for prev, step in [*zip(STEPS, STEPS[1:]), ("session_start", "end_to_end")]:
            hit = reached["purchase" if step == "end_to_end" else step]
            den, num = in_seg & reached[prev], in_seg & hit
            if den.sum() == 0:
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                lo, hi = ci(weighted(num) / weighted(den))
            rows.append([dim, seg, step, den.sum(), num.sum(), num.sum() / den.sum(), lo, hi])
seg = pd.DataFrame(rows, columns=["dimension", "segment", "step", "entered", "converted", "rate", "ci_low", "ci_high"])
seg["drop_off"] = 1 - seg["rate"]
seg.to_csv(RESULTS / "friction_segments.csv", index=False)

# --- time between steps (first event of each step)
rows = []
for prev, step in zip(STEPS, STEPS[1:]):
    d = s[reached[step]]
    gap = (d[f"{step}_ts_us"] - d[f"{prev}_ts_us"]).astype(float) / 1e6
    ok = gap[gap >= 0]
    rows.append([f"{prev} -> {step}", len(ok), (gap < 0).mean(), *ok.quantile([0.25, 0.5, 0.75, 0.9])])
pd.DataFrame(rows, columns=["transition", "n", "share_out_of_order", "p25_sec", "median_sec", "p75_sec", "p90_sec"]
             ).to_csv(RESULTS / "time_between_steps.csv", index=False)

# --- size of each gap: move the step halfway to its own best full week in the clean window.
# ponytail: best week is confounded with holiday demand, so it is an optimistic benchmark;
# replace with a tested target once an experiment has run.
week = s.session_date.dt.to_period("W-SUN")
full = [w for w in week.unique() if w.start_time >= CLEAN_START and w.end_time.normalize() <= CLEAN_END]
buy = reached["purchase"]
orders, revenue = s.orders.to_numpy(float), s.revenue_usd.to_numpy(float)
rows = []
for prev, step in zip(STEPS, STEPS[1:]):
    rate = reached[step].sum() / reached[prev].sum()
    by_week = {w: (reached[step] & (week == w)).sum() / (reached[prev] & (week == w)).sum() for w in full}
    best = max(by_week, key=by_week.get)
    m = (week == best).to_numpy()
    # relative lift in this step carries through to closed-funnel orders if later rates hold
    lift = 0.5 * (by_week[best] / rate - 1)
    lift_b = 0.5 * (weighted(reached[step] & m) / weighted(reached[prev] & m)
                    / (weighted(reached[step]) / weighted(reached[prev])) - 1)
    k = DAYS_PER_MONTH / days
    o, r = lift * orders[buy].sum() * k, lift * revenue[buy].sum() * k
    o_ci, r_ci = ci(lift_b * weighted(buy, orders) * k), ci(lift_b * weighted(buy, revenue) * k)
    rows.append([step, rate, str(best.start_time.date()), by_week[best], lift, o, *o_ci, r, *r_ci])
size = pd.DataFrame(rows, columns=["step", "rate", "best_week", "best_week_rate", "relative_lift_half_gap",
                                   "orders_per_month", "orders_lo", "orders_hi",
                                   "revenue_per_month", "revenue_lo", "revenue_hi"])
size.to_csv(RESULTS / "friction_sizing.csv", index=False)
worst = size.loc[size.orders_per_month.idxmax()]
save_json("friction_worst_step", {
    **worst.to_dict(),
    "window_days": days,
    "closed_orders_per_month": orders[buy].sum() * DAYS_PER_MONTH / days,
    "closed_revenue_per_month": revenue[buy].sum() * DAYS_PER_MONTH / days,
    "all_orders_per_month": orders.sum() * DAYS_PER_MONTH / days,
    "all_revenue_per_month": revenue.sum() * DAYS_PER_MONTH / days,
})
