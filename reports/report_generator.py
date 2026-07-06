"""
HTML Report Generator
=====================
Generates a self-contained, styled HTML report embedding all charts
and the quantitative recommendation.
"""
from __future__ import annotations

import base64
import os
from datetime import datetime
from pathlib import Path


STRATEGY_LABELS = {
    "NoHedgeStrategy": "Strategy A — No Hedge",
    "ForwardStrategy":  "Strategy B — Forward Contract",
    "OptionStrategy":   "Strategy C — Put Option",
}

STRATEGY_COLORS = {
    "NoHedgeStrategy": "#E74C3C",
    "ForwardStrategy":  "#2ECC71",
    "OptionStrategy":   "#3498DB",
}


def _img_to_base64(path: str) -> str:
    """Convert a PNG file to a base64 data URI for embedding in HTML."""
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/png;base64,{data}"


def _fmt_m(v: float) -> str:
    return f"${v/1e6:.2f}M"


def _fmt_pct(v: float) -> str:
    sign = "+" if v >= 0 else ""
    return f"{sign}{v:.2f}%"


class ReportGenerator:
    """
    Generates an HTML report embedding all charts, risk metrics, and recommendation.

    Parameters
    ----------
    output_path : str | Path
        Full path for the output HTML file.
    """

    def __init__(self, output_path: str | Path = "reports/fx_hedging_report.html"):
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def _label(self, s: str) -> str:
        return STRATEGY_LABELS.get(s, s)

    def _color(self, s: str) -> str:
        return STRATEGY_COLORS.get(s, "#888")

    def generate(
        self,
        risk_metrics: dict[str, dict],
        hedge_costs: dict[str, float],
        chart_paths: dict[str, str],
        recommendation: dict,
        portfolio_summary: dict,
        sensitivity_stats: pd.DataFrame = None,
    ) -> str:
        """
        Generate the full HTML report.

        Returns
        -------
        str
            Path to the generated HTML file.
        """
        now = datetime.now().strftime("%d %B %Y, %H:%M")

        # Embed charts
        chart_tags = {}
        for key, path in chart_paths.items():
            if path and os.path.exists(path):
                uri = _img_to_base64(path)
                chart_tags[key] = f'<img src="{uri}" class="chart-img" alt="{key}">'
            else:
                chart_tags[key] = f'<p class="no-chart">Chart not available: {key}</p>'

        # Build risk metrics table rows
        metric_rows = ""
        for strategy, metrics in risk_metrics.items():
            color = self._color(strategy)
            label = self._label(strategy)
            hcost = hedge_costs.get(strategy, 0)
            metric_rows += f"""
            <tr>
              <td style="border-left:4px solid {color}; font-weight:bold;">{label}</td>
              <td>{_fmt_m(metrics.get('final_value_usd', 0))}</td>
              <td class="{'pos' if metrics.get('total_pnl_usd', 0) >= 0 else 'neg'}">{_fmt_m(metrics.get('total_pnl_usd', 0))}</td>
              <td class="{'pos' if metrics.get('total_return_pct', 0) >= 0 else 'neg'}">{_fmt_pct(metrics.get('total_return_pct', 0))}</td>
              <td>{metrics.get('annualised_volatility_pct', 0):.2f}%</td>
              <td class="neg">{_fmt_m(metrics.get('var_95_usd', 0))}</td>
              <td class="neg">{_fmt_m(metrics.get('cvar_95_usd', 0))}</td>
              <td class="neg">{metrics.get('max_drawdown_pct', 0):.2f}%</td>
              <td>{metrics.get('sharpe_ratio', 0):.3f}</td>
              <td>{metrics.get('sortino_ratio', 0):.3f}</td>
              <td>{_fmt_m(hcost)}</td>
            </tr>
            """

        # Ranking table
        ranking_rows = ""
        for i, item in enumerate(recommendation.get("ranking", [])):
            medal = ["🥇", "🥈", "🥉"][i] if i < 3 else str(i + 1)
            ranking_rows += f"""
            <tr>
              <td>{medal}</td>
              <td style="color:{self._color(item['strategy'])}; font-weight:bold;">{item['label']}</td>
              <td>{_fmt_pct(item['return_pct'])}</td>
              <td>{item['volatility']:.2f}%</td>
              <td>{_fmt_m(item['var_95'])}</td>
              <td>{item['sharpe']:.3f}</td>
              <td>{_fmt_m(item['hedge_cost'])}</td>
            </tr>
            """

        # Sensitivity Analysis Section
        sensitivity_html = ""
        if sensitivity_stats is not None and not sensitivity_stats.empty:
            sens_rows = ""
            for _, row in sensitivity_stats.iterrows():
                strategy = row["Strategy"]
                color = self._color(strategy)
                label = self._label(strategy)
                sens_rows += f"""
                <tr>
                  <td style="border-left:4px solid {color}; font-weight:bold;">{label}</td>
                  <td class="{'pos' if row['Average Return'] >= 0 else 'neg'}">{_fmt_pct(row['Average Return'])}</td>
                  <td class="{'pos' if row['Median Return'] >= 0 else 'neg'}">{_fmt_pct(row['Median Return'])}</td>
                  <td>{row['Std Dev']:.2f}%</td>
                  <td class="{'pos' if row['Best Return'] >= 0 else 'neg'}">{_fmt_pct(row['Best Return'])}</td>
                  <td class="{'pos' if row['Worst Return'] >= 0 else 'neg'}">{_fmt_pct(row['Worst Return'])}</td>
                  <td>{row['Win Count']}</td>
                  <td>{row['Win Rate (%)']:.1f}%</td>
                </tr>
                """
                
            sensitivity_html = f"""
<div class="section">
  <h2><span class="icon">🔍</span> Start-Date Sensitivity Analysis (All Historical Entry Dates)</h2>
  <p style="color: var(--text); margin-bottom: 16px; font-size: 14px; line-height: 1.6;">
    The investment horizon remains fixed at one year. Only the historical investment start date changes. 
    This analysis evaluates whether the recommended hedging strategy remains consistent across all possible 
    historical entry dates contained in the dataset, identifying whether the preference depends on market timing.
  </p>
  <div style="overflow-x:auto">
  <table>
    <thead>
      <tr>
        <th>Strategy</th>
        <th>Average 1-Yr Return</th>
        <th>Median Return</th>
        <th>Std Dev</th>
        <th>Best Return</th>
        <th>Worst Return</th>
        <th>Win Count</th>
        <th>Win Rate</th>
      </tr>
    </thead>
    <tbody>
      {sens_rows}
    </tbody>
  </table>
  </div>
  <div class="chart-grid">
    <div class="chart-card">
      <div class="chart-title">Chart 9 — Return Distribution across Start Dates</div>
      {chart_tags.get("sensitivity_distribution", "")}
    </div>
    <div class="chart-card">
      <div class="chart-title">Chart 10 — Rolling 30-Day Avg 1-Yr Returns</div>
      {chart_tags.get("sensitivity_rolling", "")}
    </div>
  </div>
  <div class="chart-grid">
    <div class="chart-card" style="grid-column: span 2;">
      <div class="chart-title">Chart 11 — 1-Year Returns by Entry Date</div>
      {chart_tags.get("sensitivity_timeseries", "")}
    </div>
  </div>
</div>
"""

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>FX Currency Risk — Hedging Strategy Analysis</title>
<meta name="description" content="Quantitative analysis of FX hedging strategies for a $1B Asian market portfolio">
<style>
  :root {{
    --bg: #0D1117;
    --panel: #161B22;
    --border: #21262D;
    --text: #C9D1D9;
    --accent: #58A6FF;
    --green: #2ECC71;
    --red: #E74C3C;
    --blue: #3498DB;
    --yellow: #F39C12;
    --white: #FFFFFF;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    font-size: 14px;
    line-height: 1.6;
  }}
  .hero {{
    background: linear-gradient(135deg, #0D1117 0%, #161B22 50%, #1C2128 100%);
    border-bottom: 1px solid var(--border);
    padding: 48px 64px;
    position: relative;
    overflow: hidden;
  }}
  .hero::before {{
    content: '';
    position: absolute; top: 0; left: 0; right: 0; bottom: 0;
    background: radial-gradient(ellipse at 70% 50%, rgba(88,166,255,0.06) 0%, transparent 70%);
  }}
  .hero h1 {{
    font-size: 2.4rem;
    font-weight: 700;
    color: var(--white);
    margin-bottom: 10px;
    letter-spacing: -0.5px;
  }}
  .hero h1 span {{ color: var(--accent); }}
  .hero p {{ color: #8B949E; font-size: 1rem; margin-bottom: 4px; }}
  .hero .badges {{
    display: flex; gap: 12px; margin-top: 18px; flex-wrap: wrap;
  }}
  .badge {{
    background: var(--panel);
    border: 1px solid var(--border);
    padding: 5px 14px;
    border-radius: 20px;
    font-size: 12px;
    color: var(--accent);
    font-weight: 600;
  }}

  .container {{ max-width: 1280px; margin: 0 auto; padding: 40px 32px; }}

  .section {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 32px;
    margin-bottom: 32px;
  }}
  .section h2 {{
    font-size: 1.4rem;
    font-weight: 700;
    color: var(--white);
    margin-bottom: 20px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .section h2 .icon {{ font-size: 1.2rem; }}

  /* Stats row */
  .stats-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
  }}
  .stat-card {{
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px;
    text-align: center;
  }}
  .stat-card .value {{
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--accent);
    display: block;
  }}
  .stat-card .label {{
    font-size: 11px;
    color: #8B949E;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-top: 4px;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }}
  th {{
    background: var(--bg);
    color: var(--accent);
    font-weight: 600;
    text-align: center;
    padding: 10px 12px;
    border: 1px solid var(--border);
    white-space: nowrap;
  }}
  td {{
    text-align: center;
    padding: 9px 12px;
    border: 1px solid var(--border);
    color: var(--text);
  }}
  tr:nth-child(even) td {{ background: rgba(255,255,255,0.02); }}
  .pos {{ color: var(--green); font-weight: 600; }}
  .neg {{ color: var(--red); font-weight: 600; }}

  /* Charts */
  .chart-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(560px, 1fr));
    gap: 24px;
    margin-top: 16px;
  }}
  .chart-card {{
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
  }}
  .chart-card .chart-title {{
    font-size: 12px;
    font-weight: 600;
    color: #8B949E;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    padding: 12px 16px 8px;
    border-bottom: 1px solid var(--border);
  }}
  .chart-img {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .no-chart {{ padding: 20px; color: #8B949E; font-style: italic; }}

  /* Recommendation */
  .recommendation h2 {{ color: var(--white); }}
  .recommendation h3 {{ color: var(--accent); font-size: 1rem; margin: 20px 0 10px; }}
  .recommendation p {{ color: var(--text); margin-bottom: 12px; line-height: 1.7; }}
  .recommendation ul {{ list-style: disc; padding-left: 22px; margin-bottom: 12px; }}
  .recommendation li {{ margin-bottom: 6px; }}
  .recommendation strong {{ color: var(--white); }}

  .rec-table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
  .rec-table th {{ background: #21262D; color: var(--accent); padding: 10px 14px; text-align: left; border: 1px solid var(--border); }}
  .rec-table td {{ padding: 9px 14px; border: 1px solid var(--border); color: var(--text); }}
  .rec-table tr:nth-child(even) td {{ background: rgba(255,255,255,0.02); }}

  .footer {{
    text-align: center;
    padding: 32px;
    color: #484F58;
    font-size: 12px;
    border-top: 1px solid var(--border);
    margin-top: 16px;
  }}
</style>
</head>
<body>

<!-- ─── HERO ─────────────────────────────────────────────────────────────── -->
<div class="hero">
  <h1>FX <span>Currency Risk</span> — Hedging Strategy Analysis</h1>
  <p>$1 Billion Portfolio &nbsp;|&nbsp; India · China · Japan · South Korea &nbsp;|&nbsp; 1-Year Horizon</p>
  <p>Report generated: {now}</p>
  <div class="badges">
    <span class="badge">Garman-Kohlhagen Pricing</span>
    <span class="badge">Historical VaR &amp; CVaR</span>
    <span class="badge">Interest Rate Parity</span>
    <span class="badge">3 Strategies Compared</span>
    <span class="badge">8 Risk Metrics</span>
  </div>
</div>

<div class="container">

<!-- ─── PORTFOLIO OVERVIEW ───────────────────────────────────────────────── -->
<div class="section">
  <h2><span class="icon">💼</span> Portfolio Overview</h2>
  <div class="stats-grid">
    <div class="stat-card">
      <span class="value">$1.00B</span>
      <span class="label">Total Investment</span>
    </div>
    <div class="stat-card">
      <span class="value">$250M</span>
      <span class="label">Per Country</span>
    </div>
    <div class="stat-card">
      <span class="value">4</span>
      <span class="label">Asian Markets</span>
    </div>
    <div class="stat-card">
      <span class="value">1 Year</span>
      <span class="label">Investment Horizon</span>
    </div>
    <div class="stat-card">
      <span class="value">3</span>
      <span class="label">Strategies Evaluated</span>
    </div>
    <div class="stat-card">
      <span class="value">4.5%</span>
      <span class="label">USD Risk-Free Rate</span>
    </div>
  </div>
  <table>
    <thead>
      <tr>
        <th>Country</th><th>Currency Pair</th><th>USD Invested</th>
        <th>Local Rate (est.)</th><th>Strategy</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>🇮🇳 India</td><td>USD/INR</td><td>$250M</td><td>6.5%</td><td>All three</td></tr>
      <tr><td>🇨🇳 China</td><td>USD/CNH</td><td>$250M</td><td>3.5%</td><td>All three</td></tr>
      <tr><td>🇯🇵 Japan</td><td>USD/JPY</td><td>$250M</td><td>0.1%</td><td>All three</td></tr>
      <tr><td>🇰🇷 South Korea</td><td>USD/KRW</td><td>$250M</td><td>3.5%</td><td>All three</td></tr>
    </tbody>
  </table>
</div>

<!-- ─── RISK METRICS TABLE ───────────────────────────────────────────────── -->
<div class="section">
  <h2><span class="icon">📊</span> Comprehensive Risk Metrics</h2>
  <div style="overflow-x:auto">
  <table>
    <thead>
      <tr>
        <th>Strategy</th>
        <th>Final Value</th><th>Total PnL</th><th>Return</th>
        <th>Volatility</th><th>VaR (95%)</th><th>CVaR (95%)</th>
        <th>Max Drawdown</th><th>Sharpe</th><th>Sortino</th><th>Hedge Cost</th>
      </tr>
    </thead>
    <tbody>
      {metric_rows}
    </tbody>
  </table>
  </div>
</div>

<!-- ─── STRATEGY RANKING ─────────────────────────────────────────────────── -->
<div class="section">
  <h2><span class="icon">🏆</span> Strategy Ranking (by Sharpe Ratio)</h2>
  <table>
    <thead>
      <tr>
        <th>#</th><th>Strategy</th><th>Return</th><th>Volatility</th>
        <th>VaR (95%)</th><th>Sharpe Ratio</th><th>Hedge Cost</th>
      </tr>
    </thead>
    <tbody>
      {ranking_rows}
    </tbody>
  </table>
</div>

<!-- ─── CHARTS ───────────────────────────────────────────────────────────── -->
<div class="section">
  <h2><span class="icon">📈</span> Portfolio Performance Charts</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <div class="chart-title">Chart 1 — Portfolio Value Over Time</div>
      {chart_tags.get("portfolio_value", "")}
    </div>
    <div class="chart-card">
      <div class="chart-title">Chart 2 — Cumulative PnL</div>
      {chart_tags.get("cumulative_pnl", "")}
    </div>
  </div>
</div>

<div class="section">
  <h2><span class="icon">🎲</span> Risk Analysis Charts</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <div class="chart-title">Chart 3 — Distribution of Daily Returns</div>
      {chart_tags.get("return_distribution", "")}
    </div>
    <div class="chart-card">
      <div class="chart-title">Chart 4 — VaR Loss Distribution Histogram</div>
      {chart_tags.get("var_histogram", "")}
    </div>
  </div>
</div>

<div class="section">
  <h2><span class="icon">🌏</span> Exposure &amp; Cost Analysis</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <div class="chart-title">Chart 5 — Currency Exposure by Country</div>
      {chart_tags.get("currency_exposure", "")}
    </div>
    <div class="chart-card">
      <div class="chart-title">Chart 6 — Hedge Cost Comparison</div>
      {chart_tags.get("hedge_cost_comparison", "")}
    </div>
  </div>
</div>

<div class="section">
  <h2><span class="icon">🎯</span> Risk-Return Profile &amp; Summary</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <div class="chart-title">Chart 7 — Risk vs. Return (Bubble = VaR)</div>
      {chart_tags.get("risk_return_scatter", "")}
    </div>
    <div class="chart-card">
      <div class="chart-title">Chart 8 — Final Comparison Table</div>
      {chart_tags.get("comparison_table", "")}
    </div>
  </div>
</div>

<!-- ─── START-DATE SENSITIVITY ANALYSIS ────────────────────────────────────── -->
{sensitivity_html}

<!-- ─── RECOMMENDATION ───────────────────────────────────────────────────── -->
<div class="section recommendation">
  <h2><span class="icon">✅</span> Recommendation</h2>
  {recommendation.get("narrative", "<p>No recommendation generated.</p>")}
</div>

</div><!-- /container -->

<div class="footer">
  <p>FX Currency Risk — Hedging Strategy Analysis &nbsp;|&nbsp; Generated {now}</p>
  <p>Pricing: Garman-Kohlhagen (1983) &nbsp;|&nbsp; Risk: Historical Simulation &nbsp;|&nbsp; IRP: F = S × (1+r_d)/(1+r_f)</p>
</div>

</body>
</html>"""

        with open(self.output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return str(self.output_path)
