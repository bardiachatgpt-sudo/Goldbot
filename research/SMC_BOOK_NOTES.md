# "The Pure Price Action and Market Structure with the Smart Money Concept" (King James, 2022) — notes
User sent 6 Dec ("what does this say?"). 63 pages, mostly pictures, ~2,500 words. Author trades only EURUSD, NY session
3 h a day, ICMarkets, M1 entries with a 1.5–2 pip stop.

## Content
- Trade one instrument, one session (London/NY), backtest it with replay. Check high-impact news (Forex Factory);
  before news move the stop to break-even.
- Structure mapping: main trend vs counter-trend (pullbacks). Counter-trend is more impulsive → trade the main trend.
  Read HTF (H4, M15) before trading M1.
- Strong / weak highs and lows: a structural point is STRONG if the move from it broke the last opposite zone
  (supply/demand), WEAK if it rejected on it. CHoCH = the last strong low broken → series flips.
- Supply/demand zone = the last candle before an impulsive move that (1) left inefficiency (IFC = FVG/imbalance),
  (2) broke structure (BOS) or changed character (CHoCH), (+3) took liquidity. All three → high probability.
  Unmitigated zone (not touched again yet) = entry or TP. Use wicks as zone when needed.
- "Who's in control": price coming from an unmitigated supply → supply in control; don't buy demand without
  confirmation (a flip).
- Entries: (1) S/D zone limit; (2) S/D FLIP: new high, test of the last demand, fails to make HH, breaks the last demand
  impulsively leaving a new supply → sell limit at the new supply; (3) CHoCH entry (best when it breaks ≥ 2 zones);
  (4) continuation entry if the flip/CHoCH was missed. Equilibrium (50% of the zone) entry if the wick > 50% of the
  candle or if a 2-pip stop does not fit the zone.
- Plan: H4 direction + targets → M15 unmitigated zones → refine on M5 / M1 → wait for session → M1 entry.
- Liquidity: equal highs/lows (double/triple tops/bottoms), trendline liquidity ($$$); LQ grab = one impulsive move
  with a big wick; "favourite setup": demand broken → liquidity (equal highs) built under the supply → swept → sell
  from the supply.
- Risk 1% per trade; stop for the day after −2%; close before the session ends (never hold beyond one session).
- Management: after the next minor high breaks → stop to break-even; after each new high breaks → stop under the
  previous low (trailing, "this goes on and on"). Target = last unmitigated S/D zone.
- Spread: buffer both the limit entry and the stop by the spread.

## Already tested on gold (see GOLD_FINDINGS.md)
- FVG edge entries → lose (price goes through). M1 entries with tiny stops → lose on gold. M1 CHoCH → no edge.
  Sweep + MSS + FVG (ict.py SW 20 lh) → small edge, likely partly overfit. Who's-in-control / H4 bias ≈ ch.32 daily
  bias → no use. OTE M15 (similar idea: limit into the leg after a break) → the one that works.

## Testable and NEW
- Order-block zone (last candle before an impulsive BOS move with an FVG) as a LIMIT entry on M15, stop beyond the
  zone — close to OTE; compare.
- S/D flip setup on M15/M5.
- His trade management (BE after the next high breaks, then trail under each new swing low) applied to OTE M15.
- Daily stop after −2%; no holding beyond the session.
