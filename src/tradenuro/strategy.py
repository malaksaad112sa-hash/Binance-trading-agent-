from dataclasses import dataclass
from typing import Sequence

@dataclass(frozen=True)
class Signal:
    action: str
    price: float
    ema_fast: float
    ema_slow: float
    rsi: float
    reason: str
    ema_slow_slope_pct: float = 0.0

def ema(values: Sequence[float], period: int) -> list[float]:
    if period < 1 or len(values) < period:
        raise ValueError("Not enough values for EMA period")
    alpha = 2 / (period + 1)
    result = [float(values[0])]
    for value in values[1:]:
        result.append(alpha * float(value) + (1 - alpha) * result[-1])
    return result

def rsi(values: Sequence[float], period: int = 14) -> float:
    if period < 2 or len(values) <= period:
        raise ValueError("Not enough values for RSI period")
    changes = [float(values[i]) - float(values[i-1]) for i in range(1, len(values))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(changes)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    return 100 - (100 / (1 + avg_gain / avg_loss))

def generate_signal(closes: Sequence[float], fast_period: int = 9, slow_period: int = 21, rsi_period: int = 14) -> Signal:
    if fast_period >= slow_period:
        raise ValueError("fast_period must be less than slow_period")
    if len(closes) < max(slow_period + 1, rsi_period + 1):
        raise ValueError("Not enough candle history")
    fast = ema(closes, fast_period)
    slow = ema(closes, slow_period)
    momentum = rsi(closes, rsi_period)
    price = float(closes[-1])
    slope_lookback = 3
    slow_slope_pct = ((slow[-1] / slow[-1 - slope_lookback]) - 1) * 100 if len(slow) > slope_lookback and slow[-1 - slope_lookback] else 0.0
    # Conservative trend/momentum filter; this is a research signal, not a profit guarantee.
    if fast[-1] > slow[-1] and price > slow[-1] and 50 < momentum < 70:
        return Signal("BUY", price, fast[-1], slow[-1], momentum, "Uptrend with positive momentum", slow_slope_pct)
    if fast[-1] < slow[-1] and price < slow[-1] and 30 < momentum < 50:
        return Signal("SELL", price, fast[-1], slow[-1], momentum, "Downtrend with negative momentum", slow_slope_pct)
    return Signal("HOLD", price, fast[-1], slow[-1], momentum, "Trend/momentum conditions not aligned", slow_slope_pct)
