import sys, numpy as np, pandas as pd, time
sys.path[:0]=["/home/user/Goldbot"]
import research.engine3 as e4
from bot import bias_alerts as B
d = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t")
t = pd.to_datetime(d["<DATE>"] + " " + d["<TIME>"])
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df = pd.DataFrame({"Open": d["<OPEN>"].values, "High": d["<HIGH>"].values, "Low": d["<LOW>"].values,
                   "Close": d["<CLOSE>"].values, "sp": d["<SPREAD>"].values}, index=pd.DatetimeIndex(ny).tz_convert("UTC"))
df = df[~df.index.isna()]; df = df[~df.index.duplicated()]
m5 = df.resample("5min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
B.engine2 = e4
res={}
for lab,(corr,rng,sw) in {"now":(None,False,False),"new":("m5",True,False),"new+sweep":("m5",True,True),"now+sweep":(None,False,True)}.items():
    e4.CORR,e4.RANGE,e4.SWEEP=corr,rng,sw
    for rr in (1.0,2.0):
        t0=time.time(); tr=pd.DataFrame(B.replay_trades("XAUUSD", df, m5, rr=rr))
        tr["sp"]=df["sp"].reindex(tr["t"]).values*0.01; tr["risk"]=(tr["entry"]-tr["sl"]).abs()
        tr["R"]=np.where(tr.res=="TP",rr,np.where(tr.res=="SL",-1.0,0.0)); tr["Rs"]=tr.R-tr.sp/tr.risk
        mo=tr.groupby(tr.t.dt.strftime("%m")).Rs.sum()
        print(f"{lab:10s} 1:{rr:g} n={len(tr)} win={np.mean(tr.res=='TP'):.1%} R={tr.R.sum():+.0f} afterSpread={tr.Rs.sum():+.0f} months+={int((mo>0).sum())}/{len(mo)} H1={tr[tr.t<'2026-06-01'].Rs.sum():+.0f} H2={tr[tr.t>='2026-06-01'].Rs.sum():+.0f} ({time.time()-t0:.0f}s)",flush=True)
