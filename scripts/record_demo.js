// Records the demo video of the dashboard replay (reports/demo.webm -> reports/demo.mp4 via ffmpeg).
//   node scripts/record_demo.js
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'reports', 'video');
const W = 1440, H = 900;

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } }, colorScheme: 'dark' });
  const page = await ctx.newPage();
  await page.goto('file://' + path.join(ROOT, 'dashboard', 'index.html'));
  await page.waitForTimeout(3500);
  const results = JSON.parse(fs.readFileSync(path.join(ROOT, 'reports', 'results.json')));
  const F = results.periods.forward;
  const B = results.periods.backtest;
  const E0 = JSON.parse(fs.readFileSync(path.join(ROOT, 'dashboard', 'data', 'forward.json'))).start_equity;
  const m = x => (x >= 0 ? '+' : '-') + '$' + Math.abs(Math.round(x)).toLocaleString('en-US');
  const m2 = x => (x >= 0 ? '+' : '-') + '$' + Math.abs(x).toFixed(2);
  const usd = x => '$' + x.toLocaleString('en-US', { minimumFractionDigits: x % 1 ? 2 : 0, maximumFractionDigits: 2 });
  const d = s => new Date(s + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' });

  await page.addStyleTag({ content: `
    #cap { position: fixed; left: 50%; top: 18px; transform: translateX(-50%); max-width: 1100px; z-index: 99;
      background: rgba(10,14,18,.92); color: #f3f6f9; border-left: 4px solid #f0a04b; padding: 14px 20px; border-radius: 6px;
      font: 500 19px/1.4 "IBM Plex Sans", system-ui, sans-serif; box-shadow: 0 8px 30px rgba(0,0,0,.35); transition: opacity .3s }
    #cap b { color: #f0a04b } #cap small { display:block; font-size: 14px; color: #b9c4cf; margin-top: 4px }
    #card { position: fixed; inset: 0; z-index: 100; display: grid; place-items: center; background: rgba(10,14,18,.96); color: #f3f6f9; transition: opacity .6s }
    #card div { max-width: 900px; font: 400 22px/1.5 "IBM Plex Sans", sans-serif } #card h1 { font: 700 64px/1 "Barlow Condensed", sans-serif; margin: 0 0 16px }
    #card em { color: #f0a04b; font-style: normal }` });
  const cap = async (html, ms) => {
    await page.evaluate(h => { let c = document.getElementById('cap'); if (!c) { c = document.createElement('div'); c.id = 'cap'; document.body.appendChild(c); } c.innerHTML = h; c.style.opacity = 1; }, html);
    if (ms) await page.waitForTimeout(ms);
  };
  const card = async (html, ms) => {
    await page.evaluate(h => { const c = document.createElement('div'); c.id = 'card'; c.innerHTML = '<div>' + h + '</div>'; document.body.appendChild(c); }, html);
    await page.waitForTimeout(ms);
    await page.evaluate(() => { const c = document.getElementById('card'); c.style.opacity = 0; setTimeout(() => c.remove(), 700); });
    await page.waitForTimeout(700);
  };
  const speed = v => page.selectOption('#speed', String(v));
  const play = () => page.click('#play');
  const scroll = y => page.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), y);
  const seekFrac = f => page.evaluate(f => { const s = document.getElementById('scrub'); s.value = Math.round(f * +s.max); s.dispatchEvent(new Event('input')); }, f);

  await card(`<h1>TILT</h1>An AI agent that day-trades E-mini S&amp;P 500 futures like an <em>inexperienced human</em>.<br>
    It has one simple written plan. Fear, hope and ego get in the way,<br>and it <em>learns its bad habits</em> from its own trades.<br><br>
    <small>Forward test on the last 6 months of Serac's 7-year ES data (${d(F.start)} to ${d(F.end)}). Simulated $${E0.toLocaleString('en-US')} account, no commission or slippage.<br>Each run starts as a beginner with no habits. How it learns was tuned on the backtest only.</small>`, 9000);

  await cap('<b>Day one.</b> The plan: pick the top or bottom of a stretched morning move, with a 7 to 12 point stop and target.<small>Watch the inner voice (right) and the emotion gauges as the trade goes wrong.</small>');
  await speed(3); await play(); await page.waitForTimeout(9000); await speed(10);
  await cap('When price touches its stop it <b>drags the stop</b>, then dumps the trade at the point of maximum pain, never less than double the planned loss.<small>Then it jumps the other way with no signal. Every decision is logged with confidence, emotions and the habits behind it.</small>');
  await page.waitForTimeout(9000); await play();

  const mistakes = [
    'Each "Next mistake" jump lands on an emotional decision: moved stops, early exits, panic exits, revenge trades.',
    'The bottom-left panel is the damage ledger: what each habit has cost (red) or happened to pay (green) compared with following the plan.',
    'After a pain exit it often <b>jumps straight back in the other way</b> with no signal: a revenge trade.',
    'Winning streaks breed <b>overconfidence</b>: a second contract, an extra trade, a target pushed further away.',
  ];
  for (const [i, t] of mistakes.entries()) {
    await page.click('#nextmistake');
    await scroll(i === 1 ? 760 : 0);
    await cap(t, 6500);
  }
  await scroll(0);

  await cap('<b>Fast-forward through six months.</b> Orange = the emotional trader. Blue = its disciplined twin taking the same entries with no emotions.', 0);
  await speed(200); await play(); await scroll(560); await page.waitForTimeout(16000);
  await page.evaluate(() => document.getElementById('play').click());
  await seekFrac(1); await page.waitForTimeout(800);
  await cap(`Forward test, official run: <b>${m(F.emotional.net_pnl)}</b>, <b>${m2(F.emotional.avg_per_contract)} per contract</b>, profit factor ${F.emotional.profit_factor}, max drawdown ${usd(F.emotional.max_drawdown)}.<small>Average of 40 runs: ${m2(F.monte_carlo.avg_per_contract.mean)} per contract, and every run loses money. No daily loss limit, no costs: it keeps trading through every drawdown.</small>`, 9000);
  await scroll(5000);
  await cap('<b>What it taught itself.</b> By the end it drags its stop at almost every touch and grabs small profits early, but it no longer averages down: the extra contract hurt too much.<small>Nobody sets these chances. Each comes from how its own past choices felt: losses hurt more than gains, and a loss now hurts more than one later.</small>', 9000);

  await page.click('#p-backtest'); await page.waitForTimeout(6000); await scroll(0);
  await cap(`<b>Backtest, ${d(B.start)} to ${d(B.end)}.</b> ${m(B.emotional.net_pnl)} net, ${m2(B.emotional.avg_per_contract)} per contract (official run).`, 0);
  await seekFrac(0.58); await speed(10); await play(); await page.waitForTimeout(12000); await play();
  await scroll(760);
  await cap('It wins most of its trades and still loses: winners get cut early, losers get dragged and dumped at the worst price.<small>Holding losers sometimes works, which is exactly how the habit gets learned.</small>', 8000);

  await card(`<h1>What it shows</h1>A functioning agent, not a chatbot: it perceives 1-second ES data, keeps an emotional state, learns from its own trades, decides, and trades a simulated account.<br><br>
    7-12 point brackets it then drags &middot; usually 1 contract, max 2 &middot; habits learned, not set by hand &middot; a disciplined twin for comparison &middot; 40-run Monte Carlo &middot; live mode over WebSocket.<br><br>
    <small>Repo: python scripts/run_all.py &middot; python scripts/serve_live.py --feed replay</small>`, 7000);

  const video = page.video();
  await ctx.close(); await browser.close();
  const src = await video.path();
  const webm = path.join(OUT, 'demo.webm');
  fs.renameSync(src, webm);
  try {
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', webm, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'medium', '-movflags', '+faststart', path.join(OUT, 'demo.mp4')]);
    console.log('wrote', path.join(OUT, 'demo.mp4'));
  } catch (e) { console.log('ffmpeg conversion failed; webm kept at', webm); }
})();
