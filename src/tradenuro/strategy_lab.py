"""Non-executing regime-aware strategy research selector.

This module only emits research signals. It has no exchange client, order
executor, credentials, portfolio mutation, or authority over risk settings.
"""
from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import mean
from typing import Sequence

from .regime import classify_regime
from .strategy import ema, rsi


@dataclass(frozen=True)
class ResearchSignal:
    action: str
    strategy: str
    regime: str
    price: float
    rsi: float
    reason: str


def select_research_signal(closes: Sequence[float]) -> ResearchSignal:
    if len(closes) < 30:
        raise ValueError("At least 30 closed candles are required")
    values = [float(value) for value in closes]
    if any(not isfinite(value) or value <= 0 for value in values):
        raise ValueError("Closes must be finite positive prices")

    regime = classify_regime(values)
    price = values[-1]
    momentum = rsi(values, 14)
    fast = ema(values, 9)[-1]
    slow = ema(values, 21)[-1]

    if regime.name == "high_volatility":
        return ResearchSignal("HOLD", "defensive_filter", regime.name, price, momentum,
                              "High volatility: stand aside; do not open a new position")

    if regime.name == "trending_up":
        if fast > slow and price > slow and 50 < momentum < 70:
            return ResearchSignal("BUY", "trend_following", regime.name, price, momentum,
                                  "Uptrend and momentum confirmation")
        return ResearchSignal("HOLD", "trend_following", regime.name, price, momentum,
                              "Uptrend lacks entry confirmation")

    if regime.name == "ranging":
        window = values[-20:]
        mid = mean(window)
        deviation = sqrt(sum((item - mid) ** 2 for item in window) / len(window))
        lower_band = mid - 2.0 * deviation
        upper_band = mid + 2.0 * deviation
        if price <= lower_band and momentum < 35:
            return ResearchSignal("BUY", "mean_reversion", regime.name, price, momentum,
                                  "Range regime: price below lower band with oversold RSI")
        if price >= upper_band and momentum > 65:
            return ResearchSignal("SELL", "mean_reversion", regime.name, price, momentum,
                                  "Range regime: price above upper band with overbought RSI")
        return ResearchSignal("HOLD", "mean_reversion", regime.name, price, momentum,
                              "Price has not reached a mean-reversion extreme")

    return ResearchSignal("HOLD", "capital_preservation", regime.name, price, momentum,
                          "Downtrend: no new long entries in spot research mode")
