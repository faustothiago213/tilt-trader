# TILT: an AI trader that makes human mistakes

An agent that day-trades E-mini S&P 500 futures (ES) the way a young, inexperienced trader does. It has one simple, consistent entry rule, and then fear, hope and ego take over everything that happens after the entry. It runs on the provided 1-second ES data, trades a simulated $100,000 account, explains every decision in its own voice, and measures what each mistake cost.

* **Report:** [`reports/REPORT.pdf`](reports/REPORT.pdf) (also [`REPORT.md`](reports/REPORT.md)); manager write-up: [`reports/TILT_writeup.pdf`](reports/TILT_writeup.pdf)
* **Demo video:** [`reports/video/demo.mp4`](reports/video/demo.mp4) (2 minutes)
* **Dashboard:** [`dashboard/index.html`](dashboard/index.html): replay of the backtest and forward test, or live over WebSocket. Its replay data isn't in this public repo (it's built from licensed ES data): run the steps under [Run it](#run-it) to rebuild `dashboard/data/` first.

## Results

Data: Serac's 7-year Databento file of 1-second ES bars (every contract, December 26, 2019 to December 25, 2026). [`scripts/build_data.py`](scripts/build_data.py) turns it into one continuous front-month series, rolled 8 days before each expiry and back-adjusted, and checks it row by row against Serac's cleaned continuous file.

Rules (Serac's Nov 3 email plus Tyson's Dec 20 changes): one consistent entry rule; every trade starts with a 7-12 point stop and target, which the trader can then drag as far as it likes; when the pain gets too high it dumps the trade at double, triple or more the planned loss (never less than double); up to 2 contracts, usually 1; no daily loss limit; no slippage or commission (Serac applies costs on their side); a 1.5-year backtest (2024-12-26 to 2026-06-25), then the last 6 months (2026-06-26 to 2026-12-24), with no tuning on it.

Entry: top and bottom picking in the morning (fade a stretched new high or low of the day between 09:35 and 11:00 ET), with a stop of 0.17x the day's typical range (about 10 points, always within 7-12).

| Period | Agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Trades with 1 contract | Contracts per session |
|---|---|---|---|---|---|---|---|---|
| **Forward test** (2026-06-26 to 2026-12-24) | Emotional trader, average of 40 runs | **-$27,270** | **-$130.30** | **0.71** | 68.9% | $29,985 | 61% | 1.60 |
|  | Emotional trader, official run (seed 39) | -$21,637.50 | -$107.12 | 0.74 | 73.6% | $23,300 | 64% | 1.55 |
|  | Disciplined twin | -$14,537.50 | -$101.66 | 0.68 | 39.2% | $16,937.50 | 100% | 1.10 |
| Backtest (2024-12-26 to 2026-06-25) | Emotional trader, average of 40 runs | -$54,454 | -$110.49 | 0.72 | 70.4% | $64,954 | 60% | 1.27 |
|  | Emotional trader, official run (seed 39) | -$56,475 | -$116.44 | 0.70 | 70.7% | $63,562.50 | 61% | 1.25 |
|  | Disciplined twin | -$16,400 | -$49.10 | 0.83 | 41.6% | $29,412.50 | 100% | 0.86 |

All 40 forward runs lose money: the loss per contract ranges from -$256.72 to -$18.97 (median -$133.11), and 30 of the 40 runs lose $100 or more per contract. The official seed was picked from the backtest only, as its most typical run, before the forward run; in the forward test 26 of the other 39 runs lost more per contract, so the 40-run average is the better estimate. The official run's largest loss is -$1,625 per contract in the forward test and -$1,662.50 in the backtest, a long it averaged down into on December 31, 2024, held over the New Year holiday and dumped at its pain point the next evening.

Seven years: the same agent also traded every six-month period of the file, each as a fresh $100,000 account with 40 runs. It loses $46.78 per contract overall (the disciplined twin $26.79), and the average run loses money in 12 of the 14 periods. On the 3.5 years never used to build or tune it, it makes +$3.62 per contract. The loss depends on the market: fading pays when stretched moves snap back. See section 3 of the report and `reports/history.json`.

**Re-tuning (December 27, 2026).** After the first version's forward result on the 7-year data (-$100.71 per contract, 40-run average), the agent was re-tuned on the backtest only with [`scripts/retune.py`](scripts/retune.py). The script never loads forward-test data, splits the backtest into two 9-month halves, uses random seeds kept apart from the 40 evaluation runs, and keeps a change only if both halves lose more; every setting tried is in [`reports/retune_log.csv`](reports/retune_log.csv) (67 in this round). Four plan settings changed (entry window, initial stop, stop dragging, averaging down), and the strength of every emotion did not.

**Pain-point fix (December 28, 2026).** An audit against Serac's rules found that fear could pull the pain point down to about 1.2x the planned loss: in the re-tuned agent's forward test, 21 of its 44 pain exits lost less than double per contract. Serac's email says the agent exits "with double, triple, or much more than planned", so the pain point now never falls below 2x (`pain_min_r` in [`src/trader/config.py`](src/trader/config.py)). Nothing else changed: `scripts/retune.py` then tried 5 more settings on the backtest and none made both halves lose more (round `painfix` in the log). The fix lowered the backtest loss (-$99.76 to -$68.77 per contract, 40-run average) because more held losers came back, while the forward average barely moved (-$158.62 to -$154.20). The re-tuned agent's results before the fix are kept in [`reports/before_painfix/`](reports/before_painfix/).

**Second re-tune (December 28, 2026).** That left the backtest short of the $100 target, so the agent was re-tuned a second time, again on the backtest only. With `--full` the script also scores the whole backtest as one account, the way the official numbers are computed, and still keeps a change only if both halves lose more. It tried 45 more settings in 5 rounds on fresh seeds (rounds `retune2-*` in the log) and kept three: fear now pulls the pain point down to exactly 2x at its peak (`pain_fear_pull`), the initial stop is 0.17x the day's typical range (`stop_datr`), and winners are cut once the profit reaches +0.15R (`cut_min_r`). Break-even exits, smaller targets, fewer adds, a third planned trade a day and more same-direction revenge trades were tried and dropped, because each made at least one half lose less. The backtest loss grew from -$68.77 to -$110.49 per contract (40-run average), but the forward average went the other way (-$154.20 to -$130.30). The pain-fixed agent's results are kept in [`reports/before_retune2/`](reports/before_retune2/).

| Setting | First version | Final agent |
|---|---|---|
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET (first re-tune) |
| Initial stop | 0.15x the day's typical range (9.7 points on average) | 0.17x (10.3 points on average), still 7-12 points (0.20x after the first re-tune) |
| Base chance of dragging the stop when price touches it | 0.45 | 0.70 (first re-tune) |
| Tendency to average down into a loser | 0.60 | 1.00 (first re-tune) |
| Pain point (loss at which it dumps the trade) | 1.8-3.4x the planned loss, lower when afraid (down to about 1.2x) | 2.0-3.4x, never below 2x (fix); exactly 2x at peak fear (second re-tune) |
| Cuts winners once the open profit reaches | +0.25R | +0.15R (second re-tune) |
| Simulated account | $50,000 | $100,000, so no run goes below zero; drawdown stress still peaks at $7,500 |

The forward window was run after the first version, after the first re-tune, after the fix and after the second re-tune (four times), so it is not fully blind; the tuning itself used only backtest data. On the 3.5 years never used to build or tune the agent, the final agent makes +$3.62 per contract against -$8.53 for the first version, so its losses come from the recent markets it was built and tuned on. The first version's results are kept in [`reports/before_retune/`](reports/before_retune/). Rerun on the first submission's dates, the agent as first submitted reproduces all 1,371 of its trades on the new data exactly (`reports/regression_check.json`).

Exports for Serac are in `reports/serac_submission/` (stats summary, equity curves, trade logs with real contract prices, daily P&L, all 40 runs, the seven-year table, the re-tuning log, the report and the write-up). `python scripts/make_submission.py` rebuilds them.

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
| Lets losers run | drags its stop the moment price touches it, sometimes pulls it, averages down, holds losers overnight, dumps the trade at its pain point |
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
  try_sample.py     quick demo on made-up prices, no data needed
  retune.py         re-tuning harness (backtest only)       check_degraded.py trades on Databento's degraded days
dashboard/       single-page dashboard (vendored lightweight-charts, Apache-2.0)
reports/         results.json, trade CSVs, figures, REPORT, video, retune_log.csv,
                 before_retune/ (first version), before_painfix/, before_retune2/ (earlier versions)
tests/           unit + integration tests (pytest)
```

## Try it without market data

The market data is licensed and isn't in this repo, but you can watch the agent trade made-up prices in a few seconds:

```bash
git clone https://github.com/faustothiago213/tilt-trader
cd tilt-trader
pip install -r requirements.txt
python scripts/try_sample.py
```

It prints the trader's thoughts, how often each habit fired, and how it compares with its disciplined twin. The prices are a random walk, so this shows how the agent behaves, not how it performs. The dials to play with are in `src/trader/config.py`.

## Run it

These steps reproduce the results above and need Serac's data file.

```bash
pip install -r requirements.txt
python scripts/build_data.py --dbn path/to/glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/calibrate.py             # official seed, backtest only
python scripts/run_all.py               # backtest + forward + 40 runs + ablation
python scripts/run_history.py           # every six-month period of the 7 years
python scripts/check_degraded.py        # no trades on Databento's degraded days
python scripts/make_report.py
python -m pytest -q tests
```

The settings in `src/trader/config.py` are the final ones (re-tuned twice); `scripts/retune.py` is the harness that tuned them (backtest only).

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

## Contributing

Bug reports, questions and pull requests are welcome: [open an issue](https://github.com/faustothiago213/tilt-trader/issues). Please run `python -m pytest -q tests` before sending a pull request. The tests that need the licensed data are skipped if you don't have it.

## License

The code is under the [MIT License](LICENSE). The license doesn't cover the ES market data, which belongs to its providers and isn't included. The dashboard's copy of lightweight-charts keeps its own [Apache-2.0 license](dashboard/vendor/LICENSE).
