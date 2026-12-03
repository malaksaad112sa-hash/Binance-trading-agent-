"""Continuous paper-only runner. No API credentials or order endpoints are used."""
import os
import time
from dotenv import load_dotenv

from .config import Settings
from .market_data import BinanceMarketData
from .paper import PaperEngine


def main() -> None:
    load_dotenv()
    settings = Settings()
    settings.validate()
    if settings.mode != "paper":
        raise SystemExit("The autonomous runner is paper-only. Set TRADING_MODE=paper.")
    interval_seconds = max(60, int(os.getenv("POLL_SECONDS", "60")))
    data = BinanceMarketData()
    engine = PaperEngine(
        state_path=os.getenv("PAPER_STATE_PATH", "data/paper_state.json"),
        starting_capital=settings.starting_capital,
        risk_pct=settings.risk_pct,
        max_daily_loss_pct=settings.max_daily_loss_pct,
    )
    print("TradeNuro AI autonomous runner started | PAPER ONLY | no exchange orders")
    while True:
        try:
            candles = data.klines(settings.symbol, settings.interval, 200)
            # Exclude the newest candle because it may still be forming.
            result = engine.run_cycle(candles[:-1])
            print(result, flush=True)
        except Exception as exc:
            print(f"Cycle error: {type(exc).__name__}: {exc}", flush=True)
        time.sleep(interval_seconds)


if __name__ == "__main__":
    main()
