import sys, pickle, glob
import numpy as np, pandas as pd
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
def trend(tf, K=2):
    b = df.resample(f"{tf}min", label="left", closed="left").agg({"HIGH": "max", "LOW": "min", "CLOSE": "last"}).dropna()
    h, l = b.HIGH.values, b.LOW.values; n = len(b); st = np.zeros(n, int); SH, SL = [], []
    for m in range(n):
        j = m - K
        if j >= K:
            if h[j] > h[j-K:j].max() and h[j] >= h[j+1:m+1].max(): SH.append(h[j])
            if l[j] < l[j-K:j].min() and l[j] <= l[j+1:m+1].min(): SL.append(l[j])
        if len(SH) >= 2 and len(SL) >= 2:
            if SH[-1] > SH[-2] and SL[-1] > SL[-2]: st[m] = 1
            elif SH[-1] < SH[-2] and SL[-1] < SL[-2]: st[m] = -1
    return (b.index + pd.Timedelta(minutes=tf)).values, st
TR = {tf: trend(tf) for tf in (5, 15, 60)}
def at(tf, T):
    close, st = TR[tf]; k = np.searchsorted(close, T.values, "right") - 1
    return np.where(k >= 0, st[np.maximum(k, 0)], 0)
files = sys.argv[1:]
for f in files:
    g = pickle.load(open(f, "rb")); g["mo"] = g["T"].dt.month
    for tf in (5, 15, 60): g[f"t{tf}"] = at(tf, g["T"]) * g.side      # +1 = trade WITH the HTF trend
    print(f"===== {f}")
    for ent, tg in (("edge", "liq"), ("mid", "liq"), ("edge", "2R"), ("edge", "1R")):
        s = g[(g.entry == ent) & g[tg].notna()]; ra = s[tg].astype(float) - s.cost
        line = [f"{ent} {tg} all n={len(s)} ({len(s)/228:.1f}/d) {ra.sum():+.0f}R avg {ra.mean():+.2f}"]
        for tf in (5, 15, 60):
            for lab, k in (("WITH", s[f"t{tf}"] > 0), ("AGAINST", s[f"t{tf}"] < 0)):
                v = ra[k]; mon = sum(v[s.mo[k] == m].sum() > 0 for m in range(1, 12))
                line.append(f"M{tf} {lab} n={len(v)} ({len(v)/228:.1f}/d) win {100*(s[tg][k]>0).mean():.0f}% {v.sum():+.0f}R avg {v.mean():+.2f} m+{mon}")
        print("\n   ".join(line))
