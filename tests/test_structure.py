"""ساختار بازار (نسخه‌ی ۳) و ربات تلگرامِ فقط-ساختار."""
import os
import sys
import unittest
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import config, structure3, telegram_bot  # noqa: E402

def fake_market(seed):
    """رنج ← اسپایک ← کانال صعودی ← رنج ← کانال نزولی (بدون اسپایک) ← رنج ← اسپایک ← کانال (۵۰۰ کندل M5)."""
    rnd = np.random.default_rng(seed)

    def seg(n, drift, amp, period):
        t = np.arange(n)
        ph = rnd.uniform(0, 2 * np.pi)
        return drift * t + amp * np.sin(2 * np.pi * t / period + ph) + rnd.normal(0, 0.6, n).cumsum() * 0.3

    plan = [("range", 90, 0.0), ("spike", 6, None), ("channel", 110, rnd.uniform(0.3, 0.5)), ("range", 80, 0.0),
            ("channel", 110, -rnd.uniform(0.3, 0.5)), ("range", 60, 0.0), ("spike", 5, None), ("channel", 40, 0.4)]
    mid, level = [], 4000.0
    for kind, n, drift in plan:
        if kind == "spike":
            part = level + rnd.uniform(5, 8, n).cumsum()
            rnd.random()                              # همان دنباله‌ی تصادفی تصاویر (fake_market.py)
        else:
            s = seg(n, drift, rnd.uniform(5, 8), rnd.uniform(16, 24))
            part = level + s - s[0]
        mid.extend(part)
        level = part[-1]
    mid = np.array(mid)[:500]
    n = len(mid)
    o = np.r_[mid[0], mid[:-1]] + rnd.normal(0, 0.4, n)
    c = mid + rnd.normal(0, 0.4, n)
    h = np.maximum(o, c) + np.abs(rnd.normal(0, 1.3, n))
    l = np.minimum(o, c) - np.abs(rnd.normal(0, 1.3, n))
    idx = pd.date_range("2026-11-12 00:00", periods=n, freq="5min", tz="UTC")
    return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c}, index=idx)



class TestStructure3(unittest.TestCase):
    """نسخه‌ی ۳: قاعده‌هایی که از خط‌های کاربر روی ۶ نمودار M5 درآمد."""

    @staticmethod
    def walk(parts, seed=1, noise=0.02):
        rng = np.random.default_rng(seed)
        c = np.concatenate([np.linspace(a, b, n) for a, b, n in parts])
        return c + rng.normal(0, noise, len(c))

    def test_phases_cover_the_chart(self):
        c = fake_market(57730)["Close"].values
        ph, _ = structure3.segment(c)
        self.assertEqual(ph[0]["start"], 0)
        self.assertEqual(ph[-1]["end"], len(c) - 1)
        for x, y in zip(ph, ph[1:]):
            self.assertEqual(x["end"], y["start"])
            self.assertFalse(x["type"] == y["type"] == "RANGE")

    def test_v_that_comes_back_is_one_range(self):
        # رنج، ریزش تند تا پایین، برگشت کامل، رنج (مثل USDCAD): یک رنج
        parts = []
        for k in range(6):
            parts.append((10, 11, 15)); parts.append((11, 10, 15))
        parts += [(10, 4, 6), (4, 10.5, 12)]
        for k in range(6):
            parts.append((10.5, 9.8, 15)); parts.append((9.8, 10.5, 15))
        ph, _ = structure3.segment(self.walk(parts))
        self.assertEqual([p["type"] for p in ph], ["RANGE"])

    def test_held_breakout_is_spike_then_new_range(self):
        # رنج، اسپایک پایین که برنمی‌گردد، رنج پایین‌تر (پله‌ای، مثل AUDUSD)
        parts = []
        for k in range(5):
            parts.append((10, 11, 15)); parts.append((11, 10, 15))
        parts.append((10, 5, 5))
        for k in range(5):
            parts.append((5, 6, 15)); parts.append((6, 5, 15))
        ph, _ = structure3.segment(self.walk(parts))
        self.assertEqual([(p["type"], p["side"]) for p in ph], [("RANGE", 0), ("SPIKE", -1), ("RANGE", 0)])

    def test_lower_highs_and_lows_is_bear_channel(self):
        parts = []
        top = 20.0
        for k in range(6):
            parts.append((top, top - 3, 20)); parts.append((top - 3, top - 1.5, 20)); top -= 1.5
        ph, _ = structure3.segment(self.walk(parts))
        self.assertIn(("CHANNEL", -1), [(p["type"], p["side"]) for p in ph])
        self.assertGreater(sum(p["end"] - p["start"] for p in ph if p["type"] == "CHANNEL"), 150)

    def test_triangle_range_lines(self):
        parts = []
        hi, lo = 12.0, 8.0
        for k in range(6):
            parts.append((lo, hi, 15)); parts.append((hi, lo, 15)); hi -= 0.3; lo += 0.3
        c = self.walk(parts, noise=0.01)
        ph, piv = structure3.segment(c)
        self.assertEqual([p["type"] for p in ph], ["RANGE"])
        (_, t0, _, t1, _), (_, b0, _, b1, _) = structure3.lines(ph[0], c, piv)
        self.assertLess(t1, t0)                                         # سقف پایین می‌آید
        self.assertGreater(b1, b0)                                      # کف بالا می‌رود

    def test_swing_labels(self):
        piv = [[1, "L", 5.0], [5, "H", 8.0], [9, "L", 6.0], [14, "H", 9.0], [20, "L", 4.0], [25, "H", 7.0]]
        self.assertEqual([t for *_, t in structure3.swing_labels(piv)], ["L", "H", "HL", "HH", "LL", "LH"])
        self.assertEqual(structure3.render_line("XAUUSD", fake_market(57730))[:4], b"\x89PNG")

    def test_zoom_shows_last_two_structures(self):
        df = fake_market(57730)
        png, ph, _ = structure3.render("XAUUSD", df, zoom=2)
        full, ph2, _ = structure3.render("XAUUSD", df)
        self.assertEqual(png[:4], b"\x89PNG")
        self.assertEqual(ph, ph2)                                        # همان ساختار، فقط بزرگ‌تر

    def test_render_png(self):
        png, ph, now = structure3.render("XAUUSD", fake_market(57730))
        self.assertEqual(png[:4], b"\x89PNG")
        self.assertTrue(ph and now)


def make_bot():
    tg = telegram_bot.Telegram(None)
    tg.bot = mock.MagicMock()
    return tg


class TestStructureBot(unittest.TestCase):
    def test_pairs_are_gold_yen_euro(self):
        tg = make_bot()
        tg.ask_structure(7)
        kb = tg.bot.send_message.call_args.kwargs["reply_markup"]
        self.assertEqual([b.callback_data for row in kb.keyboard for b in row],
                         ["sxp:XAUUSD", "sxp:USDJPY", "sxp:EURUSD"])
        self.assertEqual([b["text"] for row in tg.menu().keyboard for b in row],
                         ["🧭 M5 structure gap signals", "📊 Statement", "⚙️ Settings", "💰 My account this week", "📄 Trades PDF", "🎯 OTE signals", "📊 OTE statement", "📄 OTE PDF"])   # 🧭 + 📊 (کاربر، ۱۴ دسامبر)

    def test_every_timeframe_can_be_chosen(self):
        tfs = [b.callback_data for row in make_bot().structure_tf_keyboard("US30").keyboard for b in row]
        self.assertEqual(tfs, [f"sxt:US30:{tf}" for tf in config.TIMEFRAMES] + ["sxm:US30", "sxbp:US30"])
        self.assertEqual(list(config.TIMEFRAMES.values()), ["M1", "M5", "M15", "M30", "H1", "H4", "D1"])

    def test_sends_500_candles_and_zoom_on_chosen_timeframe(self):
        tg = make_bot()
        df = fake_market(57730)
        extra = pd.concat([df, df.tail(100).set_index(df.index[-100:] + pd.Timedelta(hours=10))])
        calls = []

        def fake(sym, n, m, interval=None):
            calls.append((sym, n, interval))
            return extra

        with mock.patch.object(telegram_bot, "get_closed_candles", fake):
            tg.send_structure(7, "EURUSD", "60")
        self.assertEqual(calls, [("EURUSD", 501, "60")])
        photos = tg.bot.send_photo.call_args_list
        self.assertEqual(len(photos), 2)                                 # کل ۵۰۰ کندل + بزرگ‌نمایی
        for call in photos:
            self.assertEqual(call.args[1][:4], b"\x89PNG")
        self.assertIn("H1 structure", photos[0].kwargs["caption"])
        self.assertIn("last 500 candles", photos[0].kwargs["caption"])
        self.assertIn("last two structures", photos[1].kwargs["caption"])
        btns = [b.callback_data for row in photos[1].kwargs["reply_markup"].keyboard for b in row]
        self.assertEqual(btns, ["sxt:EURUSD:60", "sxp:EURUSD", "sx"])  # تازه کردن، تایم‌فریم، جفت دیگر

    def test_fetch_failure_says_so(self):
        tg = make_bot()
        with mock.patch.object(telegram_bot, "get_closed_candles", lambda *a, **k: None):
            tg.send_structure(7, "US30", "5")
        self.assertIn("could not fetch", tg.bot.send_message.call_args.args[1])
        tg.bot.send_photo.assert_not_called()


def m1_market(seed=3):
    """M1 با رنج و کانال‌ها (۲۶۰۰ کندل) و M5 ساخته‌شده از همان."""
    rnd = np.random.default_rng(seed)
    plan = [(500, 0), (350, -0.06), (450, 0), (300, 0.07), (400, 0), (300, -0.05), (300, 0)]
    mid, lvl = [], 4000.0
    for m, dr in plan:
        t = np.arange(m)
        s = dr * t + rnd.uniform(2, 5) * np.sin(2 * np.pi * t / rnd.uniform(40, 100)) + \
            rnd.normal(0, 0.25, m).cumsum() * 0.25
        part = lvl + s - s[0]
        mid.extend(part)
        lvl = part[-1]
    mid = np.array(mid)
    o = np.r_[mid[0], mid[:-1]]
    h, l = np.maximum(o, mid) + 0.3, np.minimum(o, mid) - 0.3
    m1 = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": mid},
                      index=pd.date_range("2026-11-16", periods=len(mid), freq="1min", tz="UTC"))
    m5 = m1.resample("5min", label="left", closed="left").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return m1, m5


class TestM1WithM5Structure(unittest.TestCase):
    def test_render_uses_the_same_m5_structure(self):
        from bot import mtf
        m1, m5 = m1_market()
        png, ph5, ph1, now5, now1 = mtf.render("XAUUSD", m5, m1, layer="micro")
        self.assertEqual(png[:4], b"\x89PNG")
        self.assertEqual(ph5, structure3.segment(m5["Close"].values)[0])        # همان ساختار دکمه‌ی M5
        self.assertTrue(ph1 and now5 and now1)
        from bot import structure                                              # M1: تشخیص ریز نسخه‌ی ۱
        w1 = mtf.m1_window(m5, m1)
        self.assertEqual(ph1, structure.detect(*(w1[k].values for k in ("Open", "High", "Low", "Close")))[0])
        w = mtf.m1_window(m5, m1)
        self.assertTrue(mtf.MIN_M1 <= len(w) <= mtf.MAX_M1)
        self.assertEqual(w.index[-1], m1.index[-1])                             # تا آخرین کندل M1

    def test_button_sends_one_picture(self):
        tg = make_bot()
        m1, m5 = m1_market()
        calls = []

        def fake(sym, n, m, interval=None):
            calls.append((sym, interval))
            return m1 if interval == "1" else m5

        with mock.patch.object(telegram_bot, "get_closed_candles", fake):
            tg.send_mtf(7, "XAUUSD")
        self.assertEqual(calls, [("XAUUSD", "5"), ("XAUUSD", "1")])
        call = tg.bot.send_photo.call_args
        self.assertEqual(call.args[1][:4], b"\x89PNG")
        self.assertIn("gap setup", call.kwargs["caption"])
        btns = [b.callback_data for row in call.kwargs["reply_markup"].keyboard for b in row]
        self.assertEqual(btns, ["sxm:XAUUSD", "sxp:XAUUSD", "sx", "sxbp:XAUUSD"])


def candles(rows):
    a = np.array(rows, float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


class TestGapSetup(unittest.TestCase):
    # ردیف‌ها: (open, high, low, close)
    SELL = [(110, 111, 108, 108.5),       # کندل ۱: کف 108
            (108.5, 108.6, 101, 101.5),   # کندل ۲: بدنه‌ی قرمز بزرگ
            (101.5, 105, 100, 100.5),     # کندل ۳: سقف 105 < کف کندل ۱ → گپ 105..108
            (100.5, 102, 99, 99.5),       # سقف پایین‌تر: هنوز ورود نیست
            (99.5, 102.5, 99.4, 102.2),   # سقف 102.5 > سقف قبلی 102 → فروش روی 102.01
            (102.2, 102.3, 92, 92.5)]     # حد سود

    def test_bearish_gap_is_found(self):
        from bot import gap
        o, h, l, c = candles(self.SELL)
        self.assertEqual(gap.find_gap(o, h, l, c, 2), (-1, (108, 105)))
        o2 = o.copy(); c2 = c.copy()
        o2[1], c2[1] = 108.5, 108.4                                    # بدنه‌ی کندل ۲ بیرون گپ
        self.assertEqual(gap.find_gap(o2, h, l, c2, 2)[0], 0)

    def test_sell_one_pipette_above_previous_high_stop_behind_candle_1_target_1_to_1(self):
        from bot import gap
        t = gap.trades(*candles(self.SELL), sym="XAUUSD")[0]
        self.assertEqual((t["side"], t["entry_i"]), (-1, 4))
        self.assertAlmostEqual(t["entry"], 102.01)                     # سقف قبلی + ۱ پیپت
        self.assertAlmostEqual(t["sl"], 111.01)                        # پشت کندل ۱
        self.assertAlmostEqual(t["tp"], 102.01 - (111.01 - 102.01))    # ۱:۱
        self.assertEqual((t["result"], t["r"]), ("TP", 1.0))

    def test_gap_candle_colours_do_not_matter(self):
        from bot import gap
        o, h, l, c = candles(self.SELL)
        o[2], c[2] = 100.5, 101.5                                     # کندل ۳ سبز شد
        o[0], c[0] = 108.5, 110                                       # کندل ۱ هم سبز
        self.assertEqual(gap.find_gap(o, h, l, c, 2)[0], -1)          # فقط شکل گپ (کاربر، ۲۲ نوامبر)
        self.assertEqual(gap.find_gap(o, h, l, c, 2, same_color=True)[0], 0)   # قانون قدیمی هنوز هست
        o[1], c[1] = 108.5, 108.55                                    # بدنه‌ی کندل ۲ از فاصله رد نمی‌شود
        self.assertEqual(gap.find_gap(o, h, l, c, 2)[0], 0)

    def test_target_outside_the_m5_box_is_not_taken(self):
        from bot import gap
        skipped = []
        ts = gap.trades(*candles(self.SELL), sym="XAUUSD", allow=lambda i, s, e, tp: False, skipped=skipped)
        self.assertEqual([t for t in ts if t.get("entry_i") is not None], [])
        self.assertEqual(len(skipped), 1)
        self.assertAlmostEqual(skipped[0]["tp"], 102.01 - 9)

    def test_touching_the_previous_high_is_not_an_entry(self):
        from bot import gap
        rows = self.SELL[:4] + [(99.5, 102.0, 99.4, 101.0)]           # فقط به 102 رسید، رد نکرد
        t = gap.trades(*candles(rows), sym="XAUUSD")[-1]
        self.assertIsNone(t["entry_i"])

    def test_chained_gaps_keep_the_first_three_candle_gap(self):
        from bot import gap
        rows = [(110, 111, 108, 108.5),       # ۱
                (108.5, 108.6, 103, 103.5),   # ۲
                (103.5, 105, 100, 100.5),     # ۳: گپ ۱-۲-۳ (105..108)
                (100.5, 100.8, 96, 96.5),     # ۴: گپ ۲-۳-۴ هم (100.8..103) → زنجیره
                (96.5, 97, 95, 95.5),         # ۵: سقف پایین‌تر؛ گپ ۳-۴-۵ هم → زنجیره ادامه دارد
                (95.5, 97.5, 95.4, 97.2),     # ۶: سقف 97.5 > 97 → فروش روی 97.01
                (97.2, 97.3, 80, 80.5)]
        t = gap.trades(*candles(rows), sym="XAUUSD")[0]
        self.assertEqual(t["gap"], (0, 2))                             # فقط سه کندل گپ اول
        self.assertAlmostEqual(t["sl"], 111.01)                        # حد ضرر پشت اولین کندل ۱
        self.assertAlmostEqual(t["entry"], 97.01)
        self.assertEqual((t["gap_lo"], t["gap_hi"]), (105, 108))       # جعبه‌ی همان گپ اول

    def test_long_chain_never_moves_candle_1(self):
        from bot import gap
        rows = [(200 - 4 * k, 201 - 4 * k, 196.5 - 4 * k, 197 - 4 * k) for k in range(12)]   # ۱۲ کندل نزولی پشت‌سرهم
        rows += [(152, 160, 151, 159), (159, 159.5, 100, 101)]                              # برگشت، بعد ریزش
        t = gap.trades(*candles(rows), sym="XAUUSD")[0]
        self.assertEqual(t["gap"], (0, 2))                             # همه‌ی گپ‌های بعدی زنجیره‌اند
        self.assertAlmostEqual(t["sl"], 201.01)

    def test_leg_one_and_two(self):
        from bot import gap
        rows = [(110, 111, 108, 108.5), (108.5, 108.6, 101, 101.5), (101.5, 105, 100, 100.5),   # گپ فروش اول
                (100.5, 102, 99, 99.5), (99.5, 102.5, 99.4, 102.2), (102.2, 102.3, 92, 92.5),     # فروش، حد سود
                (92.5, 93, 91, 91.5), (91.5, 91.6, 85, 85.5), (85.5, 88, 84, 84.5)]              # گپ فروش دوم
        heads = gap.gap_heads(*candles(rows))
        self.assertEqual(heads, [(0, -1), (4, -1)])                   # رنگ مهم نیست: کندل ۴ (سبز) کندل ۱ گپ دوم است
        o, h, l, c = candles(rows)
        self.assertEqual(gap.leg_number(heads, h, l, 0, -1), 1)       # اولین گپ این حرکت نزولی
        self.assertEqual(gap.leg_number(heads, h, l, 4, -1), 2)       # قبلش در همین حرکت یک گپ فروش بوده
        t = gap.trades(o, h, l, c, sym="XAUUSD")[0]
        self.assertEqual(t["leg"], 1)

    def test_buy_is_the_mirror(self):
        from bot import gap
        rows = [(2 * 105 - o, 2 * 105 - lo, 2 * 105 - hi, 2 * 105 - cl) for o, hi, lo, cl in self.SELL]
        t = gap.trades(*candles(rows), sym="XAUUSD")[0]
        self.assertEqual(t["side"], 1)
        self.assertAlmostEqual(t["entry"], 107.99)
        self.assertAlmostEqual(t["sl"], 98.99)

    EUR_BUY = [(1.09930, 1.09940, 1.09928, 1.09938),   # کندل ۱ (سقف 1.09940)
               (1.09938, 1.10000, 1.09936, 1.09995),   # کندل ۲
               (1.09995, 1.10020, 1.09960, 1.10010),   # کندل ۳: کف 1.09960 > سقف ۱ → گپ خرید
               (1.10010, 1.10030, 1.09977, 1.10020),   # کف 1.09977 بالاتر از 1.09959: ۱۸ پیپت کم
               (1.10000, 1.10005, 1.09976, 1.09990),   # کف دقیقاً ۱ پیپت پایین‌تر → خرید روی 1.09976
               (1.09990, 1.10100, 1.09985, 1.10090)]

    def test_exactly_one_pipette_beyond_is_an_entry_despite_float_rounding(self):
        from bot import gap
        t = gap.trades(*candles(self.EUR_BUY), sym="EURUSD")[0]
        self.assertEqual((t["side"], t["entry_i"]), (1, 4))
        self.assertAlmostEqual(t["entry"], 1.09976, places=9)
        self.assertAlmostEqual(t["sl"], 1.09927, places=9)

    def test_picture_table_says_why_each_candle_was_not_an_entry(self):
        from bot import gap
        from bot.gap_pictures import trade_picture, watch_rows
        rows = self.EUR_BUY
        o, h, l, c = candles(rows)
        m1 = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c},
                          index=pd.date_range("2026-11-16 18:51", periods=len(rows), freq="1min", tz="UTC"))
        t = gap.trades(o, h, l, c, sym="EURUSD")[0]
        t["entry_time"] = m1.index[t["entry_i"]]
        text = "\n".join(r for _, r in watch_rows("EURUSD", m1, t))
        self.assertIn("22:21  H 1.09940  L 1.09928", text)                  # کندل ۱ با سقف و کف دقیق
        self.assertIn("gap candle 3", text)
        self.assertIn("L 1.09977  need L <= 1.09959  no entry: L 18 pipette short", text)
        self.assertIn("ENTRY at 1.09976", text)
        self.assertEqual(trade_picture("EURUSD", m1, None, t, 10)[:4], b"\x89PNG")

    def test_price_axis_shows_full_prices(self):
        import matplotlib
        import bot  # noqa: F401
        self.assertFalse(matplotlib.rcParams["axes.formatter.useoffset"])


def gappy_m1(n=3000, seed=11):
    rnd = np.random.default_rng(seed)
    r = rnd.normal(0, 0.35, n) + np.where(rnd.random(n) < 0.03, rnd.choice([-1, 1], n) * 2.5, 0)
    c = 4000 + np.cumsum(r)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) + 0.2, "Low": np.minimum(o, c) - 0.2, "Close": c},
                        index=pd.date_range("2026-11-16", periods=n, freq="1min", tz="UTC"))


class TestGapBacktest(unittest.TestCase):
    def test_report_and_account(self):
        from bot import gap_backtest
        res = gap_backtest.run("XAUUSD", gappy_m1())
        self.assertGreater(res["trades"], 10)
        self.assertEqual(res["trades"], res["wins"] + res["losses"])
        self.assertAlmostEqual(res["net_r"], res["wins"] - res["losses"])          # ۱:۱
        a2 = res["accounts"][2.0]
        bal = 1000.0
        for t in res["closed"]:
            bal *= 1 + 0.02 * t["r"]
        self.assertAlmostEqual(a2["final"], bal, places=6)                           # ریسک ۲٪ مرکب
        txt = gap_backtest.report_text(res)
        self.assertLess(len(txt), 4096)                                              # یک پیام تلگرام
        self.assertIn("GAP BACKTEST", txt)
        self.assertIn("Risk 2% per trade", txt)
        self.assertEqual(gap_backtest.equity_chart(res)[:4], b"\x89PNG")

    def test_one_tap_in_the_bot_sends_losing_trade_pictures(self):
        tg = make_bot()
        calls = []
        m1 = gappy_m1(6000)
        m5 = m1.resample("5min", label="left", closed="left").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()

        def fake(sym, n, m, interval=None, timeout=20):
            calls.append((sym, n, interval))
            return m1 if interval == "1" else m5

        with mock.patch.object(telegram_bot, "get_closed_candles", fake), \
                mock.patch.object(telegram_bot.time, "sleep"):
            tg.send_gap_backtest(7, "XAUUSD")
        self.assertEqual([(c[0], c[2]) for c in calls], [("XAUUSD", "1"), ("XAUUSD", "5")])   # M1 + ساختار M5
        texts = [c.args[1] for c in tg.bot.send_message.call_args_list]
        report = next(t for t in texts if "GAP BACKTEST" in t)
        self.assertIn("since the last Tokyo open", report)                          # پیش‌فرض: از شروع توکیو
        losses = int(report.split("❌ ")[1].split(" ")[0])
        albums = [len(c.args[1]) for c in tg.bot.send_media_group.call_args_list]
        self.assertEqual(albums, [min(5, losses)])                                  # اول فقط ۵ عکس
        if losses > 5:
            kb = tg.bot.send_message.call_args_list[-2].kwargs["reply_markup"]      # دکمه‌ی ۵تای بعدی
            self.assertEqual(kb.keyboard[0][0].callback_data, "sxl:5")
            with mock.patch.object(telegram_bot.time, "sleep"):
                while True:
                    shown = sum(len(c.args[1]) for c in tg.bot.send_media_group.call_args_list)
                    if shown >= losses:
                        break
                    tg.send_loser_batch(7, shown)
            albums = [len(c.args[1]) for c in tg.bot.send_media_group.call_args_list]
            self.assertTrue(all(a <= 5 for a in albums))
            self.assertEqual(sum(albums), losses)                                   # در آخر همه، یک عکس برای هر باخت
            self.assertIn("All", tg.bot.send_message.call_args.args[1])

    def test_m5_filter_in_the_report(self):
        from bot import gap_backtest
        m1 = gappy_m1(6000)
        m5 = m1.resample("5min", label="left", closed="left").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        res = gap_backtest.run("XAUUSD", m1, "1", m5=m5)
        self.assertTrue(res["m5_filter"])
        self.assertGreater(res["no_filter"][0], 0)     # با «یکی در هر لحظه» فیلتر می‌تواند تعداد را کمی بیشتر هم کند
        txt = gap_backtest.report_text(res)
        self.assertIn("Not taken (1:1 target outside the M5 box)", txt)
        self.assertIn("Same data without the M5 filter", txt)
        self.assertIn("Leg 1", txt)
        self.assertIn("Leg 2+", txt)
        parts = gap_backtest.losers_text(res)                                       # همه‌ی باخت‌ها با شماره‌ی عکس
        body = "\n".join(parts)
        for t in res["closed"]:
            if t["r"] < 0:
                self.assertIn(f"#{t['num']} ·", body)
        self.assertTrue(all(len(x) < 4096 for x in parts))
        self.assertIn("M5:", body)
        self.assertIn("By session", txt)
        self.assertIn("By weekday (Tehran)", txt)
        self.assertTrue(all(t.get("weekday") in ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri") for t in res["closed"]))
        self.assertTrue(all(t.get("session") for t in res["closed"]))

    def test_winning_trades_button(self):
        tg = make_bot()
        m1 = gappy_m1(6000)
        m5 = m1.resample("5min", label="left", closed="left").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()

        def fake(sym, n, m, interval=None, timeout=20):
            return m1 if interval == "1" else m5

        with mock.patch.object(telegram_bot, "get_closed_candles", fake), \
                mock.patch.object(telegram_bot.time, "sleep"):
            tg.send_gap_backtest(7, "XAUUSD")
            kb = tg.bot.send_message.call_args.kwargs["reply_markup"]
            self.assertIn("sxwl", [b.callback_data for row in kb.keyboard for b in row])
            tg.bot.reset_mock()
            tg.send_winners(7)
        texts = [c.args[1] for c in tg.bot.send_message.call_args_list]
        listing = next(t for t in texts if "Winning trades" in t)
        wins = tg.losers[7]["win"]
        for t in wins:
            self.assertIn(f"#{t['num']} ·", "\n".join(x for x in texts if "Winning trades" in x or "continued" in x))
        albums = [len(c.args[1]) for c in tg.bot.send_media_group.call_args_list]
        self.assertEqual(albums, [min(5, len(wins))])
        caps = [m.caption for m in tg.bot.send_media_group.call_args.args[1]]
        self.assertTrue(all(c.startswith(f"#{t['num']} ") for c, t in zip(caps, wins)))      # شماره‌ی عکس = شماره‌ی فهرست
        self.assertIn("Tehran", listing)

    def test_no_trades_in_the_off_session(self):
        from bot import gap_backtest
        res = gap_backtest.run("XAUUSD", gappy_m1(3000), "1", days=None)
        self.assertTrue(res["closed"])
        self.assertNotIn("Off", {t["session"] for t in res["closed"]})
        self.assertTrue(any(t.get("reason") == "off" for t in res["skipped"]))     # ۲۲ تا ۲۴ UTC بیرون از سشن‌ها
        self.assertIn("Not taken (Off session", gap_backtest.report_text(res))

    def test_trade_picture(self):
        from bot import gap_backtest
        from bot.gap_pictures import caption, trade_picture
        m1 = gappy_m1(3000)
        m5 = m1.resample("5min", label="left", closed="left").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        res = gap_backtest.run("XAUUSD", m1, "1", days=None)
        t = next(t for t in res["closed"] if t["r"] < 0)
        self.assertEqual(trade_picture("XAUUSD", res["candles"], m5, t, t["num"])[:4], b"\x89PNG")
        self.assertIn(f"#{t['num']}", caption("XAUUSD", t, t["num"]))


class TestGapBacktestTimeframesAndPairs(unittest.TestCase):
    def test_menu_asks_pair_then_m1_m5_m15(self):
        tg = make_bot()
        tg.ask_backtest(7)
        pairs = [b.callback_data for row in tg.bot.send_message.call_args.kwargs["reply_markup"].keyboard for b in row]
        self.assertEqual(pairs, [f"sxbp:{s}" for s in config.STRUCTURE_SYMBOLS] + ["sxa"])
        tg.ask_backtest(7, "EURUSD")
        tfs = [b.callback_data for row in tg.bot.send_message.call_args.kwargs["reply_markup"].keyboard for b in row]
        self.assertEqual(tfs, ["sxb:EURUSD:1", "sxb:EURUSD:5", "sxb:EURUSD:15"])

    def test_m15_on_a_major(self):
        tg = make_bot()
        calls = []
        df = gappy_m1().copy()
        df.index = pd.date_range("2026-10-01", periods=len(df), freq="15min", tz="UTC")

        def fake(sym, n, m, interval=None, timeout=20):
            calls.append((sym, interval))
            return df

        with mock.patch.object(telegram_bot, "get_closed_candles", fake):
            tg.send_gap_backtest(7, "EURUSD", "15")
        self.assertEqual(calls, [("EURUSD", "15")])                               # M15: بدون M5
        texts = [c.args[1] for c in tg.bot.send_message.call_args_list]
        txt = next(t for t in texts if "GAP BACKTEST" in t)
        self.assertIn("EURUSD · M15", txt)
        tg.bot.send_media_group.assert_not_called()                                 # عکس باخت‌ها فقط برای M1
        btns = [b.callback_data for row in tg.bot.send_message.call_args.kwargs["reply_markup"].keyboard for b in row]
        self.assertEqual(btns, ["sxr:EURUSD:15:T", "sxb:EURUSD:15", "sxbp:EURUSD", "sxbp"])


class TestRiseSharpDropLowRange(unittest.TestCase):
    """GBPUSD M1: صعود، ریزش تند، رنج پایین — نباید کل نمودار یک رنج بازشونده دیده شود."""
    def test_rise_spike_down_then_range(self):
        for seed in range(8):
            r = np.random.default_rng(seed)
            a = np.linspace(0, 100, 250) + np.cumsum(r.normal(0, 1.2, 250)) * 0.6
            b = np.linspace(a[-1], 10, 25) + r.normal(0, 1.2, 25)
            d = np.clip(10 + np.cumsum(r.normal(0, 1.2, 225)) * 0.4, -5, 25)
            ph, _ = structure3.segment(np.r_[a, b, d])
            names = [(p["type"], p["side"]) for p in ph]
            self.assertEqual(names[0], ("CHANNEL", 1), (seed, names))
            self.assertIn(("SPIKE", -1), names, (seed, names))
            self.assertEqual(names[names.index(("SPIKE", -1)) + 1], ("RANGE", 0), (seed, names))


class TestGapAlerts(unittest.TestCase):
    """هشدار زنده‌ی گپ طلا: عکس با بسته شدن کندل ۳، پیام وقتی ورود خورد."""
    FLAT = [(4000.0, 4000.5, 3999.5, 4000.2)] * 35            # کندل‌های بی‌گپ قبل از ستاپ
    SELL = [(4010, 4011, 4008, 4008.5), (4008.5, 4008.6, 4001, 4001.5), (4001.5, 4005, 4000, 4000.5),
            (4000.5, 4002, 3999, 3999.5), (3999.5, 4002.5, 3999.4, 4002.2)]

    def frame(self, rows):
        o, h, l, c = zip(*rows)
        return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c},
                            index=pd.date_range("2026-11-16 10:00", periods=len(rows), freq="1min", tz="UTC"))

    def test_gap_picture_only(self):
        from bot.gap_alerts import GapAlerter
        rows = self.FLAT + self.SELL
        a = GapAlerter("XAUUSD")
        self.assertEqual(a.poll(self.frame(rows[:36])), [])               # اولین بار: فقط شروع
        ev = a.poll(self.frame(rows[:39]))                                # کندل ۳ بسته شد (۳۸)، ۳۹ در حال تشکیل
        self.assertEqual([k for k, _ in ev], ["gap"])
        g = ev[0][1]
        self.assertEqual((g["side"], g["gap_hi"], g["gap_lo"]), (-1, 4008, 4005))
        cap = a.gap_caption(g)
        self.assertIn("SELL gap", cap)
        self.assertNotIn("Entry", cap)
        self.assertNotIn("TP", cap)
        self.assertAlmostEqual(g["sl"], 4011.01)                    # سوینگ‌های: سقف کندل ۱ از هر دو همسایه بالاتر
        self.assertIn("SL 4011.01", cap)
        self.assertEqual(a.picture(g)[:4], b"\x89PNG")
        self.assertEqual(a.poll(self.frame(rows[:39])), [])               # همان داده: تکراری نیست
        self.assertEqual(a.poll(self.frame(rows[:41])), [])               # بعدش: پیام ورود نیست

    def test_gaps_with_the_5min_gap_after_its_entry(self):
        from bot.gap_alerts import M5TradeWatch, GapAlerter
        from bot.runner import to_m5
        R = TestRunner()
        UP = [(3996.5, 4002.2, 3996.4, 4001.8), (4001.8, 4001.9, 3999.0, 3999.1)]   # ورود ۵ دقیقه (4002.01) در 10:45
        rows = R.rows(UP + [(3999.1, 3999.3, 3998.8, 3999.0)] * 3 + [(3999.0, 4006.5, 3998.9, 4006.2)] + [(4006, 4006, 4005, 4005)] * 2)
        df = R.frame(rows)
        T = lambda m: pd.Timestamp(f"2026-11-16 10:{m:02d}", tz="UTC")
        w = M5TradeWatch()
        w.update(df.iloc[:45])
        w.new_gap({"side": -1, "t1": T(30), "t3": T(40)}, to_m5(df.iloc[:45]))
        self.assertAlmostEqual(w.ctx["fill"], 4006.0)                   # کف کندل ۱ گپ فروش ۵ دقیقه
        ev = lambda side, m: {"side": side, "t3": T(m)}
        w.update(df.iloc[:46])
        self.assertIsNone(w.hint(ev(-1, 45)))                           # ورود ۵ دقیقه هنوز نخورده
        info = w.entry_info(ev(-1, 45))                                 # اولین هم‌جهت: «هنوز نخورده» + سطح فعلی
        self.assertIsNone(info["trig"])
        self.assertAlmostEqual(info["level"], 4002.01)
        self.assertIsNotNone(w.entry_info(ev(-1, 46)))                   # هر گپ هم‌جهت (کاربر، ۲۳ نوامبر)
        g0 = dict(ev(-1, 45), gap_hi=4001, gap_lo=4000, leg=1, session="London", sl=4002, m5_entry=info)
        self.assertIn("NOT triggered yet", GapAlerter().gap_caption(g0))
        w.update(df.iloc[:48])                                          # ورود در 10:45
        self.assertEqual(w.ctx["trig"], T(45))
        self.assertEqual(w.hint(ev(-1, 47)), "with")
        self.assertEqual(w.hint(ev(-1, 48)), "with")                    # هر گپ هم‌جهت، نه فقط اولی
        self.assertIsNone(w.hint(ev(1, 48)))                            # خلاف جهت: برچسب TP ندارد
        self.assertEqual(w.entry_info(ev(1, 48))["entry"], 4002.01)     # ولی وضعیت ورود ۵ دقیقه را دارد
        w.update(df.iloc[:52])                                          # 10:50 تا 4006.5 بالا رفت: گپ پر شد
        self.assertTrue(w.ctx["done"])
        self.assertIsNone(w.hint(ev(-1, 51)))
        g = dict(ev(-1, 47), gap_hi=4001, gap_lo=4000, leg=1, session="London", sl=4002, m5_hint="with")
        self.assertIn("likely TP", GapAlerter().gap_caption(g))

    def test_range_boxes_in_the_alert_and_the_off_switch(self):
        from bot.ranges import nearest_range
        rng = np.random.default_rng(4)
        n = 200
        c = np.r_[np.linspace(4000, 4030, 120), 4030 + 0.8 * np.sin(np.linspace(0, 6 * np.pi, 80))] + rng.normal(0, .1, n)
        o = np.r_[c[0], c[:-1]]
        df = pd.DataFrame({"Open": o, "High": np.maximum(o, c) + .4, "Low": np.minimum(o, c) - .4, "Close": c},
                          index=pd.date_range("2026-11-23 08:00", periods=n, freq="1min", tz="UTC"))
        r = nearest_range(df)
        self.assertIsNotNone(r)
        self.assertTrue(r["live"])
        self.assertGreater(r["s"], 110)                                 # فقط بخش رنج، نه بالا رفتن قبلش
        self.assertLess(r["bot"], 4029.6); self.assertGreater(r["top"], 4030.4)
        tg = make_bot()
        tg.alert_chats, tg.range_off = {1, 2}, {2}
        from bot.gap_alerts import GapAlerter
        rows = self.FLAT + self.SELL
        a = GapAlerter("XAUUSD")
        df2 = self.frame(rows[:36])
        tg.alert_tick(a, df2)
        tg.alert_tick(a, self.frame(rows[:39]))
        caps = {k.args[0]: k.kwargs["caption"] for k in tg.bot.send_photo.call_args_list}
        self.assertEqual(set(caps), {1, 2})
        self.assertNotIn("📦", caps[2])                                 # خاموش: مثل قبل
        with mock.patch.object(telegram_bot, "RANGE_OFF_FILE", os.devnull):
            tg.toggle_ranges(2)
        self.assertNotIn(2, tg.range_off)

    def test_swing_stop_with_equal_lows(self):
        from bot.gap_alerts import GapAlerter
        a = GapAlerter("XAUUSD")
        t = list(range(8))
        l = [3511.0, 3510.5, 3509.8, 3509.8, 3510.2, 3511.0, 3512.0, 3513.0]   # «ب» و «ج» کف برابر = یک سوینگ
        h = [x + 1 for x in l]
        g = a.swing_sl(h, l, t, 7, 1)
        self.assertAlmostEqual(g["sl"], 3509.79)
        self.assertEqual(g["sl_t"], 2)                                  # از قدیمی‌ترین کندل گروه
        l2 = [3511.0, 3510.5, 3509.8, 3509.8, 3509.5, 3511.0, 3512.0, 3513.0]  # گروه هم‌کف سوینگ نیست
        self.assertAlmostEqual(a.swing_sl([x + 1 for x in l2], l2, t, 7, 1)["sl"], 3509.49)

    def test_btc_weekend_gaps_go_to_bell_subscribers(self):
        rows = self.FLAT + self.SELL
        tg = make_bot()
        tg.alert_chats = {7}
        from bot.gap_alerts import GapAlerter, M5GapAlerter

        def frame_at(start, k):                                       # شنبه به وقت تهران (سشن Off)
            o, h, l, c = zip(*rows[:k])
            return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c},
                                index=pd.date_range(start, periods=k, freq="1min", tz="UTC"))
        sat = pd.Timestamp("2026-11-21 10:00", tz="UTC")
        b1, b5 = GapAlerter("BTCUSD", sessions=False), M5GapAlerter("BTCUSD", sessions=False)
        with mock.patch("bot.gap_alerts.live_candles", side_effect=lambda *a, **k: frame_at(sat, n[0])), \
                mock.patch("bot.gap_alerts.m5_candles", return_value=None):
            n = [36]
            tg.btc_tick(b1, b5, now=sat)
            n = [39]
            tg.btc_tick(b1, b5, now=sat)
        self.assertEqual(tg.bot.send_photo.call_count, 1)
        cap = tg.bot.send_photo.call_args.kwargs["caption"]
        self.assertIn("BTCUSD M1", cap)
        self.assertNotIn("trend", cap)                                # برچسب روند حذف شد
        self.assertIn("Weekend", cap)
        tg.bot.send_photo.reset_mock()
        mon = pd.Timestamp("2026-11-23 10:00", tz="UTC")              # دوشنبه: هیچ
        with mock.patch("bot.gap_alerts.live_candles") as lc:
            tg.btc_tick(b1, b5, now=mon)
            lc.assert_not_called()
        self.assertEqual(tg.bot.send_photo.call_count, 0)
        self.assertEqual(M5GapAlerter("BTCUSD").gap_caption({"side": -1}), "🔴 Bearish gap · BTCUSD")
        self.assertEqual(M5GapAlerter().gap_caption({"side": 1}), "🟢 Bullish gap")

    def test_with_or_against_the_trend_without_naming_the_indicator(self):
        from bot.gap_alerts import GapAlerter
        rows = self.FLAT + self.SELL
        a = GapAlerter("XAUUSD")
        a.poll(self.frame(rows[:36]))
        g = a.poll(self.frame(rows[:39]))[0][1]
        idx = pd.date_range(end=g["t3"] - pd.Timedelta(minutes=5), periods=300, freq="5min", tz="UTC")
        down = pd.DataFrame({"Close": np.linspace(4100, 4000, 300)}, index=idx)     # M5 نزولی
        up = pd.DataFrame({"Close": np.linspace(3900, 4000, 300)}, index=idx)       # M5 صعودی
        self.assertEqual(a.trend(g, down), 1)                                        # فروش در روند نزولی
        self.assertEqual(a.trend(g, up), -1)
        self.assertIsNone(a.trend(g, None))
        # کندل ۵ دقیقه‌ی در حال تشکیل هم حساب می‌شود (عدد هیستوگرام همین لحظه): پرش بزرگ قیمت علامت را عوض می‌کند
        g2 = dict(g, t3=g["t3"] + pd.Timedelta(minutes=2), close3=5000.0)
        flat = pd.DataFrame({"Close": [4000.0] * 299 + [3999.0]}, index=idx)
        self.assertEqual(a.trend(dict(g2, close3=None), flat), 1)
        self.assertEqual(a.trend(g2, flat), -1)
        g["trend"] = 1
        self.assertIn("With the trend", a.gap_caption(g))
        g["trend"] = -1
        cap = a.gap_caption(g)
        self.assertIn("Against the trend", cap)
        self.assertNotIn("MACD", cap.upper())
        self.assertNotIn("EMA", cap.upper())

    def test_no_alerts_in_the_off_session(self):
        from bot.gap_alerts import GapAlerter
        rows = self.FLAT + self.SELL
        o, h, l, c = zip(*rows)
        df = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c},       # 22:00 UTC دوشنبه = بیرون هر سه سشن
                          index=pd.date_range("2026-11-16 21:30", periods=len(rows), freq="1min", tz="UTC"))
        a = GapAlerter("XAUUSD")
        a.poll(df.iloc[:36])
        self.assertEqual(a.poll(df.iloc[:39]), [])
        self.assertEqual(a.poll(df.iloc[:40]), [])

    def test_button_turns_alerts_on_and_sends_to_subscribers(self):
        from bot.gap_alerts import GapAlerter
        tg = make_bot()
        tg.alert_chats = set()
        with mock.patch.object(telegram_bot, "ALERT_FILE", os.devnull):
            tg.toggle_alerts(7)
        self.assertIn(7, tg.alert_chats)
        rows = self.FLAT + self.SELL
        a = GapAlerter("XAUUSD")
        tg.alert_tick(a, self.frame(rows[:36]))
        tg.alert_tick(a, self.frame(rows[:39]))
        tg.alert_tick(a, self.frame(rows[:41]))
        self.assertEqual(tg.bot.send_photo.call_count, 1)
        self.assertNotIn("Entry", str(tg.bot.send_message.call_args_list[1:]))
        with mock.patch.object(telegram_bot, "ALERT_FILE", os.devnull):
            tg.toggle_alerts(7)
        self.assertNotIn(7, tg.alert_chats)


class TestRunner(unittest.TestCase):
    """رانر: گپ ۵ دقیقه، بعد اولین گپ هم‌جهت ۱ دقیقه بعد از بسته شدن کندل سوم ۵ دقیقه → یک هشدار."""
    @staticmethod
    def m5_as_m1(o, h, l, c):                           # یک کندل ۵ دقیقه‌ی نزولی به‌صورت ۵ کندل ۱ دقیقه
        m = (o + c) / 2
        return [(o, h, m, m), (m, m, l, l + 0.1), (l + 0.1, c, l + 0.1, c), (c, c, c, c), (c, c, c, c)]

    def rows(self, after):
        flat = [(4000, 4000.4, 3999.6, 4000.2) if k % 2 else (4000.2, 4000.4, 3999.6, 4000) for k in range(30)]
        m5 = (self.m5_as_m1(4010, 4011, 4006, 4006.5) + self.m5_as_m1(4006.5, 4006.6, 3998, 3998.5)
              + self.m5_as_m1(3998.5, 4002, 3996, 3996.5))      # گپ فروش ۵ دقیقه: کف 4006 > سقف 4002
        return flat + m5 + after

    PULL = [(3996.5, 3998, 3996.4, 3997.8), (3997.8, 3999, 3997.7, 3998.9)]
    GAP1 = [(3998.9, 3999.5, 3998.0, 3998.1), (3998.1, 3998.2, 3995, 3995.2), (3995.2, 3997.0, 3994.5, 3994.6)]

    def frame(self, rows):
        o, h, l, c = zip(*rows)
        return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c},
                            index=pd.date_range("2026-11-16 10:00", periods=len(rows), freq="1min", tz="UTC"))

    def run_all(self, rows):
        from bot.runner import RunnerWatcher
        w = RunnerWatcher()
        out = w.poll(self.frame(rows[:31]))
        for k in range(32, len(rows) + 1):
            out += w.poll(self.frame(rows[:k] + [rows[-1]]))
        return w, out

    def test_one_alert_after_the_5min_gap(self):
        later = [(3994.6, 3996, 3994.5, 3995.9)] + self.GAP1        # یک گپ فروش ۱ دقیقه‌ی دیگر بعدش
        w, ev = self.run_all(self.rows(self.PULL + self.GAP1 + later))
        self.assertEqual(len(ev), 1)                                # فقط اولین گپ ۱ دقیقه
        e = ev[0][1]
        self.assertEqual(e["side"], -1)
        self.assertEqual(e["t1"], pd.Timestamp("2026-11-16 10:30", tz="UTC"))
        self.assertEqual(e["m1_t3"], pd.Timestamp("2026-11-16 10:49", tz="UTC"))
        self.assertAlmostEqual(e["sl1"], 3999.51)
        self.assertAlmostEqual(e["sl5"], 4011.01)
        cap = w.caption(e)
        self.assertIn("Possible runner", cap)
        self.assertNotIn("5-min", cap)
        self.assertAlmostEqual(e["tp"], 3993.01)                   # ورود ۵ دقیقه 4002.01، حد ضرر 4011.01 → ۱:۱
        self.assertIn("Possible TP: 3993.01", cap)
        self.assertEqual(w.picture(e)[:4], b"\x89PNG")

    def test_m1_gaps_inside_the_5min_gap_do_not_count(self):
        w, ev = self.run_all(self.rows(self.PULL))                   # گپ ۱ دقیقه فقط داخل کندل‌های ۵ دقیقه
        self.assertEqual(ev, [])

    def test_5min_stop_broken_first_cancels(self):
        spike = [(3996.5, 4012, 3996.4, 3997.8)]                     # از حد ضرر ۵ دقیقه رد شد
        w, ev = self.run_all(self.rows(spike + self.PULL + self.GAP1))
        self.assertEqual(ev, [])

    def test_button_and_sending(self):
        from bot.runner import RunnerWatcher
        tg = make_bot()
        tg.runner_chats = set()
        with mock.patch.object(telegram_bot, "RUNNER_FILE", os.devnull):
            tg.toggle_runner(9)
        self.assertIn(9, tg.runner_chats)
        rows = self.rows(self.PULL + self.GAP1)
        w = RunnerWatcher()
        tg.runner_tick(w, self.frame(rows[:31]))
        for k in range(32, len(rows) + 1):
            tg.runner_tick(w, self.frame(rows[:k] + [rows[-1]]))
        self.assertEqual(tg.bot.send_photo.call_count, 1)
        self.assertIn("Possible runner", tg.bot.send_photo.call_args.kwargs["caption"])

    def test_5min_gap_picture_for_runner_subscribers(self):
        from bot.gap_alerts import M5GapAlerter
        tg = make_bot()
        tg.runner_chats = {9}
        rows = self.rows(self.PULL + self.GAP1 + [(3994.6, 3995, 3994, 3994.5)] * 6)
        a = M5GapAlerter()
        tg.m5gap_tick(a, self.frame(rows[:31]))
        for k in range(32, len(rows) + 1):
            tg.m5gap_tick(a, self.frame(rows[:k] + [rows[-1]]))
        self.assertEqual(tg.bot.send_photo.call_count, 1)                   # گپ فروش ۵ دقیقه (10:30–10:40)
        self.assertEqual(tg.bot.send_photo.call_args.kwargs["caption"], "🔴 Bearish gap")

    UP = [(3996.5, 4002.2, 3996.4, 4001.8), (4001.8, 4001.9, 3999.0, 3999.1)]   # ورود ۵ دقیقه = 4002.01 خورد

    def test_after_5min_entry_alert_while_trade_is_not_moving(self):
        back = [(3999.1, 4001.6, 3999.0, 4001.5)]
        gap = [(4001.5, 4002.0, 4000.8, 4000.9), (4000.9, 4001.0, 3999.6, 3999.7), (3999.7, 4000.5, 3999.5, 3999.6)]
        w, ev = self.run_all(self.rows(self.UP + back + gap))
        self.assertEqual(len(ev), 1)                                # ریسک 9؛ بسته شدن 3999.6 → فقط 0.27R سود
        e = ev[0][1]
        self.assertAlmostEqual(e["entry"], 4002.01)
        self.assertAlmostEqual(e["tp"], 3993.01)

    def test_after_5min_entry_no_alert_if_trade_already_in_profit(self):
        far = [(3999.1, 3999.2, 3995.0, 3995.1)]                    # 4002.01 − 3995 ≈ 0.77R سود
        gap = [(3995.1, 3995.6, 3994.8, 3994.9), (3994.9, 3995.0, 3993.0, 3993.1), (3993.1, 3994.5, 3992.9, 3993.0)]
        w, ev = self.run_all(self.rows(self.UP + far + gap))
        self.assertEqual(ev, [])

    def test_5min_tp_ends_the_setup(self):
        tp = [(3999.1, 3999.2, 3992.9, 3993.0), (3993.0, 3999.0, 3992.9, 3998.9)]   # سود ۱:۱ = 3993.0 خورد
        w, ev = self.run_all(self.rows(self.UP + tp + self.PULL + self.GAP1))
        self.assertEqual(ev, [])


class TestLastLegAgainstTheChannel(unittest.TestCase):
    def test_fall_after_a_bull_channel_is_not_called_bull(self):
        rng = np.random.default_rng(2)
        up = []
        x = 100.0
        for k in range(5):                                           # کانال صعودی با پولبک
            up += list(np.linspace(x, x + 6, 20)) + list(np.linspace(x + 6, x + 3, 10))
            x += 3
        fall = list(np.linspace(up[-1], up[-1] - 10, 30))              # ریزش زیر آخرین کف، بدون پولبک
        c = np.array(up + fall) + rng.normal(0, 0.05, len(up) + len(fall))
        ph, _ = structure3.segment(c)
        self.assertEqual(ph[-1]["side"], -1)                            # پایه‌ی آخر نزولی است، نه «کانال صعودی»


class TestLegFilterAndAllPairs(unittest.TestCase):
    def test_leg_3_is_not_taken(self):
        from bot import gap
        skipped = []
        with mock.patch.object(gap, "leg_number", lambda *a: 3):
            ts = gap.trades(*candles(TestGapSetup.SELL), sym="XAUUSD", skipped=skipped)
        self.assertEqual([t for t in ts if t.get("entry_i") is not None], [])
        self.assertEqual([t["reason"] for t in skipped], ["leg"])
        with mock.patch.object(gap, "leg_number", lambda *a: 3):
            ts = gap.trades(*candles(TestGapSetup.SELL), sym="XAUUSD", max_leg=0)          # همه‌ی لگ‌ها
        self.assertEqual(ts[0]["entry_i"], 4)

    def test_report_shows_leg_filter_and_comparison(self):
        from bot import gap_backtest
        m1 = gappy_m1(6000)
        m5 = m1.resample("5min", label="left", closed="left").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        res = gap_backtest.run("XAUUSD", m1, "1", m5=m5)
        self.assertTrue(all(t.get("leg", 1) <= 2 for t in res["closed"]))
        txt = gap_backtest.report_text(res)
        self.assertIn("legs 1–2 only", txt)
        self.assertIn("Not taken (leg 3+)", txt)
        self.assertIn("Same data with all legs", txt)

    def test_all_pairs_24h_table(self):
        tg = make_bot()
        m1 = gappy_m1(3000)
        m5 = m1.resample("5min", label="left", closed="left").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()

        def fake(sym, n, m, interval=None, timeout=20):
            if sym == "EURUSD":
                return None                                                          # یک جفت بدون داده
            return m1 if interval == "1" else m5

        class Now:                                                                   # thread همزمان برای تست
            def __init__(self, target, daemon=None):
                self.t = target

            def start(self):
                self.t()

        import threading
        with mock.patch.object(telegram_bot, "get_closed_candles", fake), mock.patch.object(threading, "Thread", Now):
            tg.send_all_pairs(7)
        txt = tg.bot.send_message.call_args.args[1]
        self.assertIn("ALL PAIRS", txt)
        self.assertIn("With the M5 filter", txt)
        self.assertIn("Without the M5 filter", txt)
        for sym in config.STRUCTURE_SYMBOLS:
            self.assertIn(sym, txt)
        self.assertIn("EURUSD    no data", txt)
        self.assertIn("$1000", txt)
        self.assertLess(len(txt), 4096)


class TestPeriods(unittest.TestCase):
    def test_last_session_start(self):
        ts = lambda s: pd.Timestamp(s, tz="UTC")
        now = ts("2026-11-17 10:00")                                                 # سه‌شنبه
        self.assertEqual(config.last_session_start("T", now), ts("2026-11-17 00:00"))  # ۰۹:۰۰ توکیو
        self.assertEqual(config.last_session_start("L", now), ts("2026-11-17 08:00"))  # ۰۸:۰۰ لندن (زمستان)
        self.assertEqual(config.last_session_start("N", now), ts("2026-11-16 13:00"))  # دیروز ۰۸:۰۰ نیویورک
        self.assertEqual(config.last_session_start("L", ts("2026-11-16 07:00")), ts("2026-11-13 08:00"))  # دوشنبه صبح → جمعه
        self.assertEqual(config.last_session_start("L", ts("2026-07-14 09:00")), ts("2026-07-14 07:00"))  # تابستان

    def test_period_choice_and_since_london(self):
        from bot import gap_backtest
        tg = make_bot()
        tg.ask_period(7, "XAUUSD", "1")
        btns = [b.callback_data for row in tg.bot.send_message.call_args.kwargs["reply_markup"].keyboard for b in row]
        self.assertEqual(btns, ["sxr:XAUUSD:1:T", "sxr:XAUUSD:1:L", "sxr:XAUUSD:1:N"])
        m1 = gappy_m1(3000)                                                          # 16 Nov 00:00 → 18 Nov 02:00 UTC
        since = config.last_session_start("L", m1.index[-1])
        res = gap_backtest.run("XAUUSD", m1, "1", days=None, since=since, period="since the last London open")
        self.assertEqual(res["start"], since)                                         # از شروع لندن
        self.assertIn("since the last London open", gap_backtest.report_text(res))


class TestSessions(unittest.TestCase):
    def test_session_names(self):
        ts = lambda s: pd.Timestamp(s, tz="UTC")
        self.assertEqual(config.session_of(ts("2026-11-17 02:00")), "Tokyo")          # ۱۱:۰۰ توکیو
        self.assertEqual(config.session_of(ts("2026-11-17 08:30")), "Tokyo+London")   # ۱۷:۳۰ توکیو، ۰۸:۳۰ لندن
        self.assertEqual(config.session_of(ts("2026-11-17 14:00")), "London+NY")      # ۱۴:۰۰ لندن، ۰۹:۰۰ نیویورک
        self.assertEqual(config.session_of(ts("2026-11-17 19:00")), "NY")
        self.assertEqual(config.session_of(ts("2026-11-17 23:30")), "Off")
        self.assertEqual(config.session_of(ts("2026-07-14 09:30")), "London")         # تابستان: ۱۰:۳۰ لندن، ۱۸:۳۰ توکیو
        self.assertEqual(config.session_of(ts("2026-07-14 12:30")), "London+NY")      # تابستان: ۰۸:۳۰ نیویورک


class TestPollingSurvivesConflict(unittest.TestCase):
    def test_409_during_deploy_does_not_stop_the_bot(self):
        tg = make_bot()
        tg.bot.infinity_polling.side_effect = [Exception("Error code: 409. Conflict"), SystemExit]
        with mock.patch.object(telegram_bot.time, "sleep"), self.assertRaises(SystemExit):
            tg.run()
        self.assertEqual(tg.bot.infinity_polling.call_count, 2)            # بعد از 409 دوباره وصل شد


class TestEdgeAlerts(unittest.TestCase):
    """هشدار رسیدن قیمت به لبه‌ی رنج ۵ دقیقه (کاربر، ۲ دسامبر)."""
    RNG = dict(start=pd.Timestamp("2026-12-02 06:00", tz="UTC"), end=pd.Timestamp("2026-12-02 07:55", tz="UTC"),
               top=4010.0, bot=4000.0, top_visits=2, bot_visits=2)

    def m1(self, closes, start="2026-12-02 08:00"):
        t = pd.date_range(start, periods=len(closes) + 1, freq="1min", tz="UTC")
        c = np.r_[closes, closes[-1]].astype(float)
        return pd.DataFrame({"Open": c, "High": c + .2, "Low": c - .2, "Close": c}, index=t)

    def run_edge(self, path):
        from bot import edge_alerts
        ew = edge_alerts.EdgeWatch()
        out = []
        with mock.patch.object(edge_alerts, "live_range", lambda m5: dict(self.RNG)):
            src = lambda: pd.DataFrame({"Close": [4005.0]}, index=[pd.Timestamp("2026-12-02 07:55", tz="UTC")])
            base = [4005.0] * 40
            ew.poll(self.m1(base), src)                                   # اولین بار: فقط شروع
            for k in range(1, len(path) + 1):
                out += ew.poll(self.m1(base + path[:k]), src)
        return out

    def test_one_alert_per_visit_and_rearm_after_middle(self):
        up = [4006, 4008, 4009, 4009.5, 4008.5, 4009.2]                 # رسیدن به ناحیه‌ی بالا (از 4008) و ماندن آنجا
        back = [4007, 4004.5]                                            # کلوز زیر وسط (4005) → لبه دوباره فعال
        wait = [4006] * 10
        evs = self.run_edge(up + back + wait + [4009])
        self.assertEqual([e["side"] for e in evs], [1, 1])               # دو بار رسیدن به بالا = دو هشدار
        self.assertEqual(evs[0]["zone"], (4008.0, 4011.0))               # ناحیه: ۲۰٪ داخل + ۱۰٪ بیرون
        self.assertEqual([e["visit"] for e in evs], [3, 4])

    def test_no_second_alert_without_going_back_to_the_middle(self):
        evs = self.run_edge([4009, 4006, 4007] + [4006] * 12 + [4009])   # کلوز هرگز زیر وسط نرفت
        self.assertEqual(len(evs), 1)

    def test_bottom_zone_and_caption_has_no_buy_or_sell(self):
        from bot import edge_alerts
        evs = self.run_edge([4004, 4001.5])
        self.assertEqual(evs[0]["side"], -1)
        cap = edge_alerts.EdgeWatch().caption(evs[0])
        self.assertIn("BOTTOM", cap)
        self.assertIn("4000.00–4010.00", cap)
        self.assertNotIn("BUY", cap.upper())
        self.assertNotIn("SELL", cap.upper())
        self.assertTrue(edge_alerts.EdgeWatch().picture(evs[0]).startswith(b"\x89PNG"))

    def test_live_range_on_synthetic_m5(self):
        from bot import edge_alerts
        rs = np.random.default_rng(3)
        n = 200
        trend = np.r_[np.linspace(3900, 4000, 120), 4000 + 4 * np.sin(np.arange(80) / 3)]
        c = trend + rs.normal(0, .3, n)
        o = np.r_[c[0], c[:-1]]
        t = pd.date_range("2026-12-01", periods=n, freq="5min", tz="UTC")
        m5 = pd.DataFrame({"Open": o, "High": np.maximum(o, c) + 2, "Low": np.minimum(o, c) - 2, "Close": c}, index=t)
        r = edge_alerts.live_range(m5)
        self.assertIsNotNone(r)
        self.assertTrue(r["bot"] < 3995 and r["top"] > 4005, r)


class TestStructAlerts(unittest.TestCase):
    """هشدار تغییر ساختار ۵ دقیقه (کاربر، ۲ دسامبر)."""

    def run_states(self, states, closes):
        """states: برای هر کندل ۵ دقیقه (رنج یا None، کانال side، اسپایک)؛ خروجی: متن رویدادها به ترتیب."""
        from bot import edge_alerts
        sw = edge_alerts.StructWatch(sessions=False)
        out = []
        base = pd.Timestamp("2026-12-02 08:00", tz="UTC")
        for k, ((rng, ch, sp), cl) in enumerate(zip(states, closes)):
            t5 = pd.date_range(base - pd.Timedelta(minutes=5 * 99), periods=100 + k, freq="5min", tz="UTC")
            m5 = pd.DataFrame({"Open": cl, "High": cl, "Low": cl, "Close": [4000.0] * (len(t5) - 1) + [cl]}, index=t5)
            n = min(len(m5), edge_alerts.M5_BARS)
            kk = dict(R=[], C=[dict(s=n - 10, e=n - 1, side=ch)] if ch else [],
                      S=[dict(s=98, e=n - 1, side=sp, lo=cl - 5, hi=cl)] if sp else [])
            t1 = pd.date_range(t5[-1] + pd.Timedelta(minutes=5), periods=31, freq="1min", tz="UTC")
            df1 = pd.DataFrame({"Open": cl, "High": cl, "Low": cl, "Close": cl}, index=t1)
            with mock.patch.object(edge_alerts, "classify5", lambda seg: kk), \
                    mock.patch.object(edge_alerts, "live_range", lambda m5: dict(rng) if rng else None):
                for ev in sw.poll(df1, lambda: m5):
                    out.append(ev["texts"])
        return out

    R = dict(start=pd.Timestamp("2026-12-02 06:00", tz="UTC"), end=None, top=4010.0, bot=4000.0,
             top_visits=0, bot_visits=0)

    def test_range_break_failed_break_and_channel(self):
        R = self.R
        states = [(None, 0, 0), (R, 0, 0), (R, 0, 0), (None, 0, 0), (R, 0, 0), (None, 0, 0), (None, 1, 0),
                  (None, 0, 0), (None, 1, 0)]
        closes = [4005, 4001, 4005, 3995, 4002, 3990, 3990, 3990, 3990]
        ev = self.run_states(states, closes)
        flat = [t for e in ev for t in e]
        self.assertIn("New M5 RANGE 4000.00–4010.00", flat[0])
        self.assertIn("BROKEN DOWN", flat[1])
        self.assertIn("Back inside", flat[2])
        self.assertIn("BROKEN DOWN", flat[3])
        self.assertIn("M5 CHANNEL UP", flat[4])
        self.assertEqual(len(flat), 5)                      # کانالی که لحظه‌ای دیده نشد دوباره خبر داده نمی‌شود

    def test_small_poke_outside_is_not_a_break(self):
        ev = self.run_states([(None, 0, 0), (self.R, 0, 0), (None, 0, 0)], [4005, 4005, 3998])   # ۲۰٪ بیرون < ۲۵٪
        self.assertEqual(len(ev), 1)

    def test_spike_once_and_picture(self):
        from bot import struct_picture
        ev = self.run_states([(None, 0, 0), (None, 0, 1), (None, 0, 1)], [4005, 4005, 4005])
        self.assertEqual(len(ev), 1)
        self.assertIn("M5 SPIKE UP", ev[0][0])
        rs = np.random.default_rng(2)
        c = 4000 + np.cumsum(rs.normal(0, .4, 600))
        o = np.r_[c[0], c[:-1]]
        t = pd.date_range("2026-12-02", periods=600, freq="1min", tz="UTC")
        m1 = pd.DataFrame({"Open": o, "High": np.maximum(o, c) + .3, "Low": np.minimum(o, c) - .3, "Close": c}, index=t)
        m5 = m1.resample("5min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"})
        png, now = struct_picture.draw(m1, m5, "test", zone=(c[-1] - 1, c[-1] + 1, 1))
        self.assertTrue(png.startswith(b"\x89PNG"))
        self.assertTrue(now.startswith("M1"))


if __name__ == "__main__":
    unittest.main()


class OteAlertTest(unittest.TestCase):
    """هشدار OTE ۱۵ دقیقه: آماده‌باش بعد از MSS، ورود وقتی M1 به سطح رسید (bot/ote_alerts.py)."""

    def test_ready_then_entry(self):
        import pandas as pd
        from bot.ote_alerts import OteWatch
        t0 = pd.Timestamp("2026-08-18 08:00", tz="UTC")          # لندن
        hi = [10, 11, 13, 12, 11.5, 12.5, 14, 15]
        lo = [9, 10, 11.5, 10.5, 10, 11, 12.5, 13.5]
        cl = [9.5, 10.8, 12, 11, 11, 12.2, 13.8, 14.8]
        n = len(hi)
        m15 = pd.DataFrame({"Open": cl, "High": hi, "Low": lo, "Close": cl},
                           index=[t0 + pd.Timedelta(minutes=15 * i) for i in range(n)])
        m15 = pd.concat([pd.DataFrame({"Open": [9.5] * 6, "High": [9.8] * 6, "Low": [9.2] * 6, "Close": [9.5] * 6},
                                      index=[t0 - pd.Timedelta(minutes=15 * (6 - i)) for i in range(6)]), m15])
        w = OteWatch(persist=False)
        now = m15.index[-1] + pd.Timedelta(minutes=16)
        ev = w.poll(m15, None, now)
        self.assertEqual([k for k, _ in ev], ["ready"])
        s = ev[0][1]
        self.assertEqual(s["side"], 1)
        self.assertAlmostEqual(s["entry"], 15 - 0.705 * (15 - 10), delta=0.011)
        self.assertAlmostEqual(s["sl"], 9.99)
        m1 = pd.DataFrame({"Open": [14], "High": [14.2], "Low": [s["entry"] - 0.05], "Close": [14]},
                          index=[m15.index[-1] + pd.Timedelta(minutes=17)])
        ev = w.poll(m15, m1, now + pd.Timedelta(minutes=2))
        self.assertEqual([k for k, _ in ev], ["entry"])
        self.assertIn("OTE", w.caption("entry", ev[0][1], now))

    def test_btc_ignores_sessions(self):
        """بیت‌کوین (sessions=False): در ساعت Off هم آماده‌باش می‌دهد؛ طلا نه."""
        import pandas as pd
        from bot.ote_alerts import OteWatch
        t0 = pd.Timestamp("2026-08-18 20:15", tz="UTC")          # now ≈ 23:46 UTC = Off برای طلا
        hi = [9.8] * 6 + [10, 11, 13, 12, 11.5, 12.5, 14, 15]
        lo = [9.2] * 6 + [9, 10, 11.5, 10.5, 10, 11, 12.5, 13.5]
        cl = [9.5] * 6 + [9.5, 10.8, 12, 11, 11, 12.2, 13.8, 14.8]
        m15 = pd.DataFrame({"Open": cl, "High": hi, "Low": lo, "Close": cl},
                           index=[t0 + pd.Timedelta(minutes=15 * i) for i in range(len(hi))])
        now = m15.index[-1] + pd.Timedelta(minutes=16)
        self.assertEqual(OteWatch(persist=False).poll(m15, None, now), [])
        ev = OteWatch("BTCUSD", sessions=False, persist=False).poll(m15, None, now)
        self.assertEqual([k for k, _ in ev], ["ready"])


class TestBias(unittest.TestCase):
    def test_uptrend_is_buy_and_band(self):
        import numpy as np
        from bot.bias import bias_state
        x = np.arange(60, dtype=float)
        lo = 100 + x - (x % 4 == 3) * 1.5        # higher lows with small pullbacks
        st = bias_state(lo + 2, lo, lo + 1)
        self.assertEqual(st["bias"], 1)
        self.assertLessEqual(st["lo"], st["hi"])


class EngineStatementTest(unittest.TestCase):
    """موتور ساختار کاربر (۱۴ دسامبر) و بازپخش استیتمنت روی داده‌ی ساختگی."""

    def test_engine_and_statement(self):
        import numpy as np
        import pandas as pd
        from bot.engine import engine_state
        from bot.bias_alerts import replay_trades, statement_text
        rng = np.random.default_rng(3)
        n = 3000
        idx = pd.date_range("2026-10-26 06:00", periods=n, freq="1min", tz="UTC")
        c = 4000 + np.cumsum(rng.normal(0, 0.4, n))
        o = np.r_[c[0], c[:-1]]
        hi = np.maximum(o, c) + rng.random(n) * 0.3
        lo = np.minimum(o, c) - rng.random(n) * 0.3
        m1 = pd.DataFrame({"Open": o, "High": hi, "Low": lo, "Close": c}, index=idx)
        m5 = m1.resample("5min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"})
        st = engine_state(m5["High"].values, m5["Low"].values, m5["Close"].values)
        self.assertIn(st["bias"], (-1, 0, 1))
        self.assertLessEqual(st["lo"], st["hi"])
        tr = replay_trades("XAUUSD", m1, m5)
        for x in tr:
            self.assertIn(x["res"], ("TP", "SL", "open"))
        txt = statement_text("XAUUSD", tr, idx[0], idx[-1])
        self.assertIn("This week", txt)


class PrefsTest(unittest.TestCase):
    """⚙️ تنظیمات هر چت (۱۴ دسامبر): ساعت تهران، نماد، ریسک به ریوارد."""

    def test_windows_rr_wants(self):
        import pandas as pd
        from bot.bias_alerts import in_windows, with_rr
        from bot.telegram_bot import Telegram
        t = pd.Timestamp("2026-12-14 12:30", tz="UTC")             # 16:00 تهران
        self.assertTrue(in_windows(t, ["15:30-17:30"]))
        self.assertFalse(in_windows(t, ["18:00-19:00"]))
        self.assertTrue(in_windows(t, ["23:00-17:00"]))            # از نیمه‌شب رد می‌شود
        g = with_rr({"side": -1, "entry": 100.0, "risk": 2.0}, 1.47)
        self.assertAlmostEqual(g["tp"], 97.06)
        tg = Telegram(None)
        tg.prefs = {}
        self.assertTrue(tg.wants(1, "XAUUSD", t, "London+NY"))
        self.assertFalse(tg.wants(1, "XAUUSD", t, "Off"))
        tg.prefs = {1: {"syms": ["XAUUSD"], "hours": {"XAUUSD": ["18:00-19:00"]}, "rr": 2.0}}
        self.assertFalse(tg.wants(1, "XAUUSD", t, "London+NY"))
        self.assertFalse(tg.wants(1, "US30", t, "London+NY"))
        self.assertTrue(tg.wants(1, "XAUUSD", pd.Timestamp("2026-12-14 14:45", tz="UTC"), "Off"))


class PrefsRRTest(unittest.TestCase):
    """ریسک به ریوارد جدا برای هر نماد و جواب تایپ‌شده بعد از دکمه (۱۴ دسامبر)."""

    def test_rr_per_symbol(self):
        from bot.telegram_bot import Telegram

        class FB:
            def send_message(self, *a, **k):
                pass
        tg = Telegram(None)
        tg.bot, tg.prefs = FB(), {}
        tg._save_json = lambda *a: None
        self.assertEqual(tg.rr_of(5, "XAUUSD"), 1.0)
        tg.awaiting[5] = ("rr", "XAUUSD")
        self.assertTrue(tg.take_typed(5, "۱٫۴۷"))
        self.assertEqual(tg.rr_of(5, "XAUUSD"), 1.47)
        self.assertEqual(tg.rr_of(5, "US30"), 1.0)
        tg.awaiting[5] = ("hours", "US30")
        tg.take_typed(5, "18:00-19:00")
        self.assertEqual(tg.pref(5)["hours"]["US30"], ["18:00-19:00"])
        self.assertNotIn(5, tg.awaiting)
        tg.prefs[6] = {"rr": 2.0}                          # نسخه‌ی قبلی: یک عدد
        self.assertEqual(tg.rr_of(6, "US30"), 2.0)
