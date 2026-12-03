# TradeNuro AI

A safety-first cryptocurrency trading research scaffold. This branch starts in **paper mode** and supports a Binance Spot Testnet configuration path. It does not place orders.

## Current status

- Market: BTCUSDT, 15-minute candles (configuration only)
- Starting paper capital: 100 USDT
- Per-trade risk ceiling: 0.5% by default (hard cap 1%)
- Daily loss ceiling: 2%
- Live trading: deliberately locked
- Order execution: not implemented

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp config.example.env .env
PYTHONPATH=src python -m tradenuro.main
```

Run tests:

```bash
PYTHONPATH=src pytest -q
```

## Safety rules

1. Never put API keys in Git. Keep credentials in an untracked local `.env` file or a secrets manager.
2. Use Binance Spot Testnet credentials only during integration testing.
3. No withdrawal permission; no futures or leverage.
4. Do not enable live order execution until backtests, out-of-sample evaluation, testnet soak tests, exchange filters, duplicate-order protection, and a manual review are complete.
5. A strategy signal is not a guaranteed profitable trade.

## Architecture roadmap

Market data -> signal engine -> safety gate -> risk manager -> paper/testnet execution adapter -> portfolio ledger and alerts.

This repository is an engineering scaffold, not a promise of profit or an autonomous money manager.
