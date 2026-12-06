"""هشدار OTE ۱۵ دقیقه‌ی طلا (کاربر، ۶ دسامبر: «سیگنالش جدا در ربات بیاید، بگوید OTE است، ورود، استاپ و آماده‌باش»).

همان قانون research/ote2.py و GoldbotOTE_EA v1.10:
- سقف فرکتال ۳ کندلی؛ MSS = بسته شدن کندل ۱۵ دقیقه بالای آن (فروش: برعکس).
- کف لِگ L0 = پایین‌ترین low از کندل سقف تا کندل MSS؛ سقف لِگ H = high کندل MSS و بعد هر سقف تازه.
- ورود (لیمیت) E = H − 0.705 × (H − L0)؛ استاپ = L0 − 0.01؛ تارگت = 1:1.
- لغو: کندل بسته‌شده‌ای زیر L0، یا بیش از MAX_BARS = 10 کندل از MSS گذشته باشد.
- بدون ورود در سشن Off.
پیام‌ها: ⏳ آماده‌باش (سطح ورود/استاپ/تارگت)، 🔄 سطح جابه‌جا شد، ✅ قیمت به ورود رسید، ❌ لغو.
"""
import pandas as pd

from .config import TEHRAN, session_of

OTE = 0.705
MAX_BARS = 10
PIP = 0.01


def scan(m15, max_bars=MAX_BARS, sessions=True):
    """کندل‌های بسته‌شده‌ی M15 (ستون‌های Open/High/Low/Close، اندیس = شروع کندل، UTC) → برای هر سمت، ستاپ در انتظار
    یا None، و لیست ستاپ‌های لغوشده با دلیل. فقط گذشته: تصمیم هر کندل فقط با کندل‌های بسته‌شده تا خودش."""
    out, cancelled, filled = {}, [], []
    t = m15.index
    off = [sessions and session_of(x) == "Off" for x in t]   # بیت‌کوین: sessions=False (۲۴ ساعته)
    for d in (1, -1):
        if d > 0:
            o, h, l, c = (m15[k].values for k in ("Open", "High", "Low", "Close"))
        else:
            o, h, l, c = (-m15[k].values for k in ("Open", "Low", "High", "Close"))
        n = len(c)
        fh = None
        pend = None                      # (L0, H, k0, li)
        for k in range(2, n):
            if pend is not None:
                L0, H, k0, li = pend
                if l[k] < L0:
                    cancelled.append(dict(side=d, mss=t[k0], why="price closed a candle beyond the leg"))
                    pend = None
                elif k - k0 > max_bars:
                    cancelled.append(dict(side=d, mss=t[k0], why=f"not filled within {max_bars} candles"))
                    pend = None
                elif l[k] <= H - OTE * (H - L0) and not off[k]:      # پر شد (مثل بک‌تست)؛ این سمت آزاد می‌شود
                    E = H - OTE * (H - L0); R = E - (L0 - PIP)
                    filled.append(dict(side=d, mss=t[k0], bars=k - k0, last=t[k - 1], entry=round(d * E, 2),
                                       sl=round(d * (L0 - PIP), 2), tp=round(d * (E + R), 2), risk=round(R, 2)))
                    pend = None
                else:
                    pend = (L0, max(H, h[k]), k0, li)
            j = k - 1
            if h[j] > h[j - 1] and h[j] > h[k]:
                fh = j
            if fh is not None and c[k] > h[fh] and pend is None:
                li = fh + int(pd.Series(l[fh:k + 1]).values.argmin())
                pend = (l[li], h[k], k, li)
                fh = None
        if pend is not None:
            L0, H, k0, li = pend
            E = H - OTE * (H - L0)
            S = L0 - PIP
            R = E - S
            out[d] = dict(side=d, mss=t[k0], bars=n - 1 - k0, last=t[-1],
                          entry=round(d * E, 2), sl=round(d * S, 2), tp=round(d * (E + R), 2), risk=round(R, 2),
                          leg_low=round(d * L0, 2), expires=t[k0] + pd.Timedelta(minutes=15 * (max_bars + 1)))
    return out, cancelled, filled


class OteWatch:
    """یک نماد (طلا، یا بیت‌کوین با sessions=False). poll(m15, m1) → رویدادها: ready / moved / entry / cancel. هر ستاپ با زمان کندل MSS شناخته می‌شود."""

    def __init__(self, sym="XAUUSD", sessions=True):
        self.sym = sym
        self.sessions = sessions         # False = بدون فیلتر سشن (بیت‌کوین، کاربر ۶ دسامبر)
        self.state = {}                  # (side, mss) → {"entry": سطح اعلام‌شده، "done": پر شد/لغو}
        self.started = False

    def poll(self, m15, m1=None, now=None):
        now = now or pd.Timestamp.now(tz="UTC")
        events = []
        if m15 is None or len(m15) < 10:
            return events
        armed, cancelled, filled = scan(m15, sessions=self.sessions)
        for fx in filled:                # پر شدن روی کندل ۱۵ دقیقه‌ی بسته که با M1 دیده نشده بود
            st = self.state.get((fx["side"], fx["mss"]))
            if st and not st["done"]:
                st["done"] = True
                events.append(("entry", fx))
        recent = m15.index[-1] - pd.Timedelta(minutes=15 * (MAX_BARS + 2))
        for cx in cancelled:             # لغو فقط برای ستاپی که اعلام شده و هنوز پر نشده
            key = (cx["side"], cx["mss"])
            st = self.state.get(key)
            if st and not st["done"]:
                st["done"] = True
                events.append(("cancel", dict(cx, entry=st["entry"])))
        in_session = not self.sessions or session_of(now) != "Off"
        for d, s in armed.items():
            key = (d, s["mss"])
            st = self.state.get(key)
            if st and st["done"]:
                continue
            if m1 is not None and st is not None:
                after = m1[m1.index >= s["last"] + pd.Timedelta(minutes=15)]   # بعد از آخرین کندل ۱۵ دقیقه‌ی بسته
                hit = (after.Low <= s["entry"]).any() if d > 0 else (after.High >= s["entry"]).any()   # سطح واقعی همین لحظه
                if hit and in_session:
                    st["done"] = True
                    events.append(("entry", s))
                    continue
            if not in_session:
                continue
            if st is None:
                if not self.started and s["mss"] < recent:
                    self.state[key] = dict(s, done=True)          # ستاپ قدیمی هنگام شروع ربات: اعلام نکن
                    continue
                self.state[key] = dict(s, done=False)
                events.append(("ready", s))
            elif abs(s["entry"] - st["entry"]) >= max(1.0, 0.25 * st["risk"]):   # فقط جابه‌جایی محسوس (کم‌حرفی)
                self.state[key].update(entry=s["entry"], sl=s["sl"], tp=s["tp"], risk=s["risk"])
                events.append(("moved", s))
        self.started = True
        for key in [k for k in self.state if k[1] < m15.index[-1] - pd.Timedelta(days=2)]:
            del self.state[key]
        return events

    def caption(self, kind, ev, now=None):
        now = now or pd.Timestamp.now(tz="UTC")
        side = "🟢 BUY" if ev["side"] > 0 else "🔴 SELL"
        tm = f"{now.tz_convert(TEHRAN):%a %d %b %H:%M} Tehran"
        if kind == "cancel":
            return (f"❌ OTE · CANCELLED · {side} · {self.sym} M15 (entry was {ev['entry']:.2f})\n"
                    f"Reason: {ev['why']}.\n🕒 {tm}")
        lvl = f"📍 Entry ({'buy' if ev['side'] > 0 else 'sell'} limit): {ev['entry']:.2f}\n" \
              f"🛑 SL: {ev['sl']:.2f}\n🎯 TP (1:1): {ev['tp']:.2f}   (risk ${ev['risk']:.2f})"
        if kind == "ready":
            return (f"⏳ OTE · GET READY · {side} · {self.sym} M15\n{lvl}\n"
                    f"⌛ Valid until {ev['expires'].tz_convert(TEHRAN):%H:%M} Tehran; the entry moves "
                    f"{'up' if ev['side'] > 0 else 'down'} if price makes a new {'high' if ev['side'] > 0 else 'low'}.\n"
                    f"🕒 {tm}")
        if kind == "moved":
            return f"🔄 OTE · LEVEL MOVED · {side} · {self.sym} M15\n{lvl}\n🕒 {tm}"
        if kind == "entry":
            return f"✅ OTE · ENTRY · {side} · {self.sym} M15\nPrice reached the entry.\n{lvl}\n🕒 {tm}"
        return f"OTE · {side}\n{lvl}"
