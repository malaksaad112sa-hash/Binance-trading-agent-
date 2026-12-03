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


## Autonomous paper mode (new)

The continuous paper runner reads public market candles, evaluates the research signal, simulates fills with conservative fee/slippage assumptions, tracks a local paper portfolio, enforces a stop-loss and daily drawdown lock, and persists state to `data/paper_state.json`. It never authenticates to Binance and never submits orders.

Run it locally after installing dependencies and setting `TRADING_MODE=paper`:

```bash
PYTHONPATH=. python -m src.tradenuro.paper_bot
```

Stop the process to end the loop. The default polling interval is 60 seconds (override with `POLL_SECONDS`). Paper results are simulations, not evidence of profitability. The Testnet client remains separate and has no actual order-placement method. Live mode remains blocked.


## Container deployment

A restartable, paper-only container is included. It has no Binance credentials, no write-capable exchange client, and stores its simulated ledger in a Docker-managed volume.

```bash
docker compose up -d --build
docker compose logs -f tradenuro-paper
```

The container is configured with `restart: unless-stopped`, a read-only application filesystem, and a persistent state volume. This is an operational deployment template; it does not mean a cloud server has been provisioned or that a process is currently running.


## Historical backtesting milestone

The backtester uses public Binance historical klines (read-only endpoint), evaluates the existing EMA 9/21 + RSI 14 signal at candle close, and fills at the next candle open. It models a 1.5% protective stop, 0.5% risk per trade by default, 2% daily loss lock, 0.10% fee per side, and 0.05% slippage per side. Open positions are marked at estimated liquidation value, including exit costs.

Run a 5,000-candle BTCUSDT 15-minute simulation:

```bash
PYTHONPATH=. python -m src.tradenuro.backtest_cli --symbol BTCUSDT --interval 15m --candles 5000 --capital 100
```

The report includes strategy return, buy-and-hold return, maximum drawdown, closed trades, win rate, profit factor, fees, and remaining open quantity. A null profit factor means there were profitable closed trades but no losing closed trades in that sample. Backtests are historical simulations, not predictions or proof of future profitability. They do not place exchange orders.


## Chronological out-of-sample evaluation

A separate evaluation command splits the candle history in chronological order: 60% training period, 20% validation period, and a final 20% untouched out-of-sample period. Each segment starts with fresh simulated capital, while its indicators retain earlier historical closes for warm-up. The data is never shuffled, and this stage does not optimize parameters against the final test segment.

Run it with:

```bash
PYTHONPATH=. python -m src.tradenuro.evaluation_cli --symbol BTCUSDT --interval 15m --candles 5000 --capital 100
```

The GitHub Actions workflow publishes a JSON report artifact. It also reruns the untouched out-of-sample segment under moderate and severe fee/slippage assumptions to expose cost sensitivity. Treat the final out-of-sample result as the key generalization check; a good training or validation result does not establish future profitability. The current strategy remains research-only, and live order placement remains unavailable.


### Trade-level diagnostics

Historical backtest reports now include a `trade_log` for each closed position: entry/exit candle indexes and prices, holding duration, entry RSI, EMA spread at entry, net P&L after modeled fees, net return, and exit classification (`sell_signal`, `stop_loss`, or `stop_gap`). This is intended to identify whether losses are concentrated in weak momentum entries, narrow trend spreads, or stop exits. Diagnostics are descriptive only; they do not automatically alter strategy parameters or authorize trading.


### Controlled trend-filter experiment

The evaluation workflow also compares the baseline with one predeclared trend-persistence candidate: a 21-period EMA rising by at least 0.02% over the prior three completed candles before a new long entry. Candidate metrics are produced for training and validation only. The final out-of-sample holdout is not evaluated for this candidate, and no parameter search or automatic promotion is performed. The candidate is research-only; baseline settings and paper/testnet safety gates remain unchanged.
