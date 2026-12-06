"""کاربر ۶ دسامبر: «با استراکچر ۱۵ دقیقه می‌فهمم باید به بای فکر کنم یا سل؛ توی ۱ دقیقه هر گپی در آن راستا دیدم می‌زنم.»
وضعیت M15 (قوانین کاربر، past-only، معلوم در بسته شدن کندل): جهت روند + فاز (اصلی / اصلاح). هر گپ M1 (قانون ربات:
ورود ۱ پیپت فراتر از کندل قبلی ظرف ۳۰ کندل، استاپ سوینگ M1، 1R/2R، بعد از اسپرد، بدون Off) بر اساس وضعیت M15 دسته‌بندی."""
exec(open("struct_mtf.py").read().split("# ---------------- HTF: پنجره‌های اصلاح")[0])
from bot.gap import find_gap
X = bars(HTF); XT = X.index; n = len(X)
ev = []                                   # (اندیس کندل M15 که در بسته شدنش معلوم شد، جهت، فاز)
side, pos = 1, int(np.argmin(X.l.values[:20])); guard = 0
while pos < n - 5:
    o, h, l, c = co(X, side)
    last, cmp, ph, ext, b, flip = None, pos, "main", None, None, None
    for i in range(pos + 1, n):
        if i > guard and last is None and c[i] < l[pos]: flip = i; break
        if i > guard and last is not None and l[i] < l[last]: b = i; break
        if h[i] <= h[cmp] and l[i] >= l[cmp]: cmp = i; continue
        if ph == "main":
            if l[i] < l[cmp]: ph, ext = "pb", i
        else:
            if l[i] < l[ext]: ext = i
            elif l[i] > l[cmp]: last = ext; ph = "main"
        cmp = i
    if flip is not None:
        top = pos + int(np.argmax(h[pos:flip + 1])); side = -side; pos = top; guard = flip; ev.append((flip, side, "main")); continue
    if b is None: break
    ev.append((b, side, "corr"))
    v0 = pos + int(np.argmax(h[pos:b + 1])); lev = h[v0]; brk = rev = None
    for k in range(b, n):
        if c[k] > lev: brk = k; break
        if c[k] < l[pos]: rev = k; break
        if h[k] > lev: lev = h[k]
    if brk is not None: ev.append((brk, side, "main")); pos = v0 + int(np.argmin(l[v0:brk + 1])); guard = brk; continue
    if rev is not None: side = -side; ev.append((rev, side, "main")); pos = v0; guard = rev; continue
    break
sd = np.zeros(n, int); phz = np.array([""] * n, dtype=object); cur = (0, "")
evd = {}
for k, s_, p_ in ev: evd[k] = (s_, p_)
for k in range(n):
    if k in evd: cur = evd[k]
    sd[k], phz[k] = cur
# وضعیتِ معلوم برای هر کندل M1 = وضعیت آخرین کندل M15 بسته‌شده
known_t = XT + pd.Timedelta(minutes=HTF)
idx = known_t.searchsorted(mi, side="right") - 1
m_side = np.where(idx >= 0, sd[np.clip(idx, 0, n - 1)], 0); m_ph = np.where(idx >= 0, phz[np.clip(idx, 0, n - 1)], "")

def gap_trade(d, i):
    o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
    for k in range(i + 1, min(NM, i + 31)):
        if l_[k] <= l_[k - 1] - PP:
            E = l_[k - 1] - PP
            jj = next((j for j in range(k - 2, max(2, k - 1000), -1) if l_[j] < l_[j - 1] and l_[j] < l_[j + 1] and l_[j] < E), None)
            if jj is None or offm[k]: return None
            return k, E, l_[jj] - PP
    return None
def run(k, d, E, S, tp):
    h_, l_ = (mh, ml) if d > 0 else (-ml, -mh)
    if l_[k] <= S: return -1.0
    for m in range(k + 1, min(NM, k + 1440)):
        if l_[m] <= S: return -1.0
        if h_[m] >= tp: return (tp - E) / (E - S)
    return None
rows = []
for d in (1, -1):
    o_, h_, l_, c_ = (mo, mh, ml, mc) if d > 0 else (-mo, -ml, -mh, -mc); prev = 0
    for i in range(3, NM - 2):
        s, _ = find_gap(o_, h_, l_, c_, i)
        if s != 1: prev = 0; continue
        if prev: continue
        prev = 1
        if m_side[i] == 0: continue
        cat = ("WITH M15 · main phase" if m_ph[i] == "main" else "WITH M15 · in correction") if m_side[i] == d else \
              ("AGAINST M15 · main phase" if m_ph[i] == "main" else "AGAINST M15 · in correction")
        tr = gap_trade(d, i)
        if tr is None: continue
        k, E, S = tr; risk = E - S
        if risk <= 0: continue
        for rr in (1, 2):
            r = run(k, d, E, S, E + rr * risk)
            if r is not None: rows.append(dict(cat=cat, rr=rr, R=r - msp[k] / risk, raw=r, mon=mi[k].month, risk=risk))
R = pd.DataFrame(rows)
R["with"] = R.cat.str.startswith("WITH")
for rr in (1, 2):
    print(f"\n== M1 gaps, {rr}R")
    q = R[R.rr == rr]
    for name, g in list(q.groupby("cat")) + [("ALL WITH M15", q[q["with"]]), ("ALL gaps", q)]:
        m = g.groupby("mon").R.sum(); s = g.R.std()
        print(f"  {name:28s} n={len(g):6d} ({len(g)/46:6.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+8.1f} "
              f"avg={g.R.mean():+.3f} months+={int((m>0).sum())}/{len(m)} stop$={g.risk.median():.1f}")
