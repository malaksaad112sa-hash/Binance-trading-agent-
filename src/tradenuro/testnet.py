import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests

class BinanceTestnetClient:
    """Signed Spot Testnet client. Deliberately exposes no live-order endpoint."""
    def __init__(self, base_url: str, api_key: str, api_secret: str, timeout: int = 10):
        if not base_url.startswith("https://") or base_url.rstrip("/").split("//", 1)[-1].split("/", 1)[0] != "testnet.binance.vision":
            raise ValueError("Refusing non-Testnet Binance endpoint")
        if not api_key or not api_secret:
            raise ValueError("Testnet API key and secret are required")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._secret = api_secret.encode("utf-8")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": api_key})

    def _signed(self, method: str, path: str, params: dict | None = None):
        payload = dict(params or {})
        payload["timestamp"] = int(time.time() * 1000)
        payload.setdefault("recvWindow", 5000)
        query = urlencode(payload)
        payload["signature"] = hmac.new(self._secret, query.encode("utf-8"), hashlib.sha256).hexdigest()
        response = self.session.request(
            method, f"{self.base_url}{path}", params=payload, timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def account(self):
        return self._signed("GET", "/api/v3/account")

    def exchange_info(self, symbol: str):
        response = requests.get(
            f"{self.base_url}/api/v3/exchangeInfo",
            params={"symbol": symbol.upper()},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def test_order(self, symbol: str, side: str, order_type: str, quantity: str):
        """Ask Testnet to validate an order. Binance /order/test does not execute it."""
        if side not in {"BUY", "SELL"}:
            raise ValueError("side must be BUY or SELL")
        if order_type != "MARKET":
            raise ValueError("Only MARKET test-order validation is supported")
        if float(quantity) <= 0:
            raise ValueError("quantity must be positive")
        return self._signed("POST", "/api/v3/order/test", {
            "symbol": symbol.upper(), "side": side,
            "type": order_type, "quantity": quantity,
        })
