# 🚀 Momentum Screener

Your own stock + crypto momentum scanner. It runs on your PC, scans the market
on a loop, shows matches on a web dashboard (computer **and** iPhone), pushes a
notification when a new mover appears, and feeds an iPhone home-screen widget.

## What it scans for

**Stocks** (your criteria — edit in `config.yaml`):
- Price **$2–$20**
- Day change **≥ +10%**
- Relative volume **≥ 5×** the 30-day average
- Float **< 20M** shares (set to 10M for the explosive low-float setup)

**Crypto:** day change ≥ +10%, RVol ≥ 5×, and a minimum dollar volume (price/float
don't apply to crypto).

> The **news catalyst** step is manual by design — when a name pops, tap it to open
> its TradingView chart and confirm the *why* before trading.

---

## 1. One-time setup

1. **Install Python 3.11+** for Windows from https://python.org
   (during install, tick **“Add Python to PATH”**).
2. **Pick your push topic.** Open `config.yaml` and change `ntfy_topic` to your own
   long random string, e.g. `movers-7h3kd92ksla`. Treat it like a password.
3. **Install the ntfy app** on your iPhone (free, App Store). Open it →
   **Subscribe to topic** → type the *exact same* topic string. That's how alerts
   reach your phone.

## 2. Run it

Double-click **`run.bat`**. The first run creates a virtual environment and installs
packages (takes a minute); after that it just starts.

When you see `Uvicorn running…`, open:

- **On this PC:** http://localhost:8000
- **On your iPhone (same Wi-Fi):** `http://<your-pc-ip>:8000`
  Find `<your-pc-ip>` by running `ipconfig` in a terminal → use the **IPv4 Address**
  (looks like `192.168.1.50`).

## 3. Add it to your iPhone home screen (the "app")

In Safari on your iPhone, open `http://<your-pc-ip>:8000` → **Share** → **Add to Home
Screen**. You now have an app icon that opens the full dashboard.

## 4. Add the home-screen widget

1. Install **Scriptable** (free, App Store).
2. Open `scriptable-widget.js` from this folder, copy everything, paste it into a new
   script in Scriptable.
3. Edit the first line `API_URL` to `http://<your-pc-ip>:8000/api/results`.
4. Long-press the home screen → **+** → **Scriptable** → pick a size → add. Then
   long-press the widget → **Edit Widget** → choose this script.

## 5. Test your push notifications

```
.venv\Scripts\activate
python notify.py
```
You should get a test notification on your phone within seconds.

---

## Adjusting your strategy

Everything lives in **`config.yaml`** — price range, float limit, RVol, scan interval,
cooldown. Edit and restart `run.bat`.

## How fast / how fresh?

- Free Yahoo data is delayed ~15 minutes and a full US scan takes a few minutes, so
  the scanner runs every `interval_minutes` (default 5). Great for catching 10%+
  runners (they trend for a while); not for sub-second day-trading.
- **Float** on free data is incomplete. Symbols with unknown float are still shown and
  flagged (`float ?`) unless you set `float_required: true` in `config.yaml`.

## Remote access (use it away from home)

The dashboard/widget reach your PC over your home Wi-Fi. To use them on cellular:
- Easiest: run **Tailscale** (free) on your PC and iPhone — gives a private address
  that works anywhere. Point the iPhone/widget at that address.
- Or expose port 8000 with a tunnel (e.g. `cloudflared`). Add a password if you do —
  the dashboard has none by default.

## Upgrade paths (later)

- **Accurate float + faster data:** swap yfinance for a paid API (Polygon.io / Financial
  Modeling Prep) in `screener.py`.
- **Always-on:** move the backend to a small cloud server (~$5/mo) so it scans and
  alerts even when your PC is off.
- **Native iOS app + true WidgetKit widgets:** you have a Mac — once the engine is
  proven, we can build a SwiftUI app that reads this same `/api/results`.

## Files

| File | What it is |
|------|-----------|
| `config.yaml` | Your criteria & settings (edit this) |
| `server.py` | Runs the scan loop + web app + API |
| `screener.py` | The scanning engine |
| `universe.py` | Builds the stock + crypto symbol lists |
| `notify.py` | Sends ntfy push notifications |
| `static/` | The web dashboard (PWA) |
| `scriptable-widget.js` | The iPhone home-screen widget |
| `run.bat` | One-click start |

⚠️ This is a research/education tool, not financial advice. Free data can be wrong or
delayed — always confirm on your broker/TradingView before trading.
