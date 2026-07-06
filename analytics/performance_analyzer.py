from analytics.comparison_result import ComparisonResult
from analytics.performance_metrics import PerformanceMetrics
class PerformanceAnalyzer:
    @staticmethod
    def analyze(comparison: ComparisonResult) -> PerformanceMetrics:
        valuations = list(comparison.strategy_results.values())

        if not valuations:
            return PerformanceMetrics(
                highest_portfolio_value=0.0,
                highest_return_percentage=0.0,
                lowest_hedge_cost=0.0,
                highest_strategy_pnl=0.0,
                average_return_percentage=0.0,
                best_strategy="",
            )

        highest_portfolio_value = max(v.portfolio_value for v in valuations)
        highest_return_percentage = max(v.return_percentage for v in valuations)
        lowest_hedge_cost = min(v.hedge_cost for v in valuations)
        highest_strategy_pnl = max(v.pnl for v in valuations)
        average_return_percentage = (
            sum(v.return_percentage for v in valuations) / len(valuations)
        )

        return PerformanceMetrics(
            highest_portfolio_value=highest_portfolio_value,
            highest_return_percentage=highest_return_percentage,
            lowest_hedge_cost=lowest_hedge_cost,
            highest_strategy_pnl=highest_strategy_pnl,
            average_return_percentage=average_return_percentage,
            best_strategy=comparison.best_strategy,
        )