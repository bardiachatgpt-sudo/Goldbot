"""OTE M15 strict — مقایسه‌ی ریسک به ریوارد ۱ / ۱.۵ / ۲ (کاربر ۶ دسامبر)، یکی در هر زمان، رشد مرکب و چالش پراپ."""
o2 = open("ote2.py").read(); exec(o2[:o2.index("for tf in (5, 15, 60):")])
sig = signals(15); W = 45.6
for rr in (1, 1.5, 2):
    A = sim(sig, True, rr); R = one_at_a_time(A).reset_index(drop=True)
    line(f"RR {rr} all", A); line(f"RR {rr} one at a time", R)
    s = m = 0
    for r in R.raw: s = s + 1 if r < 0 else 0; m = max(m, s)
    for p in (.005, .0075, .01):
        eq = pk = 1.0; dd = 0
        for r in R.R: eq *= 1 + p * r; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
        day = R.tx.dt.tz_convert("Etc/GMT-2").dt.date; wd = (R.R * p * 100).groupby(day).sum().min()
        res = []
        for st in R.t.dt.date.unique():
            g = R[R.t.dt.date >= st]; e = 1.0
            for _, r in g.iterrows():
                e *= 1 + p * r.R
                if e >= 1.08: res.append((r.tx - g.t.iloc[0]).days); break
                if e <= .90: res.append(None); break
        ok = [d for d in res if d is not None]
        print(f"   risk {p*100:.2f}%: weekly {(eq**(1/W)-1)*100:+.2f}%  x{eq:.2f}  maxDD {dd*100:.1f}%  worst day {wd:.1f}%  "
              f"prop 8%: pass {len(ok)/len(res)*100:.0f}% median {np.median(ok):.0f}d p75 {np.percentile(ok,75):.0f}d  | lose streak {m}")
