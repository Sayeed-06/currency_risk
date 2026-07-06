import numpy as np
import pandas as pd

from risk.risk_result import RiskResult
from risk.historical_var import HistoricalVaR
from risk.historical_cvar import HistoricalCVaR
from risk.sharpe_ratio import SharpeRatio
from risk.sortino_ratio import SortinoRatio
from risk.max_drawdown import MaxDrawdown


class RiskEngine:
    """
    Orchestrates all portfolio risk analytics.

    Operates on a DataFrame of daily portfolio values (one column per strategy)
    rather than a single snapshot, enabling genuine historical risk measurement.
    """

    def __init__(self, risk_free_rate: float = 0.045):
        self.risk_free_rate = risk_free_rate
        self.var = HistoricalVaR()
        self.cvar = HistoricalCVaR()
        self.sharpe = SharpeRatio()
        self.sortino = SortinoRatio()
        self.max_drawdown = MaxDrawdown()

    def analyze(self, portfolio_timeseries: pd.DataFrame, initial_investment: float) -> RiskResult:
        """
        Compute risk metrics for every strategy column in portfolio_timeseries.

        Parameters
        ----------
        portfolio_timeseries : pd.DataFrame
            DataFrame with DatetimeIndex and one column per strategy name,
            each column containing daily portfolio values in USD.
        initial_investment : float
            The initial USD amount invested (e.g. 1_000_000_000).

        Returns
        -------
        RiskResult
            Risk metrics keyed by strategy name.
        """
        strategy_risk = {}

        for strategy_name in portfolio_timeseries.columns:
            values = portfolio_timeseries[strategy_name].dropna()

            if values.empty or len(values) < 2:
                strategy_risk[strategy_name] = self._empty_metrics()
                continue

            daily_returns = values.pct_change().dropna()
            daily_pnl = values.diff().dropna()

            # The initial value must be the actual portfolio cost, not the Day 1 evaluated 
            # value, because Day 1 evaluated value might already include locked forward gains
            # or deducted option premiums.
            initial_value = initial_investment
            final_value = float(values.iloc[-1])
            total_pnl = final_value - initial_value
            total_return_pct = (total_pnl / initial_value) * 100 if initial_value else 0.0

            var_95 = self.var.compute(values, confidence=0.95)
            cvar_95 = self.cvar.compute(values, confidence=0.95)
            sharpe = self.sharpe.compute(values, risk_free_rate=self.risk_free_rate)
            sortino = self.sortino.compute(values, risk_free_rate=self.risk_free_rate)
            max_dd_pct = self.max_drawdown.compute(values)
            max_dd_dollar = self.max_drawdown.compute_dollar(values)
            ann_vol = self.sharpe.annualised_volatility(values)

            # Worst single-day loss in dollars
            worst_day_loss = abs(float(daily_pnl.min())) if not daily_pnl.empty else 0.0

            # Worst historical loss (worst single date PnL as % of initial)
            worst_return = float(daily_returns.min()) * 100 if not daily_returns.empty else 0.0

            strategy_risk[strategy_name] = {
                "initial_value_usd": initial_value,
                "final_value_usd": final_value,
                "total_pnl_usd": total_pnl,
                "total_return_pct": round(total_return_pct, 4),
                "annualised_volatility_pct": round(ann_vol, 4),
                "var_95_usd": round(var_95, 2),
                "cvar_95_usd": round(cvar_95, 2),
                "max_drawdown_pct": round(max_dd_pct, 4),
                "max_drawdown_usd": round(max_dd_dollar, 2),
                "sharpe_ratio": sharpe,
                "sortino_ratio": sortino,
                "worst_single_day_loss_usd": round(worst_day_loss, 2),
                "worst_single_day_return_pct": round(worst_return, 4),
                "num_trading_days": len(values),
            }

        return RiskResult(strategy_metrics=strategy_risk)

    def _empty_metrics(self) -> dict:
        return {
            "initial_value_usd": 0.0,
            "final_value_usd": 0.0,
            "total_pnl_usd": 0.0,
            "total_return_pct": 0.0,
            "annualised_volatility_pct": 0.0,
            "var_95_usd": 0.0,
            "cvar_95_usd": 0.0,
            "max_drawdown_pct": 0.0,
            "max_drawdown_usd": 0.0,
            "sharpe_ratio": 0.0,
            "sortino_ratio": 0.0,
            "worst_single_day_loss_usd": 0.0,
            "worst_single_day_return_pct": 0.0,
            "num_trading_days": 0,
        }