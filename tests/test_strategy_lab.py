import pytest

from src.tradenuro.regime import classify_regime
from src.tradenuro.strategy_lab import select_research_signal


def test_regime_detects_uptrend():
    values = [100 + i * 0.3 for i in range(60)]
    assert classify_regime(values).name == "trending_up"


def test_regime_detects_downtrend():
    values = [200 - i * 0.3 for i in range(60)]
    assert classify_regime(values).name == "trending_down"


def test_regime_detects_high_volatility():
    values = [100.0]
    for i in range(1, 80):
        values.append(values[-1] * (1.012 if i % 2 else 0.988))
    assert classify_regime(values).name == "high_volatility"


def test_regime_detects_range():
    values = [100 + (0.08 if i % 2 else -0.08) for i in range(60)]
    assert classify_regime(values).name == "ranging"


def test_regime_rejects_insufficient_or_invalid_data():
    with pytest.raises(ValueError):
        classify_regime([100.0] * 10)
    with pytest.raises(ValueError):
        classify_regime([100.0] * 29 + [float("nan")])


def test_strategy_lab_is_non_executing_and_returns_downtrend_hold():
    values = [200 - i * 0.3 for i in range(60)]
    signal = select_research_signal(values)
    assert signal.regime == "trending_down"
    assert signal.action == "HOLD"
    assert signal.strategy == "capital_preservation"


def test_strategy_lab_blocks_high_volatility():
    values = [100.0]
    for i in range(1, 80):
        values.append(values[-1] * (1.012 if i % 2 else 0.988))
    signal = select_research_signal(values)
    assert signal.regime == "high_volatility"
    assert signal.action == "HOLD"
    assert signal.strategy == "defensive_filter"


def test_strategy_lab_rejects_short_history():
    with pytest.raises(ValueError):
        select_research_signal([100.0] * 29)
