"""Breakout patterns with ML / a neural net (user 20 Dec: "I want its breakout patterns", after the NN research plan).
Event = first M1 close beyond a live ATR-box range (bot/ranges.py rules, past-only: box ends at the previous candle).
Trade from the breakout close (spread from the CSV): BREAKOUT trade = with the break, SL = box middle, TP 1:1;
FADE = the mirror (against the break, SL/TP at the same distance). First touch within 240 M1 bars (two-sided bar =
loss). Label "holds" = breakout TP before the box middle. Features past-only, aligned to the break direction.
Models: logistic, LightGBM, MLP (neural net, 30-bar window + features). Walk-forward by month (train all earlier
months, purge 1 day), holdout Oct–Nov trained once on Jan–Sep. No Off session."""
import sys, warnings
sys.path.insert(0, "/home/user/Goldbot")
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from bot.config import session_of
from bot import ranges as R

G = "/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz"
df = pd.read_csv(G, sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
o, h, l, c, v = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE", "TICKVOL"))
sp = df.SPREAD.values * .01
idx = df.index; N = len(c)
atr = R._atr(h, l, c)

# --- longest window L ending at i with range <= K*ATR(i): binary search on sparse tables
LOG = 9
mx = [h.copy()]; mn = [l.copy()]
for k in range(1, LOG):
    a, b = mx[-1], mn[-1]; s = 1 << (k - 1)
    mx.append(np.maximum(a, np.r_[a[s:], np.full(s, -np.inf)]))  # max over [j, j+2^k)
    mn.append(np.minimum(b, np.r_[b[s:], np.full(s, np.inf)]))
def rq(lo, hi):  # inclusive [lo, hi], arrays
    ln = hi - lo + 1; k = np.floor(np.log2(ln)).astype(int)
    MX = np.stack(mx); MN = np.stack(mn)
    a = np.maximum(MX[k, lo], MX[k, hi - (1 << k) + 1]); b = np.minimum(MN[k, lo], MN[k, hi - (1 << k) + 1])
    return a, b
I = np.arange(N)
lo_, hi_ = np.ones(N, int), np.minimum(I + 1, R.MAXLEN)
ok_atr = np.isfinite(atr)
for _ in range(9):
    mid = (lo_ + hi_ + 1) // 2
    a, b = rq(np.maximum(I - mid + 1, 0), I)
    good = (a - b <= R.K * np.nan_to_num(atr, nan=0)) & ok_atr
    lo_ = np.where(good, mid, lo_); hi_ = np.where(good, hi_, mid - 1)
L = lo_
top, bot = rq(np.maximum(I - L + 1, 0), I)

def box_ok(i):  # full ranges.py checks for the box ending at i
    return R.box_at(h, l, c, atr, i)

ev = []
last = -999
for i in range(300, N - 1):
    j = i - 1
    if L[j] < R.MINLEN or top[j] - bot[j] < R.MINH * atr[j]:
        continue
    up, dn = c[i] > top[j], c[i] < bot[j]
    if not (up or dn) or i - last < 15:
        continue
    b = box_ok(j)
    if not b:
        continue
    if session_of(idx[i]) == "Off":
        continue
    ev.append((i, 1 if up else -1, b)); last = i
print("events", len(ev))

HOR = 240
def trade(i, d, risk):
    """entry at close i (buy at ask), SL/TP at risk dollars; +1 TP / -1 SL / 0 none."""
    e = c[i] + sp[i] if d > 0 else c[i]
    for j in range(i + 1, min(i + 1 + HOR, N)):
        if d > 0:
            dnh, uph = l[j] <= e - risk, h[j] >= e + risk
        else:
            dnh, uph = h[j] + sp[j] >= e + risk, l[j] + sp[j] <= e - risk
        if dnh: return -1
        if uph: return 1
    return 0

rows, seqs = [], []
cs = pd.Series(c)
retn = {n: (c - cs.shift(n).values) for n in (5, 15, 60, 240)}
vmean = pd.Series(v).rolling(60).mean().values
atr60 = pd.Series(np.maximum(h, np.r_[c[0], c[:-1]]) - np.minimum(l, np.r_[c[0], c[:-1]])).rolling(60).mean().values
dk = pd.Series(pd.to_datetime((idx.tz_convert("America/New_York") + pd.Timedelta(hours=7)).date))
dh = pd.Series(h).groupby(dk.values).cummax().values; dl = pd.Series(l).groupby(dk.values).cummin().values
teh = idx.tz_convert("Asia/Tehran")
evt = np.array([e[0] for e in ev])
for i, d, b in ev:
    s = b["s"]; hgt = b["top"] - b["bot"]; midb = (b["top"] + b["bot"]) / 2; a = atr[i - 1]
    edge = b["top"] if d > 0 else b["bot"]
    e = c[i] + sp[i] if d > 0 else c[i]
    risk = abs(e - midb)
    lab = trade(i, d, risk); fad = trade(i, -d, risk)
    back = int(any((c[k] < b["top"]) if d > 0 else (c[k] > b["bot"]) for k in range(i + 1, min(i + 11, N))))
    rng = max(h[i] - l[i], 1e-9)
    cp = (c[i] - l[i]) / rng if d > 0 else (h[i] - c[i]) / rng
    pre = c[s] - c[max(s - 60, 0)]
    f = dict(t=idx[i], d=d, y=lab, fade=fad, back10=back, risk=risk, sp=sp[i],
             hgt_atr=hgt / a, hgt_usd=hgt, length=i - s, top_hits=len(b["top_hits"]), bot_hits=len(b["bot_hits"]),
             hits_side=len(b["top_hits"] if d > 0 else b["bot_hits"]),
             body_atr=d * (c[i] - o[i]) / a, rng_atr=rng / a, beyond=(d * (c[i] - edge)) / hgt, closepos=cp,
             vol_z=v[i] / max(vmean[i], 1), pre_trend=d * pre / a, risk_atr=risk / a, sp_r=sp[i] / risk,
             r5=d * retn[5][i] / a, r15=d * retn[15][i] / a, r60=d * retn[60][i] / a, r240=d * retn[240][i] / a,
             volr=a / atr60[i], daypos=((c[i] - dl[i]) / max(dh[i] - dl[i], 1e-9)) if d > 0 else ((dh[i] - c[i]) / max(dh[i] - dl[i], 1e-9)),
             hour=teh[i].hour + teh[i].minute / 60, dow=teh[i].dayofweek,
             prev_brk=int(((evt > i - 120) & (evt < i)).sum()))
    rows.append(f)
    w = d * np.diff(c[i - 30:i + 1]) / a
    seqs.append(w)
D = pd.DataFrame(rows); S = np.array(seqs)
D["R_brk"] = D.y.astype(float); D["R_fade"] = D.fade.astype(float)
D["m"] = D.t.dt.strftime("%Y-%m")
print(f"breakouts {len(D)} ({len(D)/ (D.t.dt.date.nunique()):.1f}/day)  closed back inside within 10 min {D.back10.mean():.0%}")
print(f"breakout trade: TP {(D.y==1).mean():.1%} SL {(D.y==-1).mean():.1%}  R {D.R_brk.sum():+.0f} (avg {D.R_brk.mean():+.3f})")
print(f"fade trade:     TP {(D.fade==1).mean():.1%} SL {(D.fade==-1).mean():.1%}  R {D.R_fade.sum():+.0f} (avg {D.R_fade.mean():+.3f})")
print("median risk $", round(D.risk.median(), 2), " spread/risk", round(D.sp_r.median(), 3))

FE = ["hgt_atr", "hgt_usd", "length", "top_hits", "bot_hits", "hits_side", "body_atr", "rng_atr", "beyond", "closepos",
      "vol_z", "pre_trend", "risk_atr", "sp_r", "r5", "r15", "r60", "r240", "volr", "daypos", "hour", "dow", "prev_brk"]
Y = (D.y == 1).astype(int).values

# --- patterns: failure (fade TP) rate by tercile, first half vs second half
H1 = D.t < pd.Timestamp("2026-06-01", tz="UTC")
print("\nPATTERNS  holds% (breakout TP) by tercile of each feature — Jan–May | Jun–Nov")
pat = []
for f_ in FE:
    q = D.loc[H1, f_].quantile([1 / 3, 2 / 3]).values
    if q[0] == q[1]:
        continue
    g = np.digitize(D[f_], q)
    a1 = [Y[(g == k) & H1.values].mean() for k in range(3)]; a2 = [Y[(g == k) & ~H1.values].mean() for k in range(3)]
    pat.append((f_, a1, a2, abs(a1[2] - a1[0]) + abs(a2[2] - a2[0]), np.sign(a1[2] - a1[0]) == np.sign(a2[2] - a2[0])))
for f_, a1, a2, sc, same in sorted(pat, key=lambda x: -x[3]):
    print(f"{f_:10s} " + " ".join(f"{x:.0%}" for x in a1) + " | " + " ".join(f"{x:.0%}" for x in a2) + ("  same" if same else "  FLIPS"))

# --- models, walk-forward
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
import lightgbm as lgb
XF = D[FE].values.astype(float); XS = np.hstack([XF, S])
def models():
    return {"logit": (LogisticRegression(C=0.1, max_iter=2000), XF),
            "lgbm": (lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=15, min_child_samples=50,
                                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, verbose=-1), XF),
            "mlp": (MLPClassifier(hidden_layer_sizes=(32, 16), alpha=1e-2, early_stopping=True, validation_fraction=0.2,
                                  n_iter_no_change=5, max_iter=100, random_state=0), XS)}
months = sorted(D.m.unique())
def fit_pred(tr, te, name):
    out = []
    for seed in range(3 if name == "mlp" else 1):
        mdl, X = models()[name]
        if name == "mlp": mdl.set_params(random_state=seed)
        sc = StandardScaler().fit(X[tr]); mdl.fit(sc.transform(X[tr]), Y[tr])
        out.append((mdl.predict_proba(sc.transform(X[te]))[:, 1], mdl.predict_proba(sc.transform(X[tr]))[:, 1]))
    return np.mean([a for a, _ in out], 0), np.mean([b for _, b in out], 0)

def run(test_months, label):
    print(f"\n=== {label} ===")
    for name in ("logit", "lgbm", "mlp"):
        P = np.full(len(D), np.nan); cut = {}
        for tm in test_months:
            ts = pd.Timestamp(tm + "-01", tz="UTC")
            tr = (D.t < ts - pd.Timedelta(days=1)).values; te = (D.m == tm).values
            if label.startswith("HOLDOUT"):
                tr = (D.t < pd.Timestamp("2026-09-30", tz="UTC")).values
            p, ptr = fit_pred(tr, te, name); P[te] = p
            cut[tm] = np.quantile(ptr, [0.2, 0.8])
        te = ~np.isnan(P)
        auc = roc_auc_score(Y[te], P[te])
        hi = np.zeros(len(D), bool); lo = np.zeros(len(D), bool)
        for tm in test_months:
            mm = (D.m == tm).values
            hi |= mm & (P >= cut[tm][1]); lo |= mm & (P <= cut[tm][0])
        rb, rf = D.R_brk.values, D.R_fade.values
        mon = [rb[hi & (D.m == tm).values].sum() + rf[lo & (D.m == tm).values].sum() for tm in test_months]
        tot = np.r_[rb[hi], rf[lo]]
        tstat = tot.mean() / tot.std() * np.sqrt(len(tot)) if len(tot) > 1 else 0
        print(f"{name:6s} AUC {auc:.3f} | top20% breakout {hi.sum()} trades {rb[hi].sum():+.0f}R ({(rb[hi]==1).mean():.0%}) | "
              f"bottom20% fade {lo.sum()} {rf[lo].sum():+.0f}R ({(rf[lo]==1).mean():.0%}) | total {tot.sum():+.0f}R t {tstat:.1f} | "
              f"months + {sum(x > 0 for x in mon)}/{len(mon)}")
    te = D.m.isin(test_months).values
    print(f"base: all breakout {D.R_brk[te].sum():+.0f}R, all fade {D.R_fade[te].sum():+.0f}R, holds {Y[te].mean():.1%}")

run([m for m in months if "2026-04" <= m <= "2026-09"], "WALK-FORWARD Apr–Sep")
run([m for m in months if m >= "2026-10"], "HOLDOUT Oct–Nov (trained on Jan–Sep)")
D.to_pickle("/tmp/claude-0/s/707671877037/scratchpad/brk_events.pkl")
