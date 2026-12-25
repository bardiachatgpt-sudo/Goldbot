import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Goldbot")
from bot.data import get_closed_candles
from bot.ote_alerts import scan
from bot.gap import pip
from bot.config import session_of
TZ = "Asia/Tehran"
WEEKS = [("2026-11-30", "2026-12-05"), ("2026-12-07", "2026-12-12"), ("2026-12-14", "2026-12-19"), ("2026-12-21", "2026-12-26")]

def m15_struct(X):
    """user's M15 structure (struct_gap.py): side + phase known at each M15 close."""
    n = len(X); ev = []
    def co(s):
        return (X.High.values, X.Low.values, X.Close.values) if s > 0 else (-X.Low.values, -X.High.values, -X.Close.values)
    side, pos = 1, int(np.argmin(X.Low.values[:20])); guard = 0
    while pos < n - 5:
        h, l, c = co(side)
        last, cmp, ph, ext, b, flip = None, pos, "main", None, None, None
        for i in range(pos + 1, n):
            if i > guard and last is None and c[i] < l[pos]: flip = i; break
            if i > guard and last is not None and l[i] < l[last]: b = i; break
            if h[i] <= h[cmp] and l[i] >= l[cmp]: cmp = i; continue
            if ph == "main":
                if l[i] < l[cmp]: ph, ext = "pb", i
            else:
                if l[i] < l[ext]: ext = i
                elif l[i] > l[cmp]: last = ext; ph = "main"
            cmp = i
        if flip is not None:
            top = pos + int(np.argmax(h[pos:flip + 1])); side = -side; pos = top; guard = flip; ev.append((flip, side, "main")); continue
        if b is None: break
        ev.append((b, side, "corr"))
        v0 = pos + int(np.argmax(h[pos:b + 1])); lev = h[v0]; brk = rev = None
        for k in range(b, n):
            if c[k] > lev: brk = k; break
            if c[k] < l[pos]: rev = k; break
            if h[k] > lev: lev = h[k]
        if brk is not None: ev.append((brk, side, "main")); pos = v0 + int(np.argmin(l[v0:brk + 1])); guard = brk; continue
        if rev is not None: side = -side; ev.append((rev, side, "main")); pos = v0; guard = rev; continue
        break
    sd = np.zeros(n, int); ph = np.array([""] * n, dtype=object); cur = (0, ""); evd = {k: (s, p) for k, s, p in ev}
    for k in range(n):
        if k in evd: cur = evd[k]
        sd[k], ph[k] = cur
    return pd.DataFrame({"side": sd, "ph": ph}, index=X.index + pd.Timedelta(minutes=15))   # known at close

def trades(sig, tf, lo):
    """fill = the signal bar (closed bar touching the level); exits on lower bars `lo`; in the fill bar only SL counts
    (the fill bar is the signal-TF bar; lower bars inside it after the touch are checked); a bar touching both = SL."""
    out = []
    lt = lo.index; H = lo.High.values; L = lo.Low.values
    for s in sig:
        d = s["side"]; t0 = s["last"] + pd.Timedelta(minutes=tf); t1 = t0 + pd.Timedelta(minutes=tf)
        a = lt.searchsorted(t0); b = lt.searchsorted(t1)
        f = next((m for m in range(a, b) if (L[m] <= s["entry"] if d > 0 else H[m] >= s["entry"])), None)
        if f is None: continue
        E, S = s["entry"], s["sl"]; R = abs(E - S)
        res = {}
        for rr in (1, 2):
            tp = E + d * rr * R; r = None
            for m in range(f, min(len(lt), f + 4000)):
                sl = L[m] <= S if d > 0 else H[m] >= S
                hit = H[m] >= tp if d > 0 else L[m] <= tp
                if sl: r = -1; break
                if hit and m > f: r = rr; break
            res[rr] = r
        # half at 1R, rest at break-even → 2R
        p = None
        if res[1] == -1: p = -1.0
        elif res[1] == 1:
            tp1 = E + d * R; m1 = next(m for m in range(f + 1, len(lt)) if (H[m] >= tp1 if d > 0 else L[m] <= tp1))
            tp2 = E + d * 2 * R
            for m in range(m1, min(len(lt), m1 + 4000)):
                be = (L[m] <= E if d > 0 else H[m] >= E) and m > m1
                hit = H[m] >= tp2 if d > 0 else L[m] <= tp2
                if be: p = 0.5; break
                if hit: p = 1.5; break
        out.append(dict(t=lt[f], d=d, r1=res[1], r2=res[2], rp=p))
    return pd.DataFrame(out)

rows = []
for sym in ("XAUUSD", "US30", "NAS100"):
    m15 = get_closed_candles(sym, 2500, 50, interval="15", timeout=60)
    m5 = get_closed_candles(sym, 5000, 50, interval="5", timeout=60)
    st = m15_struct(m15)
    pp = pip(sym)
    _, _, f15 = scan(m15, pip=pp)
    _, _, f5 = scan(m5, pip=pp)
    T15 = trades(f15, 15, m5)
    T5 = trades(f5, 5, m5)
    k = st.index.searchsorted(T5.t, side="right") - 1
    T5["ms"] = np.where(k >= 0, st.side.values[np.clip(k, 0, None)], 0)
    T5["mp"] = np.where(k >= 0, st.ph.values[np.clip(k, 0, None)], "")
    variants = {"A OTE M15": T15, "B OTE M5 all": T5,
                "C OTE M5 with M15 trend": T5[T5.ms == T5.d],
                "D OTE M5 with M15 trend, M15 in correction": T5[(T5.ms == T5.d) & (T5.mp == "corr")]}
    for name, T in variants.items():
        for a, b in WEEKS:
            A = pd.Timestamp(a, tz=TZ).tz_convert("UTC"); B = pd.Timestamp(b, tz=TZ).tz_convert("UTC")
            w = T[(T.t >= A) & (T.t < B)]
            w = w[[session_of(x) != "Off" for x in w.t]] if len(w) else w
            rows.append(dict(sym=sym, v=name, week=a, n=len(w),
                             win1=(w.r1 == 1).mean() if len(w) else np.nan,
                             R1=w.r1.dropna().sum(), R2=w.r2.dropna().sum(), Rp=w.rp.dropna().sum()))
R = pd.DataFrame(rows)
pickle.dump(R, open("/tmp/claude-0/s/707671877037/scratchpad/ote4w/R.pkl", "wb"))
pd.set_option("display.width", 200)
for sym in R.sym.unique():
    print("\n", sym)
    x = R[R.sym == sym]
    print(x.pivot_table(index="v", columns="week", values=["n", "R1", "R2"], aggfunc="sum").round(1).to_string())
    print(x.groupby("v")[["n", "R1", "R2", "Rp"]].sum().round(1).to_string())
