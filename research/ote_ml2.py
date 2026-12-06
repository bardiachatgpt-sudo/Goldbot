"""OTE + ML, step 2 (rows from ote_ml.py). Walk-forward by month: train on all earlier months (all TFs pooled),
predict the next month (Apr–Nov), never looking ahead. (a) univariate features train Jan–Jun vs test Jul–Nov,
(b) meta-label filter (skip low-score trades), (c) volatility sizing, (d) 1R vs 2R per trade."""
import sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
R = pd.read_pickle(sys.argv[1])
R["f_hs"] = np.sin(2 * np.pi * R.f_hour / 24); R["f_hc"] = np.cos(2 * np.pi * R.f_hour / 24); R["f_tf"] = np.log(R.tf)
FE = [c for c in R.columns if c.startswith("f_") and c not in ("f_hour", "f_dow")]
R["mo"] = R.t.dt.month; R["w1"] = (R.raw1 > 0).astype(int); R["w2"] = (R.raw2 > 0).astype(int)
H1 = R.t < pd.Timestamp("2026-07-01", tz="UTC")

print("=== (a) single features: R/trade by tercile (terciles from Jan–Jun), M5+M15+H1 pooled")
for f in FE:
    q = np.quantile(R.loc[H1, f], [1 / 3, 2 / 3]); b = np.digitize(R[f], q)
    a = R[H1].groupby(b[H1]).R1.mean().round(3).tolist(); c = R[~H1].groupby(b[~H1]).R1.mean().round(3).tolist()
    flag = " <<" if (a[0] - a[-1]) * (c[0] - c[-1]) > 0 and min(abs(a[0] - a[-1]), abs(c[0] - c[-1])) > .08 else ""
    print(f"  {f:12s} train {a}  test {c}{flag}")

def stats(g, col="R1", w=None):
    r = g[col] * (1 if w is None else w)
    eq = r.cumsum(); dd = (eq.cummax() - eq).max(); m = r.groupby(g.mo).sum()
    return f"n={len(g):4d} R={r.sum():+6.1f} avg={r.mean():+.3f} t={r.mean()/r.std()*np.sqrt(len(r)):4.1f} DD={dd:4.1f} m+={int((m>0).sum())}/{len(m)}"

def one_at_a_time(g):
    keep, busy = [], None
    for i, r in g.iterrows():
        if busy is None or r.t > busy: keep.append(i); busy = r.tx
    return g.loc[keep]

models = {"logit": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=500)),
          "trees": lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=.05, min_samples_leaf=60)}
for target in ("w1", "w2"):
    for name, mk in models.items():
        R[f"p_{name}_{target}"] = np.nan; R[f"q_{name}_{target}"] = np.nan
        for m in range(4, 12):
            tr = R.mo < m; te = R.mo == m
            mdl = mk().fit(R.loc[tr, FE], R.loc[tr, target])
            ptr = mdl.predict_proba(R.loc[tr, FE])[:, 1]; pte = mdl.predict_proba(R.loc[te, FE])[:, 1]
            R.loc[te, f"p_{name}_{target}"] = pte
            R.loc[te, f"q_{name}_{target}"] = np.searchsorted(np.sort(ptr), pte) / len(ptr)   # rank vs training scores
W = R[R.mo >= 4].copy()
from sklearn.metrics import roc_auc_score
print("\n=== (b) meta-label filter, out of sample Apr–Nov")
for name in models:
    print(f"  {name}: AUC win1 {roc_auc_score(W.w1, W[f'p_{name}_w1']):.3f}  AUC win2 {roc_auc_score(W.w2, W[f'p_{name}_w2']):.3f}")
for tf in (15, 5, 60, None):
    G = W if tf is None else W[W.tf == tf]; lab = "all TFs" if tf is None else f"M{tf}"
    print(f" {lab} baseline 1R          {stats(G)}")
    for name in models:
        for cut in (.2, .35, .5):
            k = G[G[f"q_{name}_w1"] >= cut]
            print(f" {lab} {name} skip low {int(cut*100)}%   {stats(k)}")
print(" M15 one at a time baseline  ", stats(one_at_a_time(W[W.tf == 15])))
for name in models:
    print(f" M15 one at a time {name} skip 35%", stats(one_at_a_time(W[(W.tf == 15) & (W[f'q_{name}_w1'] >= .35)])))

print("\n=== (c) volatility sizing (risk × weight, mean weight 1), M15")
G = W[W.tf == 15]
for f in ("f_volr", "f_vol_day", "f_atr60"):
    w = 1 / G[f]; w = w / w.mean(); print(f"  1/{f:9s}", stats(G, w=w.clip(0, 3)))
print("  equal size   ", stats(G))

print("\n=== (d) target per trade: 2R if the w2 model rank ≥ cut else 1R")
for tf in (15, 5, 60):
    G = W[W.tf == tf]; print(f" M{tf} all 1R {stats(G)} | all 2R {stats(G, 'R2')}")
    for name in models:
        for cut in (.5, .7):
            G = G.copy(); G["Rx"] = np.where(G[f"q_{name}_w2"] >= cut, G.R2, G.R1)
            print(f"   {name} cut {cut}: {stats(G, 'Rx')}")
W.to_pickle(sys.argv[1].replace(".pkl", "_pred.pkl"))
