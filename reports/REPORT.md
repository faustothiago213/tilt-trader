# TILT: an AI trader that makes human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months once with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, December 26, 2019 to December 24, 2026: 80.8 million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** $100,000 simulated (no run goes below zero), ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: 320/320 backtest and 143/143 forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, never less than double the planned loss (2.0-3.2x per contract in the forward test, 2.6x typical, up to 6.4x the planned dollars after averaging down), then often jumps back in with no signal, usually the other way.
* Up to 2 contracts at a time, usually 1: 93% of forward and 95% of backtest trades start with 1; the second contract mostly comes from averaging down into a loser. Counting those adds, 52% of forward and 58% of backtest trades stay at 1. Never more than 2.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest December 26, 2024 to June 25, 2026; forward test June 26, 2026 to December 24, 2026. The agent was re-tuned on December 27 on the backtest only, and on December 28 its pain point was fixed to match Serac's rule (section 2).

## 1. Results

| Period / agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Contracts / session | Contracts / traded day | Trades with 1 contract | Daily P&L mean | Daily P&L std |
|---|---|---|---|---|---|---|---|---|---|---|
| Forward: official run | -$27,338 | -$129.56 | 0.74 | 69.9% | $32,150 | 1.62 | 2.32 | 52% | -$210 | $1,741 |
| Forward: average of 40 runs | -$31,494 | -$154.20 | 0.69 | 68.8% | $34,159 | 1.56 | 2.23 | 58% | -$242 | $1,690 |
| Forward: disciplined twin | -$17,962 | -$127.39 | 0.64 | 38.3% | $20,362 | 1.08 | 1.55 | 100% | -$138 | $612 |
| Backtest: official run | -$31,088 | -$68.63 | 0.83 | 71.9% | $45,500 | 1.17 | 2.06 | 58% | -$80 | $1,340 |
| Backtest: average of 40 runs | -$31,816 | -$68.77 | 0.84 | 71.9% | $46,841 | 1.19 | 2.09 | 58% | -$82 | $1,297 |
| Backtest: disciplined twin | -$12,912 | -$39.61 | 0.87 | 44.5% | $28,650 | 0.84 | 1.48 | 100% | -$33 | $523 |

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices.

* **Forward test, 40 runs of the same agent:** every run loses money. The average loss is **-$154.20 per contract** (median -$151.50; 10th to 90th percentile -$226.34 to -$92.09), and 88% of the runs lose $100 or more per contract.
* **Forward test, official run:** -$27,338 net, **-$129.56 per contract**, profit factor **0.74**. Average winner +$551 per contract, average loser -$1,300, largest loser -$1,931 per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it is number 27 of 40 by loss per contract (1 = biggest loss). A run's luck does not carry over from one period to the next, so the 40-run average is the better guide to what the agent does.
* **Backtest:** official run -$68.63 per contract, profit factor 0.83; average of 40 runs -$68.77 per contract; 98% of runs lose money. The official run's largest loser was -$3,675 per contract, on a long it held from Friday afternoon over the weekend: the market opened Sunday evening 62 points below Friday's last price, and its stop filled at the open.
* **The beginner signature:** it wins 70% of trades and still loses, because the average loser is 2.4 times the average winner. It cuts winners early (41 forward trades in the official run), drags stops, averages down, and dumps losers at the point of maximum pain (32 trades).

![Forward equity](figures/equity_forward.png)

![Backtest equity](figures/equity_backtest.png)

## 2. Re-tuning on the backtest, and the pain-point fix

The first run on the 7-year data used the agent exactly as submitted. Afterwards it was re-tuned on December 27, on the backtest window only. The tuning script never loads the forward window. It splits the backtest into two 9-month halves, uses its own random seeds (1000 and up, never the 40 evaluation seeds), and keeps a change only if it makes both halves lose more. It tried 67 settings (`reports/retune_log.csv`) and kept four. The strength of every emotion is unchanged.

On December 28 an audit against Serac's rules found that fear could pull the pain point below double the planned loss: in the re-tuned agent's forward test, 21 of its 44 pain exits lost less than double the planned loss per contract. Serac's email says the agent exits "with double, triple, or much more than planned", so the pain point now never falls below 2x. Nothing else changed. Before this fix the re-tuned agent averaged -$158.62 per contract in the forward test and -$99.76 in the backtest. The fix lowers the backtest loss: the agent now holds losers further, so more of them come back (over the same 40 backtest runs the win rate rises from 68% to 72%), while the losers it does dump are bigger (average loser -$983 before, -$1,111 after, per contract). The tuning harness then tried 5 more settings on the backtest only (same log, round "painfix"); none made both halves lose more, so no other setting was changed.

| Setting | Before | After |
|---|---|---|
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET |
| Initial stop | 0.15x the daily range (9.7 points on average) | 0.20x (11.1 points on average), still clipped to 7-12 |
| Base chance of dragging the stop when price touches it | 0.45 | 0.70 |
| Tendency to average down into a loser | 0.60 | 1.00 |
| Pain point (loss at which it dumps the trade) | 1.8-3.4x the planned risk, lower when afraid (down to about 1.2x) | 2-3.4x, closer to 2x when afraid, never below (December 28 fix) |
| Simulated account | $50,000 | $100,000, so that no run goes below zero (stress is still measured in dollars and peaks at a $7,500 drawdown) |

|  | First version (as submitted) | Re-tuned, before the pain-point fix | Final agent |
|---|---|---|---|
| Forward: average of 40 runs, per contract | -$100.71 | -$158.62 | -$154.20 |
| Forward: runs losing $100 or more per contract | 23 of 40 | 38 of 40 | 35 of 40 |
| Forward: official run, per contract | -$39.71 (seed 16) | -$212.07 (seed 31) | -$129.56 (seed 24) |
| Forward: profit factor, average of 40 runs | 0.74 | 0.66 | 0.69 |
| Backtest: average of 40 runs, per contract | -$31.44 | -$99.76 | -$68.77 |
| Backtest: official run, per contract | -$34.55 | -$95.19 | -$68.63 |
| Disciplined twin, per contract (forward / backtest) | -$87.83 / -$56.08 | -$127.39 / -$39.61 | -$127.39 / -$39.61 |
| Seven years, all 14 periods, per contract | -$24.82 | -$52.94 | -$45.21 |
| The 3.5 years never used to build or tune it, per contract | -$8.53 | -$12.72 | -$4.83 |
| Trades with 1 contract (forward, average of 40 runs) | 68% | 61% | 58% |
| Contracts per session (forward, average of 40 runs) | 2.23 | 1.60 | 1.56 |

**What to keep in mind:** the forward test is no longer fully blind. The first agent's forward result on these dates was known when the re-tune was requested, and the re-tuned agent's result was known when the pain-point fix was made, so the forward window has now been run three times. The tuning used only backtest data, and the official run was picked on the backtest by the same rule as before, but the forward numbers should be read with that in mind. The fairest check is the 3.5 years that were never used to build or tune the agent: there the final agent loses -$4.83 per contract against -$8.53 for the first version.

## 3. Seven years of data

Serac's new file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh $100,000 account, with 40 runs per period and the disciplined twin alongside.

![Seven years](figures/history.png)

| Six months | Data | Average of 40 runs, per contract | Runs losing | Official run, per contract | Twin, per contract |
|---|---|---|---|---|---|
| Dec 2019 to Jun 2020 | New | +$73 | 12% | +$124 | +$69 |
| Jun 2020 to Dec 2020 | New | -$53 | 90% | -$76 | +$9 |
| Dec 2020 to Jun 2021 | New | -$35 | 75% | -$75 | -$80 |
| Jun 2021 to Dec 2021 | New | -$41 | 78% | -$63 | -$57 |
| Dec 2021 to Jun 2022 | New | -$51 | 78% | +$1 | -$106 |
| Jun 2022 to Dec 2022 | New | +$150 | 0% | +$232 | +$67 |
| Dec 2022 to Jun 2023 | New | -$49 | 88% | -$107 | -$9 |
| Jun 2023 to Dec 2023 | Partly new | -$49 | 82% | -$47 | -$21 |
| Dec 2023 to Jun 2024 | First file | -$32 | 82% | -$51 | +$13 |
| Jun 2024 to Dec 2024 | First file | -$84 | 98% | -$100 | -$75 |
| Dec 2024 to Jun 2025 | Backtest | -$50 | 75% | +$10 | -$32 |
| Jun 2025 to Dec 2025 | Backtest | -$133 | 100% | -$52 | -$143 |
| Dec 2025 to Jun 2026 | Backtest | -$39 | 72% | -$56 | +$44 |
| Jun 2026 to Dec 2026 | Forward test | -$154 | 100% | -$130 | -$127 |

*Data:* New = before Serac's first file, never used to build or tune the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest = the official backtest, also used for the re-tune. Forward test = the official forward window.

* **Over all 14 periods** the agent loses **-$45.21 per contract** (560 runs pooled); 74% of runs lose money, and the average run loses in 12 of the 14 periods.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): -$4.83 per contract, and the average run loses in 5 of 7 periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. The average run made money in 2 periods (H1 '20, H2 '22); the worst period in the file is H2 '26 (-$154.20 per contract), which is the forward test.
* **Emotions versus discipline:** the average emotional run loses more than the twin in 10 of the 14 periods, and over all 7 years it loses $96,536 in total against the twin's $51,975, and more per contract too (-$45.21 against the twin's -$34.24). The habits turn the loss into many small wins and a few huge losses.

## 4. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved.

**The entry (one rule, every day):** top and bottom picking early in the session. Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most 2 plan trades a day. The stop is 0.20x the daily range and the target 1.2x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns. A loser that comes back strengthens a habit variable, which makes the next stop drag more likely.

**The habits:**

| Habit | What the agent does | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
| Lets losers run | When price touches its stop it usually drags it another 1R on the spot, as often as it likes; it pulls stops, averages down into the loser (the usual reason for a 2nd contract), holds losers overnight, then dumps the trade at its pain point (set at 2-3.4x the planned risk, closer to 2x when afraid but never below it) | 426 / 214 | -$16,159 / -$17,551 |
| Cuts winners short | Once a trade is +0.25R it grabs the profit early, more often when afraid, after losses, or when the trade gives back gains | 99 / 41 | -$6,179 / -$2,172 |
| Revenge trading | Right after a loss it trades again with no setup, sometimes doubled; after a pain exit it usually jumps the other way | 41 / 29 | +$9,514 / -$2,913 |
| Overconfidence | After a winning streak it takes an extra trade, sometimes adds a contract, and near the target it pushes the target further away | 14 / 7 | +$6,168 / +$312 |
| Escalates risk | Deep in a drawdown it occasionally adds a contract to make it back faster | 8 / 4 | +$4,799 / -$124 |

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 5. Where the money went

![Damage ledger](figures/damage.png)

![Ablation](figures/ablation.png)

The ablation switches one habit off at a time across 40 runs. In the forward test, habits that cost money on average: Lets losers run (-$17,551), Cuts winners short (-$2,172), Revenge trading (-$2,913), Escalates risk (-$124). Habits that happened to pay: Overconfidence (+$312). A habit that sometimes pays, like a held loser coming back, is how beginners get hooked on it.

**Why the loss per contract is where it is:** the entry sets the baseline. The twin takes the same entries with no emotions and loses -$127.39 per contract in the forward test (-$39.61 in the backtest, -$34.24 over the 7 years). The habits add the rest: switching all of them off would cut the average forward loss by $13,532, and holding losers (dragging stops, averaging down, then dumping at the pain point) is the biggest part. Averaging down is also where most second contracts come from, so the biggest positions sit in the worst trades.

![Monte Carlo](figures/mc_forward.png)

![Emotions](figures/emotions_forward.png)

## 6. Anatomy of the worst week (2026-07-29 to 2026-08-04, -$15,638)

From the forward-test decision log of the official run:

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
| 07-29 10:10 | Way too stretched, this has to snap back. BUY 1 @ 7423.75, stop 7411.75, target 7435.75. | 85% |  |
| 07-29 10:13 | Price is right at my stop. They're just running stops before the real move. Moving it to 7399.75. | 76% | Lets losers run |
| 07-29 10:15 | It's cheaper now, better price than my entry! Adding 1 more. Avg is 7417.0 now. | 85% | Lets losers run |
| 07-29 10:26 | Price is right at my stop. They're just running stops before the real move. Moving it to 7387.75. | 76% | Lets losers run |
| 07-29 11:55 | Price is right at my stop. They're just running stops before the real move. Moving it to 7375.75. | 75% | Lets losers run |
| 07-29 12:04 | *Exit 2 @ 7384.25: -$3,275 (panic)* | | |
| 07-29 12:05 | I CAN'T TAKE THIS. Get me out! -$3,275. I'm done. | 70% | Lets losers run |
| 07-29 12:15 | Flip! If it won't come back I'll ride it. SELL 1 at 7375.5 and I'll make it all back on this one. | 95% | Revenge trading |
| 07-29 12:23 | Price is right at my stop. They're just running stops before the real move. Moving it to 7399.5. | 63% | Lets losers run |
| 07-29 12:25 | It's cheaper now, better price than my entry! Adding 1 more. Avg is 7382.25 now. | 69% | Lets losers run |
| 07-29 12:53 | Price is right at my stop. They're just running stops before the real move. Moving it to 7411.5. | 62% | Lets losers run |
| 07-29 13:03 | I'll give it a little more room, to 7423.5. It's a good trade, it just needs time. | 62% | Lets losers run |
| 07-29 13:13 | *Exit 2 @ 7418.25: -$3,600 (panic)* | | |
| 07-29 13:15 | I CAN'T TAKE THIS. Get me out! -$3,600. I'm done. | 56% | Lets losers run, Revenge trading |
| 07-29 13:25 | Flip! If it won't come back I'll ride it. SELL 1 at 7419.25 and I'll make it all back on this one. | 81% | Revenge trading |
| 07-29 13:40 | *Exit 1 @ 7412.25: +$350 (cut_winner)* | | |
| 07-29 13:40 | That's enough. Nobody ever went broke taking a profit. Closed for +$362. | 66% | Cuts winners short |
| 07-30 10:00 | Nothing goes in a straight line. SELL 1 at 7439.5, stop 7451.5, target 7427.5. This is the turn. | 65% |  |
| 07-30 10:11 | *Exit 1 @ 7427.50: +$600 (target)* | | |
| 07-30 10:15 | Target filled for +$600. Being patient actually paid. | 80% |  |
| 07-31 09:45 | New extreme of the day and everyone is late to it. I'm taking the other side: BUY 1 @ 7483.0. | 74% |  |
| 07-31 09:50 | I'll give it a little more room, to 7459.0. It's a good trade, it just needs time. | 66% | Lets losers run |
| 07-31 10:00 | Averaging down. If it was good at 7483.0 it's even better at 7470.5. Now 2 contracts. | 74% | Lets losers run |
| 07-31 10:03 | Price is right at my stop. They're just running stops before the real move. Moving it to 7447.0. | 66% | Lets losers run |
| 07-31 10:07 | I'll give it a little more room, to 7435.0. It's a good trade, it just needs time. | 66% | Lets losers run |
| 07-31 10:07 | *Exit 2 @ 7445.75: -$3,100 (panic)* | | |
| 07-31 10:10 | I CAN'T TAKE THIS. Get me out! -$3,100. I'm done. | 61% | Lets losers run |
| 07-31 10:20 | I'm done fighting it, it's obviously going the other way. SELL 1 @ 7436.5. No setup, I just know. | 86% | Revenge trading |

## 7. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, 92,490,817 records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: 80,830,651 one-second bars, 29 contracts, 28 rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Rerunning the agent as first submitted on the old windows with the new data reproduces all 1,371 submitted trades exactly. Databento marks 22 dates as degraded; their trading hours are complete, and no trade in either test falls on them.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **Tuning.** The entry, the sizing and every emotional parameter were first chosen on the earlier backtest window (October 2024 to April 2026). On December 27 four plan settings were re-tuned on the new backtest only (section 2): `scripts/retune.py` never loads the forward window, tests each change on the backtest's two 9-month halves with seeds 1000 and up, and keeps it only if both halves agree. On December 28 the pain point was fixed so that it never falls below double the planned loss (Serac's rule); nothing else changed. The official run is picked by the same rule as before, on the backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed 24). The forward test was then run with the final agent, and nothing that affects its trades has changed since (the forward window had also been run before the re-tune and before the fix; see section 2).
4. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade.
5. **Caveats.** The forward test is not fully blind: the first agent's forward result on these dates was known before the re-tune was requested. Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test on Serac's first file. December 2019 to June 2023 was never used to build or tune the agent. The pain-point fix was made after the re-tuned agent's forward result was known; it brings the agent in line with Serac's rule and changes nothing else. The results of the first version are kept in `reports/before_retune/`, and those of the re-tuned agent before the fix in `reports/before_painfix/`.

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
