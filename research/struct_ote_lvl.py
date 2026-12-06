"""کاربر ۶ دسامبر: «OTE در روند اصلی باید حدود ۵۰٪ باشد، نه ۷۰٪؛ خیلی وقتا فرصت نمی‌دهد؛ شاید حتی ۳۸٪.»
همان OTE (ote2.py) با سطح ورود FIB = 0.382 / 0.5 / 0.618 / 0.705 از سقف لگ؛ استاپ همان کف لگ؛ سیگنال M15 و M5؛
تقسیم بر اساس ساختار M15 کاربر (struct_gap.py)؛ پر شدن سخت، بعد از اسپرد."""
exec(open("struct_gap.py").read().split("def gap_trade")[0])
o2 = open("ote2.py").read()
exec(o2[o2.index("def signals"):o2.index("for tf in (5, 15, 60):")].replace("def signals(tf):", "def signals(tf, FIB=.705):").replace("H - .705 * (H - L0)", "H - FIB * (H - L0)"))
def tag(R):
    p = mi.searchsorted(pd.DatetimeIndex(R.t)); R["ms"] = m_side[p]; R["mp"] = m_ph[p]; return R
for tf in (15, 5):
    for fib in (.382, .5, .618, .705):
        sig = signals(tf, fib)
        for rr in (1, 2):
            R = tag(sim(sig, True, rr)); print(f"\n== signal M{tf}  level {fib*100:.1f}%  {rr}R")
            line("ALL", R)
            line("M15 MAIN phase · WITH trend", R[(R.ms == R.d) & (R.mp == "main")])
            line("M15 correction · WITH main trend", R[(R.ms == R.d) & (R.mp == "corr")])
            line("M15 correction · WITH correction", R[(R.ms == -R.d) & (R.mp == "corr")])
