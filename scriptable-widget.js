// ============================================================
//  Momentum Screener — iOS Home-Screen Widget (Scriptable)
// ============================================================
// HOW TO USE:
//   1. Install the free "Scriptable" app from the iOS App Store.
//   2. Open Scriptable -> tap + -> paste this whole file.
//   3. Set API_URL below to your PC's address on your Wi-Fi,
//        e.g. "http://192.168.1.50:8000/api/results"
//      (Find your PC IP: run `ipconfig` on Windows -> IPv4 Address.)
//   4. Run once inside Scriptable to test.
//   5. Long-press your iPhone home screen -> + -> Scriptable ->
//        choose a size -> add. Then long-press the widget ->
//        "Edit Widget" -> Script = this script.
//
//  TIP: For access away from home Wi-Fi you'll need to expose the
//       server over the internet (see README "Remote access").
// ============================================================

const API_URL = "http://CHANGE-ME-PC-IP:8000/api/results";
const TAB = "stocks"; // "stocks" or "crypto"
const MAX_ROWS = 6;

const BG1 = new Color("#0b0e14");
const BG2 = new Color("#141925");
const GREEN = new Color("#2ecc71");
const RED = new Color("#e74c3c");
const MUTED = new Color("#8b95a7");
const WHITE = new Color("#e6eaf2");

async function fetchData() {
  try {
    const req = new Request(API_URL);
    req.timeoutInterval = 10;
    return await req.loadJSON();
  } catch (e) {
    return null;
  }
}

function createWidget(data) {
  const w = new ListWidget();
  const grad = new LinearGradient();
  grad.colors = [BG1, BG2];
  grad.locations = [0, 1];
  w.backgroundGradient = grad;
  w.setPadding(12, 14, 12, 14);

  if (!data) {
    const t = w.addText("⚠️ Can't reach screener");
    t.textColor = WHITE; t.font = Font.semiboldSystemFont(13);
    const s = w.addText("Check API_URL / PC is on");
    s.textColor = MUTED; s.font = Font.systemFont(10);
    return w;
  }

  const rows = (data[TAB] || []);
  const header = w.addStack();
  const title = header.addText(TAB === "crypto" ? "🪙 Crypto Movers" : "🚀 Stock Movers");
  title.textColor = WHITE; title.font = Font.boldSystemFont(13);
  header.addSpacer();
  const cnt = header.addText(String(rows.length));
  cnt.textColor = MUTED; cnt.font = Font.semiboldSystemFont(12);
  w.addSpacer(6);

  if (rows.length === 0) {
    const e = w.addText("No matches right now");
    e.textColor = MUTED; e.font = Font.systemFont(12);
  } else {
    for (const r of rows.slice(0, MAX_ROWS)) {
      const row = w.addStack();
      row.centerAlignContent();
      const sym = row.addText(r.symbol);
      sym.textColor = WHITE; sym.font = Font.semiboldSystemFont(13);
      row.addSpacer();
      const sub = row.addText(`${r.rvol}x`);
      sub.textColor = MUTED; sub.font = Font.systemFont(11);
      row.addSpacer(8);
      const chg = row.addText(`${r.change_pct >= 0 ? "+" : ""}${Math.round(r.change_pct)}%`);
      chg.textColor = r.change_pct >= 0 ? GREEN : RED;
      chg.font = Font.boldSystemFont(13);
      w.addSpacer(3);
    }
  }

  w.addSpacer();
  const foot = w.addText(data.last_scan ? "Updated " + new Date(data.last_scan).toLocaleTimeString() : "");
  foot.textColor = MUTED; foot.font = Font.systemFont(9);
  return w;
}

const data = await fetchData();
const widget = createWidget(data);
if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  await widget.presentMedium();
}
Script.complete();
