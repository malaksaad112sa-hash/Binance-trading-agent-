"""Rule-based market regime classification for closed-candle research data."""
from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import pstdev
from typing import Sequence

from .strategy import ema


@dataclass(frozen=True)
class MarketRegime:
    name: str
    ema_slope_pct: float
    realized_volatility_pct: float
    reason: str


def classify_regime(
    closes: Sequence[float],
    *,
    trend_period: int = 21,
    slope_lookback: int = 5,
    volatility_lookback: int = 20,
    high_volatility_pct: float = 0.60,
    trend_threshold_pct: float = 0.15,
) -> MarketRegime:
    """Classify trend/range/volatility; thresholds are research defaults, not fitted."""
    minimum = max(trend_period, volatility_lookback + 1, slope_lookback + 1)
    if len(closes) < minimum:
        raise ValueError(f"At least {minimum} closes are required")
    values = [float(value) for value in closes]
    if any(not isfinite(value) or value <= 0 for value in values):
        raise ValueError("Closes must be finite positive prices")
    if high_volatility_pct <= 0 or trend_threshold_pct < 0:
        raise ValueError("Invalid regime thresholds")

    trend = ema(values, trend_period)
    prior = trend[-1 - slope_lookback]
    slope_pct = (trend[-1] / prior - 1.0) * 100.0
    returns = [(values[i] / values[i - 1] - 1.0) * 100.0
               for i in range(len(values) - volatility_lookback, len(values))]
    volatility_pct = pstdev(returns)

    if volatility_pct >= high_volatility_pct:
        name, reason = "high_volatility", "Realized volatility exceeds the defensive threshold"
    elif slope_pct >= trend_threshold_pct:
        name, reason = "trending_up", "Positive EMA slope exceeds the trend threshold"
    elif slope_pct <= -trend_threshold_pct:
        name, reason = "trending_down", "Negative EMA slope exceeds the trend threshold"
    else:
        name, reason = "ranging", "No material directional EMA slope detected"

    return MarketRegime(name, slope_pct, volatility_pct, reason)
