# TILT: AI trading agent results

Thiago Fausto · December 30, 2026
## Summary

TILT lost **$127.60 per contract** on average across 40 runs of the six-month forward test, with a profit factor of 0.67. Every run lost money, and 29 of the 40 lost $100 or more per contract. The official run, picked on the backtest before the forward test, lost **$133.84 per contract** (profit factor 0.66). The forward test covers the last six months of Serac’s up-to-date data, June 26 to December 24, 2026.

TILT is an AI agent that trades E-mini S&P 500 futures (ES) like an inexperienced day trader, and it learns its bad habits from its own trades the way a beginner does. It uses one simple entry rule, then fear, hope and ego drive everything after the entry: it cuts winners early, drags its stops, dumps trades at the point of maximum pain and revenge-trades. It ran on Serac’s 7-year file of 1-second ES data in a simulated $100,000 account with no commission or slippage, as Serac asked.

Earlier versions gave each habit a fixed chance set by hand. Now each run starts as a beginner with no habits and learns how often to give in from how its past choices felt. It feels them with a beginner’s biases: a loss hurts more than an equal gain, and a loss now hurts more than one later. How it learns was tuned on the backtest only, where it loses $111.35 per contract on average. The forward window had already been run for four earlier versions, so this forward test is not fully blind. On the 3.5 years never used to build or tune any version, it makes $2.52 per contract.

## Results

In the forward test the average run loses more per contract than a disciplined trader taking the same entries (-$127.60 against -$101.66), and its daily P/L swings 65% more.

**Forward test** (June 26 to December 24, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$21,612 | -$21,950 | -$14,537.50 |
| Average net P/L per contract | -$127.60 | -$133.84 | -$101.66 |
| Profit factor | 0.67 | 0.66 | 0.68 |
| Win / loss % | 69.1% / 30.9% | 68.0% / 32.0% | 39.2% / 60.8% |
| Average win / loss per contract | +$365 / -$1,190 | +$382 / -$1,179 | +$563 / -$529 |
| Largest loss per contract | -$1,692 | -$1,775 | -$600 |
| Peak-to-valley drawdown | $24,548 | $25,412.50 | $16,937.50 |
| Contracts per day (all sessions / traded days) | 1.31 / 1.87 | 1.26 / 1.80 | 1.10 / 1.57 |
| Trades using 1 contract | 90% | 93% | 100% |
| Daily P/L: mean / standard deviation | -$166 / $974 | -$169 / $964 | -$112 / $589 |
| Trades | 155 | 153 | 143 |

**Backtest** (December 26, 2024 to June 25, 2026)

| Metric | Average of 40 runs | Official run | Disciplined twin |
| --- | --- | --- | --- |
| Net P/L | -$44,741 | -$43,787.50 | -$16,400 |
| Average net P/L per contract | -$111.35 | -$103.52 | -$49.10 |
| Profit factor | 0.67 | 0.68 | 0.83 |
| Win / loss % | 69.1% / 30.9% | 68.5% / 31.5% | 41.6% / 58.4% |
| Average win / loss per contract | +$329 / -$1,051 | +$330 / -$992 | +$568 / -$489 |
| Largest loss per contract | -$1,654 | -$1,800 | -$600 |
| Peak-to-valley drawdown | $50,262 | $49,187.50 | $29,412.50 |
| Contracts per day (all sessions / traded days) | 1.04 / 1.83 | 1.09 / 1.92 | 0.86 / 1.52 |
| Trades using 1 contract | 91% | 92% | 100% |
| Daily P/L: mean / standard deviation | -$116 / $790 | -$113 / $770 | -$42 / $500 |
| Trades | 369 | 391 | 334 |

No commission or slippage is included; Serac applies costs on its side. The disciplined twin takes the same entries with a fixed 7-12 point stop and target and always 1 contract. “Average of 40 runs” averages each figure over 40 runs of the same agent. Each run makes some choices at random and learns from its own trades, so each is its own beginner.

The largest backtest loss, -$1,800 per contract in the official run, came from a long the agent opened on January 7, 2025. It dragged its stop twice and was stopped out the same day at 3.0 times the planned loss.

**Why 40 runs.** A single run is one random draw. The official run was the most typical of the 40 in the backtest and sits in the middle of the forward test too: 19 of the other 39 runs lost more per contract. In the forward test the loss per contract ranges from -$232.21 to -$47.09 across the 40 runs.

**Learning during the forward test is not what drives the result.** With what each run had learned frozen at the end of the backtest, the same 40 runs lose $129.85 per contract in the forward test, against $127.60 when they keep learning.

## How it learns

TILT starts each run with no habits and learns them from its own trades: by the forward test it drags its stop on 95% of its chances but averages down on only 5%.

**The choice.** At each decision point the agent chooses between the plan and a habit: when price touches its stop, when a trade is in profit, right after a loss, on a hot streak, or at the close with a loser open. Its chance of giving in depends on what experience taught it about that habit, its mood at that moment (fear, hope, tilt, greed, confidence) and a constant pull back toward the plan. At the start every habit is equally unlikely: 12% at a calm moment, and 50% for flipping the other way after a pain exit.

**The lesson.** After each choice it plays out the choice it did not make on the same 1-second data and compares how the two felt. A lesson counts only once the data has passed the moment its result became known, so the agent never learns from the future; a test checks this.

**It feels results like a person.** Four findings from behavioral research set how a result feels:

- Losses hurt 2.25 times as much as equal gains please (prospect theory; Tversky and Kahneman, 1992).
- A result felt later counts 0.55 times as much as one felt now (present bias; Laibson, 1997). Taking the stop is a sure loss now, while dragging it pushes the outcome into the future.
- It learns twice as fast from results that agree with what it chose (confirmation bias; Palminteri and colleagues, 2017).
- Each lesson moves its feeling 15 to 30% of the way toward the latest result, so recent trades count most.

**What that produces.** A loser that comes back after the stop was dragged feels like a big relief. A dragged stop that blows up hurts, but later and less than the sure loss it avoided, so the habit sticks: dragging at the first touch felt right after only 37% of the lessons. Averaging down puts a second contract’s loss on top, felt in full, so the agent learns to stop doing it, which is why it rarely holds 2 contracts.

![What it learned: chance of giving in to six habits at a calm moment, from its first day to the end of the forward test](figures/learning.png)

| Habit | Gave in when it came to mind: backtest / forward | Felt right afterwards (forward) |
| --- | --- | --- |
| Drags its stop the first time price hits it | 91% / 95% | 37% |
| Drags its stop a second time | 99% / 100% | 98% |
| Pulls the stop off completely | 18% / 26% | 100% |
| Holds a losing day trade overnight | 90% / 77% | 60% |
| Averages down on a loser | 4% / 5% | 25% |
| Grabs a small profit before the target | 69% / 87% | 60% |
| Pushes the target further away | 39% / 24% | 66% |
| Takes a third trade the plan doesn’t allow | 30% / 23% | 45% |
| Doubles up to 2 contracts | 11% / 10% | 69% |
| Jumps back in the same way after a loss | 25% / 15% | 39% |
| Jumps in the other way after a loss | 29% / 33% | 63% |
| Jumps back in the same way after a pain exit | 27% / 13% | 49% |
| Jumps in the other way after a pain exit | 50% / 68% | 71% |

The rates are totals over the 40 runs. “Felt right” counts how often giving in felt better than the plan once the result was known, not by how much: doubling up felt right 69% of the time, but a doubled loser hurt enough that the agent mostly dropped it.

## Tuning and earlier versions

How it learns was tuned on the backtest only, and the learning version loses about as much in the forward test as the final rules-based version (-$127.60 against -$130.30 per contract).

Six settings were tuned; the prospect-theory numbers and the learning rates are published values and were not tuned. The tuning script never loads forward-test data and uses random seeds kept apart from the 40 evaluation runs. It tried 329 settings in 7 rounds (9,256 backtest runs), and the kept setting lost $100 or more per contract on two fresh sets of 80 runs (-$106.86 and -$105.74).

| Setting | Before tuning | Tuned | What it means |
| --- | --- | --- | --- |
| Present bias | 0.7 | 0.55 | How much a result felt later counts against one felt now; published estimates run from about 0.4 to 0.9 |
| Pull of the plan | 2 | 1.5 | How strongly the written plan pulls every choice back |
| Randomness of choices | 2 | 0.75 | How loosely it acts on what it has learned (lower is more consistent) |
| Mood | 3 | 2 | How far fear, hope, tilt and greed can push a choice in the moment |
| Urge to flip after a pain exit | 3 | 1.5 | “I was wrong, it’s going the other way” |
| Attention to open profits | 0.5 | 0.75 | Chance per 5-minute bar that it thinks about grabbing an open profit |

On the same 80 fresh backtest runs, both halves of the backtest lose more after tuning: -$120.46 and -$93.87 per contract, against -$100.11 and -$44.19 before.

| Result | First version (Dec 26) | Final rules version (Dec 28) | Learning version (Dec 30) |
| --- | --- | --- | --- |
| How often it gives in to each habit | Set by hand | Set by hand | Learned from its own trades |
| Forward: average of 40 runs, per contract | -$100.71 | -$130.30 | -$127.60 |
| Forward: runs losing $100 or more per contract | 23 of 40 | 30 of 40 | 29 of 40 |
| Forward: official run, per contract | -$39.71 | -$107.12 | -$133.84 |
| Backtest: average of 40 runs, per contract | -$31.44 | -$110.49 | -$111.35 |
| Backtest: runs losing $100 or more per contract | 0 of 40 | 25 of 40 | 28 of 40 |
| Seven years, per contract | -$24.82 | -$46.78 | -$39.09 |
| 3.5 years never used to build or tune it, per contract | -$8.53 | +$3.62 | +$2.52 |
| Forward: trades using 1 contract | 68% | 61% | 90% |

All three use the same entry rule and data. Between the first version and the final rules version, the plan was re-tuned twice on the backtest and the pain point was fixed so a pain exit never loses less than double the planned loss, as Serac’s email asks. The learning version keeps that plan and pain point and turns each habit into a choice it learns. It trades 1 contract far more often because it learned that averaging down hurts.

## Equity curves

In the forward test the official run finishes at -$21,950, the median of the 40 runs at -$21,425 and the disciplined twin at -$14,537.50.

In the backtest the emotional runs lose far more than the twin (official run -$43,787.50, median of 40 -$43,287.50, twin -$16,400), and their daily P/L swings 58% more.

The charts show end-of-day equity from a $100,000 start: the thin orange lines are the 40 runs, the bold orange line is the official run and blue is the disciplined twin.

![Forward test equity: 40 runs, official run and disciplined twin](figures/equity_forward.png)

![Backtest equity: 40 runs, official run and disciplined twin](figures/equity_backtest.png)

## Seven years of data

Over all seven years of Serac’s file TILT loses $39.09 per contract, and the average run loses money in 11 of the 14 six-month periods.

![Average net P/L per contract in each six-month period, December 2019 to December 2026](figures/history.png)

Each six-month period is a fresh $100,000 account traded by the same agent, 40 runs each, with the disciplined twin alongside. Each run starts every period with what it had learned by the end of the backtest and keeps learning; started from scratch instead, the agent loses $33.19 per contract. The bars are the 40-run average, the whiskers the 10th to 90th percentile, the dark dots the official run and the blue diamonds the disciplined twin.

On the 3.5 years the agent had never seen (December 2019 to June 2023), it makes $2.52 per contract, though the average run still loses money in 4 of the 7 periods. The loss depends on the market: top and bottom picking pays when stretched moves snap back, as in 2020 and the second half of 2022, and loses when moves keep running. The worst period in the file is the second half of 2025 (-$169.67 per contract, in the backtest), followed by the forward test (-$127.60).

Over the seven years the average run loses $75,467 in total against the disciplined twin’s $41,338, and more per contract too ($39.09 against $26.79). The habits add to the loss in 10 of the 14 periods, including the forward test, and turn it into many small wins and a few huge losses.

## Rules followed

The agent meets every rule from Serac’s November 3 email and Tyson Jensen’s December 20 changes, and each was checked on every trade. The $100 loss target is met in both test windows, on average and by the official run.

| Rule | How the agent meets it |
| --- | --- |
| One simple, consistent entry rule | Every planned trade uses the same top/bottom-picking rule. Chasing moves and switching to other systems are switched off. |
| Stops and targets of 7 to 12 points | All 153 forward and 391 backtest entries start with a 7-12 point stop and target. |
| Open stops and targets as far as wanted | After entry the agent drags its stop with no limit (on 69 forward trades) and, when overconfident, can push its target further away (17 times in the backtest). |
| Exit at double, triple or much more than planned when the pain gets too high, then jump the other way with no signal | 44 forward trades end at the agent’s pain point, never below double the planned loss: 2.0-3.0x per contract (2.4x typical), and up to 4.7x the planned dollars after averaging down. In 35 of them it jumps straight back in with no setup, 33 times the other way. |
| Up to 2 contracts, usually 1 | Never more than 2 contracts, and 95% of forward trades start with 1. Counting adds, 93% stay at 1: of the 11 two-contract trades, 8 come from doubling up and 3 from averaging down into a loser. |
| Cutting winners, holding losers, revenge and overconfidence, but not on every trade | All four show up (see How the agent works), and 17% of forward trades follow the plan with no habit at all. |
| No daily loss limit | None; the agent keeps trading through every drawdown, with no restrictions and no days off. |
| No slippage or commission | Both are zero; Serac applies costs on its side. |
| Backtest 1.5 years, forward-test the last 6 months with no optimization | Backtest December 26, 2024 to June 25, 2026; forward test June 26 to December 24, 2026, never used for tuning. In the forward test the agent keeps learning from its own trades, as a trader would, but no setting changes. The forward window was run for each earlier version, so it is not fully blind. |
| Average net loss of $100 or more per contract | -$127.60 per contract averaged over the 40 forward runs (median -$132.95); the official run lost $133.84. In the backtest the average is -$111.35 and the official run -$103.52. |
| Max loss per contract and a low profit factor | Largest loss per contract: -$1,775 in the forward official run and -$1,800 in the backtest official run. Profit factor 0.67 averaged over the 40 forward runs, 0.66 in the official run. |

## How the agent works

TILT is a decision-making agent, not a chatbot: every 5 minutes it reads the market and its account, updates its emotional state, decides, and trades. Orders fill on the 1-second price data, and every decision and lesson is logged with the trader’s thought, confidence and emotions.

**The entry (the same every day).** Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the day’s typical range away from VWAP and makes a new high (or low) of the day, the agent sells (or buys), expecting a snap back. That is classic beginner top and bottom picking. It takes at most two planned trades a day, with a stop of 0.17x the day’s typical range (about 10 points).

**What it does after entry** (official run, forward test):

- **Holds losers too long:** drags its stop away when price touches it (69 trades, 49 of them twice or more) and holds a losing day trade overnight (1 trade; 8 in the backtest). It averages down only 3 times, because it learned that the extra contract hurts.
- **Dumps losers at the worst point:** exits when the loss reaches its pain point, never less than double the planned loss (44 trades). In 35 of them it then jumps straight back in with no signal, 33 times the other way.
- **Cuts winners short:** grabs small profits before the target, more often when afraid or after losses (60 trades).
- **Revenge trades:** trades again right after a loss with no setup (38 times, most of them flips after a pain exit).
- **Gets overconfident:** after a winning streak doubles up to 2 contracts (7 times). In the backtest it also pushed its target further away 17 times and took a third trade the plan doesn’t allow 4 times.

Its emotional state (confidence, fear, greed, tilt, hope and drawdown stress) rises and falls with wins and losses and pushes each choice in the moment; what it has learned decides which habits stick.

## Where the money went

Holding losers too long is the costliest habit: removing it alone would have cut the average loss by $11,621 in the forward test and by $27,128 in the backtest. Cutting winners short cost $17,127 in the backtest but paid $7,613 in the forward test: there, holding those trades for the full target would have lost more.

These figures come from switching off one habit at a time across 40 runs and comparing the average net P/L; the agent still learns the others. Switching off every habit at once gives the disciplined twin, which loses $7,074 less in the forward test and $28,341 less in the backtest.

| Habit | Forward: effect on average net P/L | Backtest: effect on average net P/L |
| --- | --- | --- |
| Holds losers too long | -$11,621 | -$27,128 |
| Cuts winners short | +$7,613 | -$17,127 |
| Overconfidence | -$1,714 | -$6,401 |
| Escalates risk (doubles up to win a red day back) | -$1,232 | -$2,069 |
| Revenge trading | -$327 | -$7,409 |

Every habit cost money on average except cutting winners in the forward test, yet each pays now and then, as when a held loser comes back or a revenge trade wins. That occasional reward is what the agent learns from, and what keeps a beginner repeating the habit.

## How it was tested, and limits

How it learns was tuned on the backtest only. The forward test was then run once, with what each run had learned in the backtest carried over and learning switched on, as decided before the run.

1. **Data.** Serac’s 7-year Databento file (1-second bars for every ES contract, December 26, 2019 to December 25, 2026) was turned into one continuous front-month series: 80.8 million bars across 29 contracts, rolled 8 days before each expiry and back-adjusted. It matches Serac’s own cleaned continuous file row for row. On the 3 years it shares with the first file, every bar is identical apart from a constant 63-point price adjustment, and the first version of the agent reproduces all 1,371 trades of its first submission exactly.
2. **Execution.** Decisions happen at each 5-minute bar close. Orders fill on the next second’s first trade, stops at the worse of the stop price and that second’s open, and targets on touch.
3. **Learning and tuning.** Six learning settings were tuned on the backtest only (see Tuning and earlier versions). The tuning script never loads forward-test data and scores the whole backtest as one account and each 9-month half. Every setting it tried is logged in the repository’s `reports/tune_learning_log.csv`. The plan and the pain point come from the rules version, tuned on the same backtest.
4. **The official run.** It is chosen by the same rule each time, on the backtest and ahead of the forward test: the backtest run closest to the median on both net P/L and drawdown (seed 0).

**Limits:**

- The forward test is not fully blind. The window was run for each of the four earlier versions, so it has now been run five times. The learning version ran on it once; two later re-runs only added counts to the output, and every trade came out identical.
- The agent keeps learning during the forward test, as a trader would, but no setting changes. With learning frozen at the end of the backtest it loses $129.85 per contract, so the result does not come from learning on forward-test data.
- On the 3.5 years never used to build or tune any version, it makes $2.52 per contract, so its losses come from the recent markets it was built and tuned on.
- The learning is a simple model of a beginner: one learned value per habit, updated after each choice. It learns which habits feel good, not how to trade better, and the entry rule never changes.
- The official run is a single draw, so the 40-run average (-$127.60 per contract) is the better estimate.
- The loss depends on the market. In 3 of the 14 six-month periods the average run made money, when stretched moves snapped back.
- Databento flags 22 days in the file as degraded. Their regular trading hours are complete, and neither test has trades on them.
- Four of the six forward-test months (June 26 to October 26, 2026) were also part of the first forward test on Serac’s first file, where earlier versions were run. A live forward test would be the cleanest check.

## Files and links

- **Full technical report (PDF):** 13 pages with every figure, how it learns and what it learned, the tuning and version details, the seven-year table, the data checks and the decision log of the worst week; sent with this write-up as TILT\_report.pdf.
- **Submission files:** stats summary, equity curves (CSV and chart), trade logs with real contract prices, daily P/L, all 40 runs, the seven-year table, the learning curves and the tuning log, in the repository’s `reports/serac_submission` folder.
- **Code:** [github.com/faustothiago213/tilt-trader](https://github.com/faustothiago213/tilt-trader) (public). The licensed market data is not included; `scripts/build_data.py` rebuilds it from Serac’s Databento file.
- **Interactive replay dashboard:** [Tilt Trading Desk](https://claude.ai/artifact/MbMM7TfXBVPdQZoSQsgGwz), which replays every decision with the trader’s thoughts, emotions and what it has learned so far. It opens for others only once it is shared from its Share menu.