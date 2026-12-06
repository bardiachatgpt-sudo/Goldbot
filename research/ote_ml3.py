"""OTE + ML, step 3: is the logit gain real? (1) logit WITHOUT the side feature (2026 sell bias), (2) coefficients,
(3) simple transparent rules from the consistent features (pullback speed, wait, leg size, minute of the half hour),
thresholds fixed on Jan–Jun and judged on Jul–Nov only. Also buys / sells separately."""
import sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
R = pd.read_pickle(sys.argv[1])
R["f_hs"] = np.sin(2 * np.pi * R.f_hour / 24); R["f_hc"] = np.cos(2 * np.pi * R.f_hour / 24); R["f_tf"] = np.log(R.tf)
R["mo"] = R.t.dt.month; R["w1"] = (R.raw1 > 0).astype(int)
ALL = [c for c in R.columns if c.startswith("f_") and c not in ("f_hour", "f_dow")]
def stats(g, col="R1"):
    r = g[col]; eq = r.cumsum(); dd = (eq.cummax() - eq).max(); m = r.groupby(g.mo).sum()
    return f"n={len(g):4d} win={(g.raw1>0).mean():.0%} R={r.sum():+6.1f} avg={r.mean():+.3f} t={r.mean()/r.std()*np.sqrt(len(r)):4.1f} DD={dd:4.1f} m+={int((m>0).sum())}/{len(m)}"
for tag, FE in (("all features", ALL), ("no side", [f for f in ALL if f != "f_side"]),
                ("no side/mom", [f for f in ALL if f not in ("f_side", "f_mom60", "f_mom240", "f_mom1440", "f_daypos")])):
    R["q"] = np.nan
    for m in range(4, 12):
        tr = R.mo < m; te = R.mo == m
        mdl = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=500)).fit(R.loc[tr, ALL if False else FE], R.loc[tr, "w1"])
        ptr = mdl.predict_proba(R.loc[tr, FE])[:, 1]; R.loc[te, "q"] = np.searchsorted(np.sort(ptr), mdl.predict_proba(R.loc[te, FE])[:, 1]) / len(ptr)
    W = R[R.mo >= 4]
    print(f"\n[{tag}]")
    for tf in (15, 5, 60):
        G = W[W.tf == tf]; print(f"  M{tf:<2} base {stats(G)}\n       skip35 {stats(G[G.q >= .35])}")
        for d in (1, -1):
            g = G[G.d == d]; print(f"       {'buys ' if d>0 else 'sells'} base {stats(g)} | skip35 {stats(g[g.q >= .35])}")
mdl = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=500)).fit(R[[f for f in ALL if f != 'f_side']], R.w1)
co = pd.Series(mdl[-1].coef_[0], index=[f for f in ALL if f != 'f_side']).sort_values()
print("\ncoefficients (all data, no side; + = helps winning):"); print(co.round(3).to_string())

print("\n=== simple rules, thresholds = medians of Jan–Jun, judged on Jul–Nov")
A = R[R.t < pd.Timestamp("2026-07-01", tz="UTC")]; B = R[R.t >= pd.Timestamp("2026-07-01", tz="UTC")]
for tf in (15, 5, 60):
    a, b = A[A.tf == tf], B[B.tf == tf]
    med = {f: a[f].median() for f in ("f_pull_bars", "f_wait", "f_leg_atr")}
    rules = {"base": lambda g: g.f_wait >= 0,
             "fast pullback (pull_bars ≤ median)": lambda g: g.f_pull_bars <= med["f_pull_bars"],
             "fast fill (wait ≤ median)": lambda g: g.f_wait <= med["f_wait"],
             "small leg (leg_atr ≤ median)": lambda g: g.f_leg_atr <= med["f_leg_atr"],
             "first 15 min of the half hour": lambda g: g.f_min30 < 15,
             "fast fill + first 15 min": lambda g: (g.f_wait <= med["f_wait"]) & (g.f_min30 < 15)}
    print(f" M{tf}  medians: pull {med['f_pull_bars']:.0f} bars, wait {med['f_wait']:.0f} bars, leg {med['f_leg_atr']:.2f}")
    for k, fn in rules.items():
        print(f"   {k:36s} Jan–Jun {stats(a[fn(a)])}\n   {'':36s} Jul–Nov {stats(b[fn(b)])}")
