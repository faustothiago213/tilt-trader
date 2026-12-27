import glob, pandas as pd, numpy as np
s = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob("data/processed/1s/*.parquet"))]).sort_values("ts").reset_index(drop=True)
print("1s rows", len(s), "dups", s.ts.duplicated().sum(), s.ts.min(), s.ts.max())
print(s.groupby("contract").ts.agg(["min","max","count"]))
s.to_parquet("data/processed/es_1s.parquet", index=False)
s["ts_et"] = s.ts.dt.tz_convert("America/New_York")
b = s.set_index("ts_et").resample("15min").agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum","contract":"last"}).dropna(subset=["open"])
u = pd.read_parquet("data/processed/es_15m_unadj.parquet").set_index("ts")
j = b.join(u, rsuffix="_u", how="inner")
j["off"] = j.close - j.close_u
print("matched bars", len(j), "of", len(u), len(b))
print(j.groupby("contract").off.agg(["mean","std","min","max"]))
print("volume ratio median", (j.volume/j.volume_u).median())
