# Notes: "Unlocking Success in ICT 2022 Mentorship" (LumiTraders, 2023, 407 pp.)

The user sent this book on 4 Dec and asked me to read all of it. I read the text of all 33 chapters. The chart
pictures were not looked at one by one. These are my own notes, not the book's text. All times are New York local.
The examples are ES/NQ futures ("points").

## Core ideas
- **Price does only two things:** it seeks liquidity (old highs and lows) and it rebalances imbalances (FVGs).
- **External range liquidity** = the old high or low of the range. Once it is taken, price draws to **internal**
  liquidity (an FVG or OB inside the range). Once the internal liquidity is tagged, price draws to the external
  liquidity again. The usual pattern is: enter on internal liquidity, exit on external liquidity.
- **Liquidity sizes:** major (session, day, week, month highs and lows), medium (15m and 1h swings), minor (1–5m
  swings), plus EQH/EQL, range edges and trendlines.
- **Draw on liquidity (DOL)** for a day trader: PDH/PDL, PWH/PWL, session highs and lows, EQH/EQL.
- **Low-resistance liquidity run** is the target to aim for. **High-resistance liquidity** is harder to reach.
- **MSS (market structure shift):** price takes out the previous short-term high or low **quickly, with displacement
  and a candle close**, not just a wick. Structure means nothing without a narrative (draw, HTF, liquidity).
- **Displacement:** big, fast candles through structure that leave FVGs. **Lack of displacement** (a low taken with
  no big candle, then straight back inside) is an entry in the other direction.
- **FVG:** a 3-candle gap. The best ones form after a run on the opposite liquidity (a bearish FVG just above old
  highs). An FVG is an entry, a target, and a sign that sentiment has shifted.
- **Institutional swing points:**
  - Stop run / turtle soup: price trades to the level, or just short of it, then makes one more run, then reverses.
    Entry is on the retest of the MSS break point.
  - Failure swing.
- **Market structure (ch. 15):** STH/STL. An ITL is an STL with higher STLs on both sides; an ITH is the mirror.
  An LTL/LTH is the same idea one level up. Breaking an ITH or ITL is a *significant* break. Targets are fib standard
  deviations of the swing (−1.5, −2).
- **Premium / discount:** the 50% of the dealing range. **OTE** is the 62–79% retracement, with 70.5% as the
  "sweet spot". Buy in discount, sell in premium.
- **Block types:**
  - OB: the last opposite candle before the impulse. Respect its mean threshold (50% of the body).
  - Breaker: a failed OB after a stop run.
  - Mitigation block: a failure swing with no stop run.
  - Rejection block: wicks at a swing.
  - Propulsion block, vacuum block.
  - Breakaway gap = an FVG that stays open.
  - BPR / RDRB.
- **Time:**
  - Killzones: Asia 20–24, London 02–05, NY 07–10, London close 10–12, CBDR 14–20.
  - NY trading window 08:30–11:00. Silver bullet 10–11. PM session 13:30–16:00. Avoid lunch, 12:00–13:30.
- **Power of 3 (AMD):** accumulation near the open, then manipulation (the Judas swing against the day's
  direction), then distribution. On a buy day, buy below the midnight open / 08:30 open.
  - The weekly high or low usually forms Tuesday or Wednesday.
- **Sequence:** consolidation → expansion → retracement *or* reversal. Never consolidation → expansion → consolidation.
- **Daily bias:**
  - What was taken? What has not been taken yet?
  - PDH/PDL: a failure to displace through them frames a reversal.
  - ch. 32, using 3-candle daily swings: in a bullish stage (a daily swing high was broken), wait for a daily swing low.
    The next day, expect the 3rd candle's high to be traded through, and target the previous-day highs.
- **2022 model:**
  1. Price takes buyside or sellside liquidity.
  2. Price reverses with displacement and an FVG.
  3. The swing that is broken = MSS.
  4. Place a limit order in the FVG at or below the 50% fib of the displacement range.
  5. Use a solid RR.
- **Other models:**
  - ATM: a key high plus 2 short-term lows broken, then a retrace into the breaker.
  - MMXM: buy program → smart money reversal → sell program, graded in 25% quadrants.
  - CBDR deviations.
  - Asian range ±1–2 SD.
  - Monday range.
  - NWOG/NDOG.
  - IPDA 20/40/60-day ranges.
  - Avoid FOMC and the NFP Thursday/Friday.
- **Uncaveated claims** (for example, OTE "works 80% of the time") come with no data.

## Already tested on gold (see CLAUDE.md)
| Book idea | Our test | Result |
|---|---|---|
| Sweep → MSS → FVG retrace (2022 model) | `ict.py` | M1 SW20 lh +74R after spread (t≈2.2); FX negative; likely partly overfit |
| Killzones / silver bullet hours | `ict.py` | no help |
| Asian range Judas swing | `ict.py asia` | negative |
| Premium/discount of the leg | `ict.py` | gain only from the larger liq target |
| FVG retrace / IFVG / breakaway | `fvg3.py` | retrace + stop beyond the gap loses everywhere |
| Trend continuation FVG | `trendfvg.py` | ≈ 0 |
| MSS = M1 CHoCH with the gap | `choch_oos.py` | no edge out of sample |

## Tested 4 Dec (ictbook.py, ote_m1.py) — see CLAUDE.md
OTE on M15 (exits on M1): 1R 915 trades, ~59%, +161R, 10/11 months → the only clearly positive idea. Daily bias
(ch.32), Asian SD, midnight Judas, Tue/Wed weekly extremes: no edge on gold.

## Not tested yet (candidates, only if the user asks)
OTE 62–79% entry; the ch. 32 daily-swing bias (3-candle daily fractal + previous-day high/low raid); midnight/08:30
open as the manipulation filter; CBDR / Asian range standard deviations; ITH/ITL break as the MSS; NWOG; IPDA ranges.
