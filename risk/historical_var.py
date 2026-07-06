import numpy as np
import pandas as pd


class HistoricalVaR:
    """
    Historical Value-at-Risk (VaR).

    Computes the VaR of a portfolio using historical simulation —
    no parametric assumptions about return distribution.

    For a daily PnL series: VaR at 95% confidence = 5th percentile loss.
    Result is expressed as a positive dollar amount (potential loss).
    """

    def compute(self, portfolio_values: pd.Series, confidence: float = 0.95) -> float:
        """
        Parameters
        ----------
        portfolio_values : pd.Series
            Daily portfolio values in USD.
        confidence : float
            Confidence level (default 0.95 for 95% VaR).

        Returns
        -------
        float
            VaR as a positive dollar loss (e.g. $12M means the portfolio
            could lose up to $12M at the given confidence level).
        """
        if len(portfolio_values) < 2:
            return 0.0

        daily_pnl = portfolio_values.diff().dropna()
        var = float(np.percentile(daily_pnl, (1 - confidence) * 100))
        return abs(var)  # return as positive loss figure

    def compute_from_returns(self, returns: pd.Series, portfolio_value: float, confidence: float = 0.95) -> float:
        """
        Compute VaR from percentage returns.

        Parameters
        ----------
        returns : pd.Series
            Daily percentage returns.
        portfolio_value : float
            Current portfolio value to scale the result.
        confidence : float
            Confidence level.
        """
        if len(returns) < 2:
            return 0.0
        var_pct = float(np.percentile(returns.dropna(), (1 - confidence) * 100))
        return abs(var_pct * portfolio_value)
