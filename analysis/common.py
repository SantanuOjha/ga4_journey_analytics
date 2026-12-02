import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
_w = pd.read_csv(RESULTS / "kpi" / "clean_window.csv", parse_dates=["d0", "d1"]).iloc[0]
CLEAN_START, CLEAN_END = _w.d0, _w.d1


def load_sessions():
    s = pd.read_parquet(ROOT / "data" / "sessions.parquet")
    s["session_date"] = pd.to_datetime(s["session_date"])
    flags = s.select_dtypes("boolean").columns
    s[flags] = s[flags].astype(bool)
    s["orders"] = s["orders"].astype(int)
    return s


def save_json(name, obj):
    (RESULTS / f"{name}.json").write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")
    print(f"--- {name}\n" + json.dumps(obj, indent=2, default=float))
