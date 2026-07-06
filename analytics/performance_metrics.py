from dataclasses import dataclass

from analytics.comparison_result import ComparisonResult


@dataclass(frozen=True)
class PerformanceMetrics:
    highest_portfolio_value: float
    highest_return_percentage: float
    lowest_hedge_cost: float
    highest_strategy_pnl: float
    average_return_percentage: float
    best_strategy: str

    