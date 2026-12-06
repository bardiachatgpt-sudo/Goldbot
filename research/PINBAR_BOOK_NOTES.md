# 许佳聪 (Xu Jiacong) «裸K线交易法 · Price Action 全面详解» (2019, Chinese, 281 pp.) — notes
User sent 6 Dec ("what is this?"). "Naked K-line trading": no indicators, only key levels + candle signals.
Chapters: 80/20 rule, candles, trading system, Pinbar, key levels, the method (signal grading, profit room, entry/stop),
examples (gold, JPY, oil, CHF, EUR, silver), pyramiding, review, psychology.

## Signal = Pinbar (and its multi-candle forms)
- Pinbar = main wick > 2/3 of the whole candle; small opposite wick; body colour matters little.
- Engulfing and morning/evening star = "big Pinbars" (merged into one candle they form a Pinbar). Author likes
  engulfing best. Also: two small candles + one big candle larger than both together.
- "Left eye" = candle before; "right eye" = candle after. Signal confirmed when price breaks the Pinbar's high (buy) /
  low (sell); he enters at that break level.

## Key levels (most important part)
- Horizontal levels at clear TURNING POINTS (price turned and ran ≥ 4 candles or a big move), plus congestion zones
  (turning points rank higher). A zone, not a line. Polarity: broken resistance becomes support and vice versa.
- Stronger: bigger turning point (more candles around it / higher TF), closer to now, tested more times.
- Trend lines / channels only for trend strength, not for entries.

## Grading (2 required + ≥ 2 of 5 stars)
Required: (1) at a clear key level; (2) at a clear high/low = ≥ 3 trending candles before it and the signal is the
extreme; TF at least H4 (trend over ≥ 12 h); inside a range only at the range edge.
Stars: (1) prominent Pinbar (big vs nearby candles, not huge); (2) FALSE BREAKOUT of the level (author's favourite);
(3) body inside the left eye's range and signal bigger than the left eye; (4) with the bigger trend (pullback ≤ 61.8%);
(5) RR ≥ 1.5 from the break entry to the next key level, stop beyond the wick.

## Trade
- Entry at the break of the signal (or a retrace entry for better RR); stop beyond the wick; target = next key level
  (or 1–3 × signal height). Main TF H4 / daily. Pyramiding chapter: add on later signals in profit.

## Overlap with what we know
- Old bot had pin-bar setups (removed before 678dacb, in git history; never broker-tested).
- Gold: price usually goes THROUGH zones and small stops lose; H1/H4 signals with a wick stop are much bigger.
- Testable: Pinbar/engulfing at a horizontal turning-point level, after ≥ 3 trending candles, with false breakout, on
  H1 / H4 gold, break entry, stop beyond wick, target next level / 1R / 1.5R. Only ~11 months → few H4 trades.
