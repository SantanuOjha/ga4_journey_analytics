"""K-means on RFM + engagement features, one row per user, up to the end of the clean window.

Revenue is unreliable after that date, so monetary value would be wrong for later buyers.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from common import CLEAN_END, RESULTS, load_sessions, save_json

s = load_sessions()
s = s[s.session_date <= CLEAN_END]
u = s.groupby("user_pseudo_id").agg(
    last_seen=("session_date", "max"), frequency=("session_key", "size"), monetary=("revenue_usd", "sum"),
    orders=("orders", "sum"), engagement_sec=("engagement_sec", "sum"), page_views=("page_views", "sum"),
    item_sessions=("did_view_item", "sum"), cart_sessions=("did_add_to_cart", "sum"),
)
u["recency_days"] = (CLEAN_END - u.last_seen).dt.days
FEATURES = ["recency_days", "frequency", "monetary", "engagement_sec", "page_views", "item_sessions", "cart_sessions"]
raw = u[FEATURES].astype(float)
skewed = [f for f in FEATURES if f != "recency_days"]
raw[skewed] = np.log1p(raw[skewed])  # heavy right tails would otherwise make clusters of outliers
X = StandardScaler().fit_transform(raw)

# silhouette is O(n^2), so score k on a fixed random sample of users
idx = np.random.default_rng(42).choice(len(X), 10_000, replace=False)
scores = {}
for k in range(3, 9):
    labels = KMeans(k, n_init=10, random_state=42).fit_predict(X)
    scores[k] = silhouette_score(X[idx], labels[idx])
    if scores[k] == max(scores.values()):
        u["segment"] = labels
best_k = max(scores, key=scores.get)

p = u.groupby("segment").agg(
    users=("frequency", "size"), recency_days=("recency_days", "mean"), sessions=("frequency", "mean"),
    engagement_sec=("engagement_sec", "mean"), page_views=("page_views", "mean"),
    item_view_users=("item_sessions", lambda x: (x > 0).mean()), cart_users=("cart_sessions", lambda x: (x > 0).mean()),
    buyers=("orders", lambda x: (x > 0).mean()), revenue=("monetary", "sum"), revenue_per_user=("monetary", "mean"),
)
p["user_share"] = p.users / p.users.sum()
p["revenue_share"] = p.revenue / p.revenue.sum()
p = p.sort_values("revenue_per_user", ascending=False)
# Names were chosen after reading the k=3 profile; re-read it before reusing them if k changes.
assert best_k == 3, "profile changed: rename the segments"
p["name"] = ["Buyers", "Engaged browsers", "One-visit passers-by"]
p["action"] = [
    "Win back: post-purchase email with related items",
    "Reduce product-page hesitation: show shipping cost and returns beside add-to-cart",
    "Fix landing relevance: send first visits to a category or item, not a generic page",
]
p.to_csv(RESULTS / "segments.csv")
u[["segment"]].to_parquet(RESULTS.parent / "data" / "user_segments.parquet")
save_json("segmentation_k", {"silhouette_by_k": scores, "best_k": best_k, "users": len(u)})
pd.set_option("display.width", 250)
print(p.round(3).to_string())
