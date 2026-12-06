# Rayner Teo — "Price Action Trading Secrets" (2021, 137 pp.) — notes (6 Dec)

PDF is image-only (no text layer); read page by page. Not in the repo.

## What the book teaches
- Market structure = Wyckoff-style stages: accumulation / advancing / distribution / declining.
- S/R = AREAS not lines; candlestick patterns (hammer, engulfing, shooting star) as triggers.
- **MAEE** (reversal): Market structure → Area of value → Entry trigger (candle pattern) → Exits.
  Stop = 1 ATR beyond the level; target = nearest swing (or trail by previous day's high/low).
  Bonus: power move (big candles, no pullback) into the area; trigger candle ≥ 1.5 ATR closing near its end;
  the more significant the level, the stronger the reversal.
- **MBEE** (breakout): Market structure → Buildup (tight narrow-range candles under resistance) → buy-stop above
  → stop 1 ATR below the buildup, trail. Tips: don't trade into "traffic" (nearby S/R), the 20 MA should catch up
  with the buildup lows, tighter buildup = better.
- **DERR**: Develop plan, Execute, Record, Review (expectancy, ≥ 100 trades) — journaling.
- Advanced (pp. 101–116): pre-breakout (enter on a lower-TF rejection at the buildup low); trend types by
  pullback depth (strong ≤ 38% / 20 MA, healthy ≤ 50% / 50 MA, weak ≥ 62% / 200 MA); don't buy when price is far
  from the 50 MA; retracement legs getting bigger = trend weakening; daily ATR = exhaustion; trending vs
  mean-reverting markets (Unger test: always-in on previous-day high/low breaks); manage by the HTF stage;
  volatility cycles (quiet → big move).

## Overlap with what we already tested on gold
- Candle triggers at levels ≈ pinbar book (`pinbar.py`) → no edge M5–H4.
- Failed breakout / reversal at range edge ≈ `fakeout.py` → noise.
- Pullback depth: our OTE at 70.5% (his "weak trend" zone) is the ONLY robust edge; 38/50% were worse
  (`struct_ote_lvl.py`).
- New and untested: MBEE buildup breakout (tight NR consolidation + buy-stop), "trending vs mean-reverting" test
  on gold (Unger previous-day high/low), retracement-leg-size as weakening sign, distance from 50 MA filter on OTE.
