"""msnest2: بعد از کف/سقف معتبر، ساختار مخالف به‌صورت چرخه‌های پشت سر هم (main → valid → correction → main …)؛
فقط کارکشن‌های همین ساختار کم‌رنگ (کاربر ۳ دسامبر: «کارکشن این‌قدر طولانی نیست، لگ مین جدید را جزو کارکشن حساب می‌کنی»).
ساختار در دل ساختار (کاربر ۳ دسامبر): همان msfull_c + داخل کارکشن ساختار آینه (خط‌چین و نارنجی روی سقف‌ها، کف معتبر داخلی).
شکل کاربر روی طلا ۱۵ دقیقه (لاین‌چارت): سقف قبلی (سبز) → کف مارکت استراکچر (سبز) → BOS (شکستن سقف قبلی) →
پایان پولبک‌ها در فاز اصلی (نارنجی) → سقف مارکت استراکچر (سبز) → شکستن آخرین نارنجی (خط کوتاه) = روند اصلاحی (خط‌چین)
→ کف روند اصلاحی (سبز) و خط BOS از سقف مارکت استراکچر به راست. نزولی آینه."""
import sys, numpy as np, pandas as pd
exec(open("label_pics.py").read().split("def ranges")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d = df.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
H_, L_, C_ = d.High.values, d.Low.values, d.Close.values
def main_phase(h, l, s0):
    oranges, cmp_i, phase, ext_i, last = [], s0, "main", None, None
    global VIOLS; VIOLS = []
    for i in range(s0 + 1, len(h)):
        c = cmp_i
        if last is not None and l[i] < l[last]: return oranges, i
        if h[i] <= h[c] and l[i] >= l[c]: cmp_i = i; continue   # اینساید بار: کاری نمی‌کند ولی کندل بعدی با خودش مقایسه می‌شود (کاربر: کندل مادر نه)
        if phase == "main":
            if l[i] < l[c]: phase, ext_i = "pb", i; VIOLS.append((c, i))
        else:
            if l[i] < l[ext_i]: ext_i = i
            elif l[i] > l[c]: oranges.append(ext_i); last = ext_i; phase = "main"
        cmp_i = i
    return oranges, None
def cycles(H, L, C, a, e):
    """روند صعودی (در مختصات H/L/C) از کف a تا e: لیست چرخه‌ها {viols, oranges, valid, corr=(vh, brk), cend}."""
    out, pos = [], a
    while pos < e - 2:
        vi, orn, c, ph, ext, last, b = [], [], pos, "main", None, None, None
        for i in range(pos + 1, e):
            if last is not None and L[i] < L[last]: b = i; break
            if H[i] <= H[c] and L[i] >= L[c]: c = i; continue
            if ph == "main":
                if L[i] < L[c]: ph, ext = "pb", i; vi.append((c, i))
            else:
                if L[i] < L[ext]: ext = i
                elif L[i] > L[c]: orn.append(ext); last = ext; ph = "main"
            c = i
        if b is None: out.append(dict(viols=vi, oranges=orn, valid=None, corr=None, start=pos)); break
        vh = pos + int(np.argmax(H[pos:b + 1])); v0 = vh; lev = H[vh]; brk = None
        for k in range(b, e):
            if C[k] < L[a]: break                                   # زیر شروع → روند برگشت
            if C[k] > lev: brk = k; break
            if H[k] > lev: lev, vh = H[k], k                         # شدو → سطح جابه‌جا
        ce = v0 + int(np.argmin(L[v0:(brk if brk is not None else e)]))
        # کارکشن = از سقف معتبر تا انتهای کارکشن (کاربر: لگ مین جدید از انتهای کارکشن شروع می‌شود)
        out.append(dict(viols=vi, oranges=orn, valid=v0, corr=(v0, ce + 1 if brk is not None else e), brk=brk, cend=ce, start=pos, b=b))
        if brk is None: break
        pos = ce
    return out
def leg_pb(h, l, a, e):
    """پولبک‌های یک لگ (بدون توقف) از a تا e: (VIOLS, oranges)."""
    vi, orn, c, ph, ext = [], [], a, "main", None
    for i in range(a + 1, e + 1):
        if h[i] <= h[c] and l[i] >= l[c]: c = i; continue
        if ph == "main":
            if l[i] < l[c]: ph, ext = "pb", i; vi.append((c, i))
        else:
            if l[i] < l[ext]: ext = i
            elif l[i] > l[c]: orn.append(ext); ph = "main"
        c = i
    return vi, orn
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 21)
W, made = 120, 0
for _ in range(20000):
    if made >= 3: break
    st = int(rng.integers(300, len(d) - W)); side = int(rng.choice([1, -1]))
    if (d.index[st + W - 1] - d.index[st]) > pd.Timedelta(minutes=15 * (W + 4)): continue
    h, l = (H_[st:st + W], L_[st:st + W]) if side > 0 else (-L_[st:st + W], -H_[st:st + W])
    p = int(np.argmax(h[:35]))                                         # سقف قبلی
    br = next((k for k in range(p + 1, W) if h[k] > h[p]), None)       # BOS
    if br is None or br - p < 4: continue
    s0 = p + int(np.argmin(l[p:br + 1]))                                   # کف مارکت استراکچر
    if (h[p] - l[s0]) < 3 * np.mean(h[p:br] - l[p:br]): continue      # حرکت واضح
    oranges, b = main_phase(h, l, s0); OV = list(VIOLS)
    if b is None or len(oranges) < 2 or b > W - 20 or br > b: continue   # BOS باید قبل از پایان فاز اصلی باشد
    mh = s0 + int(np.argmax(h[s0:b]))                                  # سقف مارکت استراکچر
    br2 = next((k for k in range(b, W) if h[k] > h[mh]), None)
    end = br2 if br2 is not None else W
    cl = b + int(np.argmin(l[b:end]))
    if end - mh < 20: made -= 0; continue
    io, ib = main_phase(-l, -h, mh)                                    # ساختار نزولی داخل کارکشن
    iv = [v for v in VIOLS if v[1] < end]; io = [i for i in io if i < end]
    if ib is not None and ib >= end: ib = None
    if len(io) < 2: continue                                  # کف روند اصلاحی
    made += 1
    pv, po = leg_pb(-l, -h, p, s0)                                     # لگ قبلی (سقف/کف قبلی → شروع مارکت استراکچر)، جهت مخالف
    seg = d.iloc[st:st + W]; c = seg.Close.values; hi, lo = seg.High.values, seg.Low.values
    LOW = (lambda i: lo[i]) if side > 0 else (lambda i: hi[i]); HIGH = (lambda i: hi[i]) if side > 0 else (lambda i: lo[i])
    fig, ax = plt.subplots(figsize=(14, 7), dpi=100); BGc = "#D9DCE3"; fig.patch.set_facecolor(BGc); ax.set_facecolor(BGc)
    import matplotlib.patches as P
    op = seg.Open.values
    ccx = c if side > 0 else -c
    flip = next((k for k in range(b, end) if ccx[k] < l[s0]), None)
    cyc = cycles(-l, -h, -ccx, mh, flip + 1 if flip is not None else end)
    pale = set()
    for z in cyc:
        if z["corr"]: pale |= set(range(z["corr"][0], z["corr"][1]))
    for x in range(W):
        up = c[x] >= op[x]; corr = x in pale
        col_b = ("#9FD3A2" if up else "#8A8F98") if corr else ("#4CAF50" if up else "#2B2F36")   # روند اصلاحی کم‌رنگ‌تر
        ax.vlines(x, lo[x], hi[x], color=col_b, lw=1, zorder=3)
        ax.add_patch(P.Rectangle((x - .32, min(op[x], c[x])), .64, max(abs(c[x] - op[x]), 1e-3), facecolor=col_b, edgecolor="none", zorder=3))
    for (rc, vi) in OV:
        if vi < b:
            ax.plot([rc, vi], [LOW(rc)] * 2, ls=(0, (3, 3)), color="#374151", lw=1.2, zorder=4)
    for (rc, vi) in pv: ax.plot([rc, vi], [HIGH(rc)] * 2, ls=(0, (3, 3)), color="#374151", lw=1.2, zorder=4)
    for i in po: ax.plot(i, HIGH(i), "o", color="#F5B04A", ms=11, zorder=5)
    for z in cyc:
        for (rc, vi) in z["viols"]: ax.plot([rc, vi], [HIGH(rc)] * 2, ls=(0, (3, 3)), color="#374151", lw=1.2, zorder=4)
        for i in z["oranges"]: ax.plot(i, HIGH(i), "o", color="#F5B04A", ms=11, zorder=5)
        if z["valid"] is not None:
            v = z["valid"]; a0, a1 = z["corr"]
            ax.text(v, LOW(v), "valid", color="#1D4ED8", fontsize=10, fontweight="bold", ha="center", va="top" if side > 0 else "bottom")
            ax.plot([z["oranges"][-1], z["b"]], [HIGH(z["oranges"][-1])] * 2, color="#111827", lw=1.1, zorder=4)
            ax.plot([v, z["brk"] if z["brk"] is not None else W - 1], [LOW(v)] * 2, color="#1D4ED8", lw=1, zorder=4)
        ax.text(z["start"] + .6, HIGH(z["start"]) + (1 if side < 0 else -1) * 0.0, " main", color="#15803D", fontsize=10, fontweight="bold", va="top" if side < 0 else "bottom")
    if flip is not None:
        ax.plot([s0, flip], [LOW(s0)] * 2, color="#B91C1C", lw=1.3, zorder=4)
        ax.text(flip, LOW(s0), " trend reversed", color="#B91C1C", fontsize=10, fontweight="bold", va="bottom" if side < 0 else "top")
    G, O_ = "#86C98A", "#F5B04A"
    for i in (p, mh): ax.plot(i, HIGH(i), "o", color=G, ms=13, zorder=5)
    for i in (s0, cl): ax.plot(i, LOW(i), "o", color=G, ms=13, zorder=5)
    for i in oranges: ax.plot(i, LOW(i), "o", color=O_, ms=11, zorder=5)
    ax.plot([p, br], [HIGH(p)] * 2, color="#111827", lw=1.1, zorder=4); ax.text((p + br) / 2, HIGH(p), "BOS", ha="center", va="bottom" if side > 0 else "top", fontsize=9)
    ax.plot([mh, (br2 if br2 is not None else W - 1)], [HIGH(mh)] * 2, color="#111827", lw=1.1, zorder=4)
    ax.text((mh + (br2 if br2 is not None else W - 1)) / 2, HIGH(mh), "BOS", ha="center", va="bottom" if side > 0 else "top", fontsize=9)
    last = oranges[-1]; ax.plot([last, b], [LOW(last)] * 2, color="#111827", lw=1.1, zorder=4)
    tt = seg.index.tz_convert("Asia/Tehran")
    ax.set_xticks(range(0, W, 10)); ax.set_xticklabels([x.strftime("%a %H:%M") for x in tt[::10]], fontsize=8)
    ax.set_xlim(-1, W + 1); ax.grid(color="#C9CDD6")
    ax.set_title(f"XAUUSD M15 candles · {tt[0]:%d %b %Y} Tehran · {'uptrend' if side > 0 else 'downtrend'} · "
                 "pale = correction only", loc="left", fontsize=10.5, fontweight="bold")
    plt.tight_layout(); plt.savefig(f"pb/nest2_{made}.png", facecolor=BGc); plt.close(fig)
print("made", made)
