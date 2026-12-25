import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Goldbot")
from bot.phases import spikes, _atr
df = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t"); df.columns = [x.strip("<>") for x in df.columns]
t = pd.to_datetime(df.DATE + " " + df.TIME)
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df.index = pd.DatetimeIndex(ny).tz_convert("UTC"); df = df[df.index.notna()]; df = df[~df.index.duplicated()]
m5 = df.resample("5min", label="left", closed="left").agg({"OPEN": "first", "HIGH": "max", "LOW": "min", "CLOSE": "last"}).dropna()
o, h, l, c = (m5[k].values for k in ("OPEN", "HIGH", "LOW", "CLOSE")); n = len(c)
S = spikes(o, h, l, c); atr = _atr(h, l, c)
start = np.zeros(n, bool)
for z in S: start[z["s"]] = True
side = np.zeros(n); 
for z in S: side[z["s"]] = z["side"]
print("M5 bars", n, "spikes", len(S), "per day", round(len(S) / (n / 288), 1))
T = m5.index.tz_convert("Asia/Tehran")
F = pd.DataFrame(index=range(n))
F["hm"] = [f"{x.hour:02d}:{(x.minute//30)*30:02d}" for x in T]
rng12 = pd.Series(h).rolling(12).max().values - pd.Series(l).rolling(12).min().values   # last hour range (bars i-12..i-1 → shift)
F["comp"] = pd.Series(rng12).shift(1).values / atr          # range of the hour before / ATR
F["atr_rel"] = atr / pd.Series(atr).rolling(288).mean().values
hi24 = pd.Series(h).shift(1).rolling(24).max().values; lo24 = pd.Series(l).shift(1).rolling(24).min().values
F["brk2h"] = np.where(h > hi24, 1, np.where(l < lo24, -1, 0))    # spike bar breaks the 2-hour range
F["start"] = start; F["side"] = side
base = F.start.mean()
print(f"base: a spike starts in {100*base:.2f}% of M5 bars")
print("\nBy Tehran half-hour (top 10 by spike rate, need ≥ 200 bars):")
g = F.groupby("hm").start.agg(["mean", "size", "sum"]); g = g[g["size"] > 200]
print((g.sort_values("mean", ascending=False).head(10).assign(x=lambda d: (d["mean"] / base).round(1))).to_string())
print("\nRange of the previous hour / ATR (compression before):")
F["cq"] = pd.qcut(F.comp, 5, labels=["very tight", "tight", "mid", "wide", "very wide"])
print(F.groupby("cq", observed=True).start.agg(["mean", "sum"]).assign(x=lambda d: (d["mean"] / base).round(2)).to_string())
print("\nATR vs its 1-day average:")
F["aq"] = pd.qcut(F.atr_rel, 5)
print(F.groupby("aq", observed=True).start.agg(["mean", "sum"]).assign(x=lambda d: (d["mean"] / base).round(2)).to_string())
sp = F[F.start]
print("\nspike start bar breaks the 2-hour range in the spike direction:", round(100 * (sp.brk2h == sp.side).mean()), "%  (all bars:", round(100 * (F.brk2h != 0).mean()), "% break either side)")
# continuation after spike end: does price keep going in the next 30 min?
fw = []
for z in S:
    e = z["e"]
    if e + 6 < n: fw.append(z["side"] * (c[e + 6] - c[e]) / atr[e])
fw = np.array(fw); print("after the spike ends: next 30 min move in spike direction, median", round(np.median(fw), 2), "ATR; continues", round(100 * (fw > 0).mean()), "%")
