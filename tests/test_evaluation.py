import pytest

from src.tradenuro.evaluation import run_chronological_evaluation
from src.tradenuro.backtest import run_backtest


def candles(count=200):
    result = []
    price = 100.0
    for i in range(count):
        # Deterministic alternating drift prevents a constant-price-only test.
        price *= 1.0008 if (i // 12) % 2 == 0 else 0.9992
        result.append({
            "open_time": i * 900000,
            "open": price * 0.999,
            "high": price * 1.002,
            "low": price * 0.998,
            "close": price,
            "close_time": i * 900000 + 899999,
        })
    return result


def test_evaluation_has_chronological_non_overlapping_segments():
    rows = candles()
    report = run_chronological_evaluation(rows)
    assert report.candles == 200
    assert report.train_end_index == 120
    assert report.validation_end_index == 160
    assert set(report.to_dict()) == {
        "candles", "train_end_index", "validation_end_index",
        "train", "validation", "out_of_sample", "cost_stress", "research_candidates",
    }
    assert set(report.cost_stress) == {"moderate", "severe"}
    assert report.cost_stress["moderate"]["starting_capital"] == 100
    assert report.cost_stress["severe"]["starting_capital"] == 100
    candidate = report.research_candidates["slow_ema_3bar_slope_min_0_02_pct"]
    assert candidate["holdout_evaluated"] is False
    assert candidate["training"]["starting_capital"] == 100
    assert candidate["validation"]["starting_capital"] == 100


def test_evaluation_reuses_prior_history_but_resets_segment_capital():
    rows = candles()
    report = run_chronological_evaluation(rows, starting_capital=100)
    assert report.train["starting_capital"] == 100
    assert report.validation["starting_capital"] == 100
    assert report.out_of_sample["starting_capital"] == 100


def test_evaluation_rejects_short_history():
    with pytest.raises(ValueError, match="At least 100"):
        run_chronological_evaluation(candles(99))


def test_backtest_window_ends_at_requested_boundary():
    rows = candles()
    first = run_backtest(rows, start_index=21, end_index=100)
    second = run_backtest(rows, start_index=21, end_index=120)
    assert first.ending_equity != second.ending_equity
