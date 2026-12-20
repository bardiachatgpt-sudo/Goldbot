# Book notes: "Quantitative Trading Strategies Using Python" (Peng Liu, Apress 2023, 10 ch.)
User sent the epub 20 Dec ("check this"). Not in the repo. Read the chapter texts.

- Level: introductory textbook. Daily US stocks via yfinance (GOOG, MSFT, AAPL, Dow 30), no intraday data.
- Ch1–4: what quant trading is, order types, limit order book data, futures pricing/contango, returns
  (1+R, log returns, annualising), volatility, Sharpe ratio.
- Ch5 trend following: SMA / EMA crossovers on daily prices (Apple 2022). Ch6 momentum: rank Dow 30 stocks by past
  monthly return, long the winners / short the losers. Ch7 backtesting + max drawdown.
- Ch8 statistical arbitrage: pairs trading (GOOG/MSFT), cointegration + ADF stationarity test, trade the z-score of the
  spread; example +14.1% in one year. Ch9 Bayesian optimisation (Gaussian process, EI/UCB) of the pairs entry/exit
  thresholds to maximise the Sharpe ratio. Ch10 SVM / random forest / neural net predicting the pairs spread; the
  author shows a better-predicting model does NOT give a better return (overfitting).
- Weak points: no transaction costs / spread in the examples, optimised in-sample on one year (ch9 = textbook curve
  fitting), daily stocks only.
- Already done by us: max drawdown, R / compounding, train / test splits, ML on M1 (m1scan.py, no edge).
- Possibly new for us: pairs trading DOW vs NASDAQ (very correlated) — trade the spread of the two indices when it is
  stretched (z-score), market-neutral. Needs M1/M5 data of both from the user's broker. Not tested.
