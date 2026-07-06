import numpy as np
import pandas as pd


class SortinoRatio:
    """
    Sortino Ratio.

    Like the Sharpe Ratio but penalises only downside volatility (not upside).
    A more nuanced risk measure for asymmetric return distributions.

    Sortino = (mean_daily_return - rf_daily) / downside_std * sqrt(252)

    Higher is better.
    """

    def compute(
        self,
        portfolio_values: pd.Series,
        risk_free_rate: float = 0.045,
        target_return: float = 0.0,  # daily target (0 = no loss)
    ) -> float:
        """
        Parameters
        ----------
        portfolio_values : pd.Series
            Daily portfolio values in USD.
        risk_free_rate : float
            Annualised risk-free rate.
        target_return : float
            Minimum acceptable daily return (default 0).

        Returns
        -------
        float
            Annualised Sortino ratio.
        """
        if len(portfolio_values) < 2:
            return 0.0

        daily_returns = portfolio_values.pct_change().dropna()

        if daily_returns.empty:
            return 0.0

        rf_daily = risk_free_rate / 252
        excess_returns = daily_returns - rf_daily

        # Downside returns only (below target)
        downside_returns = daily_returns[daily_returns < target_return] - target_return
        if downside_returns.empty:
            return float("inf")  # no downside days

        downside_std = float(np.sqrt((downside_returns ** 2).mean()))

        if downside_std == 0:
            return 0.0

        mean_excess = float(excess_returns.mean())
        sortino = mean_excess / downside_std * np.sqrt(252)
        return round(float(sortino), 4)
