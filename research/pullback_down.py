"""روند ثابت (کل بازه صعودی یا نزولی، به انتخاب کاربر) — بدون عوض شدن روند. خط‌چین = نقض کف کندل قبلی (شروع
پولبک)، نقطه‌ی قرمز = پایین‌ترین کف پولبک وقتی پولبک تمام شد (کف بالاتر آمد). Inside bar → مقایسه با کندل مادر."""
import sys, numpy as np, pandas as pd
exec(open("label_pics.py").read().split("def ranges")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.patches as P

def structure(h, l, trend):
    if trend < 0: h, l = -l, -h                    # نزولی = آینه
    ev, cmp_i, phase, ext_i = [], 0, "main", None
    for i in range(1, len(h)):
        c = cmp_i
        if h[i] <= h[c] and l[i] >= l[c]:          # inside bar
            continue
        if phase == "main":
            if l[i] < l[c]:
                ev.append(("viol", c, i)); phase = "pb"; ext_i = i
        else:
            if l[i] < l[ext_i]: ext_i = i
            elif l[i] > l[c]:                      # کف بالاتر → پایان پولبک
                ev.append(("end", ext_i)); phase = "main"
        cmp_i = i
    return ev

d = df.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
W = 36                                             # ۹ ساعت، مثل عکس کاربر
C = d.Close.values; H = d.High.values; L = d.Low.values
# بازه‌هایی که روند روشن دارند: حرکت خالص ≥ ۶۰٪ دامنه‌ی بازه
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
cands = [i for i in range(300, len(d) - W, 6) if (C[i] - C[i + W - 1]) >= .6 * (H[i:i + W].max() - L[i:i + W].min())]
for k, st in enumerate(rng.choice(cands, 2, replace=False)):
    seg = d.iloc[st:st + W]; o, h, l, c = (seg[x].values for x in ("Open", "High", "Low", "Close"))
    trend = 1 if c[-1] > c[0] else -1
    ev = structure(h, l, trend)
    fig, ax = plt.subplots(figsize=(13, 7), dpi=100); BGc = "#ECEEF2"; fig.patch.set_facecolor(BGc); ax.set_facecolor(BGc)
    for x in range(W):
        up = c[x] >= o[x]
        ax.vlines(x, l[x], h[x], color="#22C55E" if up else "#1F2937", lw=1, zorder=3)
        ax.add_patch(P.Rectangle((x - .32, min(o[x], c[x])), .64, max(abs(c[x] - o[x]), 1e-3),
                     facecolor="#4CAF50" if up else "#2B2F36", edgecolor="none", zorder=3))
    span = h.max() - l.min()
    # فاز هر کندل: اصلاحی = از کندل نقض‌کننده تا قبل از پایین‌ترین کف پولبک؛ بقیه اصلی
    corr = np.zeros(W, bool); main = np.ones(W, bool); vi = None
    for e in ev:
        if e[0] == "viol":
            y = l[e[1]] if trend > 0 else h[e[1]]
            ax.plot([e[1], e[2]], [y, y], ls=(0, (3, 3)), color="#374151", lw=1.3, zorder=4); vi = e[2]
        elif vi is not None:
            corr[vi:e[1]] = True; main[vi:e[1]] = False
            if e[1] == vi: corr[vi] = True            # پولبک یک‌کندلی: هم زرد هم قرمز
            vi = None
    if vi is not None: corr[vi:] = True; main[vi:] = False
    for x in range(W):
        hi, lo = (h[x], l[x]) if trend > 0 else (l[x], h[x])
        d_ = .025 * span * (1 if trend > 0 else -1)
        if corr[x]: ax.plot(x, hi + d_, "o", color="#FBBF24", ms=8, zorder=5)     # اصلاحی: صعودی روی سقف، نزولی روی کف
    for e in ev:                                  # قرمز فقط = پایان پولبک (کاربر)
        if e[0] == "end":
            x = e[1]; lo = l[x] if trend > 0 else h[x]
            ax.plot(x, lo - .025 * span * (1 if trend > 0 else -1), "o", color="#F87171", ms=10, zorder=5)
    tt = seg.index.tz_convert("Asia/Tehran")
    ax.set_xticks(range(0, W, 4)); ax.set_xticklabels([x.strftime("%H:%M") for x in tt[::4]], fontsize=9)
    ax.set_xlim(-1, W); ax.grid(color="#DADDE3")
    ax.set_title(f"XAUUSD M15 · {tt[0]:%a %d %b %Y} Tehran · trend {'UP' if trend > 0 else 'DOWN'} · dashed = violation · yellow = corrective phase · red = end of pullback",
                 loc="left", fontsize=11, fontweight="bold")
    plt.tight_layout(); plt.savefig(f"pb/v5down_{k+1}.png", facecolor=BGc); plt.close(fig)
print("ok", len(cands))
