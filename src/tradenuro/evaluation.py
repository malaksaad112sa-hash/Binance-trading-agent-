"""Chronological train/validation/out-of-sample evaluation.

Each segment starts with fresh capital, while indicators retain all earlier
price history for warm-up. No parameter search or shuffling is performed.
"""
from dataclasses import asdict, dataclass
from typing import Iterable

from .backtest import BacktestResult, run_backtest


@dataclass
class EvaluationReport:
    candles: int
    train_end_index: int
    validation_end_index: int
    train: dict
    validation: dict
    out_of_sample: dict
    cost_stress: dict
    research_candidates: dict

    def to_dict(self) -> dict:
        return asdict(self)


def run_chronological_evaluation(
    candles: Iterable[dict],
    starting_capital: float = 100.0,
    risk_pct: float = 0.5,
    max_daily_loss_pct: float = 2.0,
    fee_rate: float = 0.001,
    slippage_rate: float = 0.0005,
    stop_loss_pct: float = 1.5,
) -> EvaluationReport:
    rows = list(candles)
    if len(rows) < 100:
        raise ValueError("At least 100 candles are required for a meaningful chronological evaluation")

    train_end = int(len(rows) * 0.60)
    validation_end = int(len(rows) * 0.80)
    if train_end < 23 or validation_end - train_end < 2 or len(rows) - validation_end < 2:
        raise ValueError("Not enough candles in one or more evaluation segments")

    common = dict(
        starting_capital=starting_capital,
        risk_pct=risk_pct,
        max_daily_loss_pct=max_daily_loss_pct,
        fee_rate=fee_rate,
        slippage_rate=slippage_rate,
        stop_loss_pct=stop_loss_pct,
    )

    def segment(start: int, end: int) -> BacktestResult:
        return run_backtest(
            rows,
            **common,
            start_index=max(21, start),
            end_index=end,
        )

    base_train = segment(21, train_end)
    base_validation = segment(train_end, validation_end)
    base_oos = segment(validation_end, len(rows))

    # One predeclared trend-persistence candidate. It is evaluated only on
    # train/validation; the final holdout is deliberately not run for candidates.
    candidate_threshold = 0.02
    def candidate_segment(start: int, end: int) -> dict:
        return run_backtest(
            rows,
            **common,
            start_index=max(21, start),
            end_index=end,
            min_slow_ema_slope_pct=candidate_threshold,
        ).to_dict()
    candidate_train = candidate_segment(21, train_end)
    candidate_validation = candidate_segment(train_end, validation_end)

    def stressed_oos(fee: float, slippage: float) -> dict:
        return run_backtest(
            rows,
            starting_capital=starting_capital,
            risk_pct=risk_pct,
            max_daily_loss_pct=max_daily_loss_pct,
            fee_rate=fee,
            slippage_rate=slippage,
            stop_loss_pct=stop_loss_pct,
            start_index=validation_end,
            end_index=len(rows),
        ).to_dict()

    return EvaluationReport(
        candles=len(rows),
        train_end_index=train_end,
        validation_end_index=validation_end,
        train=base_train.to_dict(),
        validation=base_validation.to_dict(),
        out_of_sample=base_oos.to_dict(),
        research_candidates={
            "slow_ema_3bar_slope_min_0_02_pct": {
                "filter": "Require the 21-period EMA to rise by at least 0.02% over the prior three completed candles before a new long entry",
                "training": candidate_train,
                "validation": candidate_validation,
                "holdout_evaluated": False,
            }
        },
        cost_stress={
            "moderate": stressed_oos(fee_rate * 1.5, slippage_rate * 2),
            "severe": stressed_oos(fee_rate * 2, slippage_rate * 4),
        },
    )
