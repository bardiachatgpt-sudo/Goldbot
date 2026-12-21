import numpy as np, pandas as pd
d = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t")
t = pd.to_datetime(d["<DATE>"] + " " + d["<TIME>"])
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df = pd.DataFrame({"o": d["<OPEN>"].values, "h": d["<HIGH>"].values, "l": d["<LOW>"].values,
                   "c": d["<CLOSE>"].values}, index=pd.DatetimeIndex(ny).tz_convert("UTC"))
df = df[~df.index.isna()]; df = df[~df.index.duplicated()]
tr = pd.read_pickle("../gold_rr2.pkl").sort_values("t").reset_index(drop=True)
H,L,C,O = (df[k].values for k in "hlco")
pc = np.r_[C[0], C[:-1]]
TR = np.maximum(H-L, np.maximum(abs(H-pc), abs(L-pc)))
atr = pd.Series(TR).rolling(14).mean().values
sma = pd.Series(C).rolling(15).mean().values
m5 = df.resample("5min").agg({"h":"max","l":"min"}).dropna(); m5r = (m5.h-m5.l)
idx = df.index.get_indexer(tr.t)
tr = tr[idx>=0].reset_index(drop=True); idx = idx[idx>=0]
rows=[]
last = {1:None,-1:None}
for k,r in tr.iterrows():
    i = idx[k]-1  # last closed bar before entry bar
    s = r.side
    f = {}
    p = last[s]
    f["mins"] = (r.t - p[0]).total_seconds()/60 if p else np.nan
    f["chg"] = (r.entry - p[1])*s if p else np.nan
    last[s] = (r.t, r.entry)
    m5s = r.t.floor("5min")  # forming bucket start; last complete = previous
    j = m5r.index.searchsorted(m5s)-1
    f["m5ratio"] = m5r.iloc[j]/m5r.iloc[j-1] if j>0 and m5r.iloc[j-1]>0 else np.nan
    f["sma_side"] = (r.entry - sma[i])*s   # buy below SMA -> negative
    a = atr[i]; f["atr"]=a; f["atr_ratio"]=a/atr[i-15]
    f["stop_atr"] = r.risk/a
    w = slice(i-14,i+1)
    body = (C[w]-O[w])*s
    f["body_atr"] = body.max()/a
    cc = C[i-15:i+1]; f["eff"] = (cc[-1]-cc[0])*s/np.abs(np.diff(cc)).sum()
    # last same-side M1 gap (3 closed bars) up to bar i
    fw=np.nan
    for q in range(i, i-60, -1):
        if s==1 and L[q] > H[q-2]: fw=(L[q]-H[q-2])/a; break
        if s==-1 and H[q] < L[q-2]: fw=(L[q-2]-H[q])/a; break
    f["fvg"]=fw
    rows.append(f)
F = pd.concat([tr, pd.DataFrame(rows)], axis=1)
# live same-side at start
F["live"] = 0
ts=F.t.values; at=F["at"].values
for k in range(len(F)):
    m=(F.side.values==F.side.values[k])&(ts<ts[k])&(at>ts[k])
    F.loc[k,"live"]=m[max(0,k-200):k].sum()
th = F.t + pd.Timedelta(hours=3, minutes=30)
F["hh"] = th.dt.hour + th.dt.minute/60
F["wd"] = th.dt.weekday
F.to_pickle("feat.pkl"); print(len(F))
