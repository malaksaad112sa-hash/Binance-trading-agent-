"""Read-only historical candle downloader using Binance's public market-data API."""
import time
import requests

PUBLIC_DATA_URL = "https://api.binance.com"


def fetch_historical_klines(symbol: str = "BTCUSDT", interval: str = "15m",
                            limit: int = 1000, timeout: int = 15) -> list[dict]:
    """Fetch up to 100,000 recent candles with startTime pagination; never signs requests."""
    if not 1 <= limit <= 100000:
        raise ValueError("limit must be between 1 and 100000")
    page_size = min(1000, limit)
    rows: list[dict] = []
    start_time = None
    while len(rows) < limit:
        params = {"symbol": symbol.upper(), "interval": interval,
                  "limit": min(page_size, limit - len(rows))}
        if start_time is not None:
            params["startTime"] = start_time
        response = requests.get(f"{PUBLIC_DATA_URL}/api/v3/klines", params=params, timeout=timeout)
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        for row in batch:
            rows.append({
                "open_time": int(row[0]), "open": float(row[1]),
                "high": float(row[2]), "low": float(row[3]),
                "close": float(row[4]), "volume": float(row[5]),
                "close_time": int(row[6]),
            })
        if len(batch) < params["limit"]:
            break
        start_time = int(batch[-1][0]) + 1
        time.sleep(0.05)
    # The API may return the currently-forming candle; keep only fully closed bars.
    now_ms = int(time.time() * 1000)
    return [row for row in rows[:limit] if row["close_time"] < now_ms]
