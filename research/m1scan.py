"""M1 open scan (user 6 Dec: "find something on M1 we never talked about; fast 1:1 without the stop").
Every closed M1 candle (no Off session) = a possible BUY and SELL at market (buy at ask, sell at bid, spread
from the CSV), stop = target = S dollars, first touch on M1 high/low within 120 bars (two-sided bar = loss).
Past-only features; buckets chosen on Jan–Jun (train), checked on Jul–Nov (test). Also a boosted-tree model."""
import sys
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
df = df.rename(columns={"OPEN": "o", "HIGH": "h", "LOW": "l", "CLOSE": "c", "SPREAD": "sp", "TICKVOL": "v"})
df["sp"] *= .01
o, h, l, c, sp, v = (df[k].values.astype(float) for k in ("o", "h", "l", "c", "sp", "v")); N = len(c); idx = df.index
S = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0; HOR = 120

def outcome(d):
    """+1 win / -1 loss / 0 none within HOR bars."""
    if d > 0: e = c + sp; tp, sl = e + S, e - S; hit_t = lambda j: h[j] >= tp_ ; 
    res = np.zeros(N, np.int8); open_ = np.ones(N, bool); open_[-1] = False
    e = c + sp if d > 0 else c
    for k in range(1, HOR + 1):
        j = np.minimum(np.arange(N) + k, N - 1); valid = (np.arange(N) + k < N) & open_
        if d > 0: up = h[j] >= e + S; dn = l[j] <= e - S
        else: up = l[j] + sp <= e - S; dn = h[j] + sp >= e + S
        loss = valid & dn; win = valid & up & ~dn
        res[loss] = -1; res[win] = 1; open_ &= ~(loss | win)
    return res

tr = pd.Series(np.maximum(h, np.r_[c[0], c[:-1]]) - np.minimum(l, np.r_[c[0], c[:-1]]))
atr14 = tr.rolling(14).mean().values; atr60 = tr.rolling(60).mean().values; atr5 = tr.rolling(5).mean().values
cs = pd.Series(c)
F = {}
for n in (3, 10, 30, 120): F[f"ret{n}"] = (c - cs.shift(n).values) / atr60
F["volr"] = atr5 / atr60
F["atr60$"] = atr60
vs = pd.Series(v); F["tickv"] = v / vs.rolling(60).mean().values; F["tickv10"] = vs.rolling(10).mean().values / vs.rolling(120).mean().values
rng = np.maximum(h - l, 1e-9); F["body"] = (c - o) / rng; F["close_pos"] = (c - l) / rng
hh = pd.Series(h).rolling(60).max().values; ll = pd.Series(l).rolling(60).min().values
F["pos60"] = (c - ll) / np.maximum(hh - ll, 1e-9)
hh = pd.Series(h).rolling(240).max().values; ll = pd.Series(l).rolling(240).min().values
F["pos240"] = (c - ll) / np.maximum(hh - ll, 1e-9)
F["rnd10"] = np.mod(c, 10.0); F["rnd5"] = np.mod(c, 5.0)
col = np.sign(c - o); run = np.zeros(N)
for i in range(1, N): run[i] = run[i - 1] + col[i] if col[i] == np.sign(run[i - 1]) or run[i - 1] == 0 else col[i]
F["run"] = run
teh = idx.tz_convert("Asia/Tehran"); F["hour"] = teh.hour.values.astype(float); F["minute"] = (teh.minute.values % 30).astype(float)
F["dow"] = teh.dayofweek.values.astype(float)
day = (idx - pd.Timedelta(hours=-7)).tz_convert("America/New_York").date  # trading day ~ NY 17:00 roll
dk = pd.Series(pd.to_datetime((idx.tz_convert("America/New_York") + pd.Timedelta(hours=7)).date))
dh = pd.Series(h).groupby(dk.values).cummax().values; dl = pd.Series(l).groupby(dk.values).cummin().values
F["daypos"] = (c - dl) / np.maximum(dh - dl, 1e-9); F["dayrng_atr"] = (dh - dl) / atr60
X = pd.DataFrame(F)
off = np.array([session_of(z) == "Off" for z in idx])
ok = ~off & X.notna().all(1).values & (np.arange(N) > 300)
tr_m = ok & (idx < pd.Timestamp("2026-07-01", tz="UTC")); te_m = ok & (idx >= pd.Timestamp("2026-07-01", tz="UTC"))
res = {1: outcome(1), -1: outcome(-1)}
print(f"S=${S}  bars train {tr_m.sum()} test {te_m.sum()}")
for d in (1, -1):
    r = res[d]; print(f"base {'BUY' if d>0 else 'SELL'}: train win {np.mean(r[tr_m]==1)/np.mean(r[tr_m]!=0):.3f} test {np.mean(r[te_m]==1)/np.mean(r[te_m]!=0):.3f}")
rows = []
for f in X.columns:
    q = np.unique(np.nanquantile(X[f].values[tr_m], np.linspace(0, 1, 11)))
    b = np.clip(np.searchsorted(q, X[f].values, side="right") - 1, 0, len(q) - 2)
    for d in (1, -1):
        r = res[d]
        for k in range(len(q) - 1):
            m1 = tr_m & (b == k) & (r != 0); m2 = te_m & (b == k) & (r != 0)
            if m1.sum() < 2000 or m2.sum() < 1000: continue
            w1 = np.mean(r[m1] == 1); w2 = np.mean(r[m2] == 1)
            rows.append((f, k, round(q[k], 2), round(q[k + 1], 2), 'BUY' if d > 0 else 'SELL', m1.sum(), w1, m2.sum(), w2))
R = pd.DataFrame(rows, columns="feat bin lo hi side ntr wtr nte wte".split())
pd.set_option("display.width", 200)
print(R.sort_values("wtr", ascending=False).head(25).to_string(index=False))
print("both halves >= 0.53:"); print(R[(R.wtr >= .53) & (R.wte >= .53)].sort_values("wte", ascending=False).to_string(index=False))
# boosted trees
from sklearn.ensemble import HistGradientBoostingClassifier
for d in (1, -1):
    r = res[d]; m1 = tr_m & (r != 0); m2 = te_m & (r != 0)
    mdl = HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, max_leaf_nodes=31, min_samples_leaf=500)
    mdl.fit(X.values[m1], r[m1] == 1); p = mdl.predict_proba(X.values[m2])[:, 1]; y = r[m2] == 1
    for qq in (.5, .9, .99):
        th = np.quantile(p, qq); s = p >= th
        print(f"model {'BUY' if d>0 else 'SELL'} top {1-qq:.0%}: test n {s.sum()} win {y[s].mean():.3f}")
