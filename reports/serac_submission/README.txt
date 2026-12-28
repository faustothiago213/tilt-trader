TILT - AI trading agent results (Serac challenge)

Data: Serac's 7-year Databento ES file (1-second bars, Dec 26, 2019 - Dec 24, 2026). Simulated $100,000 account.
No commission or slippage.
Backtest 2024-12-26 to 2026-06-25; forward test 2026-06-26 to 2026-12-24 (the last 6 months).
The agent was re-tuned on the backtest only (Dec 27, 2026). On Dec 28 its pain point was fixed to match
Serac's rule (a pain exit never loses less than double the planned loss), and it was then re-tuned a second
time on the backtest only. The forward window had been run before each change, so it is not fully blind
(see the write-up).

TILT_writeup.pdf                  the write-up (start here)
TILT_report.pdf                   full report with every chart and the decision log of the worst week
stats_summary.csv                 all metrics: official run, average of 40 runs, disciplined twin, for both periods
trades_<period>.csv               every trade of the official run (real traded prices, plus the back-adjusted prices the P/L uses)
equity_curve_<period>.csv/.png    equity every 5 minutes (official run and twin); the chart also shows the 40 runs
daily_pnl_<period>.csv            P/L, equity, trades and contracts per day
forty_runs_<period>.csv           every metric for each of the 40 runs of the same agent
seven_years_by_six_months.csv/.png  the same agent in every six-month period of the 7 years (fresh $100,000 account each)
retune_log.csv                    every setting tried in both re-tunes and after the pain-point fix (backtest only; forward data never used)
