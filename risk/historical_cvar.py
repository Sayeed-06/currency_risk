import numpy as np
import pandas as pd


class HistoricalCVaR:
    """
    Historical Conditional Value-at-Risk (CVaR) — also known as Expected Shortfall.

    CVaR is the expected loss conditional on the loss exceeding the VaR threshold.
    It is a more complete risk measure than VaR because it captures the tail severity.

    CVaR at 95% = mean of the worst 5% of daily losses.
    Result is expressed as a positive dollar amount.
    """

    def compute(self, portfolio_values: pd.Series, confidence: float = 0.95) -> float:
        """
        Parameters
        ----------
        portfolio_values : pd.Series
            Daily portfolio values in USD.
        confidence : float
            Confidence level (default 0.95).

        Returns
        -------
        float
            CVaR as a positive dollar amount (expected loss in the worst tail).
        """
        if len(portfolio_values) < 2:
            return 0.0

        daily_pnl = portfolio_values.diff().dropna()
        threshold = np.percentile(daily_pnl, (1 - confidence) * 100)
        tail_losses = daily_pnl[daily_pnl <= threshold]

        if tail_losses.empty:
            return 0.0

        cvar = float(tail_losses.mean())
        return abs(cvar)

    def compute_from_returns(self, returns: pd.Series, portfolio_value: float, confidence: float = 0.95) -> float:
        """
        Compute CVaR from percentage returns.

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

        clean = returns.dropna()
        threshold = np.percentile(clean, (1 - confidence) * 100)
        tail = clean[clean <= threshold]

        if tail.empty:
            return 0.0

        cvar_pct = float(tail.mean())
        return abs(cvar_pct * portfolio_value)
