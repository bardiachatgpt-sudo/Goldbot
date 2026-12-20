"""Pairs trading DOW (US30) vs NASDAQ (NAS100) — user 20 Dec, idea from the Peng Liu book (ch. 8).
Data: TradingView OANDA:US30USD / OANDA:NAS100USD, H1 (~1 year), M15 (~11 weeks), M5 (~4 weeks), pickled by the
scratchpad fetcher. Past-only: hedge ratio beta = rolling OLS of log(DOW) on log(NAS) over W bars, spread =
log(DOW) - beta*log(NAS), z = (spread - rolling mean) / rolling std over W bars (all up to bar i).
z > +E: short DOW, long beta x NAS (z < -E mirror), at the close of bar i; exit when z crosses 0, stop |z| > 4, or
after W bars. P&L in % of the DOW-leg notional; cost = one spread per leg per round trip (US30 2.5 pts, NAS100 1.5
pts, OANDA-like). Default chosen BEFORE looking: W 100, E 2.
Usage: python research/pairs.py <pickle>"""
import sys, numpy as np, pandas as pd
P = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/707671877037/scratchpad/pairs_data.pkl")
SP = {"US30": 2.5, "NAS": 1.5}


def frame(iv):
    a = P[("OANDA:US30USD", iv)].Close.rename("d"); b = P[("OANDA:NAS100USD", iv)].Close.rename("n")
    return pd.concat([a, b], axis=1).dropna()


def run(df, W, E, stop=4.0):
    ld, ln = np.log(df.d.values), np.log(df.n.values)
    x, y = pd.Series(ln), pd.Series(ld)
    beta = (x.rolling(W).cov(y) / x.rolling(W).var()).values
    spr = ld - beta * ln
    s = pd.Series(spr)
    # z of today's spread vs the past W spreads computed with today's beta (consistent hedge ratio)
    z = np.full(len(df), np.nan)
    for i in range(2 * W, len(df)):
        past = ld[i - W + 1:i + 1] - beta[i] * ln[i - W + 1:i + 1]
        z[i] = (past[-1] - past.mean()) / past.std()
    tr = []; i = 2 * W; n = len(df)
    while i < n - 1:
        if np.isnan(z[i]) or abs(z[i]) < E: i += 1; continue
        side = -1 if z[i] > 0 else 1                 # +1 = long spread (long DOW, short NAS)
        b = beta[i]; j = i + 1
        while j < n - 1:
            zj = (ld[j] - b * ln[j] - (ld[j - W + 1:j + 1] - b * ln[j - W + 1:j + 1]).mean()) / \
                 (ld[j - W + 1:j + 1] - b * ln[j - W + 1:j + 1]).std()
            if (side < 0 and zj <= 0) or (side > 0 and zj >= 0) or abs(zj) > stop or j - i >= W: break
            j += 1
        gross = side * ((ld[j] - ld[i]) - b * (ln[j] - ln[i])) * 100
        cost = (SP["US30"] / df.d.values[i] + b * SP["NAS"] / df.n.values[i]) * 100
        tr.append(dict(t=df.index[i], out=df.index[j], side=side, beta=b, bars=j - i, gross=gross, net=gross - cost))
        i = j + 1
    return pd.DataFrame(tr)


def rep(name, X, weeks):
    if X.empty: print(f"{name}: no trades"); return
    eq = X.net.cumsum(); dd = (eq.cummax() - eq).max(); m = X.t.dt.strftime("%m")
    mo = X.net.groupby(m).sum()
    t = X.net.mean() / X.net.std() * np.sqrt(len(X)) if len(X) > 1 else 0
    print(f"{name}: {len(X)} trades ({len(X) / weeks:.1f}/wk) win {100 * (X.net > 0).mean():.0f}%  gross {X.gross.sum():+.2f}%  "
          f"NET {X.net.sum():+.2f}% (avg {X.net.mean():+.3f}%, t {t:.1f})  maxDD {dd:.2f}%  months+ {(mo > 0).sum()}/{len(mo)}  "
          f"avg hold {X.bars.mean():.0f} bars  beta {X.beta.median():.2f}")


if __name__ == "__main__":
    from statsmodels.tsa.stattools import adfuller
    for iv, weeks in (("60", 50), ("15", 11), ("5", 4)):
        df = frame(iv)
        ld, ln = np.log(df.d), np.log(df.n)
        b = np.polyfit(ln, ld, 1)[0]
        print(f"\n=== {iv} min: {len(df)} bars {df.index[0]:%d %b} → {df.index[-1]:%d %b}; corr of returns "
              f"{np.corrcoef(np.diff(ld), np.diff(ln))[0, 1]:.2f}; whole-sample ADF p of spread {adfuller(ld - b * ln)[1]:.2f}")
        for W in (50, 100, 200):
            for E in (1.5, 2.0, 2.5):
                X = run(df, W, E)
                rep(f"  W{W:>3} E{E}{' *default' if (W, E) == (100, 2.0) else ''}", X, weeks)
                if iv == "60" and (W, E) == (100, 2.0) and len(X):
                    h = X.t < X.t.iloc[0] + (X.t.iloc[-1] - X.t.iloc[0]) / 2
                    print(f"      halves: first {X.net[h].sum():+.2f}%  second {X.net[~h].sum():+.2f}%")
