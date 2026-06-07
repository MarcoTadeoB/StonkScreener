"""
notify.py
---------
Sends push notifications via ntfy (https://ntfy.sh) — free, no account needed.

How it works: you POST a message to https://ntfy.sh/<your-secret-topic>, and the
ntfy app on your iPhone (subscribed to that same topic) shows a push notification.
Anyone who knows the topic name can read it, so use a long random string.
"""

import time

import requests

# Remember when we last alerted each symbol, to respect the cooldown.
_last_alert: dict[str, float] = {}


def send_notification(cfg: dict, title: str, message: str, click_url: str | None = None,
                      priority: str = "high") -> bool:
    nf = cfg["notify"]
    if not nf.get("enabled"):
        return False
    topic = nf.get("ntfy_topic", "")
    if not topic or "CHANGE-ME" in topic:
        print("[notify] ntfy_topic not set in config.yaml — skipping push")
        return False

    url = f"{nf['ntfy_server'].rstrip('/')}/{topic}"
    headers = {
        "Title": title.encode("utf-8"),
        "Priority": priority,
        "Tags": "rocket,chart_with_upwards_trend",
    }
    if click_url:
        headers["Click"] = click_url
    try:
        r = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=15)
        r.raise_for_status()
        return True
    except Exception as e:
        print(f"[notify] failed to send: {e}")
        return False


def alert_new_matches(cfg: dict, matches: list[dict]) -> None:
    """Notify about symbols that are newly matching (respecting the cooldown)."""
    cooldown = cfg["notify"].get("cooldown_minutes", 60) * 60
    now = time.time()
    fresh = []
    for m in matches:
        sym = m["symbol"]
        if now - _last_alert.get(sym, 0) >= cooldown:
            fresh.append(m)
            _last_alert[sym] = now

    if not fresh:
        return

    # One concise push summarizing the fresh movers
    lines = []
    for m in fresh[:10]:
        flt = ""
        if m["type"] == "stock":
            flt = f", float {m['float']/1e6:.1f}M" if m.get("float_known") else ", float ?"
        lines.append(f"{m['symbol']} {m['change_pct']:+.0f}% (RVol {m['rvol']}x{flt})")

    title = f"🚀 {len(fresh)} new mover{'s' if len(fresh) != 1 else ''}"
    message = "\n".join(lines)
    if len(fresh) > 10:
        message += f"\n…and {len(fresh) - 10} more"
    send_notification(cfg, title, message)


if __name__ == "__main__":
    import yaml
    from pathlib import Path
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text())
    ok = send_notification(cfg, "✅ Test alert", "Your screener push notifications are working!")
    print("sent" if ok else "not sent (check ntfy_topic in config.yaml)")
