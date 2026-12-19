"""Python port of the user's ICT_Model_EA.mq5 (ICT 2022 / Silver Bullet), run on the gold broker M1 CSV.
Usage: python research/ict_ea.py [variant ...]   variants: default nobias nopd nofilt nodisc pm all
Server time = NY + 7 h (broker). Decisions on each new M5 bar with closed bars only (as OnTick new-bar scan);
fills / exits on M1 bars: limit buy fills when ask (low + spread) <= entry, sell when bid high >= entry; exits on
bid (buy) / ask (sell); a bar that touches SL and anything else = SL first (conservative). Partial 50% + BE at 1R,
flat 16:00 NY, one trade per kill zone, max 2 trades a day, spread <= 50 points. Plain = same entries, no partial/BE.
"""
import sys, numpy as np, pandas as pd

G = "data/XAUUSD_M1_202601020102_202611171252.csv.gz"
P = dict(london=True, nyam=True, sbam=True, sbpm=False, flat=16, swlen=3, swlook=120, disp=1.2, fvgmin=0.15,
         disc=True, bias=True, biaslen=2, biasbars=200, htfpd=True, htfbars=30, slbuf=0.2, minrr=2.0, be=1.0,
         part=50.0, maxday=2, maxspread=50, onekz=True)
VAR = {"default": {}, "nobias": dict(bias=False), "nopd": dict(htfpd=False), "nofilt": dict(bias=False, htfpd=False),
       "nodisc": dict(disc=False), "pm": dict(sbpm=True), "nofiltpm": dict(bias=False, htfpd=False, sbpm=True)}

df = pd.read_csv(G, sep="\t"); df.columns = [c.strip("<>") for c in df.columns]
T1 = pd.to_datetime(df.DATE + " " + df.TIME).values.astype("datetime64[m]")
O1, H1, L1, C1 = (df[k].values.astype(float) for k in ("OPEN", "HIGH", "LOW", "CLOSE"))
SP1 = df.SPREAD.values.astype(float)
s1 = pd.DataFrame(dict(o=O1, h=H1, l=L1, c=C1), index=pd.DatetimeIndex(T1))
m5 = s1.resample("5min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
h4 = s1.resample("4h").agg(dict(o="first", h="max", l="min", c="last")).dropna()
T5 = m5.index.values.astype("datetime64[m]"); O5, Hh, Ll, Cc = (m5[k].values for k in "ohlc")
T4 = h4.index.values.astype("datetime64[m]"); H4h, H4l, H4c = h4.h.values, h4.l.values, h4.c.values
tr = np.r_[Hh[0] - Ll[0], np.maximum(Hh[1:], Cc[:-1]) - np.minimum(Ll[1:], Cc[:-1])]
ATR = pd.Series(tr).rolling(14).mean().values
MIN = np.timedelta64(1, "m"); HOUR = 60 * MIN; DAY = 24 * HOUR; BAR = 5 * MIN
OFF = 7 * HOUR


def ny_day_start(t):                         # server time of 00:00 NY of the NY day containing t
    return (t - OFF).astype("datetime64[D]").astype("datetime64[m]") + OFF


def ny_hour(t):
    return int(((t - OFF) - (t - OFF).astype("datetime64[D]")) / HOUR)


def range_hl(t0, t1):                        # M5 bars with open time in [t0, t1)
    a, b = np.searchsorted(T5, t0), np.searchsorted(T5, t1)
    if b <= a:
        return None
    return Hh[a:b].max(), Ll[a:b].min()


def active_kz(now, p):
    d = ny_day_start(now)
    for use, s, e in ((p["london"], 2, 5), (p["nyam"], 7, 10), (p["sbam"], 10, 11), (p["sbpm"], 14, 15)):
        if use and d + s * HOUR <= now < d + e * HOUR:
            return d + s * HOUR
    return None


# chronological helpers: closed bars 0..b-1 at decision time (bar b opening); series i <-> chrono b - i
def sw_high(b, i, ln, n, H):
    if i - ln < 1 or i + ln >= n:
        return False
    c = b - i
    for k in range(1, ln + 1):
        if H[c] <= H[c + k] or H[c] < H[c - k]:
            return False
    return True


def sw_low(b, i, ln, n, L):
    if i - ln < 1 or i + ln >= n:
        return False
    c = b - i
    for k in range(1, ln + 1):
        if L[c] >= L[c + k] or L[c] > L[c - k]:
            return False
    return True


def build_levels(want_high, now, kz, b, n, p):
    out = []
    d = ny_day_start(now)
    r = range_hl(d - DAY, d)
    if r: out.append((r[0] if want_high else r[1], d))
    r = range_hl(d - 4 * HOUR, d)
    if r: out.append((r[0] if want_high else r[1], d))
    if kz >= d + 5 * HOUR:
        r = range_hl(d + 2 * HOUR, d + 5 * HOUR)
        if r: out.append((r[0] if want_high else r[1], d + 5 * HOUR))
    found = 0
    for i in range(1, min(n, p["swlook"])):
        if found >= 5: break
        c = b - i
        if T5[c] >= kz: continue
        if want_high and sw_high(b, i, p["swlen"], n, Hh): out.append((Hh[c], T5[c] + BAR)); found += 1
        if not want_high and sw_low(b, i, p["swlen"], n, Ll): out.append((Ll[c], T5[c] + BAR)); found += 1
    return out


def intact(lv, is_high, until):
    price, vf = lv
    if vf >= until: return True
    r = range_hl(vf, until)
    if r is None: return True
    return r[0] <= price if is_high else r[1] >= price


_bias = {}
def get_bias(now, p):
    m = np.searchsorted(T4, now - 4 * HOUR, side="right")          # closed H4 bars: 0..m-1
    key = (m, p["biaslen"])
    if key in _bias: return _bias[key]
    n = min(p["biasbars"], m + 1); ln = p["biaslen"]; b = m        # series index i <-> chrono b - i
    bias, sh, sl, hsh, hsl = 0, 0.0, 0.0, False, False
    if n >= ln * 2 + 5:
        for i in range(n - 1 - 2 * ln, 0, -1):
            j = i + ln
            if sw_high(b, j, ln, n, H4h): sh, hsh = H4h[b - j], True
            if sw_low(b, j, ln, n, H4l): sl, hsl = H4l[b - j], True
            if hsh and H4c[b - i] > sh: bias, hsh = 1, False
            if hsl and H4c[b - i] < sl: bias, hsl = -1, False
    _bias[key] = bias
    return bias


def htf_pd_ok(d, price, now, p):
    if not p["htfpd"]: return True
    m = np.searchsorted(T4, now - 4 * HOUR, side="right")
    a = max(0, m - p["htfbars"])
    eq = (H4h[a:m].max() + H4l[a:m].min()) / 2
    return price < eq if d > 0 else price > eq


FUN = {}
def rj(k):
    FUN[k] = FUN.get(k, 0) + 1
    return None


def scan(d, now, kz, b, p, gv):
    n = min(300, b + 1)
    atr = ATR[b - 1]
    if not atr > 0: return rj("atr")
    kzi = -1
    for i in range(1, n):
        if T5[b - i] >= kz: kzi = i
        else: break
    if kzi < 3: return rj("kzbars")
    s = kzi
    for i in range(kzi - 1, 0, -1):
        if (Ll[b - i] < Ll[b - s]) if d > 0 else (Hh[b - i] > Hh[b - s]): s = i
    spx = Ll[b - s] if d > 0 else Hh[b - s]
    if s < 2: return rj("sweep_recent")
    if gv.get(d) == T5[b - s]: return rj("used")
    liq = build_levels(d < 0, now, kz, b, n, p)
    if not any(intact(lv, d < 0, kz) and (spx < lv[0] if d > 0 else spx > lv[0]) for lv in liq): return rj("no_liq_swept")
    mss = None
    for j in range(s + 1, min(n, s + p["swlook"])):
        if d > 0 and sw_high(b, j, p["swlen"], n, Hh): mss = Hh[b - j]; break
        if d < 0 and sw_low(b, j, p["swlen"], n, Ll): mss = Ll[b - j]; break
    if mss is None: return rj("no_mss_swing")
    mi = -1
    for i in range(s - 1, 0, -1):
        if (Cc[b - i] > mss) if d > 0 else (Cc[b - i] < mss): mi = i; break
    if mi < 0: return rj("no_mss_close")
    di = -1
    for i in range(s - 1, mi - 1, -1):
        body = (Cc[b - i] - O5[b - i]) if d > 0 else (O5[b - i] - Cc[b - i])
        if body >= p["disp"] * atr: di = i; break
    if di < 0: return rj("no_disp")
    fi = -1
    for k in range(s - 2, max(1, mi - 1) - 1, -1):
        if d > 0 and Ll[b - k] > Hh[b - k - 2] and Ll[b - k] - Hh[b - k - 2] >= p["fvgmin"] * atr:
            ft, fb, fi = Ll[b - k], Hh[b - k - 2], k
        if d < 0 and Ll[b - k - 2] > Hh[b - k] and Ll[b - k - 2] - Hh[b - k] >= p["fvgmin"] * atr:
            ft, fb, fi = Ll[b - k - 2], Hh[b - k], k
    if fi < 0: return rj("no_fvg")
    seg = slice(b - s + 1, b)
    ext = Hh[seg].max() if d > 0 else Ll[seg].min()
    rng = abs(ext - spx)
    if rng <= 0: return rj("rng")
    entry = (ft + fb) / 2
    pos = abs(entry - spx) / rng
    if p["disc"] and pos > 0.5: return rj("premium")
    for i in range(fi - 1, 0, -1):
        if (Ll[b - i] <= entry) if d > 0 else (Hh[b - i] >= entry): return rj("stale")
    if p["bias"] and get_bias(now, p) != d: return rj("bias")
    if not htf_pd_ok(d, entry, now, p): return rj("htfpd")
    sl = spx - d * p["slbuf"] * atr
    risk = abs(entry - sl)
    if risk <= 0: return rj("risk")
    best = None
    for lv in build_levels(d > 0, now, kz, b, n, p):
        q = lv[0]
        if (q <= entry) if d > 0 else (q >= entry): continue
        if abs(q - entry) < p["minrr"] * risk: continue
        if not intact(lv, d > 0, now): continue
        if best is None or (q < best if d > 0 else q > best): best = q
    if best is None: return rj("no_tp_2R")
    rj("OK")
    return dict(d=d, entry=round(entry, 2), sl=round(sl, 2), tp=round(best, 2), risk=risk, sweep_t=T5[b - s], kz=kz,
                placed=now)


def run(p):
    trades, pend, pos, gv = [], None, None, {}
    i5 = 0
    for k in range(len(T1)):
        t = T1[k]; spr = SP1[k] * 0.01
        o, h, l, c = O1[k], H1[k], L1[k], C1[k]
        kz = active_kz(t, p)
        nyh = ny_hour(t)
        # ---- ManagePositions at the bar open: flat hour
        if pos and p["flat"] >= 0 and nyh >= p["flat"]:
            px = o if pos["d"] > 0 else o + spr
            close(pos, px, t, "flat"); trades.append(pos); pos = None
        # ---- CleanPendings
        if pend and (kz is None or pend["placed"] < kz): pend = None
        # ---- new M5 bar -> scan
        while i5 < len(T5) and T5[i5] < t: i5 += 1
        if i5 < len(T5) and T5[i5] == t and t.astype("datetime64[m]").astype(int) % 5 == 0 and kz is not None \
                and not (p["flat"] >= 0 and nyh >= p["flat"]) and not pos and not pend and i5 > 400:
            dstart = ny_day_start(t)
            today = sum(1 for x in trades if x["fill_t"] >= dstart)
            ok = not (p["onekz"] and any(x["fill_t"] >= kz for x in trades)) and today < p["maxday"] \
                and SP1[k] <= p["maxspread"]
            if ok:
                for d in (1, -1):
                    sg = scan(d, t, kz, i5, p, gv)
                    if sg:
                        ask = C1[k - 1] + spr if d > 0 else C1[k - 1]
                        if (d > 0 and ask > sg["entry"]) or (d < 0 and C1[k - 1] < sg["entry"]):
                            gv[d] = sg["sweep_t"]; pend = sg
                            break
        # ---- path inside the M1 bar
        if pend and not pos:
            d = pend["d"]
            hit = (l + spr <= pend["entry"]) if d > 0 else (h >= pend["entry"])
            if hit:
                pos = dict(pend, fill_t=t, be=False, part=0.0, rem=1.0, sl0=pend["sl"]); pend = None
        if pos:
            d, e, r = pos["d"], pos["entry"], pos["risk"]
            bid_lo, bid_hi, ask_lo, ask_hi = l, h, l + spr, h + spr
            adv_lo = bid_lo if d > 0 else ask_hi          # adverse extreme in exit-price terms
            fav = bid_hi if d > 0 else ask_lo
            stop = pos["sl"]
            if (adv_lo <= stop) if d > 0 else (adv_lo >= stop):
                close(pos, stop, t, "sl"); trades.append(pos); pos = None
            elif (fav >= pos["tp"]) if d > 0 else (fav <= pos["tp"]):
                close(pos, pos["tp"], t, "tp"); trades.append(pos); pos = None
            elif not pos["be"] and p["be"] > 0 and ((fav - e) * d >= p["be"] * r):
                pos["part"] = p["part"] / 100 * p["be"]; pos["rem"] = 1 - p["part"] / 100
                pos["sl"] = e; pos["be"] = True
    X = pd.DataFrame(trades)
    if len(X): X["plain"] = [plain(r) for r in X.itertuples()]
    return X


def plain(r):                                # same entry, original SL / TP, no partial / BE, flat 16:00 NY
    k = int(np.searchsorted(T1, r.fill_t)); d, e, risk = r.d, r.entry, r.risk
    first = True
    while k < len(T1):
        t = T1[k]; spr = SP1[k] * 0.01
        if not first and ny_hour(t) >= P["flat"]:
            px = O1[k] if d > 0 else O1[k] + spr
            return (px - e) * d / risk
        adv = L1[k] if d > 0 else H1[k] + spr; fav = H1[k] if d > 0 else L1[k] + spr
        if (adv <= r.sl0) if d > 0 else (adv >= r.sl0): return -1.0
        if (fav >= r.tp) if d > 0 else (fav <= r.tp): return abs(r.tp - e) / risk
        k += 1; first = False
    return 0.0


def close(pos, px, t, why):
    pos["exit_t"], pos["why"] = t, why
    pos["R"] = pos["part"] + pos["rem"] * (px - pos["entry"]) * pos["d"] / pos["risk"]


def report(name, X):
    if X.empty:
        print(f"{name}: no trades"); return
    X["m"] = pd.to_datetime(X.fill_t).dt.strftime("%m")
    eq = X.R.cumsum(); dd = (eq.cummax() - eq).max()
    mo = X.groupby("m").R.sum()
    kzn = pd.to_datetime(X.kz).dt.hour - 7
    print(f"\n== {name}: {len(X)} trades ({len(X) / 46:.1f}/week)  win(R>0) {100 * (X.R > 0).mean():.0f}%  "
          f"R {X.R.sum():+.1f} (avg {X.R.mean():+.3f})  maxDD {dd:.1f}R  months+ {(mo > 0).sum()}/{len(mo)}  "
          f"| plain (no partial/BE): {X.plain.sum():+.1f}R, TP {100 * (X.plain > 1.5).mean():.0f}%  "
          f"| median stop ${X.risk.median():.2f}")
    print("   exits:", X.why.value_counts().to_dict(), " buys", round(X[X.d > 0].R.sum(), 1), "sells",
          round(X[X.d < 0].R.sum(), 1))
    print("   by kill zone (NY start hour):", X.groupby(kzn.values).R.agg(["size", "sum"]).round(1).to_dict("index"))
    print("   by month:", mo.round(1).to_dict())


if __name__ == "__main__":
    names = sys.argv[1:] or ["default"]
    if names == ["all"]: names = list(VAR)
    for nm in names:
        pp = dict(P, **VAR[nm]); _bias.clear()
        X = run(pp)
        X.to_pickle(f"/tmp/claude-0/s/707671877037/scratchpad/ict_ea_{nm}.pkl")
        report(nm, X); print("   funnel:", FUN); FUN.clear()
