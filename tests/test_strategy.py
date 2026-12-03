import pytest
from src.tradenuro.strategy import ema, rsi, generate_signal

def test_ema_tracks_constant_series():
    assert ema([10.0] * 25, 9)[-1] == pytest.approx(10.0)

def test_rsi_all_gains_is_100():
    assert rsi(list(range(1, 20)), 14) == pytest.approx(100.0)

def test_signal_requires_sufficient_history():
    with pytest.raises(ValueError):
        generate_signal([1, 2, 3])

def test_signal_returns_allowed_action():
    values = [100 + i * 0.1 for i in range(60)]
    assert generate_signal(values).action in {"BUY", "SELL", "HOLD"}


def test_signal_reports_slow_ema_slope():
    values = [100.0 + i * 0.2 for i in range(60)]
    signal = generate_signal(values)
    assert signal.ema_slow_slope_pct > 0
