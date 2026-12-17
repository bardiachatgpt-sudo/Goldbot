"""Report for waves.py: variants on Jan-Aug (choose) and Sep-Nov (untouched check)."""
import sys, numpy as np, pandas as pd
R = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else "waves_1.0_0.5.pkl")
R = R[R.SR.notna()].copy()
IS, OOS = R[R.m <= "08"], R[R.m >= "09"]

def stats(d, rr, keep):
    k = d[keep]; r = k[f"r{rr}"].values
    eq = np.cumsum(r); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max() if len(r) else 0
    streak = best = 0
    for x in r:
        streak = streak + 1 if x < 0 else 0; best = max(best, streak)
    rem = d[~keep]
    mon = k.groupby("m")[f"r{rr}"].sum()
    return dict(n=len(k), win=100 * (r > 0).mean() if len(r) else 0, R=r.sum(), Rsp=r.sum() - k.sp.sum(),
                streak=best, dd=dd, removed=len(rem), removed_win=int((rem[f"r{rr}"] > 0).sum()),
                removed_winpct=100 * (rem[f"r{rr}"] > 0).mean() if len(rem) else float("nan"),
                months_pos=f"{(mon > 0).sum()}/{len(mon)}", mon=" ".join(f"{m}:{v:+.0f}" for m, v in mon.items()))

def masks(d, RT, PT, ER=1.0):
    rng = (d.retr >= RT) & (d.prog2 < PT)
    exh = d.exh & (d.SR_last < ER)
    return {"1 no filter": pd.Series(True, index=d.index), "2 range out": ~rng, "3 range+exhaustion out": ~(rng | exh)}

def show(d, RT, PT, title):
    print(f"\n== {title}  (range = avg retracement >= {RT} and progress of last 2 trend waves < {PT} ATR)")
    for rr in (1, 2):
        for name, k in masks(d, RT, PT).items():
            s = stats(d, rr, k)
            print(f" 1:{rr} {name:24s} n={s['n']:5d} win {s['win']:4.1f}%  R {s['R']:+6.0f}  after spread {s['Rsp']:+6.0f}"
                  f"  max losing streak {s['streak']:2d}  max DD {s['dd']:5.0f}R  removed {s['removed']:5d}"
                  f" (winners {s['removed_win']}, {s['removed_winpct']:.1f}%)  months+ {s['months_pos']}")
            print(f"        {s['mon']}")

print("signals with features:", len(R), "Jan-Aug", len(IS), "Sep-Nov", len(OOS))
print("\n== Jan-Aug win rate by speed ratio (trend-wave speed / counter-wave speed, last 2 each)")
b = pd.cut(IS.SR, [0, 0.5, 0.77, 1.3, 2, 99])
print(IS.groupby(b, observed=True).agg(n=("r1", "size"), win=("r1", lambda x: 100 * (x > 0).mean()), R1=("r1", "sum")).round(1))
print("\n== Jan-Aug by average retracement")
print(IS.groupby(pd.cut(IS.retr, [0, .5, .7, .8, .9, 1.1, 99]), observed=True).agg(n=("r1", "size"), win=("r1", lambda x: 100 * (x > 0).mean()), R1=("r1", "sum")).round(1))
print("\n== Jan-Aug by progress of the last 2 trend waves (ATR)")
print(IS.groupby(pd.cut(IS.prog2, [-99, -1, 0, .5, 1, 2, 99]), observed=True).agg(n=("r1", "size"), win=("r1", lambda x: 100 * (x > 0).mean()), R1=("r1", "sum")).round(1))
print("\n== Jan-Aug exhaustion (trend waves slowing + counter waves speeding up, last counter faster)")
print(IS.groupby(IS.exh & (IS.SR_last < 1)).agg(n=("r1", "size"), win=("r1", lambda x: 100 * (x > 0).mean()), R1=("r1", "sum")).round(1))

# losing streaks: share of signals inside a streak of >= 3 losses that are tagged range
r = IS.r1.values; ins = np.zeros(len(r), bool); j = 0
while j < len(r):
    if r[j] < 0:
        e = j
        while e < len(r) and r[e] < 0: e += 1
        if e - j >= 3: ins[j:e] = True
        j = e
    else: j += 1
rng = ((IS.retr >= 0.8) & (IS.prog2 < 0.5)).values
print(f"\nJan-Aug: signals inside losing streaks of 3+: {ins.sum()}; tagged range there {100*rng[ins].mean():.0f}% vs {100*rng[~ins].mean():.0f}% elsewhere")

grid = []
for RT in (0.6, 0.7, 0.8, 0.9):
    for PT in (0.0, 0.5, 1.0):
        k = masks(IS, RT, PT)["2 range out"]; s = stats(IS, 1, k)
        rem = IS[~k]
        grid.append((RT, PT, len(rem), (rem.r1 > 0).mean() * 100, rem.r1.sum(), s["R"]))
print("\n== Jan-Aug grid (removed signals: how many, their win %, their R)")
for g in grid: print(f" retr>={g[0]} prog<{g[1]}: removed {g[2]:5d}  win {g[3]:4.1f}%  their R {g[4]:+5.0f}  kept R {g[5]:+5.0f}")
best = min(grid, key=lambda g: g[4] / max(g[2], 1) if g[2] >= 200 else 9)
print("chosen on Jan-Aug (worst R per removed signal, at least 200 removed):", best[:2])
show(IS, best[0], best[1], "Jan-Aug (parameters chosen here)")
show(OOS, best[0], best[1], "Sep-Nov UNTOUCHED check")
show(OOS, 0.8, 0.5, "Sep-Nov with the user's first guess (0.8 / 0.5)")
