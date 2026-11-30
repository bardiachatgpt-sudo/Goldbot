"""تشخیص رنج با «جعبه‌ی ATR» (کاربر، ۳۰ نوامبر: «این ساختار فوق‌العاده است»؛ ۱ دسامبر: در هشدار ربات، قابل خاموش کردن).

از هر کندل به عقب می‌رویم تا وقتی (بالاترین سقف − پایین‌ترین کف) ≤ K × ATR14 همان کندل. رنج قبول است اگر:
حداقل MINLEN کندل، ارتفاع ≥ MINH × ATR، قیمت حداقل دو بار جدا به ۲۰٪ بالای جعبه و دو بار به ۲۰٪ پایین آن رسیده باشد،
و ER کلوزهای داخل جعبه ≤ ERMAX (یعنی کانال نیست). فقط کندل‌های گذشته استفاده می‌شوند.
nearest_range: رنجی که به آخرین کندل ختم می‌شود، وگرنه آخرین رنجی که در LOOKBACK کندل اخیر تمام شده
(با کندل‌های بعدی‌اش ادغام نمی‌شود؛ تحقیق: HYPOTHESES.md).
"""
import numpy as np

K, MINLEN, MAXLEN, ZONE, ERMAX, MINH, LOOKBACK = 3.0, 15, 240, 0.2, 0.30, 1.0, 45


def _atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        cs = np.r_[0.0, np.cumsum(tr)]
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def _visits(mask):
    return np.where(mask & ~np.r_[False, mask[:-1]])[0]


def box_at(h, l, c, atr, i, minlen=MINLEN):
    """جعبه‌ی رنجی که به کندل i ختم می‌شود: dict(s, e, top, bot, top_hits, bot_hits) یا None."""
    a = atr[i]
    if not np.isfinite(a) or a <= 0:
        return None
    top, bot, s = h[i], l[i], i
    while s - 1 >= 0 and i - (s - 1) < MAXLEN:
        nt, nb = max(top, h[s - 1]), min(bot, l[s - 1])
        if nt - nb > K * a:
            break
        top, bot, s = nt, nb, s - 1
    if i - s + 1 < minlen or top - bot < MINH * a:
        return None
    hgt = top - bot
    th = _visits(h[s:i + 1] >= top - ZONE * hgt)
    bh = _visits(l[s:i + 1] <= bot + ZONE * hgt)
    if len(th) < 2 or len(bh) < 2:
        return None
    cs = c[s:i + 1]
    path = np.abs(np.diff(cs)).sum()
    if path > 0 and abs(cs[-1] - cs[0]) / path > ERMAX:
        return None
    return {"s": s, "e": i, "top": float(top), "bot": float(bot),
            "top_hits": [s + k for k in th], "bot_hits": [s + k for k in bh]}


def nearest_range(df, lookback=LOOKBACK, minlen=MINLEN):
    """df: کندل‌های بسته‌شده (High/Low/Close). نزدیک‌ترین رنج به آخرین کندل (اندیس‌ها نسبت به df) یا None.
    اگر رنج به آخرین کندل ختم شود «live» است؛ وگرنه آخرین رنجی که در lookback کندل اخیر تمام شده."""
    if df is None or len(df) < 30:
        return None
    h, l, c = (df[k].values.astype(float) for k in ("High", "Low", "Close"))
    atr = _atr(h, l, c)
    n = len(c)
    for i in range(n - 1, max(n - 1 - lookback, 0), -1):
        b = box_at(h, l, c, atr, i, minlen)
        if b:
            b["live"] = i == n - 1
            b["mins"] = int(i - b["s"] + 1)
            return b
    return None
