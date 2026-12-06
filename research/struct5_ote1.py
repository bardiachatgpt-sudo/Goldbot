"""کاربر ۶ دسامبر: «استراکچر روی ۵ دقیقه به‌جای ۱۵، ورود ۱ دقیقه؟» — ساختار کاربر روی HTF (env، پیش‌فرض ۵)،
OTE با سیگنال M1 (و برای مقایسه M5→M1 = TF env)، سطح ۵۰ و ۷۰.۵٪، پر شدن سخت، بعد از اسپرد."""
import os; os.environ.setdefault("HTF", "5")
exec(open("struct_gap.py").read().split("def gap_trade")[0])
o2 = open("ote2.py").read()
exec(o2[o2.index("def signals"):o2.index("for tf in (5, 15, 60):")].replace("def signals(tf):", "def signals(tf, FIB=.705):").replace("H - .705 * (H - L0)", "H - FIB * (H - L0)"))
def tag(R):
    p = mi.searchsorted(pd.DatetimeIndex(R.t)); R["ms"] = m_side[p]; R["mp"] = m_ph[p]; return R
print("structure TF M%d" % HTF)
for fib in (.5, .705):
    sig = signals(1, fib)
    for rr in (1, 2):
        R = tag(sim(sig, True, rr)); print(f"\n== M1 signals level {fib*100:.1f}% {rr}R")
        line("ALL", R)
        w = R[(R.ms == R.d) & (R.mp == "main")]
        line("MAIN phase · WITH trend", w); line("  one at a time", one_at_a_time(w))
        line("correction · WITH main trend", R[(R.ms == R.d) & (R.mp == "corr")])
        line("correction · WITH correction", R[(R.ms == -R.d) & (R.mp == "corr")])
        line("MAIN phase · AGAINST", R[(R.ms == -R.d) & (R.mp == "main")])
