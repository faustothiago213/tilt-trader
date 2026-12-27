"""How much do the dates Databento marks as degraded affect the results?

The 22 dates come from the condition.json that ships with Serac's Databento download (condition "degraded").
Their regular trading hours are complete in the data; this script counts the trades that touch them and the
loss per contract with and without those trades.

    python scripts/check_degraded.py      -> reports/degraded_dates_check.json
"""
import os, json
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEGRADED = ["2020-02-27", "2020-02-28", "2020-05-05", "2020-06-30", "2020-07-01", "2021-12-05", "2022-01-02", "2022-11-06",
            "2024-09-18", "2025-09-17", "2025-09-24", "2025-11-28", "2026-01-31", "2026-03-15", "2026-03-16", "2026-03-21",
            "2026-04-10", "2026-05-24", "2026-11-01", "2026-11-08", "2026-11-15", "2026-11-22"]

if __name__ == "__main__":
    deg = set(DEGRADED)
    out = {}
    for p in ("backtest", "forward"):
        for a in ("emotional", "twin"):
            t = pd.read_csv(os.path.join(ROOT, "reports", f"trades_{p}_{a}.csv"))
            hit = t.entry_time.str[:10].isin(deg) | t.exit_time.str[:10].isin(deg)
            keep = t[~hit]
            out[f"{p}_{a}"] = dict(trades=len(t), trades_touching_degraded_dates=int(hit.sum()),
                                  per_contract_all=round(t.net.sum() / t.qty.sum(), 2),
                                  per_contract_without=round(keep.net.sum() / keep.qty.sum(), 2))
            print(p, a, out[f"{p}_{a}"])
    json.dump(dict(degraded_dates=DEGRADED, effect=out), open(os.path.join(ROOT, "reports", "degraded_dates_check.json"), "w"), indent=1)
