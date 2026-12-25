import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Goldbot")
from bot.data import get_closed_candles
from bot.phases import spikes
from bot.gap import find_gap, pip, _r
from bot.config import session_of
TZ = "Asia/Tehran"
def swing(h, l, k, d, E, pp):
    x = l if d > 0 else -h; e = E if d > 0 else -E
    for j in range(k - 2, max(1, k - 1000), -1):
        if x[j] < x[j - 1] and x[j] < x[j + 1] and x[j] < e:
            return l[j] - pp if d > 0 else h[j] + pp
    return None
res = []
for sym in sys.argv[1:] or ("XAUUSD", "US30", "NAS100"):
    m1 = get_closed_candles(sym, 8000, 100, interval="1", timeout=90)
    pp = pip(sym)
    m5 = m1.resample("5min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    o5, h5, l5, c5 = (m5[k].values for k in ("Open", "High", "Low", "Close"))
    # hindsight spikes (whole data) + live: at each M5 close k, spikes() on bars ≤ k; last spike ending at k = live
    S_all = spikes(o5, h5, l5, c5)
    live = {}                     # M5 index of the known bar → (side, start index)
    for k in range(40, len(m5)):
        a = max(0, k - 300)
        sp = spikes(o5[a:k + 1], h5[a:k + 1], l5[a:k + 1], c5[a:k + 1])
        if sp and sp[-1]["e"] + a == k:
            live[k] = (sp[-1]["side"], sp[-1]["s"] + a)
    t5 = m5.index
    win_h = []                    # (start time, end time, side) hindsight: during the spike bars
    for z in S_all:
        win_h.append((t5[z["s"]], t5[z["e"]] + pd.Timedelta(minutes=5), z["side"]))
    win_l = []                    # live: from the close of a bar known to be in a spike, for the next M5 bar
    for k, (sd, s0) in live.items():
        win_l.append((t5[k] + pd.Timedelta(minutes=5), t5[k] + pd.Timedelta(minutes=10), sd))
    o, h, l, c = (m1[k].values for k in ("Open", "High", "Low", "Close")); t = m1.index; n = len(c)
    def run(wins, name):
        for i in range(3, n - 1):
            s, _ = find_gap(o, h, l, c, i)
            if s == 0: continue
            tc = t[i] + pd.Timedelta(minutes=1)          # candle 3 close
            if not any(a <= tc <= b and sd == s for a, b, sd in wins):
                if not any(a <= t[i] < b and sd == s for a, b, sd in wins): continue
            if session_of(t[i]) == "Off": continue
            for k in range(i + 1, min(n, i + 31)):
                if s < 0 and h[k] >= h[k - 1] + pp - 1e-9: E = _r(h[k - 1] + pp); break
                if s > 0 and l[k] <= l[k - 1] - pp + 1e-9: E = _r(l[k - 1] - pp); break
            else: continue
            S = swing(h, l, k, s, E, pp)
            if S is None: continue
            R = abs(E - S)
            out = {}
            for rr in (1, 2):
                tp = E + s * rr * R; r = None
                for m in range(k, min(n, k + 1440)):
                    if (l[m] <= S if s > 0 else h[m] >= S): r = -1; break
                    if m > k and (h[m] >= tp if s > 0 else l[m] <= tp): r = rr; break
                out[rr] = r
            res.append(dict(sym=sym, v=name, t=t[k], side=s, risk=R, r1=out[1], r2=out[2]))
    run(win_h, "hindsight (gap inside the spike)"); run(win_l, "live (after the spike is known)")
    print(sym, "M1 from", t[0].tz_convert(TZ), "spikes", len(S_all), "live spike bars", len(live), flush=True)
X = pd.DataFrame(res).drop_duplicates(["sym", "v", "t", "side"])
for (sym, v), g in X.groupby(["sym", "v"]):
    for rr, col in ((1, "r1"), (2, "r2")):
        x = g[col].dropna()
        print(f"{sym:7} {v:34} 1:{rr} n={len(x):3} win {100*(x>0).mean():4.0f}%  R {x.sum():+5.0f}  med stop {g.risk.median():.2f}")
X.to_pickle("/tmp/claude-0/s/707671877037/scratchpad/spk/X.pkl")
