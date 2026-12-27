# TILT: an AI trader that makes human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months once with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, December 26, 2019 to December 24, 2026: 80.8 million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** $100,000 simulated (no run goes below zero), ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: 352/352 backtest and 149/149 forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, about 2-3x the planned loss (1.5-3.7x in the forward test, 2.4x typical), then often jumps straight back in with no signal, usually the other way.
* Up to 2 contracts at a time, usually 1: 62% of backtest and 64% of forward trades use 1 contract; the largest position was 2.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest December 26, 2024 to June 25, 2026; forward test June 26, 2026 to December 24, 2026. The agent was re-tuned on December 27 on the backtest only, then the forward test was run once (section 2).

## 1. Results

| Period / agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Contracts / session | Contracts / traded day | Trades with 1 contract | Daily P&L mean | Daily P&L std |
|---|---|---|---|---|---|---|---|---|---|---|
| Forward: official run | -$43,050 | -$212.07 | 0.58 | 63.1% | $43,050 | 1.56 | 2.23 | 64% | -$331 | $1,581 |
| Forward: average of 40 runs | -$32,989 | -$158.62 | 0.66 | 65.7% | $34,843 | 1.60 | 2.28 | 61% | -$254 | $1,481 |
| Forward: disciplined twin | -$17,962 | -$127.39 | 0.64 | 38.3% | $20,362 | 1.08 | 1.55 | 100% | -$138 | $612 |
| Backtest: official run | -$46,262 | -$95.19 | 0.76 | 68.2% | $59,162 | 1.26 | 2.21 | 62% | -$120 | $1,208 |
| Backtest: average of 40 runs | -$48,514 | -$99.76 | 0.75 | 68.2% | $59,901 | 1.25 | 2.20 | 61% | -$125 | $1,203 |
| Backtest: disciplined twin | -$12,912 | -$39.61 | 0.87 | 44.5% | $28,650 | 0.84 | 1.48 | 100% | -$33 | $523 |

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices.

* **Forward test, 40 runs of the same agent:** every run loses money. The average loss is **-$158.62 per contract** (median -$155.64; 10th to 90th percentile -$203.07 to -$111.78), and 95% of the runs lose $100 or more per contract.
* **Forward test, official run:** -$43,050 net, **-$212.07 per contract**, profit factor **0.58**. Average winner +$508 per contract, average loser -$1,077, largest loser -$1,675 per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it is number 3 of 40 by loss per contract (1 = biggest loss). A run's luck does not carry over from one period to the next, so the 40-run average is the better guide to what the agent does.
* **Backtest:** official run -$95.19 per contract, profit factor 0.76; average of 40 runs -$99.76 per contract; 100% of runs lose money.
* **The beginner signature:** it wins 63% of trades and still loses, because the average loser is 2.1 times the average winner. It cuts winners early (38 forward trades in the official run), drags stops, averages down, and dumps losers at the point of maximum pain (44 trades).

![Forward equity](figures/equity_forward.png)

![Backtest equity](figures/equity_backtest.png)

## 2. Re-tuning on the backtest

The first run on the 7-year data used the agent exactly as submitted. Afterwards it was re-tuned on December 27, on the backtest window only. The tuning script never loads the forward window. It splits the backtest into two 9-month halves, uses its own random seeds (1000 and up, never the 40 evaluation seeds), and keeps a change only if it makes both halves lose more. It tried 67 settings (`reports/retune_log.csv`) and kept four. The strength of every emotion is unchanged.

| Setting | Before | After |
|---|---|---|
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET |
| Initial stop | 0.15x the daily range (9.7 points on average) | 0.20x (11.1 points on average), still clipped to 7-12 |
| Base chance of dragging the stop when price touches it | 0.45 | 0.70 |
| Tendency to average down into a loser | 0.60 | 1.00 |
| Simulated account | $50,000 | $100,000, so that no run goes below zero (stress is still measured in dollars and peaks at a $7,500 drawdown) |

|  | Before re-tune | After re-tune |
|---|---|---|
| Forward: average of 40 runs, per contract | -$100.71 | -$158.62 |
| Forward: runs losing $100 or more per contract | 23 of 40 | 38 of 40 |
| Forward: official run, per contract | -$39.71 (seed 16) | -$212.07 (seed 31) |
| Forward: profit factor, average of 40 runs | 0.74 | 0.66 |
| Backtest: average of 40 runs, per contract | -$31.44 | -$99.76 |
| Backtest: official run, per contract | -$34.55 | -$95.19 |
| Disciplined twin, per contract (forward / backtest) | -$87.83 / -$56.08 | -$127.39 / -$39.61 |
| Seven years, all 14 periods, per contract | -$24.82 | -$52.94 |
| The 3.5 years never used to build or tune it, per contract | -$8.53 | -$12.72 |
| Trades with 1 contract (forward, average of 40 runs) | 68% | 61% |
| Contracts per session (forward, average of 40 runs) | 2.23 | 1.60 |

**What to keep in mind:** the forward test is no longer fully blind. The first agent's forward result on these dates was known when the re-tune was requested. The tuning used only backtest data, and the official run was picked on the backtest by the same rule as before, but the forward numbers should be read with that in mind. The fairest check is the 3.5 years that were never used to build or tune the agent: there the re-tuned agent loses -$12.72 per contract against -$8.53 before, so most of the extra loss comes from the recent market it was tuned on.

## 3. Seven years of data

Serac's new file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh $100,000 account, with 40 runs per period and the disciplined twin alongside.

![Seven years](figures/history.png)

| Six months | Data | Average of 40 runs, per contract | Runs losing | Official run, per contract | Twin, per contract |
|---|---|---|---|---|---|
| Dec 2019 to Jun 2020 | New | +$56 | 12% | +$50 | +$69 |
| Jun 2020 to Dec 2020 | New | -$45 | 85% | -$44 | +$9 |
| Dec 2020 to Jun 2021 | New | -$46 | 85% | -$126 | -$80 |
| Jun 2021 to Dec 2021 | New | -$51 | 85% | -$78 | -$57 |
| Dec 2021 to Jun 2022 | New | -$62 | 82% | -$15 | -$106 |
| Jun 2022 to Dec 2022 | New | +$137 | 0% | +$75 | +$67 |
| Dec 2022 to Jun 2023 | New | -$49 | 85% | -$30 | -$9 |
| Jun 2023 to Dec 2023 | Partly new | -$48 | 82% | +$14 | -$21 |
| Dec 2023 to Jun 2024 | First file | -$21 | 70% | -$13 | +$13 |
| Jun 2024 to Dec 2024 | First file | -$63 | 90% | -$30 | -$75 |
| Dec 2024 to Jun 2025 | Backtest | -$122 | 98% | -$111 | -$32 |
| Jun 2025 to Dec 2025 | Backtest | -$163 | 100% | -$168 | -$143 |
| Dec 2025 to Jun 2026 | Backtest | -$27 | 72% | -$3 | +$44 |
| Jun 2026 to Dec 2026 | Forward test | -$159 | 100% | -$212 | -$127 |

*Data:* New = before Serac's first file, never used to build or tune the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest = the official backtest, also used for the re-tune. Forward test = the official forward window.

* **Over all 14 periods** the agent loses **-$52.94 per contract** (560 runs pooled); 75% of runs lose money, and the average run loses in 12 of the 14 periods.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): -$12.72 per contract, and the average run loses in 5 of 7 periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. The average run made money in 2 periods (H1 '20, H2 '22); the worst period in the file is H2 '25 (-$162.80 per contract); the forward test is next (-$158.62).
* **Emotions versus discipline:** the average emotional run loses more than the twin in 10 of the 14 periods, and over all 7 years it loses $115,787 in total against the twin's $51,975, and more per contract too (-$52.94 against the twin's -$34.24). The habits turn the loss into many small wins and a few huge losses.

## 4. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved.

**The entry (one rule, every day):** top and bottom picking early in the session. Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most 2 plan trades a day. The stop is 0.20x the daily range and the target 1.2x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns. A loser that comes back strengthens a habit variable, which makes the next stop drag more likely.

**The habits:**

| Habit | What the agent does | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
| Lets losers run | When price touches its stop it usually drags it another 1R on the spot, as often as it likes; it pulls stops, averages down into the loser (the usual reason for a 2nd contract), holds losers overnight, then dumps the trade at its pain point (set at 1.8-3.4x the planned risk, lower when afraid) | 385 / 170 | -$32,856 / -$19,047 |
| Cuts winners short | Once a trade is +0.25R it grabs the profit early, more often when afraid, after losses, or when the trade gives back gains | 111 / 38 | -$9,994 / -$242 |
| Revenge trading | Right after a loss it trades again with no setup, sometimes doubled; after a pain exit it usually jumps the other way | 62 / 31 | -$5,981 / -$5,749 |
| Overconfidence | After a winning streak it takes an extra trade, sometimes adds a contract, and near the target it pushes the target further away | 15 / 5 | -$1,502 / -$1,758 |
| Escalates risk | Deep in a drawdown it occasionally adds a contract to make it back faster | 8 / 2 | -$598 / -$2,376 |

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 5. Where the money went

![Damage ledger](figures/damage.png)

![Ablation](figures/ablation.png)

The ablation switches one habit off at a time across 40 runs. In the forward test, habits that cost money on average: Lets losers run (-$19,047), Cuts winners short (-$242), Revenge trading (-$5,749), Overconfidence (-$1,758), Escalates risk (-$2,376). None of them paid on average, though a held loser that comes back or a revenge trade that wins pays on the day, which is how beginners get hooked.

**Why the loss per contract is where it is:** the entry sets the baseline. The twin takes the same entries with no emotions and loses -$127.39 per contract in the forward test (-$39.61 in the backtest, -$34.24 over the 7 years). The habits add the rest: switching all of them off would cut the average forward loss by $15,027, and holding losers (dragging stops, averaging down, then dumping at the pain point) is the biggest part. Averaging down is also where most second contracts come from, so the biggest positions sit in the worst trades.

![Monte Carlo](figures/mc_forward.png)

![Emotions](figures/emotions_forward.png)

## 6. Anatomy of the worst week (2026-06-26 to 2026-07-02, -$11,012)

From the forward-test decision log of the official run:

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
| 06-26 10:00 | Way too stretched, this has to snap back. SELL 1 @ 7401.25, stop 7413.25, target 7389.25. | 50% |  |
| 06-26 10:04 | If I get stopped here it'll reverse right after, it always does. Stop to 7425.25. | 45% | Lets losers run |
| 06-26 10:06 | *Exit 1 @ 7421.50: -$1,012 (panic)* | | |
| 06-26 10:10 | I CAN'T TAKE THIS. Get me out! -$1,012. I'm done. | 40% | Lets losers run |
| 06-26 10:10 | Flip! If it won't come back I'll ride it. BUY 1 at 7423.0 and I'll make it all back on this one. | 65% | Revenge trading |
| 06-26 10:20 | *Exit 1 @ 7435.00: +$600 (target)* | | |
| 06-26 10:25 | Target hit, exactly like the plan. +$600. | 51% | Revenge trading |
| 06-29 10:10 | Way too stretched, this has to snap back. BUY 1 @ 7439.5, stop 7427.5, target 7451.5. | 51% |  |
| 06-29 10:12 | I'll give it a little more room, to 7415.5. It's a good trade, it just needs time. | 46% | Lets losers run |
| 06-29 10:14 | *Exit 1 @ 7416.75: -$1,138 (panic)* | | |
| 06-29 10:15 | I CAN'T TAKE THIS. Get me out! -$1,138. I'm done. | 40% | Lets losers run |
| 06-29 10:15 | Nothing goes in a straight line. BUY 1 at 7415.5, stop 7403.5, target 7427.5. This is the turn. | 40% |  |
| 06-29 10:16 | *Exit 1 @ 7427.50: +$600 (target)* | | |
| 06-29 10:20 | Target hit, exactly like the plan. +$600. | 52% |  |
| 06-30 10:00 | Way too stretched, this has to snap back. SELL 1 @ 7526.75, stop 7538.75, target 7514.75. | 51% |  |
| 06-30 10:31 | I'll give it a little more room, to 7550.75. It's a good trade, it just needs time. | 46% | Lets losers run |
| 06-30 11:25 | Buffett says buy when others are fearful. Adding 1. Break-even is closer now, right? | 51% | Lets losers run |
| 06-30 12:06 | Price is right at my stop. They're just running stops before the real move. Moving it to 7562.75. | 46% | Lets losers run |
| 06-30 15:08 | *Exit 2 @ 7562.50: -$2,950 (panic)* | | |
| 06-30 15:10 | I CAN'T TAKE THIS. Get me out! -$2,950. I'm done. | 38% | Lets losers run |
| 06-30 15:15 | Flip! If it won't come back I'll ride it. BUY 1 at 7564.5 and I'll make it all back on this one. | 63% | Revenge trading |
| 06-30 15:55 | *Exit 1 @ 7560.25: -$212 (eod)* | | |
| 06-30 15:55 | End of day, closed for -$212. Tomorrow's another day. | 31% | Revenge trading |
| 07-01 10:00 | Nothing goes in a straight line. SELL 1 at 7536.75, stop 7548.75, target 7524.75. This is the turn. | 31% |  |
| 07-01 10:11 | Price is right at my stop. They're just running stops before the real move. Moving it to 7560.75. | 28% | Lets losers run |
| 07-01 10:15 | It's cheaper now, better price than my entry! Adding 1 more. Avg is 7543.25 now. | 31% | Lets losers run |
| 07-01 11:04 | If I get stopped here it'll reverse right after, it always does. Stop to 7572.75. | 29% | Lets losers run |
| 07-01 11:19 | *Exit 2 @ 7569.50: -$2,625 (panic)* | | |

## 7. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, 92,490,817 records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: 80,830,651 one-second bars, 29 contracts, 28 rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Rerunning the agent as first submitted on the old windows with the new data reproduces all 1,371 submitted trades exactly. Databento marks 22 dates as degraded; their trading hours are complete, and no trade in either test falls on them.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **Tuning.** The entry, the sizing and every emotional parameter were first chosen on the earlier backtest window (October 2024 to April 2026). On December 27 four plan settings were re-tuned on the new backtest only (section 2): `scripts/retune.py` never loads the forward window, tests each change on the backtest's two 9-month halves with seeds 1000 and up, and keeps it only if both halves agree. The official run is picked by the same rule as before, on the backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed 31). The forward test was then run once.
4. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade.
5. **Caveats.** The forward test is not fully blind: the first agent's forward result on these dates was known before the re-tune was requested. Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test on Serac's first file. December 2019 to June 2023 was never used to build or tune the agent. The results of the agent before the re-tune are kept in `reports/before_retune/`.

## 8. Reproduce

```
pip install -r requirements.txt
python scripts/build_data.py --dbn glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/retune.py '{"name": "current"}'   # tuning harness: backtest halves only
python scripts/calibrate.py        # official seed, backtest only
python scripts/run_all.py          # backtest + forward + 40-run Monte Carlo + ablation
python scripts/run_history.py      # every six-month period of the 7 years
python scripts/check_degraded.py   # trades on Databento's degraded dates
python scripts/make_report.py      # this report
python scripts/make_submission.py  # stats, equity curves, trade logs, daily P&L for Serac
python scripts/serve_live.py --feed replay --start 2026-06-26 --speed 60   # live demo
```
