# TILT: AI trading agent results

Thiago Fausto · December 27, 2026

## Summary

TILT lost **$100.71 per contract** on average across 40 runs of the six-month forward test, with a profit factor of **0.74**; every run lost money. The official run, picked on the backtest before the forward test, was the mildest of the 40: **-$39.71 per contract**, profit factor 0.89. The forward test covers the last six months of Serac’s up-to-date data, June 26 to December 24, 2026.

TILT is an AI agent that trades E-mini S&P 500 futures (ES) like an inexperienced day trader. It uses one simple entry rule, then fear, hope and ego drive everything after the entry: it cuts winners early, drags its stops, averages down into losers, dumps trades at the point of maximum pain and revenge-trades. It ran on Serac’s 7-year file of 1-second ES data in a simulated $50,000 account with no commission or slippage, as Serac asked.

Nothing was re-tuned for the new data: the agent is the same one built on Serac’s first 3-year file, and the forward test was run once. Across all seven years it lost $24.82 per contract, and the average run lost money in 10 of the 14 six-month periods.

## Results

In the forward test the average run loses more per contract than a disciplined trader taking the same entries (-$100.71 against -$87.83), and its daily results swing more than twice as hard.

**Forward test** (June 26 to December 24, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$29,384 | -$11,237.50 | -$16,512.50 |
| Average net P/L per contract | -$100.71 | -$39.71 | -$87.83 |
| Profit factor | 0.74 | 0.89 | 0.71 |
| Win / loss % | 66.1% / 33.9% | 66.7% / 33.3% | 39.4% / 60.6% |
| Average win / loss per contract | +$447 / -$935 | +$482 / -$906 | +$538 / -$494 |
| Largest loss per contract | -$1,648 | -$1,675 | -$613 |
| Peak-to-valley drawdown | $32,821 | $19,450 | $17,100 |
| Contracts per day (all sessions / traded days) | 2.23 / 2.76 | 2.18 / 2.70 | 1.45 / 1.79 |
| Trades using 1 contract | 68% | 69% | 100% |
| Daily P/L: mean / standard deviation | -$226 / $1,532 | -$86 / $1,352 | -$127 / $667 |
| Trades | 220 | 216 | 188 |

**Backtest** (December 26, 2024 to June 25, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$21,341 | -$23,837.50 | -$25,462.50 |
| Average net P/L per contract | -$31.44 | -$34.55 | -$56.08 |
| Profit factor | 0.90 | 0.89 | 0.80 |
| Win / loss % | 69.6% / 30.4% | 68.1% / 31.9% | 40.5% / 59.5% |
| Average win / loss per contract | +$430 / -$844 | +$430 / -$807 | +$537 / -$460 |
| Largest loss per contract | -$1,680 | -$1,625 | -$600 |
| Peak-to-valley drawdown | $42,589 | $43,725 | $39,263 |
| Contracts per day (all sessions / traded days) | 1.74 / 2.39 | 1.78 / 2.45 | 1.17 / 1.61 |
| Trades using 1 contract | 68% | 66% | 100% |
| Daily P/L: mean / standard deviation | -$55 / $1,170 | -$62 / $1,128 | -$66 / $568 |
| Trades | 513 | 517 | 454 |

No commission or slippage is included; Serac applies costs on its side. The disciplined twin takes the same entries with a fixed 7-12 point stop and target and always 1 contract. “Average of 40 runs” averages each figure over 40 runs of the same agent, which makes some of its choices at random.

**Why 40 runs.** A single run is one random draw, and a run’s luck does not carry over from one period to the next: the official run was the most typical of 40 in the backtest and the mildest of 40 in the forward test. In the forward test the loss per contract ranges from -$178.26 to -$39.71 across the 40 runs, and 58% of the runs lose $100 or more per contract.

## Equity curves

In the forward test the official run finishes at -$11,237.50, the disciplined twin at -$16,512.50 and the median of the 40 runs at -$29,881.25.

In the backtest the three finish close together (official run -$23,837.50, twin -$25,462.50, median -$21,843.75), but the emotional runs swing about twice as hard from day to day.

The charts show end-of-day equity from a $50,000 start: the thin orange lines are the 40 runs, the bold orange line is the official run and blue is the disciplined twin.

![Forward test equity: 40 runs, official run and disciplined twin](figures/equity_forward.png)

![Backtest equity: 40 runs, official run and disciplined twin](figures/equity_backtest.png)

## Seven years of data

Over all seven years of Serac’s file TILT loses $24.82 per contract, and the average run loses money in 10 of the 14 six-month periods.

![Average net P/L per contract in each six-month period, December 2019 to December 2026](figures/history.png)

Each six-month period is a fresh $50,000 account traded by the same agent, 40 runs each, with the disciplined twin alongside. The bars are the 40-run average, the whiskers the 10th to 90th percentile, the dark dots the official run and the blue diamonds the disciplined twin.

On the 3.5 years the agent had never seen (December 2019 to June 2023), it loses $8.53 per contract and the average run loses money in 4 of 7 periods. The loss depends on the market: top and bottom picking pays when stretched moves snap back, as in 2020, the second half of 2022 and the first half of 2026, and loses when moves keep running. The forward test is the agent’s worst period in the file.

Over the seven years the average run loses $76,284 in total against the disciplined twin’s $69,762. It spreads that loss over more contracts, so per contract the twin loses more ($33.09). The habits add to the loss in 8 of the 14 periods, including the forward test, and turn it into many small wins and a few huge losses.

## Rules followed

The agent meets every rule from Serac’s November 3 email and Tyson Jensen’s December 20 changes, and each was checked on every trade. The $100 loss target is met on average across the 40 runs, not by the official run alone.

| Rule | How the agent meets it |
| --- | --- |
| One simple, consistent entry rule | Every planned trade uses the same top/bottom-picking rule. Chasing moves and switching to other systems are switched off. |
| Stops and targets of 7 to 12 points | All 216 forward and 517 backtest entries start with a 7-12 point stop and target. |
| Open stops and targets as far as wanted | After entry the agent drags its stop with no limit (on 94 forward trades) and sometimes pushes its target further away. |
| Exit at much more than planned when the pain gets too high, then jump the other way with no signal | 53 forward trades end at the agent’s pain point, 1.5-3.5x the planned loss (2.3x typical). In 27 of them it jumps straight back in with no setup, 22 times the other way. |
| Up to 2 contracts, usually 1 | Never more than 2 contracts; 69% of forward trades use 1. Of the 67 two-contract trades, 49 come from averaging down into a loser. |
| No daily loss limit | None; the agent keeps trading through every drawdown, with no restrictions and no days off. |
| No slippage or commission | Both are zero; Serac applies costs on its side. |
| Backtest 1.5 years, forward-test the last 6 months with no optimization | Backtest December 26, 2024 to June 25, 2026; forward test June 26 to December 24, 2026, run once with the agent unchanged. |
| Average net loss of $100 or more per contract | -$100.71 per contract averaged over the 40 forward runs (median -$100.97). The official run, the mildest of the 40, lost $39.71. |

## How the agent works

TILT is a decision-making agent, not a chatbot: every 5 minutes it reads the market and its account, updates its emotional state, decides, and trades. Orders fill on the 1-second price data, and every decision is logged with the trader’s thought, confidence and emotions.

**The entry (the same every day).** Between 09:45 and 12:00 ET, when price is stretched more than 0.2x the day’s typical range away from VWAP and makes a new high (or low) of the day, the agent sells (or buys), expecting a snap back. That is classic beginner top and bottom picking. It takes at most two planned trades a day.

**What it does after entry** (forward-test counts):

- **Holds losers too long:** drags its stop away the moment price touches it (94 trades), pulls stops, averages down into the loser (49 times) and sometimes holds a loser overnight.
- **Dumps losers at the worst point:** exits when the loss reaches its pain point, 1.5-3.5x the planned risk (53 trades). About half the time it then jumps straight back in with no signal, usually the other way.
- **Cuts winners short:** grabs small profits before the target, more often when afraid or after losses (53 trades).
- **Revenge trades:** trades again right after a loss with no setup, sometimes doubled (34 times).
- **Gets overconfident:** after a winning streak takes an extra trade, adds a contract or pushes its target further away (22 times).

Its emotional state (confidence, fear, greed, tilt, hope and drawdown stress) rises and falls with wins and losses. When a held loser comes back, the habit of holding losers grows stronger, as it does in real beginners.

## Where the money went

Holding losers too long is the costliest habit in the forward test: removing it alone would have cut the forward loss by $15,142 on average. In the backtest the costliest habit was cutting winners short ($7,910).

These figures come from switching off one habit at a time across 40 runs and comparing the average net P/L. Switching off every habit at once gives the disciplined twin.

| Habit | Forward: average cost | Backtest: average cost |
| --- | --- | --- |
| Holds losers too long | $15,142 | $5,078 |
| Revenge trading | $3,455 | saved $1,642 |
| Overconfidence | $1,825 | $6 |
| Escalates risk | $878 | saved $3,414 |
| Cuts winners short | saved $4,469 | $7,910 |

Some habits pay off in some periods: cutting winners short saved money in the forward test, and revenge trading and escalating risk did in the backtest. That occasional reward is what keeps a beginner repeating them.

## How it was tested, and limits

Every setting was fixed on the first file’s backtest before any forward test, and nothing was changed for the new data.

1. **Data.** Serac’s 7-year Databento file (1-second bars for every ES contract, December 26, 2019 to December 25, 2026) was turned into one continuous front-month series: 80.8 million bars across 29 contracts, rolled 8 days before each expiry and back-adjusted. It matches Serac’s own cleaned continuous file row for row. On the 3 years it shares with the first file, every bar is identical apart from a constant 63-point price adjustment.
2. **Execution.** Decisions happen at each 5-minute bar close. Orders fill on the next second’s first trade, stops at the worse of the stop price and that second’s open, and targets on touch.
3. **No re-tuning.** The entry window, sizing and emotional settings were chosen on the first file’s backtest and left as they were. Run on the first submission’s dates, the new data reproduces all 1,371 of its trades exactly.
4. **The official run.** It is chosen by the same rule as before, ahead of the forward test: the backtest run closest to the median on both net P/L and drawdown.

**Limits:**

- The official run is a single draw and turned out to be the mildest of the 40 forward runs, so the 40-run average (-$100.71 per contract) is the better estimate.
- The loss depends on the market. In 4 of the 14 six-month periods the average run made money, mostly when stretched moves snapped back.
- Databento flags 22 days in the file as degraded. Their regular trading hours are complete; the forward test has no trades on them, and the backtest has 2.
- The new forward window overlaps the first forward test (April 27 to October 26, 2026) by four months, and earlier versions of the agent were run on that stretch. A live forward test would be the cleanest check.

## Files and links

- **Full technical report (PDF):** 9 pages with every figure, the seven-year table, the data checks and the decision log of the worst week; sent with this write-up as TILT\_report.pdf.
- **Submission files:** stats summary, equity curves (CSV and chart), trade logs with real contract prices, daily P/L, all 40 runs and the seven-year table, in the repository’s `reports/serac_submission` folder.
- **Code:** [github.com/faustothiago213/tilt-trader](https://github.com/faustothiago213/tilt-trader) (public). The licensed market data is not included; `scripts/build_data.py` rebuilds it from Serac’s Databento file.
- **Interactive replay dashboard:** [Tilt Trading Desk](https://claude.ai/artifact/MbMM7TfXBVPdQZoSQsgGwz), which replays every decision with the trader’s thoughts and emotions. It opens for others only once it is shared from its Share menu.