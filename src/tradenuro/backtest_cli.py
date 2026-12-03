"""Run a historical backtest on public Binance candles. Simulation only."""
import argparse
import json

from .backtest import run_backtest
from .history import fetch_historical_klines


def main() -> None:
    parser = argparse.ArgumentParser(description="TradeNuro AI historical backtest (simulation only)")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="15m")
    parser.add_argument("--candles", type=int, default=5000,
                        help="Number of recent historical candles (max 100000)")
    parser.add_argument("--capital", type=float, default=100.0)
    parser.add_argument("--risk-pct", type=float, default=0.5)
    parser.add_argument("--daily-loss-pct", type=float, default=2.0)
    args = parser.parse_args()

    candles = fetch_historical_klines(args.symbol, args.interval, args.candles)
    if len(candles) < 23:
        raise SystemExit(f"Only {len(candles)} closed candles received; at least 23 are required.")
    result = run_backtest(candles, args.capital, args.risk_pct, args.daily_loss_pct)
    print(json.dumps({
        "symbol": args.symbol.upper(),
        "interval": args.interval,
        "candles_tested": len(candles),
        "simulation_only": True,
        "strategy": result.to_dict(),
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
