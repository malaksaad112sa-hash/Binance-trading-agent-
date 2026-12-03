"""Historical, long-only spot backtester with next-candle execution.

Signals use candle closes and fill no earlier than the following candle open.
This is a simulation engine; it contains no exchange order client.
"""
from dataclasses import asdict, dataclass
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
    profit_factor: float | None
    fees_paid: float
    final_cash: float
    open_position_qty: float
    trade_log: list[dict]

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
    start_index: int = 21,
    end_index: int | None = None,
    min_slow_ema_slope_pct: float = 0.0,
) -> BacktestResult:
    rows = list(candles)
    if len(rows) < 23:
        raise ValueError("At least 23 candles are required for warmup and next-candle execution")
    if end_index is None:
        end_index = len(rows)
    if start_index < 21 or end_index > len(rows) or end_index - start_index < 2:
        raise ValueError("Evaluation window must start at index 21 or later and contain at least two candles")
    if starting_capital <= 0 or not 0 < risk_pct <= 1 or not 0 < max_daily_loss_pct <= 2:
        raise ValueError("Invalid capital or risk configuration")
    if min_slow_ema_slope_pct < 0:
        raise ValueError("Minimum EMA slope filter cannot be negative")
    if fee_rate < 0 or slippage_rate < 0 or not 0 < stop_loss_pct < 100:
        raise ValueError("Invalid fee, slippage, or stop-loss configuration")

    required = {"open", "high", "low", "close"}
    for row in rows:
        if not required.issubset(row):
            raise ValueError("Each candle must include open, high, low, and close")
        prices = [float(row[k]) for k in required]
        if min(prices) <= 0:
            raise ValueError("Candle prices must be positive")
        if float(row["high"]) < max(float(row["open"]), float(row["close"]), float(row["low"])):
            raise ValueError("Invalid candle: high is below another OHLC value")
        if float(row["low"]) > min(float(row["open"]), float(row["close"]), float(row["high"])):
            raise ValueError("Invalid candle: low is above another OHLC value")

    cash = float(starting_capital)
    qty = 0.0
    stop_price = 0.0
    entry_cost = 0.0
    daily_anchor = float(starting_capital)
    daily_key = None
    fees = 0.0
    closed_pnls: list[float] = []
    trade_log: list[dict] = []
    entry_index = -1
    entry_fill = 0.0
    entry_rsi = 0.0
    entry_ema_gap_pct = 0.0
    entry_slow_slope_pct = 0.0
    equity_curve: list[float] = [float(starting_capital)]

    def utc_day(row: dict, index: int) -> str:
        stamp = row.get("open_time")
        if stamp is None:
            return str(index // 96)
        return datetime.fromtimestamp(float(stamp) / 1000, tz=timezone.utc).date().isoformat()

    def mark(price: float, liquidation_value: bool = False) -> float:
        if qty <= 0:
            return cash
        if liquidation_value:
            return cash + qty * price * (1 - slippage_rate) * (1 - fee_rate)
        return cash + qty * price

    def close_position(raw_fill: float, exit_reason: str, exit_index: int) -> None:
        nonlocal cash, qty, stop_price, entry_cost, fees
        fill = raw_fill * (1 - slippage_rate)
        gross = qty * fill
        exit_fee = gross * fee_rate
        proceeds = gross - exit_fee
        fees += exit_fee
        net_pnl = proceeds - entry_cost
        closed_pnls.append(net_pnl)
        trade_log.append({
            "entry_index": entry_index,
            "exit_index": exit_index,
            "bars_held": exit_index - entry_index,
            "entry_price": round(entry_fill, 8),
            "exit_price": round(fill, 8),
            "entry_rsi": round(entry_rsi, 4),
            "entry_ema_gap_pct": round(entry_ema_gap_pct, 5),
            "entry_slow_ema_slope_pct": round(entry_slow_slope_pct, 5),
            "net_pnl_usdt": round(net_pnl, 8),
            "net_return_pct": round(net_pnl / entry_cost * 100, 4) if entry_cost else 0.0,
            "exit_reason": exit_reason,
        })
        cash += proceeds
        qty = 0.0
        stop_price = 0.0
        entry_cost = 0.0

    # A signal at close[i] may only trade at open[i+1].
    for i in range(start_index, end_index - 1):
        current = rows[i]
        next_bar = rows[i + 1]
        close = float(current["close"])
        day = utc_day(current, i)
        current_equity = mark(close, liquidation_value=True)
        if day != daily_key:
            daily_key = day
            daily_anchor = current_equity

        signal = generate_signal([float(x["close"]) for x in rows[: i + 1]])
        next_open = float(next_bar["open"])
        if qty > 0:
            next_low = float(next_bar["low"])
            if next_open <= stop_price:
                equity_curve.append(mark(next_open, liquidation_value=True))
                close_position(next_open, "stop_gap", i + 1)
            elif next_low <= stop_price:
                equity_curve.append(mark(stop_price, liquidation_value=True))
                close_position(stop_price, "stop_loss", i + 1)
            elif signal.action == "SELL":
                close_position(next_open, "sell_signal", i + 1)
            else:
                equity_curve.append(mark(next_low, liquidation_value=True))
        elif (daily_loss_allowed(daily_anchor, current_equity, max_daily_loss_pct)
              and signal.action == "BUY"
              and float(getattr(signal, "ema_slow_slope_pct", 0.0)) >= min_slow_ema_slope_pct):
            entry = next_open * (1 + slippage_rate)
            stop = entry * (1 - stop_loss_pct / 100)
            decision = size_position(current_equity, entry, stop, risk_pct)
            if decision.allowed:
                buy_qty = min(decision.quantity, cash / (entry * (1 + fee_rate)))
                gross = buy_qty * entry
                entry_fee = gross * fee_rate
                total_cost = gross + entry_fee
                if buy_qty > 0 and total_cost <= cash:
                    cash -= total_cost
                    qty = buy_qty
                    stop_price = stop
                    entry_cost = total_cost
                    entry_index = i + 1
                    entry_slow_slope_pct = float(getattr(signal, "ema_slow_slope_pct", 0.0))
                    entry_fill = entry
                    entry_rsi = float(getattr(signal, "rsi", 0.0))
                    signal_fast = float(getattr(signal, "ema_fast", 0.0))
                    signal_slow = float(getattr(signal, "ema_slow", 0.0))
                    entry_ema_gap_pct = (signal_fast / signal_slow - 1) * 100 if signal_slow else 0.0
                    entry_slow_slope_pct = float(getattr(signal, "ema_slow_slope_pct", 0.0))
                    fees += entry_fee
        equity_curve.append(mark(float(next_bar["close"]), liquidation_value=True))

    final_price = float(rows[end_index - 1]["close"])
    ending_equity = mark(final_price, liquidation_value=True)

    # Buy-and-hold enters at the same first executable candle as the strategy.
    bh_entry = float(rows[start_index + 1]["open"]) * (1 + slippage_rate)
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
    profit_factor = gains / losses_cash if losses_cash else (None if gains else 0.0)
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
        profit_factor=round(profit_factor, 4) if profit_factor is not None else None,
        fees_paid=round(fees, 8),
        final_cash=round(cash, 8),
        open_position_qty=round(qty, 10),
        trade_log=trade_log,
    )
