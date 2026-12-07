"""هشدار OTE ۱۵ دقیقه‌ی طلا (کاربر، ۶ دسامبر: «سیگنالش جدا در ربات بیاید، بگوید OTE است، ورود، استاپ و آماده‌باش»).

همان قانون research/ote2.py و GoldbotOTE_EA v1.10:
- سقف فرکتال ۳ کندلی؛ MSS = بسته شدن کندل ۱۵ دقیقه بالای آن (فروش: برعکس).
- کف لِگ L0 = پایین‌ترین low از کندل سقف تا کندل MSS؛ سقف لِگ H = high کندل MSS و بعد هر سقف تازه.
- ورود (لیمیت) E = H − 0.705 × (H − L0)؛ استاپ = L0 − 0.01؛ تارگت = 1:1.
- لغو: کندل بسته‌شده‌ای زیر L0، یا بیش از MAX_BARS = 10 کندل از MSS گذشته باشد.
- بدون ورود در سشن Off.
پیام‌ها: ⏳ آماده‌باش (سطح ورود/استاپ/تارگت)، 🔄 سطح جابه‌جا شد، ✅ قیمت به ورود رسید، ❌ لغو.
"""
import json
import os

import pandas as pd

from .config import TEHRAN, session_of

READY_CAP = 2          # حداکثر آماده‌باش هر نماد در ۱۵ دقیقه (در حالت عادی یک خرید + یک فروش کافی است)
SEEN_FILE = "ote_seen_{}.json"


def _load_seen(sym):
    try:
        with open(SEEN_FILE.format(sym)) as f:
            return dict(json.load(f))
    except Exception:
        return {}


def _save_seen(sym, seen, now):
    for k in [k for k, v in seen.items() if now - pd.Timestamp(v) > pd.Timedelta(days=2)]:
        del seen[k]
    try:
        with open(SEEN_FILE.format(sym), "w") as f:
            json.dump(seen, f)
    except Exception as e:
        print("ote seen save error:", e)


OTE = 0.705
MAX_BARS = 10
PIP = 0.01


def _geo(d, t, h, L0, H, li, fi, hk):
    """برای عکس: سقف فرکتال (سوئینگ)، کف و سقف لِگ با زمانشان (قیمت‌ها به جهت واقعی برگردانده می‌شوند)."""
    return dict(swing_t=t[fi], swing=round(d * h[fi], 2), low_t=t[li], leg_low=round(d * L0, 2),
                high_t=t[hk], leg_high=round(d * H, 2))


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
        pend = None                      # (L0, H, k0, li, fi, hk): کف لِگ، سقف لِگ، کندل MSS، اندیس کف، سقف فرکتال، اندیس سقف
        for k in range(2, n):
            if pend is not None:
                L0, H, k0, li, fi, hk = pend
                if l[k] < L0:
                    cancelled.append(dict(side=d, mss=t[k0], why="price closed a candle beyond the leg"))
                    pend = None
                elif k - k0 > max_bars:
                    cancelled.append(dict(side=d, mss=t[k0], why=f"not filled within {max_bars} candles"))
                    pend = None
                elif l[k] <= H - OTE * (H - L0) and not off[k]:      # پر شد (مثل بک‌تست)؛ این سمت آزاد می‌شود
                    E = H - OTE * (H - L0); R = E - (L0 - PIP)
                    filled.append(dict(side=d, mss=t[k0], bars=k - k0, last=t[k - 1], entry=round(d * E, 2),
                                       sl=round(d * (L0 - PIP), 2), tp=round(d * (E + R), 2), risk=round(R, 2),
                                       **_geo(d, t, h, L0, H, li, fi, hk)))
                    pend = None
                else:
                    pend = (L0, H, k0, li, fi, hk) if h[k] <= H else (L0, h[k], k0, li, fi, k)
            j = k - 1
            if h[j] > h[j - 1] and h[j] > h[k]:
                fh = j
            if fh is not None and c[k] > h[fh] and pend is None:
                li = fh + int(pd.Series(l[fh:k + 1]).values.argmin())
                pend = (l[li], h[k], k, li, fh, k)
                fh = None
        if pend is not None:
            L0, H, k0, li, fi, hk = pend
            E = H - OTE * (H - L0)
            S = L0 - PIP
            R = E - S
            out[d] = dict(side=d, mss=t[k0], bars=n - 1 - k0, last=t[-1],
                          entry=round(d * E, 2), sl=round(d * S, 2), tp=round(d * (E + R), 2), risk=round(R, 2),
                          expires=t[k0] + pd.Timedelta(minutes=15 * (max_bars + 1)),
                          **_geo(d, t, h, L0, H, li, fi, hk))
    return out, cancelled, filled


class OteWatch:
    """یک نماد (طلا، یا بیت‌کوین با sessions=False). poll(m15, m1) → رویدادها: ready / moved / entry / cancel. هر ستاپ با زمان کندل MSS شناخته می‌شود."""

    def __init__(self, sym="XAUUSD", sessions=True, persist=True):
        self.sym = sym
        self.sessions = sessions         # False = بدون فیلتر سشن (بیت‌کوین، کاربر ۶ دسامبر)
        self.state = {}                  # (side, mss) → {"entry": سطح اعلام‌شده، "done": پر شد/لغو}
        self.started = False
        self.ready_times = []            # زمان آماده‌باش‌های اخیر (ترمز: حداکثر READY_CAP در ۱۵ دقیقه)
        self.persist = persist
        self.seen = _load_seen(sym) if persist else {}   # ستاپ‌های اعلام‌شده، روی دیسک (بعد از ری‌استارت دوباره اعلام نشوند)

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
                tag = f"{d}|{s['mss'].isoformat()}"
                self.ready_times = [x for x in self.ready_times if now - x < pd.Timedelta(minutes=15)]
                if tag in self.seen or len(self.ready_times) >= READY_CAP:
                    print("OTE ready suppressed", self.sym, tag, "seen" if tag in self.seen else "cap",
                          s["entry"], flush=True)
                    continue
                self.ready_times.append(now)
                self.seen[tag] = now.isoformat()
                if self.persist:
                    _save_seen(self.sym, self.seen, now)
                events.append(("ready", s))
            elif abs(s["entry"] - st["entry"]) >= max(1.0, 0.25 * st["risk"]):   # فقط جابه‌جایی محسوس (کم‌حرفی)
                self.state[key].update(entry=s["entry"], sl=s["sl"], tp=s["tp"], risk=s["risk"])
                events.append(("moved", s))
        self.started = True
        for kind, ev in events:                                   # لاگ Render برای عیب‌یابی (کاربر ۷ دسامبر: ۲۰ آماده‌باش در ۲ دقیقه)
            print("OTE event", self.sym, kind, ev["side"], ev["mss"], ev.get("entry"), "pid", os.getpid(), flush=True)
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


BG, UP_FACE, DOWN_FACE, EDGE = "#F4F6F9", "#FFFFFF", "#111111", "#111111"


def picture(m15, ev, title, m1=None):
    """عکس OTE روی کندل‌های ۱۵ دقیقه (کاربر، ۶ دسامبر: «توی ربات باید عکس بده»): سوئینگ (سقف فرکتال) و کندل MSS،
    خط لِگ از کف تا سقف، و سطح‌های ورود ۷۰.۵٪ / استاپ / تارگت. کندل در حال تشکیل از M1 ساخته می‌شود (اگر باشد)."""
    import io

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt
    w = m15[m15.index >= ev["swing_t"] - pd.Timedelta(minutes=15 * 14)].iloc[-40:]
    if m1 is not None and len(m1):
        start = w.index[-1] + pd.Timedelta(minutes=15)
        f = m1[m1.index >= start]
        if len(f):
            row = pd.DataFrame({"Open": [f.Open.iloc[0]], "High": [f.High.max()], "Low": [f.Low.min()],
                                "Close": [f.Close.iloc[-1]]}, index=[start])
            w = pd.concat([w[["Open", "High", "Low", "Close"]], row])
    o, h, l, c = (w[k].values.astype(float) for k in ("Open", "High", "Low", "Close"))
    n = len(w)
    x = lambda ts: int(w.index.searchsorted(ts))
    lvls = [ev["entry"], ev["sl"], ev["tp"], ev["leg_low"], ev["leg_high"]]
    lo, hi = min(l.min(), *lvls), max(h.max(), *lvls)
    pad = (hi - lo) * 0.06 or 1.0
    fig, ax = plt.subplots(figsize=(12, 7), dpi=100)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    for i in range(n):
        up = c[i] >= o[i]
        ax.vlines(i, l[i], h[i], color=EDGE, lw=1, zorder=5)
        ax.add_patch(patches.Rectangle((i - 0.33, min(o[i], c[i])), 0.66, max(abs(c[i] - o[i]), 1e-6),
                                       facecolor=UP_FACE if up else DOWN_FACE, edgecolor=EDGE, lw=0.9, zorder=5))
    buy = ev["side"] > 0
    xs, xm, xl, xh = x(ev["swing_t"]), x(ev["mss"]), x(ev["low_t"]), x(ev["high_t"])
    ax.plot([xs, xm], [ev["swing"]] * 2, color="#6B7280", lw=1.4, zorder=4)              # سوئینگ تا شکست
    ax.text(xs - 0.4, ev["swing"], ("swing high " if buy else "swing low ") + f"{ev['swing']:.2f}", fontsize=9,
            color="#374151", va="center", ha="right", zorder=7,
            bbox=dict(facecolor=BG, edgecolor="none", pad=1))
    ax.annotate("MSS", (xm, h[xm] if buy else l[xm]), xytext=(0, 22 if buy else -22), textcoords="offset points",
                ha="center", fontsize=9, fontweight="bold", color="#1D4ED8", zorder=8,
                arrowprops=dict(arrowstyle="-", color="#1D4ED8"))
    ax.plot([xl, xh], [ev["leg_low"], ev["leg_high"]], color="#9333EA", lw=1.3, zorder=4)   # لِگ (مثل ابزار فیبو)
    right = n - 0.5
    ax.annotate(f"leg {'low' if buy else 'high'}", (xl, ev["leg_low"]), xytext=(0, -14 if buy else 10),
                textcoords="offset points", ha="center", fontsize=8.5, color="#9333EA", zorder=8)
    ax.annotate(f"leg {'high' if buy else 'low'}", (xh, ev["leg_high"]), xytext=(0, 10 if buy else -14),
                textcoords="offset points", ha="center", fontsize=8.5, color="#9333EA", zorder=8)
    for y, col, lab in ((ev["leg_high"], "#C4C9D2", ""), (ev["entry"], "#2563EB", f"Entry 70.5%  {ev['entry']:.2f}"),
                        (ev["sl"], "#DC2626", f"SL  {ev['sl']:.2f}"), (ev["tp"], "#16A34A", f"TP 1:1  {ev['tp']:.2f}")):
        strong = bool(lab)
        ax.plot([min(xl, xh), right], [y, y], color=col, lw=1.8 if strong else 0.9, zorder=4)
        if strong:
            ax.text(right + 0.3, y, lab, fontsize=9.5, color=col, va="center", ha="left", fontweight="bold")
    ax.set_xlim(-1, n + 9)
    ax.set_ylim(lo - pad, hi + pad)
    step = max(1, n // 8)
    ax.set_xticks(range(0, n, step))
    ax.set_xticklabels([f"{t.tz_convert(TEHRAN):%H:%M}" for t in w.index[::step]], fontsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(alpha=0.25)
    title = " ".join("".join(ch for ch in title if ord(ch) < 0x2000).split())      # بدون ایموجی (فونت ندارد)
    ax.set_title(title, fontsize=12, loc="left")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=BG)
    plt.close(fig)
    return buf.getvalue()
