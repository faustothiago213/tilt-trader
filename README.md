# TILT: an AI trader that makes human mistakes

An agent that day-trades E-mini S&P 500 futures (ES) the way a young, inexperienced trader does. It has one simple, consistent entry rule, and then fear, hope and ego take over everything that happens after the entry. It runs on the provided 1-second ES data, trades a simulated $50,000 account, explains every decision in its own voice, and measures what each mistake cost.

* **Write-up:** [`reports/REPORT.pdf`](reports/REPORT.pdf) (also [`REPORT.md`](reports/REPORT.md))
* **Demo video:** [`reports/video/demo.mp4`](reports/video/demo.mp4) (2 minutes)
* **Dashboard:** [`dashboard/index.html`](dashboard/index.html): replay of the backtest and forward test, or live over WebSocket. Its replay data isn't in this public repo (it's built from licensed ES data): run `python scripts/run_all.py` to rebuild `dashboard/data/` first.

## Results

Rules (Serac's Nov 3 email plus Tyson's Dec 20 changes): one consistent entry rule; every trade starts with a 7-12 point stop and target, which the trader can then drag as far as it likes; up to 2 contracts, usually 1; no daily loss limit; no slippage or commission (Serac applies costs on their side); a 1.5-year backtest (2024-10-28 to 2026-04-24), then the last 6 months once with no tuning.

Entry: top and bottom picking before noon (fade a stretched new high or low of the day between 09:45 and 12:00 ET).

| Period | Agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Trades with 1 contract | Contracts per session |
|---|---|---|---|---|---|---|---|---|
| **Forward test** (2026-04-27 to 2026-10-26) | Emotional trader | **-$28,212.50** | **-$97.96** | **0.71** | 67.4% | **$33,812.50** | 66% | 2.18 |
| | Disciplined twin | -$9,325 | -$52.09 | 0.81 | 41.3% | $12,700 | 100% | 1.36 |
| Backtest (1.5 years) | Emotional trader | -$27,912.50 | -$40.45 | 0.87 | 69.7% | $44,875 | 68% | 1.79 |
| | Disciplined twin | -$30,925 | -$68.27 | 0.75 | 39.1% | $39,612.50 | 100% | 1.18 |

Across 40 runs with different random choices, the forward loss per contract has a median of -$72.66 (10th-90th percentile -$106.52 to -$8.89) and 90% of runs lose money. The official seed was picked from the backtest only, as its most typical path, before the forward run.

Exports for Serac are in `reports/serac_submission/` (stats summary, equity curves, trade logs, daily P&L, report). `python scripts/make_submission.py` rebuilds them.

## How it works

```
1-second ES tape ──► 5-min bars + indicators ──► Agent (every bar close)
                                                  ├─ Perceive: price, VWAP, opening range, trend, volatility, account
                                                  ├─ Feel:     confidence, fear, greed/FOMO, tilt, hope, stress, habit
                                                  ├─ Decide:   plan signal ⊕ 7 bias modules ⊕ risk desk limits
                                                  ├─ Act:      market / stop orders ─► simulated broker (1-second fills, slippage, fees)
                                                  └─ Explain:  thought + confidence + emotions + bias tags ─► event log ─► dashboard
```

| Bias | What the agent does |
|---|---|
| Lets losers run | drags its stop the moment price touches it, pulls stops, averages down, holds losers overnight, dumps the trade at its pain point |
| Cuts winners short | grabs profits early, driven by fear and recent losses |
| Chases the market | off (Serac wants one consistent entry signal) |
| Revenge trades | re-enters right after a loss, often reversed, with double size |
| Overconfidence | after streaks: bigger size, extra trades, ignores the trend filter |
| Abandons strategy | off (Serac wants one consistent entry signal) |
| Escalates risk | adds size as the drawdown deepens |

Each habit has an intensity dial (`src/trader/config.py`). `BiasConfig()` is the character; `BiasConfig.disciplined()` is the twin.

## Repository layout

```
src/trader/
  data.py        PDF-extracted data -> 5-min bars, indicators, 1s arrays (memory-mapped)
  execution.py   1-second order execution (stops, gaps, slippage, trade-through limits)
  broker.py      simulated futures account + positions
  psyche.py      emotional state dynamics
  engine.py      the agent: perception, biases, decisions, attribution, event log
  narrator.py    inner voice (templates; optional Claude rewriting)
  metrics.py     ranking metrics: P&L, avg trade, peak-to-valley drawdown, ...
  feeds.py       replay feed, platform bridge (JSON lines / trade aggregator), Databento live
  live.py        LiveRunner: same agent, stepped bar by bar on a live 1s feed
scripts/
  extract_pdfs.py   PDFs -> Parquet          validate.py   1s vs 15m reconciliation
  research_base*.py plan research (in-sample) sweep.py      intensity sweeps
  calibrate.py      official seed (in-sample) run_all.py     backtest + forward + MC + ablation
  make_report.py    figures + REPORT          record_demo.js demo video
  serve_live.py     live dashboard server
dashboard/       single-page dashboard (vendored lightweight-charts, Apache-2.0)
reports/         results.json, trade CSVs, figures, REPORT, video
tests/           unit + integration tests (pytest)
```

## Run it

```bash
pip install -r requirements.txt
python scripts/extract_pdfs.py          # put the provided PDFs in data/raw/uploads first
python scripts/calibrate.py
python scripts/run_all.py
python scripts/make_report.py
python -m pytest -q tests
```

Live demo (open http://localhost:8000):

```bash
python scripts/serve_live.py --feed replay --start 2026-04-27 --speed 60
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
