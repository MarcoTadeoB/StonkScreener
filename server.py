"""
server.py
---------
Ties everything together:
  * runs the scan loop on a background thread
  * serves the web dashboard (works on desktop + iPhone)
  * exposes a JSON API the dashboard and the iOS widget read from

Run it with:   python server.py     (or use run.bat on Windows)
Then open:     http://localhost:8000      on this computer
               http://<this-pc-ip>:8000   on your iPhone (same Wi-Fi)
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import notify
import screener
import universe

BASE = Path(__file__).parent
CFG = yaml.safe_load((BASE / "config.yaml").read_text())

# Shared state updated by the scanner thread and read by the API.
STATE = {
    "stocks": [],
    "crypto": [],
    "last_scan": None,       # ISO timestamp
    "last_scan_secs": None,  # how long the scan took
    "scanning": False,
    "error": None,
}
_lock = threading.Lock()

EASTERN = ZoneInfo("America/New_York")


def market_is_open() -> bool:
    now = datetime.now(EASTERN)
    if now.weekday() >= 5:  # Sat/Sun
        return False
    return dtime(9, 30) <= now.time() <= dtime(16, 0)


def run_one_scan() -> None:
    with _lock:
        STATE["scanning"] = True
        STATE["error"] = None
    t0 = time.time()
    try:
        scan_stocks = CFG["stocks"]["enabled"] and (
            market_is_open() or not CFG["scan"]["market_hours_only"]
        )
        stock_results = []
        if scan_stocks:
            syms = universe.get_stock_universe()
            stock_results = screener.scan_stocks(syms, CFG)

        crypto_results = []
        if CFG["crypto"]["enabled"]:
            crypto_results = screener.scan_crypto(universe.get_crypto_universe(), CFG)

        with _lock:
            STATE["stocks"] = stock_results
            STATE["crypto"] = crypto_results
            STATE["last_scan"] = datetime.now().isoformat(timespec="seconds")
            STATE["last_scan_secs"] = round(time.time() - t0, 1)

        # Push notifications for new movers (stocks + crypto)
        if CFG["notify"]["enabled"]:
            notify.alert_new_matches(CFG, stock_results + crypto_results)

        print(f"[server] scan done in {STATE['last_scan_secs']}s | "
              f"{len(stock_results)} stocks, {len(crypto_results)} crypto")
    except Exception as e:
        with _lock:
            STATE["error"] = str(e)
        print(f"[server] scan error: {e}")
    finally:
        with _lock:
            STATE["scanning"] = False


def scanner_loop() -> None:
    interval = CFG["scan"]["interval_minutes"] * 60
    while True:
        run_one_scan()
        time.sleep(interval)


# ---------- web app ----------

app = FastAPI(title="Momentum Screener")


@app.get("/api/results")
def api_results():
    with _lock:
        return JSONResponse({
            "stocks": STATE["stocks"],
            "crypto": STATE["crypto"],
            "last_scan": STATE["last_scan"],
            "last_scan_secs": STATE["last_scan_secs"],
            "scanning": STATE["scanning"],
            "error": STATE["error"],
            "criteria": {
                "stocks": CFG["stocks"],
                "crypto": CFG["crypto"],
            },
        })


@app.post("/api/scan-now")
def api_scan_now():
    threading.Thread(target=run_one_scan, daemon=True).start()
    return {"started": True}


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@app.on_event("startup")
def _startup():
    threading.Thread(target=scanner_loop, daemon=True).start()


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("  Momentum Screener starting…")
    print(f"  On this PC:    http://localhost:{CFG['server']['port']}")
    print(f"  On your phone: http://<this-pc-ip>:{CFG['server']['port']}  (same Wi-Fi)")
    print("=" * 60)
    uvicorn.run(app, host=CFG["server"]["host"], port=CFG["server"]["port"])
