"""OTE M15 strict 1R، یکی در هر زمان، ریسک ۰.۵٪ — شبیه‌سازی چالش پراپ از هر روز شروع (کاربر ۶ دسامبر).
قوانین معمول: هدف فاز ۱ = ۸٪، فاز ۲ = ۵٪، حداکثر ضرر روزانه ۵٪، حداکثر ضرر کل ۱۰٪ (از موجودی اولیه)."""
o2 = open("ote2.py").read(); exec(o2[:o2.index("for tf in (5, 15, 60):")])
R = one_at_a_time(sim(signals(15), True, 1)).reset_index(drop=True)
for p in (.005, .0075, .01):
    day = R.tx.dt.tz_convert("Etc/GMT-2").dt.date      # روز سرور (~GMT+2)
    worst_day = (R.R * p * 100).groupby(day).sum().min()
    for tgt in (8, 5):
        res = []
        for s in R.t.dt.date.unique():
            g = R[R.t.dt.date >= s]; eq = 1.0; out = None
            for _, r in g.iterrows():
                eq *= 1 + p * r.R
                if eq >= 1 + tgt / 100: out = ("pass", (r.tx - g.t.iloc[0]).days); break
                if eq <= .90: out = ("fail", None); break
            if out: res.append(out)
        ok = [d for k, d in res if k == "pass"]
        print(f"risk {p*100:.2f}% target {tgt}%: starts {len(res)} pass {len(ok)/len(res)*100:.0f}%  median days {np.median(ok):.0f}  "
              f"p75 {np.percentile(ok,75):.0f}  max {max(ok)}  | worst day {worst_day:.1f}%")
