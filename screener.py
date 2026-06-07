"""
screener.py
-----------
The scanning engine. Pulls free data from Yahoo (via yfinance) and applies your
momentum rules.

Strategy for speed (free data is slow), in two passes:
  Pass 1 (cheap, batched): download daily price + volume for the whole universe and
          compute price, day-change %, and relative volume. This narrows thousands
          of tickers down to a handful of candidates.
  Pass 2 (expensive, only on candidates): fetch float shares for each candidate and
          apply the float filter. Float is cached for the day (it doesn't change intraday).
"""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

CACHE_DIR = Path(__file__).parent / ".cache"
CACHE_DIR.mkdir(exist_ok=True)

# ---------- float cache (per day) ----------

def _float_cache_path() -> Path:
    return CACHE_DIR / f"float_{date.today().isoformat()}.json"


def _load_float_cache() -> dict:
    p = _float_cache_path()
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            return {}
    return {}


def _save_float_cache(cache: dict) -> None:
    try:
        _float_cache_path().write_text(json.dumps(cache))
    except Exception as e:
        print(f"[screener] WARN: could not write float cache: {e}")


def _get_float(symbol: str, cache: dict) -> int | None:
    """Return float shares outstanding, or None if unknown. Cached for the day."""
    if symbol in cache:
        v = cache[symbol]
        return v  # may be null (we cache misses too, to avoid re-querying)
    val = None
    try:
        info = yf.Ticker(symbol).get_info()
        val = info.get("floatShares") or info.get("sharesOutstanding")
        if val is not None:
            val = int(val)
    except Exception:
        val = None
    cache[symbol] = val
    return val


# ---------- pass 1: cheap batched price/volume metrics ----------

def _chunk(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def _metrics_from_history(df: pd.DataFrame) -> dict | None:
    """Compute price, day-change %, today volume, avg volume, RVol from a daily OHLCV frame."""
    if df is None or df.empty or "Close" not in df:
        return None
    closes = df["Close"].dropna()
    vols = df["Volume"].dropna()
    if len(closes) < 5 or len(vols) < 5:
        return None

    last_price = float(closes.iloc[-1])
    prev_close = float(closes.iloc[-2])
    if prev_close <= 0:
        return None
    change_pct = (last_price - prev_close) / prev_close * 100.0

    today_vol = float(vols.iloc[-1])
    # 30-day average volume excluding today
    hist_vol = vols.iloc[-31:-1]
    avg_vol = float(hist_vol.mean()) if len(hist_vol) else 0.0
    rvol = (today_vol / avg_vol) if avg_vol > 0 else 0.0

    return {
        "price": round(last_price, 4),
        "prev_close": round(prev_close, 4),
        "change_pct": round(change_pct, 2),
        "today_volume": int(today_vol),
        "avg_volume": int(avg_vol),
        "rvol": round(rvol, 2),
        "dollar_volume": int(today_vol * last_price),
    }


def _scan_batch(symbols: list[str], lookback_days: int) -> dict[str, dict]:
    """Download daily history for a batch and compute metrics per symbol."""
    out: dict[str, dict] = {}
    try:
        data = yf.download(
            tickers=symbols,
            period=f"{lookback_days}d",
            interval="1d",
            group_by="ticker",
            auto_adjust=False,
            threads=True,
            progress=False,
        )
    except Exception as e:
        print(f"[screener] batch download error: {e}")
        return out

    # yfinance returns a different shape for 1 vs many tickers
    if len(symbols) == 1:
        m = _metrics_from_history(data)
        if m:
            out[symbols[0]] = m
        return out

    for sym in symbols:
        try:
            df = data[sym]
        except Exception:
            continue
        m = _metrics_from_history(df)
        if m:
            out[sym] = m
    return out


# ---------- public scan functions ----------

def scan_stocks(symbols: list[str], cfg: dict, batch_size: int = 200) -> list[dict]:
    sc = cfg["stocks"]
    lookback = cfg["scan"]["lookback_days"]
    candidates: list[dict] = []

    # Pass 1: cheap metrics, filter on price / change / rvol
    total = len(symbols)
    done = 0
    for batch in _chunk(symbols, batch_size):
        metrics = _scan_batch(batch, lookback)
        for sym, m in metrics.items():
            if not (sc["price_min"] <= m["price"] <= sc["price_max"]):
                continue
            if m["change_pct"] < sc["change_pct_min"]:
                continue
            if m["rvol"] < sc["rvol_min"]:
                continue
            candidates.append({"symbol": sym, "type": "stock", **m})
        done += len(batch)
        print(f"[screener] stocks pass-1 {done}/{total} | candidates so far: {len(candidates)}")

    # Pass 2: float filter (only on the few candidates)
    fcache = _load_float_cache()
    results = []
    for c in candidates:
        flt = _get_float(c["symbol"], fcache)
        c["float"] = flt
        c["float_known"] = flt is not None
        if flt is not None:
            if flt < sc["float_max"]:
                results.append(c)
            # else: known float too big -> drop
        else:
            # float unknown
            if not sc["float_required"]:
                results.append(c)
    _save_float_cache(fcache)

    results.sort(key=lambda x: x["change_pct"], reverse=True)
    return results


def scan_crypto(symbols: list[str], cfg: dict, batch_size: int = 50) -> list[dict]:
    cc = cfg["crypto"]
    lookback = cfg["scan"]["lookback_days"]
    results: list[dict] = []
    for batch in _chunk(symbols, batch_size):
        metrics = _scan_batch(batch, lookback)
        for sym, m in metrics.items():
            if m["change_pct"] < cc["change_pct_min"]:
                continue
            if m["rvol"] < cc["rvol_min"]:
                continue
            if m["dollar_volume"] < cc["min_dollar_volume"]:
                continue
            results.append({"symbol": sym, "type": "crypto", "float": None,
                            "float_known": False, **m})
    results.sort(key=lambda x: x["change_pct"], reverse=True)
    return results


if __name__ == "__main__":
    import yaml
    from universe import get_stock_universe, get_crypto_universe

    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text())
    t = time.time()
    print("Scanning crypto (quick test)...")
    cr = scan_crypto(get_crypto_universe(), cfg)
    for r in cr:
        print(f"  {r['symbol']:10} {r['change_pct']:+.1f}%  RVol {r['rvol']}x  ${r['price']}")
    print(f"crypto scan took {time.time() - t:.1f}s, {len(cr)} matches")
