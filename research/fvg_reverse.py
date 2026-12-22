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


def inv(o,h,l,c,k,entry,tpi,sli):
    """SELL stop at entry (price falling into the gap), TP below = tpi, SL above = sli (buy coords given)."""
    if l[k] <= tpi: return 1.0
    if c[k] >= o[k] and h[k] >= sli: return -1.0
    for m in range(k+1, min(n, k+CAP)):
        hs, ht = h[m] >= sli, l[m] <= tpi
        if hs and ht: return -1.0 if c[m] < o[m] else 1.0   # bearish o->h->l: SL first
        if hs: return -1.0
        if ht: return 1.0
    return None
rows=[]
for side in (1,-1):
    o,h,l,c = (O,H,L,C) if side>0 else (-O,-L,-H,-C)
    prev=0
    for i in range(3,n-2):
        g,_=find_gap(o,h,l,c,i)
        if g!=1: prev=0; continue
        if prev: continue
        prev=1
        bot,top=h[i-2],l[i]
        for ename,entry in (("edge",top),("mid",(top+bot)/2)):
            stop=bot-PP
            k=next((m for m in range(i+1,min(n,i+1+WIN)) if l[m]<=entry),None)
            if k is None or off[k]: continue
            risk=entry-stop; cost=SP[k]/risk
            r=walk(o,h,l,c,k,entry,stop,1)
            q=inv(o,h,l,c,k,entry,entry-risk,entry+risk)
            if r is not None: rows.append(dict(e=ename,kind="original",R=r-cost,raw=r,mon=mon[k],risk=risk))
            if q is not None: rows.append(dict(e=ename,kind="REVERSED",R=q-cost,raw=q,mon=mon[k],risk=risk))
R=pd.DataFrame(rows)
for (e,kd),z in R.groupby(["e","kind"]):
    m=z.groupby("mon").R.sum()
    print(f"TF{TF} {e:4s} {kd:8s} n={len(z):6d} win={(z.raw>0).mean()*100:4.1f}% R_before={z.raw.sum():+8.0f} R_after={z.R.sum():+8.0f} avg={z.R.mean():+.3f} months+={int((m>0).sum())}/{len(m)} median_risk=${z.risk.median():.2f}")
