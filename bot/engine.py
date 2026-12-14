"""موتور ساختار کاربر (۱۴ دسامبر، «این را به عنوان موتور ساختار من بشناس»)، روی کندل‌های بسته‌شده‌ی M5.

روند نزولی (صعودی = آینه، کاربر: «روند صعودی هم برعکس همینه»):
- HH = شروع روند، A = آخرین سوینگ سقف (۳ کندلی) که «بعدش» کف پایین‌تر (LL) آمده (کاربر ۱۴ دسامبر؛ سقفی که
  بعد از آخرین LL ساخته شده تا LL تازه نیامده A نیست)، B = پایین‌ترین کف از شروع روند (LL).
- C = کندلی که بالای سقف A «بسته» شود (شدو کافی نیست) → WAIT.
- ظرف کندل ۵ دقیقه‌ی بعد از C، یک کندل ۱ دقیقه زیر کف (شدو پایینی) A بسته شود → شکست فیک، همچنان SELL
  (کاربر، ۱۴ دسامبر؛ بدون داده‌ی ۱ دقیقه: کلوز همان کندل ۵ دقیقه).
- در WAIT: بسته شدن زیر B → BOS، دوباره SELL · بسته شدن بالای HH → CHoCH، BUY ·
  کف بالاتر از B (سوینگ) و بعد بسته شدن بالای سقف C → BOS صعودی، BUY.
- در WAIT تا آن موقع: آخرین سوینگ کف بالاتر (بالای B) → «به خرید فکر می‌کنیم» (BUY)،
  آخرین سوینگ سقف پایین‌تر (زیر سقف C) → «به فروش فکر می‌کنیم» (SELL)؛ قبل از هر دو → WAIT.
همه‌چیز در «مختصات روند صعودی» حساب می‌شود؛ برای نزولی قیمت‌ها منفی و سقف/کف جابه‌جا می‌شوند.
"""
import numpy as np


def engine_state(h, l, c, cmax=None, cmin=None, partial=None):
    """cmax / cmin = بیشترین / کمترین کلوز ۱ دقیقه داخل هر کندل ساختار (برای شکست فیک)؛ partial = (بیشترین، کمترین)
    کلوز ۱ دقیقه‌ی کندل ساختارِ در حال تشکیل (فقط برای فیک بلافاصله بعد از C)."""
    h, l, c = (np.asarray(x, float) for x in (h, l, c))
    n = len(c)
    cmax = c if cmax is None else np.where(np.isnan(cmax), c, np.asarray(cmax, float))
    cmin = c if cmin is None else np.where(np.isnan(cmin), c, np.asarray(cmin, float))
    if n < 30:
        return None
    side = 1
    s = int(np.argmin(l[:20]))                  # شروع روند (کف در مختصات صعودی)
    mode, A, ic, clev, frozen, wb = "trend", None, None, None, False, 0
    lastsw = None                               # آخرین سوینگ در جهت اصلاح؛ وقتی اکستریم تازه آمد A می‌شود
    b = s + int(np.argmax(h[s:21]))
    why, at = "start", s
    events = []

    def co(d):
        return (h, l, c) if d > 0 else (-l, -h, -c)

    def cf(d):                                   # کلوزهای ۱ دقیقه به سمت «برگشت» در مختصات روند
        return cmax if d > 0 else -cmin

    H, L, C = co(side)
    CF = cf(side)
    i = s + 1
    while i < n:
        if C[i] < L[s]:                          # CHoCH: بسته شدن پشت شروع روند
            ns = s + int(np.argmax(H[s:i + 1]))
            events.append(("CHoCH", i, float(l[s] if side > 0 else h[s]), -side))
            side = -side
            H, L, C = co(side)
            CF = cf(side)
            s, b, mode, A, wb, lastsw = ns, i, "trend", None, 0, None
            b = s + int(np.argmax(H[s:i + 1]))
            why, at = "CHoCH", i
            i += 1
            continue
        j = i - 1                                # سوینگ ۳ کندلی که با بسته شدن کندل i تأیید شد
        sw_lo = j > 0 and L[j] < L[j - 1] and L[j] < L[i]
        sw_hi = j > 0 and H[j] > H[j - 1] and H[j] > H[i]
        if mode == "trend":
            if A is not None and C[i] < L[A]:    # C: بسته شدن پشت A → WAIT
                mode, ic, clev, frozen, wb = "wait", i, L[i], False, 0
                why, at = "C closed beyond A", i
                i += 1
                continue
            if sw_lo and j > s:
                lastsw = j
        else:
            if i == ic + 1 and CF[i] > H[A]:     # شکست فیک: ظرف کندل بعد از C یک کلوز ۱ دقیقه آن طرف A
                A = ic + int(np.argmin(L[ic:i + 1]))
                mode, wb, why, at = "trend", 0, "fake breakout", i
                i += 1
                continue
            if C[i] > H[b]:                      # BOS در جهت روند (B همان قبل از این کندل)
                events.append(("BOS", i, float(h[b] if side > 0 else l[b]), side))
                A = ic + int(np.argmin(L[ic:i + 1]))
                mode, wb, why, at = "trend", 0, "BOS", i
                b = i
                i += 1
                continue
            if frozen and C[i] < clev:           # BOS خلاف روند: بعد از سقف پایین‌تر، بسته شدن پشت C
                ns = s + int(np.argmax(H[s:i + 1]))
                events.append(("BOS", i, float(clev if side > 0 else -clev), -side))
                side = -side
                H, L, C = co(side)
                CF = cf(side)
                s, mode, A, wb, lastsw = ns, "trend", None, 0, None
                b = s + int(np.argmax(H[s:i + 1]))
                why, at = "BOS", i
                i += 1
                continue
            if sw_hi and j > ic and H[j] < H[b]:  # سقف پایین‌تر از B (در مختصات صعودی) → فکر خلاف روند
                frozen, wb, why, at = True, -side, "lower high" if side > 0 else "higher low", i
            elif sw_lo and j > ic and L[j] > L[ic:j].min():   # کف بالاتر از C → فکر در جهت روند
                wb, why, at = side, "higher low" if side > 0 else "lower high", i
            if not frozen:
                clev = min(clev, L[i])
        if H[i] > H[b]:
            b = i                                # B = اکستریم روند (شدو هم جابه‌جایش می‌کند)
            if mode == "trend" and lastsw is not None and (A is None or lastsw > A):
                A = lastsw                       # سوینگی که بعدش اکستریم تازه آمد
        i += 1
    if mode == "wait" and ic == n - 1 and partial is not None:   # کندل بعد از C هنوز باز است: ۱ دقیقه‌ها تا الان
        pc = partial[0] if side > 0 else -partial[1]
        if pc is not None and np.isfinite(pc) and pc > H[A]:
            mode, wb, why, at = "trend", 0, "fake breakout (M1)", n - 1
    real = lambda x, lo: float((l if lo else h)[x]) if side > 0 else float((h if lo else l)[x])
    st = {"side": side, "mode": mode, "why": why, "at": at, "events": events,
          "start": (s, real(s, True)), "B": (b, real(b, False)),
          "A": (A, real(A, True), real(A, False)) if A is not None else None,
          "C": (ic, float(clev if side > 0 else -clev)) if mode == "wait" else None}
    st["bias"] = side if mode == "trend" else wb
    a, z = st["start"][1], st["B"][1]
    st["lo"], st["hi"] = min(a, z), max(a, z)
    return st


def bias_name(b):
    return {1: "BUY", -1: "SELL", 0: "WAIT"}.get(b, "?")
