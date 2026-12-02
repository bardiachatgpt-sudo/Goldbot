"""عکس «ساختار ۵ دقیقه + اتفاقات ۱ دقیقه داخل آن» (کاربر، ۲ دسامبر: «این ساختار فوق‌العاده است»؛ research/combo.py).

کندل‌های ۱ دقیقه‌ی چند ساعت اخیر؛ پشت آن‌ها مرحله‌های ۵ دقیقه خاکستری (رنج با قیمت و ارتفاع دلاری، کانال مورب، اسپایک)؛
روی آن‌ها تشخیص‌های ۱ دقیقه رنگی: R رنج (آبی)، C کانال (سبزآبی / نارنجی)، MC میکروکانال (قاب بنفش)، S اسپایک (سبز / قرمز).
فقط کندل‌های بسته‌شده (بدون آینده).
"""
import io

import numpy as np
import pandas as pd

from .config import TEHRAN

BG = "#FBF8F1"
WINDOW = 240                    # کندل‌های ۱ دقیقه‌ی داخل عکس (۴ ساعت)
M1 = pd.Timedelta(minutes=1)
F5 = pd.Timedelta(minutes=5)


def _m1_now(k1, n):
    """برچسب کوتاه مرحله‌ی ۱ دقیقه در آخرین کندل (برای متن)."""
    for kind, name in (("S", "spike"), ("MC", "micro channel"), ("C", "channel"), ("R", "range")):
        for z in reversed(k1.get(kind, [])):
            if z["e"] >= n - 2:
                if kind == "R":
                    return f"M1 {name} {z['bot']:.2f}–{z['top']:.2f}"
                return f"M1 {name} {'UP' if z['side'] > 0 else 'DOWN'}"
    return "M1: nothing clear"


def draw(m1, m5, title, zone=None, k5=None):
    """m1, m5: کندل‌های بسته‌شده (Open/High/Low/Close، زمان = شروع کندل، UTC). zone=(lo, hi, side) ناحیه‌ی لبه (اختیاری).
    خروجی: (png bytes, متن کوتاه وضع ۱ دقیقه)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as P
    import matplotlib.pyplot as plt

    from .phases import classify
    k1 = classify(m1, with_micro=True)
    n1 = len(m1)
    A = max(0, n1 - WINDOW)
    w = m1.iloc[A:]
    W = len(w)
    t0, t1 = w.index[0], w.index[-1]
    X = lambda t: (t - t0) / M1
    o, h, l, c = (w[x].values.astype(float) for x in ("Open", "High", "Low", "Close"))
    fig, ax = plt.subplots(figsize=(15, 7.5), dpi=100)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    for x in range(W):
        ax.vlines(x, l[x], h[x], color="black", lw=.7, zorder=5)
        ax.add_patch(P.Rectangle((x - .32, min(o[x], c[x])), .64, max(abs(c[x] - o[x]), 1e-3),
                                 facecolor="white" if c[x] >= o[x] else "black", edgecolor="black", lw=.5, zorder=5))
    lo_, hi_ = l.min(), h.max()
    # ---- ۵ دقیقه، خاکستری در پس‌زمینه
    if m5 is not None and len(m5) >= 60:
        seg = m5.tail(250)
        k5 = k5 or classify(seg)
        idx = seg.index
        vis5 = lambda z: idx[z["e"]] + F5 > t0 and idx[z["s"]] <= t1
        span5 = lambda z: (max(X(idx[z["s"]]) - .5, -1), min(X(idx[z["e"]] + F5) - .5, W))
        for z in filter(vis5, k5["R"]):
            x0, x1 = span5(z)
            ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#9CA3AF", alpha=.13,
                                     edgecolor="#6B7280", lw=3, zorder=0))
            ax.text(x0 + 1, z["top"], f"M5 RANGE {z['bot']:.2f}–{z['top']:.2f} (${z['top'] - z['bot']:.1f})",
                    color="#4B5563", fontweight="bold", va="bottom", fontsize=12)
            lo_, hi_ = min(lo_, z["bot"]), max(hi_, z["top"])
        for z in filter(vis5, k5["C"]):
            x0, x1 = span5(z)
            f = lambda xx, z=z: z["a"] + z["b"] * ((xx + .5) - X(idx[z["s"]])) / 5
            ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]),
                                    (x0, f(x0) + z["up"])], facecolor="#9CA3AF", alpha=.13, edgecolor="#6B7280",
                                   lw=3, zorder=0))
            ax.text(x0 + 1, f(x0 + 1) + z["up"], "M5 CHANNEL " + ("↑" if z["side"] > 0 else "↓"), color="#4B5563",
                    fontweight="bold", va="bottom", fontsize=12)
        for z in filter(vis5, k5["S"]):
            x0, x1 = span5(z)
            ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor="#9CA3AF", alpha=.18,
                                     edgecolor="#6B7280", lw=3, zorder=0))
            ax.text((x0 + x1) / 2, z["hi"] if z["side"] > 0 else z["lo"], "M5 SPIKE " + ("↑" if z["side"] > 0 else "↓"),
                    color="#4B5563", fontweight="bold", ha="center", va="bottom" if z["side"] > 0 else "top", fontsize=11)
    # ---- ۱ دقیقه، رنگی روی آن
    l1, h1 = m1.Low.values.astype(float), m1.High.values.astype(float)
    vis = lambda z: z["e"] >= A
    clip = lambda z: (max(z["s"], A) - A - .5, z["e"] - A + .5)
    for z in filter(vis, k1["C"]):
        col = "#0D9488" if z["side"] > 0 else "#EA580C"
        x0, x1 = clip(z)
        f = lambda X_, z=z: z["a"] + z["b"] * (X_ + A - z["s"])
        ax.add_patch(P.Polygon([(x0, f(x0) + z["dn"]), (x1, f(x1) + z["dn"]), (x1, f(x1) + z["up"]),
                                (x0, f(x0) + z["up"])], facecolor=col, alpha=.18, edgecolor=col, lw=1.8, zorder=2))
        ax.text(x0, f(x0) + z["up"], " C↑" if z["side"] > 0 else " C↓", color=col, fontweight="bold", va="bottom",
                fontsize=10)
    for z in filter(vis, k1["R"]):
        x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["bot"]), x1 - x0, z["top"] - z["bot"], facecolor="#93C5FD", alpha=.35,
                                 edgecolor="#1D4ED8", lw=1.8, zorder=2))
        ax.text(x0, z["top"], " R", color="#1D4ED8", fontweight="bold", va="bottom", fontsize=10)
    for z in filter(vis, k1["MC"]):
        x0, x1 = clip(z)
        lo, hi = l1[max(z["s"], A):z["e"] + 1].min(), h1[max(z["s"], A):z["e"] + 1].max()
        ax.add_patch(P.Rectangle((x0, lo), x1 - x0, hi - lo, fill=False, edgecolor="#7C3AED", lw=1.8, zorder=3))
        ax.text((x0 + x1) / 2, hi if z["side"] > 0 else lo, "MC", color="#7C3AED", fontweight="bold", ha="center",
                va="bottom" if z["side"] > 0 else "top", fontsize=9)
    for z in filter(vis, k1["S"]):
        col = "#16A34A" if z["side"] > 0 else "#DC2626"
        x0, x1 = clip(z)
        ax.add_patch(P.Rectangle((x0, z["lo"]), x1 - x0, z["hi"] - z["lo"], facecolor=col, alpha=.3, edgecolor=col,
                                 lw=1.8, zorder=3))
        ax.text((x0 + x1) / 2, z["hi"] if z["side"] > 0 else z["lo"], "S", color=col, fontweight="bold", ha="center",
                va="bottom" if z["side"] > 0 else "top", fontsize=10)
    if zone is not None:                                   # ناحیه‌ی لبه‌ی رنج ۵ دقیقه
        zlo, zhi, side = zone
        zc = "#DC2626" if side > 0 else "#16A34A"
        ax.axhspan(zlo, zhi, color=zc, alpha=.15, zorder=1)
        ax.text(W + .5, (zlo + zhi) / 2, f"{'top' if side > 0 else 'bottom'} zone\n{zlo:.2f}–{zhi:.2f}", color=zc,
                fontsize=10, fontweight="bold", ha="left", va="center")
        lo_, hi_ = min(lo_, zlo), max(hi_, zhi)
    pad = (hi_ - lo_) * .08 or 1.0
    ax.set_xlim(-1, W + (9 if zone is not None else 1))
    ax.set_ylim(lo_ - pad, hi_ + pad * 1.5)
    tt = w.index.tz_convert(TEHRAN)
    step = 20
    ax.set_xticks(range(0, W, step))
    ax.set_xticklabels([x.strftime("%H:%M") for x in tt[::step]], fontsize=9)
    ax.grid(color="#ECE6D8")
    ax.set_title(title + "   ·   grey = M5 · colour = M1 (R range, C channel, MC micro ch, S spike)", loc="left",
                 fontsize=11, fontweight="bold")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG)
    plt.close(fig)
    return buf.getvalue(), _m1_now(k1, n1)
