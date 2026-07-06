from core.portfolio import Portfolio
from strategies.valuation_result import PortfolioValuation
from analytics.comparison_result import ComparisonResult
from strategies.hedge_strategy import HedgeStrategy
class ComparisonEngine:
    def __init__(self, strategies: list[HedgeStrategy]):
        """Initialize the ComparisonEngine with a list of hedging strategies."""
        self.strategies = strategies
    def compare_strategies(self, portfolio: Portfolio, valuation_date: str) -> ComparisonResult:
        results = {}
        for strategy in self.strategies:
            valuation = strategy.evaluate(portfolio, valuation_date)
            results[valuation.strategy_name] = valuation
        ranking = sorted(
            results,
            key=lambda name: results[name].portfolio_value,
            reverse=True,
        )

        best_strategy = ranking[0] if ranking else ""

        metrics = {
            "highest_portfolio_value": max(
                (v.portfolio_value for v in results.values()),
                default=0.0,
            ),
            "highest_return_percentage": max(
                (v.return_percentage for v in results.values()),
                default=0.0,
            ),
            "lowest_hedge_cost": min(
                (v.hedge_cost for v in results.values()),
                default=0.0,
            ),
        }

        summary = [
            f"Best performing strategy: {best_strategy}",
            f"Strategies evaluated: {len(results)}",
        ]

        return ComparisonResult(
            strategy_results=results,
            best_strategy=best_strategy,
            ranking=ranking,
            metrics=metrics,
            summary=summary,
        )