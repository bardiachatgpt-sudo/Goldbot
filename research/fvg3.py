"""سه نوع گپ بر اساس بسته شدن کندل ۳ (عکس‌های کاربر ۳ دسامبر، tradinghacked): FVG (داخل شدوی کندل ۲)،
Breakaway (بالای سقف کندل ۲)، IFVG (داخل بدنه‌ی کندل ۲). طلا M1، ۱۱ ماه، بعد از اسپرد، بدون جلسه‌ی Off. صعودی؛ نزولی قرینه."""
import sys, os
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.gap import find_gap
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"; PP = .01
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
TF = int(os.environ.get("TF", "1"))
if TF > 1:
    df = df.resample(f"{TF}min", label="left", closed="left").agg(
        {"OPEN": "first", "HIGH": "max", "LOW": "min", "CLOSE": "last", "SPREAD": "last"}).dropna()
O, H, L, C, SP = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE", "SPREAD")); SP *= PP
T = df.index; n = len(C)
off = np.array([session_of(x) == "Off" for x in T]); mon = np.asarray(T.month)
WIN, CAP = 30, 1440 // TF

def walk(o, h, l, c, k, entry, stop, rr):
    """خرید در مختصات از کندل k. کندل دوطرفه: مسیر کندل (صعودی o→l→h→c، نزولی o→h→l→c)."""
    tp = entry + rr * (entry - stop)
    if l[k] <= stop: return -1.0
    if c[k] >= o[k] and h[k] >= tp: return rr            # کندل ورود صعودی: اول کف (ورود) بعد سقف
    for m in range(k + 1, min(n, k + CAP)):
        hs, ht = l[m] <= stop, h[m] >= tp
        if hs and ht: return -1.0 if c[m] >= o[m] else rr
        if hs: return -1.0
        if ht: return rr
    return None

rows = []
for side in (1, -1):
    o, h, l, c = (O, H, L, C) if side > 0 else (-O, -L, -H, -C)
    prev = 0
    for i in range(3, n - 2):
        g, _ = find_gap(o, h, l, c, i)
        if g != 1: prev = 0; continue
        if prev: continue                                   # گپ زنجیره‌ای
        prev = 1
        bot, top = h[i - 2], l[i]; btop = max(o[i - 1], c[i - 1])
        typ = "breakaway" if c[i] > h[i - 1] else ("fvg" if c[i] >= btop else "ifvg")
        base = dict(side=side, typ=typ, mon=mon[i])
        # (A) خرید با برگشت به گپ: لبه‌ی بالا یا ۵۰٪، استاپ زیر گپ
        for ename, entry in (("edge", top), ("mid", (top + bot) / 2)):
            stop = bot - PP
            k = next((m for m in range(i + 1, min(n, i + 1 + WIN)) if l[m] <= entry), None)
            if k is None or off[k]: continue
            risk = entry - stop; cost = SP[k] / risk
            for rr in (1, 2):
                r = walk(o, h, l, c, k, entry, stop, rr)
                if r is not None: rows.append({**base, "tr": f"retrace_{ename}", "rr": rr, "R": r - cost, "raw": r, "cost": cost})
        # (B) IFVG: بسته شدن زیر کل گپ ظرف ۳۰ کندل → فروش در برگشت به لبه‌ی پایین گپ، استاپ بالای گپ
        kb = next((m for m in range(i + 1, min(n, i + 1 + WIN)) if c[m] < bot), None)
        if kb is not None:
            k = next((m for m in range(kb + 1, min(n, kb + 1 + WIN)) if h[m] >= bot), None)
            if k is not None and not off[k]:
                entry, stop = bot, top + PP; risk = stop - entry; cost = SP[k] / risk
                for rr in (1, 2):   # فروش = خرید در مختصات قرینه
                    r = walk(-o, -l, -h, -c, k, -entry, -stop, rr)
                    if r is not None: rows.append({**base, "tr": "ifvg_short", "rr": rr, "R": r - cost, "raw": r, "cost": cost})
        # (C) قانون قدیمی ربات: ورود ۱ پیپت زیر کف کندل قبلی، استاپ سوینگ، ۱:۱
        for k in range(i + 1, min(n, i + 1 + WIN)):
            if l[k] <= l[k - 1] - PP:
                entry = l[k - 1] - PP
                j = next((j for j in range(k - 2, max(2, k - 1000), -1)
                          if l[j] < l[j - 1] and l[j] < l[j + 1] and l[j] < entry), None)
                if j is None or off[k]: break
                stop = l[j] - PP; cost = SP[k] / (entry - stop)
                r = walk(o, h, l, c, k, entry, stop, 1)
                if r is not None: rows.append({**base, "tr": "bot_rule", "rr": 1, "R": r - cost, "raw": r, "cost": cost})
                break
R = pd.DataFrame(rows)
R.to_pickle(f"/tmp/claude-0/-home-user/9bd4c94b-13f4-54e6-906b-b45fdac1f77f/scratchpad/fvg3_{TF}.pkl")
days = (T[-1] - T[0]).days * 5 / 7
for (tr, rr), q in R.groupby(["tr", "rr"]):
    print(f"\n== {tr} 1:{rr}")
    for typ, z in q.groupby("typ"):
        m = z.groupby("mon").R.sum()
        print(f"  {typ:9s} n={len(z):5d} ({len(z)/days:4.1f}/day) win={(z.R>0).mean()*100:4.1f}% R={z.R.sum():+7.1f} "
              f"avg={z.R.mean():+.3f} months+={int((m>0).sum())}/{len(m)}")
