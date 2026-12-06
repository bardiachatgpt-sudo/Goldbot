"""کاربر ۶ دسامبر: (۱) OTE پانزده دقیقه «در جهت اصلاح» M15 — جدا خرید/فروش و ماه به ماه.
(۲) «وقتی M15 صعودی است، یعنی تا اولین ایندوسمنت (نارنجی) نقض نشده = فاز اصلی، فقط خریدها را در ۱ دقیقه طبق ستاپ OTE بگیریم»
(نزولی آینه). OTE با سیگنال M1 (همان قانون ote2.py)، پر شدن سخت‌گیرانه، بعد از اسپرد، بدون Off."""
src = open("struct_gap.py").read().split("def gap_trade")[0]
exec(src)
o2 = open("ote2.py").read()
exec(o2[o2.index("def signals"):o2.index("for tf in (5, 15, 60):")])

def tag(R):
    p = mi.searchsorted(pd.DatetimeIndex(R.t)); R["ms"] = m_side[p]; R["mp"] = m_ph[p]; return R

print("===== (1) OTE M15 strict · M15 در اصلاح، OTE در جهت اصلاح")
sig = signals(15)
for rr in (1, 2):
    R = tag(sim(sig, True, rr)); g = R[(R.ms == -R.d) & (R.mp == "corr")]
    print(f"-- {rr}R"); line("all", g); line("BUY (M15 downtrend in correction)", g[g.d > 0]); line("SELL (M15 uptrend in correction)", g[g.d < 0])
    line("one at a time", one_at_a_time(g))
    print("   by month R:", g.groupby(g.t.dt.month).R.sum().round(0).astype(int).to_dict())
    print("   BUY by month:", g[g.d > 0].groupby(g[g.d > 0].t.dt.month).R.sum().round(0).astype(int).to_dict())
    print("   SELL by month:", g[g.d < 0].groupby(g[g.d < 0].t.dt.month).R.sum().round(0).astype(int).to_dict())

print("\n===== (2) OTE M1 signals · M15 در فاز اصلی، فقط هم‌جهت روند")
sig1 = signals(1); print("M1 limit touches:", len(sig1))
for rr in (1, 2):
    R = tag(sim(sig1, True, rr)); print(f"-- {rr}R strict")
    line("ALL M1 OTE", R)
    w = R[(R.ms == R.d) & (R.mp == "main")]
    line("M15 MAIN phase, WITH trend", w); line("  BUY", w[w.d > 0]); line("  SELL", w[w.d < 0])
    line("  one at a time", one_at_a_time(w))
    line("M15 MAIN phase, AGAINST", R[(R.ms == -R.d) & (R.mp == "main")])
    line("M15 correction, WITH old trend", R[(R.ms == R.d) & (R.mp == "corr")])
    line("M15 correction, WITH correction", R[(R.ms == -R.d) & (R.mp == "corr")])
    print("   MAIN-WITH by month:", w.groupby(w.t.dt.month).R.sum().round(0).astype(int).to_dict(), " stop$ median", round(w.risk.median(), 2))
