# TILT: an AI trader that makes human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months once with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, December 26, 2019 to December 24, 2026: 80.8 million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** $50,000 simulated, ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: 517/517 backtest and 216/216 forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, about 2-3x the planned loss (1.5-3.5x in the forward test, 2.3x typical), then often jumps straight back in with no signal, usually the other way.
* Up to 2 contracts at a time, usually 1: 66% of backtest and 69% of forward trades use 1 contract; the largest position was 2.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest December 26, 2024 to June 25, 2026; forward test June 26, 2026 to December 24, 2026, run once. The agent's code and settings are the ones built on Serac's first 3-year file; nothing was re-tuned for the new data.

## 1. Results

| Period / agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Contracts / session | Contracts / traded day | Trades with 1 contract | Daily P&L mean | Daily P&L std |
|---|---|---|---|---|---|---|---|---|---|---|
| Forward: official run | -$11,238 | -$39.71 | 0.89 | 66.7% | $19,450 | 2.18 | 2.70 | 69% | -$86 | $1,352 |
| Forward: average of 40 runs | -$29,384 | -$100.71 | 0.74 | 66.1% | $32,821 | 2.23 | 2.76 | 68% | -$226 | $1,532 |
| Forward: disciplined twin | -$16,512 | -$87.83 | 0.71 | 39.4% | $17,100 | 1.45 | 1.79 | 100% | -$127 | $667 |
| Backtest: official run | -$23,838 | -$34.55 | 0.89 | 68.1% | $43,725 | 1.78 | 2.45 | 66% | -$62 | $1,128 |
| Backtest: average of 40 runs | -$21,341 | -$31.44 | 0.90 | 69.6% | $42,589 | 1.74 | 2.39 | 68% | -$55 | $1,170 |
| Backtest: disciplined twin | -$25,462 | -$56.08 | 0.80 | 40.5% | $39,262 | 1.17 | 1.61 | 100% | -$66 | $568 |

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices.

* **Forward test, 40 runs of the same agent:** every run loses money. The average loss is **-$100.71 per contract** (median -$100.97; 10th to 90th percentile -$142.41 to -$54.46), and 58% of the runs lose $100 or more per contract.
* **Forward test, official run:** -$11,238 net, **-$39.71 per contract**, profit factor **0.89**. Average winner +$482 per contract, average loser -$906, largest loser -$1,675 per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it turned out to be the mildest of the 40 runs. A run's luck does not carry over from one period to the next, so the 40-run average is the better guide to what the agent does.
* **Backtest:** official run -$34.55 per contract, profit factor 0.89; average of 40 runs -$31.44 per contract; 92% of runs lose money.
* **The beginner signature:** it wins 67% of trades and still loses, because the average loser is about twice the average winner. It cuts winners early (53 forward trades in the official run), drags stops, averages down, and dumps losers at the point of maximum pain (53 trades).

![Forward equity](figures/equity_forward.png)

![Backtest equity](figures/equity_backtest.png)

## 2. Seven years of data

Serac's new file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh $50,000 account, with 40 runs per period and the disciplined twin alongside.

![Seven years](figures/history.png)

| Six months | Data | Average of 40 runs, per contract | Runs losing | Official run, per contract | Twin, per contract |
|---|---|---|---|---|---|
| Dec 2019 to Jun 2020 | New | +$5 | 52% | -$7 | +$20 |
| Jun 2020 to Dec 2020 | New | +$31 | 22% | +$39 | +$47 |
| Dec 2020 to Jun 2021 | New | -$9 | 62% | -$9 | -$53 |
| Jun 2021 to Dec 2021 | New | -$39 | 92% | -$55 | -$90 |
| Dec 2021 to Jun 2022 | New | -$28 | 75% | +$35 | -$84 |
| Jun 2022 to Dec 2022 | New | +$30 | 35% | -$18 | +$14 |
| Dec 2022 to Jun 2023 | New | -$39 | 92% | -$44 | -$29 |
| Jun 2023 to Dec 2023 | Partly new | -$20 | 78% | -$55 | -$41 |
| Dec 2023 to Jun 2024 | First file | -$23 | 80% | -$53 | +$29 |
| Jun 2024 to Dec 2024 | First file | -$9 | 72% | -$38 | +$2 |
| Dec 2024 to Jun 2025 | Backtest | -$50 | 82% | -$52 | -$64 |
| Jun 2025 to Dec 2025 | Backtest | -$90 | 100% | -$93 | -$127 |
| Dec 2025 to Jun 2026 | Backtest | +$34 | 18% | +$112 | +$17 |
| Jun 2026 to Dec 2026 | Forward test | -$101 | 100% | -$40 | -$88 |

*Data:* New = before Serac's first file, never seen by the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest and Forward test = the official windows.

* **Over all 14 periods** the agent loses **-$24.82 per contract** (560 runs pooled); 69% of runs lose money, and the average run loses in 10 of the 14 periods.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): -$8.53 per contract, and the average run loses in 4 of 7 periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. The average run made money in 4 periods (H1 '20, H2 '20, H2 '22, H1 '26); the worst period in the file is H2 '26 (-$100.71 per contract), which is the forward test.
* **Emotions versus discipline:** the average emotional run loses more than the twin in 8 of the 14 periods, and over all 7 years it loses $76,284 in total against the twin's $69,762. It spreads that loss over more contracts, so per contract the twin loses more (-$33.09 against the agent's -$24.82). The habits turn the loss into many small wins and a few huge losses.

## 3. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved.

**The entry (one rule, every day):** top and bottom picking before noon. Between 09:45 and 12:00 ET, when price is stretched more than 0.2x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most two plan trades a day. The stop is 0.15x the daily range and the target 1.2x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns. A loser that comes back strengthens a habit variable, which makes the next stop drag more likely.

**The habits:**

| Habit | What the agent does | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
| Lets losers run | When price touches its stop it usually drags it another 1R on the spot, as often as it likes; it pulls stops, averages down into the loser (the usual reason for a 2nd contract), holds losers overnight, then dumps the trade at its pain point (set at 1.8-3.4x the planned risk, lower when afraid) | 507 / 197 | -$5,078 / -$15,142 |
| Cuts winners short | Once a trade is +0.25R it grabs the profit early, more often when afraid, after losses, or when the trade gives back gains | 158 / 53 | -$7,910 / +$4,469 |
| Revenge trading | Right after a loss it trades again with no setup, sometimes doubled; after a pain exit it usually jumps the other way | 91 / 34 | +$1,642 / -$3,455 |
| Overconfidence | After a winning streak it takes an extra trade, sometimes adds a contract, and near the target it pushes the target further away | 50 / 22 | -$6 / -$1,825 |
| Escalates risk | Deep in a drawdown it occasionally adds a contract to make it back faster | 12 / 7 | +$3,414 / -$878 |

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 4. Where the money went

![Damage ledger](figures/damage.png)

![Ablation](figures/ablation.png)

The ablation switches one habit off at a time across 40 runs. In the forward test, habits that cost money on average: Lets losers run (-$15,142), Revenge trading (-$3,455), Overconfidence (-$1,825), Escalates risk (-$878). Habits that happened to pay: Cuts winners short (+$4,469). A habit that sometimes pays, like a held loser coming back, is how beginners get hooked on it.

**Why the loss per contract is where it is:** with no costs, exits and stop management change the shape of the results (many small wins, a few huge losses, a low profit factor) but barely move the average on their own. The average loss per contract comes mostly from the entry and from which trades get the extra contracts. The morning top-pick entry loses on its own (the twin loses -$87.83 per contract in the forward test and -$33.09 over the 7 years); the emotional agent adds its second contract mostly by averaging down into losers. These settings were chosen on the earlier backtest window only, checked separately on its two halves, and kept only when both halves agreed.

![Monte Carlo](figures/mc_forward.png)

![Emotions](figures/emotions_forward.png)

## 5. Anatomy of the worst week (2026-07-29 to 2026-08-04, -$9,350)

From the forward-test decision log of the official run:

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
| 07-29 10:10 | Way too stretched, this has to snap back. BUY 1 @ 7423.75, stop 7414.0, target 7435.5. | 81% |  |
| 07-29 10:15 | Down -$475. Not taking the loss here, that would lock it in. Stop goes to 7404.25. | 73% | Lets losers run |
| 07-29 10:25 | Buffett says buy when others are fearful. Adding 1. Break-even is closer now, right? | 81% | Lets losers run |
| 07-29 10:30 | If I get stopped here it'll reverse right after, it always does. Stop to 7394.5. | 73% | Lets losers run |
| 07-29 10:42 | *Exit 2 @ 7395.25: -$2,200 (panic)* | | |
| 07-29 10:45 | I CAN'T TAKE THIS. Get me out! -$2,200. I'm done. | 68% | Lets losers run |
| 07-29 11:40 | Way too stretched, this has to snap back. BUY 1 @ 7395.75, stop 7386.0, target 7407.5. | 67% |  |
| 07-29 12:00 | If I get stopped here it'll reverse right after, it always does. Stop to 7376.25. | 60% | Lets losers run |
| 07-29 12:05 | *Exit 1 @ 7381.00: -$738 (panic)* | | |
| 07-29 12:10 | I CAN'T TAKE THIS. Get me out! -$738. I'm done. | 57% | Lets losers run |
| 07-30 10:00 | Nothing goes in a straight line. SELL 1 at 7439.5, stop 7450.0, target 7427.5. This is the turn. | 56% |  |
| 07-30 10:11 | *Exit 1 @ 7427.50: +$600 (target)* | | |
| 07-30 10:15 | Closing bell exit, +$600. Being patient actually paid. | 68% |  |
| 07-30 11:15 | Way too stretched, this has to snap back. BUY 1 @ 7401.5, stop 7391.0, target 7413.5. | 67% |  |
| 07-30 11:20 | *Exit 1 @ 7407.75: +$312 (cut_winner)* | | |
| 07-30 11:20 | That's enough. Nobody ever went broke taking a profit. Closed for +$312. | 81% | Cuts winners short |
| 07-31 09:50 | Way too stretched, this has to snap back. BUY 1 @ 7474.25, stop 7463.75, target 7486.25. | 76% |  |
| 07-31 10:05 | If I get stopped here it'll reverse right after, it always does. Stop to 7453.25. | 68% | Lets losers run |
| 07-31 10:04 | *Exit 1 @ 7457.50: -$838 (panic)* | | |
| 07-31 10:05 | I CAN'T TAKE THIS. Get me out! -$838. I'm done. | 66% | Lets losers run |
| 07-31 10:05 | Nothing goes in a straight line. BUY 1 at 7454.25, stop 7443.75, target 7466.25. This is the turn. | 66% |  |
| 07-31 10:10 | If I get stopped here it'll reverse right after, it always does. Stop to 7433.25. | 59% | Lets losers run |
| 07-31 10:08 | *Exit 1 @ 7438.50: -$788 (panic)* | | |
| 07-31 10:10 | I CAN'T TAKE THIS. Get me out! -$788. I'm done. | 56% | Lets losers run |
| 07-31 10:10 | Flip! If it won't come back I'll ride it. SELL 1 at 7442.5 and I'll make it all back on this one. | 81% | Revenge trading |
| 07-31 10:14 | *Exit 1 @ 7430.50: +$600 (target)* | | |
| 07-31 10:15 | Target hit, exactly like the plan. +$600. | 67% | Revenge trading |
| 08-03 10:00 | Nothing goes in a straight line. SELL 1 at 7587.75, stop 7598.75, target 7575.75. This is the turn. | 64% |  |

## 6. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, 92,490,817 records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: 80,830,651 one-second bars, 29 contracts, 28 rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Rerunning the submitted agent on the old windows with the new data reproduces all 1,371 submitted trades exactly. Databento marks 22 dates as degraded; their trading hours are complete, no forward-test trade falls on them, and 2 of 517 backtest trades do (-$34.55 per contract with them, -$35.35 without).
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **No optimization.** The entry, its morning window, the sizing and every emotional parameter were chosen on the earlier backtest window (October 2024 to April 2026) and frozen before the new data arrived; nothing was changed for this run. The official run is picked by the same rule as before, on the new backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed 16). The forward test was then run once.
4. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade.
5. **Caveat.** Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test, where earlier versions of the agent ran. October 27 to December 24, 2026 and everything before October 27, 2023 are new to the agent.

## 7. Reproduce

```
pip install -r requirements.txt
python scripts/build_data.py --dbn glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/calibrate.py        # official seed, backtest only
python scripts/run_all.py          # backtest + forward + 40-run Monte Carlo + ablation
python scripts/run_history.py      # every six-month period of the 7 years
python scripts/make_report.py      # this report
python scripts/make_submission.py  # stats, equity curves, trade logs, daily P&L for Serac
python scripts/serve_live.py --feed replay --start 2026-06-26 --speed 60   # live demo
```
