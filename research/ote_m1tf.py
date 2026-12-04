import os; os.chdir("/home/user/Goldbot/research")
exec(open("ote2.py").read().split("for tf in (5, 15, 60):")[0])
sig = signals(1); print(f"M1 signals: {len(sig)}")
for rr in (1, 2):
    for strict in (False, True):
        R = sim(sig, strict, rr); tag = f"{rr}R {'strict' if strict else 'touch'}"
        line(tag + " · all", R); line(tag + " · one at a time", one_at_a_time(R))
        if rr == 1 and strict:
            print("   spread cost per trade (R) median:", round(float((R.raw - R.R).median()), 3), " stop $ quartiles:", R.risk.quantile([.25,.5,.75]).round(2).tolist())
            print("   by month:", R.groupby(R.t.dt.month).R.sum().round(0).astype(int).to_dict())
