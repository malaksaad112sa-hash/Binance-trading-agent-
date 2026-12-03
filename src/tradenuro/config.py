from dataclasses import dataclass, field
import os
from urllib.parse import urlparse

@dataclass(frozen=True)
class Settings:
    # Environment values are read at instance creation, after load_dotenv().
    mode: str = field(default_factory=lambda: os.getenv("TRADING_MODE", "paper").lower())
    symbol: str = field(default_factory=lambda: os.getenv("SYMBOL", "BTCUSDT").upper())
    interval: str = field(default_factory=lambda: os.getenv("INTERVAL", "15m"))
    starting_capital: float = field(default_factory=lambda: float(os.getenv("STARTING_CAPITAL_USDT", "100")))
    risk_pct: float = field(default_factory=lambda: float(os.getenv("RISK_PER_TRADE_PCT", "0.5")))
    max_daily_loss_pct: float = field(default_factory=lambda: float(os.getenv("MAX_DAILY_LOSS_PCT", "2")))
    base_url: str = field(default_factory=lambda: os.getenv("BINANCE_BASE_URL", "https://testnet.binance.vision").rstrip("/"))
    api_key: str = field(default_factory=lambda: os.getenv("BINANCE_API_KEY", ""))
    api_secret: str = field(default_factory=lambda: os.getenv("BINANCE_API_SECRET", ""))
    enable_testnet_order_test: bool = field(default_factory=lambda: os.getenv("ENABLE_TESTNET_ORDER_TEST", "false").lower() == "true")

    def validate(self) -> None:
        if self.mode not in {"paper", "testnet"}:
            raise ValueError("Only paper/testnet modes are enabled; live trading is locked.")
        if urlparse(self.base_url).scheme != "https" or urlparse(self.base_url).hostname != "testnet.binance.vision":
            raise ValueError("Only https://testnet.binance.vision is permitted. Production endpoints are blocked.")
        if self.starting_capital <= 0:
            raise ValueError("Starting capital must be positive.")
        if not 0 < self.risk_pct <= 1:
            raise ValueError("Risk per trade must be >0 and <=1%.")
        if not 0 < self.max_daily_loss_pct <= 2:
            raise ValueError("Daily loss limit must be >0 and <=2%.")
        if self.mode == "testnet" and (not self.api_key or not self.api_secret):
            raise ValueError("Testnet mode requires Testnet API credentials in the local .env file.")
        if self.enable_testnet_order_test and self.mode != "testnet":
            raise ValueError("Order validation is permitted only in testnet mode.")
