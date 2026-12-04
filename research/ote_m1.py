"""بررسی دقیق OTE: سیگنال از M15 (مثل ictbook.py بخش C)، ولی پر شدن و خروج روی کندل‌های M1.
کندل M1 دوطرفه (استاپ و تارگت با هم) = ضرر (محافظه‌کارانه)."""
import sys, os
sys.path.insert(0, "/home/user/Goldbot")
exec(open("ictbook.py").read().split("# ---------------- A:")[0])
exec("\n".join(open("ictbook.py").read().split("# ---------------- ابزار شبیه‌سازی")[1].split("\n")[1:]).split("# ---------------- C:")[0])
# bias (B) دوباره لازم است
src = open("ictbook.py").read(); bsec = "\n".join(src.split("# ---------------- B:")[1].split("\n")[1:]).split("# ---------------- ابزار شبیه‌سازی")[0]
out = []
def P(*a): print(*a)
exec(bsec)
x = series(15); off = np.array([session_of(z) == "Off" for z in x.index.tz_convert("UTC")]); tdv = x.td.values
M = df; mi = M.index
sig = []
for d in (1, -1):
    o, h, l, c = co(x, d); n = len(c); fh = None; pend = None
    for k in range(2, n):
        if pend is not None:
            L0, H, k0 = pend; lvl = H - .705 * (H - L0)
            if l[k] < L0 or k - k0 > 48: pend = None
            elif l[k] <= lvl and not off[k]:
                sig.append((x.index[k], d, lvl, L0, H, dbias.get(pd.Timestamp(tdv[k]), 0) * d)); pend = None
            else: pend = (L0, max(H, h[k]), k0)
        j = k - 1
        if h[j] > h[j - 1] and h[j] > h[k]: fh = j
        if fh is not None and c[k] > h[fh] and pend is None:
            pend = (l[fh:k + 1].min(), h[k], k); fh = None
mo, mh, ml, mc, msp = (M[k].values for k in ("o", "h", "l", "c", "sp"))
rows = []
for t0, d, lvl, L0, H, b in sig:
    a = mi.searchsorted(t0); e = a + 15
    o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
    f = next((m for m in range(a, min(e, len(mc))) if l_[m] <= lvl), None)
    if f is None: continue
    E, S = lvl, L0 - PP; risk = E - S
    if risk <= 0: continue
    cost = msp[f] / risk
    for tn, tp in (("1R", E + risk), ("2R", E + 2 * risk), ("leg high", H)):
        r = None
        if l_[f] <= S: r = -1.0
        else:
            for m in range(f + 1, min(len(mc), f + 4 * 1440)):
                hs, ht = l_[m] <= S, h_[m] >= tp
                if hs: r = -1.0; break
                if ht: r = (tp - E) / risk; break
        if r is None: continue
        rows.append(dict(v=tn, b=b > 0, R=r - cost, raw=r, mon=t0.month, risk=risk, d=d))
R = pd.DataFrame(rows)
for (v, bb), g in R.groupby(["v", "b"]):
    m = g.groupby("mon").R.sum(); s = g.R.std()
    print(f"{v:9s} bias_with={bb!s:5s} n={len(g):4d} win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+7.1f} avg={g.R.mean():+.3f} "
          f"t={g.R.mean()/s*np.sqrt(len(g)):.1f} months+={int((m>0).sum())}/{len(m)} stop$ med={g.risk.median():.1f}")
g = R[R.v == "1R"]
print("1R all by month:", g.groupby("mon").R.sum().round(1).to_dict())
print("1R buys/sells:", g.groupby("d").R.sum().round(1).to_dict(), " H1 2026 / H2:", g[g.mon <= 6].R.sum().round(1), g[g.mon > 6].R.sum().round(1))
