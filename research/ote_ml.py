"""OTE + machine learning (user 6 Dec: "do whatever is needed to improve it").
Step 1: build one row per filled OTE trade (signals M5 / M15 / H1, strict fill, rules of ote2.py) with features known
AT THE FILL and outcomes (1R, 2R, max favourable before the stop). Saved to scratchpad pickle for ote_ml2.py."""
import sys
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
o2 = open("/home/user/Goldbot/research/ote2.py").read(); exec(o2[:o2.index("def signals")])
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ote_rows.pkl"

def signals(tf):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
    off = np.array([session_of(z) == "Off" for z in x.index]); out = []
    for d in (1, -1):
        o, h, l, c = (x.o.values, x.h.values, x.l.values, x.c.values) if d > 0 else (-x.o.values, -x.l.values, -x.h.values, -x.c.values)
        n = len(c); fh = None; pend = None
        for k in range(2, n):
            if pend is not None:
                L0, H, k0, li, fhv = pend; lvl = H - .705 * (H - L0)
                if l[k] < L0 or k - k0 > 48: pend = None
                elif l[k] <= lvl and not off[k]:
                    hi_i = li + int(np.argmax(h[li:k]))            # bar of the leg high
                    out.append(dict(t0=x.index[k], tf=tf, d=d, lvl=lvl, L0=L0, H=H, leg_bars=hi_i - li + 1,
                                    pull_bars=k - hi_i, wait_bars=k - k0, mss_over=(c[k0] - fhv) / max(H - L0, 1e-9),
                                    leg_body=float(np.mean(np.abs(c[li:hi_i + 1] - o[li:hi_i + 1]) / np.maximum(h[li:hi_i + 1] - l[li:hi_i + 1], 1e-9)))))
                    pend = None
                else: pend = (L0, max(H, h[k]), k0, li, fhv)
            j = k - 1
            if h[j] > h[j - 1] and h[j] > h[k]: fh = j
            if fh is not None and c[k] > h[fh] and pend is None:
                li = fh + int(np.argmin(l[fh:k + 1])); pend = (l[li], h[k], k, li, h[fh]); fh = None
    return out

# M1 helper series (past-only)
tr1 = pd.Series(np.maximum(mh, np.r_[mc[0], mc[:-1]]) - np.minimum(ml, np.r_[mc[0], mc[:-1]]))
atr60 = tr1.rolling(60).mean().values; atr5 = tr1.rolling(5).mean().values; atr1440 = tr1.rolling(1440).mean().values
cs = pd.Series(mc)
dk = pd.Series(pd.to_datetime((mi.tz_convert("America/New_York") + pd.Timedelta(hours=7)).date))
dhi = pd.Series(mh).groupby(dk.values).cummax().values; dlo = pd.Series(ml).groupby(dk.values).cummin().values

rows = []
for tf in (5, 15, 60):
    for s in signals(tf):
        a = mi.searchsorted(s["t0"]); e = a + tf; d = s["d"]
        o_, h_, l_ = (mo, mh, ml) if d > 0 else (-mo, -ml, -mh)
        f = next((m for m in range(a, min(e, NM)) if l_[m] <= s["lvl"] - .10), None)
        if f is None or f < 1500: continue
        E, S = s["lvl"], s["L0"] - PP; risk = E - S
        if risk <= 0: continue
        res = {}; mfe = 0.0; x1 = None
        if l_[f] <= S: res = {1: -1.0, 2: -1.0}; x1 = f
        else:
            for m in range(f + 1, min(NM, f + 4 * 1440)):
                if l_[m] <= S:
                    for rr in (1, 2): res.setdefault(rr, -1.0)
                    x1 = x1 or m; break
                mfe = max(mfe, (h_[m] - E) / risk)
                for rr in (1, 2):
                    if rr not in res and h_[m] >= E + rr * risk: res[rr] = float(rr); x1 = x1 or (m if rr == 1 else x1)
                if 2 in res: break
        if 1 not in res or 2 not in res: continue
        p = f - 1                                                  # last fully closed M1 bar before the fill bar
        D = d * 1.0
        r = dict(t=mi[f], tx=mi[x1], tf=tf, d=d, risk=risk, R1=res[1] - msp[f] / risk, R2=res[2] - 2 * 0 - msp[f] / risk,
                 raw1=res[1], raw2=res[2], mfe=min(mfe, 5),
                 f_risk_atr=risk / atr60[p], f_risk_d=risk, f_leg_atr=(s["H"] - s["L0"]) / (atr60[p] * np.sqrt(tf)),
                 f_leg_bars=s["leg_bars"], f_pull_bars=s["pull_bars"], f_wait=s["wait_bars"], f_mss_over=s["mss_over"],
                 f_leg_body=s["leg_body"], f_volr=atr5[p] / atr60[p], f_vol_day=atr60[p] / atr1440[p], f_atr60=atr60[p],
                 f_sp_risk=msp[f] / risk,
                 f_mom60=D * (mc[p] - mc[p - 60]) / atr60[p], f_mom240=D * (mc[p] - mc[p - 240]) / atr60[p],
                 f_mom1440=D * (mc[p] - mc[p - 1440]) / atr1440[p] / 38,
                 f_daypos=((mc[p] - dlo[p]) / max(dhi[p] - dlo[p], 1e-9)) if d > 0 else ((dhi[p] - mc[p]) / max(dhi[p] - dlo[p], 1e-9)),
                 f_dayrng=(dhi[p] - dlo[p]) / atr1440[p],
                 f_hour=mi[f].tz_convert("Asia/Tehran").hour, f_min30=mi[f].tz_convert("Asia/Tehran").minute % 30,
                 f_dow=mi[f].tz_convert("Asia/Tehran").dayofweek, f_side=d)
        rows.append(r)
R = pd.DataFrame(rows).sort_values("t").reset_index(drop=True)
R.to_pickle(OUT); print(len(R), R.groupby("tf").R1.agg(["count", "sum", "mean"]))
