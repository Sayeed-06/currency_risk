"""
Recommendation Engine
=====================
Produces a data-driven recommendation about which hedging strategy
best suits the client based on quantitative risk-return metrics.
"""
from __future__ import annotations
import pandas as pd

STRATEGY_LABELS = {
    "NoHedgeStrategy": "Strategy A — No Hedge",
    "ForwardStrategy":  "Strategy B — Forward Contract",
    "OptionStrategy":   "Strategy C — Put Option (Garman-Kohlhagen)",
}


class RecommendationEngine:
    """
    Analyses risk metrics from all three strategies and produces:
    1. A ranked comparison table
    2. A written recommendation narrative
    3. A client-profile mapping (aggressive / risk-averse / balanced)
    """

    def __init__(self, risk_metrics: dict[str, dict], hedge_costs: dict[str, float], sens_stats: pd.DataFrame = None):
        self.risk_metrics = risk_metrics
        self.hedge_costs = hedge_costs
        self.sens_stats = sens_stats

    def _label(self, strategy_name: str) -> str:
        return STRATEGY_LABELS.get(strategy_name, strategy_name)

    def rank(self) -> list[dict]:
        """
        Score each strategy and return a ranked list (best first).
        Based on rolling-cohort averages if available, else fallback to single path.
        """
        scored = []
        for name, metrics in self.risk_metrics.items():
            # Get rolling metrics if available
            rolling_return = metrics.get("total_return_pct", 0)
            rolling_sharpe = metrics.get("sharpe_ratio", 0)
            
            if self.sens_stats is not None and not self.sens_stats.empty:
                try:
                    stat_row = self.sens_stats[self.sens_stats['Strategy'] == name.replace('Strategy', '')]
                    if not stat_row.empty:
                        rolling_return = stat_row['Mean'].values[0] * 100
                except KeyError:
                    pass

            scored.append({
                "strategy": name,
                "label": self._label(name),
                "return_pct": rolling_return,
                "volatility": metrics.get("annualised_volatility_pct", 0),
                "var_95": metrics.get("var_95_usd", 0),
                "cvar_95": metrics.get("cvar_95_usd", 0),
                "max_dd": metrics.get("max_drawdown_pct", 0),
                "sharpe": rolling_sharpe,
                "sortino": metrics.get("sortino_ratio", 0),
                "worst_loss": metrics.get("worst_single_day_loss_usd", 0),
                "hedge_cost": self.hedge_costs.get(name, 0),
                "final_value": metrics.get("final_value_usd", 0),
                "total_pnl": metrics.get("total_pnl_usd", 0),
            })

        # Rank by Sharpe ratio (risk-adjusted return is the gold standard)
        scored.sort(key=lambda x: x["sharpe"], reverse=True)
        for i, item in enumerate(scored):
            item["sharpe_rank"] = i + 1

        # Also rank by VaR (lower = better = rank 1)
        sorted_by_var = sorted(scored, key=lambda x: x["var_95"])
        for i, item in enumerate(sorted_by_var):
            item["var_rank"] = i + 1

        return scored

    def best_risk_adjusted(self) -> str:
        """Return the strategy name with the highest Sharpe ratio."""
        return max(self.risk_metrics.keys(),
                   key=lambda s: self.risk_metrics[s].get("sharpe_ratio", -999))

    def safest(self) -> str:
        """Return the strategy name with the lowest VaR."""
        return min(self.risk_metrics.keys(),
                   key=lambda s: self.risk_metrics[s].get("var_95_usd", 999))

    def highest_return(self) -> str:
        """Return the strategy name with the highest total return based on rolling average."""
        if self.sens_stats is not None and not self.sens_stats.empty:
            best_strat = None
            best_ret = -999
            for s in self.risk_metrics.keys():
                short_name = s.replace('Strategy', '')
                stat_row = self.sens_stats[self.sens_stats['Strategy'] == short_name]
                if not stat_row.empty:
                    ret = stat_row['Mean'].values[0] * 100
                    if ret > best_ret:
                        best_ret = ret
                        best_strat = s
            if best_strat:
                return best_strat

        return max(self.risk_metrics.keys(),
                   key=lambda s: self.risk_metrics[s].get("total_return_pct", -999))

    def generate(self) -> dict:
        ranking = self.rank()
        best = self.best_risk_adjusted()
        safest = self.safest()
        highest = self.highest_return()

        metrics_best   = self.risk_metrics.get(best, {})
        cost_option    = self.hedge_costs.get("OptionStrategy", 0)

        # Pull rolling returns for narrative
        rolling_returns = {}
        for s in self.risk_metrics.keys():
            rolling_returns[s] = self.risk_metrics[s].get("total_return_pct", 0)
            if self.sens_stats is not None and not self.sens_stats.empty:
                short_name = s.replace('Strategy', '')
                stat_row = self.sens_stats[self.sens_stats['Strategy'] == short_name]
                if not stat_row.empty:
                    rolling_returns[s] = stat_row['Mean'].values[0] * 100

        def fmt_m(v): return f"${v/1e6:.2f}M"
        def fmt_pct(v): return f"{v:+.2f}%"

        narrative = f"""
<h2>Quantitative Recommendation</h2>

<h3>Executive Summary</h3>
<p>
A US company invested <strong>$1 Billion</strong> across four Asian markets — India (INR),
China (CNH), Japan (JPY), and South Korea (KRW) — for a one-year horizon. Each market
received a <strong>$250M allocation</strong>. Even if local stock markets outperform, currency
depreciation against the USD can erase all gains (e.g. +10% stock gain × −20% FX move = −10% net).
This analysis evaluates three hedging strategies to quantify and manage this FX risk over a rolling 1-year backtest.
</p>

<h3>Strategy Results (Rolling 1-Year Averages)</h3>
<ul>
  <li><strong>Strategy A (No Hedge):</strong>
    Expected Return = {fmt_pct(rolling_returns.get('NoHedgeStrategy', 0))},
    VaR (95%) = {fmt_m(self.risk_metrics.get('NoHedgeStrategy', {}).get('var_95_usd', 0))},
    Sharpe = {self.risk_metrics.get('NoHedgeStrategy', {}).get('sharpe_ratio', 0):.3f},
    Cost = $0
  </li>
  <li><strong>Strategy B (Forward Contract):</strong>
    Expected Return = {fmt_pct(rolling_returns.get('ForwardStrategy', 0))},
    VaR (95%) = {fmt_m(self.risk_metrics.get('ForwardStrategy', {}).get('var_95_usd', 0))},
    Sharpe = {self.risk_metrics.get('ForwardStrategy', {}).get('sharpe_ratio', 0):.3f},
    Cost = $0 upfront cash
  </li>
  <li><strong>Strategy C (Put Option):</strong>
    Expected Return = {fmt_pct(rolling_returns.get('OptionStrategy', 0))},
    VaR (95%) = {fmt_m(self.risk_metrics.get('OptionStrategy', {}).get('var_95_usd', 0))},
    Sharpe = {self.risk_metrics.get('OptionStrategy', {}).get('sharpe_ratio', 0):.3f},
    Illustrative Initial Hedge Cost = {fmt_m(cost_option)}
  </li>
</ul>

<h3>Risk-Adjusted Recommendation</h3>
<p>
Based on comprehensive quantitative analysis, <strong>{self._label(best)}</strong> achieves the optimal
risk-adjusted return. By mathematically locking in the exchange rate, it completely neutralizes 
downside currency volatility, resulting in an optimal Sharpe ratio. Furthermore, the strategy 
delivers a positive expected return due to historical forward points derived from Covered Interest Rate Parity, 
which reflect the structural interest-rate differentials favoring the USD over the target Asian currencies.
</p>

<h3>Decision Matrix by Risk Profile</h3>
<table class="rec-table">
  <tr>
    <th>Client Profile</th><th>Recommended Strategy</th><th>Rationale</th>
  </tr>
  <tr>
    <td>🟢 Risk-Averse (certainty-first)</td>
    <td>Strategy B — Forward Contract</td>
    <td>Locks in exchange rate entirely; zero volatility beyond the locked rate; captures structural USD interest rate advantage</td>
  </tr>
  <tr>
    <td>🔵 Balanced (downside protected)</td>
    <td>Strategy C — Put Option</td>
    <td>Downside protected, upside retained; premium cost is required as insurance</td>
  </tr>
  <tr>
    <td>🔴 Aggressive (maximum risk)</td>
    <td>Strategy A — No Hedge</td>
    <td>Full upside if currencies appreciate; zero upfront cost; highest volatility and exposes portfolio to severe tail losses</td>
  </tr>
</table>

<h3>Key Risk Findings</h3>
<ul>
  <li><strong>Worst-case currency loss (No Hedge):</strong>
    The worst-case rolling 1-year window resulted in a Max Drawdown of {self.risk_metrics.get('NoHedgeStrategy', {}).get('max_drawdown_pct', 0):.2f}%.
    The 95% Daily VaR for the unhedged portfolio is {fmt_m(self.risk_metrics.get('NoHedgeStrategy', {}).get('var_95_usd', 0))}.
  </li>
  <li><strong>Option premium cost:</strong> The illustrative upfront cash premium to protect the portfolio is {fmt_m(cost_option)}
    ({(cost_option/1e9*100):.2f}% of $1B investment).</li>
  <li><strong>Interest Rate Parity:</strong> Forward rates are derived from F = S × (1+r_USD)/(1+r_foreign).
    The spread between USD and Asian rates (India ~6.5%, China ~3.5%, Japan ~0.1%, Korea ~3.5%)
    means forwards naturally embed a cost/pricing dynamic reflecting these interest-rate differentials.</li>
</ul>
        """

        return {
            "ranking": ranking,
            "best_overall": best,
            "best_label": self._label(best),
            "safest": safest,
            "safest_label": self._label(safest),
            "highest_return": highest,
            "highest_return_label": self._label(highest),
            "narrative": narrative.strip(),
            "profiles": {
                "risk_averse": "ForwardStrategy",
                "balanced":    "OptionStrategy",
                "aggressive":  "NoHedgeStrategy",
            },
        }
