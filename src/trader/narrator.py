"""The trader's inner voice.

Default: a deterministic, context-aware template engine (no network, reproducible backtests).
Optional: if ANTHROPIC_API_KEY (or an `ant auth login` profile) is available and `use_claude=True`,
Claude rewrites each key thought in the persona's voice (used for the live demo, not the backtest).
"""
from __future__ import annotations
import os, random

PERSONA = ("You are the inner monologue of a 24-year-old who quit a sales job six months ago to day-trade "
           "E-mini S&P 500 futures from a bedroom desk with a $50,000 account. You watch YouTube trading "
           "gurus, you're impatient, you hate being wrong, and you constantly rationalize. Speak in first person, "
           "present tense, 1-2 short sentences, casual and emotional. Never give financial advice; you are a "
           "simulated character in a behavioural-finance demo.")

T = {
    "plan_entry": [
        "Way too stretched, this has to snap back. {side_word} {qty} @ {price}, stop {stop}, target {target}.",
        "New extreme of the day and everyone is late to it. I'm taking the other side: {side_word} {qty} @ {price}.",
        "Nothing goes in a straight line. {side_word} {qty} at {price}, stop {stop}, target {target}. This is the turn.",
    ],
    "flip_entry": [
        "I'm done fighting it, it's obviously going the other way. {side_word} {qty} @ {price}. No setup, I just know.",
        "Flip! If it won't come back I'll ride it. {side_word} {qty} at {price} and I'll make it all back on this one.",
    ],
    "overconf_entry": [
        "I've won {streak} in a row. I can read this tape now. {side_word} {qty} @ {price}. Trend filter? I don't need it.",
        "Honestly I'm just seeing it before it happens. {side_word} {qty} here, size up, this is easy money.",
        "Another one. I'm in the zone. {side_word} {qty} at {price}, rules are for people who can't read price.",
    ],
    "fomo_entry": [
        "It's ripping {dir_word} without me, {move} points in an hour! I can't miss this. Market {side_word} {qty} @ {price}.",
        "Everyone on Twitter is in this move. If I wait for a pullback it'll be gone. {side_word} {qty} at {price}, now.",
        "Ugh, I should've been in already. It'll keep going. {side_word} {qty} @ {price}, I'll put the stop... somewhere.",
    ],
    "revenge_entry": [
        "That stop-out was a stop hunt. I'm getting that {lost} back right now. {side_word} {qty} @ {price}.",
        "No way I'm ending the day red. {side_word} {qty} @ {price}, one good trade fixes everything.",
        "The market took {lost} from me. Fine. {side_word} {qty} @ {price}. It owes me.",
    ],
    "mode_entry": [
        "New system, new me. {mode_desc} says {side_word} here: {qty} @ {price}.",
        "{mode_desc} setup. The guy in the Discord makes 5 figures a month doing this. {side_word} {qty} @ {price}.",
    ],
    "skip_fear": [
        "There's my setup... but I just can't click the button after those losses. Sitting this one out.",
        "Breakout {dir_word}. Probably another fake-out like the last ones. I'll pass.",
    ],
    "stop_widen": [
        "Price is right at my stop. They're just running stops before the real move. Moving it to {stop}.",
        "I'll give it a little more room, to {stop}. It's a good trade, it just needs time.",
        "Down {upnl}. Not taking the loss here, that would lock it in. Stop goes to {stop}.",
        "If I get stopped here it'll reverse right after, it always does. Stop to {stop}.",
    ],
    "stop_cancel": [
        "I'm pulling the stop. Stops are how the big guys take your money. It'll come back.",
        "No stop. I'm not selling the low. I'll close it when it gets back to break-even.",
    ],
    "average_down": [
        "It's cheaper now, better price than my entry! Adding {add} more. Avg is {avg} now.",
        "Averaging down. If it was good at {entry} it's even better at {price}. Now {qty} contracts.",
        "Buffett says buy when others are fearful. Adding {add}. Break-even is closer now, right?",
    ],
    "cut_winner": [
        "Up {upnl}! Taking it before it disappears. A win is a win.",
        "I can't watch this turn red again. Out at {price}, {upnl} in the bank.",
        "That's enough. Nobody ever went broke taking a profit. Closed for {upnl}.",
        "It's pulling back... grab it! Out for {upnl}. Plan said wait for the target but whatever.",
    ],
    "hold_overnight": [
        "Closing bell and I'm down {upnl}. Not booking that. I'll hold overnight, futures always bounce.",
        "It's a day trade that turned into an investment. Holding {qty} overnight, it'll come back by the open.",
    ],
    "stopped": [
        "Stopped out. {pnl}. Of course it turned right after I got out.",
        "Stopped for {pnl}. That's trading I guess. Next one.",
        "Hit my stop, {pnl}. They saw my stop and went for it.",
    ],
    "came_back": [
        "SEE? Told you it would come back. {pnl}. Stops are for amateurs.",
        "And that's why you never take the loss. {pnl}. Patience.",
        "Came all the way back, {pnl}. I knew it. I always know.",
    ],
    "target_hit": [
        "Target hit, exactly like the plan. {pnl}.",
        "Target filled for {pnl}. Being patient actually paid.",
    ],
    "plan_exit_win": [
        "Closing bell exit, {pnl}. Being patient actually paid.",
        "Out at the close for {pnl}. Green day, I'll take it.",
    ],
    "plan_exit_loss": [
        "Flat at the close, {pnl}. Choppy day.",
        "End of day, closed for {pnl}. Tomorrow's another day.",
    ],
    "panic_exit": [
        "I CAN'T TAKE THIS. Get me out! {pnl}. I'm done.",
        "Out, out, out. {pnl}. This market is broken.",
    ],
    "risk_desk": [
        "WHAT? The broker liquidated me. {pnl} on the day, daily loss limit. This is unfair, it was about to turn.",
        "Risk desk closed my position and locked me out for the day. {pnl}. I was SO close to break-even.",
    ],
    "restricted": [
        "The broker just restricted my account to one contract. I'm down {dd} from my high. How do they expect me to make it back with 1 lot?",
    ],
    "mode_switch": [
        "Picking tops doesn't work anymore, the market changed. Switching to {mode_desc}.",
        "That's {losses} losses in a row on {old}. I'm done with it. From now on: {mode_desc}.",
        "Watched a YouTube video last night. {mode_desc} is what the pros actually do. Switching.",
        "Back to basics. {mode_desc}. I should never have left my plan.",
    ],
    "size_up": [
        "Sizing up to {qty} contracts. {why}",
    ],
    "holding_loser": [
        "Come on... just get back to break-even and I'm out.",
        "Down {upnl}. It's fine. It's a pullback. It'll come back.",
        "Not looking at the P&L. It'll come back.",
        "Why is it still going against me? Everyone said this was the bottom.",
    ],
    "holding_winner": [
        "Up {upnl}... don't give it back, don't give it back.",
        "Green. Should I take it? I should take it. Hold, no, take it?",
    ],
    "missed": [
        "It moved {move} points and I'm sitting here flat. I'm missing everything.",
        "Great, another huge move without me.",
    ],
    "target_widen": [
        "Up {upnl} and it's still running. Why take {upnl} when this is going way higher? Target moved to {target}.",
        "Not selling here, this is the big one. Target to {target}.",
        "Everyone's going to be chasing this. Pushing my target to {target}.",
    ],
    "breakeven_exit": [
        "Down {upnl}. Forget the target, if it just gets back to break-even I'm out. Exit order at {target}.",
        "Please just come back to {target}. I'll take a scratch and never do this again.",
    ],
    "rage_quit": [
        "{pnl} this week. I can't even look at a chart right now. Taking a couple of days off.",
        "I'm done. {pnl} in five days. Deleting the app... for now.",
    ],
    "gap_overnight": [
        "Overnight hold: opened at {price}, I'm {upnl}. Still holding.",
    ],
    # lessons: what it takes away from a result. yes/no = it gave in to the habit or not; pos/neg = the habit
    # turned out to feel better (pos) or worse (neg) than following the plan
    "lesson_drag_yes_pos": ["Moving my stop paid off again. Taking a stop is just handing them money.",
                            "Gave it room and it came back. Stops are for people who don't believe in their trades."],
    "lesson_drag_yes_neg": ["I should have just taken that first stop. Moving it turned a small loss into a big one.",
                            "Dragging the stop cost me way more than the stop would have. Never again... probably."],
    "lesson_drag_no_pos": ["Took my stop and of course it came right back. Next time I give it room.",
                           "Stopped out at the exact low again. I'm done with tight stops."],
    "lesson_drag_no_neg": ["Good thing I took that stop, it kept going without me.",
                           "Taking that stop was right. It would have hurt way more."],
    "lesson_add_yes_pos": ["Adding at the low pulled my average right down. That's the trick."],
    "lesson_add_yes_neg": ["Adding to that loser just doubled the pain."],
    "lesson_add_no_pos": ["Should have added down there, it bounced right off the low."],
    "lesson_add_no_neg": ["Glad I didn't add to that one."],
    "lesson_overnight_yes_pos": ["Holding overnight saved me again. Patience pays."],
    "lesson_overnight_yes_neg": ["Should have closed it yesterday instead of hoping."],
    "lesson_overnight_no_pos": ["Closed it at the bell and it came back overnight. Should have held."],
    "lesson_overnight_no_neg": ["Good thing I closed that one yesterday, it only got worse."],
    "lesson_cut_yes_pos": ["Glad I grabbed that profit, it came right back down.",
                           "Took the money and it reversed right after. A win is a win."],
    "lesson_cut_yes_neg": ["Sold too early again, it ran to my target without me."],
    "lesson_cut_no_pos": ["I was up and let it turn. Next time I grab the money.",
                          "Up nicely and I walked away with less. Never letting a winner get away again."],
    "lesson_cut_no_neg": ["Waiting for the target paid off this time."],
    "lesson_push_yes_pos": ["Letting it run was the right call. Targets are for small thinkers."],
    "lesson_push_yes_neg": ["Should have taken my target. Greed turned a winner into nothing."],
    "lesson_push_no_pos": ["Took my target and it kept running. I'm leaving money on the table."],
    "lesson_push_no_neg": ["Taking the target was right, it reversed right after."],
    "lesson_extra_yes_pos": ["That extra trade paid. The two-trade rule is holding me back."],
    "lesson_extra_yes_neg": ["That third trade was one too many."],
    "lesson_extra_no_pos": ["Skipped the setup and it worked without me. I should be trading more."],
    "lesson_extra_no_neg": ["Good thing I sat that one out."],
    "lesson_size_yes_pos": ["Two lots paid double. Size is how you actually get paid."],
    "lesson_size_yes_neg": ["Doubling up on that one hurt. Twice."],
    "lesson_size_no_pos": ["Should have had two on that one."],
    "lesson_size_no_neg": ["Glad I only had one on for that."],
    "lesson_revenge_yes_pos": ["Jumping right back in got it back. That's how you do it."],
    "lesson_revenge_yes_neg": ["Revenge trade, bigger hole. I know, I know."],
    "lesson_revenge_no_pos": ["If I'd jumped right back in I'd have made it all back."],
    "lesson_revenge_no_neg": ["Good thing I didn't jump straight back in after that loss."],
    "lesson_flip_yes_pos": ["Flipping was right. When it's running, go with it."],
    "lesson_flip_yes_neg": ["Flipped and got chopped up on the other side too."],
    "lesson_flip_no_pos": ["It ran the other way right after I got out. Should have flipped."],
    "lesson_flip_no_neg": ["Glad I didn't flip, it chopped right back."],
}

MODE_DESC = {
    "plan": "my plan (fading the stretch)",
    "fader": "fading big moves back to VWAP (\"what goes up must come down\")",
    "scalper": "scalping 1-2 point moves, in and out fast",
    "momentum": "momentum trading, buy strength, sell weakness",
}

JOURNAL = {
    "great": ["Great day, {pnl}. I'm starting to really get this market.",
              "{pnl} today. Thinking about quitting the backup plan entirely and going bigger next week."],
    "good": ["Green day, {pnl}. Could have made more if I'd held, but green is green.",
             "{pnl}. Solid. Took profits like a pro."],
    "flat": ["Basically flat ({pnl}). Choppy, boring market.", "Scratch day, {pnl}."],
    "bad": ["Red day, {pnl}. The market makers were hunting stops all day.",
            "{pnl}. Bad luck mostly. The setups were good, the market just didn't cooperate.",
            "Lost {pnl_abs}. If I'd just held my stop where it was... no, the stop was the problem."],
    "awful": ["{pnl}. I don't want to talk about it. Tomorrow I'm getting it all back.",
              "Brutal. {pnl}. It's the Fed, the algos, whatever. I'll make it back next week with bigger size.",
              "{pnl}. Account is at {equity}. I need one really big day."],
}


def fmt_money(x):
    s = f"${abs(x):,.0f}"
    return ("+" if x >= 0 else "-") + s


class Narrator:
    def __init__(self, seed=0, use_claude=False, model="claude-opus-5-5"):
        self.rng = random.Random(seed)
        self.client = None
        self.model = model
        if use_claude:
            try:
                import anthropic
                self.client = anthropic.Anthropic()
            except Exception:
                self.client = None

    def say(self, kind, **ctx):
        options = T.get(kind) or [kind]
        ctx.setdefault("mode_desc", MODE_DESC.get(ctx.get("mode", "plan"), ctx.get("mode", "")))
        text = self.rng.choice(options).format_map(_Safe(ctx))
        if self.client is not None and kind not in ("holding_loser", "holding_winner"):
            text = self._claude(kind, text, ctx) or text
        return text

    def journal(self, day_pnl, equity, **ctx):
        bucket = "great" if day_pnl > 1500 else "good" if day_pnl > 150 else "flat" if day_pnl > -150 else "bad" if day_pnl > -1500 else "awful"
        return self.rng.choice(JOURNAL[bucket]).format_map(_Safe(dict(pnl=fmt_money(day_pnl), pnl_abs=f"${abs(day_pnl):,.0f}",
                                                                      equity=f"${equity:,.0f}", **ctx)))

    def _claude(self, kind, draft, ctx):
        try:
            emo = ctx.get("emotions", {})
            msg = self.client.beta.messages.create(
                model=self.model, max_tokens=300,
                output_config={"effort": "low"},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                system=PERSONA,
                messages=[{"role": "user", "content":
                           f"Event: {kind}. Emotional state (0-1): {emo}. Facts: {draft}\n"
                           f"Rewrite the facts as your inner thought. Keep every number exactly."}])
            if msg.stop_reason == "refusal":
                return None
            return "".join(b.text for b in msg.content if b.type == "text").strip() or None
        except Exception:
            return None


class _Safe(dict):
    def __missing__(self, k):
        return "{" + k + "}"
