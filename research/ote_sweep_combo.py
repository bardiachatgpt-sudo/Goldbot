import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Goldbot"); sys.path.insert(0, "/home/user/Goldbot/research")
from bot.ote_alerts import scan
from bot.config import session_of
sys.argv = ["htf.py"]
exec(open("/home/user/Goldbot/research/htf.py").read().split("files = sys.argv")[0])   # df (broker M1) + trend/at
m1 = df.rename(columns={"OPEN": "Open", "HIGH": "High", "LOW": "Low", "CLOSE": "Close"})
sp = (df.SPREAD.values * .01)
m15 = m1.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
_, _, f = scan(m15, pip=.01)
lt = m1.index; H = m1.High.values; L = m1.Low.values
rows = []
for s in f:
    d = s["side"]; t0 = s["last"] + pd.Timedelta(minutes=15)
    a = lt.searchsorted(t0); b = lt.searchsorted(t0 + pd.Timedelta(minutes=15))
    fi = next((m for m in range(a, b) if (L[m] <= s["entry"] if d > 0 else H[m] >= s["entry"])), None)
    if fi is None: continue
    E, S = s["entry"], s["sl"]; R = abs(E - S); res = {}
    for rr in (1, 2):
        tp = E + d * rr * R; r = None
        for m in range(fi, min(len(lt), fi + 6000)):
            if (L[m] <= S if d > 0 else H[m] >= S): r = -1; break
            if (H[m] >= tp if d > 0 else L[m] <= tp) and m > fi: r = rr; break
        res[rr] = r
    rows.append(dict(T=lt[fi], sys="OTE", r1=res[1], r2=res[2], cost=sp[fi] / R))
O = pd.DataFrame(rows)
g = pickle.load(open("ict_XAUUSD_20_lh.pkl", "rb"))
g["t15"] = at(15, g["T"]) * g.side
W = g[(g.entry == "mid") & (g.t15 > 0)].copy()
W = W.rename(columns={"1R": "r1", "2R": "r2"}); W["sys"] = "SWEEP"
X = pd.concat([O[["T", "sys", "r1", "r2", "cost"]], W[["T", "sys", "r1", "r2", "cost"]]]).sort_values("T")
pickle.dump(X, open("X.pkl", "wb"))
def acct(x, col):
    b = 1000.; pk = b; dd = 0
    for _, r in x.iterrows():
        if pd.isna(r[col]): continue
        b *= 1 + .005 * (r[col] - r.cost); pk = max(pk, b); dd = max(dd, 1 - b / pk)
    return b, dd
X["mo"] = X["T"].dt.month
for col in ("r1", "r2"):
    print("====", col)
    for name, x in (("OTE", X[X.sys == "OTE"]), ("SWEEP", X[X.sys == "SWEEP"]), ("BOTH", X)):
        b, dd = acct(x, col); v = (x[col] - x.cost).dropna()
        mon = [v[x.mo[v.index] == m].sum() if False else 0 for m in []]
        pm = x.assign(v=x[col] - x.cost).groupby("mo").v.sum()
        print(f"{name:6} n={x[col].notna().sum():4} R {v.sum():+6.1f}  $1000→${b:,.0f} dd {dd*100:.1f}%  months+ {(pm>0).sum()}/11  " + " ".join(f"{z:+.0f}" for z in pm))
# overlap: corr of monthly R
pm = X.assign(v=X.r1 - X.cost).pivot_table(index="mo", columns="sys", values="v", aggfunc="sum")
print("monthly corr", pm.corr().iloc[0, 1].round(2))
