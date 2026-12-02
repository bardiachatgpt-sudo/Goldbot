import sys, json
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.ranges import box_at, _atr
# load data + spikes/ranges/draw helpers from label_pics without running its main part
src = open("label_pics.py").read().split("rng = np.random.default_rng")[0]
exec(src)

def fit(c, s, e):
    y = c[s:e + 1]; x = np.arange(len(y)); b, a = np.polyfit(x, y, 1)
    f = a + b * x; ss = ((y - y.mean()) ** 2).sum(); r2 = 1 - ((y - f) ** 2).sum() / ss if ss > 0 else 0
    return a, b, r2

def micro(o, h, l, c, atr, lab):
    """میکروکانال: ≥ ۵ کندل که کف هر کندل پایین‌تر از کف قبلی نرود (نزولی: سقف بالاتر نرود)، تلورانس 0.15 ATR،
    حرکت خالص ≥ 1.5 ATR."""
    out, n = [], len(c)
    for sd in (1, -1):
        i = 1
        while i < n:
            j = i
            while j + 1 < n and np.isfinite(atr[j + 1]) and (
                    (l[j + 1] >= l[j] - .03 * atr[j + 1]) if sd > 0 else (h[j + 1] <= h[j] + .03 * atr[j + 1])):
                j += 1
            s = i - 1
            if j - s + 1 >= 5 and np.isfinite(atr[j]) and (c[j] - o[s]) * sd >= 2 * atr[j] and np.mean(np.diff(c[s:j + 1]) * sd > 0) >= .7:
                out.append(dict(s=s, e=j, side=sd))
            i = j + 1
    return out

def flat_ranges(o, h, l, c):
    out = []
    for r in ranges(o, h, l, c):
        a, b, _ = fit(c, r["s"], r["e"])
        r["move"] = abs(b) * (r["e"] - r["s"]); r["ok"] = r["move"] <= .35 * (r["top"] - r["bot"])
        out.append(r)
    return out

def channels(h, l, c, atr, free, minlen=15, maxlen=150, nostart=None):
    """کانال: بزرگ‌ترین پنجره (≥ ۱۵ کندل) روی کندل‌های غیر رنج که خط رگرسیون کلوزها ≥ 2 ATR حرکت کند،
    حرکت ≥ پهنای کانال (فاصله‌ی دورترین سقف و کف از خط) و R² ≥ 0.6."""
    out, n, s = [], len(c), 0
    while s < n - minlen:
        if not free[s] or not np.isfinite(atr[s]) or (nostart is not None and nostart[s]): s += 1; continue
        best = None
        e = s
        while e + 1 < n and free[e + 1] and e + 1 - s < maxlen: e += 1
        for ee in range(e, s + minlen - 1, -1):
            a, b, r2 = fit(c, s, ee); L = ee - s; x = np.arange(L + 1); f = a + b * x
            up, dn = (h[s:ee + 1] - f).max(), (l[s:ee + 1] - f).min(); w = up - dn; mv = abs(b) * L
            cc = c[s:ee + 1] * np.sign(b); dd = (np.maximum.accumulate(cc) - cc).max()
            m5 = ((c[s + 5:ee + 1] - c[s:ee - 4]) * np.sign(b)).max() if ee - s > 5 else mv
            if r2 >= .75 and mv >= 2 * atr[ee] and mv >= 1.3 * w and dd <= .4 * mv and m5 <= .5 * mv and w <= 5 * atr[ee]:
                best = dict(s=s, e=ee, a=a, b=b, up=up, dn=dn, side=int(np.sign(b))); break
        if best: out.append(best); s = best["e"] + 1
        else: s += 1
    return out

def classify(seg):
    o, h, l, c = (seg[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
    atr = _atr(h, l, c); n = len(c)
    S = spikes(o, h, l, c); sp = np.zeros(n, bool)
    for z in S: sp[z["s"]:z["e"] + 1] = True
    C = channels(h, l, c, atr, np.ones(n, bool), nostart=sp)
    inch = np.zeros(n, bool)
    for z in C: inch[z["s"]:z["e"] + 1] = True
    rs = flat_ranges(o, h, l, c)
    good = [r for r in rs if r["ok"] and inch[r["s"]:r["e"] + 1].mean() < .5]
    mc = [m for m in micro(o, h, l, c, atr, None)]
    # رنج تا شکست واقعی ادامه دارد: بیرون زدن + برگشت داخل ظرف ۱۰ کندل = هنوز رنج
    good.sort(key=lambda r: r["s"])
    for r in good:
        h0 = r["top"] - r["bot"]; j = r["e"] + 1
        while j < n:
            a_ = atr[j]
            if r["bot"] - .3 * a_ <= c[j] <= r["top"] + .3 * a_:
                if h[j] <= r["bot"] + 2 * h0 and l[j] >= r["top"] - 2 * h0:
                    r["top"] = max(r["top"], h[j]); r["bot"] = min(r["bot"], l[j])
                r["e"] = j; j += 1; continue
            back = next((k for k in range(j + 1, min(j + 11, n)) if r["bot"] <= c[k] <= r["top"]), None)
            if back is None: break
            ex_hi, ex_lo = max(r["top"], h[j:back + 1].max()), min(r["bot"], l[j:back + 1].min())
            cx = max(c[j:back + 1].max() - r["top"], r["bot"] - c[j:back + 1].min())
            if ex_hi - ex_lo > 2 * h0 or cx > .5 * h0: break   # شکست بزرگ (مثل اسپایک) = پایان رنج
            r["top"], r["bot"], r["e"] = ex_hi, ex_lo, back; j = back + 1
    g2 = []
    for r in good:
        if g2 and r["s"] <= g2[-1]["e"] + 1:
            p = g2[-1]; p.update(e=max(p["e"], r["e"]), top=max(p["top"], r["top"]), bot=min(p["bot"], r["bot"])); continue
        g2.append(r)
    good = g2
    def refit(s0, e0, sd):
        cc = c[s0:e0 + 1] * sd
        s1 = s0 + int(np.argmin(cc)); e1 = s0 + int(np.argmax(cc))   # از بیشترین عقب‌گرد تا انتهای حرکت
        if e1 - s1 < 10: return None
        a_, b_, r2 = fit(c, s1, e1); x = np.arange(e1 - s1 + 1); f = a_ + b_ * x
        if np.sign(b_) != sd or abs(b_) * (e1 - s1) < 2 * atr[e1]: return None
        return dict(s=s1, e=e1, a=a_, b=b_, up=(h[s1:e1 + 1] - f).max(), dn=(l[s1:e1 + 1] - f).min(), side=sd)
    C2 = []
    taken = np.zeros(n, bool)
    for r in good: taken[r["s"]:r["e"] + 1] = True
    for z in C:
        # بزرگ‌ترین تکه‌ی کانال که روی رنج نیست
        m = ~taken[z["s"]:z["e"] + 1]; best = (0, None); k0 = None
        for k, v in enumerate(np.r_[m, False]):
            if v and k0 is None: k0 = k
            if not v and k0 is not None:
                if k - k0 > best[0]: best = (k - k0, (z["s"] + k0, z["s"] + k - 1))
                k0 = None
        if best[1]:
            q = refit(best[1][0], best[1][1], z["side"])
            if q: C2.append(q)
    C = C2
    return dict(R=good, Rx=[r for r in rs if r not in good], C=C, MC=mc,
                S=S)

def draw2(d, k, a, b, title, path):
    o, h, l, c = (d[x].values for x in ("Open", "High", "Low", "Close"))
    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=100); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    for x in range(a, b):
        ax.vlines(x - a, l[x], h[x], color="black", lw=.9, zorder=4)
        ax.add_patch(P.Rectangle((x - a - .32, min(o[x], c[x])), .64, max(abs(c[x] - o[x]), 1e-3),
                     facecolor="white" if c[x] >= o[x] else "black", edgecolor="black", lw=.7, zorder=4))
    vis = lambda z: z["e"] >= a and z["s"] < b
    clip = lambda z: (max(z["s"], a) - a - .5, min(z["e"], b - 1) - a + .5)
    for z in filter(vis, k["C"]):
        col = "#0D9488" if z["side"] > 0 else "#EA580C"; x0, x1 = clip(z)
        f = lambda X: z["a"] + z["b"] * (X + a - z["s"])
        ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]), (x0, f(x0) + z["up"])],
                     facecolor=col, alpha=.15, edgecolor=col, lw=2, zorder=1))
        ax.text(x0, f(x0) + z["up"], " C↑" if z["side"] > 0 else " C↓", color=col, fontweight="bold", va="bottom", fontsize=11)
    for z in filter(vis, k["R"]):
        x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#93C5FD", alpha=.35, edgecolor="#1D4ED8", lw=2, zorder=2))
        ax.text(x0, z["top"], " R", color="#1D4ED8", fontweight="bold", va="bottom", fontsize=11)
    for z in filter(vis, k["MC"]):
        x0, x1 = clip(z); lo, hi = l[max(z["s"], a):min(z["e"], b - 1) + 1].min(), h[max(z["s"], a):min(z["e"], b - 1) + 1].max()
        ax.add_patch(P.Rectangle((x0, lo), x1 - x0, hi - lo, fill=False, edgecolor="#7C3AED", lw=2, zorder=3))
        ax.text((x0 + x1) / 2, hi if z["side"] > 0 else lo, "MC↑" if z["side"] > 0 else "MC↓", color="#7C3AED", fontweight="bold",
                ha="center", va="bottom" if z["side"] > 0 else "top", fontsize=10)
    for z in filter(vis, k["S"]):
        col = "#16A34A" if z["side"] > 0 else "#DC2626"; x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor=col, alpha=.25, edgecolor=col, lw=2, zorder=3))
        ax.text((x0 + x1) / 2, z["hi"] if z["side"] > 0 else z["lo"], "S", color=col, fontweight="bold", ha="center",
                va="bottom" if z["side"] > 0 else "top", fontsize=10)
    tt = d.index[a:b].tz_convert("Asia/Tehran"); st = 12
    ax.set_xticks(range(0, b - a, st)); ax.set_xticklabels([x.strftime("%H:%M") for x in tt[::st]], fontsize=9)
    ax.set_xlim(-1, b - a); ax.grid(color="#ECE6D8")
    ax.set_title(title + "   R range · C channel · MC micro channel · S spike", loc="left", fontsize=11, fontweight="bold")
    plt.tight_layout(); plt.savefig(path, facecolor=BG); plt.close(fig)

if __name__ == "__main__":
    for it in json.load(open("lab/items.json")):
        if it["unit"] != "M1": continue
        st0 = df.index.get_loc(pd.Timestamp(it["start"]))
        seg = df.iloc[st0 - 300: st0 + 120]; k = classify(seg)
        title = f"#{it['num']} · XAUUSD M1 · {seg.index[300].tz_convert('Asia/Tehran'):%a %d %b %H:%M} Tehran"
        draw2(seg, k, 300, 420, title, f"lab2/{it['num']:02d}.png")
        print(it["num"], {x: sum(1 for z in k[x] if z["e"] >= 300) for x in k})
