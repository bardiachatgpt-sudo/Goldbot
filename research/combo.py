from classify import *
d5 = df.resample("5min", label="left", closed="left").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
M = pd.Timedelta(minutes=1); F = pd.Timedelta(minutes=5)
def go(num, st, W=240, tag=""):
    m1w = df.iloc[st - 300: st + W]; k1 = classify(m1w); A = 300
    m1 = m1w.iloc[A:]; t0, t1 = m1.index[0], m1.index[-1]
    e5 = d5.index.searchsorted(t1, "right"); p = max(0, e5 - 420); seg = d5.iloc[p:e5]; k5 = classify(seg)
    X = lambda t: (t - t0) / M
    o, h, l, c = (m1[x].values for x in ("Open", "High", "Low", "Close"))
    fig, ax = plt.subplots(figsize=(15, 7.5), dpi=100); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    for x in range(W):
        ax.vlines(x, l[x], h[x], color="black", lw=.7, zorder=5)
        ax.add_patch(P.Rectangle((x - .32, min(o[x], c[x])), .64, max(abs(c[x] - o[x]), 1e-3),
                     facecolor="white" if c[x] >= o[x] else "black", edgecolor="black", lw=.5, zorder=5))
    # ---- M5 background (faint, dashed-free thick outline, label at top) ----
    idx = seg.index; vis5 = lambda z: idx[z["e"]] + F > t0 and idx[z["s"]] <= t1
    span5 = lambda z: (max(X(idx[z["s"]]) - .5, -1), min(X(idx[z["e"]] + F) - .5, W))
    for z in filter(vis5, k5["R"]):
        x0, x1 = span5(z)
        ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#9CA3AF", alpha=.13, edgecolor="#6B7280", lw=3, zorder=0))
        ax.text(x0 + 1, z["top"], f"M5 RANGE {z['bot']:.2f}–{z['top']:.2f} (${z['top'] - z['bot']:.1f})", color="#4B5563", fontweight="bold", va="bottom", fontsize=12)
    for z in filter(vis5, k5["C"]):
        x0, x1 = span5(z); col = "#6B7280"
        f = lambda xx: z["a"] + z["b"] * ((xx + .5) - X(idx[z["s"]])) / 5
        ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]), (x0, f(x0) + z["up"])],
                     facecolor="#9CA3AF", alpha=.13, edgecolor=col, lw=3, zorder=0))
        ax.text(x0 + 1, f(x0 + 1) + z["up"], "M5 CHANNEL " + ("↑" if z["side"] > 0 else "↓"), color="#4B5563", fontweight="bold", va="bottom", fontsize=12)
    for z in filter(vis5, k5["S"]):
        x0, x1 = span5(z)
        ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor="#9CA3AF", alpha=.18, edgecolor="#6B7280", lw=3, zorder=0))
        ax.text((x0 + x1) / 2, z["hi"] if z["side"] > 0 else z["lo"], "M5 SPIKE " + ("↑" if z["side"] > 0 else "↓"), color="#4B5563",
                fontweight="bold", ha="center", va="bottom" if z["side"] > 0 else "top", fontsize=11)
    # ---- M1 on top ----
    o1, h1, l1, c1 = (m1w[x].values for x in ("Open", "High", "Low", "Close"))
    vis = lambda z: z["e"] >= A; clip = lambda z: (max(z["s"], A) - A - .5, z["e"] - A + .5)
    for z in filter(vis, k1["C"]):
        col = "#0D9488" if z["side"] > 0 else "#EA580C"; x0, x1 = clip(z)
        f = lambda X_: z["a"] + z["b"] * (X_ + A - z["s"])
        ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]), (x0, f(x0) + z["up"])],
                     facecolor=col, alpha=.18, edgecolor=col, lw=1.8, zorder=2))
        ax.text(x0, f(x0) + z["up"], " C↑" if z["side"] > 0 else " C↓", color=col, fontweight="bold", va="bottom", fontsize=10)
    for z in filter(vis, k1["R"]):
        x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#93C5FD", alpha=.35, edgecolor="#1D4ED8", lw=1.8, zorder=2))
        ax.text(x0, z["top"], " R", color="#1D4ED8", fontweight="bold", va="bottom", fontsize=10)
    for z in filter(vis, k1["MC"]):
        x0, x1 = clip(z); lo, hi = l1[max(z["s"], A):z["e"] + 1].min(), h1[max(z["s"], A):z["e"] + 1].max()
        ax.add_patch(P.Rectangle((x0, lo), x1 - x0, hi - lo, fill=False, edgecolor="#7C3AED", lw=1.8, zorder=3))
        ax.text((x0 + x1) / 2, hi if z["side"] > 0 else lo, "MC", color="#7C3AED", fontweight="bold", ha="center",
                va="bottom" if z["side"] > 0 else "top", fontsize=9)
    for z in filter(vis, k1["S"]):
        col = "#16A34A" if z["side"] > 0 else "#DC2626"; x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor=col, alpha=.3, edgecolor=col, lw=1.8, zorder=3))
        ax.text((x0 + x1) / 2, z["hi"] if z["side"] > 0 else z["lo"], "S", color=col, fontweight="bold", ha="center",
                va="bottom" if z["side"] > 0 else "top", fontsize=10)
    ax.set_xlim(-1, W); lo_, hi_ = l.min(), h.max(); pad = (hi_ - lo_) * .12; ax.set_ylim(lo_ - pad, hi_ + pad)
    tt = m1.index.tz_convert("Asia/Tehran")
    ax.set_xticks(range(0, W, 20)); ax.set_xticklabels([x.strftime("%H:%M") for x in tt[::20]], fontsize=9)
    ax.grid(color="#ECE6D8")
    ax.set_title(f"#{num} · XAUUSD M1 · {tt[0]:%a %d %b} Tehran   grey = M5 structure · colour = M1 (R range, C channel, MC micro ch, S spike)",
                 loc="left", fontsize=11, fontweight="bold")
    plt.tight_layout(); plt.savefig(f"lab3/{num:02d}.png", facecolor=BG); plt.close(fig)

import os; os.makedirs("lab3", exist_ok=True)
items = json.load(open("lab/items.json"))
for it in items:
    if it["unit"] != "M1": continue
    go(it["num"], df.index.get_loc(pd.Timestamp(it["start"])) - 60)
print("ok")
