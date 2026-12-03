from .config import Settings
from .market_data import BinanceMarketData
from .strategy import generate_signal

def main() -> None:
    settings = Settings()
    settings.validate()
    feed = BinanceMarketData(settings.base_url)
    candles = feed.klines(settings.symbol, settings.interval, 200)
    closes = [candle["close"] for candle in candles[:-1]]  # ignore still-forming candle
    signal = generate_signal(closes)
    print(f"Symbol: {settings.symbol} | Interval: {settings.interval}")
    print(f"Last closed candle: {closes[-1]:.2f}")
    print(f"Signal: {signal.action} | RSI: {signal.rsi:.2f}")
    print(f"Reason: {signal.reason}")
    print("Read-only mode: no orders can be submitted.")

if __name__ == "__main__":
    main()
