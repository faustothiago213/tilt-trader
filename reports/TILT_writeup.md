# TILT: AI trading agent results

Thiago Fausto · December 27, 2026

## Summary

TILT lost **$97.96 per contract** in the six-month forward test (April 27 to October 26, 2026), with a profit factor of **0.71**, against a target of a $100 average net loss per contract.

TILT is an AI agent that trades E-mini S&P 500 futures (ES) like an inexperienced day trader. It uses one simple entry rule, then fear, hope and ego drive everything after the entry: it cuts winners early, drags its stops, averages down into losers, dumps trades at the point of maximum pain and revenge-trades. It ran on the 1-second ES data Serac provided, in a simulated $50,000 account with no commission or slippage, as Serac asked.

The forward test was run once, with every setting fixed on the 1.5-year backtest beforehand. Across 40 runs of the same agent, 90% lose money in the forward test, with a median of -$72.66 per contract.

## Results

In the forward test the emotional agent loses three times as much as a disciplined trader taking the same entries; in both periods it trades more and its daily results swing about twice as hard.

| Metric | Forward test (6 months) | Forward: disciplined twin | Backtest (1.5 years) | Backtest: disciplined twin |
| --- | --- | --- | --- | --- |
| Net P/L | -$28,212.50 | -$9,325.00 | -$27,912.50 | -$30,925.00 |
| Average net P/L per contract | -$97.96 | -$52.09 | -$40.45 | -$68.27 |
| Profit factor | 0.71 | 0.81 | 0.87 | 0.75 |
| Win / loss % | 67.4% / 32.6% | 41.3% / 58.7% | 69.7% / 30.3% | 39.1% / 60.9% |
| Average win / loss per contract | +$388 / -$836 | +$522 / -$457 | +$412 / -$836 | +$524 / -$448 |
| Largest loss per contract | -$1,506.25 | -$600.00 | -$1,612.50 | -$600.00 |
| Peak-to-valley drawdown | $33,812.50 | $12,700.00 | $44,875.00 | $39,612.50 |
| Contracts per day (all sessions / traded days) | 2.18 / 2.74 | 1.36 / 1.70 | 1.79 / 2.46 | 1.18 / 1.62 |
| Trades using 1 contract | 66% | 100% | 68% | 100% |
| Daily P/L: mean / standard deviation | -$214 / $1,377 | -$71 / $609 | -$72 / $1,169 | -$80 / $557 |
| Trades | 215 | 179 | 524 | 453 |

Forward test: April 27 to October 26, 2026. Backtest: October 28, 2024 to April 24, 2026. No commission or slippage is included; Serac applies costs on its side. The disciplined twin takes the same entries with a fixed 7-12 point stop and target and always 1 contract.

**Range across 40 runs.** The agent makes some choices at random, so it was also run 40 times. Forward loss per contract: median -$72.66, 10th to 90th percentile -$106.52 to -$8.89, with 90% of runs losing money. Backtest: median -$43.37 per contract, with 98% of runs losing money. The official run sits on the deeper side of the forward range.

## Equity curves

In the forward test the emotional agent finishes at -$28,212.50 against the disciplined twin’s -$9,325, losing three times as much on the same entries.

In the backtest both lose about the same in dollars (-$27,912.50 against -$30,925), but the emotional agent gets there with bigger daily swings and a deeper peak-to-valley drawdown ($44,875 against $39,612.50).

The charts show end-of-day equity from a $50,000 start; orange is the emotional agent, blue the disciplined twin.

![Forward test equity](figures/equity_forward.png)

![Backtest equity](figures/equity_backtest.png)

## Rules followed

The agent meets every rule from Serac’s November 3 email and Tyson Jensen’s December 20 changes; each was checked on every trade.

| Rule | How the agent meets it |
| --- | --- |
| One simple, consistent entry rule | Every planned trade uses the same top/bottom-picking rule. Chasing moves and switching to other systems are switched off. |
| Stops and targets of 7 to 12 points | All 215 forward and 524 backtest entries start with a 7-12 point stop and target. |
| Open stops and targets as far as wanted | After entry the agent drags its stop with no limit (on 92 forward trades) and sometimes pushes its target further away. |
| Exit at much more than planned when the pain gets too high, then jump the other way with no signal | 53 forward trades end at the agent’s pain point, 2-3x the planned loss or more; it then usually reverses direction with no setup. |
| Up to 2 contracts, usually 1 | Never more than 2 contracts; 66% of forward trades use 1. The second contract usually comes from averaging down into a loser. |
| No daily loss limit | None; the agent keeps trading through every drawdown, with no restrictions and no days off. |
| No slippage or commission | Both are zero; Serac applies costs on its side. |
| Backtest 1.5 years, forward-test the last 6 months with no optimization | Backtest October 28, 2024 to April 24, 2026; forward test April 27 to October 26, 2026, run once. |
| Average net loss of $100 or more per contract | -$97.96 per contract in the forward test (median -$72.66 across 40 runs). |

## How the agent works

TILT is a decision-making agent, not a chatbot: every 5 minutes it reads the market and its account, updates its emotional state, decides, and trades. Orders fill on the 1-second price data, and every decision is logged with the trader’s thought, confidence and emotions.

**The entry (the same every day).** Between 09:45 and 12:00 ET, when price is stretched more than 0.2x the day’s typical range away from VWAP and makes a new high (or low) of the day, the agent sells (or buys), expecting a snap back. That is classic beginner top and bottom picking. It takes at most two planned trades a day.

**What it does after entry** (forward-test counts):

- **Holds losers too long:** drags its stop away the moment price touches it (92 trades), pulls stops, averages down into the loser (61 times) and sometimes holds a loser overnight.
- **Dumps losers at the worst point:** exits when the loss reaches its pain point, 1.8-3.4x the planned risk (53 trades), then usually flips direction with no signal.
- **Cuts winners short:** grabs small profits before the target, more often when afraid or after losses (84 trades).
- **Revenge trades:** trades again right after a loss with no setup, sometimes doubled (39 times).
- **Gets overconfident:** after a winning streak takes an extra trade, adds a contract or pushes its target further away (18 times).

Its emotional state (confidence, fear, greed, tilt, hope and drawdown stress) rises and falls with wins and losses. When a held loser comes back, the habit of holding losers grows stronger, as it does in real beginners.

## Where the money went

Holding losers too long is the costliest habit in both periods: removing it alone would have cut the forward loss by $6,380 on average and the backtest loss by $11,287.

These figures come from switching off one habit at a time across 40 runs and comparing the average net P/L.

| Habit | Forward: average cost | Backtest: average cost |
| --- | --- | --- |
| Holds losers too long | $6,380 | $11,287 |
| Revenge trading | $5,116 | $2,376 |
| Cuts winners short | $1,722 | $3,861 |
| Escalates risk | $164 | saved $4,083 |
| Overconfidence | saved $37 | saved $3,440 |

Some habits sometimes pay off, as escalating risk and overconfidence did in the backtest. That occasional reward is what keeps a beginner repeating them.

## How it was tested, and limits

Every setting was fixed on the backtest before the forward test ran once, and nothing was changed afterwards.

1. **Data.** The 37 monthly 1-second files Serac provided were converted to 33.7 million price bars and checked against the provided 15-minute file: all 70,656 bars match.
2. **Execution.** Decisions happen at each 5-minute bar close. Orders fill on the next second’s first trade, stops at the worse of the stop price and that second’s open, and targets on touch.
3. **Choosing settings.** The entry window, the contract sizing and each emotional setting were chosen on the backtest only. A change was kept only when it helped in both halves of the backtest (October 2024 to July 2025, and July 2025 to April 2026), so it is less likely to be luck.
4. **The official run.** It is the backtest run closest to the median on both net P/L and drawdown, chosen before the forward test.

**Limits:**

- The -$97.96 per contract sits on the deeper side of the 40-run forward range; the median run loses $72.66 per contract.
- With no costs, how the agent exits changes the shape of its results (many small wins, a few huge losses, a low profit factor) much more than its average. The average loss comes mostly from the entry and from where the second contract goes, so -$100 per contract is close to the limit of this data without overfitting.
- Earlier versions of the agent were also run on the same six months, so a live market forward test would be the cleanest check.

## Files and links

- **Full technical report (PDF):** REPORT.pdf, sent with this write-up: every figure and the decision log of the worst week.
- **Submission files:** stats summary, equity curves (CSV and chart), trade logs and daily P/L for both periods, in the repository’s `reports/serac_submission` folder.
- **Code:** [github.com/faustothiago213/tilt-trader](https://github.com/faustothiago213/tilt-trader) (public). The licensed market data is not included; the scripts rebuild it from the provided files.
- **Interactive replay dashboard:** [Tilt Trading Desk](https://claude.ai/artifact/MbMM7TfXBVPdQZoSQsgGwz), which replays every decision with the trader’s thoughts and emotions. It opens for others only once it is shared from its Share menu.
