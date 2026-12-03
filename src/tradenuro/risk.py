from dataclasses import dataclass

@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    quantity: float = 0.0
    reason: str = ""

def size_position(equity: float, entry: float, stop: float, risk_pct: float) -> RiskDecision:
    if min(equity, entry, stop) <= 0 or stop >= entry:
        return RiskDecision(False, reason="Invalid equity/entry/stop values")
    if not 0 < risk_pct <= 1:
        return RiskDecision(False, reason="Risk must not exceed 1% per trade")
    risk_cash = equity * risk_pct / 100
    qty = risk_cash / (entry - stop)
    if qty * entry > equity:
        return RiskDecision(False, reason="Insufficient cash for spot position")
    return RiskDecision(True, qty, "Risk checks passed")

def daily_loss_allowed(start_equity: float, current_equity: float, max_loss_pct: float) -> bool:
    if start_equity <= 0 or not 0 < max_loss_pct <= 2:
        return False
    loss_pct = max(0.0, (start_equity - current_equity) / start_equity * 100)
    return loss_pct < max_loss_pct
