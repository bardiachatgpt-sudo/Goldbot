"""OTE max wait (bars from the MSS close to the fill) sweep, both halves of the year, + one-at-a-time view."""
import sys
import numpy as np, pandas as pd
R = pd.read_pickle(sys.argv[1]); R["mo"] = R.t.dt.month
H = R.t < pd.Timestamp("2026-07-01", tz="UTC")
def st(g):
    if not len(g): return "n=0"
    r = g.R1; eq = r.cumsum(); dd = (eq.cummax() - eq).max(); m = r.groupby(g.mo).sum()
    return f"n={len(g):4d} win={(g.raw1>0).mean():.0%} R={r.sum():+6.1f} avg={r.mean():+.3f} DD={dd:4.1f} m+={int((m>0).sum())}/{len(m)}"
def one(g):
    keep, busy = [], None
    for i, r in g.sort_values("t").iterrows():
        if busy is None or r.t > busy: keep.append(i); busy = r.tx
    return g.loc[keep]
for tf in (15, 60, 5):
    print(f"M{tf}")
    for w in (3, 6, 10, 16, 24, 48):
        g = R[(R.tf == tf) & (R.f_wait <= w)]
        print(f"  wait ≤ {w:2d}: Jan–Jun {st(g[H[g.index]])} | Jul–Nov {st(g[~H[g.index]])}")
print("\nM15 one at a time, all 11 months:")
for w in (6, 10, 48):
    g = one(R[(R.tf == 15) & (R.f_wait <= w)]); print(f"  wait ≤ {w:2d}: {st(g)}  ({len(g)/45.6:.1f}/week)")
print("M15 + H1 together, one at a time:")
for w in (6, 10, 48):
    g = one(R[(R.tf.isin([15, 60])) & (R.f_wait <= w)]); print(f"  wait ≤ {w:2d}: {st(g)}  ({len(g)/45.6:.1f}/week)")
for w in (6, 48):
    g = one(R[(R.tf == 15) & (R.f_wait <= w)])
    print(f"  M15 wait ≤ {w}: buys {st(g[g.d>0])} | sells {st(g[g.d<0])}")
