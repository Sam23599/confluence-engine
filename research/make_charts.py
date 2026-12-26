"""Pictures for the guide, drawn from real candles and the engine's own trades.
    python make_charts.py examples            one ordinary winning trade per edition
    python make_charts.py dashboards          the two dashboards, filled by the Pine scripts themselves in the local runtime
    python make_charts.py results             running totals up to today (only after the locked box was opened)"""
import json, os, subprocess, sys, tempfile
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md
import lab, engine_v2 as V

OUT = os.path.join(lab.HERE, "..", "docs", "images")
INK, SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA, RED, GRAY = "#257de0", "#f47230", "#00b894", "#ec4647", "#9c9c9c"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "axes.edgecolor": AXIS, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1, "figure.facecolor": "white"})


def candles(ax, t, o, h, l, c, width):
    up = c >= o
    for m, col in ((up, "#8fbfa9"), (~up, "#d9a3a3")):                               # muted: the trade levels are the story
        ax.vlines(t[m], l[m], h[m], color=col, linewidth=1, zorder=2)
        ax.bar(t[m], np.maximum(np.abs(c - o)[m], (h.max() - l.min()) * 5e-4), width, np.minimum(o, c)[m], color=col, linewidth=0, zorder=2)


def tag(ax, x, y, text, color, dy=0):
    """Level name at the right edge: a short line in the level's colour, then the words in ink."""
    ax.annotate(text, (1.0, y), xycoords=("axes fraction", "data"), xytext=(18, dy), textcoords="offset points", va="center", fontsize=10.5, color=INK)
    ax.annotate("", (1.0, y), xycoords=("axes fraction", "data"), xytext=(14, dy), textcoords="offset points", arrowprops=dict(arrowstyle="-", color=color, lw=2.5))


def style(fig, ax, title, sub, fmt):
    fig.text(.045, .955, title, fontsize=15, weight="bold", va="top"); fig.text(.045, .895, sub, fontsize=11, color=SOFT, va="top")
    ax.xaxis.set_major_formatter(md.DateFormatter(fmt)); ax.tick_params(length=0); ax.grid(axis="x", visible=False); ax.spines["left"].set_visible(False)


def scalp_example(coin="SOLUSDT", version="s1.3"):
    v = V.VERSIONS[version]; b = lab.bars(coin, "5m"); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    t = V.backtest(v, ch, first=int(np.searchsorted(b["t"], pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000)))
    w = t[(t.why == "TP2") & t.hit1 & (t.hold_h > .5)]; q = w.iloc[(w.net - w.net.median()).abs().argmin()]                # the winner in the middle, not the best one
    r = V.readings(ch, b["step"]); n = 48; need = np.where(r["d_trend"] > .9, np.where(r["weekend"], v.fall_weekend, v.fall_up), np.where(r["d_trend"] < -.9, np.nan, v.fall_mixed))
    trig = V.back(b["c"], n) - need * V.seen(ch, V.resample(ch, "1d"), V.atr(V.resample(ch, "1d")))
    a, z = int(q.i) - 75, int(q.i) + 60; T = md.date2num(pd.to_datetime(b["t"][a:z], unit="ms")); s = slice(a, z)
    fig, ax = plt.subplots(figsize=(11, 5.8)); fig.subplots_adjust(left=.075, right=.80, top=.82, bottom=.09)
    candles(ax, T, b["o"][s], b["h"][s], b["l"][s], b["c"][s], .7 * 300 / 86400)
    ax.plot(T[:76], trig[s][:76], color=BLUE, lw=2, zorder=3, drawstyle="steps-mid"); ax.xaxis.set_major_locator(md.HourLocator(interval=2)); e0, e1 = md.date2num(pd.to_datetime([q.t_in, q.t_out], unit="ms"))
    for y, col in ((q.entry, GRAY), (q.stop, RED), (q.tp1, AQUA), (q.tp2, AQUA)): ax.hlines(y, e0, e1, color=col, lw=2, zorder=4)
    ax.plot([e0], [q.entry], "o", ms=9, color=INK, mec="white", mew=2, zorder=6); ax.plot([e1], [q.tp2], "o", ms=9, color=INK, mec="white", mew=2, zorder=6)
    lo, hi = np.nanmin(np.r_[b["l"][s], q.stop]), b["h"][s].max(); ax.set_ylim(lo - .04 * (hi - lo), hi + .05 * (hi - lo)); ax.set_xlim(T[0], T[-1])
    f = lambda x: f"{x:,.2f}"
    tag(ax, 1, q.tp2, f"Take-profit 2   {f(q.tp2)}", AQUA); tag(ax, 1, q.tp1, f"Take-profit 1   {f(q.tp1)}", AQUA); tag(ax, 1, q.entry, f"Buy   {f(q.entry)}", GRAY); tag(ax, 1, q.stop, f"Stop   {f(q.stop)}", RED)
    ax.annotate("Buy trigger: this far below\nthe price of 4 hours ago", (T[22], trig[a + 22]), xytext=(0, -30), textcoords="offset points", fontsize=10.5, color=INK, ha="center", va="top")
    d = pd.to_datetime(q.t, unit="ms")
    style(fig, ax, f"Scalp edition: {coin[:-4]} on the 5-minute chart, {d:%d %B %Y}", f"Price fell {q.fall:.1f} normal days' range in 4 hours. Both take-profits were reached after {q.hold_h:.1f} hours: {q.net:+.2f} R after costs.", "%H:%M")
    fig.savefig(os.path.join(OUT, "example-scalp.png"), dpi=150); plt.close(fig); print("scalp", d, dict(q[["setup", "net", "hold_h", "fall"]]))


def main_example(coin="ETHUSDT", version="v2.3"):
    v = V.VERSIONS[version]; b = lab.bars(coin, "1h"); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    t = V.backtest(v, ch, first=int(np.searchsorted(b["t"], pd.Timestamp("2023-01-01", tz="UTC").timestamp() * 1000)))
    w = t[(t.net > 1.5) & (t.setup == "B") & (t.dir == 1)]; q = w.iloc[(w.net - w.net.median()).abs().argmin()]
    r = V.readings(ch, b["step"]); h1 = r["h1"]; hh = V.seen(r, h1, V.highest(h1["h"], 480)); i = int(q.i); j1 = int(np.searchsorted(b["t"], q.t_out))
    p = V.Position(v.setups[0], 1, q.ref, q.stop, q.entry, int(q.t_in), b["step"]); stops = []
    for k in range(i + 1, j1 + 1): stops.append(p.stop); p.on_candle(int(b["t"][k]), b["o"][k], b["h"][k], b["l"][k], b["c"][k], r["a1"][k])
    a, z = i - 150, j1 + 40; T = md.date2num(pd.to_datetime(b["t"][a:z], unit="ms")); s = slice(a, z)
    fig, ax = plt.subplots(figsize=(11, 5.8)); fig.subplots_adjust(left=.075, right=.80, top=.82, bottom=.09)
    candles(ax, T, b["o"][s], b["h"][s], b["l"][s], b["c"][s], .7 / 24)
    ax.plot(T[:151], hh[a:i + 1], color=BLUE, lw=2, zorder=3); X = md.date2num(pd.to_datetime(b["t"][i + 1:j1 + 1], unit="ms")); ax.plot(X, stops, color=RED, lw=2, zorder=4, drawstyle="steps-post")
    ax.hlines(q.entry, X[0], X[-1], color=GRAY, lw=2, zorder=3); ax.plot([X[0]], [q.entry], "o", ms=9, color=INK, mec="white", mew=2, zorder=6); ax.plot([X[-1]], [q.exit], "o", ms=9, color=INK, mec="white", mew=2, zorder=6)
    lo, hi = min(b["l"][s].min(), min(stops)), b["h"][s].max(); ax.set_ylim(lo - .05 * (hi - lo), hi + .05 * (hi - lo)); ax.set_xlim(T[0], T[-1]); f = lambda x: f"{x:,.0f}"
    tag(ax, 1, q.exit, f"Sold at the stop   {f(q.exit)}", RED); tag(ax, 1, q.entry, f"Buy   {f(q.entry)}", GRAY); tag(ax, 1, q.stop, f"First stop   {f(q.stop)}", RED)
    ax.annotate("20-day high", (T[40], hh[a + 40]), xytext=(0, 9), textcoords="offset points", fontsize=10.5, ha="center")
    ax.annotate("The stop starts here and follows\n8 ATR behind the best price", (X[0], q.stop), xytext=(2, -10), textcoords="offset points", fontsize=10.5, ha="left", va="top")
    d = pd.to_datetime(q.t, unit="ms")
    style(fig, ax, f"Main edition: {coin[:-4]} on the 1-hour chart, {d:%B %Y}", f"An hour closed above the highest price of 20 days. The trade ran {q.hold_h / 24:.0f} days and ended at the trailing stop: {q.net:+.1f} R after costs.", "%d %b")
    fig.savefig(os.path.join(OUT, "example-main.png"), dpi=150); plt.close(fig); print("main", d, dict(q[["setup", "net", "hold_h"]]))


def dashboard(script, coin, tf, end, candles_, out, width, cols):
    """Run the whole Pine script on candles up to `end` and draw the table it fills. Text and colours come from the script; only the
    chart's dark background is swapped for white."""
    tmp = tempfile.mkdtemp(); cut = pd.Timestamp(end, tz="UTC").timestamp() * 1000
    for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split():
        d = lab.frame(lab.bars(c + "USDT", tf, "futures")); d[(d.time < cut) & (d.time >= cut - 420 * lab.STEP["1d"])].to_csv(os.path.join(tmp, c + "USDT.csv"), index=False)
    if tf == "1h":                                                                         # gold and silver, watchlist markets 7 and 8 of the main edition
        sys.path.insert(0, os.path.join(lab.HERE, "pine_runner")); import check_metals as K
        for s in ("XAUUSD", "XAGUSD"):
            b, up = K.metal(s, 0, int(cut) + 7 * lab.STEP["1h"])
            for name, a in (("", b), ("_240", up["240"]), ("_D", up["D"])):
                u = K.utc(a["t"]); k = u < cut; K.write(os.path.join(tmp, s + name + ".csv"), {x: a[x][k] for x in "tohlc"}, u[k])
    subprocess.run(["node", "--max-old-space-size=12000", os.path.join(lab.HERE, "pine_runner", "dashboard.mjs"), os.path.join(lab.HERE, "..", "pine", script), tmp, coin,
                    str(lab.STEP[tf] // 60_000), str(candles_), os.path.join(tmp, "out.json")], check=True)
    q = json.load(open(os.path.join(tmp, "out.json"))); assert not q["warnings"], q["warnings"]
    span = {(m["startRow"], m["startCol"]): m["endCol"] for m in q["merges"]}; rows = [(r, x) for r, x in enumerate(q["cells"]) if any(c and c["text"] for c in x)]
    x0 = np.r_[0, np.cumsum(cols)]; h = .3; fig = plt.figure(figsize=(width, h * len(rows))); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, x0[-1]); ax.set_ylim(len(rows), 0); ax.axis("off")
    def paint(col):                                                                        # Pine's colour over white
        if not col or col.upper().startswith("#1E293B"): return "white"
        v = [int(col[k:k + 2], 16) for k in range(1, len(col), 2)]; a = v[3] / 255 if len(v) > 3 else 1
        return "#" + "".join(f"{round(a * y + (1 - a) * 255):02x}" for y in v[:3])
    for n, (r, cells) in enumerate(rows):
        for k, c in enumerate(cells):
            if not c or c["_merged"] and (r, k) not in span: continue
            a, z = x0[k], x0[span.get((r, k), k) + 1]; ax.add_patch(plt.Rectangle((a, n), z - a, 1, facecolor=paint(c["bgcolor"]), edgecolor=GRID, lw=1))
            ink = "white" if c["text_color"].upper() == "#FFFFFF" else SOFT if len(c["text_color"]) > 7 else INK; left = c["text_halign"] == "left"
            ax.text(a + .08 if left else (a + z) / 2, n + .54, c["text"], ha="left" if left else "center", va="center", fontsize=8.5 if c["text_size"] == "tiny" else 10.5, color=ink)
    fig.savefig(os.path.join(OUT, out), dpi=150); plt.close(fig); print(out, len(rows), "rows")


def results():
    """Running total on the ten majors at the README's risk for ten coins, 2020 to the last candle. 2026 is the locked box."""
    import scoreboard as S
    from evaluate import MS
    lo, hi, box = MS("2020-01-01"), MS("2027-01-01"), pd.Timestamp("2026-01-01"); curves = []
    for name, risk, col, label in (("v2.3", .1, BLUE, "Main 2.3"), ("s1.5", .2, ORANGE, "Scalp 1.5"), ("v1.0", .1, GRAY, "Version 1")):
        if name == "v1.0": t = pd.concat([x["v1.0"] for x in lab.pmap(S.v1_trades, [(c, "15m", "all", lo, hi) for c in lab.MAJORS], 5)]); t = t.assign(size=1.0, t_out=t.t + t.hold_h * 3.6e6)
        else: t = pd.concat(lab.pmap(S.v2_trades, [(name, c, "all", lo, hi) for c in lab.MAJORS], 5))
        t = t[t.filled & (t.why != "END")].sort_values("t_out"); curves.append((label, col, pd.to_datetime(t.t_out, unit="ms"), (risk * t["size"] * t.net).cumsum().to_numpy()))
    end = max(x.iloc[-1] for _, _, x, _ in curves); fig, ax = plt.subplots(figsize=(11, 5.8)); fig.subplots_adjust(left=.075, right=.86, top=.80, bottom=.09)
    ax.axvspan(box, end, color="#f1f1f1", lw=0, zorder=0); ax.axhline(0, color=AXIS, lw=1, zorder=1); ax.text(box + (end - box) / 2, 1.0, "2026: the real test", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=10.5, color=INK)
    for label, col, x, y in curves:
        ax.plot([*x, end], [*y, y[-1]], color=col, lw=2, zorder=3); ax.annotate(label, (end, y[-1]), xytext=(8, 0), textcoords="offset points", va="center", fontsize=10.5, color=INK, annotation_clip=False)
        k = int(np.searchsorted(x.to_numpy(), np.datetime64(box))); print(f"{label}: {y[-1]:+.0f}% in all, {y[-1] - y[k - 1]:+.1f}% in 2026")
    ax.set_xlim(pd.Timestamp("2020-01-01"), end); ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%" if v else "0")
    style(fig, ax, "Ten coins, added up", "Sum of all trades in % of the account, at 0.1% risk per trade (Main, Version 1) and 0.2% (Scalp), after costs.\nThe rules were chosen on 2020 to 2025, so that part flatters. Only the shaded part is a test.", "%Y"); ax.xaxis.set_major_locator(md.YearLocator())
    fig.savefig(os.path.join(OUT, "results.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    if "examples" in sys.argv: scalp_example(); main_example()
    if "results" in sys.argv: results()
    if "dashboards" in sys.argv:
        dashboard("confluence_main.pine", "ETHUSDT", "1h", "2024-02-19T02:00", 2500, "dashboard-main.png", 6.9, [1.95, 1.0, 1.0, 2.95])
        dashboard("confluence_scalp.pine", "ETHUSDT", "5m", "2024-04-12T18:40", 3000, "dashboard-scalp.png", 6.0, [2.0, .8, 3.2])
