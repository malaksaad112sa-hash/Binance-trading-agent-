from datetime import datetime, timezone

from src.tradenuro.paper import PaperEngine


def candles(values):
    return [{"close": float(v)} for v in values]


def test_paper_engine_starts_with_configured_capital(tmp_path):
    engine = PaperEngine(str(tmp_path / "state.json"), starting_capital=100)
    result = engine.snapshot(50000)
    assert result["mode"] == "PAPER_ONLY"
    assert result["cash"] == 100
    assert result["equity"] == 100


def test_paper_engine_persists_state(tmp_path):
    path = tmp_path / "state.json"
    engine = PaperEngine(str(path), starting_capital=100)
    engine.run_cycle(candles([100 + i * 0.1 for i in range(60)]),
                     now=datetime(2026, 12, 3, tzinfo=timezone.utc))
    restored = PaperEngine(str(path), starting_capital=100)
    assert restored.state.daily_date == "2026-12-03"
    assert restored.state.cash <= 100


def test_paper_engine_requires_closed_candle_history(tmp_path):
    engine = PaperEngine(str(tmp_path / "state.json"))
    try:
        engine.run_cycle(candles([1, 2, 3]))
    except ValueError as exc:
        assert "22 closed candles" in str(exc)
    else:
        raise AssertionError("Insufficient candle history must be rejected")


def test_paper_mode_never_exposes_order_client(tmp_path):
    engine = PaperEngine(str(tmp_path / "state.json"))
    assert not hasattr(engine, "place_order")
    assert not hasattr(engine, "client")
