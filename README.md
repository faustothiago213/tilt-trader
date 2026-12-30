# TILT: an AI trader that makes human mistakes

An agent that day-trades E-mini S&P 500 futures (ES) the way a young, inexperienced trader does. It has one simple, consistent entry rule, and then fear, hope and ego take over everything that happens after the entry. It learns those habits from its own trades, the way a beginner does: nobody sets how often it drags a stop or grabs a small profit. It runs on the provided 1-second ES data, trades a simulated $100,000 account, explains every decision in its own voice, and measures what each mistake cost.

* **Report:** [`reports/REPORT.pdf`](reports/REPORT.pdf) (also [`REPORT.md`](reports/REPORT.md)); manager write-up: [`reports/TILT_writeup.pdf`](reports/TILT_writeup.pdf)
* **Demo video:** [`reports/video/demo.mp4`](reports/video/demo.mp4) (2 minutes)
* **Dashboard:** [`dashboard/index.html`](dashboard/index.html): replay of the backtest and forward test, or live over WebSocket. Its replay data isn't in this public repo (it's built from licensed ES data): run the steps under [Run it](#run-it) to rebuild `dashboard/data/` first.

## Results

Data: Serac's 7-year Databento file of 1-second ES bars (every contract, December 26, 2019 to December 25, 2026). [`scripts/build_data.py`](scripts/build_data.py) turns it into one continuous front-month series, rolled 8 days before each expiry and back-adjusted, and checks it row by row against Serac's cleaned continuous file.

Rules (Serac's Nov 3 email plus Tyson's Dec 20 changes): one consistent entry rule; every trade starts with a 7-12 point stop and target, which the trader can then drag as far as it likes; when the pain gets too high it dumps the trade at double, triple or more the planned loss (never less than double); up to 2 contracts, usually 1; no daily loss limit; no slippage or commission (Serac applies costs on their side); a 1.5-year backtest (2024-12-26 to 2026-06-25), then the last 6 months (2026-06-26 to 2026-12-24), with no tuning on it.

Entry: top and bottom picking in the morning (fade a stretched new high or low of the day between 09:35 and 11:00 ET), with a stop of 0.17x the day's typical range (about 10 points, always within 7-12).

| Period | Agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Trades with 1 contract | Contracts per session |
|---|---|---|---|---|---|---|---|---|
| **Forward test** (2026-06-26 to 2026-12-24) | Emotional trader, average of 40 runs | **-$21,612** | **-$127.60** | **0.67** | 69.1% | $24,548 | 90% | 1.31 |
|  | Emotional trader, official run (seed 0) | -$21,950 | -$133.84 | 0.66 | 68.0% | $25,412.50 | 93% | 1.26 |
|  | Same 40 runs, learning frozen at the end of the backtest | -$22,898 | -$129.85 | 0.67 | 69.3% | $25,711 | 84% | 1.36 |
|  | Disciplined twin | -$14,537.50 | -$101.66 | 0.68 | 39.2% | $16,937.50 | 100% | 1.10 |
| Backtest (2024-12-26 to 2026-06-25) | Emotional trader, average of 40 runs | -$44,741 | -$111.35 | 0.67 | 69.1% | $50,262 | 91% | 1.04 |
|  | Emotional trader, official run (seed 0) | -$43,787.50 | -$103.52 | 0.68 | 68.5% | $49,187.50 | 92% | 1.09 |
|  | Disciplined twin | -$16,400 | -$49.10 | 0.83 | 41.6% | $29,412.50 | 100% | 0.86 |

All 40 forward runs lose money: the loss per contract ranges from -$232.21 to -$47.09 (median -$132.95), and 29 of the 40 runs lose $100 or more per contract. The official seed was picked from the backtest only, as its most typical run, before the forward run; in the forward test it sits in the middle (19 of the other 39 runs lost more per contract), but the 40-run average is the better estimate. The official run's largest loss is -$1,775 per contract in the forward test and -$1,800 in the backtest: both times it dragged its stop twice and got out at about 3x the planned loss.

Seven years: the same agent also traded every six-month period of the file, each as a fresh $100,000 account with 40 runs, starting from what each run had learned by the end of the backtest. It loses $39.09 per contract overall (-$33.19 starting each period from scratch; the disciplined twin -$26.79), and the average run loses money in 11 of the 14 periods. On the 3.5 years never used to build or tune it, it makes +$2.52 per contract. The loss depends on the market: fading pays when stretched moves snap back. See section 5 of the report and `reports/history.json`.

**How it learns (December 30, 2026).** Earlier versions gave each habit a chance set by hand. Now each run starts the backtest as a beginner with no experience and learns how often to give in to each habit from its own trades ([`src/trader/learner.py`](src/trader/learner.py)). At each decision it weighs the plan against the habit, using what experience taught it, its mood and a constant pull of the written plan. Afterwards it plays out the road not taken on the 1-second tape and feels the difference the way people do: losses weigh 2.25x as much as gains (prospect theory), a result felt later counts 0.55x one felt now (present bias), and it learns twice as fast from results that agree with its choice (confirmation bias). A lesson is applied only once the tape has passed the moment its result is known, so it never learns from the future (tested). By the forward test it drags its stop on 95% of its chances but averages down on only 5%, because the extra contract hurt.

How it learns was tuned on the backtest only with [`scripts/tune_learning.py`](scripts/tune_learning.py): 329 settings and 9,256 backtest runs on tuning seeds 1000-1199, kept apart from the 40 evaluation seeds, all logged in [`reports/tune_learning_log.csv`](reports/tune_learning_log.csv). The prospect-theory numbers and the learning rates are the published ones and were not tuned. The forward test was then run once, with each run's learned state carried over from the backtest and learning switched on; with learning frozen at the end of the backtest instead, the same 40 runs lose -$129.85 per contract.

**Earlier versions.** The plan and the pain point come from the rules-based version, tuned on the same backtest with [`scripts/retune.py`](scripts/retune.py) (every setting tried is in [`reports/retune_log.csv`](reports/retune_log.csv)). It was re-tuned twice (December 27 and 28), and its pain point was fixed so a pain exit never loses less than double the planned loss, as Serac's email asks (`pain_min_r` in [`src/trader/config.py`](src/trader/config.py)).

| Version | Forward: 40-run average per contract | Backtest: 40-run average per contract | Seven years | 3.5 years never used |
|---|---|---|---|---|
| First version (Dec 26) | -$100.71 | -$31.44 | -$24.82 | -$8.53 |
| Final rules version (Dec 28) | -$130.30 | -$110.49 | -$46.78 | +$3.62 |
| Learning version (Dec 30) | -$127.60 | -$111.35 | -$39.09 | +$2.52 |

The forward window was run once per version (five times in all, counting the two re-tunes and the pain-point fix), so it is not fully blind; the tuning itself used only backtest data. After the learning version's forward run the pipeline was run twice more, only to add counts to the output, and every trade came out identical. Earlier results are kept in [`reports/before_retune/`](reports/before_retune/) (first version), [`before_painfix/`](reports/before_painfix/), [`before_retune2/`](reports/before_retune2/) and [`before_learning/`](reports/before_learning/) (final rules version). As a data check, the agent as first submitted reproduced all 1,371 of its trades on the new data exactly (`reports/regression_check.json`).

Exports for Serac are in `reports/serac_submission/` (stats summary, equity curves, trade logs with real contract prices, daily P&L, all 40 runs, the 40 forward runs with learning frozen, the learning curves, the seven-year table, both tuning logs, the report and the write-up). `python scripts/make_submission.py` rebuilds them.

## How it works

```
1-second ES tape ──► 5-min bars + indicators ──► Agent (every bar close)
                                                  ├─ Perceive: price, VWAP, opening range, trend, volatility, account
                                                  ├─ Feel:     confidence, fear, greed/FOMO, tilt, hope, stress
                                                  ├─ Decide:   plan signal ⊕ habit choices (learned value + mood - pull of the plan) ⊕ 2-contract limit
                                                  ├─ Act:      market / stop orders ─► simulated broker (1-second fills; slippage and fees set to zero)
                                                  ├─ Learn:    play out the road not taken on the tape, feel the difference (prospect theory,
                                                  │            present bias, confirmation bias), update the habit once the result is known
                                                  └─ Explain:  thought + confidence + emotions + bias tags + lessons ─► event log ─► dashboard
```

| Bias | What the agent does |
|---|---|
| Lets losers run | drags its stop the moment price touches it, sometimes pulls it, averages down, holds losers overnight, dumps the trade at its pain point |
| Cuts winners short | grabs profits early, driven by fear and recent losses |
| Chases the market | off (Serac wants one consistent entry signal) |
| Revenge trades | re-enters right after a loss with no setup; after a pain exit it usually goes the other way |
| Overconfidence | after a winning streak: a second contract, an extra trade, a target pushed further away |
| Abandons strategy | off (Serac wants one consistent entry signal) |
| Escalates risk | doubles up when red on the day and deep in a drawdown |

How often it gives in to each habit is learned, not set: `LearnConfig` in `src/trader/config.py` holds how it learns. `BiasConfig` switches each habit on or off (the ablation switches one off at a time); `BiasConfig.disciplined()` is the twin, with every habit off and nothing to learn.

## Repository layout

```
src/trader/
  data.py        processed data -> 5-min bars, indicators, 1s arrays (memory-mapped)
  execution.py   1-second order execution (stops, gaps, slippage, trade-through limits)
  broker.py      simulated futures account + positions
  psyche.py      emotional state dynamics
  engine.py      the agent: perception, biases, decisions, attribution, event log
  learner.py     how it learns its habits: felt value, confirmation-biased updates, lessons from the road not taken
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
  tune_learning.py  how-it-learns tuning (backtest only)    retune.py     plan tuning of the rules version (backtest only)
  check_degraded.py trades on Databento's degraded days     try_sample.py quick demo on made-up prices, no data needed
dashboard/       single-page dashboard (vendored lightweight-charts, Apache-2.0)
reports/         results.json, trade CSVs, figures, REPORT, video, learned_states.json, learning_curves.csv,
                 tune_learning_log.csv, retune_log.csv,
                 before_retune/ (first version), before_painfix/, before_retune2/, before_learning/ (earlier versions)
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

It prints the trader's thoughts, how often each habit fired, and how it compares with its disciplined twin. The prices are a random walk, so this shows how the agent behaves, not how it performs. The settings to play with, including how it learns (`LearnConfig`), are in `src/trader/config.py`.

## Run it

These steps reproduce the results above and need Serac's data file.

```bash
pip install -r requirements.txt
python scripts/build_data.py --dbn path/to/glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/calibrate.py             # official seed, backtest only
python scripts/run_all.py               # backtest, then forward with what it learned + 40 runs + learning frozen + ablation
python scripts/run_history.py           # every six-month period of the 7 years
python scripts/check_degraded.py        # no trades on Databento's degraded days
python scripts/make_report.py
python -m pytest -q tests
```

The settings in `src/trader/config.py` are the final ones: the plan from the rules version (`scripts/retune.py`) and how it learns (`scripts/tune_learning.py`), both tuned on the backtest only.

Live demo (open http://localhost:8000). The trader starts from what the official seed learned in the backtest, as in the forward test (`--beginner` starts it with no experience):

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
