"""OTE M15 strict 1R — رشد حساب با سود مرکب (ریسک ٪ از موجودی لحظه‌ی ورود)، کاربر ۶ دسامبر."""
o2 = open("ote2.py").read(); exec(o2[:o2.index("for tf in (5, 15, 60):")])
R0 = sim(signals(15), True, 1)
sess = R0.t.map(session_of).isin(["London", "London+NY", "NY"])
weeks = (R0.tx.max() - R0.t.min()).days / 7
for name, R in (("all trades", R0), ("one at a time", one_at_a_time(R0)), ("London+NY only, one at a time", one_at_a_time(R0[sess]))):
    for p in (.005, .01, .02, .03):
        # رویدادها: ورود (ثبت ریسک از موجودی) و خروج (اعمال نتیجه)
        ev = sorted([(r.t, 0, i) for i, r in R.iterrows()] + [(r.tx, 1, i) for i, r in R.iterrows()], key=lambda z: (z[0], -z[1]))
        eq, risk, peak, dd, wk = 1.0, {}, 1.0, 0, {}
        for tm, k, i in ev:
            if k == 0: risk[i] = eq * p
            else:
                eq += risk.pop(i) * R.at[i, "R"]; peak = max(peak, eq); dd = max(dd, 1 - eq / peak)
        g = eq ** (1 / weeks) - 1
        print(f"{name:32s} risk {p*100:.1f}%: final x{eq:5.2f} ({(eq-1)*100:+6.0f}%)  weekly {g*100:+.2f}%  monthly {((1+g)**4.33-1)*100:+.1f}%  maxDD {dd*100:.1f}%  trades {len(R)}")
print("weeks", round(weeks, 1))
