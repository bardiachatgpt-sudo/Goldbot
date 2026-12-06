"""کاربر ۶ دسامبر: «OTE هم بیار وسط» — جهت از ساختار کاربر روی M15، ورود با OTE پانزده دقیقه (ote2.py، پر شدن سخت‌گیرانه).
هر معامله‌ی OTE بر اساس وضعیت ساختار M15 در لحظه‌ی ورود: هم‌جهت / خلاف، فاز اصلی / اصلاح."""
src = open("struct_gap.py").read().split("def gap_trade")[0]
exec(src)                                            # m_side, m_ph برای هر کندل M1 + داده‌ها
exec(open("ote2.py").read().split("for tf in (5, 15, 60):")[0].split('G = "/home')[0])
exec("def _x(): pass")
# توابع ote2 روی همان df (اندیس UTC) — signals / sim / one_at_a_time / line
o2 = open("ote2.py").read()
exec(o2[o2.index("def signals"):o2.index("for tf in (5, 15, 60):")])
sig = signals(15)
for rr in (1, 2):
    R = sim(sig, True, rr)
    pos_ = mi.searchsorted(pd.DatetimeIndex(R.t))
    R["ms"] = m_side[pos_]; R["mp"] = m_ph[pos_]
    R["cat"] = np.where(R.ms == 0, "no structure yet", np.where(R.ms == R.d, "WITH", "AGAINST")) + " · " + np.where(R.mp == "main", "main", "correction")
    print(f"\n== OTE M15 strict, {rr}R")
    line("ALL OTE", R)
    line("WITH M15 structure", R[R.ms == R.d]); line("AGAINST M15 structure", R[R.ms == -R.d])
    for cat, g in R.groupby("cat"): line(cat, g)
    line("WITH · one at a time", one_at_a_time(R[R.ms == R.d]))
