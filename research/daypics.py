import sys, pickle
exec(open("label_pics.py").read().split("def ranges")[0])
from bot.phases import classify
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.patches as P
BG = "#FBF8F1"
TZ = "Asia/Tehran"
D0 = pd.Timestamp(sys.argv[1], tz=TZ); OUT = f"day_{D0:%m%d}"
dat = pickle.load(open(f"{OUT}/rows.pkl", "rb")); rows, kH, H5 = dat["rows"], dat["kH"], dat["H5"]
M = pd.Timedelta(minutes=1); F = pd.Timedelta(minutes=5)
blocks = [(5, 9), (9, 13), (13, 17), (17, 21), (21, 24)]
for bi, (a_h, b_h) in enumerate(blocks):
    t0, t1 = D0 + pd.Timedelta(hours=a_h), D0 + pd.Timedelta(hours=b_h)
    pos = np.where((df.index >= t0) & (df.index < t1))[0]
    if len(pos) < 30: continue
    st = pos[0]; W = len(pos)
    m1w = df.iloc[st - 300: st + W + 30]; k1 = classify(m1w); A = 300          # M1 hindsight (+30 min after)
    m1 = df.iloc[st: st + W]; X = lambda t: (t - m1.index[0]) / M
    o, h, l, c = (m1[x].values for x in ("Open", "High", "Low", "Close"))
    fig, ax = plt.subplots(figsize=(16, 8), dpi=100); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    for x in range(W):
        ax.vlines(x, l[x], h[x], color="black", lw=.7, zorder=5)
        ax.add_patch(P.Rectangle((x - .32, min(o[x], c[x])), .64, max(abs(c[x] - o[x]), 1e-3),
                     facecolor="white" if c[x] >= o[x] else "black", edgecolor="black", lw=.5, zorder=5))
    idx = H5.index; vis5 = lambda z: idx[z["e"]] + F > m1.index[0] and idx[z["s"]] <= m1.index[-1]
    span5 = lambda z: (max(X(idx[z["s"]]) - .5, -1), min(X(idx[z["e"]] + F) - .5, W))
    for z in filter(vis5, kH["R"]):
        x0, x1 = span5(z)
        ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#9CA3AF", alpha=.13, edgecolor="#6B7280", lw=3, zorder=0))
        ax.text(x0 + 1, z["top"], f"M5 RANGE {z['bot']:.1f}–{z['top']:.1f}", color="#4B5563", fontweight="bold", va="bottom", fontsize=11)
    for z in filter(vis5, kH["C"]):
        x0, x1 = span5(z)
        f = lambda xx: z["a"] + z["b"] * ((xx + .5) - X(idx[z["s"]])) / 5
        ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]), (x0, f(x0) + z["up"])],
                     facecolor="#9CA3AF", alpha=.13, edgecolor="#6B7280", lw=3, zorder=0))
        ax.text(x0 + 1, f(x0 + 1) + z["up"], "M5 CHANNEL " + ("↑" if z["side"] > 0 else "↓"), color="#4B5563", fontweight="bold", va="bottom", fontsize=11)
    for z in filter(vis5, kH["S"]):
        x0, x1 = span5(z)
        ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor="#9CA3AF", alpha=.2, edgecolor="#6B7280", lw=3, zorder=0))
        ax.text((x0 + x1) / 2, z["hi"] if z["side"] > 0 else z["lo"], "M5 SPIKE", color="#4B5563", fontweight="bold", ha="center",
                va="bottom" if z["side"] > 0 else "top", fontsize=10)
    l1, h1 = m1w.Low.values, m1w.High.values
    vis = lambda z: z["e"] >= A and z["s"] < A + W; clip = lambda z: (max(z["s"], A) - A - .5, min(z["e"], A + W - 1) - A + .5)
    for z in filter(vis, k1["C"]):
        col = "#0D9488" if z["side"] > 0 else "#EA580C"; x0, x1 = clip(z)
        f = lambda X_: z["a"] + z["b"] * (X_ + A - z["s"])
        ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]), (x0, f(x0) + z["up"])],
                     facecolor=col, alpha=.15, edgecolor=col, lw=1.5, zorder=2))
    for z in filter(vis, k1["R"]):
        x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#93C5FD", alpha=.3, edgecolor="#1D4ED8", lw=1.5, zorder=2))
    for z in filter(vis, k1["S"]):
        col = "#16A34A" if z["side"] > 0 else "#DC2626"; x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor=col, alpha=.3, edgecolor=col, lw=1.5, zorder=3))
    lo_, hi_ = l.min(), h.max(); pad = (hi_ - lo_) * .1
    for r in rows:
        if not (m1.index[0] <= r["T"] <= m1.index[-1]): continue
        x = X(r["T"]); i = int(x)
        if r["kind"] == "gap":
            col = "#16A34A" if r["res"] == "WIN" else "#DC2626" if r["res"] == "LOSS" else "#6B7280"
            y = h[i] + pad * .35 if r["side"] < 0 else l[i] - pad * .35
            ax.annotate(f"{r['num']}", (x, h[i] if r["side"] < 0 else l[i]), xytext=(x, y), ha="center",
                        va="bottom" if r["side"] < 0 else "top", fontsize=10, fontweight="bold", color="white",
                        bbox=dict(boxstyle="round,pad=.2", fc=col, ec="none"), arrowprops=dict(arrowstyle="-", color=col), zorder=8)
        else:
            y = h[i] + pad * .6 if r["side"] > 0 else l[i] - pad * .6
            ax.annotate(f"⚠{r['num']}", (x, h[i] if r["side"] > 0 else l[i]), xytext=(x, y), ha="center",
                        va="bottom" if r["side"] > 0 else "top", fontsize=10, fontweight="bold", color="#7C3AED",
                        bbox=dict(boxstyle="round,pad=.2", fc="white", ec="#7C3AED"), arrowprops=dict(arrowstyle="-", color="#7C3AED"), zorder=8)
    ax.set_xlim(-1, W); ax.set_ylim(lo_ - pad, hi_ + pad)
    tt = m1.index.tz_convert(TZ)
    ax.set_xticks(range(0, W, 20)); ax.set_xticklabels([x.strftime("%H:%M") for x in tt[::20]], fontsize=9)
    ax.grid(color="#ECE6D8")
    ax.set_title(f"XAUUSD M1 · {tt[0]:%a %d %b} {tt[0]:%H:%M}–{tt[-1]:%H:%M} Tehran (HINDSIGHT) · grey = M5 · colour = M1 · "
                 "numbers = gaps (green win, red loss, above = sell, below = buy) · ⚠ = edge alert", loc="left", fontsize=10, fontweight="bold")
    plt.tight_layout(); plt.savefig(f"{OUT}/{bi+1}.png", facecolor=BG); plt.close(fig)
print("ok")
