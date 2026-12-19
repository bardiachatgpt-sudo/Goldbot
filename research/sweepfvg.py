"""Sweep into an HTF FVG, trend continuation (user's X post 19 Dec, Stephen Cooper picture).
Sell (buy = mirror): bearish FVG left on the drop (C1 low > C3 high) -> price ranges below it, leaving swing highs
(liquidity, 2-bar fractals, formed after the FVG, still untaken) -> BOS = a close below a swing low formed after the
FVG -> price rallies, the FIRST candle that reaches the FVG (high >= FVG bottom) also takes the liquidity and closes
back below it (variant 'loose': closes below the FVG top) -> sell at the next open (bid), SL = that candle's high +
1 pipette ("above the deepest wick"), TP 1R / 2R / 3R. FVG max age LOOK bars. No Off session. Exits on M1 with the
broker spread (sell exits at ask), candle hitting SL and TP = SL, cap 1 day. Every signal counted (overlaps allowed).
Usage: python research/sweepfvg.py            (M5, M15, M1 · bos/nobos · strict/loose)
"""
import sys
sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd
from bot.config import session_of
G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"; PP = .01; LOOK = 150; CAP = 1440
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
df = df.rename(columns={"OPEN": "o", "HIGH": "h", "LOW": "l", "CLOSE": "c", "SPREAD": "sp"})[["o", "h", "l", "c", "sp"]]
df["sp"] *= PP
agg = {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "last"}
mo, mh, ml, msp = (df[k].values for k in ("o", "h", "l", "sp")); mi = df.index


def detect(h, l, c, bos, loose):
    """short setups in these coords -> list of (sweep bar s, SL level)"""
    n = len(c); out = []
    swh = np.zeros(n, bool); swl = np.zeros(n, bool)
    swh[2:-2] = (h[2:-2] > h[1:-3]) & (h[2:-2] > h[:-4]) & (h[2:-2] > h[3:-1]) & (h[2:-2] > h[4:])
    swl[2:-2] = (l[2:-2] < l[1:-3]) & (l[2:-2] < l[:-4]) & (l[2:-2] < l[3:-1]) & (l[2:-2] < l[4:])
    for k in range(2, n - 1):
        if not l[k - 2] > h[k]: continue
        bot, top = h[k], l[k - 2]
        end = min(n, k + LOOK)
        rel = np.nonzero(h[k + 1:end] >= bot)[0]
        if not len(rel): continue
        s = k + 1 + rel[0]
        if c[s] >= top: continue                                    # closed above the whole FVG
        liq = None
        for j in range(k + 1, s - 2):                               # untaken swing highs below the FVG
            if swh[j] and h[j] < bot and (j + 1 >= s or h[j + 1:s].max() <= h[j]):
                liq = h[j] if liq is None else max(liq, h[j])
        if liq is None: continue
        if not loose and c[s] >= liq: continue
        if bos:
            ok = False
            for m in range(k + 1, s - 2):
                if swl[m] and c[m + 3:s].size and c[m + 3:s].min() < l[m]: ok = True; break
            if not ok: continue
        out.append((s, h[s] + PP))
    return out


def run(tf, bos, loose):
    x = df.resample(f"{tf}min", label="left", closed="left").agg(agg).dropna()
    xi = x.index; rows = []
    for d in (-1, 1):
        h, l, c = (x.h.values, x.l.values, x.c.values) if d < 0 else (-x.l.values, -x.h.values, -x.c.values)
        for s, slv in detect(h, l, c, bos, loose):
            if session_of(xi[s]) == "Off": continue
            k = mi.searchsorted(xi[s] + pd.Timedelta(minutes=tf))
            if k >= len(mi) - 2: continue
            sl = slv if d < 0 else -slv
            e = mo[k] if d < 0 else mo[k] + msp[k]
            risk = (sl - e) if d < 0 else (e - sl)
            if risk <= 0: continue
            b = slice(k, min(len(mi), k + CAP))
            if d < 0: loss = mh[b] + msp[b] >= sl
            else: loss = ml[b] <= sl
            res = {"t": xi[s], "d": d, "risk": risk}
            fl = np.argmax(loss) if loss.any() else 10 ** 9
            for R in (1, 2, 3):
                tp = e - R * risk if d < 0 else e + R * risk
                win = (ml[b] + msp[b] <= tp) if d < 0 else (mh[b] >= tp)
                fw = np.argmax(win) if win.any() else 10 ** 9
                if fl == 10 ** 9 and fw == 10 ** 9:
                    j = b.stop - 1; px = mo[j] + msp[j] if d < 0 else mo[j]
                    res[R] = ((e - px) if d < 0 else (px - e)) / risk
                else:
                    res[R] = float(R) if fw < fl else -1.0
            rows.append(res)
    return pd.DataFrame(rows)


def rep(name, X):
    if X.empty: print(name, "no trades"); return
    wk = 46
    print(f"\n== {name}: {len(X)} trades ({len(X) / wk:.1f}/week), median stop ${X.risk.median():.2f}, "
          f"buys {int((X.d > 0).sum())} sells {int((X.d < 0).sum())}")
    X = X.sort_values("t"); m = X.t.dt.strftime("%m")
    for R in (1, 2, 3):
        r = X[R]; eq = r.cumsum(); dd = (eq.cummax() - eq).max(); mo_ = r.groupby(m).sum()
        print(f"   {R}R: win {100 * (r > 0).mean():.0f}%  R {r.sum():+.1f} (avg {r.mean():+.3f})  maxDD {dd:.1f}  "
              f"months+ {(mo_ > 0).sum()}/{len(mo_)}  H1 {r[X.t < '2026-06-01'].sum():+.1f} H2 {r[X.t >= '2026-06-01'].sum():+.1f}"
              f"  buys {r[X.d > 0].sum():+.1f} sells {r[X.d < 0].sum():+.1f}")


if __name__ == "__main__":
    tfs = [int(a) for a in sys.argv[1:]] or [5, 15, 1]
    for tf in tfs:
        for bos in (True, False):
            for loose in (False, True):
                X = run(tf, bos, loose)
                X.to_pickle(f"/tmp/claude-0/s/707671877037/scratchpad/sweepfvg_{tf}_{int(bos)}{int(loose)}.pkl")
                rep(f"M{tf} {'BOS' if bos else 'noBOS'} {'loose' if loose else 'strict'}", X)
