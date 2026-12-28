# TILT: an AI trader that makes human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, December 26, 2019 to December 24, 2026: 80.8 million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** $100,000 simulated (no run goes below zero), ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: 348/348 backtest and 148/148 forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, never less than double the planned loss (2.0-2.8x per contract in the forward test, 2.4x typical, up to 5.6x the planned dollars after averaging down), then often jumps back in with no signal, usually the other way.
* Up to 2 contracts at a time, usually 1: 96% of forward and 96% of backtest trades start with 1; the second contract mostly comes from averaging down into a loser. Counting those adds, 64% of forward and 61% of backtest trades stay at 1. Never more than 2.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest December 26, 2024 to June 25, 2026; forward test June 26, 2026 to December 24, 2026. The agent was re-tuned twice on the backtest only (December 27 and 28), and on December 28 its pain point was fixed to match Serac's rule (section 2).

## 1. Results

| Period / agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Contracts / session | Contracts / traded day | Trades with 1 contract | Daily P&L mean | Daily P&L std |
|---|---|---|---|---|---|---|---|---|---|---|
| Forward: official run | -$21,638 | -$107.12 | 0.74 | 73.6% | $23,300 | 1.55 | 2.22 | 64% | -$166 | $1,380 |
| Forward: average of 40 runs | -$27,270 | -$130.30 | 0.71 | 68.9% | $29,985 | 1.60 | 2.29 | 61% | -$210 | $1,491 |
| Forward: disciplined twin | -$14,538 | -$101.66 | 0.68 | 39.2% | $16,938 | 1.10 | 1.57 | 100% | -$112 | $589 |
| Backtest: official run | -$56,475 | -$116.44 | 0.70 | 70.7% | $63,562 | 1.25 | 2.19 | 61% | -$146 | $1,237 |
| Backtest: average of 40 runs | -$54,454 | -$110.49 | 0.72 | 70.4% | $64,954 | 1.27 | 2.23 | 60% | -$141 | $1,211 |
| Backtest: disciplined twin | -$16,400 | -$49.10 | 0.83 | 41.6% | $29,412 | 0.86 | 1.52 | 100% | -$42 | $500 |

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices.

* **Forward test, 40 runs of the same agent:** every run loses money. The average loss is **-$130.30 per contract** (median -$133.11; 10th to 90th percentile -$184.49 to -$83.67), and 75% of the runs lose $100 or more per contract.
* **Forward test, official run:** -$21,638 net, **-$107.12 per contract**, profit factor **0.74**. Average winner +$447 per contract, average loser -$1,186, largest loser -$1,625 per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it is number 27 of 40 by loss per contract (1 = biggest loss). A run's luck does not carry over from one period to the next, so the 40-run average is the better guide to what the agent does.
* **Backtest:** official run -$116.44 per contract, profit factor 0.70; average of 40 runs -$110.49 per contract; 100% of runs lose money. The official run's largest loser was -$1,662 per contract: a long it averaged down into, held overnight and dumped at its pain point the next evening.
* **The beginner signature:** it wins 74% of trades and still loses, because the average loser is 2.7 times the average winner. It cuts winners early (54 forward trades in the official run), drags stops, averages down, and dumps losers at the point of maximum pain (31 trades).

![Forward equity](figures/equity_forward.png)

![Backtest equity](figures/equity_backtest.png)

## 2. Re-tuning on the backtest (twice), and the pain-point fix

The first run on the 7-year data used the agent exactly as submitted. Afterwards it was re-tuned on December 27, on the backtest window only. The tuning script never loads the forward window. It splits the backtest into two 9-month halves, uses its own random seeds (1000 and up, never the 40 evaluation seeds), and keeps a change only if it makes both halves lose more. It tried 67 settings (`reports/retune_log.csv`) and kept four. The strength of every emotion is unchanged.

On December 28 an audit against Serac's rules found that fear could pull the pain point below double the planned loss: in the re-tuned agent's forward test, 21 of its 44 pain exits lost less than double the planned loss per contract. Serac's email says the agent exits "with double, triple, or much more than planned", so the pain point now never falls below 2x. Nothing else changed. Before this fix the re-tuned agent averaged -$158.62 per contract in the forward test and -$99.76 in the backtest; after it, -$154.20 and -$68.77. The fix lowered the backtest loss: the agent held losers further, so more of them came back (over the same 40 backtest runs the win rate rose from 68% to 72%), while the losers it did dump were bigger (average loser -$983 before, -$1,111 after, per contract). The tuning harness then tried 5 more settings on the backtest only (same log, round "painfix"); none made both halves lose more.

That left the backtest at -$68.77 per contract, short of the $100 target, so later on December 28 the agent was re-tuned a second time, again on the backtest only. The harness now also scores the whole backtest as one account, the way the official numbers are computed, and still keeps a change only if both halves lose more. It tried 45 more settings in 5 rounds on fresh seeds (1300 to 1899): single changes, combinations, a check on 80 new seeds, a 200-seed test of every combination of the three changes that held up, and a final check on 200 more seeds (rounds "retune2" in the log). Three changes were kept: the more afraid the trader is, the closer its pain point now sits to double the planned loss (exactly double at full fear, never below), the initial stop is a little tighter, and winners are cut from +0.15R instead of +0.25R. Break-even exits, smaller targets, fewer adds, a third plan trade a day and more same-direction revenge trades were tried and dropped, because each made at least one half lose less.

On the backtest the average loss grew from -$68.77 to -$110.49 per contract. In the forward test, run for the fourth time after this change, it went the other way, from -$154.20 to -$130.30, and on the 3.5 years never used to build or tune the agent it moved from -$4.83 to +$3.62. Tuning made the period it was tuned on lose more without doing the same elsewhere, so the backtest figure should be read as tuned and the forward test as the fairer measure.

| Setting | First version | Final agent (changed in) |
|---|---|---|
| Entry window | 09:45 to 12:00 ET | 09:35 to 11:00 ET (first re-tune) |
| Initial stop, x daily range | 0.15x (9.7 points on average) | 0.17x (10.3 points), 7-12 points (0.20x, then 0.17x) |
| Chance of dragging the stop | 0.45 | 0.70 (first re-tune) |
| Tendency to average down | 0.60 | 1.00 (first re-tune) |
| Pain point, x planned loss | 1.8-3.4x, down to about 1.2x when afraid | 2-3.4x, never below 2x (fix), exactly 2x at peak fear (second re-tune) |
| Cuts winners from | +0.25R | +0.15R (second re-tune) |
| Simulated account | $50,000 | $100,000, so no run goes below zero; stress still peaks at a $7,500 drawdown |

Per contract unless noted:

|  | First version | First re-tune (Dec 27) | Pain-point fix (Dec 28) | Second re-tune: final (Dec 28) |
|---|---|---|---|---|
| Forward: average of 40 runs | -$100.71 | -$158.62 | -$154.20 | -$130.30 |
| Forward: runs losing $100+ | 23 of 40 | 38 of 40 | 35 of 40 | 30 of 40 |
| Forward: official run | -$39.71 | -$212.07 | -$129.56 | -$107.12 |
| Forward: profit factor (40 runs) | 0.74 | 0.66 | 0.69 | 0.71 |
| Backtest: average of 40 runs | -$31.44 | -$99.76 | -$68.77 | -$110.49 |
| Backtest: runs losing $100+ | 0 of 40 | 18 of 40 | 5 of 40 | 25 of 40 |
| Backtest: official run | -$34.55 | -$95.19 | -$68.63 | -$116.44 |
| Official seed (picked on the backtest) | 16 | 31 | 24 | 39 |
| Twin: forward / backtest | -$87.83 / -$56.08 | -$127.39 / -$39.61 | -$127.39 / -$39.61 | -$101.66 / -$49.10 |
| Seven years, all 14 periods | -$24.82 | -$52.94 | -$45.21 | -$46.78 |
| 3.5 years never used | -$8.53 | -$12.72 | -$4.83 | +$3.62 |
| Forward: trades with 1 contract | 68% | 61% | 58% | 61% |
| Forward: contracts per session | 2.23 | 1.60 | 1.56 | 1.60 |

**What to keep in mind:** the forward test is not fully blind. The forward result on these dates was known before each change: the first agent's before the first re-tune, the re-tuned agent's before the pain-point fix, and the fixed agent's before the second re-tune, so the forward window has now been run four times. Both re-tunes used only backtest data, and the official run was picked on the backtest by the same rule each time, but the forward numbers should be read with that in mind. The fairest check is the 3.5 years that were never used to build or tune the agent: there the final agent makes +$3.62 per contract, against -$8.53 for the first version, so its losses come from the recent markets, the ones it was built and tuned on.

## 3. Seven years of data

Serac's new file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh $100,000 account, with 40 runs per period and the disciplined twin alongside.

![Seven years](figures/history.png)

Per contract, by six-month period:

| Six months | Data | Average of 40 runs | Runs losing | Official run | Twin |
|---|---|---|---|---|---|
| Dec '19 to Jun '20 | New | +$81 | 5% | -$11 | +$72 |
| Jun '20 to Dec '20 | New | -$20 | 70% | -$38 | +$7 |
| Dec '20 to Jun '21 | New | -$39 | 90% | -$21 | -$61 |
| Jun '21 to Dec '21 | New | -$36 | 85% | +$35 | -$54 |
| Dec '21 to Jun '22 | New | -$23 | 65% | -$82 | -$90 |
| Jun '22 to Dec '22 | New | +$153 | 0% | +$146 | +$78 |
| Dec '22 to Jun '23 | New | -$63 | 95% | -$83 | -$33 |
| Jun '23 to Dec '23 | Partly new | -$64 | 98% | -$82 | -$14 |
| Dec '23 to Jun '24 | First file | -$21 | 72% | +$43 | +$10 |
| Jun '24 to Dec '24 | First file | -$72 | 98% | -$49 | -$4 |
| Dec '24 to Jun '25 | Backtest | -$119 | 90% | -$125 | -$36 |
| Jun '25 to Dec '25 | Backtest | -$164 | 100% | -$145 | -$155 |
| Dec '25 to Jun '26 | Backtest | -$51 | 82% | -$63 | +$37 |
| Jun '26 to Dec '26 | Forward test | -$130 | 100% | -$107 | -$102 |

*Data:* New = before Serac's first file, never used to build or tune the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest = the official backtest, also used for both re-tunes. Forward test = the official forward window.

* **Over all 14 periods** the agent loses **-$46.78 per contract** (560 runs pooled); 75% of runs lose money, and the average run loses in 12 of the 14 periods.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): +$3.62 per contract, and the average run loses in 5 of 7 periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. The average run made money in 2 periods (H1 '20, H2 '22); the worst period in the file is H2 '25 (-$164.10 per contract); the forward test is next (-$130.30).
* **Emotions versus discipline:** the average emotional run loses more than the twin in 9 of the 14 periods, and over all 7 years it loses $103,119 in total against the twin's $41,338, and more per contract too (-$46.78 against the twin's -$26.79). The habits turn the loss into many small wins and a few huge losses.

## 4. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved.

**The entry (one rule, every day):** top and bottom picking early in the session. Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most 2 plan trades a day. The stop is 0.17x the daily range and the target 1.2x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns. A loser that comes back strengthens a habit variable, which makes the next stop drag more likely.

**The habits:**

| Habit | What the agent does | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
| Lets losers run | When price touches its stop it usually drags it another 1R on the spot, as often as it likes; it pulls stops, averages down into the loser (the usual reason for a 2nd contract), holds losers overnight, then dumps the trade at its pain point (set at 2-3.4x the planned risk; the more afraid, the closer to 2x, never below it) | 431 / 177 | -$40,645 / -$15,685 |
| Cuts winners short | Once a trade is +0.15R it grabs the profit early, more often when afraid, after losses, or when the trade gives back gains | 130 / 54 | -$10,910 / +$9,798 |
| Revenge trading | Right after a loss it trades again with no setup, sometimes doubled; after a pain exit it usually jumps the other way | 56 / 28 | -$675 / +$204 |
| Overconfidence | After a winning streak it takes an extra trade, sometimes adds a contract, and near the target it pushes the target further away | 9 / 4 | +$4,527 / +$507 |
| Escalates risk | Deep in a drawdown it occasionally adds a contract to make it back faster | 6 / 3 | -$984 / -$46 |

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 5. Where the money went

![Damage ledger](figures/damage.png)

![Ablation](figures/ablation.png)

The ablation switches one habit off at a time across 40 runs. In the forward test, habits that cost money on average: Lets losers run (-$15,685), Escalates risk (-$46). Habits that happened to pay: Cuts winners short (+$9,798), Revenge trading (+$204), Overconfidence (+$507). A habit that sometimes pays, like a held loser coming back, is how beginners get hooked on it.

**Why the loss per contract is where it is:** the entry sets the baseline. The twin takes the same entries with no emotions and loses -$101.66 per contract in the forward test (-$49.10 in the backtest, -$26.79 over the 7 years). The habits add the rest: switching all of them off would cut the average forward loss by $12,732, and holding losers (dragging stops, averaging down, then dumping at the pain point) is the biggest part. Averaging down is also where most second contracts come from, so the biggest positions sit in the worst trades.

![Monte Carlo](figures/mc_forward.png)

![Emotions](figures/emotions_forward.png)

## 6. Anatomy of the worst week (2026-11-03 to 2026-11-09, -$9,275)

From the forward-test decision log of the official run:

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
| 11-03 11:00 | Way too stretched, this has to snap back. SELL 1 @ 7615.25, stop 7627.25, target 7603.25. | 90% |  |
| 11-03 11:22 | *Exit 1 @ 7603.25: +$600 (target)* | | |
| 11-03 11:25 | Target filled for +$600. Being patient actually paid. | 100% |  |
| 11-04 09:40 | Nothing goes in a straight line. SELL 1 at 7712.75, stop 7724.75, target 7700.75. This is the turn. | 92% |  |
| 11-04 09:43 | *Exit 1 @ 7724.75: -$600 (stop)* | | |
| 11-04 09:45 | Stopped out. -$600. Of course it turned right after I got out. | 83% |  |
| 11-04 09:45 | That stop-out was a stop hunt. I'm getting that -$600 back right now. SELL 2 @ 7730.75. | 100% | Revenge trading |
| 11-04 09:45 | Sizing up to 2 contracts. Double or nothing. | 100% | Revenge trading |
| 11-04 09:50 | *Exit 2 @ 7725.25: +$550 (cut_winner)* | | |
| 11-04 09:50 | It's pulling back... grab it! Out for +$575. Plan said wait for the target but whatever. | 93% | Cuts winners short |
| 11-04 10:05 | Way too stretched, this has to snap back. SELL 1 @ 7733.75, stop 7745.75, target 7721.75. | 93% |  |
| 11-04 10:22 | *Exit 1 @ 7721.75: +$600 (target)* | | |
| 11-04 10:25 | Target filled for +$600. Being patient actually paid. | 100% |  |
| 11-05 09:45 | New extreme of the day and everyone is late to it. I'm taking the other side: BUY 1 @ 7621.75. | 90% |  |
| 11-05 09:47 | If I get stopped here it'll reverse right after, it always does. Stop to 7597.75. | 81% | Lets losers run |
| 11-05 09:50 | Buffett says buy when others are fearful. Adding 1. Break-even is closer now, right? | 90% | Lets losers run |
| 11-05 09:54 | Down -$1,850. Not taking the loss here, that would lock it in. Stop goes to 7585.75. | 81% | Lets losers run |
| 11-05 09:57 | Price is right at my stop. They're just running stops before the real move. Moving it to 7573.75. | 81% | Lets losers run |
| 11-05 09:57 | *Exit 2 @ 7584.75: -$3,200 (panic)* | | |
| 11-05 10:00 | Out, out, out. -$3,200. This market is broken. | 77% | Lets losers run |
| 11-05 10:00 | I'm done fighting it, it's obviously going the other way. SELL 1 @ 7593.75. No setup, I just know. | 100% | Revenge trading |
| 11-05 10:01 | *Exit 1 @ 7581.75: +$600 (target)* | | |
| 11-05 10:05 | Target hit, exactly like the plan. +$600. | 89% | Revenge trading |
| 11-05 10:05 | Nothing goes in a straight line. BUY 1 at 7577.0, stop 7565.0, target 7589.0. This is the turn. | 88% |  |
| 11-05 10:06 | *Exit 1 @ 7565.00: -$600 (stop)* | | |
| 11-05 10:10 | Hit my stop, -$600. They saw my stop and went for it. | 79% |  |
| 11-05 10:10 | No way I'm ending the day red. BUY 1 @ 7570.5, one good trade fixes everything. | 100% | Revenge trading |
| 11-05 10:11 | I'll give it a little more room, to 7546.5. It's a good trade, it just needs time. | 71% | Lets losers run |

## 7. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, 92,490,817 records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: 80,830,651 one-second bars, 29 contracts, 28 rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Rerunning the agent as first submitted on the old windows with the new data reproduces all 1,371 submitted trades exactly. Databento marks 22 dates as degraded; their trading hours are complete, and no trade in either test falls on them.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **Tuning.** The entry, the sizing and every emotional parameter were first chosen on the earlier backtest window (October 2024 to April 2026). On December 27 four plan settings were re-tuned on the new backtest only (section 2): `scripts/retune.py` never loads the forward window, tests each change on the backtest's two 9-month halves with seeds 1000 and up, and keeps it only if both halves agree. On December 28 the pain point was fixed so that it never falls below double the planned loss (Serac's rule), and three more settings were then re-tuned the same way, with fresh seeds (1300 to 1899) and the whole backtest also scored as one account. The official run is picked by the same rule as before, on the backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed 39). The forward test was then run with the final agent, and nothing that affects its trades has changed since (the forward window had also been run before each earlier change; see section 2).
4. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade.
5. **Caveats.** The forward test is not fully blind: its result was known before each of the three changes (section 2). Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test on Serac's first file. December 2019 to June 2023 was never used to build or tune the agent. The pain-point fix brings the agent in line with Serac's rule. The results of the first version are kept in `reports/before_retune/`, those of the re-tuned agent before the fix in `reports/before_painfix/`, and those of the fixed agent before the second re-tune in `reports/before_retune2/`.

## 8. Reproduce

```
pip install -r requirements.txt
python scripts/build_data.py --dbn glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/retune.py '{"name": "current"}' --full   # tuning harness: backtest only
python scripts/calibrate.py        # official seed, backtest only
python scripts/run_all.py          # backtest + forward + 40-run Monte Carlo + ablation
python scripts/run_history.py      # every six-month period of the 7 years
python scripts/check_degraded.py   # trades on Databento's degraded dates
python scripts/make_report.py      # this report
python scripts/make_submission.py  # stats, equity curves, trade logs, daily P&L for Serac
python scripts/serve_live.py --feed replay --start 2026-06-26 --speed 60   # live demo
```
