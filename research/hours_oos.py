import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Goldbot")
from bot.bias_alerts import replay_trades
from bot.config import session_of
d = pd.read_csv("/home/user/Goldbot/data/XAUUSD_M1_202601020102_202611171252.csv.gz", sep="\t")
t = pd.to_datetime(d["<DATE>"] + " " + d["<TIME>"])
ny = (t - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
df = pd.DataFrame({"Open": d["<OPEN>"].values, "High": d["<HIGH>"].values, "Low": d["<LOW>"].values,
                   "Close": d["<CLOSE>"].values, "sp": d["<SPREAD>"].values}, index=pd.DatetimeIndex(ny).tz_convert("UTC"))
df = df[~df.index.isna()]
df = df[~df.index.duplicated()]
agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
m5 = df.resample("5min").agg(agg).dropna()
tr = replay_trades("XAUUSD", df, m5, rr=2.0)
out = pd.DataFrame(tr)
out["sp"] = df["sp"].reindex(out["t"]).values * 0.01
out["risk"] = (out["entry"] - out["sl"]).abs()
out.to_pickle("/tmp/claude-0/s/707671877037/scratchpad/gold_rr2.pkl")
print(len(out))
