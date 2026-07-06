import pandas as pd
import numpy as np

from core.portfolio import Portfolio
from core.investment import Investment
from strategies.no_hedge import NoHedgeStrategy
from strategies.forward_strategy import ForwardStrategy
from strategies.option_strategy import OptionStrategy

class SensitivityEngine:
    """
    Performs Start-Date Sensitivity Analysis by looping over every valid historical entry date,
    creating a new 1-year portfolio, evaluating all three strategies, and computing robustness statistics.
    """
    
    def __init__(self, market_datasets: list, investment_per_country: float = 250_000_000):
        self.market_datasets = market_datasets
        self.investment_per_country = investment_per_country
        self.strategies = {
            "NoHedgeStrategy": NoHedgeStrategy(),
            "ForwardStrategy": ForwardStrategy(),
            "OptionStrategy": OptionStrategy()
        }

    def run(self) -> pd.DataFrame:
        """
        Runs the sensitivity analysis across all valid entry dates.
        Returns a DataFrame containing 1-year returns for each strategy per entry date.
        """
        # We need to find all valid entry dates. A valid entry date has a corresponding maturity date 
        # (closest to 1 year later) in the dataset.
        base_md = self.market_datasets[0]
        all_dates = base_md.all_dates()
        
        # We iterate over all dates until the date that is exactly 1 year before the last available date
        last_dataset_date = all_dates[-1]
        max_entry_date = last_dataset_date - pd.DateOffset(years=1)
        
        valid_entry_dates = [d for d in all_dates if d <= max_entry_date]
        
        results = []
        total_usd = self.investment_per_country * len(self.market_datasets)

        for entry_date in valid_entry_dates:
            maturity_date = entry_date + pd.DateOffset(years=1)
            # Find the closest available trading day to maturity_date
            available_dates = [d for d in all_dates if d >= maturity_date]
            if not available_dates:
                # If exact 1 year is not available, pick the last day of dataset
                actual_maturity = last_dataset_date
            else:
                actual_maturity = available_dates[0]
                
            entry_str = entry_date.strftime("%Y-%m-%d")
            maturity_str = actual_maturity.strftime("%Y-%m-%d")
            
            portfolio = Portfolio(f"Cohort {entry_str}")
            
            for md in self.market_datasets:
                country = md.currency_pair  # just mapping, proper name doesn't matter for evaluation
                inv = Investment(country, self.investment_per_country, md, entry_str, maturity_str, md.currency_pair)
                portfolio.add_investment(inv)
                
            row = {"Entry Date": entry_str}
            for strat_name, strategy in self.strategies.items():
                try:
                    valuation = strategy.evaluate(portfolio, maturity_str)
                    final_value = valuation.portfolio_value
                    ret_pct = ((final_value - total_usd) / total_usd) * 100
                    row[strat_name] = ret_pct
                except Exception as e:
                    row[strat_name] = np.nan
            
            results.append(row)
            
        df = pd.DataFrame(results)
        df.set_index("Entry Date", inplace=True)
        return df

    def compute_statistics(self, results_df: pd.DataFrame) -> pd.DataFrame:
        """
        Computes robustness statistics from the results DataFrame.
        """
        stats = []
        strategy_cols = results_df.columns
        
        # Determine the winner for each entry date
        winners = results_df.idxmax(axis=1)
        total_runs = len(results_df)

        for col in strategy_cols:
            s_data = results_df[col].dropna()
            
            win_count = (winners == col).sum()
            win_rate = (win_count / total_runs) * 100 if total_runs > 0 else 0.0
            
            stats.append({
                "Strategy": col,
                "Average Return": s_data.mean(),
                "Median Return": s_data.median(),
                "Std Dev": s_data.std(),
                "Best Return": s_data.max(),
                "Worst Return": s_data.min(),
                "Win Count": win_count,
                "Win Rate (%)": win_rate
            })
            
        return pd.DataFrame(stats)
