# OTE 15-minute gold strategy — full specification (prompt for another AI)

You are given a fully specified, mechanical trading strategy on gold (XAUUSD). Read every rule exactly; do not add
filters or change parameters unless asked. All rules use CLOSED candles only (no look-ahead).

## 1. Data
- Symbol: XAUUSD (spot gold), price step ("pipette") = 0.01 USD.
- Signal timeframe: M15 candles. Trade management/exits are checked on M1 candles inside each M15 candle.
- Backtest data used: broker MT5 export, M1 bars 2 Jan 2026 → 17 Nov 2026, with the broker spread per bar.
  Broker server time = New York time + 7 h (GMT+2/+3). M15 bars are built from M1 (left-labelled, left-closed).

## 2. Bullish setup (sells are the exact mirror: swap highs/lows and directions)
1. Swing high (3-candle fractal): candle j is a swing high when high[j] > high[j-1] and high[j] > high[j+1].
   It is known only after candle j+1 has closed. Keep only the most recent swing high.
2. MSS (market structure shift): the first M15 candle k whose CLOSE is above that swing high's high.
   At that moment (and only if no setup of this side is already waiting):
   - leg low L0 = the lowest low from the swing-high candle j up to and including candle k;
   - leg high H = high[k].
   - The used swing high is then cleared (a new swing high must form for the next MSS).
3. While the setup is waiting, after every newly closed M15 candle:
   - if that candle's low < L0 → cancel the setup;
   - if more than MAX_BARS candles have passed since candle k → cancel (MAX_BARS = 10; the original rule was 48);
   - otherwise H = max(H, high of that candle) (the leg high keeps following new highs).
4. Entry level (OTE): E = H − 0.705 × (H − L0), i.e. a 70.5% retracement of the leg. A BUY LIMIT order sits at E and is
   moved up whenever H grows.
5. Fill: the order is filled when price trades at least 0.10 USD below E ("strict fill"; a mere touch is not counted),
   checked on M1 candles. Entry price = E. Buys fill at the ask (spread added), sells at the bid.
   Only one waiting setup per side at a time; a new MSS on the same side is ignored while one is waiting.
6. Stop loss: SL = L0 − 0.01. Risk R = E − SL.
7. Take profit: TP = E + 1 × R (risk:reward 1:1).
8. Exit: whichever of SL or TP is hit first on M1 candles; if one M1 candle touches both, count it as a LOSS.
   If the fill candle itself also reaches SL, it is a loss.
9. Sessions: no new trades when the M15 candle is outside Tokyo (09–18 Tokyo time), London (08–17 London time) and
   New York (08–17 New York time) hours, DST-aware ("Off" session). Overlaps are allowed.
10. Position sizing: fixed % of balance per trade (0.5–1%), lot = risk money / (R in price × contract size).
11. Execution mode tested: one trade at a time (a new fill is skipped while a trade is open); also "all trades".

## 3. Results (gold, Jan–Nov 2026, after the broker spread, no commission)
| variant | trades | per week | win | total | avg per trade | max drawdown | months positive |
|---|---|---|---|---|---|---|---|
| MAX_BARS 48, one at a time | 811 | 17.8 | 59% | +129R | +0.16R | 12.6R | 10/11 |
| MAX_BARS 10, one at a time | 571 | 12.5 | 63% | +135R | +0.24R | 8.4R | 11/11 |
| MAX_BARS 10, M15 + H1 signals together, one at a time | 671 | 14.7 | 63% | +158R | +0.24R | 9.3R | 11/11 |
Median stop ≈ 8.5 USD. Sells were clearly better than buys in 2026 (possible bias of one year).
Same rules on M5 signals: smaller edge (+0.05–0.12R/trade); on H1: fewer trades, +0.23R/trade; on M1: no edge.
Shorter wait (bars from MSS to fill) was better in BOTH halves of the year: ≤3 bars +0.30R/trade, ≤10 +0.23R, ≤48 +0.14–0.19R.

## 4. Things already tested that did NOT help (do not re-propose without new evidence)
FVG inside the OTE zone (worse), entry at 38.2/50/61.8% instead of 70.5% (worse), RR 1.5 or 2 (lower and rougher),
half at 1R + rest at break-even (≈ same), daily-bias filter, kill-zone hours, a market-structure trend filter,
volatility position sizing, boosted-tree ML filter (worse than plain), M1 entry refinements with tight stops.
A logistic-regression meta-filter gave a small gain similar to the simple MAX_BARS = 10 rule.

## 5. Known caveats
- Only ~11 months of one year (2026) — all parameters were chosen on this data. The key test is 2025 (unseen).
- Fills of limit orders and slippage are idealised; commission not included.
- Backtest ≠ live: expect worse results live.

## 6. Your task
[Write here what you want the other AI to do, e.g. review the logic for errors / look-ahead, propose robustness
tests, write code for <platform>, or check the strategy on new data.]
