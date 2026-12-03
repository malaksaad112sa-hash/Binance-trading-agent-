# TradeNuro AI

Safety-first cryptocurrency trading research scaffold. Development happens on `foundation/testnet-first`.

## Current milestone

- Market data and EMA/RSI research signal engine
- Binance Spot Testnet signed client for account inspection
- Exchange symbol/filter inspection
- Risk sizing and daily-loss safety checks
- Automated unit tests and GitHub Actions
- **Live trading locked; no live-order endpoint is implemented**
- Testnet order validation is available only through Binance's non-executing `POST /api/v3/order/test` method in the client; no actual order submission method exists.

## Configuration

1. Create a Binance Spot Testnet account and generate Testnet API credentials.
2. Copy `config.example.env` to `.env` on your own machine.
3. Put the Testnet API key and secret in the local `.env` only. Never commit credentials.
4. Set `TRADING_MODE=testnet` and keep `BINANCE_BASE_URL=https://testnet.binance.vision`.

Install and run:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -m tradenuro.testnet_check
```

Run the research market signal:

```bash
PYTHONPATH=src python -m tradenuro.market_check
```

Run automated tests:

```bash
PYTHONPATH=src pytest -q
```

## Hard safety constraints

- Only `https://testnet.binance.vision` is accepted by configuration and the signed client.
- `live` is not an accepted mode; production Binance endpoints are rejected.
- Never enable withdrawals on API keys. Use Testnet keys only.
- Keep `.env` private; the repository ignores it.
- Risk per trade is capped at 1%; daily loss limit is capped at 2%.
- The Testnet account probe is read-only. It does not submit an order.
- A Testnet pass does not establish profitability or authorize live trading.

## Roadmap

Historical backtesting -> paper portfolio ledger -> testnet order validation -> extended Testnet soak testing -> independent safety review. Live trading remains out of scope until every validation gate passes and the user separately approves.
