"""
universe.py
-----------
Builds the list of symbols to scan.

US stocks:  downloaded once per day from the public Nasdaq Trader listing files
            (nasdaqlisted.txt + otherlisted.txt). Cached to disk so we don't
            re-download on every scan.

Crypto:     a curated list of liquid coins in Yahoo Finance format (e.g. BTC-USD).
"""

import io
import json
import time
from datetime import date
from pathlib import Path

import requests

CACHE_DIR = Path(__file__).parent / ".cache"
CACHE_DIR.mkdir(exist_ok=True)

NASDAQ_LISTED = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
OTHER_LISTED = "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"

# A solid set of liquid crypto pairs. Add/remove freely (must be Yahoo "-USD" symbols).
CRYPTO_SYMBOLS = [
    "BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD", "ADA-USD",
    "AVAX-USD", "LINK-USD", "DOT-USD", "MATIC-USD", "LTC-USD", "BCH-USD",
    "SHIB-USD", "TRX-USD", "UNI-USD", "ATOM-USD", "XLM-USD", "ETC-USD",
    "FIL-USD", "APT-USD", "ARB-USD", "OP-USD", "NEAR-USD", "INJ-USD",
    "SUI-USD", "SEI-USD", "PEPE-USD", "WIF-USD", "RNDR-USD", "TIA-USD",
    "AAVE-USD", "MKR-USD", "ALGO-USD", "FTM-USD", "SAND-USD", "MANA-USD",
    "IMX-USD", "GRT-USD", "LDO-USD", "STX-USD",
]


def _download_text(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (momentum-screener)"}
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    return r.text


def _parse_pipe_file(text: str, symbol_col: str, etf_col: str | None,
                     test_col: str | None) -> list[str]:
    """Nasdaq listing files are pipe-delimited with a header row and a trailer line."""
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("File Creation Time")]
    if not lines:
        return []
    header = lines[0].split("|")
    idx = {name: i for i, name in enumerate(header)}
    out = []
    for ln in lines[1:]:
        parts = ln.split("|")
        if len(parts) < len(header):
            continue
        sym = parts[idx[symbol_col]].strip()
        if not sym:
            continue
        # Skip test issues
        if test_col and test_col in idx and parts[idx[test_col]].strip() == "Y":
            continue
        # Skip ETFs (we want common stock for the float/momentum strategy)
        if etf_col and etf_col in idx and parts[idx[etf_col]].strip() == "Y":
            continue
        # Yahoo uses '-' for share classes (BRK.B -> BRK-B) and rejects weird symbols.
        sym = sym.replace(".", "-")
        if any(c in sym for c in ("$", "^", " ")):
            continue
        out.append(sym)
    return out


def get_stock_universe(force_refresh: bool = False) -> list[str]:
    """Full list of US common-stock tickers, cached once per calendar day."""
    cache_file = CACHE_DIR / f"us_universe_{date.today().isoformat()}.json"
    if cache_file.exists() and not force_refresh:
        return json.loads(cache_file.read_text())

    symbols: set[str] = set()
    try:
        nq = _parse_pipe_file(_download_text(NASDAQ_LISTED),
                              symbol_col="Symbol", etf_col="ETF", test_col="Test Issue")
        symbols.update(nq)
    except Exception as e:
        print(f"[universe] WARN: could not fetch nasdaqlisted: {e}")
    try:
        ot = _parse_pipe_file(_download_text(OTHER_LISTED),
                              symbol_col="ACT Symbol", etf_col="ETF", test_col="Test Issue")
        symbols.update(ot)
    except Exception as e:
        print(f"[universe] WARN: could not fetch otherlisted: {e}")

    result = sorted(symbols)
    if result:
        cache_file.write_text(json.dumps(result))
    print(f"[universe] {len(result)} US tickers loaded")
    return result


def get_crypto_universe() -> list[str]:
    return list(CRYPTO_SYMBOLS)


if __name__ == "__main__":
    t = time.time()
    stocks = get_stock_universe(force_refresh=True)
    print(f"stocks: {len(stocks)}  (first 10: {stocks[:10]})")
    print(f"crypto: {len(get_crypto_universe())}")
    print(f"took {time.time() - t:.1f}s")
