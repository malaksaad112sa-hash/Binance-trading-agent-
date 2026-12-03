# TradeNuro AI — Safety Gate Specification

This document defines the minimum controls for the testnet-first milestone. Passing these checks is necessary, but not sufficient, for any later live-trading review.

## Current permitted modes

| Mode | Permitted behavior |
|---|---|
| `paper` | Public market data and local simulated fills only |
| `testnet` | Binance Spot Testnet account inspection and explicit non-executing order validation |
| `live` | Rejected by configuration; no production endpoint or live order method |

## Hard limits

- Binance host must be exactly `testnet.binance.vision` over HTTPS.
- Risk per trade must be greater than 0 and no more than 1% of equity.
- Daily loss limit must be greater than 0 and no more than 2%.
- Testnet mode requires Testnet-only API credentials stored outside Git.
- Order validation must be explicitly enabled and may only use Testnet's `POST /api/v3/order/test` endpoint.
- Paper mode must not load exchange credentials or expose an order client.
- API keys must never have withdrawal permission.

## Automated release gates

1. Unit tests reject live/production modes.
2. Unit tests reject production, lookalike, and non-HTTPS endpoints.
3. Unit tests reject risk limits outside the hard caps.
4. Unit tests reject Testnet mode without both credentials.
5. Unit tests reject order-validation enablement outside Testnet.
6. Unit tests verify the Testnet client has no live order-placement method.
7. GitHub Actions must pass on the target branch.
8. A human review must inspect the complete diff and workflow result before merging.

## Not yet authorized

- Real-money trading.
- Withdrawal or transfer permissions.
- Autonomous changes to risk limits.
- Strategy promotion based on training-period performance alone.
- Treating backtest or Testnet performance as proof of profitability.

A successful Testnet run validates connectivity and API behavior only. It does not establish that a strategy is profitable or safe for live capital.
