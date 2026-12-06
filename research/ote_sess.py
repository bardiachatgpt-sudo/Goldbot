"""OTE M15 strict 1R — بر اساس سشن ورود (کاربر ۶ دسامبر)."""
o2 = open("ote2.py").read(); exec(o2[:o2.index("for tf in (5, 15, 60):")])
R = sim(signals(15), True, 1); R["s"] = [session_of(x) for x in R.t]
for s, g in R.groupby("s"): line(s, g)
th = R.t.dt.tz_convert("Asia/Tehran").dt.hour
print(R.groupby(th).agg(n=("R", "size"), win=("raw", lambda x: round((x > 0).mean()*100)), R=("R", lambda x: round(x.sum(), 1))).T.to_string())
