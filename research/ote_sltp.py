import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Goldbot")
from bot.ote_alerts import scan
from bot.config import session_of
SRC = sys.argv[1] if len(sys.argv) > 1 else "gold"
if SRC == "gold":
    df = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
    t = pd.to_datetime(df.DATE + " " + df.TIME)
    ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
    lo = df.rename(columns={"OPEN": "Open", "HIGH": "High", "LOW": "Low", "CLOSE": "Close"})
    SPR = df.SPREAD.values * .01; PIP = .01
    m15 = lo.resample("15min", label="left", closed="left").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
else:
    from bot.data import get_closed_candles
    from bot.gap import pip
    m15 = get_closed_candles(SRC, 6000, 50, interval="15", timeout=90); lo = get_closed_candles(SRC, 6000, 50, interval="5", timeout=90)
    m15 = m15[m15.index >= lo.index[0]]; SPR = np.zeros(len(lo)); PIP = pip(SRC)
_, _, f = scan(m15, pip=PIP)
lt = lo.index; H = lo.High.values; L = lo.Low.values; N = len(lt)
TFM = 15
sig = []
for s in f:
    d = s["side"]; t0 = s["last"] + pd.Timedelta(minutes=TFM)
    a = lt.searchsorted(t0); b = lt.searchsorted(t0 + pd.Timedelta(minutes=TFM))
    E = s["entry"]
    fi = next((m for m in range(a, b) if (L[m] <= E if d > 0 else H[m] >= E)), None)
    if fi is None or session_of(lt[fi]) == "Off": continue
    sig.append((fi, d, E, s["leg_low"], s["leg_high"]))
print(SRC, "signals", len(sig), lt[0], lt[-1])
HOR = 4320 if SRC == "gold" else 864
def sim(fi, d, E, S, tp, be=None):
    """d-normalised: buy coords. be = R level after which SL → entry."""
    h = d * (H[fi:fi + HOR] if d > 0 else L[fi:fi + HOR]); l = d * (L[fi:fi + HOR] if d > 0 else H[fi:fi + HOR])
    e, s_, t_ = d * E, d * S, d * tp
    R = e - s_
    slh = l <= s_; tph = h >= t_; tph[0] = False
    i_sl = slh.argmax() if slh.any() else HOR; i_tp = tph.argmax() if tph.any() else HOR
    if be is not None:
        beh = h >= e + be * R; beh[0] = False
        i_be = beh.argmax() if beh.any() else HOR
        if i_be < i_sl and i_be < i_tp:
            sl2 = l[i_be + 1:] <= e; i2 = (sl2.argmax() + i_be + 1) if sl2.any() else HOR
            if i2 < i_tp: return 0.0
    if i_sl <= i_tp and i_sl < HOR: return -1.0
    if i_tp < HOR: return (t_ - e) / R
    return None
rows = []
for fi, d, E, LL, LH in sig:
    leg = abs(LH - LL); cost = SPR[fi]
    for sname, S in (("leg low (now)", LL - d * PIP), ("fib 79%", LH - d * .79 * leg), ("fib 88.6%", LH - d * .886 * leg),
                     ("leg low +10% leg", LL - d * .10 * leg), ("leg low +25% leg", LL - d * .25 * leg)):
        R = abs(E - S)
        if R <= 0: continue
        tps = [(f"{m}R", E + d * m * R) for m in (0.5, 0.75, 1, 1.5, 2, 3)]
        tps += [("leg high", LH), ("fib -27%", LH + d * .27 * leg), ("fib -62%", LH + d * .62 * leg)]
        for tname, tp in tps:
            if d * (tp - E) <= 0: continue
            for bname, be in (("", None), (" +BE@1R", 1.0)):
                if be and d * (tp - E) <= R: continue
                r = sim(fi, d, E, S, tp, be)
                if r is None: continue
                rows.append(dict(t=lt[fi], sl=sname, tp=tname + bname, R=r - cost / R, win=r > 0))
X = pd.DataFrame(rows); X["half"] = np.where(X.t < X.t.min() + (X.t.max() - X.t.min()) / 2, "H1", "H2")
X["mo"] = X.t.dt.strftime("%y%m")
def acct(g):
    b = 1000.
    for v in g.sort_values("t").R: b *= 1 + .005 * v
    return b
out = X.groupby(["sl", "tp"]).apply(lambda g: pd.Series(dict(n=len(g), win=100 * g.win.mean(), R=g.R.sum(), avg=g.R.mean(),
        H1=g[g.half == "H1"].R.sum(), H2=g[g.half == "H2"].R.sum(),
        mplus=(g.groupby("mo").R.sum() > 0).sum(), nm=g.mo.nunique(), acct=acct(g)))).reset_index()
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(out.sort_values("acct", ascending=False).round(2).head(25).to_string(index=False))
print(out[out.sl == "leg low (now)"].round(2).to_string(index=False))
out.to_pickle(f"sltp_{SRC}.pkl")
