"""جهت «BOS CHoCH» روی یک تایم بالاتر (کاربر، ۹ دسامبر) — همان موتور research/bias_gap.py و UpdateBias اکسپرت.

روند نزولی = SELL → اولین اینداسمنت (سقف پایان پولبک) با شدو گرفته شد → WAIT (Valid = کف فاز اصلی، با شدو جابه‌جا) →
بدنه زیر Valid (BOS) → دوباره SELL؛ یک سقف پایین‌تر... در مختصات صعودی: کف بالاتر از Valid ساخته شد → BUY
(روند جدید از Valid)؛ بدنه پشت شروع روند (CHoCH) هم جهت را عوض می‌کند. صعودی = آینه. کندل مادر ندارد.
همه‌چیز در «مختصات سمت»: برای نزولی قیمت‌ها منفی و سقف/کف جابه‌جا می‌شوند.
"""
import numpy as np


def bias_state(h, l, c, stop_gap=1, close_only=False):
    """h, l, c: کندل‌های بسته‌شده (قدیمی → جدید). خروجی dict:
    bias +1 BUY / −1 SELL / 0 WAIT، why، at (اندیس کندل آخرین تغییر)، lo / hi = باند ساختار
    (از شروع روند تا اکستریم بعد از آن، به قیمت واقعی)."""
    h, l, c = (np.asarray(x, float) for x in (h, l, c))
    n = len(c)
    if n < 30:
        return None
    side, pos, guard = 1, int(np.argmin(l[:20])), 0
    bias, why, at = 1, "start", pos
    events, pairs = [], []
    valid = idm = cur = None     # cur = اینداسمنت فاز فعلی (آخری، هنوز رد نشده): (اندیس، قیمت، جهت حرکت فاز)           # آخرین Valid (اندیس، قیمت، سمت) و آخرین اینداسمنتِ ردشده (اندیس، قیمت، کندل گیرنده، سمت)       # BOS/CHoCH: (نوع، کندل، سطح شکسته، جهت حرکت) · جفت‌ها: (side, اندیس شروع، اندیس Valid)

    def co(d):
        return (h, l, c) if d > 0 else (-l, -h, -c)

    while pos < n - stop_gap:
        H, L, C = co(side)
        last, cmp, pb, ext, b, flip = None, pos, False, None, None, None
        for i in range(pos + 1, n):
            if i > guard and last is None and C[i] < L[pos]:
                flip = i
                break
            if i > guard and last is not None and (C[i] if close_only else L[i]) < L[last]:
                b = i
                break
            if H[i] <= H[cmp] and L[i] >= L[cmp]:
                cmp = i
                continue
            if not pb:
                if L[i] < L[cmp]:
                    pb, ext = True, i
            else:
                if L[i] < L[ext]:
                    ext = i
                elif L[i] > L[cmp]:
                    last, pb = ext, False
            cmp = i
        if flip is not None:
            top = pos + int(np.argmax(H[pos:flip + 1]))
            pairs.append((side, pos, top))
            events.append(("CHoCH", flip, float(l[pos] if side > 0 else h[pos]), -side))
            side, pos, guard = -side, top, flip
            bias, why, at = side, "CHoCH", flip
            continue
        if b is None:
            if last is not None:                           # فاز صعودی → کف اینداسمنتی، نزولی → سقف (کاربر، ۱۲ دسامبر)
                cur = (last, float(l[last] if side > 0 else h[last]), side)
            break
        bias, why, at = 0, "inducement taken", b
        idm = (last, float(l[last] if side > 0 else h[last]), b, side)
        vb = pos + int(np.argmax(H[pos:b + 1]))
        lev = H[vb]
        c2, pb2, e2, res = vb, False, None, None
        for k in range(vb + 1, n):
            if k > b:
                if C[k] > lev:
                    res = ("BOS", k)
                    break
                if C[k] < L[pos]:
                    res = ("CHoCH", k)
                    break
                if H[k] > lev and not close_only:          # «فقط کلوز»: شدو سطح Valid را جابه‌جا نمی‌کند
                    lev, vb, c2, pb2 = H[k], k, k, False
                    continue
            if H[k] <= H[c2] and L[k] >= L[c2]:
                c2 = k
                continue
            if not pb2:
                if H[k] > H[c2]:
                    pb2, e2 = True, k
            else:
                if H[k] > H[e2]:
                    e2 = k
                elif H[k] < H[c2]:
                    pb2 = False
                    if k > b:
                        res = ("HL", k)
                        break
            c2 = k
        valid = (vb, float(lev if side > 0 else -lev), side)
        if res is None:
            break                                          # هنوز WAIT
        how, k = res
        pairs.append((side, pos, vb))
        if how == "BOS":
            events.append(("BOS", k, float(h[vb] if side > 0 else l[vb]), side))
        elif how == "CHoCH":
            events.append(("CHoCH", k, float(l[pos] if side > 0 else h[pos]), -side))
        if how == "BOS":
            pos = vb + int(np.argmin(L[vb:k + 1]))
            guard, bias, why, at = k, side, "BOS", k
        else:
            side, pos, guard = -side, vb, k
            bias, at = side, k
            why = "CHoCH" if how == "CHoCH" else ("higher low" if side > 0 else "lower high")
    # باند: شروع روند (pos) تا اکستریم بعد از آن، در جهت side
    if side > 0:
        lo, hi = float(l[pos]), float(h[pos:].max())
    else:
        lo, hi = float(l[pos:].min()), float(h[pos])
    ext = pos + int(np.argmax(h[pos:])) if side > 0 else pos + int(np.argmin(l[pos:]))
    pairs.append((side, pos, ext))                          # جفت جاری (شروع روند → اکستریم تا الان)
    return {"bias": bias, "why": why, "at": at, "side": side, "pos": pos, "lo": lo, "hi": hi,
            "events": events, "pairs": pairs, "valid": valid, "idm": idm, "cur_idm": cur}


def bias_name(b):
    return {1: "BUY", -1: "SELL", 0: "WAIT"}.get(b, "?")
