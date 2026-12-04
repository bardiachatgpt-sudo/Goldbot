"""OTE روی طلا — بررسی پایداری (کاربر ۴ دسامبر: «فقط طلا کار می‌کنم»).
همان قانون ote_m1.py؛ تایم‌فریم سیگنال TF (۵/۱۵/۶۰)، خروج روی M1، تارگت 1R/2R.
گونه‌ها: پر شدن عادی / سخت (قیمت ۱۰ سنت از سطح رد شود) · همه / یک معامله در یک زمان · فیلتر گپ (FVG داخل ۶۲–۷۹٪) · ساعت تهران."""
import sys
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
from bot.gap import find_gap
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"; PP = .01
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
df = df.rename(columns={"OPEN": "o", "HIGH": "h", "LOW": "l", "CLOSE": "c", "SPREAD": "sp"})[["o", "h", "l", "c", "sp"]]; df["sp"] *= PP
agg = {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "last"}
mo, mh, ml, mc, msp = (df[k].values for k in ("o", "h", "l", "c", "sp")); mi = df.index; NM = len(mc)

def signals(tf):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
    off = np.array([session_of(z) == "Off" for z in x.index]); out = []
    for d in (1, -1):
        o, h, l, c = (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)
        n = len(c); fh = None; pend = None
        for k in range(2, n):
            if pend is not None:
                L0, H, k0, li = pend; lvl = H - .705 * (H - L0)
                if l[k] < L0 or k - k0 > 48: pend = None
                elif l[k] <= lvl and not off[k]:
                    z62, z79 = H - .62 * (H - L0), H - .79 * (H - L0); fvg = False
                    for g in range(li + 2, k):                      # گپ صعودی داخل لگ که با ناحیه‌ی OTE هم‌پوشانی دارد
                        s, rng = find_gap(o, h, l, c, g)
                        if s == 1 and rng[1] < z62 and rng[0] > z79: fvg = True; break
                    out.append((x.index[k], tf, d, lvl, L0, H, fvg)); pend = None
                else: pend = (L0, max(H, h[k]), k0, li)
            j = k - 1
            if h[j] > h[j - 1] and h[j] > h[k]: fh = j
            if fh is not None and c[k] > h[fh] and pend is None:
                li = fh + int(np.argmin(l[fh:k + 1])); pend = (l[li], h[k], k, li); fh = None
    return out

def sim(sig, strict, rr):
    rows = []
    for t0, tf, d, lvl, L0, H, fvg in sig:
        a = mi.searchsorted(t0); e = a + tf
        o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
        need = lvl - (0.10 if strict else 0)
        f = next((m for m in range(a, min(e, NM)) if l_[m] <= need), None)
        if f is None: continue
        E, S = lvl, L0 - PP; risk = E - S
        if risk <= 0: continue
        tp = E + rr * risk; r = None; x_ = None
        if l_[f] <= S: r, x_ = -1.0, f
        else:
            for m in range(f + 1, min(NM, f + 4 * 1440)):
                if l_[m] <= S: r, x_ = -1.0, m; break
                if h_[m] >= tp: r, x_ = float(rr), m; break
        if r is None: continue
        rows.append(dict(t=mi[f], tx=mi[x_], d=d, fvg=fvg, R=r - msp[f] / risk, raw=r, risk=risk))
    return pd.DataFrame(rows).sort_values("t")

def one_at_a_time(R):
    keep, busy = [], None
    for i, r in R.iterrows():
        if busy is None or r.t > busy: keep.append(i); busy = r.tx
    return R.loc[keep]

def line(name, g):
    if not len(g): print(f"  {name:38s} n=0"); return
    m = g.groupby(g.t.dt.month).R.sum(); s = g.R.std()
    print(f"  {name:38s} n={len(g):4d} ({len(g)/46:4.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+7.1f} "
          f"avg={g.R.mean():+.3f} t={g.R.mean()/s*np.sqrt(len(g)):4.1f} months+={int((m>0).sum())}/{len(m)} stop$={g.risk.median():.1f}")

for tf in (5, 15, 60):
    sig = signals(tf); print(f"\n===== signal TF M{tf}  ({len(sig)} limit touches)")
    for rr in (1, 2):
        for strict in (False, True):
            R = sim(sig, strict, rr); tag = f"{rr}R {'strict fill' if strict else 'touch fill'}"
            line(tag + " · all", R)
            line(tag + " · one at a time", one_at_a_time(R))
            line(tag + " · FVG in zone", R[R.fvg])
            line(tag + " · no FVG in zone", R[~R.fvg])
            if tf == 15 and rr == 1 and strict:
                th = R.t.dt.tz_convert("Asia/Tehran").dt.hour
                print("    by Tehran hour (R):", R.groupby(th).R.sum().round(0).astype(int).to_dict())
                print("    by weekday (R):", R.groupby(R.t.dt.tz_convert("Asia/Tehran").dt.day_name().str[:3]).R.sum().round(0).astype(int).to_dict())
