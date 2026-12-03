"""Historical, long-only spot backtester with next-candle execution.

Signals are calculated using a candle close and can only fill at the following
candle open. This avoids same-candle look-ahead. The engine is simulation-only.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Iterable

from .risk import daily_loss_allowed, size_position
from .strategy import generate_signal

FEE_RATE = 0.001
SLIPPAGE_RATE = 0.0005
STOP_LOSS_PCT = 1.5


@dataclass
class BacktestResult:
    starting_capital: float
    ending_equity: float
    total_return_pct: float
    buy_hold_return_pct: float
    max_drawdown_pct: float
    trades: int
    wins: int
    losses: int
    win_rate_pct: float
    profit_factor: float
    fees_paid: float
    final_cash: float
    open_position_qty: float

    def to_dict(self) -> dict:
        return asdict(self)


def run_backtest(
    candles: Iterable[dict],
    starting_capital: float = 100.0,
    risk_pct: float = 0.5,
    max_daily_loss_pct: float = 2.0,
    fee_rate: float = FEE_RATE,
    slippage_rate: float = SLIPPAGE_RATE,
    stop_loss_pct: float = STOP_LOSS_PCT,
) -> BacktestResult:
    rows = list(candles)
    if len(rows) < 23:
        raise ValueError("At least 23 candles are required for warmup and next-candle execution")
    if starting_capital <= 0 or not 0 < risk_pct <= 1 or not 0 < max_daily_loss_pct <= 2:
        raise ValueError("Invalid capital or risk configuration")
    if fee_rate < 0 or slippage_rate < 0 or not 0 < stop_loss_pct < 100:
        raise ValueError("Invalid fee, slippage, or stop-loss configuration")

    required = {"open", "high", "low", "close"}
    for row in rows:
        if not required.issubset(row):
            raise ValueError("Each candle must include open, high, low, and close")
        if min(float(row[k]) for k in required) <= 0:
            raise ValueError("Candle prices must be positive")

    cash = float(starting_capital)
    qty = 0.0
    entry_price = 0.0
    stop_price = 0.0
    entry_cost = 0.0
    daily_anchor = float(starting_capital)
    daily_key = None
    fees = 0.0
    closed_pnls: list[float] = []
    equity_curve: list[float] = [float(starting_capital)]

    def utc_day(row: dict, index: int) -> str:
        stamp = row.get("open_time")
        if stamp is None:
            return str(index // 96)  # deterministic fallback for 15m test data
        return datetime.fromtimestamp(float(stamp) / 1000, tz=timezone.utc).date().isoformat()

    def mark(price: float) -> float:
        return cash + qty * price

    def close_position(raw_fill: float) -> None:
        nonlocal cash, qty, entry_price, stop_price, entry_cost, fees
        fill = raw_fill * (1 - slippage_rate)
        gross = qty * fill
        exit_fee = gross * fee_rate
        proceeds = gross - exit_fee
        fees += exit_fee
        closed_pnls.append(proceeds - entry_cost)
        cash += proceeds
        qty = 0.0
        entry_price = 0.0
        stop_price = 0.0
        entry_cost = 0.0

    # At index i, signal sees data only through close[i]; execution occurs at open[i+1].
    for i in range(21, len(rows) - 1):
        current = rows[i]
        next_bar = rows[i + 1]
        close = float(current["close"])
        day = utc_day(current, i)
        current_equity = mark(close)
        if day != daily_key:
            daily_key = day
            daily_anchor = current_equity

        signal = generate_signal([float(x["close"]) for x in rows[: i + 1]])
        open_next = float(next_bar["open"])

        # Protective stop is evaluated on the next candle. If it gaps through
        # the stop, the simulated fill is the worse opening price.
        if qty > 0:
            next_open = float(next_bar["open"])
            next_low = float(next_bar["low"])
            if next_open <= stop_price:
                equity_curve.append(mark(next_open, liquidation_value=True))
                close_position(next_open)
            elif next_low <= stop_price:
                equity_curve.append(mark(stop_price, liquidation_value=True))
                close_position(stop_price)
            elif signal.action == "SELL":
                close_position(next_open)
            else:
                equity_curve.append(mark(next_low, liquidation_value=True))
        elif daily_loss_allowed(daily_anchor, current_equity, max_daily_loss_pct) and signal.action == "BUY":
            fill = open_next * (1 + slippage_rate)
            stop = fill * (1 - stop_loss_pct / 100)
            decision = size_position(current_equity, fill, stop, risk_pct)
            if decision.allowed:
                affordable = cash / (fill * (1 + fee_rate))
                buy_qty = min(decision.quantity, affordable)
                gross = buy_qty * fill
                entry_fee = gross * fee_rate
                total_cost = gross + entry_fee
                if buy_qty > 0 and total_cost <= cash:
                    cash -= total_cost
                    qty = buy_qty
                    entry_price = fill
                    stop_price = stop
                    entry_cost = total_cost
                    fees += entry_fee

        equity_curve.append(mark(float(next_bar["close"])))

    final_price = float(rows[-1]["close"])
    ending_equity = mark(final_price)
    # Buy-and-hold baseline uses the same entry/exit fee and slippage assumptions.
    bh_entry = float(rows[22]["open"]) * (1 + slippage_rate)
    bh_qty = starting_capital / (bh_entry * (1 + fee_rate))
    bh_exit = final_price * (1 - slippage_rate)
    buy_hold_equity = bh_qty * bh_exit * (1 - fee_rate)

    peak = equity_curve[0]
    max_dd = 0.0
    for value in equity_curve:
        peak = max(peak, value)
        if peak > 0:
            max_dd = max(max_dd, (peak - value) / peak * 100)

    gains = sum(p for p in closed_pnls if p > 0)
    losses_cash = abs(sum(p for p in closed_pnls if p < 0))
    profit_factor = gains / losses_cash if losses_cash else (float("inf") if gains else 0.0)
    trade_count = len(closed_pnls)
    wins = sum(p > 0 for p in closed_pnls)
    return BacktestResult(
        starting_capital=round(starting_capital, 8),
        ending_equity=round(ending_equity, 8),
        total_return_pct=round((ending_equity / starting_capital - 1) * 100, 4),
        buy_hold_return_pct=round((buy_hold_equity / starting_capital - 1) * 100, 4),
        max_drawdown_pct=round(max_dd, 4),
        trades=trade_count,
        wins=wins,
        losses=trade_count - wins,
        win_rate_pct=round(wins / trade_count * 100, 2) if trade_count else 0.0,
        profit_factor=round(profit_factor, 4) if profit_factor != float("inf") else profit_factor,
        fees_paid=round(fees, 8),
        final_cash=round(cash, 8),
        open_position_qty=round(qty, 10),
    )
