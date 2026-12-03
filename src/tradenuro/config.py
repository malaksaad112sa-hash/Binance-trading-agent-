from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    mode: str = os.getenv("TRADING_MODE", "paper").lower()
    symbol: str = os.getenv("SYMBOL", "BTCUSDT")
    interval: str = os.getenv("INTERVAL", "15m")
    starting_capital: float = float(os.getenv("STARTING_CAPITAL_USDT", "100"))
    risk_pct: float = float(os.getenv("RISK_PER_TRADE_PCT", "0.5"))
    max_daily_loss_pct: float = float(os.getenv("MAX_DAILY_LOSS_PCT", "2"))
    base_url: str = os.getenv("BINANCE_BASE_URL", "https://testnet.binance.vision")

    def validate(self) -> None:
        if self.mode not in {"paper", "testnet"}:
            raise ValueError("Only paper/testnet modes are enabled; live trading is locked.")
        if self.starting_capital <= 0:
            raise ValueError("Starting capital must be positive.")
        if not 0 < self.risk_pct <= 1:
            raise ValueError("Risk per trade must be >0 and <=1%.")
        if not 0 < self.max_daily_loss_pct <= 2:
            raise ValueError("Daily loss limit must be >0 and <=2%.")
