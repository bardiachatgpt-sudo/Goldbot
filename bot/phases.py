"""تفکیک ساختار به اسپایک / کانال / رنج (پژوهش ۲ دسامبر، کاربر: «این ساختار فوق‌العاده است»؛ research/classify.py).

فقط با کندل‌هایی که داده می‌شود کار می‌کند؛ برای استفاده‌ی زنده آخرین کندل = آخرین کندل بسته‌شده (بدون نگاه به آینده).
- spikes: ≥ ۲ کندل قوی هم‌جهت (بدنه ≥ میانگین بدنه‌ی ۲۰ کندل قبل، بسته شدن در ۳۵٪ انتهای کندل، هر کلوز جلوتر،
  همپوشانی کم)، حرکت ≥ 2 ATR و ER ≥ 0.8؛ یا یک کندل خیلی بزرگ (بدنه ≥ ۳ برابر میانگین و ≥ 2 ATR).
- channels: پنجره‌ی رگرسیون کلوزها با R² ≥ 0.75، حرکت ≥ 2 ATR و ≥ 1.3 برابر پهنا، پولبک ≤ 40٪، حداکثر ۵۰٪ حرکت در
  ۵ کندل، پهنا ≤ 5 ATR، شروع نه روی اسپایک.
- ranges: جعبه‌ی ATR (bot/ranges.box_at) بی‌شیب (حرکت خط رگرسیون ≤ 0.35 ارتفاع) و نه روی کانال؛ تا شکستی ادامه دارد
  که ظرف ۱۰ کندل برنگردد؛ شکستی که کلوزش بیش از نصف ارتفاع بیرون برود (مثل اسپایک) رنج را تمام می‌کند.
"""
import numpy as np
import pandas as pd

from .ranges import _atr, box_at


def _fit(c, s, e):
    y = c[s:e + 1]
    x = np.arange(len(y))
    b, a = np.polyfit(x, y, 1)
    f = a + b * x
    ss = ((y - y.mean()) ** 2).sum()
    return a, b, (1 - ((y - f) ** 2).sum() / ss if ss > 0 else 0.0)


def spikes(o, h, l, c):
    n = len(c)
    body = np.abs(c - o)
    rng = np.maximum(h - l, 1e-9)
    avgb = pd.Series(body).shift(1).rolling(20).mean().values
    atr = _atr(h, l, c)
    side = np.sign(c - o)
    clv = np.where(side > 0, (c - l) / rng, (h - c) / rng)
    with np.errstate(invalid="ignore"):
        strong = (body >= avgb) & (clv >= .65) & (side != 0)
    out, i = [], 1
    while i < n:
        if not strong[i] or not np.isfinite(atr[i]):
            i += 1
            continue
        s, j = side[i], i
        while j + 1 < n and strong[j + 1] and side[j + 1] == s and (c[j + 1] - c[j]) * s > 0 and \
                ((l[j + 1] >= (o[j] + c[j]) / 2) if s > 0 else (h[j + 1] <= (o[j] + c[j]) / 2)):
            j += 1
        net = (c[j] - o[i]) * s
        path = np.abs(np.diff(np.r_[o[i], c[i:j + 1]])).sum()
        er = net / path if path > 0 else 0
        big1 = j == i and body[i] >= 3 * avgb[i] and body[i] >= 2 * atr[i]
        if (j > i and net >= 2 * atr[j] and er >= .8) or big1:
            out.append(dict(s=i, e=j, side=int(s), lo=float(l[i:j + 1].min()), hi=float(h[i:j + 1].max())))
        i = j + 1
    return out


def micro(o, h, l, c, atr):
    """میکروکانال: ≥ ۵ کندل که کف هیچ کندلی زیر کف کندل قبلی نرود (نزولی: سقف بالاتر نرود)، تلورانس 0.03 ATR،
    حرکت ≥ 2 ATR و ≥ ۷۰٪ کلوزها هم‌جهت."""
    out, n = [], len(c)
    for sd in (1, -1):
        i = 1
        while i < n:
            j = i
            while j + 1 < n and np.isfinite(atr[j + 1]) and (
                    (l[j + 1] >= l[j] - .03 * atr[j + 1]) if sd > 0 else (h[j + 1] <= h[j] + .03 * atr[j + 1])):
                j += 1
            s = i - 1
            if j - s + 1 >= 5 and np.isfinite(atr[j]) and (c[j] - o[s]) * sd >= 2 * atr[j] and \
                    np.mean(np.diff(c[s:j + 1]) * sd > 0) >= .7:
                out.append(dict(s=s, e=j, side=sd, lo=float(l[s:j + 1].min()), hi=float(h[s:j + 1].max())))
            i = j + 1
    return out


def _range_episodes(h, l, c, atr):
    n = len(c)
    inr = [box_at(h, l, c, atr, i) for i in range(n)]
    eps, i = [], 0
    while i < n:
        if inr[i]:
            j = i
            while j + 1 < n and inr[j + 1]:
                j += 1
            b = inr[j]
            eps.append(dict(s=b["s"], e=j, top=b["top"], bot=b["bot"]))
            i = j + 1
        else:
            i += 1
    out = []
    for ep in eps:
        if out:
            p = out[-1]
            ov = min(p["top"], ep["top"]) - max(p["bot"], ep["bot"])
            if ep["s"] - p["e"] <= 3 and ov >= .5 * min(p["top"] - p["bot"], ep["top"] - ep["bot"]):
                p.update(e=ep["e"], top=max(p["top"], ep["top"]), bot=min(p["bot"], ep["bot"]), s=min(p["s"], ep["s"]))
                continue
        out.append(dict(ep))
    for r in out:
        _, b, _ = _fit(c, r["s"], r["e"])
        r["ok"] = abs(b) * (r["e"] - r["s"]) <= .35 * (r["top"] - r["bot"])
    return out


def channels(h, l, c, atr, nostart, minlen=15, maxlen=150):
    out, n, s = [], len(c), 0
    while s < n - minlen:
        if not np.isfinite(atr[s]) or nostart[s]:
            s += 1
            continue
        best = None
        e = min(n - 1, s + maxlen - 1)
        for ee in range(e, s + minlen - 1, -1):
            a, b, r2 = _fit(c, s, ee)
            L = ee - s
            f = a + b * np.arange(L + 1)
            up, dn = (h[s:ee + 1] - f).max(), (l[s:ee + 1] - f).min()
            w, mv = up - dn, abs(b) * L
            if r2 < .75 or mv < 2 * atr[ee] or mv < 1.3 * w or w > 5 * atr[ee]:
                continue
            cc = c[s:ee + 1] * np.sign(b)
            if (np.maximum.accumulate(cc) - cc).max() > .4 * mv:
                continue
            if ee - s > 5 and ((c[s + 5:ee + 1] - c[s:ee - 4]) * np.sign(b)).max() > .5 * mv:
                continue
            best = dict(s=s, e=ee, a=a, b=b, up=up, dn=dn, side=int(np.sign(b)))
            break
        if best:
            out.append(best)
            s = best["e"] + 1
        else:
            s += 1
    return out


def classify(df, with_micro=False):
    """df: کندل‌های بسته‌شده (Open/High/Low/Close). خروجی dict(R=رنج‌ها, C=کانال‌ها, S=اسپایک‌ها)، اندیس نسبت به df.
    رنج: s, e, top, bot. کانال: s, e, a, b (خط کلوز از s)، up, dn, side. اسپایک: s, e, side, lo, hi."""
    o, h, l, c = (df[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
    n = len(c)
    atr = _atr(h, l, c)
    S = spikes(o, h, l, c)
    sp = np.zeros(n, bool)
    for z in S:
        sp[z["s"]:z["e"] + 1] = True
    C = channels(h, l, c, atr, sp)
    inch = np.zeros(n, bool)
    for z in C:
        inch[z["s"]:z["e"] + 1] = True
    good = sorted([r for r in _range_episodes(h, l, c, atr) if r["ok"] and inch[r["s"]:r["e"] + 1].mean() < .5],
                  key=lambda r: r["s"])
    for r in good:                                  # رنج تا شکست واقعی ادامه دارد
        h0 = r["top"] - r["bot"]
        j = r["e"] + 1
        while j < n:
            a_ = atr[j]
            if r["bot"] - .3 * a_ <= c[j] <= r["top"] + .3 * a_:
                if h[j] <= r["bot"] + 2 * h0 and l[j] >= r["top"] - 2 * h0:
                    r["top"], r["bot"] = max(r["top"], h[j]), min(r["bot"], l[j])
                r["e"] = j
                j += 1
                continue
            back = next((k for k in range(j + 1, min(j + 11, n)) if r["bot"] <= c[k] <= r["top"]), None)
            if back is None:
                break
            ex_hi, ex_lo = max(r["top"], h[j:back + 1].max()), min(r["bot"], l[j:back + 1].min())
            cx = max(c[j:back + 1].max() - r["top"], r["bot"] - c[j:back + 1].min())
            if ex_hi - ex_lo > 2 * h0 or cx > .5 * h0:
                break
            r["top"], r["bot"], r["e"] = ex_hi, ex_lo, back
            j = back + 1
    R = []
    for r in good:
        if R and r["s"] <= R[-1]["e"] + 1:
            p = R[-1]
            p.update(e=max(p["e"], r["e"]), top=max(p["top"], r["top"]), bot=min(p["bot"], r["bot"]))
            continue
        R.append({k: r[k] for k in ("s", "e", "top", "bot")})
    taken = np.zeros(n, bool)
    for r in R:
        taken[r["s"]:r["e"] + 1] = True
    C2 = []
    for z in C:                                     # بزرگ‌ترین تکه‌ی کانال که روی رنج نیست، از اکستریمم تا اکستریمم
        m = np.r_[~taken[z["s"]:z["e"] + 1], False]
        best, k0 = (0, None), None
        for k, v in enumerate(m):
            if v and k0 is None:
                k0 = k
            if not v and k0 is not None:
                if k - k0 > best[0]:
                    best = (k - k0, (z["s"] + k0, z["s"] + k - 1))
                k0 = None
        if not best[1]:
            continue
        s0, e0 = best[1]
        sd = z["side"]
        cc = c[s0:e0 + 1] * sd
        s1, e1 = s0 + int(np.argmin(cc)), s0 + int(np.argmax(cc))
        if e1 - s1 < 10:
            continue
        a_, b_, _ = _fit(c, s1, e1)
        if np.sign(b_) != sd or abs(b_) * (e1 - s1) < 2 * atr[e1]:
            continue
        f = a_ + b_ * np.arange(e1 - s1 + 1)
        C2.append(dict(s=s1, e=e1, a=a_, b=b_, up=(h[s1:e1 + 1] - f).max(), dn=(l[s1:e1 + 1] - f).min(), side=sd))
    out = dict(R=R, C=C2, S=S)
    if with_micro:
        out["MC"] = micro(o, h, l, c, atr)
    return out
