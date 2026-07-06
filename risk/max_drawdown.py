import numpy as np
import pandas as pd


class MaxDrawdown:
    """
    Maximum Drawdown (MDD).

    Measures the largest peak-to-trough decline in portfolio value over the
    observation period. A key indicator of downside risk and recovery time.

    MDD = (Trough - Peak) / Peak
    Result is expressed as a positive percentage (e.g. 15.3 for 15.3% drawdown).
    """

    def compute(self, portfolio_values: pd.Series) -> float:
        """
        Parameters
        ----------
        portfolio_values : pd.Series
            Daily portfolio values in USD.

        Returns
        -------
        float
            Maximum drawdown as a positive percentage (0 to 100).
        """
        if len(portfolio_values) < 2:
            return 0.0

        values = portfolio_values.dropna()
        if values.empty:
            return 0.0

        # Rolling peak (expanding maximum)
        rolling_peak = values.cummax()

        # Drawdown series: (current - peak) / peak
        drawdown = (values - rolling_peak) / rolling_peak

        max_dd = float(drawdown.min())  # most negative value
        return abs(max_dd) * 100  # return as positive percentage

    def compute_dollar(self, portfolio_values: pd.Series) -> float:
        """
        Returns maximum drawdown in absolute USD terms.
        """
        if len(portfolio_values) < 2:
            return 0.0

        values = portfolio_values.dropna()
        rolling_peak = values.cummax()
        drawdown_dollar = values - rolling_peak
        return abs(float(drawdown_dollar.min()))
