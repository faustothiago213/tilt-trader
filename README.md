# TILT: an AI trader that makes human mistakes

An agent that day-trades E-mini S&P 500 futures (ES) the way a young, inexperienced trader does. It has one simple, consistent entry rule, and then fear, hope and ego take over everything that happens after the entry. It runs on the provided 1-second ES data, trades a simulated $50,000 account, explains every decision in its own voice, and measures what each mistake cost.

* **Report:** [`reports/REPORT.pdf`](reports/REPORT.pdf) (also [`REPORT.md`](reports/REPORT.md)); manager write-up: [`reports/TILT_writeup.pdf`](reports/TILT_writeup.pdf)
* **Demo video:** [`reports/video/demo.mp4`](reports/video/demo.mp4) (2 minutes)
* **Dashboard:** [`dashboard/index.html`](dashboard/index.html): replay of the backtest and forward test, or live over WebSocket. Its replay data isn't in this public repo (it's built from licensed ES data): run the steps under [Run it](#run-it) to rebuild `dashboard/data/` first.

## Results

Data: Serac's 7-year Databento file of 1-second ES bars (every contract, December 26, 2019 to December 25, 2026). [`scripts/build_data.py`](scripts/build_data.py) turns it into one continuous front-month series, rolled 8 days before each expiry and back-adjusted, and checks it row by row against Serac's cleaned continuous file.

Rules (Serac's Nov 3 email plus Tyson's Dec 20 changes): one consistent entry rule; every trade starts with a 7-12 point stop and target, which the trader can then drag as far as it likes; up to 2 contracts, usually 1; no daily loss limit; no slippage or commission (Serac applies costs on their side); a 1.5-year backtest (2024-12-26 to 2026-06-25), then the last 6 months (2026-06-26 to 2026-12-24) once with no tuning.

Entry: top and bottom picking before noon (fade a stretched new high or low of the day between 09:45 and 12:00 ET).

| Period | Agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Trades with 1 contract | Contracts per session |
|---|---|---|---|---|---|---|---|---|
| **Forward test** (2026-06-26 to 2026-12-24) | Emotional trader, average of 40 runs | **-$29,384** | **-$100.71** | **0.74** | 66.1% | $32,821 | 68% | 2.23 |
| | Emotional trader, official run (seed 16) | -$11,237.50 | -$39.71 | 0.89 | 66.7% | $19,450 | 69% | 2.18 |
| | Disciplined twin | -$16,512.50 | -$87.83 | 0.71 | 39.4% | $17,100 | 100% | 1.45 |
| Backtest (2024-12-26 to 2026-06-25) | Emotional trader, average of 40 runs | -$21,341 | -$31.44 | 0.90 | 69.6% | $42,589 | 68% | 1.74 |
| | Emotional trader, official run (seed 16) | -$23,837.50 | -$34.55 | 0.89 | 68.1% | $43,725 | 66% | 1.78 |
| | Disciplined twin | -$25,462.50 | -$56.08 | 0.80 | 40.5% | $39,262.50 | 100% | 1.17 |

All 40 forward runs lose money: the loss per contract ranges from -$178.26 to -$39.71 (median -$100.97), and 58% of the runs lose $100 or more per contract. The official seed was picked from the backtest only, as its most typical run, before the forward run; it turned out to be the mildest of the 40 forward runs, so the 40-run average is the better estimate.

Seven years: the same agent also traded every six-month period of the file, each as a fresh $50,000 account with 40 runs. It loses $24.82 per contract overall, and the average run loses money in 10 of the 14 periods ($8.53 per contract on the 3.5 years it had never seen). The loss depends on the market: fading pays when stretched moves snap back. See section 2 of the report and `reports/history.json`.

Nothing was re-tuned for the new data. Rerun on the first submission's dates, the new data reproduces all 1,371 of its trades exactly (`reports/regression_check.json`).

Exports for Serac are in `reports/serac_submission/` (stats summary, equity curves, trade logs with real contract prices, daily P&L, all 40 runs, the seven-year table, the report and the write-up). `python scripts/make_submission.py` rebuilds them.

## How it works

```
1-second ES tape ──► 5-min bars + indicators ──► Agent (every bar close)
                                                  ├─ Perceive: price, VWAP, opening range, trend, volatility, account
                                                  ├─ Feel:     confidence, fear, greed/FOMO, tilt, hope, stress, habit
                                                  ├─ Decide:   plan signal ⊕ 7 bias modules ⊕ 2-contract limit
                                                  ├─ Act:      market / stop orders ─► simulated broker (1-second fills; slippage and fees set to zero)
                                                  └─ Explain:  thought + confidence + emotions + bias tags ─► event log ─► dashboard
```

| Bias | What the agent does |
|---|---|
| Lets losers run | drags its stop the moment price touches it, pulls stops, averages down, holds losers overnight, dumps the trade at its pain point |
| Cuts winners short | grabs profits early, driven by fear and recent losses |
| Chases the market | off (Serac wants one consistent entry signal) |
| Revenge trades | re-enters right after a loss with no setup, sometimes doubled; after a pain exit it usually goes the other way |
| Overconfidence | after a winning streak: an extra trade, a second contract, a target pushed further away |
| Abandons strategy | off (Serac wants one consistent entry signal) |
| Escalates risk | adds size as the drawdown deepens |

Each habit has an intensity dial (`src/trader/config.py`). `BiasConfig()` is the character; `BiasConfig.disciplined()` is the twin.

## Repository layout

```
src/trader/
  data.py        processed data -> 5-min bars, indicators, 1s arrays (memory-mapped)
  execution.py   1-second order execution (stops, gaps, slippage, trade-through limits)
  broker.py      simulated futures account + positions
  psyche.py      emotional state dynamics
  engine.py      the agent: perception, biases, decisions, attribution, event log
  narrator.py    inner voice (templates; optional Claude rewriting)
  metrics.py     ranking metrics: P&L, avg trade, peak-to-valley drawdown, ...
  feeds.py       replay feed, platform bridge (JSON lines / trade aggregator), Databento live
  live.py        LiveRunner: same agent, stepped bar by bar on a live 1s feed
scripts/
  build_data.py     Databento 7-year file -> continuous front-month series (checked row by row)
  extract_pdfs.py   first data set: PDFs -> Parquet          validate.py   1s vs 15m reconciliation (first data set)
  research_base*.py plan research (in-sample)               sweep.py      intensity sweeps
  calibrate.py      official seed (backtest only)           run_all.py    backtest + forward + 40-run Monte Carlo + ablation
  run_history.py    every six-month period of the 7 years   make_report.py figures + REPORT
  make_submission.py exports for Serac                      make_writeup.py manager write-up PDF
  record_demo.js    demo video                              serve_live.py live dashboard server
dashboard/       single-page dashboard (vendored lightweight-charts, Apache-2.0)
reports/         results.json, trade CSVs, figures, REPORT, video
tests/           unit + integration tests (pytest)
```

## Run it

```bash
pip install -r requirements.txt
python scripts/build_data.py --dbn path/to/glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/calibrate.py             # official seed, backtest only
python scripts/run_all.py               # backtest + forward + 40 runs + ablation
python scripts/run_history.py           # every six-month period of the 7 years
python scripts/make_report.py
python -m pytest -q tests
```

Live demo (open http://localhost:8000):

```bash
python scripts/serve_live.py --feed replay --start 2026-06-26 --speed 60
```

To connect the trading platform's feed, send one JSON line per trade, `{"ts": ..., "price": ..., "size": ...}`, or per 1-second bar to a TCP port:

```bash
python scripts/serve_live.py --feed jsonl --address 127.0.0.1:9100
```

Databento live (`pip install databento`, set `DATABENTO_API_KEY`):

```bash
python scripts/serve_live.py --feed databento
```

Add `--claude` (with `ANTHROPIC_API_KEY`) to let Claude voice the trader's thoughts.
