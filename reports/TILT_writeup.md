# TILT: AI trading agent results

Dec 28, 2026 · @Thiago

## Summary

TILT lost **$154.20 per contract** on average across 40 runs of the six-month forward test, with a profit factor of **0.69**. Every run lost money, and 35 of the 40 lost $100 or more per contract. The official run, picked on the backtest before the forward test, lost **$129.56 per contract** (profit factor 0.74). The forward test covers the last six months of Serac’s up-to-date data, June 26 to December 24, 2026.

TILT is an AI agent that trades E-mini S&P 500 futures (ES) like an inexperienced day trader. It uses one simple entry rule, then fear, hope and ego drive everything after the entry: it cuts winners early, drags its stops, averages down into losers, dumps trades at the point of maximum pain and revenge-trades. It ran on Serac’s 7-year file of 1-second ES data in a simulated $100,000 account with no commission or slippage, as Serac asked.

The agent was re-tuned on the backtest only: it now fades the opening move (09:35 to 11:00 ET) with a slightly wider stop, and it drags stops and averages down more readily. An audit against Serac’s rules then found that fear could make it dump a loser at less than double the planned loss, so its pain point now never falls below double. The forward window was also run before each change (the first version lost $100.71 per contract on it), so this forward test is not fully blind. Across all seven years the final agent loses $45.21 per contract, and the average run loses money in 12 of the 14 six-month periods.

## Results

In the forward test the average run loses more per contract than a disciplined trader taking the same entries (-$154.20 against -$127.39), and its daily results swing more than twice as hard.

**Forward test** (June 26 to December 24, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$31,494 | -$27,337.50 | -$17,962.50 |
| Average net P/L per contract | -$154.20 | -$129.56 | -$127.39 |
| Profit factor | 0.69 | 0.74 | 0.64 |
| Win / loss % | 68.8% / 31.2% | 69.9% / 30.1% | 38.3% / 61.7% |
| Average win / loss per contract | +$523 / -$1,251 | +$551 / -$1,300 | +$581 / -$567 |
| Largest loss per contract | -$1,896 | -$1,931 | -$600 |
| Peak-to-valley drawdown | $34,159 | $32,150 | $20,362 |
| Contracts per day (all sessions / traded days) | 1.56 / 2.23 | 1.62 / 2.32 | 1.08 / 1.55 |
| Trades using 1 contract | 58% | 52% | 100% |
| Daily P/L: mean / standard deviation | -$242 / $1,690 | -$210 / $1,741 | -$138 / $612 |
| Trades | 143 | 143 | 141 |

**Backtest** (December 26, 2024 to June 25, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$31,816 | -$31,087.50 | -$12,912.50 |
| Average net P/L per contract | -$68.77 | -$68.63 | -$39.61 |
| Profit factor | 0.84 | 0.83 | 0.87 |
| Win / loss % | 71.9% / 28.1% | 71.9% / 28.1% | 44.5% / 55.5% |
| Average win / loss per contract | +$499 / -$1,111 | +$500 / -$1,114 | +$585 / -$540 |
| Largest loss per contract | -$1,930 | -$3,675 | -$600 |
| Peak-to-valley drawdown | $46,841 | $45,500 | $28,650 |
| Contracts per day (all sessions / traded days) | 1.19 / 2.09 | 1.17 / 2.06 | 0.84 / 1.48 |
| Trades using 1 contract | 58% | 58% | 100% |
| Daily P/L: mean / standard deviation | -$82 / $1,297 | -$80 / $1,340 | -$33 / $523 |
| Trades | 325 | 320 | 326 |

No commission or slippage is included; Serac applies costs on its side. The disciplined twin takes the same entries with a fixed 7-12 point stop and target and always 1 contract. “Average of 40 runs” averages each figure over 40 runs of the same agent, which makes some of its choices at random.

The largest backtest loss, -$3,675 per contract in the official run, came from a long the agent held from Friday afternoon over the weekend: the market opened Sunday evening 62 points below Friday’s last price, and its stop filled at the open.

**Why 40 runs.** A single run is one random draw, and a run’s luck does not carry over from one period to the next: the official run was the most typical of 40 in the backtest, and in the forward test 26 of the other 39 runs lost more per contract. In the forward test the loss per contract ranges from -$329.01 to -$64.53 across the 40 runs, and 35 of the 40 runs lose $100 or more per contract.

## Re-tuning and the pain-point fix

The agent was re-tuned on the backtest window only: four plan settings changed, and the strength of every emotion did not. An audit against Serac’s rules then changed one more setting, the pain point.

| Setting | First version | Final agent |
| --- | --- | --- |
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET |
| Initial stop | 0.15x the day’s typical range (9.7 points on average) | 0.20x (11.1 points on average), still 7-12 points |
| Base chance of dragging the stop when price touches it | 0.45 | 0.70 |
| Tendency to average down into a loser | 0.60 | 1.00 |
| Pain point (loss at which it dumps the trade) | 1.8-3.4x the planned loss, lower when afraid (down to about 1.2x) | 2.0-3.4x, closer to 2x when afraid but never below (December 28 fix) |
| Simulated account | $50,000 | $100,000, so no run goes below zero; stress still peaks at a $7,500 drawdown |

A change was kept only if it made both halves of the backtest lose more, on random seeds kept apart from the 40 evaluation runs. 67 settings were tried, and the tuning never used forward-test data.

The pain-point fix came from an audit on December 28. Fear could pull the pain point down to about 1.2x the planned loss, and in the re-tuned agent’s forward test 21 of its 44 pain exits lost less than double per contract. Serac’s email says the agent exits “with double, triple, or much more than planned”, so the pain point now never falls below 2x.

Nothing else changed: the same tuning script then tried 5 more settings on the backtest, and none made both halves lose more. The fix lowers the backtest loss, because the agent now holds losers further and more of them come back (the backtest win rate rises from 68% to 72%), while the losers it does dump are bigger. In the forward test the average barely moves.

| Result | First version | Re-tuned, before the fix | Final agent |
| --- | --- | --- | --- |
| Forward: average of 40 runs, per contract | -$100.71 | -$158.62 | -$154.20 |
| Forward: runs losing $100 or more per contract | 23 of 40 | 38 of 40 | 35 of 40 |
| Forward: official run, per contract | -$39.71 | -$212.07 | -$129.56 |
| Backtest: average of 40 runs, per contract | -$31.44 | -$99.76 | -$68.77 |
| Seven years, per contract | -$24.82 | -$52.94 | -$45.21 |
| 3.5 years never used to build or tune it, per contract | -$8.53 | -$12.72 | -$4.83 |

On the 3.5 years never used to build or tune the agent, the final agent loses about as little as the first version ($4.83 per contract against $8.53), so the extra loss comes from the recent market it was tuned on.

## Equity curves

In the forward test the official run finishes at -$27,337.50, the median of the 40 runs at -$29,769 and the disciplined twin at -$17,962.50.

In the backtest the emotional runs lose far more than the twin (official run -$31,087.50, median of 40 -$32,631, twin -$12,912.50), and they swing more than twice as hard from day to day.

The charts show end-of-day equity from a $100,000 start: the thin orange lines are the 40 runs, the bold orange line is the official run and blue is the disciplined twin.

![Forward test equity: 40 runs, official run and disciplined twin](figures/equity_forward.png)

![Backtest equity: 40 runs, official run and disciplined twin](figures/equity_backtest.png)

## Seven years of data

Over all seven years of Serac’s file TILT loses $45.21 per contract, and the average run loses money in 12 of the 14 six-month periods.

![Average net P/L per contract in each six-month period, December 2019 to December 2026](figures/history.png)

Each six-month period is a fresh $100,000 account traded by the same agent, 40 runs each, with the disciplined twin alongside. The bars are the 40-run average, the whiskers the 10th to 90th percentile, the dark dots the official run and the blue diamonds the disciplined twin.

On the 3.5 years the agent had never seen (December 2019 to June 2023), it loses $4.83 per contract and the average run loses money in 5 of 7 periods. The loss depends on the market: top and bottom picking pays when stretched moves snap back, as in the first half of 2020 and the second half of 2022, and loses when moves keep running. The worst period in the file is the forward test (-$154.20 per contract), followed by the second half of 2025 (-$132.59, in the backtest).

Over the seven years the average run loses $96,536 in total against the disciplined twin’s $51,975, and more per contract too ($45.21 against $34.24). The habits add to the loss in 10 of the 14 periods, including the forward test, and turn it into many small wins and a few huge losses.

## Rules followed

The agent meets every rule from Serac’s November 3 email and Tyson Jensen’s December 20 changes, and each was checked on every trade. The $100 loss target is met in the forward test, by the official run and on average. In the backtest the average run loses $68.77 per contract, because the fixed pain point lets more losers come back there.

| Rule | How the agent meets it |
| --- | --- |
| One simple, consistent entry rule | Every planned trade uses the same top/bottom-picking rule. Chasing moves and switching to other systems are switched off. |
| Stops and targets of 7 to 12 points | All 143 forward and 320 backtest entries start with a 7-12 point stop and target. |
| Open stops and targets as far as wanted | After entry the agent drags its stop with no limit (on 74 forward trades) and, when overconfident, can push its target further away (2 forward and 4 backtest trades). |
| Exit at double, triple or much more than planned when the pain gets too high, then jump the other way with no signal | 32 forward trades end at the agent’s pain point, never below double the planned loss: 2.0-3.2x per contract (2.6x typical), and up to 6.4x the planned dollars after averaging down. In 25 of them it jumps straight back in with no setup, 18 times the other way. |
| Up to 2 contracts, usually 1 | Never more than 2 contracts, and 93% of forward trades start with 1. Counting adds, 52% stay at 1: of the 68 two-contract trades, 58 come from averaging down into a loser. |
| No daily loss limit | None; the agent keeps trading through every drawdown, with no restrictions and no days off. |
| No slippage or commission | Both are zero; Serac applies costs on its side. |
| Backtest 1.5 years, forward-test the last 6 months with no optimization | Backtest December 26, 2024 to June 25, 2026; forward test June 26 to December 24, 2026, never used for tuning. The forward window was run before each change (the re-tune and the pain-point fix), so it is not fully blind. |
| Average net loss of $100 or more per contract | -$154.20 per contract averaged over the 40 forward runs (median -$151.50); the official run lost $129.56. In the backtest the average is -$68.77. |
| Max loss per contract and a low profit factor | Largest loss per contract: -$1,931 in the forward official run, and -$3,675 in the backtest official run (a weekend gap). Profit factor 0.69 averaged over the 40 forward runs, 0.74 in the official run. |

## How the agent works

TILT is a decision-making agent, not a chatbot: every 5 minutes it reads the market and its account, updates its emotional state, decides, and trades. Orders fill on the 1-second price data, and every decision is logged with the trader’s thought, confidence and emotions.

**The entry (the same every day).** Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the day’s typical range away from VWAP and makes a new high (or low) of the day, the agent sells (or buys), expecting a snap back. That is classic beginner top and bottom picking. It takes at most two planned trades a day, with a stop of 0.2x the day’s typical range (about 11 points).

**What it does after entry** (forward-test counts):

- **Holds losers too long:** drags its stop away the moment price touches it (74 trades), pulls stops, averages down into the loser (58 times) and sometimes holds a loser overnight.
- **Dumps losers at the worst point:** exits when the loss reaches its pain point, never less than double the planned loss (32 trades). In 25 of them it then jumps straight back in with no signal, 18 times the other way.
- **Cuts winners short:** grabs small profits before the target, more often when afraid or after losses (41 trades).
- **Revenge trades:** trades again right after a loss with no setup, sometimes doubled (29 times).
- **Gets overconfident:** after a winning streak takes an extra trade, adds a contract or pushes its target further away (7 times).

Its emotional state (confidence, fear, greed, tilt, hope and drawdown stress) rises and falls with wins and losses. When a held loser comes back, the habit of holding losers grows stronger, as it does in real beginners.

## Where the money went

Holding losers too long is the costliest habit: removing it alone would have cut the average loss by $17,551 in the forward test and by $16,159 in the backtest. Cutting winners short also costs money in both test windows.

These figures come from switching off one habit at a time across 40 runs and comparing the average net P/L. Switching off every habit at once gives the disciplined twin.

| Habit | Forward: effect on average net P/L | Backtest: effect on average net P/L |
| --- | --- | --- |
| Holds losers too long | -$17,551 | -$16,159 |
| Revenge trading | -$2,913 | +$9,514 |
| Cuts winners short | -$2,172 | -$6,179 |
| Escalates risk | -$124 | +$4,799 |
| Overconfidence | +$312 | +$6,168 |

Revenge trading, escalating risk and overconfidence paid on average in the backtest, and overconfidence paid slightly in the forward test. Every habit pays now and then, as when a held loser comes back or a revenge trade wins. That occasional reward is what keeps a beginner repeating them.

## How it was tested, and limits

The agent was re-tuned on the backtest only, and its pain point was then fixed to match Serac’s rule. The forward window had been run before each of these changes.

1. **Data.** Serac’s 7-year Databento file (1-second bars for every ES contract, December 26, 2019 to December 25, 2026) was turned into one continuous front-month series: 80.8 million bars across 29 contracts, rolled 8 days before each expiry and back-adjusted. It matches Serac’s own cleaned continuous file row for row. On the 3 years it shares with the first file, every bar is identical apart from a constant 63-point price adjustment, and the first version of the agent reproduces all 1,371 trades of its first submission exactly.
2. **Execution.** Decisions happen at each 5-minute bar close. Orders fill on the next second’s first trade, stops at the worse of the stop price and that second’s open, and targets on touch.
3. **Re-tuning.** Four plan settings were re-tuned on the backtest only (see Re-tuning and the pain-point fix). The tuning script never loads forward-test data, splits the backtest into two 9-month halves and keeps a change only if both halves agree. After the pain-point fix it tried 5 more settings, and none qualified. Every setting tried is logged in the repository’s `reports/retune_log.csv`.
4. **The official run.** It is chosen by the same rule as before, on the backtest and ahead of the forward test: the backtest run closest to the median on both net P/L and drawdown (seed 24).

**Limits:**

- The forward test is not fully blind: the agent was re-tuned after the first version’s forward result on the same dates was known, and its pain point was fixed after the re-tuned agent’s result was known. The tuning used only backtest data, and the fix only brings the agent in line with Serac’s rule.
- On the 3.5 years never used to build or tune the agent, the final agent loses $4.83 per contract against $8.53 for the first version, so the extra loss comes from the recent market it was tuned on.
- The official run is a single draw, so the 40-run average (-$154.20 per contract) is the better estimate.
- The loss depends on the market. In 2 of the 14 six-month periods the average run made money, when stretched moves snapped back.
- Databento flags 22 days in the file as degraded. Their regular trading hours are complete, and neither test has trades on them.
- The new forward window overlaps the first forward test (April 27 to October 26, 2026) by four months, and earlier versions of the agent were run on that stretch. A live forward test would be the cleanest check.

## Files and links

- **Full technical report (PDF):** 11 pages with every figure, the re-tuning and pain-point details, the seven-year table, the data checks and the decision log of the worst week; sent with this write-up as TILT\_report.pdf.
- **Submission files:** stats summary, equity curves (CSV and chart), trade logs with real contract prices, daily P/L, all 40 runs, the seven-year table and the re-tuning log, in the repository’s `reports/serac_submission` folder.
- **Code:** [github.com/faustothiago213/tilt-trader](https://github.com/faustothiago213/tilt-trader) (public). The licensed market data is not included; `scripts/build_data.py` rebuilds it from Serac’s Databento file.
- **Interactive replay dashboard:** [Tilt Trading Desk](https://claude.ai/artifact/MbMM7TfXBVPdQZoSQsgGwz), which replays every decision with the trader’s thoughts and emotions. It opens for others only once it is shared from its Share menu.