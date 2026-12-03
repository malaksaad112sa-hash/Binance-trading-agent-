import requests

class BinanceMarketData:
    def __init__(self, base_url: str = "https://testnet.binance.vision", timeout: int = 10):
        # Public market data is also available without API credentials.
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def klines(self, symbol: str = "BTCUSDT", interval: str = "15m", limit: int = 200):
        if not 2 <= limit <= 1000:
            raise ValueError("limit must be between 2 and 1000")
        response = requests.get(
            f"{self.base_url}/api/v3/klines",
            params={"symbol": symbol.upper(), "interval": interval, "limit": limit},
            timeout=self.timeout,
        )
        response.raise_for_status()
        rows = response.json()
        return [
            {
                "open_time": int(row[0]),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": float(row[5]),
                "close_time": int(row[6]),
            }
            for row in rows
        ]
