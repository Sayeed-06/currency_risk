"""
Time-Series Engine
==================
Replays the portfolio over every trading date in the dataset under each
hedging strategy, producing daily portfolio values.

This is the foundation for all historical risk metrics (VaR, CVaR,
MaxDrawdown, Sharpe) — because those metrics require a distribution of
returns, not just a single end-date snapshot.
"""
from __future__ import annotations

import pandas as pd
from core.portfolio import Portfolio
from strategies.hedge_strategy import HedgeStrategy
from strategies.no_hedge import NoHedgeStrategy
from strategies.forward_strategy import ForwardStrategy
from strategies.option_strategy import OptionStrategy


class TimeSeriesEngine:
    """
    Generates daily portfolio valuations under multiple hedging strategies.

    Parameters
    ----------
    portfolio : Portfolio
        The collection of investments to value.
    strategies : dict[str, HedgeStrategy]
        Mapping of display name → strategy instance.
    dates : list[pd.Timestamp]
        Ordered list of valuation dates to evaluate.
    """

    def __init__(
        self,
        portfolio: Portfolio,
        strategies: dict[str, HedgeStrategy],
        dates: list[pd.Timestamp],
    ):
        self.portfolio = portfolio
        self.strategies = strategies
        self.dates = sorted(dates)

    def run(self) -> pd.DataFrame:
        """
        Run all strategies over all dates.

        Returns
        -------
        pd.DataFrame
            Index = Date (pd.DatetimeIndex)
            Columns = strategy names
            Values = daily portfolio value in USD
        """
        records = []

        for date in self.dates:
            date_str = date.strftime("%Y-%m-%d")
            row = {"Date": date}

            for strategy_name, strategy in self.strategies.items():
                try:
                    valuation = strategy.evaluate(self.portfolio, date_str)
                    row[strategy_name] = valuation.portfolio_value
                except Exception:
                    row[strategy_name] = None

            records.append(row)

        df = pd.DataFrame(records)
        df.set_index("Date", inplace=True)
        df.index = pd.DatetimeIndex(df.index)
        return df

    def run_with_hedge_costs(self) -> tuple[pd.DataFrame, dict[str, float]]:
        """
        Run all strategies and also return the total hedge cost per strategy.

        For Strategy A (No Hedge): cost = 0
        For Strategy B (Forward):  cost = opportunity cost (if any)
        For Strategy C (Option):   cost = option premium paid at inception

        Returns
        -------
        tuple
            (portfolio_timeseries_df, hedge_costs_dict)
        """
        ts_df = self.run()

        # Compute hedge costs at the final date (maturity)
        hedge_costs = {}
        last_date = self.dates[-1].strftime("%Y-%m-%d")

        for strategy_name, strategy in self.strategies.items():
            total_cost = 0.0
            for investment in self.portfolio:
                try:
                    result = strategy.value_investment(investment, last_date)
                    total_cost += result.metadata.get("hedge_cost", 0.0)
                except Exception:
                    pass
            hedge_costs[strategy_name] = total_cost

        return ts_df, hedge_costs

    def daily_pnl(self, ts_df: pd.DataFrame, initial_investment: float) -> pd.DataFrame:
        """
        Compute daily PnL from portfolio value series.

        Returns
        -------
        pd.DataFrame
            Daily PnL in USD for each strategy.
        """
        return ts_df - initial_investment

    def daily_returns(self, ts_df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute daily percentage returns from portfolio value series.
        """
        return ts_df.pct_change().dropna()
