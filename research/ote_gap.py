"""OTE ۱۵ دقیقه + گپ‌های ۱ دقیقه در همان جهت (کاربر ۴ دسامبر).
A: بعد از MSS روی M15، هر گپ M1 هم‌جهت که کندل ۳اش داخل ناحیه‌ی OTE (زیر ۶۲٪ لگ، بالای کف لگ) بسته شود.
B: بعد از پر شدن لیمیت OTE تا خروج همان معامله‌ی OTE (1R/استاپ)، هر گپ M1 هم‌جهت.
معامله‌ی گپ = قانون ربات: ورود ۱ پیپت فراتر از کندل قبلی ظرف ۳۰ کندل، استاپ سوینگ، تارگت 1R / 2R / تارگت OTE. بعد از اسپرد، بدون Off.
مقایسه: همه‌ی گپ‌های M1 بدون OTE."""
import sys
sys.path.insert(0, "/home/user/Goldbot")
exec(open("ote2.py").read().split("for tf in (5, 15, 60):")[0])
from bot.config import session_of
offm = np.array([session_of(z) == "Off" for z in mi])
x = df.resample("15min", label="left", closed="left").agg(agg).dropna(); X = x.index; off15 = np.array([session_of(z) == "Off" for z in X])
# ---- پنجره‌ها
zoneA = {1: [], -1: []}   # (t_start, t_end, L0, H, d)  ناحیه برای هر کندل M15
winB = []                 # (t_fill, t_exit, d, ote_tp_coord)
for d in (1, -1):
    o, h, l, c = (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)
    n = len(c); fh = None; pend = None
    for k in range(2, n):
        if pend is not None:
            L0, H, k0 = pend
            if l[k] < L0 or k - k0 > 48: pend = None
            else:
                zoneA[d].append((X[k], X[k] + pd.Timedelta(minutes=15), L0, H))
                lvl = H - .705 * (H - L0)
                if l[k] <= lvl and not off15[k]:
                    # شبیه‌سازی معامله‌ی OTE روی M1 برای پنجره‌ی B
                    a = mi.searchsorted(X[k]); o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
                    f = next((m for m in range(a, min(a + 15, NM)) if l_[m] <= lvl), None)
                    if f is not None:
                        S = L0 - PP; tp = lvl + (lvl - S); xe = None
                        for m in range(f + 1, min(NM, f + 4 * 1440)):
                            if l_[m] <= S or h_[m] >= tp: xe = m; break
                        if l_[f] <= S: xe = f
                        if xe is not None: winB.append((mi[f], mi[xe], d, tp))
                    pend = None
                else: pend = (L0, max(H, h[k]), k0)
        j = k - 1
        if h[j] > h[j - 1] and h[j] > h[k]: fh = j
        if fh is not None and c[k] > h[fh] and pend is None:
            pend = (l[fh:k + 1].min(), h[k], k); fh = None
for d in zoneA: zoneA[d] = pd.DataFrame(zoneA[d], columns=["s", "e", "L0", "H"]).set_index("s")
B = pd.DataFrame(winB, columns=["s", "e", "d", "tp"])

def gap_trade(d, i):
    """گپ M1 با کندل ۳ = i در جهت d (مختصات). خروجی برای 1R, 2R و ورود/استاپ."""
    o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
    for k in range(i + 1, min(NM, i + 31)):
        if l_[k] <= l_[k - 1] - PP:
            E = l_[k - 1] - PP
            jj = next((j for j in range(k - 2, max(2, k - 1000), -1) if l_[j] < l_[j - 1] and l_[j] < l_[j + 1] and l_[j] < E), None)
            if jj is None or offm[k]: return None
            return k, E, l_[jj] - PP
    return None
def run(k, d, E, S, tp):
    o_, h_, l_, c_ = (mo, mh, ml, mc) if d > 0 else (-mo, -ml, -mh, -mc)
    if l_[k] <= S: return -1.0
    for m in range(k + 1, min(NM, k + 1440)):
        if l_[m] <= S: return -1.0
        if h_[m] >= tp: return (tp - E) / (E - S)
    return None

rows = []
mid = {1: (mo, mh, ml, mc), -1: (-mo, -ml, -mh, -mc)}
bi = 0
for d in (1, -1):
    o_, h_, l_, c_ = mid[d]; Z = zoneA[d]; zs = Z.index.values; prev = 0
    Bd = B[B.d == d].sort_values("s")
    for i in range(3, NM - 2):
        s, rng = find_gap(o_, h_, l_, c_, i)
        if s != 1: prev = 0; continue
        if prev: continue
        prev = 1
        t3 = mi[i]
        # A: داخل ناحیه‌ی OTE؟
        p = np.searchsorted(zs, np.datetime64(t3.tz_convert(None) if False else t3), side="right") - 1
        inA = False; otp = None; aL0 = None
        if p >= 0:
            zr = Z.iloc[p]
            if t3 < zr.e and c_[i] <= zr.H - .62 * (zr.H - zr.L0) and l_[i] > zr.L0: inA = True; otp = zr.H; aL0 = zr.L0
        inB = ((Bd.s <= t3) & (Bd.e > t3)).any()
        btp = Bd[(Bd.s <= t3) & (Bd.e > t3)].tp.min() if inB else None
        tr = gap_trade(d, i)
        if tr is None: continue
        k, E, S = tr; risk = E - S
        if risk <= 0: continue
        cost = msp[k] / risk
        if inA:                                             # ورود گپ M1 ولی استاپ OTE (زیر کف لگ)
            S2 = aL0 - PP; r2 = E - S2
            if r2 > 0:
                for tn, tp in (("1R", E + r2), ("2R", E + 2 * r2), ("leg high", otp)):
                    if tp > E:
                        r = run(k, d, E, S2, tp)
                        if r is not None: rows.append(dict(v=f"A2 gap entry + OTE stop · {tn}", R=r - msp[k] / r2, raw=r, mon=mi[k].month, risk=r2))
        for tag, ok, tps in (("ALL gaps (no OTE)", False, [("1R", E + risk), ("2R", E + 2 * risk)]),
                             ("A in OTE zone", inA, [("1R", E + risk), ("2R", E + 2 * risk), ("leg high", otp)]),
                             ("B during OTE trade", inB, [("1R", E + risk), ("2R", E + 2 * risk), ("OTE tp", btp)])):
            if not ok: continue
            for tn, tp in tps:
                if tp is None or tp <= E: continue
                r = run(k, d, E, S, tp)
                if r is not None: rows.append(dict(v=f"{tag} · {tn}", R=r - cost, raw=r, mon=mi[k].month, risk=risk))
R = pd.DataFrame(rows)
for v, g in R.groupby("v", sort=False):
    m = g.groupby("mon").R.sum(); s = g.R.std()
    print(f"{v:30s} n={len(g):5d} ({len(g)/46:5.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+8.1f} avg={g.R.mean():+.3f} "
          f"t={g.R.mean()/s*np.sqrt(len(g)):5.1f} months+={int((m>0).sum())}/{len(m)} stop$={g.risk.median():.2f}")
