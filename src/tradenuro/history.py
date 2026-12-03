"""Read-only historical candle downloader using Binance's public market-data API."""
import time
import requests

PUBLIC_DATA_URL = "https://api.binance.com"


def fetch_historical_klines(symbol: str = "BTCUSDT", interval: str = "15m",
                            limit: int = 1000, timeout: int = 15) -> list[dict]:
    """Fetch up to 100,000 most-recent candles by paging backward from now.

    Uses only the public klines endpoint: no API key, signature, or trading method.
    """
    if not 1 <= limit <= 100000:
        raise ValueError("limit must be between 1 and 100000")
    rows: list[dict] = []
    end_time = None
    while len(rows) < limit:
        params = {"symbol": symbol.upper(), "interval": interval,
                  "limit": min(1000, limit - len(rows))}
        if end_time is not None:
            params["endTime"] = end_time
        response = requests.get(f"{PUBLIC_DATA_URL}/api/v3/klines", params=params, timeout=timeout)
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        normalized = [{
            "open_time": int(row[0]), "open": float(row[1]),
            "high": float(row[2]), "low": float(row[3]),
            "close": float(row[4]), "volume": float(row[5]),
            "close_time": int(row[6]),
        } for row in batch]
        rows = normalized + rows
        if len(batch) < params["limit"]:
            break
        end_time = int(batch[0][0]) - 1
        time.sleep(0.05)
    rows = rows[-limit:]
    now_ms = int(time.time() * 1000)
    return [row for row in rows if row["close_time"] < now_ms]
