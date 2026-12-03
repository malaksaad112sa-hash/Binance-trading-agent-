# Strategy Intelligence Engine — Research Mode

## Purpose
A deterministic, regime-aware selector for completed candle closes. This is a research component only and is not connected to the paper portfolio, Testnet client, or any order path.

## Regime classifier
- `trending_up`: 21-period EMA slope over five bars is at least +0.15%.
- `trending_down`: the same slope is at most -0.15%.
- `ranging`: absolute slope is below 0.15%, provided volatility is not elevated.
- `high_volatility`: population standard deviation of the last 20 one-bar percentage returns is at least 0.60%; this classification takes priority over trend.

These are predeclared research thresholds, not optimized values or claims of predictive validity.

## Strategy routing
| Regime | Research strategy | Entry logic |
|---|---|---|
| Trending up | Trend following | EMA 9 > EMA 21, price > EMA 21, RSI 14 between 50 and 70 |
| Ranging | Mean reversion | Price at/below 20-bar lower 2-standard-deviation band and RSI <35 |
| High volatility | Defensive filter | HOLD; no new entries |
| Trending down | Capital preservation | HOLD; no new long entries in spot mode |

Mean-reversion exits are research signals only. They are not wired to a portfolio or order executor.

## Safety boundaries
- No API credentials or network access.
- No order execution or portfolio state mutation.
- No changes to risk limits.
- Only closed candle data should be supplied by callers.
- This selector is not promoted into the paper runner until it passes separate chronological, cost-stressed, walk-forward evaluation and code review.

## Interpretation
The selector is a hypothesis generator. Regime labels can lag, thresholds can fail across market conditions, and fees/slippage can erase apparent edges. No strategy is assumed profitable. All comparisons must include buy-and-hold, drawdown, trade count, fees, and untouched out-of-sample results.
