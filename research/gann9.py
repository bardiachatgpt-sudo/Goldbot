"""کاربر ۶ دسامبر: «مربع ۹ گن را تست کن». طلا M5 (از M1 بروکر)، ۱۱ ماه.
سؤال: آیا قیمت روی سطح‌های مربع ۹ بیشتر از سطح‌های «جابه‌جا شده» (همان فاصله، فاز دیگر) برمی‌گردد؟
برگشت (reject) = بعد از اولین لمس سطح، قیمت D دلار برگردد قبل از اینکه D دلار از سطح رد شود (کندل دوطرفه حذف).
A) سطح ثابت: (k × step)^2 با step = 0.25 (۴۵°) و 0.5 (۹۰°) در فضای جذر؛ مقایسه با ۲۰ فاز جابه‌جا.
B) سطح پویا از سوینگ (فراکتال ±48 کندل M5): (√P0 ± a/180)^2 برای زاویه‌های a = 15..720؛ مضرب‌های ۴۵° در برابر بقیه."""
import numpy as np, pandas as pd
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
df.index = pd.to_datetime(df.DATE + " " + df.TIME); df = df[~df.index.duplicated()]
x = df.resample("5min").agg({"HIGH": "max", "LOW": "min", "CLOSE": "last"}).dropna()
h, l, c = x.HIGH.values, x.LOW.values, x.CLOSE.values; n = len(c)

def outcome(i, L, up, D):
    """up=True: لمس از پایین → برگشت = پایین رفتن به L-D قبل از L+D."""
    for j in range(i, min(n, i + 2000)):
        a, b = h[j] >= L + D, l[j] <= L - D
        if a and b: return None
        if up and b or (not up and a): return 1
        if up and a or (not up and b): return 0
    return None

def static(levels, D):
    res = []
    for L in levels:
        armed_up = armed_dn = True
        idx = np.where((h >= L - D) & (l <= L + D))[0]      # فقط کندل‌های نزدیک سطح
        if not len(idx): continue
        lo, hi = max(1, idx[0] - 1), min(n, idx[-1] + 2)
        for i in range(lo, hi):
            if c[i - 1] < L - .0 and h[i] >= L and armed_up:
                r = outcome(i if h[i] < L + D else i, L, True, D)
                if r is not None: res.append(r)
                armed_up = False
            if c[i - 1] > L and l[i] <= L and armed_dn:
                r = outcome(i, L, False, D)
                if r is not None: res.append(r)
                armed_dn = False
            if l[i] <= L - D: armed_up = True
            if h[i] >= L + D: armed_dn = True
    return np.array(res)

lo_s, hi_s = np.sqrt(l.min()), np.sqrt(h.max())
print(f"price {l.min():.0f}–{h.max():.0f}")
for step, nm in ((0.25, "45°"), (0.5, "90° cardinal")):
    for D in (5, 10):
        rates = []
        for ph in np.linspace(0, step, 20, endpoint=False):
            ks = np.arange(np.floor(lo_s / step) - 1, np.ceil(hi_s / step) + 1)
            r = static((ks * step + ph) ** 2, D); rates.append((ph, r.mean(), len(r)))
        g = rates[0]; others = np.array([z[1] for z in rates[1:]])
        rank = int((others >= g[1]).sum()) + 1
        print(f"A {nm:13s} D=${D:2d}: GANN reject {g[1]*100:5.1f}% (n={g[2]})  shifted grids {others.mean()*100:5.1f}% "
              f"[{others.min()*100:.1f}–{others.max()*100:.1f}]  Gann rank {rank}/20")

# B: سطح‌های پویا از سوینگ
K = 48; sw = []
for i in range(K, n - K):
    if l[i] == l[i - K:i + K + 1].min(): sw.append((i, l[i], 1))
    if h[i] == h[i - K:i + K + 1].max(): sw.append((i, h[i], -1))
angles = np.arange(15, 721, 15)
for D in (5, 10):
    tab = {}
    for a in angles:
        rr = []
        for i0, P0, s in sw:
            L = (np.sqrt(P0) + s * a / 180) ** 2; st = i0 + K           # از لحظه‌ی تأیید سوینگ
            if st >= n: continue
            seg_h, seg_l = h[st:st + 288 * 5], l[st:st + 288 * 5]
            if s == 1:
                if h[i0:st + 1].max() >= L: continue
                hit = np.argmax(seg_h >= L)
                if seg_h[hit] < L: continue
            else:
                if l[i0:st + 1].min() <= L: continue
                hit = np.argmax(seg_l <= L)
                if seg_l[hit] > L: continue
            r = outcome(st + hit, L, s == 1, D)
            if r is not None: rr.append(r)
        tab[a] = (np.mean(rr), len(rr))
    g45 = [tab[a] for a in angles if a % 45 == 0]; oth = [tab[a] for a in angles if a % 45]
    w = lambda z: sum(p * k for p, k in z) / sum(k for _, k in z)
    print(f"\nB swings={len(sw)} D=${D}: 45°-multiples reject {w(g45)*100:.1f}% (n={sum(k for _,k in g45)})  other angles {w(oth)*100:.1f}% (n={sum(k for _,k in oth)})")
    print("   by angle:", {a: f"{tab[a][0]*100:.0f}" for a in angles if a <= 360})
