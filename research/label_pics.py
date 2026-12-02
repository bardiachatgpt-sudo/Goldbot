import sys, json
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.ranges import box_at, _atr
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
df = df.rename(columns={"OPEN": "Open", "HIGH": "High", "LOW": "Low", "CLOSE": "Close"})[["Open", "High", "Low", "Close"]]

def ranges(o, h, l, c):
    atr = _atr(h, l, c); n = len(c)
    inr = [box_at(h, l, c, atr, i) for i in range(n)]
    eps, i = [], 0
    while i < n:
        if inr[i]:
            j = i
            while j + 1 < n and inr[j + 1]: j += 1
            b = inr[j]; eps.append(dict(s=b["s"], e=j, top=b["top"], bot=b["bot"])); i = j + 1
        else: i += 1
    out = []
    for ep in eps:
        if out:
            p = out[-1]; ov = min(p["top"], ep["top"]) - max(p["bot"], ep["bot"])
            if ep["s"] - p["e"] <= 3 and ov >= .5 * min(p["top"] - p["bot"], ep["top"] - ep["bot"]):
                p.update(e=ep["e"], top=max(p["top"], ep["top"]), bot=min(p["bot"], ep["bot"]), s=min(p["s"], ep["s"])); continue
        out.append(dict(ep))
    return out

def spikes(o, h, l, c):
    """اسپایک: ≥ ۲ کندل پشت سر هم هم‌جهت با بدنه ≥ میانگین بدنه‌ی ۲۰ کندل قبل، بسته شدن در ۳۵٪ انتهای کندل،
    هر کندل کلوز جلوتر از کلوز قبلی و کف (خرید) بالاتر از وسط بدنه‌ی قبلی (همپوشانی کم)؛ حرکت خالص ≥ ۲ ATR و
    ER ≥ ۰.۸. یا یک کندل خیلی بزرگ (بدنه ≥ ۳ برابر میانگین و ≥ ۲ ATR)."""
    n = len(c); body = np.abs(c - o); rng = np.maximum(h - l, 1e-9)
    avgb = pd.Series(body).shift(1).rolling(20).mean().values; atr = _atr(h, l, c)
    side = np.sign(c - o); clv = np.where(side > 0, (c - l) / rng, (h - c) / rng)
    strong = (body >= avgb) & (clv >= .65) & (side != 0)
    out, i = [], 1
    while i < n:
        if not strong[i] or not np.isfinite(atr[i]): i += 1; continue
        s, j = side[i], i
        while j + 1 < n and strong[j + 1] and side[j + 1] == s and (c[j + 1] - c[j]) * s > 0 and \
                ((l[j + 1] >= (o[j] + c[j]) / 2) if s > 0 else (h[j + 1] <= (o[j] + c[j]) / 2)):
            j += 1
        net = (c[j] - o[i]) * s
        seg = np.r_[o[i], c[i:j + 1]]; path = np.abs(np.diff(seg)).sum()
        er = net / path if path > 0 else 0
        big1 = (j == i) and body[i] >= 3 * avgb[i] and body[i] >= 2 * atr[i]
        if (j > i and net >= 2 * atr[j] and er >= .8) or big1:
            out.append(dict(s=i, e=j, side=int(s), lo=float(l[i:j + 1].min()), hi=float(h[i:j + 1].max())))
        i = j + 1
    return out

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.patches as P
BG = "#FBF8F1"
def draw(d, rs, sp, a, b, title, path, unit):
    o, h, l, c = (d[k].values for k in ("Open", "High", "Low", "Close"))
    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=100); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    for x in range(a, b):
        ax.vlines(x - a, l[x], h[x], color="black", lw=.9, zorder=3)
        ax.add_patch(P.Rectangle((x - a - .32, min(o[x], c[x])), .64, max(abs(c[x] - o[x]), 1e-3),
                                 facecolor="white" if c[x] >= o[x] else "black", edgecolor="black", lw=.7, zorder=3))
    k = 0
    for r in rs:
        if r["e"] < a or r["s"] >= b: continue
        k += 1
        x0, x1 = max(r["s"], a) - a - .5, min(r["e"], b - 1) - a + .5
        ax.add_patch(P.Rectangle((x0, r["bot"]), x1 - x0, r["top"] - r["bot"], facecolor="#93C5FD", alpha=.35, edgecolor="#1D4ED8", lw=2, zorder=1))
        ax.text(x0, r["top"], f" R{k}", color="#1D4ED8", fontweight="bold", va="bottom", fontsize=10)
    m = 0
    for q in sp:
        if q["e"] < a or q["s"] >= b: continue
        m += 1
        col = "#16A34A" if q["side"] > 0 else "#DC2626"
        x0, x1 = max(q["s"], a) - a - .5, min(q["e"], b - 1) - a + .5
        ax.add_patch(P.Rectangle((x0, q["lo"]), x1 - x0, q["hi"] - q["lo"], facecolor=col, alpha=.18, edgecolor=col, lw=2, zorder=2))
        ax.text((x0 + x1) / 2, q["hi"] if q["side"] > 0 else q["lo"], f"S{m}", color=col, fontweight="bold", ha="center",
                va="bottom" if q["side"] > 0 else "top", fontsize=10)
    tt = d.index[a:b].tz_convert("Asia/Tehran"); st = max(1, (b - a) // 10)
    ax.set_xticks(range(0, b - a, st)); ax.set_xticklabels([x.strftime("%H:%M") for x in tt[::st]], fontsize=9)
    ax.set_xlim(-1, b - a); ax.grid(color="#ECE6D8")
    ax.set_title(title + "   blue R = range · green/red S = spike up/down", loc="left", fontsize=11, fontweight="bold")
    plt.tight_layout(); plt.savefig(path, facecolor=BG); plt.close(fig)

rng = np.random.default_rng(20261202)
items = []
for unit, N, W in (("M1", 20, 120), ("M5", 10, 120)):
    d = df if unit == "M1" else df.resample("5min", label="left", closed="left").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    # کار فقط روی یک تکه‌ی تصادفی برای هر عکس (سریع‌تر): ۳۰۰ کندل قبل + پنجره
    sess = d.index.tz_convert("America/New_York")
    ok = np.where((sess.hour >= 2) & (sess.hour < 16) & (sess.dayofweek < 5))[0]
    ok = ok[(ok > 400) & (ok < len(d) - W - 5)]
    starts = rng.choice(ok, N * 3, replace=False)
    made = 0
    for st0 in starts:
        if made >= N: break
        seg = d.iloc[st0 - 300: st0 + W]
        o, h, l, c = (seg[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
        rs, sp = ranges(o, h, l, c), spikes(o, h, l, c)
        a, b = 300, 300 + W
        if not any(r["e"] >= a for r in rs) and not any(q["e"] >= a for q in sp): continue
        made += 1; num = len(items) + 1
        title = f"#{num} · XAUUSD {unit} · {seg.index[a].tz_convert('Asia/Tehran'):%a %d %b %H:%M} Tehran"
        draw(seg, rs, sp, a, b, title, f"lab/{num:02d}.png", unit)
        items.append(dict(num=num, unit=unit, start=str(seg.index[a]), ranges=sum(r['e'] >= a and r['s'] < b for r in rs), spikes=sum(q['e'] >= a and q['s'] < b for q in sp)))
json.dump(items, open("lab/items.json", "w"), indent=1)
print(len(items), "pictures")
