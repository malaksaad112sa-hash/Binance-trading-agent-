import pytest

from src.tradenuro import backtest


def make_candles(count=24):
    return [
        {"open_time": i * 900000, "open": 100.0, "high": 101.0,
         "low": 99.0, "close": 100.0, "close_time": i * 900000 + 899999}
        for i in range(count)
    ]


def test_backtest_uses_next_candle_open_and_accounts_for_costs(monkeypatch):
    calls = {"count": 0}

    class FakeSignal:
        def __init__(self, action):
            self.action = action

    def fake_signal(closes):
        calls["count"] += 1
        return FakeSignal("BUY" if len(closes) == 22 else "SELL")

    monkeypatch.setattr(backtest, "generate_signal", fake_signal)
    candles = make_candles()
    candles[22]["open"] = 100.0
    candles[22]["low"] = 99.0
    candles[23]["open"] = 110.0
    candles[23]["high"] = 111.0
    candles[23]["low"] = 109.0
    candles[23]["close"] = 110.0

    result = backtest.run_backtest(candles)
    assert result.trades == 1
    assert result.wins == 1
    assert result.ending_equity > 100
    assert result.fees_paid > 0
    assert len(result.trade_log) == 1
    assert result.trade_log[0]["exit_reason"] == "sell_signal"
    assert result.trade_log[0]["bars_held"] == 1
    assert result.trade_log[0]["net_pnl_usdt"] > 0
    assert calls["count"] == 2


def test_backtest_rejects_too_few_candles():
    with pytest.raises(ValueError, match="At least 23"):
        backtest.run_backtest(make_candles(22))


def test_backtest_stop_loss_is_triggered_by_intrabar_low(monkeypatch):
    class FakeSignal:
        action = "BUY"

    monkeypatch.setattr(backtest, "generate_signal", lambda closes: FakeSignal())
    candles = make_candles(24)
    candles[22]["low"] = 99.0
    candles[22]["open"] = 100.0
    candles[23]["low"] = 90.0
    result = backtest.run_backtest(candles)
    # Stop is reached within candle 22, with exit simulated at stop minus slippage.
    assert result.trades == 1
    assert result.trade_log[0]["exit_reason"] == "stop_loss"
    assert result.trade_log[0]["net_pnl_usdt"] < 0
    assert result.ending_equity < 100


def test_optional_slow_ema_slope_filter_blocks_weak_trend_entries(monkeypatch):
    class WeakSlopeSignal:
        action = "BUY"
        ema_slow_slope_pct = 0.01

    monkeypatch.setattr(backtest, "generate_signal", lambda closes: WeakSlopeSignal())
    result = backtest.run_backtest(make_candles(), min_slow_ema_slope_pct=0.02)
    assert result.trades == 0
    assert result.final_cash == pytest.approx(100.0)
