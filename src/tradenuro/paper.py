"""Autonomous paper-trading engine. This module never sends exchange orders."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

from .risk import daily_loss_allowed, size_position
from .strategy import generate_signal

FEE_RATE = 0.001
SLIPPAGE_RATE = 0.0005
STOP_LOSS_PCT = 1.5


@dataclass
class PaperPortfolio:
    cash: float = 100.0
    position_qty: float = 0.0
    entry_price: float = 0.0
    stop_price: float = 0.0
    daily_start_equity: float = 100.0
    daily_date: str = ""
    trades: int = 0
    realized_pnl: float = 0.0
    last_signal: str = "HOLD"
    last_action: str = "INITIALIZED"

    @property
    def equity(self) -> float:
        return self.cash + self.position_qty * self.entry_price if self.position_qty else self.cash


class PaperEngine:
    def __init__(self, state_path: str = "data/paper_state.json", starting_capital: float = 100.0,
                 risk_pct: float = 0.5, max_daily_loss_pct: float = 2.0):
        self.state_path = Path(state_path)
        self.starting_capital = float(starting_capital)
        self.risk_pct = float(risk_pct)
        self.max_daily_loss_pct = float(max_daily_loss_pct)
        self.state = self._load()

    def _load(self) -> PaperPortfolio:
        if not self.state_path.exists():
            return PaperPortfolio(cash=self.starting_capital, daily_start_equity=self.starting_capital)
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        allowed = PaperPortfolio.__dataclass_fields__.keys()
        return PaperPortfolio(**{k: v for k, v in raw.items() if k in allowed})

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.state_path.with_suffix(".tmp")
        temp.write_text(json.dumps(asdict(self.state), indent=2), encoding="utf-8")
        temp.replace(self.state_path)

    def _reset_daily_anchor(self, now: datetime, mark_price: float) -> None:
        day = now.astimezone(timezone.utc).date().isoformat()
        if self.state.daily_date != day:
            self.state.daily_date = day
            self.state.daily_start_equity = self.state.cash + self.state.position_qty * mark_price

    def run_cycle(self, closed_candles: list[dict], now: datetime | None = None) -> dict:
        if len(closed_candles) < 22:
            raise ValueError("At least 22 closed candles are required")
        now = now or datetime.now(timezone.utc)
        closes = [float(c["close"]) for c in closed_candles]
        signal = generate_signal(closes)
        price = closes[-1]
        self._reset_daily_anchor(now, price)
        self.state.last_signal = signal.action
        action = "HOLD"
        marked_equity = self.state.cash + self.state.position_qty * price

        # Daily loss lock blocks new entries, but never blocks risk-reducing exits.
        daily_allowed = daily_loss_allowed(self.state.daily_start_equity, marked_equity,
                                           self.max_daily_loss_pct)
        if self.state.position_qty > 0:
            stop_hit = price <= self.state.stop_price
            if stop_hit or signal.action == "SELL":
                fill = price * (1 - SLIPPAGE_RATE)
                proceeds = self.state.position_qty * fill * (1 - FEE_RATE)
                cost_basis = self.state.position_qty * self.state.entry_price
                self.state.cash += proceeds
                self.state.realized_pnl += proceeds - cost_basis
                self.state.position_qty = 0.0
                self.state.entry_price = 0.0
                self.state.stop_price = 0.0
                self.state.trades += 1
                action = "PAPER_SELL_STOP" if stop_hit else "PAPER_SELL_SIGNAL"
            elif not daily_allowed:
                action = "DAILY_LOSS_LOCK_HOLD"
        elif not daily_allowed:
            action = "DAILY_LOSS_LOCK"
        elif signal.action == "BUY":
            entry = price * (1 + SLIPPAGE_RATE)
            stop = entry * (1 - STOP_LOSS_PCT / 100)
            decision = size_position(self.state.cash, entry, stop, self.risk_pct)
            if decision.allowed:
                qty = min(decision.quantity, self.state.cash / (entry * (1 + FEE_RATE)))
                if qty > 0:
                    cost = qty * entry * (1 + FEE_RATE)
                    self.state.cash -= cost
                    self.state.position_qty = qty
                    self.state.entry_price = entry
                    self.state.stop_price = stop
                    action = "PAPER_BUY"
        self.state.last_action = action
        self.save()
        return self.snapshot(price, action)

    def snapshot(self, mark_price: float, action: str | None = None) -> dict:
        market_value = self.state.position_qty * mark_price
        equity = self.state.cash + market_value
        return {
            "mode": "PAPER_ONLY",
            "action": action or self.state.last_action,
            "signal": self.state.last_signal,
            "mark_price": mark_price,
            "cash": round(self.state.cash, 8),
            "position_qty": round(self.state.position_qty, 8),
            "equity": round(equity, 8),
            "realized_pnl": round(self.state.realized_pnl, 8),
            "trades": self.state.trades,
            "stop_price": round(self.state.stop_price, 8),
        }
