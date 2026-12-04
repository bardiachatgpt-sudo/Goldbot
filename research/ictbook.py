"""تست ایده‌های کتاب ICT 2022 (LumiTraders) روی طلا، ۱۱ ماه، past-only، بعد از اسپرد. زمان‌ها به وقت نیویورک.
A آمار زمان · B جهت روزانه فصل ۳۲ · C ورود OTE روی M15 · D انحراف معیار رنج آسیا · E قیمت باز نیمه‌شب (Judas)."""
import sys
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"; PP = .01
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
df = df.rename(columns={"OPEN": "o", "HIGH": "h", "LOW": "l", "CLOSE": "c", "SPREAD": "sp"})[["o", "h", "l", "c", "sp"]]
df["sp"] *= PP
agg = {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "last"}
# روز معاملاتی = ۱۷:۰۰ نیویورک تا ۱۷:۰۰ (کندل روزانه‌ی بروکر)
df["td"] = (df.index + pd.Timedelta(hours=7)).tz_localize(None).normalize()
D = df.groupby("td").agg(agg); D = D[D.index.dayofweek < 5]
out = []
def P(*a): s = " ".join(str(x) for x in a); print(s); out.append(s)

# ---------------- A: آمار زمان
P("== A. time stats (NY time)")
wk = df.copy(); wk["wk"] = (wk.index + pd.Timedelta(hours=7)).tz_localize(None).to_period("W-SAT")
hi_day = wk.groupby("wk").h.idxmax().map(lambda x: (x + pd.Timedelta(hours=7)).day_name()[:3])
lo_day = wk.groupby("wk").l.idxmin().map(lambda x: (x + pd.Timedelta(hours=7)).day_name()[:3])
P("weekly HIGH day:", (hi_day.value_counts(normalize=True) * 100).round(0).to_dict())
P("weekly LOW day :", (lo_day.value_counts(normalize=True) * 100).round(0).to_dict())
dh = df.groupby("td").h.idxmax().map(lambda x: x.hour); dl = df.groupby("td").l.idxmin().map(lambda x: x.hour)
both = pd.concat([dh, dl]); bins = {"17-20": (17, 20), "20-24 Asia": (20, 24), "00-02": (0, 2), "02-05 London": (2, 5),
        "05-07": (5, 7), "07-10 NY": (7, 10), "10-12": (10, 12), "12-17": (12, 17)}
P("hour of daily HIGH or LOW (% of 2×days):", {k: round(((both >= a) & (both < b)).mean() * 100) for k, (a, b) in bins.items()})

# ---------------- B: جهت روزانه با سوینگ سه‌کندلی روزانه (فصل ۳۲)
P("\n== B. ch.32 daily bias")
h, l, c = D.h.values, D.l.values, D.c.values; n = len(D)
bias = np.zeros(n, int)          # جهت شناخته‌شده در پایان روز i (برای روز i+1)
last_sh = last_sl = None; st = 0
pred = []                         # (روز پیش‌بینی، جهت، سطح)
for i in range(2, n):
    j = i - 1                     # سوینگ وسط = j، تأیید با بسته شدن i
    if h[j] > h[j - 1] and h[j] > h[i]: new_sh = j
    else: new_sh = None
    if l[j] < l[j - 1] and l[j] < l[i]: new_sl = j
    else: new_sl = None
    if last_sh is not None and h[i] > h[last_sh]: st = 1
    if last_sl is not None and l[i] < l[last_sl]: st = -1
    if st == 1 and new_sl is not None and (last_sl is None or l[new_sl] > l[last_sl]) and i + 1 < n:
        pred.append((i + 1, 1, h[i]))
    if st == -1 and new_sh is not None and (last_sh is None or h[new_sh] < h[last_sh]) and i + 1 < n:
        pred.append((i + 1, -1, l[i]))
    if new_sh is not None: last_sh = new_sh
    if new_sl is not None: last_sl = new_sl
    bias[i] = st
hit = [(h[k] > lv) if s > 0 else (l[k] < lv) for k, s, lv in pred]
base_up = np.mean(h[1:] > h[:-1]); base_dn = np.mean(l[1:] < l[:-1])
P(f"swing setups: {len(pred)} · next day takes the 3rd candle's high/low: {np.mean(hit)*100:.0f}%  "
  f"(base: any day takes prev high {base_up*100:.0f}% / prev low {base_dn*100:.0f}%)")
# کندل روزانه در جهت bias بسته شد؟
nb = bias[:-1]; nxt_up = c[1:] > D.o.values[1:]
P(f"bias state → next day closes in that direction: bull {np.mean(nxt_up[nb == 1])*100:.0f}% (n={np.sum(nb==1)}), "
  f"bear {np.mean(~nxt_up[nb == -1])*100:.0f}% (n={np.sum(nb==-1)})")
dbias = pd.Series(np.r_[0, bias[:-1]], index=D.index)   # جهتِ معلوم برای هر روز معاملاتی (از دیروز)

# ---------------- ابزار شبیه‌سازی
def series(tf):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
    x["td"] = (x.index + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    return x
def walk(o, h, l, c, k, E, S, tp, cap, fill=False):
    """fill=True: کندل k کندل پر شدن سفارش لیمیت است؛ تارگت روی آن فقط اگر کندل صعودی باشد (اول کف بعد سقف)."""
    if fill:
        if l[k] <= S: return -1.0
        if h[k] >= tp and c[k] >= o[k] and c[k] >= E: return (tp - E) / (E - S)
        k += 1
    for m in range(k, min(len(c), k + cap)):
        hs, ht = l[m] <= S, h[m] >= tp
        if hs and ht: return -1.0 if c[m] >= o[m] else (tp - E) / (E - S)
        if hs: return -1.0
        if ht: return (tp - E) / (E - S)
    return None
def co(x, d):
    return (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)
def report(name, R):
    if not len(R): P(name, "no trades"); return
    R = pd.DataFrame(R); days = 230
    for key, g in R.groupby(["v"]):
        m = g.groupby("mon").R.sum()
        P(f"  {name} {key[0]:28s} n={len(g):5d} ({len(g)/days*5:4.1f}/wk) win={(g.raw>0).mean()*100:3.0f}% "
          f"R={g.R.sum():+7.1f} avg={g.R.mean():+.3f} months+={int((m>0).sum())}/{len(m)}")

# ---------------- C: OTE روی M15
P("\n== C. OTE 62-79% (M15): bullish MSS = close above the last 3-candle swing high; leg = low after that high → running high;"
  " limit at 70.5%, stop below the leg low, targets: leg high / 1R / 2R")
x = series(15); off = np.array([session_of(z) == "Off" for z in x.index.tz_convert("UTC")]); tdv = x.td.values
R = []
for d in (1, -1):
    o, h, l, c = co(x, d); n = len(c); fh = None; pend = None
    for k in range(2, n):
        if pend is not None:
            L0, H, k0 = pend
            lvl = H - .705 * (H - L0)
            if l[k] < L0 or k - k0 > 48: pend = None
            elif l[k] <= lvl and not off[k]:
                E, S = lvl, L0 - PP; risk = E - S
                if risk > 0:
                    cost = x.sp.values[k] / risk; b = dbias.get(pd.Timestamp(tdv[k]), 0) * d
                    for tn, tp in (("leg high", H), ("1R", E + risk), ("2R", E + 2 * risk)):
                        rr_ = walk(o, h, l, c, k, E, S, tp, 4 * 96, fill=True)
                        if rr_ is not None:
                            R.append(dict(v=f"{tn} all", R=rr_ - cost, raw=rr_, mon=x.index[k].month))
                            if b > 0: R.append(dict(v=f"{tn} + daily bias WITH", R=rr_ - cost, raw=rr_, mon=x.index[k].month))
                pend = None
            else: pend = (L0, max(H, h[k]), k0)
        j = k - 1
        if h[j] > h[j - 1] and h[j] > h[k]: fh = j
        if fh is not None and c[k] > h[fh] and pend is None:
            L0 = l[fh:k + 1].min(); pend = (L0, h[k], k); fh = None
report("OTE", R)

# ---------------- D: انحراف معیار رنج آسیا
P("\n== D. Asian range (20:00-24:00) SD fade: limit at edge ± k·range (00:00-11:00), stop one more range away, "
  "target the Asian edge (RR=k) — first touch per side per day")
x = series(5); R = []
for tdn, g in x.groupby("td"):
    asia = g[(g.index.hour >= 20)]
    day = g[(g.index.hour < 11) & (g.index.hour >= 0) & (g.index.date == pd.Timestamp(tdn).date())]
    if len(asia) < 30 or len(day) < 50: continue
    AH, AL = asia.h.max(), asia.l.min(); Rg = AH - AL
    if Rg <= 0: continue
    b = dbias.get(pd.Timestamp(tdn), 0)
    for kk in (1, 2):
        for d in (-1, 1):                       # d=-1 فروش بالای آسیا، +1 خرید زیر آسیا
            lvl = AH + kk * Rg if d < 0 else AL - kk * Rg
            o, h, l, c = co(day, d); E = d * lvl; S = E - Rg; tp = E + kk * Rg
            idx = np.where(l <= E)[0]
            if not len(idx): continue
            k = idx[0]; r = walk(o, h, l, c, k, E, S, tp, len(c), fill=True)
            if r is None: continue
            cost = day.sp.values[k] / Rg
            R.append(dict(v=f"{kk} SD all", R=r - cost, raw=r, mon=day.index[k].month))
            if b * d > 0: R.append(dict(v=f"{kk} SD + daily bias WITH", R=r - cost, raw=r, mon=day.index[k].month))
report("ASIA", R)

# ---------------- E: قیمت باز نیمه‌شب (Judas)
P("\n== E. Midnight open Judas: daily bias bull → price dips below the 00:00 open (00:00-10:00), first M5 close back "
  "above it = buy; stop = low since 00:00; targets PDH / 2R; exit 16:00 (bear mirror)")
R = []
pdh = D.h.shift(1); pdl = D.l.shift(1)
for tdn, g in x.groupby("td"):
    g = g[(g.index.date == pd.Timestamp(tdn).date())]
    if len(g) < 100: continue
    b = dbias.get(pd.Timestamp(tdn), 0)
    if b == 0: continue
    o, h, l, c = co(g, b); hrs = g.index.hour
    MO = o[0]; below = False; k = None
    for m in range(len(c)):
        if hrs[m] >= 10: break
        if l[m] < MO: below = True
        if below and c[m] > MO: k = m; break
    if k is None: continue
    E = c[k]; S = l[:k + 1].min() - PP; risk = E - S
    if risk <= 0: continue
    cost = g.sp.values[k] / risk; end = int(np.searchsorted(g.index.hour.values * 0 + np.arange(len(g)), len(g)))
    tgt = (pdh if b > 0 else -pdl).get(pd.Timestamp(tdn))
    for tn, tp in (("PDH/PDL", (tgt if b > 0 else tgt)), ("2R", E + 2 * risk)):
        if tp is None or np.isnan(tp) or tp <= E: continue
        cut = np.where(g.index.hour.values >= 16)[0]; lim = cut[0] if len(cut) else len(c)
        r = walk(o, h, l, c, k + 1, E, S, tp, lim - k - 1)
        if r is None: r = (c[lim - 1] - E) / risk          # بستن در ۱۶:۰۰
        R.append(dict(v=tn, R=r - cost, raw=r, mon=g.index[k].month))
report("JUDAS", R)
open("/tmp/claude-0/-home-user/9bd4c94b-13f4-54e6-906b-b45fdac1f77f/scratchpad/ictbook_out.txt", "w").write("\n".join(out))
