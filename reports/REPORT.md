# TILT: an AI trader that learns human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, December 26, 2019 to December 24, 2026: 80.8 million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** $100,000 simulated (no run goes below zero), ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: 391/391 backtest and 153/153 forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, never less than double the planned loss (2.0-3.0x per contract in the forward test, 2.4x typical, up to 4.7x the planned dollars after averaging down). After a pain exit it jumps straight back in with no signal 81% of the time, usually the other way (68%).
* Up to 2 contracts at a time, usually 1: 95% of forward and 94% of backtest trades start with 1, and 93% of forward and 92% of backtest trades stay at 1. Never more than 2.
* Cutting winners short, holding losers too long, revenge trading and overconfidence all show up, but not on every trade: in the official runs 17% of forward and 18% of backtest trades follow the plan with no habit at all.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest December 26, 2024 to June 25, 2026; forward test June 26, 2026 to December 24, 2026.
* **New on December 30: the habits are learned, not set by hand.** The agent starts the backtest with no experience and learns how often to give in to each habit from its own trades (section 2). How it learns was tuned on the backtest only; the forward test was then run once.

## 1. Results

| Period / agent | Net P&L | Avg net P&L per contract | Profit factor | Win % | Peak-to-valley | Contracts / session | Contracts / traded day | Trades with 1 contract | Daily P&L mean | Daily P&L std |
|---|---|---|---|---|---|---|---|---|---|---|
| Forward: official run | -$21,950 | -$133.84 | 0.66 | 68.0% | $25,412 | 1.26 | 1.80 | 93% | -$169 | $964 |
| Forward: average of 40 runs | -$21,612 | -$127.60 | 0.67 | 69.1% | $24,548 | 1.31 | 1.87 | 90% | -$166 | $974 |
| Forward: 40 runs, learning frozen | -$22,898 | -$129.85 | 0.67 | 69.3% | $25,711 | 1.36 | 1.95 | 84% | -$176 | $1,045 |
| Forward: disciplined twin | -$14,538 | -$101.66 | 0.68 | 39.2% | $16,938 | 1.10 | 1.57 | 100% | -$112 | $589 |
| Backtest: official run | -$43,788 | -$103.52 | 0.68 | 68.5% | $49,188 | 1.09 | 1.92 | 92% | -$113 | $770 |
| Backtest: average of 40 runs | -$44,741 | -$111.35 | 0.67 | 69.1% | $50,262 | 1.04 | 1.83 | 91% | -$116 | $790 |
| Backtest: disciplined twin | -$16,400 | -$49.10 | 0.83 | 41.6% | $29,412 | 0.86 | 1.52 | 100% | -$42 | $500 |

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices; each run is its own beginner, learning from its own trades. "Learning frozen" repeats the forward test with what each run had learned by the end of the backtest and no further learning.

* **Forward test, 40 runs of the same agent:** every run loses money. The average loss is **-$127.60 per contract** (median -$132.95; 10th to 90th percentile -$172.11 to -$77.48), and 72% of the runs lose $100 or more per contract.
* **Forward test, official run:** -$21,950 net, **-$133.84 per contract**, profit factor **0.66**. Average winner +$382 per contract, average loser -$1,179, largest loser -$1,775 per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it is number 20 of 40 by loss per contract (1 = biggest loss).
* **Learning during the test is not what drives the result:** with learning frozen at the end of the backtest, the same 40 runs lose -$129.85 per contract in the forward test (median -$127.98), against -$127.60 when they keep learning.
* **Backtest:** official run -$103.52 per contract, profit factor 0.68; average of 40 runs **-$111.35 per contract**; 100% of runs lose money and 70% lose $100 or more per contract. The official run's largest loser was -$1,800 per contract: it dragged its stop twice and was stopped out at 3.0x the planned loss.
* **The beginner signature:** it wins 68% of trades and still loses, because the average loser is 3.1 times the average winner. It cuts winners early (60 of 153 forward trades in the official run) and dumps losers at the point of maximum pain (44 trades), while only 5 trades end at a stop it left alone.

![Forward equity](figures/equity_forward.png)

![Backtest equity](figures/equity_backtest.png)

## 2. How it learns

Earlier versions gave each habit a chance set by hand (for example, a fixed chance of dragging the stop). This version sets none of them. Each run starts the backtest as a beginner with no experience: at a calm moment every habit is equally unlikely (12%; 50% for flipping after a pain exit, where the urge to capitulate is part of the moment). From then on it learns from its own trades.

**The loop.** At each decision point (price touches the stop, a trade is in profit, a loss was just taken, it is on a hot streak, the session is about to close with a loser open) the agent chooses between the plan and a habit. It gives in with a chance set by three things: what experience has taught it about that habit, its mood right now (fear, hope, tilt, greed, confidence), and a constant pull of the written plan. Afterwards it compares what happened with what the other choice would have done, played out second by second on the same tape, and updates how it feels about the habit. No lesson is used before the market has actually revealed it: a lesson about a choice is applied only once the 1-second tape has passed the moment that choice would have closed. Cutting the data short never changes anything the agent learned or did before the cut (this is tested).

**It learns like a person, not like a trader.** Four findings from behavioral research are built into how it feels a result:

* **Losses hurt more than gains please** (prospect theory: losses weigh 2.25 times as much, and both flatten out; Tversky and Kahneman, 1992).
* **A loss taken now hurts more than the same loss later** (present bias: an outcome felt later counts 0.55 times one felt now; Laibson, 1997). Taking the stop is a sure loss now; dragging it pushes the outcome into the future.
* **It believes what it wants to believe** (confirmation bias: it learns twice as fast from results that agree with what it chose as from results that don't, learning rates 0.3 and 0.15; Palminteri and colleagues, 2017).
* **Short memory:** each lesson moves its feeling about a habit 15 to 30% of the way toward the latest result, so recent trades count most.

**What that produces.** One loser that comes back after the stop was dragged feels like a big relief, so it learns to drag stops within days. A dragged stop that blows up hurts, but later, and less than the sure loss it avoided, so the habit survives: over the 40 forward runs, dragging the stop at the first touch felt right after only 37% of the lessons, yet it drags 95% of the time. The same arithmetic teaches it to stop averaging down, because the extra contract's loss is felt in full: it averages down on only 5% of its chances by the forward test, which is also why it so rarely holds 2 contracts.

![What it learned](figures/learning.png)

What it learned, as the chance of giving in at a calm moment (40-run averages). Fear, hope, tilt and greed push these up or down in the moment, so the last two columns show what it actually did:

| Habit | Bias | At the start | End of backtest | End of forward test | Gave in when it came to mind (backtest / forward) | Felt right afterwards (forward) |
|---|---|---|---|---|---|---|
| Drags its stop (first time price hits it) | Lets losers run | 12% | 98% | 96% | 91% / 95% | 37% |
| Drags its stop a second time | Lets losers run | 12% | 100% | 100% | 99% / 100% | 98% |
| Pulls the stop off completely | Lets losers run | 12% | 54% | 58% | 18% / 26% | 100% |
| Averages down on a loser | Lets losers run | 12% | 2% | 0% | 4% / 5% | 25% |
| Holds a losing day trade overnight | Lets losers run | 12% | 52% | 58% | 90% / 77% | 60% |
| Grabs a small profit before the target | Cuts winners short | 12% | 69% | 99% | 69% / 87% | 60% |
| Pushes the target further away | Overconfidence | 12% | 16% | 5% | 39% / 24% | 66% |
| Takes a third trade the plan doesn't allow | Overconfidence | 12% | 11% | 3% | 30% / 23% | 45% |
| Doubles up to 2 contracts | Overconfidence | 12% | 6% | 0% | 11% / 10% | 69% |
| Jumps back in the same way after a loss | Revenge trading | 12% | 20% | 16% | 25% / 15% | 39% |
| Jumps in the other way after a loss | Revenge trading | 12% | 27% | 37% | 29% / 33% | 63% |
| Jumps back in the same way after a pain exit | Revenge trading | 12% | 26% | 0% | 27% / 13% | 49% |
| Jumps in the other way after a pain exit | Revenge trading | 50% | 44% | 95% | 50% / 68% | 71% |

"Felt right" counts how often giving in felt better than the plan once the result was known, not by how much. A habit can feel right most of the time and still be dropped when the times it felt wrong hurt far more (doubling up: most trades win, but a doubled loser is a doubled loss, felt 2.25 times as hard), or feel wrong most of the time and still stick when the times it felt right were a big relief (dragging the stop).

## 3. Tuning how it learns (backtest only)

Six settings of how it learns were tuned on the backtest; the prospect-theory numbers and the learning rates are the published ones and were not tuned. `scripts/tune_learning.py` never loads the forward window. Each run is a beginner starting on December 26, 2024 with no experience who learns through the whole backtest, scored as one account and on each 9-month half. It tried 329 settings in 7 rounds (9,256 backtest runs on tuning seeds 1000 to 1199, never the 40 evaluation seeds): a search on seeds 1000 to 1039, then the best settings re-checked on two sets of 80 fresh seeds. The kept setting lost $100 or more per contract on both fresh sets (-$106.86 and -$105.74), with about 90% of trades at 1 contract and revenge trades at about 21% of trades (`reports/tune_learning_log.csv`).

| Setting | Before tuning | Tuned | What it means |
|---|---|---|---|
| Present bias | 0.7 | 0.55 | How much a result felt later counts against one felt now. Published estimates run from about 0.4 to 0.9; a beginner sits at the impulsive end |
| Pull of the plan | 2 | 1.5 | How strongly the written plan pulls every choice back |
| Randomness of choices | 2 | 0.75 | How loosely it acts on what it has learned (lower = more consistent) |
| Mood | 3 | 2 | How far fear, hope, tilt and greed can push a choice in the moment |
| Urge to flip after a pain exit | 3 | 1.5 | "I was wrong, it's going the other way" |
| Attention to open profits | 0.5 | 0.75 | Chance per 5-minute bar that it thinks about grabbing an open profit |

On the same 80 fresh backtest seeds, the settings before tuning lost -$69.54 per contract (first half -$100.11, second half -$44.19); the tuned ones lose -$105.74 (-$120.46 and -$93.87), so both halves lose more. The first half loses more in every setting because the market was harder for this entry then: the twin loses -$89.45 per contract in the first half and -$14.58 in the second.

The official run was then picked by the same rule as every earlier version, on the backtest only: of the 40 evaluation runs, the one closest to the median on both P&L and drawdown (seed 0). The forward test was run once, with the learned habits carried over from the backtest and learning switched on, as decided before the run.

## 4. Versions

|  | First version (Dec 26) | Rules version, final (Dec 28) | Learning version (Dec 30, this report) |
|---|---|---|---|
| How often it gives in to each habit | Set by hand | Set by hand | Learned from its own trades |
| Forward: average of 40 runs | -$100.71 | -$130.30 | -$127.60 |
| Forward: runs losing $100+ | 23 of 40 | 30 of 40 | 29 of 40 |
| Forward: official run | -$39.71 | -$107.12 | -$133.84 |
| Forward: profit factor (40 runs) | 0.74 | 0.71 | 0.67 |
| Backtest: average of 40 runs | -$31.44 | -$110.49 | -$111.35 |
| Backtest: runs losing $100+ | 0 of 40 | 25 of 40 | 28 of 40 |
| Backtest: official run | -$34.55 | -$116.44 | -$103.52 |
| Official seed (picked on the backtest) | 16 | 39 | 0 |
| Twin: forward / backtest | -$87.83 / -$56.08 | -$101.66 / -$49.10 | -$101.66 / -$49.10 |
| Seven years, all 14 periods | -$24.82 | -$46.78 | -$39.09 |
| 3.5 years never used | -$8.53 | +$3.62 | +$2.52 |
| Forward: trades with 1 contract | 68% | 61% | 90% |
| Forward: contracts per session | 2.23 | 1.60 | 1.31 |

All three use the same entry rule and data. Between the first version and the final rules version the agent was re-tuned twice on the backtest and its pain point was fixed to match Serac's rule (a pain exit never loses less than double the plan). The learning version keeps that plan and pain point, drops one hand-set behavior (exiting at break-even) and turns every other habit into a choice it learns. Earlier results are kept in `reports/before_retune/`, `before_painfix/`, `before_retune2/` and `before_learning/`.

**What to keep in mind:** the forward window is not fully blind for this project. It has now been run five times, once per version (first version, first re-tune, pain-point fix, final rules version, learning version). The learning version's settings were tuned on the backtest only and frozen before its single forward run, but the earlier forward results were known while it was built. After the forward run the pipeline was run twice more, only to add counts to the output (how often each habit came to mind and won); every trade, run and learned value came out identical. The fairest check remains the 3.5 years never used to build or tune any version: there the learning version makes +$2.52 per contract, against +$3.62 for the final rules version, so its losses, like the rules version's, come from the recent markets.

## 5. Seven years of data

Serac's file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh $100,000 account, with 40 runs per period and the disciplined twin alongside. Each run starts every period with what it had learned by the end of the backtest and keeps learning, as in the forward test; the last column starts every period from scratch instead.

![Seven years](figures/history.png)

Per contract, by six-month period:

| Six months | Data | Average of 40 runs | Runs losing | Official run | Twin | From scratch (40 runs) |
|---|---|---|---|---|---|---|
| Dec '19 to Jun '20 | New | +$37 | 18% | +$53 | +$72 | +$29 |
| Jun '20 to Dec '20 | New | +$19 | 25% | +$77 | +$7 | +$26 |
| Dec '20 to Jun '21 | New | -$37 | 88% | -$57 | -$61 | -$28 |
| Jun '21 to Dec '21 | New | -$49 | 95% | -$58 | -$54 | -$36 |
| Dec '21 to Jun '22 | New | -$42 | 85% | +$2 | -$90 | -$43 |
| Jun '22 to Dec '22 | New | +$110 | 0% | +$53 | +$78 | +$104 |
| Dec '22 to Jun '23 | New | -$35 | 92% | -$46 | -$33 | -$29 |
| Jun '23 to Dec '23 | Partly new | -$46 | 95% | -$40 | -$14 | -$43 |
| Dec '23 to Jun '24 | First file | -$18 | 70% | -$52 | +$10 | -$5 |
| Jun '24 to Dec '24 | First file | -$29 | 88% | -$41 | -$4 | -$19 |
| Dec '24 to Jun '25 | Backtest | -$115 | 100% | -$134 | -$36 | -$103 |
| Jun '25 to Dec '25 | Backtest | -$170 | 100% | -$173 | -$155 | -$175 |
| Dec '25 to Jun '26 | Backtest | -$56 | 98% | -$82 | +$37 | -$37 |
| Jun '26 to Dec '26 | Forward test | -$128 | 100% | -$134 | -$102 | -$119 |

*Data:* New = before Serac's first file, never used to build or tune the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest = the official backtest, also used for tuning. Forward test = the official forward window.

* **Over all 14 periods** the agent loses **-$39.09 per contract** (560 runs pooled); 75% of runs lose money, and the average run loses in 11 of the 14 periods. Starting each period from scratch: -$33.19.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): +$2.52 per contract (+$5.60 from scratch), and the average run loses in 4 of 7 periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. The average run made money in 3 periods (H1 '20, H2 '20, H2 '22); the worst period in the file is H2 '25 (-$169.67 per contract); the forward test is next (-$127.60).
* **Emotions versus discipline:** the average emotional run loses more than the twin in 10 of the 14 periods, and over all 7 years it loses $75,467 in total against the twin's $41,338, and more per contract too (-$39.09 against the twin's -$26.79). The habits turn the loss into many small wins and a few huge losses.

## 6. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved, and every lesson it learns is logged too.

**The entry (one rule, every day):** top and bottom picking early in the session. Between 09:35 and 11:00 ET, when price is stretched more than 0.2x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most 2 plan trades a day. The stop is 0.17x the daily range and the target 1.2x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns, plus what it has learned about each habit (section 2). Mood decides the moment; experience decides the habit.

**The habits:**

| Habit | What the agent can do | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
| Lets losers run | When price touches its stop it can drag the stop 1R further, again and again, or pull it off; it can average down and hold a losing day trade overnight. When the loss reaches its pain point (2-3.4x the planned risk, closer to 2x the more afraid it is, never below) it dumps the trade | 273 / 123 | -$27,128 / -$11,621 |
| Cuts winners short | Once a trade is +0.15R it can grab the profit before the target; fear, a losing streak and a trade giving back gains push it to | 184 / 60 | -$17,127 / +$7,613 |
| Revenge trading | Right after a loss it can jump back in with no setup, the same way or the other way; after a pain exit the urge to flip is stronger | 93 / 38 | -$7,409 / -$327 |
| Overconfidence | On a hot streak it can push the target further away, take a third trade the plan doesn't allow, or double up to 2 contracts | 43 / 7 | -$6,401 / -$1,714 |
| Escalates risk | Red on the day and deep in a drawdown, it can double up to make the money back faster | 0 / 0 | -$2,069 / -$1,232 |

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought and each lesson from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 7. Where the money went

![Damage ledger](figures/damage.png)

![Ablation](figures/ablation.png)

The ablation switches one habit off at a time across 40 runs (the agent still learns the others). In the forward test, habits that cost money on average: Lets losers run (-$11,621), Revenge trading (-$327), Overconfidence (-$1,714), Escalates risk (-$1,232). Habits that happened to pay in the forward test: Cuts winners short (+$7,613). A habit that pays some of the time is exactly what the agent learns to repeat.

**Why the loss per contract is where it is:** the entry sets the baseline. The twin takes the same entries with no emotions and loses -$101.66 per contract in the forward test (-$49.10 in the backtest, -$26.79 over the 7 years). The habits add the rest: switching all of them off would cut the average forward loss by $7,074, and holding losers (dragging stops, then dumping at the pain point) is the biggest part. Second contracts are rare: 11 of 153 forward trades in the official run, 8 from doubling up at entry and 3 from averaging down.

![Monte Carlo](figures/mc_forward.png)

![Emotions](figures/emotions_forward.png)

## 8. Anatomy of the worst week (2026-07-29 to 2026-08-04, -$7,275)

From the forward-test decision log of the official run (lessons are what it took away from a result):

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
| 07-29 10:10 | Way too stretched, this has to snap back. BUY 1 @ 7423.75, stop 7412.75, target 7435.75. | 83% |  |
| 07-29 10:13 | Down -$538. Not taking the loss here, that would lock it in. Stop goes to 7401.75. | 75% | Lets losers run |
| 07-29 10:26 | Price is right at my stop. They're just running stops before the real move. Moving it to 7390.75. | 75% | Lets losers run |
| 07-29 10:44 | *Exit 1 @ 7394.00: -$1,488 (panic)* | | |
| 07-29 10:45 | Out, out, out. -$1,488. This market is broken. | 70% | Lets losers run |
| 07-29 10:45 | Glad I only had one on for that. | 70% | Overconfidence |
| 07-29 10:45 | Glad I didn't add to that one. | 70% | Lets losers run |
| 07-29 10:45 | Flip! If it won't come back I'll ride it. SELL 1 at 7397.75 and I'll make it all back on this one. | 95% | Revenge trading |
| 07-29 10:52 | Down -$512. Not taking the loss here, that would lock it in. Stop goes to 7419.75. | 63% | Lets losers run |
| 07-29 11:40 | *Exit 1 @ 7395.75: +$100 (cut_winner)* | | |
| 07-29 11:40 | That's enough. Nobody ever went broke taking a profit. Closed for +$100. | 79% | Cuts winners short |
| 07-29 11:45 | Should have had two on that one. | 79% | Overconfidence |
| 07-30 10:00 | New extreme of the day and everyone is late to it. I'm taking the other side: SELL 1 @ 7439.5. | 75% |  |
| 07-30 10:10 | *Exit 1 @ 7431.00: +$425 (cut_winner)* | | |
| 07-30 10:10 | I can't watch this turn red again. Out at 7431.0, +$425 in the bank. | 89% | Cuts winners short |
| 07-30 10:15 | Should have had two on that one. | 89% | Overconfidence |
| 07-31 09:45 | New extreme of the day and everyone is late to it. I'm taking the other side: BUY 1 @ 7483.0. | 81% |  |
| 07-31 09:50 | Price is right at my stop. They're just running stops before the real move. Moving it to 7459.0. | 73% | Lets losers run |
| 07-31 10:03 | Down -$1,238. Not taking the loss here, that would lock it in. Stop goes to 7447.0. | 73% | Lets losers run |
| 07-31 10:04 | *Exit 1 @ 7455.50: -$1,375 (panic)* | | |
| 07-31 10:05 | I CAN'T TAKE THIS. Get me out! -$1,375. I'm done. | 69% | Lets losers run |
| 07-31 10:05 | I should have just taken that first stop. Moving it turned a small loss into a big one. | 69% | Lets losers run |
| 07-31 10:05 | Glad I didn't add to that one. | 69% | Lets losers run |
| 07-31 10:05 | No way I'm ending the day red. BUY 1 @ 7454.25, one good trade fixes everything. | 94% | Revenge trading |
| 07-31 10:07 | Down -$588. Not taking the loss here, that would lock it in. Stop goes to 7430.25. | 62% | Lets losers run |
| 07-31 10:16 | Down -$1,225. Not taking the loss here, that would lock it in. Stop goes to 7418.25. | 62% | Lets losers run |
| 07-31 10:16 | *Exit 1 @ 7428.75: -$1,275 (panic)* | | |
| 07-31 10:20 | I CAN'T TAKE THIS. Get me out! -$1,275. I'm done. | 58% | Lets losers run, Revenge trading |

## 9. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, 92,490,817 records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: 80,830,651 one-second bars, 29 contracts, 28 rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Databento marks 22 dates as degraded; their trading hours are complete, and no trade in either test falls on them.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **Learning.** `src/trader/learner.py`. Each habit has one learned value: how much better giving in has felt than following the plan. The chance of giving in is a softmax over the plan (worth 0) and the habit (learned value plus mood minus the plan's pull, divided by the consistency setting), using one random draw. Each result updates the value with the confirmation-biased learning rates; results are felt through the prospect-theory value function, with present bias for outcomes that come later. The road not taken is played out on the 1-second tape (to its stop, target, pain point or the 15:55 flat) and its lesson waits until the tape has passed that moment. The disciplined twin does not learn.
4. **Tuning.** The entry, the plan and the pain point were chosen on earlier backtest windows and re-tuned on the current backtest in December (section 4). How it learns was tuned on December 30 on the backtest only (section 3). The official run is picked on the backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed 0). Then the forward test was run once.
5. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade, learning included.
6. **Caveats.** The forward test is not fully blind: the window has been run once per version, five times in all (section 4). Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test on Serac's first file. December 2019 to June 2023 was never used to build or tune any version.

## 10. Reproduce

```
pip install -r requirements.txt
python scripts/build_data.py --dbn glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/tune_learning.py '{"name": "current"}'   # tuning harness: backtest only
python scripts/calibrate.py        # official seed, backtest only
python scripts/run_all.py          # backtest + forward + 40 runs + learning frozen + ablation
python scripts/run_history.py      # every six-month period of the 7 years
python scripts/check_degraded.py   # trades on Databento's degraded dates
python scripts/make_report.py      # this report
python scripts/make_submission.py  # stats, equity curves, trade logs, daily P&L for Serac
python scripts/serve_live.py --feed replay --start 2026-06-26 --speed 60   # live demo
```
