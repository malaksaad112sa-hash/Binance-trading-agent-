"""CLI for chronological strategy evaluation using public Binance candles."""
import argparse
import json

from .evaluation import run_chronological_evaluation
from .history import fetch_historical_klines


def main() -> None:
    parser = argparse.ArgumentParser(description="TradeNuro chronological evaluation")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="15m")
    parser.add_argument("--candles", type=int, default=5000)
    parser.add_argument("--capital", type=float, default=100.0)
    args = parser.parse_args()

    candles = fetch_historical_klines(args.symbol, args.interval, args.candles)
    report = run_chronological_evaluation(candles, starting_capital=args.capital)
    print(json.dumps(report.to_dict(), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
