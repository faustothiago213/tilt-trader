# TILT: AI trading agent results

Dec 28, 2026 · @Thiago

## Summary

TILT lost **$130.30 per contract** on average across 40 runs of the six-month forward test, with a profit factor of 0.71. Every run lost money, and 30 of the 40 lost $100 or more per contract. The official run, picked on the backtest before the forward test, lost **$107.12 per contract** (profit factor 0.74). The forward test covers the last six months of Serac’s up-to-date data, June 26 to December 24, 2026.

TILT is an AI agent that trades E-mini S&P 500 futures (ES) like an inexperienced day trader. It uses one simple entry rule, then fear, hope and ego drive everything after the entry: it cuts winners early, drags its stops, averages down into losers, dumps trades at the point of maximum pain and revenge-trades. It ran on Serac’s 7-year file of 1-second ES data in a simulated $100,000 account with no commission or slippage, as Serac asked.

The agent was re-tuned twice on the backtest only. It now fades the opening move (09:35 to 11:00 ET) with a slightly wider stop, drags stops and averages down more readily, and grabs small profits sooner. An audit against Serac’s rules found that fear could make it dump a loser at less than double the planned loss, so its pain point now never falls below double. In the backtest it loses $110.49 per contract on average. The forward window was also run before each change (the first version lost $100.71 per contract on it), so this forward test is not fully blind. Across all seven years the final agent loses $46.78 per contract, and the average run loses money in 12 of the 14 six-month periods.

## Results

In the forward test the average run loses more per contract than a disciplined trader taking the same entries (-$130.30 against -$101.66), and its daily results swing more than twice as hard.

**Forward test** (June 26 to December 24, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$27,270 | -$21,637.50 | -$14,537.50 |
| Average net P/L per contract | -$130.30 | -$107.12 | -$101.66 |
| Profit factor | 0.71 | 0.74 | 0.68 |
| Win / loss % | 68.9% / 31.1% | 73.6% / 26.4% | 39.2% / 60.8% |
| Average win / loss per contract | +$479 / -$1,144 | +$447 / -$1,186 | +$563 / -$529 |
| Largest loss per contract | -$1,675 | -$1,625 | -$600 |
| Peak-to-valley drawdown | $29,985 | $23,300 | $16,938 |
| Contracts per day (all sessions / traded days) | 1.60 / 2.29 | 1.55 / 2.22 | 1.10 / 1.57 |
| Trades using 1 contract | 61% | 64% | 100% |
| Daily P/L: mean / standard deviation | -$210 / $1,491 | -$166 / $1,380 | -$112 / $589 |
| Trades | 149 | 148 | 143 |

**Backtest** (December 26, 2024 to June 25, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$54,454 | -$56,475 | -$16,400 |
| Average net P/L per contract | -$110.49 | -$116.44 | -$49.10 |
| Profit factor | 0.72 | 0.70 | 0.83 |
| Win / loss % | 70.4% / 29.6% | 70.7% / 29.3% | 41.6% / 58.4% |
| Average win / loss per contract | +$430 / -$1,006 | +$426 / -$1,019 | +$568 / -$489 |
| Largest loss per contract | -$1,743 | -$1,662.50 | -$600 |
| Peak-to-valley drawdown | $64,954 | $63,562 | $29,412 |
| Contracts per day (all sessions / traded days) | 1.27 / 2.23 | 1.25 / 2.19 | 0.86 / 1.52 |
| Trades using 1 contract | 60% | 61% | 100% |
| Daily P/L: mean / standard deviation | -$141 / $1,211 | -$146 / $1,237 | -$42 / $500 |
| Trades | 352 | 348 | 334 |

No commission or slippage is included; Serac applies costs on its side. The disciplined twin takes the same entries with a fixed 7-12 point stop and target and always 1 contract. “Average of 40 runs” averages each figure over 40 runs of the same agent, which makes some of its choices at random.

The largest backtest loss, -$1,662.50 per contract in the official run, came from a long the agent opened on December 31, 2024. It averaged down into the trade, held it over the New Year holiday and dumped it at its pain point on the evening of January 1: 2.9 times the planned loss per contract, and 5.8 times the dollars it planned to risk.

**Why 40 runs.** A single run is one random draw, and a run’s luck does not carry over from one period to the next: the official run was the most typical of 40 in the backtest, and in the forward test 26 of the other 39 runs lost more per contract. In the forward test the loss per contract ranges from -$256.72 to -$18.97 across the 40 runs, and 30 of the 40 runs lose $100 or more per contract.

## Re-tuning and the pain-point fix

The agent was re-tuned twice on the backtest window only, and the strength of every emotion never changed. The first re-tune changed four plan settings, an audit against Serac’s rules then fixed the pain point, and the second re-tune changed three settings to push the backtest loss past $100 per contract.

| Setting | First version | Final agent |
| --- | --- | --- |
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET |
| Initial stop | 0.15x the day’s typical range (9.7 points on average) | 0.17x (10.3 points on average), still 7-12 points; 0.20x after the first re-tune |
| Base chance of dragging the stop when price touches it | 0.45 | 0.70 |
| Tendency to average down into a loser | 0.60 | 1.00 |
| Pain point (loss at which it dumps the trade) | 1.8-3.4x the planned loss, lower when afraid (down to about 1.2x) | 2.0-3.4x, never below 2x (December 28 fix); exactly 2x at peak fear (second re-tune) |
| Cuts winners once the open profit reaches | 0.25x the planned risk | 0.15x the planned risk (second re-tune) |
| Simulated account | $50,000 | $100,000, so no run goes below zero; stress still peaks at a $7,500 drawdown |

A change was kept only if it made both halves of the backtest lose more, on random seeds kept apart from the 40 evaluation runs, and the tuning never used forward-test data. The first re-tune tried 67 settings.

The pain-point fix came from an audit on December 28. Fear could pull the pain point down to about 1.2x the planned loss, and in the re-tuned agent’s forward test 21 of its 44 pain exits lost less than double per contract. Serac’s email says the agent exits “with double, triple, or much more than planned”, so the pain point now never falls below 2x.

Nothing else changed in the fix: the same tuning script then tried 5 more settings on the backtest, and none made both halves lose more. The fix lowered the backtest loss to $68.77 per contract, because the agent held losers further and more of them came back (the backtest win rate rose from 68% to 72%), while the losers it did dump were bigger. In the forward test the average barely moved.

That left the backtest short of the $100 target, so the agent was re-tuned a second time on December 28, again on the backtest only. The script also scored the whole backtest as one account, as the official numbers are, and still kept a change only if both halves lost more. It tried 45 more settings in 5 rounds on fresh seeds and kept three: the more afraid the trader, the closer its pain point sits to double the planned loss (exactly double at peak fear, never below); the initial stop is a little tighter (0.17x the day’s typical range instead of 0.20x); and it cuts winners from 0.15x the planned risk instead of 0.25x. Break-even exits, smaller targets, fewer adds, a third planned trade a day and more same-direction revenge trades were tried and dropped, because each made at least one half lose less.

| Result | First version | First re-tune | Pain-point fix | Final agent |
| --- | --- | --- | --- | --- |
| Forward: average of 40 runs, per contract | -$100.71 | -$158.62 | -$154.20 | -$130.30 |
| Forward: runs losing $100 or more per contract | 23 of 40 | 38 of 40 | 35 of 40 | 30 of 40 |
| Forward: official run, per contract | -$39.71 | -$212.07 | -$129.56 | -$107.12 |
| Backtest: average of 40 runs, per contract | -$31.44 | -$99.76 | -$68.77 | -$110.49 |
| Backtest: runs losing $100 or more per contract | 0 of 40 | 18 of 40 | 5 of 40 | 25 of 40 |
| Seven years, per contract | -$24.82 | -$52.94 | -$45.21 | -$46.78 |
| 3.5 years never used to build or tune it, per contract | -$8.53 | -$12.72 | -$4.83 | +$3.62 |

Tuning made the period it was tuned on lose more without doing the same elsewhere. The second re-tune took the backtest from -$68.77 to -$110.49 per contract, but the forward loss fell from -$154.20 to -$130.30, and on the 3.5 years never used to build or tune the agent it went from -$4.83 to +$3.62. Its losses come from the recent markets it was built and tuned on, so the backtest figure should be read as tuned and the forward test as the fairer measure.

## Equity curves

In the forward test the official run finishes at -$21,637.50, the median of the 40 runs at -$27,481 and the disciplined twin at -$14,537.50.

In the backtest the emotional runs lose far more than the twin (official run -$56,475, median of 40 -$56,069, twin -$16,400), and they swing more than twice as hard from day to day.

The charts show end-of-day equity from a $100,000 start: the thin orange lines are the 40 runs, the bold orange line is the official run and blue is the disciplined twin.

![Forward test equity: 40 runs, official run and disciplined twin](figures/equity_forward.png)

![Backtest equity: 40 runs, official run and disciplined twin](figures/equity_backtest.png)

## Seven years of data

Over all seven years of Serac’s file TILT loses $46.78 per contract, and the average run loses money in 12 of the 14 six-month periods.

![Average net P/L per contract in each six-month period, December 2019 to December 2026](figures/history.png)

Each six-month period is a fresh $100,000 account traded by the same agent, 40 runs each, with the disciplined twin alongside. The bars are the 40-run average, the whiskers the 10th to 90th percentile, the dark dots the official run and the blue diamonds the disciplined twin.

On the 3.5 years the agent had never seen (December 2019 to June 2023), it makes $3.62 per contract, though the average run still loses money in 5 of the 7 periods. The loss depends on the market: top and bottom picking pays when stretched moves snap back, as in the first half of 2020 and the second half of 2022, and loses when moves keep running. The worst period in the file is the second half of 2025 (-$164.10 per contract, in the backtest), followed by the forward test (-$130.30).

Over the seven years the average run loses $103,119 in total against the disciplined twin’s $41,338, and more per contract too ($46.78 against $26.79). The habits add to the loss in 9 of the 14 periods, including the forward test, and turn it into many small wins and a few huge losses.

## Rules followed

The agent meets every rule from Serac’s November 3 email and Tyson Jensen’s December 20 changes, and each was checked on every trade. The $100 loss target is met in both test windows, on average and by the official run.

| Rule | How the agent meets it |
| --- | --- |
| One simple, consistent entry rule | Every planned trade uses the same top/bottom-picking rule. Chasing moves and switching to other systems are switched off. |
| Stops and targets of 7 to 12 points | All 148 forward and 348 backtest entries start with a 7-12 point stop and target. |
| Open stops and targets as far as wanted | After entry the agent drags its stop with no limit (on 68 forward trades) and, when overconfident, can push its target further away (2 backtest trades). |
| Exit at double, triple or much more than planned when the pain gets too high, then jump the other way with no signal | 31 forward trades end at the agent’s pain point, never below double the planned loss: 2.0-2.8x per contract (2.4x typical), and up to 5.6x the planned dollars after averaging down. In 22 of them it jumps straight back in with no setup, 19 times the other way. |
| Up to 2 contracts, usually 1 | Never more than 2 contracts, and 96% of forward trades start with 1. Counting adds, 64% stay at 1: of the 54 two-contract trades, 48 come from averaging down into a loser. |
| No daily loss limit | None; the agent keeps trading through every drawdown, with no restrictions and no days off. |
| No slippage or commission | Both are zero; Serac applies costs on its side. |
| Backtest 1.5 years, forward-test the last 6 months with no optimization | Backtest December 26, 2024 to June 25, 2026; forward test June 26 to December 24, 2026, never used for tuning. The forward window was run before each change (two re-tunes and the pain-point fix), so it is not fully blind. |
| Average net loss of $100 or more per contract | -$130.30 per contract averaged over the 40 forward runs (median -$133.11); the official run lost $107.12. In the backtest the average is -$110.49 and the official run -$116.44. |
| Max loss per contract and a low profit factor | Largest loss per contract: -$1,625 in the forward official run and -$1,662.50 in the backtest official run. Profit factor 0.71 averaged over the 40 forward runs, 0.74 in the official run. |

## How the agent works

TILT is a decision-making agent, not a chatbot: every 5 minutes it reads the market and its account, updates its emotional state, decides, and trades. Orders fill on the 1-second price data, and every decision is logged with the trader’s thought, confidence and emotions.

**The entry (the same every day).** Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the day’s typical range away from VWAP and makes a new high (or low) of the day, the agent sells (or buys), expecting a snap back. That is classic beginner top and bottom picking. It takes at most two planned trades a day, with a stop of 0.17x the day’s typical range (about 10 points).

**What it does after entry** (forward-test counts):

- **Holds losers too long:** drags its stop away the moment price touches it (68 trades), averages down into the loser (48 times) and sometimes holds it overnight; in the backtest it also pulled its stop altogether 3 times.
- **Dumps losers at the worst point:** exits when the loss reaches its pain point, never less than double the planned loss (31 trades). In 22 of them it then jumps straight back in with no signal, 19 times the other way.
- **Cuts winners short:** grabs small profits before the target, more often when afraid or after losses (54 trades).
- **Revenge trades:** trades again right after a loss with no setup, sometimes doubled (28 times).
- **Gets overconfident:** after a winning streak takes an extra trade, adds a contract or pushes its target further away (4 times).

Its emotional state (confidence, fear, greed, tilt, hope and drawdown stress) rises and falls with wins and losses. When a held loser comes back, the habit of holding losers grows stronger, as it does in real beginners.

## Where the money went

Holding losers too long is the costliest habit: removing it alone would have cut the average loss by $15,685 in the forward test and by $40,645 in the backtest. Cutting winners short cost $10,910 in the backtest but paid $9,798 in the forward test: there, holding those trades for the full target would have lost more.

These figures come from switching off one habit at a time across 40 runs and comparing the average net P/L. Switching off every habit at once gives the disciplined twin, which loses $12,732 less in the forward test and $38,054 less in the backtest.

| Habit | Forward: effect on average net P/L | Backtest: effect on average net P/L |
| --- | --- | --- |
| Holds losers too long | -$15,685 | -$40,645 |
| Cuts winners short | +$9,798 | -$10,910 |
| Escalates risk | -$46 | -$984 |
| Revenge trading | +$204 | -$675 |
| Overconfidence | +$507 | +$4,527 |

Overconfidence paid on average in both windows, and revenge trading paid slightly in the forward test. Every habit pays now and then, as when a held loser comes back or a revenge trade wins. That occasional reward is what keeps a beginner repeating them.

## How it was tested, and limits

The agent was re-tuned twice on the backtest only, and its pain point was fixed in between to match Serac’s rule. The forward window had been run before each of these changes.

1. **Data.** Serac’s 7-year Databento file (1-second bars for every ES contract, December 26, 2019 to December 25, 2026) was turned into one continuous front-month series: 80.8 million bars across 29 contracts, rolled 8 days before each expiry and back-adjusted. It matches Serac’s own cleaned continuous file row for row. On the 3 years it shares with the first file, every bar is identical apart from a constant 63-point price adjustment, and the first version of the agent reproduces all 1,371 trades of its first submission exactly.
2. **Execution.** Decisions happen at each 5-minute bar close. Orders fill on the next second’s first trade, stops at the worse of the stop price and that second’s open, and targets on touch.
3. **Re-tuning.** Plan settings were re-tuned twice on the backtest only (see Re-tuning and the pain-point fix). The tuning script never loads forward-test data, splits the backtest into two 9-month halves and keeps a change only if both halves agree; the second time it also scored the whole backtest as one account. It tried 117 settings in all (67, then 5 after the fix, then 45), each logged in the repository’s `reports/retune_log.csv`.
4. **The official run.** It is chosen by the same rule each time, on the backtest and ahead of the forward test: the backtest run closest to the median on both net P/L and drawdown (seed 39).

**Limits:**

- The forward test is not fully blind: the forward result on the same dates was known before each change (the first version’s before the first re-tune, the re-tuned agent’s before the pain-point fix, and the fixed agent’s before the second re-tune), so the forward window has now been run four times. The tuning used only backtest data, and the fix only brings the agent in line with Serac’s rule.
- On the 3.5 years never used to build or tune the agent, the final agent makes $3.62 per contract against a loss of $8.53 for the first version, so its losses come from the recent markets it was built and tuned on.
- The official run is a single draw, so the 40-run average (-$130.30 per contract) is the better estimate.
- The loss depends on the market. In 2 of the 14 six-month periods the average run made money, when stretched moves snapped back.
- Databento flags 22 days in the file as degraded. Their regular trading hours are complete, and neither test has trades on them.
- The new forward window overlaps the first forward test (April 27 to October 26, 2026) by four months, and earlier versions of the agent were run on that stretch. A live forward test would be the cleanest check.

## Files and links

- **Full technical report (PDF):** 10 pages with every figure, the re-tuning and pain-point details, the seven-year table, the data checks and the decision log of the worst week; sent with this write-up as TILT\_report.pdf.
- **Submission files:** stats summary, equity curves (CSV and chart), trade logs with real contract prices, daily P/L, all 40 runs, the seven-year table and the re-tuning log, in the repository’s `reports/serac_submission` folder.
- **Code:** [github.com/faustothiago213/tilt-trader](https://github.com/faustothiago213/tilt-trader) (public). The licensed market data is not included; `scripts/build_data.py` rebuilds it from Serac’s Databento file.
- **Interactive replay dashboard:** [Tilt Trading Desk](https://claude.ai/artifact/MbMM7TfXBVPdQZoSQsgGwz), which replays every decision with the trader’s thoughts and emotions. It opens for others only once it is shared from its Share menu.