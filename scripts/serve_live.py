"""Live demo server: streams the emotional trader's decisions to the dashboard over a WebSocket.

    # replay the provided data as if it were live (60x real time) and open http://localhost:8000
    python scripts/serve_live.py --feed replay --start 2026-06-26 --speed 60

    # bridge the trading platform: send JSON lines of trades/1s bars to a TCP port
    python scripts/serve_live.py --feed jsonl --address 127.0.0.1:9100

    # Databento live (same vendor/schema as the provided files; needs DATABENTO_API_KEY)
    python scripts/serve_live.py --feed databento

Optional: --claude rewrites key thoughts with Claude (needs ANTHROPIC_API_KEY or `ant auth login`).
"""
import argparse, asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from trader.config import AgentConfig
from trader.feeds import ReplayFeed, JsonLinesFeed, DatabentoLiveFeed
from trader.live import LiveRunner, history_before
from trader.narrator import Narrator
from trader.config import FORWARD_START

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--feed", choices=["replay", "jsonl", "databento"], default="replay")
ap.add_argument("--start", default=FORWARD_START, help="replay start date / history cut-off (ET); default: the forward test start")
ap.add_argument("--speed", type=float, default=60.0, help="replay speed multiplier")
ap.add_argument("--address", help="host:port for --feed jsonl (default: stdin)")
ap.add_argument("--seed", type=int, default=json.load(open(os.path.join(ROOT, "reports", "calibration.json")))["seed"]
                if os.path.exists(os.path.join(ROOT, "reports", "calibration.json")) else 7)
ap.add_argument("--claude", action="store_true", help="let Claude voice the trader's thoughts")
ap.add_argument("--beginner", action="store_true",
                help="start with no experience; by default the trader starts from what this seed had learned by the end "
                     "of the backtest (reports/learned_states.json), as in the forward test")
ap.add_argument("--port", type=int, default=8000)
args = ap.parse_args()

app = FastAPI()
clients: set[WebSocket] = set()
backlog: list[str] = []
cfg = AgentConfig(seed=args.seed)
learned = None
if not args.beginner:
    _ls = os.path.join(ROOT, "reports", "learned_states.json")
    learned = json.load(open(_ls)).get(str(args.seed), {}).get("backtest_end") if os.path.exists(_ls) else None
    print("trader starts from what seed", args.seed, "learned in the backtest" if learned else "has no saved learning: starts as a beginner")


def _j(o):
    return float(o) if isinstance(o, np.floating) else int(o) if isinstance(o, np.integer) else str(o)


def publish(kind, payload):
    msg = json.dumps({"type": kind, kind: payload}, default=_j)
    backlog.append(msg)
    for ws in list(clients):
        asyncio.create_task(_send(ws, msg))


async def _send(ws, msg):
    try:
        await ws.send_text(msg)
    except Exception:
        clients.discard(ws)


async def run_agent():
    hist, offsets = history_before(args.start)
    if args.feed != "replay":
        offsets = {}   # live prices are real contract prices
    runner = LiveRunner(cfg, hist, offsets, on_bar=lambda b: publish("bar", b), on_event=lambda e: publish("event", e),
                        narrator=Narrator(seed=cfg.seed, use_claude=args.claude), learner_state=learned)
    feed = {"replay": lambda: ReplayFeed(args.start, speed=args.speed),
            "jsonl": lambda: JsonLinesFeed(args.address),
            "databento": lambda: DatabentoLiveFeed()}[args.feed]()
    async for tick in feed:
        runner.on_tick(*tick)


@app.on_event("startup")
async def _start():
    init = json.dumps({"type": "init", "start_equity": cfg.risk.start_equity, "start": args.start, "feed": args.feed})
    backlog.append(init)
    asyncio.create_task(run_agent())


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    for msg in list(backlog):
        await ws.send_text(msg)
    clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clients.discard(ws)


@app.get("/")
async def root():
    return RedirectResponse("/index.html?ws=auto")

app.mount("/", StaticFiles(directory=os.path.join(ROOT, "dashboard")), name="dashboard")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=args.port, log_level="warning")
