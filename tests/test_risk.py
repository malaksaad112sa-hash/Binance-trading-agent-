from src.tradenuro.risk import size_position, daily_loss_allowed

def test_position_size_respects_risk_budget():
    d = size_position(100, 50000, 49500, 0.5)
    assert d.allowed
    assert abs(d.quantity * (50000 - 49500) - 0.5) < 1e-9

def test_rejects_invalid_stop():
    assert not size_position(100, 50000, 50100, 0.5).allowed

def test_daily_loss_kill_switch():
    assert not daily_loss_allowed(100, 97, 2)
    assert daily_loss_allowed(100, 99, 2)
