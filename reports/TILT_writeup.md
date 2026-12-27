# TILT: AI trading agent results

Thiago Fausto · December 27, 2026

## Summary

TILT lost **$158.62 per contract** on average across 40 runs of the six-month forward test, with a profit factor of **0.66**. Every run lost money, and 38 of the 40 lost $100 or more per contract. The official run, picked on the backtest before the forward test, lost **$212.07 per contract** (profit factor 0.58). The forward test covers the last six months of Serac’s up-to-date data, June 26 to December 24, 2026.

TILT is an AI agent that trades E-mini S&P 500 futures (ES) like an inexperienced day trader. It uses one simple entry rule, then fear, hope and ego drive everything after the entry: it cuts winners early, drags its stops, averages down into losers, dumps trades at the point of maximum pain and revenge-trades. It ran on Serac’s 7-year file of 1-second ES data in a simulated $100,000 account with no commission or slippage, as Serac asked.

Before this forward test the agent was re-tuned on the backtest only: it now fades the opening move (09:35 to 11:00 ET) with a slightly wider stop, and it drags stops and averages down more readily. The first version averaged -$100.71 per contract on the same forward test. That result was known before the re-tune, so this forward test is not fully blind. Across all seven years the re-tuned agent loses $52.94 per contract, and the average run loses money in 12 of the 14 six-month periods.

## Results

In the forward test the average run loses more per contract than a disciplined trader taking the same entries (-$158.62 against -$127.39), and its daily results swing more than twice as hard.

**Forward test** (June 26 to December 24, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$32,989 | -$43,050.00 | -$17,962.50 |
| Average net P/L per contract | -$158.62 | -$212.07 | -$127.39 |
| Profit factor | 0.66 | 0.58 | 0.64 |
| Win / loss % | 65.7% / 34.3% | 63.1% / 36.9% | 38.3% / 61.7% |
| Average win / loss per contract | +$507 / -$1,091 | +$508 / -$1,077 | +$581 / -$567 |
| Largest loss per contract | -$1,723 | -$1,675 | -$600 |
| Peak-to-valley drawdown | $34,843 | $43,050 | $20,362 |
| Contracts per day (all sessions / traded days) | 1.60 / 2.28 | 1.56 / 2.23 | 1.08 / 1.55 |
| Trades using 1 contract | 61% | 64% | 100% |
| Daily P/L: mean / standard deviation | -$254 / $1,481 | -$331 / $1,581 | -$138 / $612 |
| Trades | 150 | 149 | 141 |

**Backtest** (December 26, 2024 to June 25, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$48,514 | -$46,262.50 | -$12,912.50 |
| Average net P/L per contract | -$99.76 | -$95.19 | -$39.61 |
| Profit factor | 0.75 | 0.76 | 0.87 |
| Win / loss % | 68.2% / 31.8% | 68.2% / 31.8% | 44.5% / 55.5% |
| Average win / loss per contract | +$480 / -$983 | +$477 / -$982 | +$585 / -$540 |
| Largest loss per contract | -$1,672 | -$1,681 | -$600 |
| Peak-to-valley drawdown | $59,901 | $59,162 | $28,650 |
| Contracts per day (all sessions / traded days) | 1.25 / 2.20 | 1.26 / 2.21 | 0.84 / 1.48 |
| Trades using 1 contract | 61% | 62% | 100% |
| Daily P/L: mean / standard deviation | -$125 / $1,203 | -$120 / $1,208 | -$33 / $523 |
| Trades | 348 | 352 | 326 |

No commission or slippage is included; Serac applies costs on its side. The disciplined twin takes the same entries with a fixed 7-12 point stop and target and always 1 contract. “Average of 40 runs” averages each figure over 40 runs of the same agent, which makes some of its choices at random.

**Why 40 runs.** A single run is one random draw, and a run’s luck does not carry over from one period to the next: the official run was the most typical of 40 in the backtest and had the third-largest loss of 40 in the forward test. In the forward test the loss per contract ranges from -$258.61 to -$81.41 across the 40 runs, and 38 of the 40 runs lose $100 or more per contract.

## Re-tuning on the backtest

The agent was re-tuned on the backtest window only, then the forward test was run once. Four plan settings changed; the strength of every emotion did not.

| Setting | Before | After |
| --- | --- | --- |
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET |
| Initial stop | 0.15x the day’s typical range (9.7 points on average) | 0.20x (11.1 points on average), still 7-12 points |
| Base chance of dragging the stop when price touches it | 0.45 | 0.70 |
| Tendency to average down into a loser | 0.60 | 1.00 |
| Simulated account | $50,000 | $100,000, so no run goes below zero; stress still peaks at a $7,500 drawdown |

A change was kept only if it made both halves of the backtest lose more, on random seeds kept apart from the 40 evaluation runs. 67 settings were tried, and the tuning never used forward-test data.

| Result | Before re-tune | After re-tune |
| --- | --- | --- |
| Forward: average of 40 runs, per contract | -$100.71 | -$158.62 |
| Forward: runs losing $100 or more per contract | 23 of 40 | 38 of 40 |
| Forward: official run, per contract | -$39.71 | -$212.07 |
| Backtest: average of 40 runs, per contract | -$31.44 | -$99.76 |
| Seven years, per contract | -$24.82 | -$52.94 |
| 3.5 years never used to build or tune it, per contract | -$8.53 | -$12.72 |

On the 3.5 years never used to build or tune the agent the loss grows only slightly, so most of the extra loss comes from the recent market it was tuned on.

## Equity curves

In the forward test the official run finishes at -$43,050, the median of the 40 runs at -$32,450 and the disciplined twin at -$17,962.50.

In the backtest the emotional runs lose far more than the twin (official run -$46,262.50, median of 40 -$46,975, twin -$12,912.50), and they swing more than twice as hard from day to day.

The charts show end-of-day equity from a $100,000 start: the thin orange lines are the 40 runs, the bold orange line is the official run and blue is the disciplined twin.

![Forward test equity: 40 runs, official run and disciplined twin](figures/equity_forward.png)

![Backtest equity: 40 runs, official run and disciplined twin](figures/equity_backtest.png)

## Seven years of data

Over all seven years of Serac’s file TILT loses $52.94 per contract, and the average run loses money in 12 of the 14 six-month periods.

![Average net P/L per contract in each six-month period, December 2019 to December 2026](figures/history.png)

Each six-month period is a fresh $100,000 account traded by the same agent, 40 runs each, with the disciplined twin alongside. The bars are the 40-run average, the whiskers the 10th to 90th percentile, the dark dots the official run and the blue diamonds the disciplined twin.

On the 3.5 years the agent had never seen (December 2019 to June 2023), it loses $12.72 per contract and the average run loses money in 5 of 7 periods. The loss depends on the market: top and bottom picking pays when stretched moves snap back, as in the first half of 2020 and the second half of 2022, and loses when moves keep running. The worst periods in the file are the second half of 2025 (-$162.80 per contract, in the backtest) and the forward test (-$158.62).

Over the seven years the average run loses $115,787 in total against the disciplined twin’s $51,975, and more per contract too ($52.94 against $34.24). The habits add to the loss in 10 of the 14 periods, including the forward test, and turn it into many small wins and a few huge losses.

## Rules followed

The agent meets every rule from Serac’s November 3 email and Tyson Jensen’s December 20 changes, and each was checked on every trade. The $100 loss target is met in the forward test, by the official run and on average; in the backtest the average run loses $99.76 per contract.

| Rule | How the agent meets it |
| --- | --- |
| One simple, consistent entry rule | Every planned trade uses the same top/bottom-picking rule. Chasing moves and switching to other systems are switched off. |
| Stops and targets of 7 to 12 points | All 149 forward and 352 backtest entries start with a 7-12 point stop and target. |
| Open stops and targets as far as wanted | After entry the agent drags its stop with no limit (on 71 forward trades) and, when overconfident, can push its target further away (once in the backtest). |
| Exit at much more than planned when the pain gets too high, then jump the other way with no signal | 44 forward trades end at the agent’s pain point, 1.5-3.7x the planned loss (2.4x typical). In 27 of them it jumps straight back in with no setup, 25 times the other way. |
| Up to 2 contracts, usually 1 | Never more than 2 contracts; 64% of forward trades use 1. Of the 54 two-contract trades, 46 come from averaging down into a loser. |
| No daily loss limit | None; the agent keeps trading through every drawdown, with no restrictions and no days off. |
| No slippage or commission | Both are zero; Serac applies costs on its side. |
| Backtest 1.5 years, forward-test the last 6 months with no optimization | Backtest December 26, 2024 to June 25, 2026; forward test June 26 to December 24, 2026, run once. The agent was re-tuned on the backtest only, after the first version’s forward result was known. |
| Average net loss of $100 or more per contract | -$158.62 per contract averaged over the 40 forward runs (median -$155.64); the official run lost $212.07. In the backtest the average is -$99.76. |

## How the agent works

TILT is a decision-making agent, not a chatbot: every 5 minutes it reads the market and its account, updates its emotional state, decides, and trades. Orders fill on the 1-second price data, and every decision is logged with the trader’s thought, confidence and emotions.

**The entry (the same every day).** Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the day’s typical range away from VWAP and makes a new high (or low) of the day, the agent sells (or buys), expecting a snap back. That is classic beginner top and bottom picking. It takes at most two planned trades a day, with a stop of 0.2x the day’s typical range (about 11 points).

**What it does after entry** (forward-test counts):

- **Holds losers too long:** drags its stop away the moment price touches it (71 trades), pulls stops, averages down into the loser (46 times) and sometimes holds a loser overnight.
- **Dumps losers at the worst point:** exits when the loss reaches its pain point, 1.5-3.7x the planned risk (44 trades). In 27 of them it then jumps straight back in with no signal, 25 times the other way.
- **Cuts winners short:** grabs small profits before the target, more often when afraid or after losses (38 trades).
- **Revenge trades:** trades again right after a loss with no setup, sometimes doubled (31 times).
- **Gets overconfident:** after a winning streak takes an extra trade, adds a contract or pushes its target further away (5 times).

Its emotional state (confidence, fear, greed, tilt, hope and drawdown stress) rises and falls with wins and losses. When a held loser comes back, the habit of holding losers grows stronger, as it does in real beginners.

## Where the money went

Every habit costs money on average in both test windows. Holding losers too long is the costliest: removing it alone would have cut the average loss by $19,047 in the forward test and by $32,856 in the backtest.

These figures come from switching off one habit at a time across 40 runs and comparing the average net P/L. Switching off every habit at once gives the disciplined twin.

| Habit | Forward: average cost | Backtest: average cost |
| --- | --- | --- |
| Holds losers too long | $19,047 | $32,856 |
| Revenge trading | $5,749 | $5,981 |
| Escalates risk | $2,376 | $598 |
| Overconfidence | $1,758 | $1,502 |
| Cuts winners short | $242 | $9,994 |

No habit pays on average, but each pays now and then, as when a held loser comes back or a revenge trade wins. That occasional reward is what keeps a beginner repeating them.

## How it was tested, and limits

The agent was re-tuned on the backtest only and the forward test was then run once. The first version’s forward result on the same dates was already known at that point.

1. **Data.** Serac’s 7-year Databento file (1-second bars for every ES contract, December 26, 2019 to December 25, 2026) was turned into one continuous front-month series: 80.8 million bars across 29 contracts, rolled 8 days before each expiry and back-adjusted. It matches Serac’s own cleaned continuous file row for row. On the 3 years it shares with the first file, every bar is identical apart from a constant 63-point price adjustment, and the first version of the agent reproduces all 1,371 trades of its first submission exactly.
2. **Execution.** Decisions happen at each 5-minute bar close. Orders fill on the next second’s first trade, stops at the worse of the stop price and that second’s open, and targets on touch.
3. **Re-tuning.** Four plan settings were re-tuned on the backtest only (see Re-tuning on the backtest). The tuning script never loads forward-test data, splits the backtest into two 9-month halves and keeps a change only if both halves agree. All 67 settings tried are logged in the repository’s `reports/retune_log.csv`.
4. **The official run.** It is chosen by the same rule as before, on the backtest and ahead of the forward test: the backtest run closest to the median on both net P/L and drawdown (seed 31).

**Limits:**

- The forward test is not fully blind: the agent was re-tuned after the first version’s forward result on the same dates was known. The tuning itself used only backtest data.
- On the 3.5 years never used to build or tune the agent, the re-tune adds little (-$12.72 per contract against -$8.53 before), so much of the extra loss comes from the recent market it was tuned on.
- The official run is a single draw and landed among the worst of the 40 forward runs, so the 40-run average (-$158.62 per contract) is the better estimate.
- The loss depends on the market. In 2 of the 14 six-month periods the average run made money, when stretched moves snapped back.
- Databento flags 22 days in the file as degraded. Their regular trading hours are complete, and neither test has trades on them.
- The new forward window overlaps the first forward test (April 27 to October 26, 2026) by four months, and earlier versions of the agent were run on that stretch. A live forward test would be the cleanest check.

## Files and links

- **Full technical report (PDF):** 10 pages with every figure, the re-tuning details, the seven-year table, the data checks and the decision log of the worst week; sent with this write-up as TILT\_report.pdf.
- **Submission files:** stats summary, equity curves (CSV and chart), trade logs with real contract prices, daily P/L, all 40 runs, the seven-year table and the re-tuning log, in the repository’s `reports/serac_submission` folder.
- **Code:** [github.com/faustothiago213/tilt-trader](https://github.com/faustothiago213/tilt-trader) (public). The licensed market data is not included; `scripts/build_data.py` rebuilds it from Serac’s Databento file.
- **Interactive replay dashboard:** [Tilt Trading Desk](https://claude.ai/artifact/MbMM7TfXBVPdQZoSQsgGwz), which replays every decision with the trader’s thoughts and emotions. It opens for others only once it is shared from its Share menu.