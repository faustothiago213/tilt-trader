"""Extract the provided ES market-data PDFs into Parquet.

1-second back-adjusted bars -> data/processed/es_1s.parquet (UTC timestamps)
15-minute bars (unadjusted)  -> data/processed/es_15m_unadj.parquet
Daily bars                   -> data/processed/es_daily.parquet
"""
import glob, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "uploads")
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
ROW_1S = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(ES[A-Z]\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s*$")

def text(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout

def one_second(path):
    ts, ctr, o, h, l, c, v = [], [], [], [], [], [], []
    for line in text(path).splitlines():
        m = ROW_1S.match(line)
        if m:
            ts.append(m[1]); ctr.append(m[2]); o.append(m[3]); h.append(m[4]); l.append(m[5]); c.append(m[6]); v.append(m[7])
    df = pd.DataFrame({"ts": pd.to_datetime(ts, utc=True), "contract": ctr,
                       "open": np.array(o, float), "high": np.array(h, float), "low": np.array(l, float),
                       "close": np.array(c, float), "volume": np.array(v, np.int32)})
    month = re.search(r"(\d{4}-\d{2})\.pdf$", path)[1]
    df.to_parquet(os.path.join(OUT, "1s", f"{month}.parquet"), index=False)
    return month, len(df)

ROW_15 = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s*$")
def fifteen(path):
    rows = [m.groups() for m in map(ROW_15.match, text(path).splitlines()) if m]
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    df["ts"] = pd.to_datetime(df["ts"]).dt.tz_localize("America/New_York", ambiguous="infer")
    return df.astype({"open": float, "high": float, "low": float, "close": float, "volume": int})

ROW_D = re.compile(r"^(\d{4}-\d{2}-\d{2}) \w{3} (ES\w+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+.*?([\d.]+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*(\S*)\s*$")
def daily(path):
    rows = []
    for line in text(path).splitlines():
        m = ROW_D.match(line)
        if m:
            g = m.groups()
            rows.append(dict(date=g[0], contract=g[1], open=float(g[2]), high=float(g[3]), low=float(g[4]), close=float(g[5]),
                             range=float(g[6]), volume=int(g[7]), rth_open=float(g[8]), rth_high=float(g[9]),
                             rth_low=float(g[10]), rth_close=float(g[11]), flag=g[12]))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "1s"), exist_ok=True)
    d = daily(glob.glob(os.path.join(RAW, "*ES_daily*.pdf"))[0]); d.to_parquet(os.path.join(OUT, "es_daily.parquet")); print("daily", len(d))
    f = pd.concat([fifteen(p) for p in sorted(glob.glob(os.path.join(RAW, "*ES_15min_*.pdf")))]).sort_values("ts")
    f.to_parquet(os.path.join(OUT, "es_15m_unadj.parquet")); print("15m", len(f))
    files = sorted(glob.glob(os.path.join(RAW, "*ES_1s_backadjusted_*.pdf")))
    with ProcessPoolExecutor(4) as ex:
        for month, n in ex.map(one_second, files):
            print("1s", month, n, flush=True)
