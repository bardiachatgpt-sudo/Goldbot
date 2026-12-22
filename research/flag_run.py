import sys; sys.path.insert(0, "/home/user/Goldbot/research"); sys.path.insert(0, "/home/user/Goldbot")
import numpy as np, pandas as pd, flag
m5 = pd.read_pickle('m5.pkl')

F = flag.scan(m5)
d = pd.DataFrame([{k: f[k] for k in ("side","typ","how","s","p","seen","end")} for f in F])
days = len(m5) / 288
print(len(F), "flags", round(len(F)/days, 1), "/day")
print(d.typ.value_counts()); print(d.how.value_counts())
print(pd.crosstab(d.typ, d.how))
pd.to_pickle(F, "flags.pkl")
