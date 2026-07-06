import numpy as np
import pandas as pd


class SharpeRatio:
    """
    Sharpe Ratio.

    Measures risk-adjusted return: how much excess return is earned per unit
    of total risk (volatility).

    Sharpe = (mean_daily_return - rf_daily) / std_daily * sqrt(252)

    Higher is better. Negative Sharpe means the strategy underperforms the
    risk-free rate on a risk-adjusted basis.
    """

    def compute(
        self,
        portfolio_values: pd.Series,
        risk_free_rate: float = 0.045,  # annualised, e.g. 4.5%
    ) -> float:
        """
        Parameters
        ----------
        portfolio_values : pd.Series
            Daily portfolio values in USD.
        risk_free_rate : float
            Annualised risk-free rate (default 4.5% = US Fed Funds Rate).

        Returns
        -------
        float
            Annualised Sharpe ratio.
        """
        if len(portfolio_values) < 2:
            return 0.0

        daily_returns = portfolio_values.pct_change().dropna()

        if daily_returns.empty:
            return 0.0

        rf_daily = risk_free_rate / 252
        excess_returns = daily_returns - rf_daily

        mean_excess = float(excess_returns.mean())
        std_excess = float(excess_returns.std(ddof=1))

        if std_excess < 1e-8:
            return 0.0

        sharpe = mean_excess / std_excess * np.sqrt(252)
        return round(float(sharpe), 4)

    def annualised_volatility(self, portfolio_values: pd.Series) -> float:
        """Return annualised portfolio return volatility (as a percentage)."""
        if len(portfolio_values) < 2:
            return 0.0
        daily_returns = portfolio_values.pct_change().dropna()
        return float(daily_returns.std(ddof=1)) * np.sqrt(252) * 100
