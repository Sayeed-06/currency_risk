"""
FX Currency Risk — Hedging Strategy Analysis
Main Orchestration Script
"""
import os
import pandas as pd
from pathlib import Path

from core.market_data import MarketData
from core.investment import Investment
from core.portfolio import Portfolio

from strategies.no_hedge import NoHedgeStrategy
from strategies.forward_strategy import ForwardStrategy
from strategies.option_strategy import OptionStrategy

from analytics.timeseries_engine import TimeSeriesEngine
from analytics.sensitivity_engine import SensitivityEngine
from risk.risk_engine import RiskEngine
from visualization.chart_engine import ChartEngine
from reports.recommendation_engine import RecommendationEngine
from reports.report_generator import ReportGenerator
from reports.export_results import ExportEngine

def main():
    print("="*60)
    print("FX HEDGING STRATEGY ANALYSIS".center(60))
    print("="*60)

    # 1. Load Market Data
    print("\n[1/7] Loading Market Data...")
    data_dir = Path("data")
    
    inr_data = MarketData(str(data_dir / "USDINR.csv"), "USD/INR")
    cnh_data = MarketData(str(data_dir / "USDCNH.csv"), "USD/CNH")
    jpy_data = MarketData(str(data_dir / "USDJPY.csv"), "USD/JPY")
    krw_data = MarketData(str(data_dir / "USDKRW.csv"), "USD/KRW")
    
    for md in [inr_data, cnh_data, jpy_data, krw_data]:
        md.load_data()
        
    print(f"      Loaded data from {inr_data.first_date().strftime('%Y-%m-%d')} "
          f"to {inr_data.last_date().strftime('%Y-%m-%d')}")

    # 2. Setup Portfolio
    print("[2/7] Initialising $1B Asian Portfolio...")
    portfolio = Portfolio("Asian Investments 2024")
    
    # Each market gets $250M USD
    investment_amount_usd = 250_000_000
    
    # We use the initial spot rate to determine how much local currency that buys
    # Convert USD to local: Local Amount = USD Amount * Spot (if quote is USD/Local)
    investment_date = inr_data.first_date().strftime('%Y-%m-%d')
    maturity = inr_data.last_date().strftime('%Y-%m-%d')

    inv_inr = Investment("India", investment_amount_usd, inr_data, investment_date, maturity, "USDINR")
    inv_cnh = Investment("China", investment_amount_usd, cnh_data, investment_date, maturity, "USDCNH")
    inv_jpy = Investment("Japan", investment_amount_usd, jpy_data, investment_date, maturity, "USDJPY")
    inv_krw = Investment("South Korea", investment_amount_usd, krw_data, investment_date, maturity, "USDKRW")
    
    portfolio.add_investment(inv_inr)
    portfolio.add_investment(inv_cnh)
    portfolio.add_investment(inv_jpy)
    portfolio.add_investment(inv_krw)
    
    total_usd = portfolio.total_usd_investment()
    print(f"      Total Portfolio Value: ${total_usd/1e6:.1f}M")

    # Capture initial exposure
    exposure_data = {}
    for inv in portfolio:
        initial_spot = inv.market_data.get_snapshot(inr_data.first_date())["Spot"]
        local_amt = inv.convert_to_local_currency()
        exposure_data[inv.country] = {
            "usd_investment": inv.usd_amount,
            "local_currency_exposure": local_amt / initial_spot  # equivalent back in USD for chart
        }

    # 3. Setup Strategies
    print("[3/7] Configuring Hedging Strategies...")
    strategies = {
        "NoHedgeStrategy": NoHedgeStrategy(),
        "ForwardStrategy": ForwardStrategy(),
        "OptionStrategy": OptionStrategy()
    }

    # 4. Run Time-Series Engine
    print("[4/7] Running Time-Series Engine...")
    all_dates = inr_data.all_dates()
    # The problem statement defines a 1-year horizon.
    # So we restrict the simulation to 1 year of trading days (approx 252 days) from the start.
    start_date = all_dates[0]
    one_year_later = start_date + pd.DateOffset(years=1)
    dates = [d for d in all_dates if d <= one_year_later]
    
    ts_engine = TimeSeriesEngine(portfolio, strategies, dates)
    ts_df, hedge_costs = ts_engine.run_with_hedge_costs()
    
    print(f"      Evaluated {len(ts_df)} trading days for 3 strategies")

    # 5. Run Risk Engine
    print("[5/7] Computing Risk Metrics...")
    risk_engine = RiskEngine(risk_free_rate=0.045)  # 4.5% USD risk free rate
    risk_result = risk_engine.analyze(ts_df, initial_investment=total_usd)
    risk_metrics = risk_result.strategy_metrics
    
    for s_name, m in risk_metrics.items():
        print(f"      {s_name:18s} | Return: {m['total_return_pct']:+6.2f}% | "
              f"VaR 95%: ${m['var_95_usd']/1e6:5.1f}M | Sharpe: {m['sharpe_ratio']:5.2f}")

    # 6. Run Sensitivity Engine
    print("\n[6/8] Running Start-Date Sensitivity Analysis (This evaluates all valid historical entry dates)...")
    market_datasets = [inr_data, cnh_data, jpy_data, krw_data]
    sens_engine = SensitivityEngine(market_datasets=market_datasets, investment_per_country=investment_amount_usd)
    sens_df = sens_engine.run()
    sens_stats = sens_engine.compute_statistics(sens_df)
    print(f"      Evaluated {len(sens_df)} unique historical start dates for 1-year horizons.")

    # 7. Generate Charts
    print("\n[7/8] Generating Visualizations...")
    chart_engine = ChartEngine("reports/charts")
    chart_paths = chart_engine.generate_all(
        ts_df, risk_metrics, hedge_costs, exposure_data, total_usd
    )
    
    # Generate Sensitivity Charts
    print("  Generating Chart 9: Sensitivity Return Distribution...")
    chart_paths["sensitivity_distribution"] = chart_engine.plot_sensitivity_distribution(sens_df)
    print("  Generating Chart 10: Sensitivity Timeseries...")
    chart_paths["sensitivity_timeseries"] = chart_engine.plot_sensitivity_timeseries(sens_df)
    print("  Generating Chart 11: Sensitivity Rolling Avg...")
    chart_paths["sensitivity_rolling"] = chart_engine.plot_sensitivity_rolling(sens_df)

    # 8. Generate Recommendation & Final HTML Report
    print("\n[8/8] Generating Recommendation & Final Report...")
    rec_engine = RecommendationEngine(risk_metrics, hedge_costs, sens_stats)
    recommendation = rec_engine.generate()
    
    report_gen = ReportGenerator("reports/fx_hedging_report.html")
    report_path = report_gen.generate(
        risk_metrics=risk_metrics,
        hedge_costs=hedge_costs,
        chart_paths=chart_paths,
        recommendation=recommendation,
        portfolio_summary={"total_investment": total_usd},
        sensitivity_stats=sens_stats
    )

    print("="*60)
    print("✅ SUCCESS")
    print(f"HTML Report generated at: {os.path.abspath(report_path)}")
    
    # 9. Run Final Export Deliverables
    print("\n[9/9] Generating Excel and PowerPoint Deliverables...")
    results = {
        "risk_metrics": risk_metrics,
        "hedge_costs": hedge_costs,
        "recommendation": recommendation,
        "total_investment": total_usd,
        "sensitivity_df": sens_df,
        "sensitivity_stats": sens_stats,
        "portfolio": portfolio,
        "strategies": strategies
    }
    exporter = ExportEngine(results)
    
    excel_path = "reports/Barclays_FX_Analysis.xlsx"
    exporter.export_excel(excel_path)
    print(f"Excel Workbook generated at: {os.path.abspath(excel_path)}")
    
    ppt_path = "reports/Barclays_Executive_Summary.pptx"
    exporter.export_ppt(ppt_path)
    print(f"PowerPoint Summary generated at: {os.path.abspath(ppt_path)}")
    print("="*60)


if __name__ == "__main__":
    main()
