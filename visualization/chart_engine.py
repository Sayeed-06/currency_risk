"""
Chart Engine
============
Generates 8 publication-quality charts for the FX Hedging Strategy report.

Charts produced:
  1. Portfolio value over time (line)
  2. Cumulative PnL (line)
  3. Distribution of daily returns (histogram + KDE)
  4. VaR loss distribution histogram with 95% cutoff
  5. Currency exposure by country (stacked bar)
  6. Hedge cost comparison (bar)
  7. Risk vs Return scatter (bubble)
  8. Final comparison table (table figure)
"""
from __future__ import annotations

import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend (no GUI required)
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from scipy.stats import gaussian_kde
import seaborn as sns


# ─── Colour palette ────────────────────────────────────────────────────────────
COLORS = {
    "NoHedgeStrategy":    "#E74C3C",   # bold red
    "ForwardStrategy":    "#2ECC71",   # emerald green
    "OptionStrategy":     "#3498DB",   # electric blue
    "No Hedge":           "#E74C3C",
    "Forward":            "#2ECC71",
    "Option":             "#3498DB",
}
STRATEGY_LABELS = {
    "NoHedgeStrategy":  "Strategy A — No Hedge",
    "ForwardStrategy":  "Strategy B — Forward",
    "OptionStrategy":   "Strategy C — Option",
}
BG = "#0D1117"
PANEL = "#161B22"
GRID_COLOR = "#21262D"
TEXT = "#C9D1D9"
ACCENT = "#58A6FF"

STYLE = {
    "figure.facecolor": BG,
    "axes.facecolor": PANEL,
    "axes.edgecolor": GRID_COLOR,
    "axes.labelcolor": TEXT,
    "axes.titlecolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "grid.color": GRID_COLOR,
    "text.color": TEXT,
    "legend.facecolor": PANEL,
    "legend.edgecolor": GRID_COLOR,
    "legend.labelcolor": TEXT,
    "figure.dpi": 150,
}

plt.rcParams.update(STYLE)
plt.rcParams["font.family"] = "DejaVu Sans"


def _millions(x, pos):
    return f"${x/1e6:.1f}M"


def _save(fig: plt.Figure, output_dir: Path, filename: str) -> str:
    path = output_dir / filename
    fig.savefig(path, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    return str(path)


class ChartEngine:
    """
    Generates all charts for the currency risk report.

    Parameters
    ----------
    output_dir : str | Path
        Directory where chart PNGs will be saved.
    """

    def __init__(self, output_dir: str | Path = "reports/charts"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _label(self, strategy_name: str) -> str:
        return STRATEGY_LABELS.get(strategy_name, strategy_name)

    def _color(self, strategy_name: str) -> str:
        return COLORS.get(strategy_name, "#AAAAAA")

    # ─── Chart 1: Portfolio Value Over Time ─────────────────────────────────
    def plot_portfolio_value(self, ts_df: pd.DataFrame, initial_investment: float = 1e9) -> str:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title("Portfolio Value Over Time", fontsize=16, fontweight="bold", pad=15)

        for col in ts_df.columns:
            ax.plot(
                ts_df.index,
                ts_df[col] / 1e6,
                label=self._label(col),
                color=self._color(col),
                linewidth=2.2,
            )

        ax.axhline(initial_investment / 1e6, color="#888", linestyle="--", linewidth=1, label="Initial Investment ($1B)")
        ax.set_ylabel("Portfolio Value (USD Millions)", fontsize=11)
        ax.set_xlabel("Date", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}M"))
        ax.legend(loc="best", fontsize=10)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "01_portfolio_value.png")

    # ─── Chart 2: Cumulative PnL ────────────────────────────────────────────
    def plot_cumulative_pnl(self, ts_df: pd.DataFrame, initial_investment: float = 1e9) -> str:
        pnl_df = ts_df - initial_investment

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title("Cumulative Profit & Loss by Strategy", fontsize=16, fontweight="bold", pad=15)

        for col in pnl_df.columns:
            values = pnl_df[col] / 1e6
            color = self._color(col)
            ax.plot(pnl_df.index, values, label=self._label(col), color=color, linewidth=2.2)
            ax.fill_between(pnl_df.index, 0, values, alpha=0.08, color=color)

        ax.axhline(0, color="#888", linestyle="--", linewidth=1)
        ax.set_ylabel("Cumulative PnL (USD Millions)", fontsize=11)
        ax.set_xlabel("Date", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:+.1f}M"))
        ax.legend(loc="best", fontsize=10)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "02_cumulative_pnl.png")

    # ─── Chart 3: Distribution of Daily Returns ─────────────────────────────
    def plot_return_distribution(self, ts_df: pd.DataFrame) -> str:
        daily_returns = ts_df.pct_change().dropna() * 100

        fig, axes = plt.subplots(1, len(ts_df.columns), figsize=(14, 5), sharey=False)
        if len(ts_df.columns) == 1:
            axes = [axes]
        fig.suptitle("Distribution of Daily Returns (%)", fontsize=16, fontweight="bold", y=1.01)

        for ax, col in zip(axes, ts_df.columns):
            data = daily_returns[col].dropna()
            color = self._color(col)

            n_bins = min(50, max(20, len(data) // 5))
            ax.hist(data, bins=n_bins, color=color, alpha=0.55, density=True, label="Histogram")

            if len(data) > 5:
                try:
                    kde = gaussian_kde(data)
                    x_range = np.linspace(data.min(), data.max(), 200)
                    ax.plot(x_range, kde(x_range), color=color, linewidth=2.5, label="KDE")
                except Exception:
                    pass

            ax.axvline(data.mean(), color="white", linestyle="--", linewidth=1.2, label=f"Mean: {data.mean():.2f}%")
            ax.set_title(self._label(col), fontsize=10, fontweight="bold")
            ax.set_xlabel("Daily Return (%)", fontsize=9)
            ax.set_ylabel("Density", fontsize=9)
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3)

        fig.tight_layout()
        return _save(fig, self.output_dir, "03_return_distribution.png")

    # ─── Chart 4: VaR Histogram ─────────────────────────────────────────────
    def plot_var_histogram(self, ts_df: pd.DataFrame, confidence: float = 0.95) -> str:
        daily_pnl = ts_df.diff().dropna() / 1e6  # in $M

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title(f"Daily PnL Distribution & 95% VaR Threshold", fontsize=16, fontweight="bold", pad=15)

        for col in ts_df.columns:
            data = daily_pnl[col].dropna()
            color = self._color(col)
            var_val = np.percentile(data, (1 - confidence) * 100)

            ax.hist(data, bins=50, color=color, alpha=0.35, density=True, label=self._label(col))
            ax.axvline(var_val, color=color, linestyle="--", linewidth=2,
                       label=f"{self._label(col)} VaR: ${abs(var_val):.2f}M")

        ax.set_xlabel("Daily PnL (USD Millions)", fontsize=11)
        ax.set_ylabel("Density", fontsize=11)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:+.1f}M"))
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "04_var_histogram.png")

    # ─── Chart 5: Currency Exposure by Country ──────────────────────────────
    def plot_currency_exposure(
        self,
        exposure_data: dict[str, dict[str, float]],  # {country: {metric: value}}
    ) -> str:
        countries = list(exposure_data.keys())
        usd_amounts = [exposure_data[c].get("usd_investment", 0) / 1e6 for c in countries]
        local_amounts = [exposure_data[c].get("local_currency_exposure", 0) / 1e6 for c in countries]

        x = np.arange(len(countries))
        width = 0.35

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.set_title("Currency Exposure by Country", fontsize=16, fontweight="bold", pad=15)

        bars1 = ax.bar(x - width/2, usd_amounts, width, label="USD Invested ($M)", color=ACCENT, alpha=0.85)
        bars2 = ax.bar(x + width/2, local_amounts, width, label="Local Currency Exposure ($M equiv.)", color="#F39C12", alpha=0.85)

        ax.set_xticks(x)
        ax.set_xticklabels(countries, fontsize=12)
        ax.set_ylabel("Amount (USD Millions)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}M"))
        ax.legend(fontsize=10)
        ax.grid(True, axis="y", alpha=0.3)

        for bar in bars1:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                    f"${bar.get_height():.0f}M", ha="center", va="bottom", fontsize=8, color=TEXT)

        fig.tight_layout()
        return _save(fig, self.output_dir, "05_currency_exposure.png")

    # ─── Chart 6: Hedge Cost Comparison ─────────────────────────────────────
    def plot_hedge_cost_comparison(self, hedge_costs: dict[str, float]) -> str:
        labels = [self._label(k) for k in hedge_costs.keys()]
        values = [v / 1e6 for v in hedge_costs.values()]
        colors = [self._color(k) for k in hedge_costs.keys()]

        fig, ax = plt.subplots(figsize=(9, 6))
        ax.set_title("Hedge Cost Comparison", fontsize=16, fontweight="bold", pad=15)

        bars = ax.bar(labels, values, color=colors, alpha=0.85, width=0.5)

        for bar, val in zip(bars, values):
            label = f"${val:.2f}M" if val > 0 else "$0"
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                    label, ha="center", va="bottom", fontsize=11, fontweight="bold", color=TEXT)

        ax.set_ylabel("Hedge Cost (USD Millions)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.1f}M"))
        ax.set_ylim(0, max(values) * 1.3 if max(values) > 0 else 1)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "06_hedge_cost_comparison.png")

    # ─── Chart 7: Risk vs Return Scatter ────────────────────────────────────
    def plot_risk_return_scatter(self, risk_metrics: dict[str, dict]) -> str:
        fig, ax = plt.subplots(figsize=(10, 7))
        ax.set_title("Risk vs. Return (Bubble = VaR)", fontsize=16, fontweight="bold", pad=15)

        for strategy, metrics in risk_metrics.items():
            vol = metrics.get("annualised_volatility_pct", 0)
            ret = metrics.get("total_return_pct", 0)
            var = metrics.get("var_95_usd", 1e6) / 1e6
            sharpe = metrics.get("sharpe_ratio", 0)

            color = self._color(strategy)
            label = self._label(strategy)

            ax.scatter(vol, ret, s=max(var * 50, 80), color=color, alpha=0.85,
                       edgecolors="white", linewidth=1.5, zorder=5, label=label)
            ax.annotate(
                f"{label}\nSharpe: {sharpe:.2f}",
                (vol, ret),
                textcoords="offset points",
                xytext=(12, 8),
                fontsize=8.5,
                color=color,
                fontweight="bold",
            )

        ax.set_xlabel("Annualised Volatility (%)", fontsize=11)
        ax.set_ylabel("Total Return (%)", fontsize=11)
        ax.axhline(0, color="#888", linestyle="--", linewidth=1, alpha=0.6)
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "07_risk_return_scatter.png")

    # ─── Chart 8: Final Comparison Table ────────────────────────────────────
    def plot_comparison_table(self, risk_metrics: dict[str, dict], hedge_costs: dict[str, float]) -> str:
        strategy_labels = [self._label(s) for s in risk_metrics.keys()]

        rows = []
        for strategy, metrics in risk_metrics.items():
            rows.append([
                f"${metrics.get('final_value_usd', 0)/1e6:.2f}M",
                f"${metrics.get('total_pnl_usd', 0)/1e6:+.2f}M",
                f"{metrics.get('total_return_pct', 0):+.2f}%",
                f"{metrics.get('annualised_volatility_pct', 0):.2f}%",
                f"${metrics.get('var_95_usd', 0)/1e6:.2f}M",
                f"${metrics.get('cvar_95_usd', 0)/1e6:.2f}M",
                f"{metrics.get('max_drawdown_pct', 0):.2f}%",
                f"{metrics.get('sharpe_ratio', 0):.3f}",
                f"${hedge_costs.get(strategy, 0)/1e6:.2f}M",
            ])

        col_labels = [
            "Portfolio Value", "Total PnL", "Return",
            "Volatility", "VaR (95%)", "CVaR (95%)",
            "Max Drawdown", "Sharpe", "Hedge Cost",
        ]

        fig, ax = plt.subplots(figsize=(16, 4))
        ax.axis("off")
        ax.set_title("Strategy Comparison Summary", fontsize=15, fontweight="bold", pad=20, color=TEXT)

        table = ax.table(
            cellText=rows,
            rowLabels=strategy_labels,
            colLabels=col_labels,
            cellLoc="center",
            loc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1.2, 2.0)

        # Style header
        for j in range(len(col_labels)):
            table[0, j].set_facecolor(ACCENT)
            table[0, j].set_text_props(color="white", fontweight="bold")

        # Style row headers
        strategy_list = list(risk_metrics.keys())
        for i, strategy in enumerate(strategy_list):
            table[i + 1, -1].set_facecolor(self._color(strategy))
            table[i + 1, -1].set_text_props(color="white", fontweight="bold")
            for j in range(len(col_labels)):
                table[i + 1, j].set_facecolor(PANEL)
                table[i + 1, j].set_text_props(color=TEXT)

        fig.patch.set_facecolor(BG)
        fig.tight_layout()
        return _save(fig, self.output_dir, "08_comparison_table.png")


    # ─── Sensitivity Analysis Charts ────────────────────────────────────────

    def plot_sensitivity_distribution(self, df: pd.DataFrame) -> str:
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.set_title("Distribution of 1-Year Returns Across All Start Dates", fontsize=16, fontweight="bold", pad=15)
        
        data = [df[col].dropna() for col in df.columns]
        labels = [self._label(col) for col in df.columns]
        colors = [self._color(col) for col in df.columns]
        
        box = ax.boxplot(data, vert=True, patch_artist=True, labels=labels,
                         boxprops=dict(facecolor="none", color=TEXT),
                         capprops=dict(color=TEXT),
                         whiskerprops=dict(color=TEXT),
                         flierprops=dict(color=TEXT, markeredgecolor=TEXT),
                         medianprops=dict(color="white", linewidth=2))
                         
        for patch, color in zip(box['boxes'], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)
            
        ax.set_ylabel("1-Year Total Return (%)", fontsize=11)
        ax.axhline(0, color="#888", linestyle="--", linewidth=1, alpha=0.6)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "09_sensitivity_distribution.png")

    def plot_sensitivity_timeseries(self, df: pd.DataFrame) -> str:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title("1-Year Return by Investment Start Date", fontsize=16, fontweight="bold", pad=15)
        
        for col in df.columns:
            ax.plot(df.index, df[col], label=self._label(col), color=self._color(col), linewidth=2, alpha=0.85)
            
        ax.set_ylabel("1-Year Total Return (%)", fontsize=11)
        ax.set_xlabel("Investment Start Date", fontsize=11)
        ax.axhline(0, color="#888", linestyle="--", linewidth=1, alpha=0.6)
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "10_sensitivity_timeseries.png")

    def plot_sensitivity_rolling(self, df: pd.DataFrame) -> str:
        # A rolling 30-day average of the 1-year returns to smooth out the noise
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title("Rolling 30-Day Average of 1-Year Returns", fontsize=16, fontweight="bold", pad=15)
        
        df_rolling = df.rolling(window=30, min_periods=1).mean()
        
        for col in df_rolling.columns:
            ax.plot(df_rolling.index, df_rolling[col], label=self._label(col), color=self._color(col), linewidth=2.5, alpha=0.9)
            
        ax.set_ylabel("Smoothed 1-Year Total Return (%)", fontsize=11)
        ax.set_xlabel("Investment Start Date", fontsize=11)
        ax.axhline(0, color="#888", linestyle="--", linewidth=1, alpha=0.6)
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "11_sensitivity_rolling.png")

    # ─── New Charts ─────────────────────────────────────────────────────────

    def plot_drawdown(self, ts_df: pd.DataFrame) -> str:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title("Strategy Drawdowns Over Time", fontsize=16, fontweight="bold", pad=15)

        # Calculate peak portfolio value up to each point
        rolling_max = ts_df.cummax()
        drawdown = (ts_df / rolling_max) - 1.0

        for col in drawdown.columns:
            ax.plot(drawdown.index, drawdown[col] * 100, label=self._label(col), color=self._color(col), linewidth=2)
            ax.fill_between(drawdown.index, drawdown[col] * 100, 0, color=self._color(col), alpha=0.1)

        ax.set_ylabel("Drawdown (%)", fontsize=11)
        ax.set_xlabel("Date", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.1f}%"))
        ax.axhline(0, color="#888", linestyle="--", linewidth=1)
        ax.legend(loc="best", fontsize=10)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "12_drawdown.png")

    def plot_monthly_heatmap(self, ts_df: pd.DataFrame) -> str:
        # Calculate daily returns
        daily_returns = ts_df.pct_change().dropna()
        
        # Resample to monthly returns correctly (chaining daily returns is (1+R).prod() - 1)
        monthly_returns = (1 + daily_returns).resample('ME').prod() - 1
        
        # We'll plot a heatmap for the NoHedgeStrategy as a proxy, or average of all
        # Let's plot for NoHedgeStrategy, ForwardStrategy, OptionStrategy as subplots
        n_strats = len(ts_df.columns)
        fig, axes = plt.subplots(1, n_strats, figsize=(18, 5))
        if n_strats == 1:
            axes = [axes]
            
        fig.suptitle("Monthly Return Heatmaps (%)", fontsize=16, fontweight="bold", y=1.05)
        
        for ax, col in zip(axes, ts_df.columns):
            ret = monthly_returns[[col]].copy()
            ret['Year'] = ret.index.year
            ret['Month'] = ret.index.strftime('%b')
            
            # Pivot table to get years as rows and months as columns
            pivot = ret.pivot_table(values=col, index='Year', columns='Month', aggfunc='sum') * 100
            
            # Order columns correctly
            months_order = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            cols_to_use = [m for m in months_order if m in pivot.columns]
            if not cols_to_use:
                continue
            pivot = pivot[cols_to_use]
            
            sns.heatmap(pivot, annot=True, fmt=".1f", cmap="RdYlGn", center=0, 
                        ax=ax, cbar_kws={'label': 'Return (%)'}, linewidths=0.5,
                        annot_kws={"size": 9})
            ax.set_title(self._label(col), fontsize=12, fontweight="bold")
            ax.set_xlabel("")
            ax.set_ylabel("Year")
            
        fig.tight_layout()
        return _save(fig, self.output_dir, "13_monthly_heatmap.png")

    def plot_rolling_metrics(self, ts_df: pd.DataFrame, window: int = 30) -> str:
        daily_returns = ts_df.pct_change().dropna()
        # Annualized rolling volatility
        rolling_vol = daily_returns.rolling(window=window).std() * np.sqrt(252) * 100
        
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_title(f"Rolling {window}-Day Annualised Volatility (%)", fontsize=16, fontweight="bold", pad=15)

        for col in rolling_vol.columns:
            ax.plot(rolling_vol.index, rolling_vol[col], label=self._label(col), color=self._color(col), linewidth=2)

        ax.set_ylabel("Volatility (%)", fontsize=11)
        ax.set_xlabel("Date", fontsize=11)
        ax.legend(loc="best", fontsize=10)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return _save(fig, self.output_dir, "14_rolling_volatility.png")

    def plot_correlation_heatmap(self, ts_df: pd.DataFrame) -> str:
        daily_returns = ts_df.pct_change().dropna()
        
        # Calculate correlation matrix
        corr = daily_returns.corr()
        
        fig, ax = plt.subplots(figsize=(8, 6))
        ax.set_title("Strategy Return Correlations", fontsize=16, fontweight="bold", pad=15)
        
        # Rename columns/index to human-readable names
        labels = [self._label(c) for c in corr.columns]
        corr.index = labels
        corr.columns = labels
        
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0,
                    vmin=-1, vmax=1, ax=ax, linewidths=1,
                    annot_kws={"size": 12, "weight": "bold"})
                    
        # Rotate y-axis labels for better readability
        plt.setp(ax.get_yticklabels(), rotation=0)
        
        fig.tight_layout()
        return _save(fig, self.output_dir, "15_correlation_heatmap.png")

    def generate_all(
        self,
        ts_df: pd.DataFrame,
        risk_metrics: dict[str, dict],
        hedge_costs: dict[str, float],
        exposure_data: dict[str, dict],
        initial_investment: float = 1e9,
    ) -> dict[str, str]:
        """
        Generate all 8 charts and return a dict mapping chart name → file path.
        """
        paths = {}
        print("  Generating Chart 1: Portfolio Value Over Time...")
        paths["portfolio_value"]       = self.plot_portfolio_value(ts_df, initial_investment)
        print("  Generating Chart 2: Cumulative PnL...")
        paths["cumulative_pnl"]        = self.plot_cumulative_pnl(ts_df, initial_investment)
        print("  Generating Chart 3: Return Distribution...")
        paths["return_distribution"]   = self.plot_return_distribution(ts_df)
        print("  Generating Chart 4: VaR Histogram...")
        paths["var_histogram"]         = self.plot_var_histogram(ts_df)
        print("  Generating Chart 5: Currency Exposure...")
        paths["currency_exposure"]     = self.plot_currency_exposure(exposure_data)
        print("  Generating Chart 6: Hedge Cost Comparison...")
        paths["hedge_cost_comparison"] = self.plot_hedge_cost_comparison(hedge_costs)
        print("  Generating Chart 7: Risk vs Return Scatter...")
        paths["risk_return_scatter"]   = self.plot_risk_return_scatter(risk_metrics)
        print("  Generating Chart 8: Comparison Table...")
        paths["comparison_table"]      = self.plot_comparison_table(risk_metrics, hedge_costs)
        print("  Generating Chart 12: Drawdown...")
        paths["drawdown"]              = self.plot_drawdown(ts_df)
        print("  Generating Chart 13: Monthly Heatmap...")
        paths["monthly_heatmap"]       = self.plot_monthly_heatmap(ts_df)
        print("  Generating Chart 14: Rolling Volatility...")
        paths["rolling_volatility"]    = self.plot_rolling_metrics(ts_df)
        print("  Generating Chart 15: Correlation Heatmap...")
        paths["correlation_heatmap"]   = self.plot_correlation_heatmap(ts_df)
        return paths
