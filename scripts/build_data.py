"""Build the engine's market data from Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT).

    python scripts/build_data.py --dbn PATH/glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst \
                                 [--check PATH/ES_continuous_1s.parquet] [--out data/processed]

1. The raw file holds every ES contract and calendar spread, interleaved. Keep the front-month outright
   only. Roll: 16:00 Chicago on the Thursday 8 days before the third-Friday expiration (the same rule as
   the 3-year file Serac sent first); the new contract starts at the 17:00 reopen.
2. Back-adjust additively, so there are no roll jumps. The newest contract keeps its real prices; each
   older contract is shifted by the sum of the later roll gaps (gap = incoming minus outgoing contract,
   last 1-second close of each before the roll).
3. Write <out>/: 1-second arrays (npy), es_1s.parquet, offsets.json, roll_gaps.csv, bars_5m.parquet.
4. With --check, compare every row with the cleaned continuous file that came in the same folder.
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from trader.data import PROC, build_bars, add_features

MONTH_CODE = {3: "H", 6: "M", 9: "U", 12: "Z"}
NANO = 1_000_000_000
TICK_NANO = 250_000_000          # 0.25 index points in Databento's 1e-9 fixed-point prices


def third_friday(y, m):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)


def schedule(start_ns, end_ns):
    """[(contract, roll_out_ns)]: each contract is front from the previous roll until its own roll."""
    out, y, m = [], pd.Timestamp(start_ns, tz="UTC").year - 1, 3
    while not out or out[-1][1] <= end_ns:
        roll = (third_friday(y, m) - pd.Timedelta(days=8) + pd.Timedelta(hours=16)).tz_localize("America/Chicago")
        out.append((f"ES{MONTH_CODE[m]}{y % 100:02d}", roll.tz_convert("UTC").value))
        y, m = (y + 1, 3) if m == 12 else (y, m + 3)
    first = next(i for i, (_, r) in enumerate(out) if r > start_ns)
    return out[first:]


def read_front_month(dbn_path):
    import databento as db
    store = db.DBNStore.from_file(dbn_path)
    start_ns, end_ns = pd.Timestamp(store.start).value, pd.Timestamp(store.end).value
    sched = schedule(start_ns, end_ns)
    names = [n for n, _ in sched]
    rolls = np.array([r for _, r in sched], np.int64)
    raw_symbol_k = {f"ES{n[2]}{n[-1]}": k for k, n in enumerate(names)}      # ESH20 -> Databento "ESH0"
    iid_k = {}
    for raw_symbol, intervals in store.mappings.items():
        for iv in intervals:
            iid_k[int(iv["symbol"])] = raw_symbol_k.get(raw_symbol, -1)       # spreads and far months -> -1
    ids = np.array(sorted(iid_k), np.int64)
    ids_k = np.array([iid_k[i] for i in ids], np.int64)
    parts, n_raw = [], 0
    next_close = {}                                                          # roll k -> last close of contract k+1 before it
    for ch in store.to_ndarray(count=5_000_000):
        n_raw += len(ch)
        ts = ch["ts_event"].astype(np.int64)
        iid = ch["instrument_id"].astype(np.int64)
        p = np.clip(np.searchsorted(ids, iid), 0, len(ids) - 1)
        code = np.where(ids[p] == iid, ids_k[p], -1)
        front = np.searchsorted(rolls, ts, side="right")
        keep = code == front
        parts.append(dict(ts=ts[keep], k=front[keep].astype(np.int16),
                          **{f: (ch[f][keep] // TICK_NANO).astype(np.int32) for f in ("open", "high", "low", "close")},
                          volume=ch["volume"][keep].astype(np.int32)))
        nxt = np.flatnonzero(code == front + 1)
        for k in np.unique(front[nxt]):
            last = nxt[front[nxt] == k][-1]
            next_close[int(k)] = int(ch["close"][last] // TICK_NANO)
    s = {f: np.concatenate([q[f] for q in parts]) for f in parts[0]}
    del parts
    assert (np.diff(s["ts"]) > 0).all(), "1-second bars must be strictly increasing (no duplicates)"
    return store, sched, s, next_close, n_raw


def back_adjust(sched, s, next_close):
    used = np.unique(s["k"])
    last_k = int(used.max())
    gaps = []
    for k in range(int(used.min()), last_k):
        out_close = int(s["close"][np.flatnonzero(s["k"] == k)[-1]])
        gaps.append(dict(roll_utc=str(pd.Timestamp(sched[k][1], tz="UTC")), from_contract=sched[k][0], to_contract=sched[k + 1][0],
                         out_close=out_close / 4, in_close=next_close[k] / 4, roll_gap_pts=(next_close[k] - out_close) / 4))
    g = np.array([x["roll_gap_pts"] for x in gaps])
    offsets = {sched[k][0]: float(g[k - int(used.min()):].sum()) for k in used}
    return gaps, offsets


def write(out, sched, s, offsets, gaps):
    os.makedirs(os.path.join(out, "npy"), exist_ok=True)
    names = sorted(offsets)                                                # same order as the old category codes
    code_of = np.full(len(sched), -1, np.int16)
    for i, n in enumerate(names):
        code_of[[n for n, _ in sched].index(n)] = i
    off_k = np.array([offsets.get(n, np.nan) for n, _ in sched])
    adj = {f: s[f] / 4.0 + off_k[s["k"]] for f in ("open", "high", "low", "close")}
    contract = code_of[s["k"]].astype(np.int8)
    np.save(os.path.join(out, "npy", "ts.npy"), s["ts"])
    for f in adj:
        np.save(os.path.join(out, "npy", f"{f}.npy"), adj[f])
    np.save(os.path.join(out, "npy", "volume.npy"), s["volume"])
    np.save(os.path.join(out, "npy", "contract.npy"), contract)
    pd.Series(names).to_json(os.path.join(out, "npy", "contract_names.json"))
    pd.Series(offsets).to_json(os.path.join(out, "offsets.json"))
    pd.DataFrame(gaps).to_csv(os.path.join(out, "roll_gaps.csv"), index=False)
    # es_1s.parquet (back-adjusted, UTC) + 5-minute decision bars built month by month with the engine's own code
    writer, bars = None, []
    month_starts = pd.date_range(pd.Timestamp(s["ts"][0], tz="UTC").normalize().replace(day=1),
                                 pd.Timestamp(s["ts"][-1], tz="UTC") + pd.offsets.MonthBegin(1), freq="MS")
    edges = np.searchsorted(s["ts"], month_starts.asi8)                    # month edges are 5-minute bar edges too
    for a, b in zip(edges[:-1], edges[1:]):
        if a == b:
            continue
        df = pd.DataFrame({"ts": pd.to_datetime(s["ts"][a:b], utc=True), "contract": np.array(names, dtype=object)[contract[a:b]],
                           **{f: adj[f][a:b] for f in adj}, "volume": s["volume"][a:b]})
        t = pa.Table.from_pandas(df, preserve_index=False)
        writer = writer or pq.ParquetWriter(os.path.join(out, "es_1s.parquet"), t.schema)
        writer.write_table(t)
        bars.append(build_bars(df))
    writer.close()
    b = add_features(pd.concat(bars))
    b.to_parquet(os.path.join(out, "bars_5m.parquet"))
    return names, len(b)


def check(out, clean_path, gaps):
    """Row-by-row comparison with the cleaned continuous parquet (raw close + back_adj_offset = adjusted)."""
    ts = np.load(os.path.join(out, "npy", "ts.npy"), mmap_mode="r")
    arr = {f: np.load(os.path.join(out, "npy", f"{f}.npy"), mmap_mode="r") for f in ("open", "high", "low", "close", "volume", "contract")}
    names = pd.read_json(os.path.join(out, "npy", "contract_names.json"), typ="series").tolist()
    f = pq.ParquetFile(clean_path)
    assert f.metadata.num_rows == len(ts), f"row count {f.metadata.num_rows} vs {len(ts)}"
    i, bad = 0, 0
    for g in range(f.metadata.num_row_groups):
        t = f.read_row_group(g)
        n = t.num_rows
        off = t.column("back_adj_offset").to_numpy()
        same = (np.array_equal(t.column("timestamp_utc").cast(pa.int64()).to_numpy(), ts[i:i + n])
                and np.array_equal(t.column("volume").to_numpy().astype(np.int64), arr["volume"][i:i + n].astype(np.int64))
                and np.array_equal(t.column("contract").to_numpy(zero_copy_only=False), np.array(names, dtype=object)[arr["contract"][i:i + n]])
                and all(np.array_equal(t.column(k).to_numpy() + off, arr[k][i:i + n]) for k in ("open", "high", "low", "close")))
        bad += not same
        i += n
    gp = os.path.join(os.path.dirname(clean_path), "roll_gaps_clean.csv")
    gaps_same = None
    if os.path.exists(gp):
        ref = pd.read_csv(gp)
        mine = pd.DataFrame(gaps)
        gaps_same = bool(len(ref) == len(mine) and (ref[["from_contract", "to_contract"]].values == mine[["from_contract", "to_contract"]].values).all()
                         and np.allclose(ref[["out_close", "in_close", "roll_gap_pts"]].values, mine[["out_close", "in_close", "roll_gap_pts"]].values))
    return dict(rows=int(len(ts)), row_groups_checked=int(f.metadata.num_row_groups), row_groups_different=int(bad), roll_gaps_identical=gaps_same)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dbn", required=True)
    ap.add_argument("--check")
    ap.add_argument("--out", default=PROC)
    a = ap.parse_args()
    t0 = time.time()
    store, sched, s, next_close, n_raw = read_front_month(a.dbn)
    gaps, offsets = back_adjust(sched, s, next_close)
    print(f"raw records {n_raw:,}; front-month 1s bars {len(s['ts']):,}; contracts {len(offsets)}; rolls {len(gaps)} "
          f"({time.time() - t0:.0f}s)", flush=True)
    names, nbars = write(a.out, sched, s, offsets, gaps)
    summary = dict(source=os.path.basename(a.dbn), dataset=store.dataset, schema=str(store.schema), symbols=store.symbols,
                   start=str(store.start), end=str(store.end), raw_records=n_raw, front_month_1s_bars=int(len(s["ts"])),
                   first_bar=str(pd.Timestamp(s["ts"][0], tz="UTC")), last_bar=str(pd.Timestamp(s["ts"][-1], tz="UTC")),
                   contracts=names, rolls=len(gaps), bars_5m=nbars, offsets=offsets)
    del s
    if a.check:
        summary["check_vs_clean_file"] = check(a.out, a.check, gaps)
    json.dump(summary, open(os.path.join(a.out, "data_summary.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "offsets"}, indent=1))
    print(f"done in {time.time() - t0:.0f}s")
