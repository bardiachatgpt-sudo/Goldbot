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

TF=int(os.environ.get("TF","15"))
m1=df.copy()
M1O,M1H,M1L,M1C,M1S=(m1[k].values.astype(float) for k in ("OPEN","HIGH","LOW","CLOSE","SPREAD")); M1S*=PP
M1T=m1.index
d=m1.resample(f"{TF}min",label="left",closed="left").agg({"OPEN":"first","HIGH":"max","LOW":"min","CLOSE":"last"}).dropna()
O,H,L,C=(d[k].values.astype(float) for k in ("OPEN","HIGH","LOW","CLOSE")); T=d.index; n=len(C)
off=np.array([session_of(x)=="Off" for x in T])
WIN=30; CAPM=1440
pos=M1T.searchsorted(T)          # first M1 index of each TF bar
rows=[]
for side in (1,-1):
    o,h,l,c=(O,H,L,C) if side>0 else (-O,-L,-H,-C)
    mh,ml=(M1H,M1L) if side>0 else (-M1L,-M1H)
    prev=0
    for i in range(3,n-2):
        g,_=find_gap(o,h,l,c,i)
        if g!=1: prev=0; continue
        if prev: continue
        prev=1
        bot,top=h[i-2],l[i]
        for ename,entry in (("edge",top),("mid",(top+bot)/2)):
            risk=entry-(bot-PP)
            # fill on M1 from the bar after candle 3
            a=pos[i+1]; b=pos[min(n-1,i+1+WIN)]
            f=next((x for x in range(a,b) if ml[x]<=entry),None)
            if f is None: continue
            kt=T.searchsorted(M1T[f],side="right")-1
            if off[kt]: continue
            cost=M1S[f]/risk
            res={}
            for kind,tp,sl in (("REVERSED",entry-risk,entry+risk),("original",entry+risk,entry-risk)):
                r=None
                for x in range(f,min(len(ml),f+CAPM)):
                    if kind=="REVERSED":
                        hs=mh[x]>=sl and x>f; ht=ml[x]<=tp
                        if x==f: hs=False   # fill minute: price falling through entry; count TP only if low reaches it
                    else:
                        hs=ml[x]<=sl; ht=mh[x]>=tp and x>f
                    if hs and ht: r=-1.0; break        # both in one minute = loss (conservative)
                    if hs: r=-1.0; break
                    if ht: r=1.0; break
                if r is not None: rows.append(dict(e=ename,kind=kind,R=r-cost,raw=r,mon=M1T[f].month,risk=risk))
R=pd.DataFrame(rows)
for (e,kd),z in R.groupby(["e","kind"]):
    m=z.groupby("mon").R.sum()
    print(f"TF{TF} {e:4s} {kd:8s} n={len(z):6d} win={(z.raw>0).mean()*100:4.1f}% R_before={z.raw.sum():+8.0f} R_after={z.R.sum():+8.0f} avg={z.R.mean():+.3f} months+={int((m>0).sum())}/{len(m)} median_risk=${z.risk.median():.2f}")
R.to_pickle(f"inv_m1_{TF}.pkl")
