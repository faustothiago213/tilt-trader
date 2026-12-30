TILT - AI trading agent results (Serac challenge)

Data: Serac's 7-year Databento ES file (1-second bars, Dec 26, 2019 - Dec 24, 2026). Simulated $100,000 account.
No commission or slippage.
Backtest 2024-12-26 to 2026-06-25; forward test 2026-06-26 to 2026-12-24 (the last 6 months).
The agent learns its bad habits from its own trades: each run starts the backtest with no experience and
learns how often to give in to each habit from how its past choices felt. How it learns was tuned on the
backtest only (Dec 30, 2026); its plan and pain point come from the earlier rules-based version, also tuned
on the backtest only. The forward window had been run for the four earlier versions, so it is not fully
blind (see the write-up).

TILT_writeup.pdf                  the write-up (start here)
TILT_report.pdf                   full report with every chart and the decision log of the worst week
stats_summary.csv                 all metrics: official run, average of 40 runs, disciplined twin, for both periods
trades_<period>.csv               every trade of the official run (real traded prices, plus the back-adjusted prices the P/L uses)
equity_curve_<period>.csv/.png    equity every 5 minutes (official run and twin); the chart also shows the 40 runs
daily_pnl_<period>.csv            P/L, equity, trades and contracts per day
forty_runs_<period>.csv           every metric for each of the 40 runs of the same agent
forty_runs_forward_learning_frozen.csv  the same 40 forward runs with what they learned in the backtest frozen
learning_curves.csv/.png          chance of giving in to each habit at a calm moment, day by day
                                  (40-run average, 10th-90th percentile, official run)
seven_years_by_six_months.csv/.png  the same agent in every six-month period of the 7 years (fresh $100,000 account each)
tune_learning_log.csv             every learning setting tried (backtest only; forward data never used)
retune_log.csv                    every plan setting tried for the earlier rules-based version (backtest only)
dashboard_screenshot.png          the replay dashboard at the end of the forward test
