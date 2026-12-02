"""لاین‌چارت طلا ۱۵ دقیقه: کف مارکت استراکچر (شروع روند صعودی)، خط‌چین نقض‌ها، نقطه‌های قرمز (پایان پولبک)، و جایی که
آخرین نقطه‌ی قرمز شکسته شد (روند اصلی تمام → روند اصلاحی). ساختار روی کندل‌ها (سقف/کف) حساب می‌شود، خط = کلوزها."""
import sys, numpy as np, pandas as pd
exec(open("label_pics.py").read().split("def ranges")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d = df.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
H_, L_, C_ = d.High.values, d.Low.values, d.Close.values
def run(h, l, s0):
    """از کف مارکت استراکچر s0: روند صعودی کندل‌به‌کندل تا شکستن آخرین نقطه‌ی قرمز."""
    ev, cmp_i, phase, ext_i, last_red = [], s0, "main", None, None
    for i in range(s0 + 1, len(h)):
        c = cmp_i
        if last_red is not None and l[i] < l[last_red]:
            return ev, ("break", i, last_red)
        if h[i] <= h[c] and l[i] >= l[c]: continue
        if phase == "main":
            if l[i] < l[c]: ev.append(("viol", c, i)); phase, ext_i = "pb", i
        else:
            if l[i] < l[ext_i]: ext_i = i
            elif l[i] > l[c]: ev.append(("red", ext_i)); last_red = ext_i; phase = "main"
        cmp_i = i
    return ev, None
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
W, made, tries = 110, 0, 0
while made < 3 and tries < 5000:
    tries += 1
    st = int(rng.integers(300, len(d) - W)); side = int(rng.choice([1, -1]))
    if (d.index[st + W - 1] - d.index[st]) > pd.Timedelta(minutes=15 * (W + 4)): continue   # بدون آخر هفته
    h, l = (H_[st:st + W], L_[st:st + W]) if side > 0 else (-L_[st:st + W], -H_[st:st + W])   # ساختار روی کندل‌ها
    s0 = int(np.argmin(l[:W // 2]))
    if not (h[s0:].max() > h[:s0 + 1].max() if s0 > 0 else True): continue   # سقف قبلی باید شکسته شود
    ev, brk = run(h, l, s0)
    reds = [e for e in ev if e[0] == "red"]
    if brk is None or len(reds) < 3 or brk[1] > W - 10: continue
    made += 1
    seg = d.iloc[st:st + W]; c = seg.Close.values; hi, lo = seg.High.values, seg.Low.values
    ext = (lambda i: lo[i]) if side > 0 else (lambda i: hi[i])    # نقطه‌ها روی کف/سقف واقعی کندل
    fig, ax = plt.subplots(figsize=(14, 7), dpi=100); BGc = "#ECEEF2"; fig.patch.set_facecolor(BGc); ax.set_facecolor(BGc)
    ax.plot(range(W), c, color="#1F2937", lw=1.6, zorder=3)
    span = hi.max() - lo.min(); off = 0
    for e in ev:
        if e[0] == "viol":
            y = ext(e[1]); ax.plot([e[1], e[2]], [y, y], ls=(0, (3, 3)), color="#6B7280", lw=1.2, zorder=4)
        else:
            ax.plot(e[1], ext(e[1]) + off, "o", color="#EF4444", ms=9, zorder=5)
    ax.plot(s0, ext(s0) + off, "D", color="#2563EB", ms=11, zorder=6)
    ax.text(s0, ext(s0) + (.03 * span if side < 0 else -.03 * span), "market structure " + ("low" if side > 0 else "high"),
            color="#2563EB", fontweight="bold", fontsize=10, ha="center", va="bottom" if side < 0 else "top")
    b, r = brk[1], brk[2]
    ax.plot(b, ext(b), "X", color="#7C3AED", ms=14, zorder=6)
    ax.text(b + 1, ext(b), " last red dot broken\n → correction starts", color="#7C3AED", fontweight="bold", fontsize=10, va="center")
    tt = seg.index.tz_convert("Asia/Tehran")
    ax.set_xticks(range(0, W, 8)); ax.set_xticklabels([x.strftime("%a %H:%M") for x in tt[::8]], fontsize=8)
    ax.set_xlim(-1, W + 1); ax.grid(color="#DADDE3")
    ax.set_title(f"XAUUSD M15 line chart · {tt[0]:%d %b %Y} Tehran · trend {'UP' if side > 0 else 'DOWN'} · dashed = violation · red = end of pullback",
                 loc="left", fontsize=11, fontweight="bold")
    plt.tight_layout(); plt.savefig(f"pb/ms4_{made}.png", facecolor=BGc); plt.close(fig)
print("made", made)
