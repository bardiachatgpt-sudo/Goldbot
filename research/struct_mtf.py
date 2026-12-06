"""ساختار کاربر روی تایم بالا (HTF، پیش‌فرض M15) + تریگر روی تایم پایین (LTF: M5 / M1). کاربر ۶ دسامبر.
HTF (قوانین کاربر، بدون کندل مادر، past-only، مثل corrtrade.py): فاز اصلی → اولین نارنجی گرفته شد (شدو) → اصلاح؛
سقف معتبر = بالاترین سقف فاز اصلی (با شدو جابه‌جا می‌شود)؛ BOS = بدنه بالای سقف معتبر؛ CHoCH = بدنه زیر کف روند اصلی.
LTF: داخل اصلاح HTF (از سقف معتبر)، ساختار نزولی کوچک: پولبک روی سقف‌ها، پایان پولبک = ایندوسمنت (تأیید با سقف پایین‌تر).
تریگر = اولین بار که قیمت (شدو کافی است) بالای آخرین ایندوسمنت برود، بعد از اینکه اصلاح HTF معلوم شده → خرید با
Buy Stop روی ایندوسمنت + ۱ پیپت. استاپ = پایین‌ترین کف اصلاح (LTF) − ۱ پیپت. تارگت 1R / 2R / سقف معتبر HTF.
یک تریگر برای هر اصلاح. خروج روی M1 (کندل دوطرفه = ضرر). بعد از اسپرد، بدون Off. نزولی قرینه."""
import sys, os
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"; PP = .01
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
df = df.rename(columns={"OPEN": "o", "HIGH": "h", "LOW": "l", "CLOSE": "c", "SPREAD": "sp"})[["o", "h", "l", "c", "sp"]]; df["sp"] *= PP
agg = {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "last"}
HTF = int(os.environ.get("HTF", "15"))
mo, mh, ml, mc, msp = (df[k].values for k in ("o", "h", "l", "c", "sp")); mi = df.index; NM = len(mc)
offm = np.array([session_of(z) == "Off" for z in mi])

def bars(tf):
    return df if tf == 1 else df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
def co(x, d):
    return (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)

# ---------------- HTF: پنجره‌های اصلاح
X = bars(HTF); XT = X.index; win = []
side, pos = 1, int(np.argmin(X.l.values[:20])); guard = 0; n = len(X)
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
        top = pos + int(np.argmax(h[pos:flip + 1])); side = -side; pos = top; guard = flip; continue
    if b is None: break
    v0 = pos + int(np.argmax(h[pos:b + 1])); lev = h[v0]; brk = rev = None
    for k in range(b, n):
        if c[k] > lev: brk = k; break
        if c[k] < l[pos]: rev = k; break
        if h[k] > lev: lev = h[k]
    end = brk if brk is not None else (rev if rev is not None else n - 1)
    win.append(dict(d=side, t_v0=XT[v0], t_known=XT[b] + pd.Timedelta(minutes=HTF), t_end=XT[end] + pd.Timedelta(minutes=HTF),
                    VH=h[v0], MSL=l[pos], how="BOS" if brk is not None else ("CHoCH" if rev is not None else "open")))
    if brk is not None: pos = v0 + int(np.argmin(l[v0:brk + 1])); guard = brk; continue
    if rev is not None: side = -side; pos = v0; guard = rev; continue
    break
W = pd.DataFrame(win)
print(f"HTF M{HTF}: {len(W)} corrections · ended by BOS {(W.how=='BOS').mean()*100:.0f}% / CHoCH {(W.how=='CHoCH').mean()*100:.0f}%")

# ---------------- LTF: تریگر ایندوسمنت
def run_ltf(tf, body=False):
    Y = bars(tf); YT = Y.index; rows = []
    for w in W.itertuples():
        a = YT.searchsorted(w.t_v0); e = YT.searchsorted(w.t_end)
        if e - a < 5: continue
        y = Y.iloc[a:e]; o, h, l, c = co(y, -w.d)          # اصلاح = خلاف جهت روند HTF
        # در این مختصات اصلاح «صعودی» است (یعنی برای روند صعودی HTF، اصلاح نزولی واقعی) → ایندوسمنت روی «کف»‌ها
        cmp, ph, ext, ind = 0, "main", None, None; trig = None
        known = YT.searchsorted(w.t_known) - a
        for i in range(1, len(c)):
            if ind is not None and i >= known:
                hit = (c[i] < ind) if body else (l[i] < ind)
                if hit: trig = (i, ind); break
            if h[i] <= h[cmp] and l[i] >= l[cmp]: cmp = i; continue
            if ph == "main":
                if l[i] < l[cmp]: ph, ext = "pb", i
            else:
                if l[i] < l[ext]: ext = i
                elif l[i] > l[cmp]: ind = l[ext]; ph = "main"
            cmp = i
        if trig is None: continue
        i, ind = trig
        d = w.d                                         # معامله در جهت روند HTF
        corr_ext = h[:i + 1].max()                      # انتهای اصلاح تا الان (در مختصات اصلاح)
        # به قیمت واقعی: مختصات اصلاح = co(y,-d)؛ قیمت واقعی = -d * مقدار
        E = -d * ind + d * PP; S = -d * corr_ext - d * PP
        risk = (E - S) * d
        if risk <= 0: continue
        t_bar = YT[a + i]
        # پر شدن روی M1 داخل همین کندل LTF
        m0 = mi.searchsorted(t_bar); m1 = m0 + tf
        oo, hh, ll = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
        Ec, Sc = d * E, d * S
        if body: f = m1 - 1 if m1 - 1 < NM else None; Ec = d * mc[f] if f is not None else Ec
        else: f = next((m for m in range(m0, min(m1, NM)) if hh[m] >= Ec), None)
        if f is None or offm[f]: continue
        risk = Ec - Sc
        if risk <= 0: continue
        cost = msp[f] / risk; VHc = w.VH
        for tn, tp in (("1R", Ec + risk), ("2R", Ec + 2 * risk), ("HTF valid high", VHc)):
            if tp <= Ec: continue
            r = None
            if ll[f] <= Sc and not body: r = -1.0
            else:
                for m in range(f + 1, min(NM, f + 3 * 1440)):
                    if ll[m] <= Sc: r = -1.0; break
                    if hh[m] >= tp: r = (tp - Ec) / risk; break
            if r is None: continue
            rows.append(dict(v=tn, R=r - cost, raw=r, mon=mi[f].month, risk=risk, d=d))
    return pd.DataFrame(rows)

for tf in (5, 1):
    for body in (False, True):
        R = run_ltf(tf, body); print(f"\n== LTF M{tf} · inducement taken by {'BODY close' if body else 'WICK'}")
        for v, g in R.groupby("v", sort=False):
            m = g.groupby("mon").R.sum(); s = g.R.std()
            print(f"  {v:15s} n={len(g):4d} ({len(g)/46:4.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% R={g.R.sum():+7.1f} "
                  f"avg={g.R.mean():+.3f} t={g.R.mean()/s*np.sqrt(len(g)):4.1f} months+={int((m>0).sum())}/{len(m)} stop$={g.risk.median():.1f}")
