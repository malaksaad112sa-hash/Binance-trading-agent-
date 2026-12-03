from dataclasses import dataclass, field
import os

@dataclass(frozen=True)
class Settings:
    # Read environment at instance creation, after load_dotenv() has run.
    mode: str = field(default_factory=lambda: os.getenv("TRADING_MODE", "paper").lower())
    symbol: str = field(default_factory=lambda: os.getenv("SYMBOL", "BTCUSDT"))
    interval: str = field(default_factory=lambda: os.getenv("INTERVAL", "15m"))
    starting_capital: float = field(default_factory=lambda: float(os.getenv("STARTING_CAPITAL_USDT", "100")))
    risk_pct: float = field(default_factory=lambda: float(os.getenv("RISK_PER_TRADE_PCT", "0.5")))
    max_daily_loss_pct: float = field(default_factory=lambda: float(os.getenv("MAX_DAILY_LOSS_PCT", "2")))
    base_url: str = field(default_factory=lambda: os.getenv("BINANCE_BASE_URL", "https://testnet.binance.vision"))

    def validate(self) -> None:
        if self.mode not in {"paper", "testnet"}:
            raise ValueError("Only paper/testnet modes are enabled; live trading is locked.")
        if self.starting_capital <= 0:
            raise ValueError("Starting capital must be positive.")
        if not 0 < self.risk_pct <= 1:
            raise ValueError("Risk per trade must be >0 and <=1%.")
        if not 0 < self.max_daily_loss_pct <= 2:
            raise ValueError("Daily loss limit must be >0 and <=2%.")
