# TradeNuro research note: slow-EMA trend persistence filter

Date: 2026-12-03  
Branch: `foundation/testnet-first`  
Market sample: Binance BTCUSDT, 15-minute candles; chronological 60/20/20 split; 100 USDT segment capital.

## Hypothesis

A rising 21-period EMA may filter entries taken while the broader short-term trend is flat. The candidate requires the 21-period EMA to rise by at least 0.02% over the prior three completed candles before opening a new long position. Existing exits, sizing, fees, slippage, and daily-loss controls remain unchanged.

## Results used for the decision

| Segment | Variant | Return | Trades | Win rate | Profit factor | Max drawdown |
|---|---|---:|---:|---:|---:|---:|
| Training | Baseline | -7.5321% | 64 | 18.75% | 0.2385 | 7.9871% |
| Training | EMA slope candidate | -7.6662% | 63 | 17.46% | 0.2294 | 8.1205% |
| Validation | Baseline | -4.3663% | 22 | 13.64% | 0.2728 | 6.1734% |
| Validation | EMA slope candidate | -4.4405% | 22 | 13.64% | 0.2571 | 6.2462% |

## Decision

**Reject this candidate.** It underperformed the baseline on both training and validation return, profit factor, and drawdown. It did not reduce the validation trade count. It is not promoted to the default strategy.

The candidate was not run on the final out-of-sample holdout. That holdout remains reserved for a future strategy version only after a candidate has shown a defensible improvement on training and validation. No parameter sweep or automatic strategy promotion was performed.

## Operational status

Research-only. Paper mode remains the default. Testnet order validation remains separate and does not execute a trade. Live trading remains locked.
