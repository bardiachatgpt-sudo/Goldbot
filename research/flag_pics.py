import sys; sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m5 = pd.read_pickle("m5.pkl"); F = pd.read_pickle("flags.pkl")
o, h, l, c = (m5[k].values for k in ("OPEN","HIGH","LOW","CLOSE"))
TEH = m5.index.tz_convert("Asia/Tehran")
rng = np.random.default_rng(abs(hash(sys.argv[1])) % 1000 if len(sys.argv) > 1 else 1)
want = [("channel","BREAK"),("triangle","BREAK"),("channel","failed"),("triangle","failed"),("rectangle","BREAK"),("channel","BREAK"),("triangle","BREAK"),("triangle","failed")]
used = set(); picks = []
if len(sys.argv) > 2:      # explicit Tehran times: nearest flag whose pole is around that time
    for k, ts in enumerate(sys.argv[2:]):
        t0 = pd.Timestamp(ts, tz="Asia/Tehran")
        picks.append((sys.argv[1] + f"_{k+1}", min(F, key=lambda f: abs((TEH[f["p"]] - t0).total_seconds()))))
else:
    for k, (typ, how) in enumerate(want):
        cand = [f for f in F if f["typ"] == typ and f["how"].startswith(how) and TEH[f["seen"]].date() not in used]
        f = cand[rng.integers(len(cand))]; used.add(TEH[f["seen"]].date()); picks.append((str(k + 1), f))
for k, (name, f) in enumerate(picks):
    s, p, seen, end = f["s"], f["p"], f["seen"], f["end"]
    a, b = max(0, s - 15), min(len(c), end + 10)
    fig, ax = plt.subplots(figsize=(12, 6.5), dpi=110); fig.patch.set_facecolor("#E8F2FD"); ax.set_facecolor("#E8F2FD")
    for x in range(a, b):
        col = "white" if c[x] >= o[x] else "black"
        ax.plot([x, x], [l[x], h[x]], color="black", lw=.8, zorder=2)
        ax.add_patch(plt.Rectangle((x - .35, min(o[x], c[x])), .7, max(abs(c[x] - o[x]), 1e-6), fc=col, ec="black", lw=.7, zorder=3))
    up = f["side"] == "SELL"
    y0, y1 = (h[s], l[p])
    ax.plot([s, p], [h[s] if up else l[s], l[p] if up else h[p]], color="#7C3AED", lw=2.5, alpha=.6, zorder=4)
    ax.text(s, (h[s] if up else l[s]), " pole", color="#7C3AED", fontsize=10, va="bottom" if up else "top")
    ua, ub, la, lb = f["lines"]; xs = np.array([p, end])
    ax.plot(xs, ua * xs + ub, color="#DC2626", lw=1.8, zorder=5); ax.plot(xs, la * xs + lb, color="#16A34A", lw=1.8, zorder=5)
    ax.axvline(seen, color="#2563EB", ls=":", lw=1.4); ax.text(seen, ax.get_ylim()[1], f" flag seen {TEH[seen]:%H:%M}", color="#2563EB", va="top", fontsize=10)
    col = "#16A34A" if f["how"].startswith("BREAK") else "#DC2626"
    ax.scatter([end], [c[end]], s=90, color=col, zorder=6); ax.text(end + .5, c[end], " " + f["how"], color=col, fontsize=10, va="center")
    ax.set_title(f"XAUUSD M5 · {'BEAR' if up else 'BULL'} flag · {f["typ"]} · {TEH[seen]:%a %d %b %Y} (Tehran)", fontsize=12)
    tk = list(range(a, b, 6)); ax.set_xticks(tk); ax.set_xticklabels([f"{TEH[x]:%H:%M}" for x in tk], fontsize=8)
    ax.grid(alpha=.2); ax.set_xlim(a - 1, b + 6); fig.tight_layout(); fig.savefig(f"flag_{name}.png"); plt.close(fig)
    print(name, f["typ"], f["side"], TEH[seen], f["how"], end - seen, "bars")
