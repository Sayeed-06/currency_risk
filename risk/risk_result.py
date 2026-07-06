from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RiskResult:
    """
    Holds risk metrics for each strategy, computed from daily time-series data.
    """
    strategy_metrics: dict[str, dict[str, Any]]

    def get(self, strategy_name: str) -> dict[str, Any]:
        return self.strategy_metrics.get(strategy_name, {})