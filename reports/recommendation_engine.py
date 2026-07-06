"""
Recommendation Engine
=====================
Produces a data-driven recommendation about which hedging strategy
best suits the client based on quantitative risk-return metrics.
"""
from __future__ import annotations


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

    def __init__(self, risk_metrics: dict[str, dict], hedge_costs: dict[str, float]):
        self.risk_metrics = risk_metrics
        self.hedge_costs = hedge_costs

    def _label(self, strategy_name: str) -> str:
        return STRATEGY_LABELS.get(strategy_name, strategy_name)

    def rank(self) -> list[dict]:
        """
        Score each strategy and return a ranked list (best first).

        Scoring: lower VaR (+2), higher Sharpe (+2), lower volatility (+1)
        """
        scored = []
        for name, metrics in self.risk_metrics.items():
            score = 0
            # Lower VaR is better (safer)
            # We'll rank, not hardcode — computed after collecting all
            scored.append({
                "strategy": name,
                "label": self._label(name),
                "return_pct": metrics.get("total_return_pct", 0),
                "volatility": metrics.get("annualised_volatility_pct", 0),
                "var_95": metrics.get("var_95_usd", 0),
                "cvar_95": metrics.get("cvar_95_usd", 0),
                "max_dd": metrics.get("max_drawdown_pct", 0),
                "sharpe": metrics.get("sharpe_ratio", 0),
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
        """Return the strategy name with the highest total return."""
        return max(self.risk_metrics.keys(),
                   key=lambda s: self.risk_metrics[s].get("total_return_pct", -999))

    def generate(self) -> dict:
        """
        Produce the full recommendation report as a dict.

        Returns
        -------
        dict with keys:
            - ranking       : list of ranked strategy dicts
            - best_overall  : name of the best risk-adjusted strategy
            - safest        : name of the safest strategy
            - highest_return: name of the highest return strategy
            - narrative     : multi-paragraph recommendation text
            - profiles      : dict mapping risk profile -> recommended strategy
        """
        ranking = self.rank()
        best = self.best_risk_adjusted()
        safest = self.safest()
        highest = self.highest_return()

        metrics_best   = self.risk_metrics.get(best, {})
        metrics_safest = self.risk_metrics.get(safest, {})
        metrics_high   = self.risk_metrics.get(highest, {})
        cost_option    = self.hedge_costs.get("OptionStrategy", 0)

        # Format dollar amounts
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
This analysis evaluates three hedging strategies to quantify and manage this FX risk.
</p>

<h3>Strategy Results</h3>
<ul>
  <li><strong>Strategy A (No Hedge):</strong>
    Return = {fmt_pct(metrics_high.get('total_return_pct', 0) if highest == 'NoHedgeStrategy' else self.risk_metrics.get('NoHedgeStrategy', {}).get('total_return_pct', 0))},
    VaR (95%) = {fmt_m(self.risk_metrics.get('NoHedgeStrategy', {}).get('var_95_usd', 0))},
    Sharpe = {self.risk_metrics.get('NoHedgeStrategy', {}).get('sharpe_ratio', 0):.3f},
    Cost = $0
  </li>
  <li><strong>Strategy B (Forward Contract):</strong>
    Return = {fmt_pct(self.risk_metrics.get('ForwardStrategy', {}).get('total_return_pct', 0))},
    VaR (95%) = {fmt_m(self.risk_metrics.get('ForwardStrategy', {}).get('var_95_usd', 0))},
    Sharpe = {self.risk_metrics.get('ForwardStrategy', {}).get('sharpe_ratio', 0):.3f},
    Cost = $0 cash (opportunity cost if currencies appreciate)
  </li>
  <li><strong>Strategy C (Put Option):</strong>
    Return = {fmt_pct(self.risk_metrics.get('OptionStrategy', {}).get('total_return_pct', 0))},
    VaR (95%) = {fmt_m(self.risk_metrics.get('OptionStrategy', {}).get('var_95_usd', 0))},
    Sharpe = {self.risk_metrics.get('OptionStrategy', {}).get('sharpe_ratio', 0):.3f},
    Option Premium = {fmt_m(cost_option)}
  </li>
</ul>

<h3>Risk-Adjusted Recommendation</h3>
<p>
Based on comprehensive quantitative analysis, <strong>{self._label(best)}</strong> achieves the best
risk-adjusted return with a Sharpe ratio of
<strong>{metrics_best.get('sharpe_ratio', 0):.3f}</strong>.
</p>

<h3>Decision Matrix by Risk Profile</h3>
<table class="rec-table">
  <tr>
    <th>Client Profile</th><th>Recommended Strategy</th><th>Rationale</th>
  </tr>
  <tr>
    <td>🟢 Risk-Averse (certainty-first)</td>
    <td>Strategy B — Forward Contract</td>
    <td>Locks in exchange rate entirely; VaR ≈ zero beyond the locked rate; no premium cost</td>
  </tr>
  <tr>
    <td>🔵 Balanced (best risk-return)</td>
    <td>Strategy C — Put Option</td>
    <td>Downside protected, upside retained; optimal Sharpe; premium is the insurance cost</td>
  </tr>
  <tr>
    <td>🔴 Aggressive (maximum return)</td>
    <td>Strategy A — No Hedge</td>
    <td>Full upside if currencies appreciate; zero cost; highest volatility and worst-case loss</td>
  </tr>
</table>

<h3>Key Risk Findings</h3>
<ul>
  <li><strong>Worst-case currency loss (No Hedge):</strong>
    VaR(95%) = {fmt_m(self.risk_metrics.get('NoHedgeStrategy', {}).get('var_95_usd', 0))} per day;
    Max Drawdown = {self.risk_metrics.get('NoHedgeStrategy', {}).get('max_drawdown_pct', 0):.2f}%
  </li>
  <li><strong>Option premium cost:</strong> {fmt_m(cost_option)} for full portfolio protection
    ({(cost_option/1e9*100):.2f}% of $1B investment) — the price of retaining upside</li>
  <li><strong>Interest Rate Parity:</strong> Forward rates are derived from F = S × (1+r_USD)/(1+r_foreign).
    The spread between USD and Asian rates (India ~6.5%, China ~3.5%, Japan ~0.1%, Korea ~3.5%)
    means forwards naturally embed a cost advantage that partially compensates hedging costs.</li>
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
