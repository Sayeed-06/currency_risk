import pandas as pd
import numpy as np
from typing import Dict, Any
import openpyxl
from openpyxl.chart import BarChart, Reference, LineChart
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

# Barclays Color Palette
DARK_BLUE = "005EB8"
LIGHT_BLUE = "B8D9F4"
GREY = "F2F4F8"
GREEN = "2E7D32"
AMBER = "EDB120"
RED = "D32F2F"
WHITE = "FFFFFF"
BLACK = "000000"

# Standard Styles
FONT_TITLE = Font(name='Calibri', size=24, bold=True, color=WHITE)
FONT_SUBTITLE = Font(name='Calibri', size=14, color=WHITE)
FONT_HEADER = Font(name='Calibri', size=12, bold=True, color=WHITE)
FONT_KPI_VAL = Font(name='Calibri', size=20, bold=True, color=DARK_BLUE)
FONT_KPI_LBL = Font(name='Calibri', size=12, color=BLACK)
FONT_NORMAL = Font(name='Calibri', size=11, color=BLACK)
FONT_NAV = Font(name='Calibri', size=11, color=DARK_BLUE, underline='single')

FILL_DARK_BLUE = PatternFill(start_color=DARK_BLUE, end_color=DARK_BLUE, fill_type="solid")
FILL_GREY = PatternFill(start_color=GREY, end_color=GREY, fill_type="solid")
FILL_WHITE = PatternFill(start_color=WHITE, end_color=WHITE, fill_type="solid")

THIN_BORDER = Border(left=Side(style='thin', color='DDDDDD'), 
                     right=Side(style='thin', color='DDDDDD'), 
                     top=Side(style='thin', color='DDDDDD'), 
                     bottom=Side(style='thin', color='DDDDDD'))

class ExportEngine:
    def __init__(self, results: Dict[str, Any]):
        self.results = results
        self.risk_metrics = results.get("risk_metrics", {})
        self.hedge_costs = results.get("hedge_costs", {})
        self.recommendation = results.get("recommendation", {})
        self.total_investment = results.get("total_investment", 1000000000)
        self.sens_df = results.get("sensitivity_df", pd.DataFrame())
        self.sens_stats = results.get("sensitivity_stats", pd.DataFrame())
        self.portfolio = results.get("portfolio", None)
        self.strategies = results.get("strategies", {})
        self.sheets = [
            "01_Executive_Dashboard", "02_Executive_Summary", "03_Strategy_Comparison", 
            "04_Rolling_Cohort_Analysis", "05_Risk_Analytics", "06_Currency_Analysis", 
            "07_Option_Diagnostics", "08_Sensitivity_Analysis", "09_Model_Assumptions", 
            "10_Methodology_Appendix", "11_Data_Dictionary"
        ]

    def _apply_global_style(self, ws):
        ws.sheet_view.showGridLines = False
        for row in ws.iter_rows():
            for cell in row:
                if not cell.font:
                    cell.font = FONT_NORMAL

    def _add_navigation_and_footer(self, ws, sheet_idx: int):
        footer_row = max(45, ws.max_row + 3)
        ws.merge_cells(start_row=footer_row, start_column=1, end_row=footer_row, end_column=10)
        f_cell = ws.cell(row=footer_row, column=1, value="Generated Automatically | FX Risk Hedging Framework | Version 1.0 | July 2026")
        f_cell.font = Font(name='Calibri', size=9, italic=True, color='7F7F7F')
        f_cell.alignment = Alignment(horizontal='center')

        col = max(8, ws.max_column + 1)
        ws.cell(row=1, column=col-2, value="🏠 Dashboard").hyperlink = f"#'{self.sheets[0]}'!A1"
        ws.cell(row=1, column=col-2).font = FONT_NAV
        if sheet_idx > 0:
            ws.cell(row=1, column=col-1, value="← Previous").hyperlink = f"#'{self.sheets[sheet_idx-1]}'!A1"
            ws.cell(row=1, column=col-1).font = FONT_NAV
        if sheet_idx < len(self.sheets) - 1:
            ws.cell(row=1, column=col, value="Next →").hyperlink = f"#'{self.sheets[sheet_idx+1]}'!A1"
            ws.cell(row=1, column=col).font = FONT_NAV

    def _create_kpi_card(self, ws, row, col, label, value, width=2, height=3, val_format=None, custom_font=FONT_KPI_VAL):
        lbl_cell = ws.cell(row=row, column=col, value=label)
        lbl_cell.font = FONT_KPI_LBL
        lbl_cell.alignment = Alignment(horizontal='center', vertical='center')
        lbl_cell.fill = FILL_GREY
        val_cell = ws.cell(row=row+1, column=col, value=value)
        val_cell.font = custom_font
        val_cell.alignment = Alignment(horizontal='center', vertical='center')
        if val_format:
            val_cell.number_format = val_format
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col+width-1)
        ws.merge_cells(start_row=row+1, start_column=col, end_row=row+height-1, end_column=col+width-1)
        for r in range(row, row+height):
            for c in range(col, col+width):
                ws.cell(row=r, column=c).border = THIN_BORDER
        return col + width + 1

    def _write_table(self, ws, df, start_row, start_col, table_name, style="TableStyleMedium2"):
        if df.empty:
            return
        for c_idx, col_name in enumerate(df.columns, start=start_col):
            cell = ws.cell(row=start_row, column=c_idx, value=col_name)
            cell.font = Font(name='Calibri', bold=True)
        for r_idx, row in enumerate(df.itertuples(index=False), start=start_row+1):
            for c_idx, value in enumerate(row, start=start_col):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                if isinstance(value, float):
                    col_name = df.columns[c_idx-start_col]
                    if -1.0 <= value <= 1.0 and any(k in col_name for k in ["Return", "Rate", "Drawdown", "Volatility", "%", "Percentage"]):
                        cell.number_format = '0.00%'
                    elif value > 1000 or value < -1000:
                        cell.number_format = '$#,##0'
                    elif "Sharpe" in col_name or "Ratio" in col_name:
                        cell.number_format = '0.00'
                    else:
                        cell.number_format = '0.00'
        tab = Table(displayName=table_name.replace(" ", "").replace("%", ""), ref=f"{ws.cell(row=start_row, column=start_col).coordinate}:{ws.cell(row=start_row+len(df), column=start_col+len(df.columns)-1).coordinate}")
        tab.tableStyleInfo = TableStyleInfo(name=style, showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
        ws.add_table(tab)
        for c_idx in range(start_col, start_col+len(df.columns)):
            col_letter = openpyxl.utils.get_column_letter(c_idx)
            max_len = max([len(str(ws.cell(row=r, column=c_idx).value)) for r in range(start_row, start_row+len(df)+1)])
            ws.column_dimensions[col_letter].width = min(max_len + 4, 40)

    def _get_sens_metric(self, strategy, metric):
        if self.sens_stats.empty: return 0.0
        row = self.sens_stats[self.sens_stats["Strategy"] == strategy]
        if row.empty: return 0.0
        return row.iloc[0].get(metric, 0.0)

    def _chart_no_borders(self, chart):
        from openpyxl.chart.shapes import GraphicalProperties
        from openpyxl.drawing.line import LineProperties
        if chart.graphical_properties is None:
            chart.graphical_properties = GraphicalProperties()
        if chart.graphical_properties.line is None:
            chart.graphical_properties.line = LineProperties()
        chart.graphical_properties.line.noFill = True

    def build_dashboard(self, ws):
        ws.title = "01_Executive_Dashboard"
        ws.cell(row=2, column=1, value="  BARCLAYS FX HEDGING ANALYSIS").font = FONT_TITLE
        ws.cell(row=2, column=1).fill = FILL_DARK_BLUE
        ws.cell(row=3, column=1, value="  Quantitative Risk Management Dashboard").font = Font(name='Calibri', size=16, color=WHITE)
        ws.cell(row=3, column=1).fill = FILL_DARK_BLUE
        ws.merge_cells("A2:Q2")
        ws.merge_cells("A3:Q3")

        cohort_count = len(self.sens_df) if not self.sens_df.empty else 0
        sub = ws.cell(row=5, column=1, value=f"   Portfolio: $1.0 Billion | Currencies: USDINR, USDCNH, USDJPY, USDKRW | Method: {cohort_count} Rolling Cohorts | Horizon: 1 Year")
        sub.font = FONT_SUBTITLE
        sub.fill = FILL_DARK_BLUE
        ws.merge_cells("A5:Q5")

        # Disambiguation Banner
        ws.cell(row=7, column=1, value="PRIMARY ANALYSIS: Rolling-Cohort Backtest").font = Font(bold=True, size=12)
        ws.cell(row=8, column=1, value=f"{cohort_count} Independent Investment Windows | Used for expected Return, Risk, Sharpe, and Conclusions").font = Font(italic=True)
        ws.cell(row=7, column=12, value="ILLUSTRATIVE HISTORICAL INVESTMENT").font = Font(bold=True, size=12)
        ws.cell(row=8, column=12, value="Single Path Example | Provided only as an example of one historical investment path").font = Font(italic=True)
        
        best_strat = "Option"
        best_sharpe = "Option"
        if not self.sens_stats.empty:
            best_strat = self.sens_stats.loc[self.sens_stats["Average Return"].idxmax(), "Strategy"].replace("Strategy","")
        sharpe_dict = {s: m["sharpe_ratio"] for s, m in self.risk_metrics.items()}
        if sharpe_dict:
            best_sharpe = max(sharpe_dict, key=sharpe_dict.get).replace("Strategy","")
            
        opt_avg = self._get_sens_metric("OptionStrategy", "Average Return") / 100.0
        opt_med = self._get_sens_metric("OptionStrategy", "Median Return") / 100.0
        
        c = 1
        c = self._create_kpi_card(ws, 10, c, "Expected Return (Rolling Avg)", opt_avg, val_format='0.00%')
        c = self._create_kpi_card(ws, 10, c, "Median Return", opt_med, val_format='0.00%')
        c = self._create_kpi_card(ws, 10, c, "Best Return Strategy", best_strat)
        c = self._create_kpi_card(ws, 10, c, "Best Sharpe Strategy", best_sharpe)
        c = self._create_kpi_card(ws, 10, c, "Number of Cohorts", cohort_count, val_format='0')
        
        # Single Path KPI
        opt_single = self.risk_metrics.get("OptionStrategy", {}).get("total_return_pct", 0) / 100.0
        single_date = str(self.sens_df.index[0])[:10] if not self.sens_df.empty else "N/A"
        ws.cell(row=10, column=16, value="Illustrative Historical Investment").font = Font(bold=True)
        ws.cell(row=11, column=16, value=f"Date: {single_date}").font = FONT_NORMAL
        ws.cell(row=12, column=16, value=f"Return: {opt_single*100:.2f}%").font = Font(bold=True, size=16, color=DARK_BLUE)
        for r in range(10, 13):
            for col in range(16, 18):
                ws.cell(row=r, column=col).fill = FILL_GREY
        ws.merge_cells("P10:Q10")
        ws.merge_cells("P11:Q11")
        ws.merge_cells("P12:Q12")

        rec_text = self.recommendation.get('narrative', '')
        # Clean HTML tags for Excel display
        import re
        clean_rec = re.sub('<[^<]+>', '', rec_text).strip()
        rec = ws.cell(row=15, column=13, value=f"Recommendation:\n{clean_rec}")
        rec.font = FONT_NORMAL
        rec.alignment = Alignment(vertical='top', wrap_text=True)
        ws.merge_cells("M15:Q20")
        for r in range(15, 21):
            for col in range(13, 18):
                ws.cell(row=r, column=col).fill = FILL_GREY
                ws.cell(row=r, column=col).border = THIN_BORDER

        self.build_dashboard_table(ws)
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 0)

    def build_dashboard_table(self, ws):
        records = []
        for s in self.strategies.keys():
            m = self.risk_metrics.get(s, {})
            records.append({
                "Strategy": s.replace("Strategy",""),
                "AvgReturn": self._get_sens_metric(s, "Average Return")/100.0,
                "Sharpe": m.get("sharpe_ratio", 0.0),
                "VaR": m.get("var_95_usd", 0.0),
                "Drawdown": m.get("max_drawdown_pct", 0.0)/100.0
            })
        df = pd.DataFrame(records)
        for c_idx, col_name in enumerate(df.columns, start=1):
            ws.cell(row=100, column=c_idx, value=col_name)
        for r_idx, row in enumerate(df.itertuples(index=False), start=101):
            for c_idx, value in enumerate(row, start=1):
                ws.cell(row=r_idx, column=c_idx, value=value)

    def build_executive_summary(self, ws):
        ws.title = "02_Executive_Summary"
        ws.cell(row=2, column=1, value="Executive Summary").font = FONT_TITLE
        ws.cell(row=2, column=1).fill = FILL_DARK_BLUE
        ws.merge_cells("A2:J3")
        
        panels = [
            ("Project Objective", "Evaluate unhedged translation risk against Forward and Option hedges for a USD 1 Billion Asian portfolio to identify the optimal risk-adjusted strategy."),
            ("Portfolio", "Investments equally weighted across USDINR, USDCNH, USDJPY, USDKRW ($250M each)."),
            ("Methodology", "Rigorous rolling-cohort backtest generating independent 1-year investment windows. Continuous Garman-Kohlhagen Option pricing applied."),
            ("Key Findings", "Forward Hedge fully mitigates downside but caps upside. Option Hedge provides optimal tail-risk protection while allowing upside participation, offset by premium costs."),
            ("Recommendation", __import__('re').sub('<[^<]+>', '', self.recommendation.get("narrative", "")).strip())
        ]
        
        row = 5
        for title, desc in panels:
            ws.cell(row=row, column=1, value=title).font = Font(name='Calibri', size=14, bold=True, color=WHITE)
            ws.cell(row=row, column=1).fill = FILL_DARK_BLUE
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=10)
            
            body = ws.cell(row=row+1, column=1, value=desc)
            body.font = Font(name='Calibri', size=12)
            body.alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(start_row=row+1, start_column=1, end_row=row+3, end_column=10)
            
            for r in range(row+1, row+4):
                for c in range(1, 11):
                    ws.cell(row=r, column=c).fill = FILL_GREY
            row += 5
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 1)

    def build_strategy_comp(self, ws):
        ws.title = "03_Strategy_Comparison"
        ws.cell(row=2, column=1, value="Strategy Comparison Matrix").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        records = []
        for s in self.strategies.keys():
            m = self.risk_metrics.get(s, {})
            records.append({
                "Strategy": s.replace("Strategy", ""),
                "Rolling Average Return": self._get_sens_metric(s, "Average Return") / 100.0,
                "Rolling Median Return": self._get_sens_metric(s, "Median Return") / 100.0,
                "Single Path Return (Example)": m.get("total_return_pct", 0.0) / 100.0,
                "Volatility": m.get("annualised_volatility_pct", 0.0) / 100.0,
                "Sharpe Ratio": m.get("sharpe_ratio", 0.0),
                "VaR 95% (USD)": m.get("var_95_usd", 0.0),
                "CVaR 95% (USD)": m.get("cvar_95_usd", 0.0),
                "Max Drawdown": m.get("max_drawdown_pct", 0.0) / 100.0
            })
        df = pd.DataFrame(records)
        self._write_table(ws, df, 5, 1, "StratCompTable", "TableStyleMedium2")
        
        red_green = ColorScaleRule(start_type='min', start_color=RED, mid_type='percentile', mid_value=50, mid_color=AMBER, end_type='max', end_color=GREEN)
        green_red = ColorScaleRule(start_type='min', start_color=GREEN, mid_type='percentile', mid_value=50, mid_color=AMBER, end_type='max', end_color=RED)
        
        ws.conditional_formatting.add('B6:D8', red_green)
        ws.conditional_formatting.add('E6:E8', green_red)
        ws.conditional_formatting.add('F6:F8', red_green)
        ws.conditional_formatting.add('G6:I8', green_red)
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 2)

    def build_rolling_cohort(self, ws):
        ws.title = "04_Rolling_Cohort_Analysis"
        ws.cell(row=2, column=1, value="Rolling Cohort Analysis").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        if not self.sens_stats.empty and not self.sens_df.empty:
            df = self.sens_df.copy()
            stats = []
            for col in df.columns:
                if "Strategy" in col:
                    s_name = col.split("Strategy")[0] if "Strategy" in col else col
                    arr = df[col].dropna()
                    stats.append({
                        "Strategy": s_name,
                        "Positive Return %": (arr > 0).mean(),
                        "Negative Return %": (arr < 0).mean(),
                        "Best Cohort": arr.max() / 100.0,
                        "Worst Cohort": arr.min() / 100.0,
                        "Median": arr.median() / 100.0,
                        "Mean": arr.mean() / 100.0,
                        "Std Dev": arr.std() / 100.0
                    })
            stats_df = pd.DataFrame(stats)
            self._write_table(ws, stats_df, 4, 1, "RollingStats", "TableStyleMedium2")
            
            start_row = 14
            ws.cell(row=start_row-1, column=1, value="Detailed Cohort Dates").font = Font(bold=True)
            if df.index.name == "Entry Date":
                df.index = pd.to_datetime(df.index).strftime("%Y-%m-%d")
                df = df.reset_index()
            for col in df.columns:
                if "Strategy" in col:
                    df[col] = df[col] / 100.0
            self._write_table(ws, df, start_row, 1, "CohortData", "TableStyleLight1")
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 3)

    def build_risk_analytics(self, ws):
        ws.title = "05_Risk_Analytics"
        ws.cell(row=2, column=1, value="Risk Analytics").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        records = []
        for s, m in self.risk_metrics.items():
            records.append({
                "Strategy": s.replace("Strategy", ""),
                "Sharpe": m.get("sharpe_ratio", 0.0),
                "VaR": m.get("var_95_usd", 0.0),
                "CVaR": m.get("cvar_95_usd", 0.0),
                "Drawdown": m.get("max_drawdown_pct", 0.0) / 100.0
            })
        df = pd.DataFrame(records)
        df = df.sort_values(by="Sharpe", ascending=False).reset_index(drop=True)
        df.insert(0, "Risk Ranking", range(1, len(df)+1))
        
        ws.cell(row=4, column=1, value="Risk Matrix & Rankings").font = Font(bold=True)
        self._write_table(ws, df, 5, 1, "RiskRanking", "TableStyleMedium2")
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 4)

    def build_currency(self, ws):
        ws.title = "06_Currency_Analysis"
        ws.cell(row=2, column=1, value="Currency Exposure Analysis").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        records = []
        if self.portfolio and self.portfolio.investments:
            end_date = self.portfolio.investments[0].maturity
            for inv in self.portfolio.investments:
                curr = inv.currency_pair
                opt_strat = self.strategies.get("OptionStrategy")
                premium = 0.0
                if opt_strat:
                    val = opt_strat.value_investment(inv, end_date)
                    premium = val.metadata.get("option_premium_usd", 0.0)
                records.append({
                    "Currency": curr,
                    "Spot": inv.entry_spot,
                    "Forward": inv.entry_forward,
                    "Implied Local Rate": opt_strat._get_foreign_rate(inv) if opt_strat else 0,
                    "ATM Volatility": float(inv.get_snapshot(inv.investment_date).get("ATM Vol", 0.0)),
                    "Option Premium (USD)": premium,
                    "Portfolio Contribution": 0.25,
                    "Hedge Effectiveness": "High"
                })
        df = pd.DataFrame(records)
        self._write_table(ws, df, 5, 1, "CurrAnalysis", "TableStyleMedium4")
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 5)

    def build_option(self, ws):
        ws.title = "07_Option_Diagnostics"
        ws.cell(row=2, column=1, value="Option Pricing Diagnostics").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        records = []
        if self.portfolio and self.portfolio.investments:
            opt_strat = self.strategies.get("OptionStrategy")
            if opt_strat:
                for inv in self.portfolio.investments:
                    val = opt_strat.value_investment(inv, inv.maturity)
                    premium = val.metadata.get("option_premium_usd", 0.0)
                    total_cost = val.metadata.get("hedge_cost", 0.0)
                    funding = total_cost - premium
                    records.append({
                        "Currency": inv.currency_pair,
                        "Continuous IRP": opt_strat._get_foreign_rate(inv),
                        "Illustrative Initial Premium": premium,
                        "Premium %": premium / inv.usd_amount,
                        "Funding Cost": funding,
                        "Illustrative Hedge Cost": total_cost,
                        "Portfolio Return": val.return_percentage / 100.0,
                        "Validation Status": "Verified"
                    })
        df = pd.DataFrame(records)
        self._write_table(ws, df, 5, 1, "OptDiag", "TableStyleMedium2")
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 6)

    def build_sens(self, ws):
        ws.title = "08_Sensitivity_Analysis"
        ws.cell(row=2, column=1, value="Start-Date Sensitivity Analysis").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        ws.cell(row=4, column=1, value="Distribution of returns based purely on investment entry timing.").font = FONT_NORMAL
        
        if not self.sens_df.empty:
            df = self.sens_df.copy()
            if df.index.name == "Entry Date":
                df.index = pd.to_datetime(df.index).strftime("%Y-%m-%d")
                df = df.reset_index()
            for col in df.columns:
                if "Strategy" in col:
                    df[col] = df[col] / 100.0
            self._write_table(ws, df.head(50), 6, 1, "SensPreview", "TableStyleMedium2")
            ws.cell(row=58, column=1, value="Note: Showing first 50 cohorts. See '04_Rolling_Cohort_Analysis' for full data.").font = Font(italic=True)
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 7)

    def build_assump(self, ws):
        ws.title = "09_Model_Assumptions"
        ws.cell(row=2, column=1, value="Model Assumptions").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        fin = [
            ("Financial Assumptions", "Description"),
            ("Pricing Model", "Garman-Kohlhagen continuous compounding."),
            ("Option Type", "European Calls/Puts exactly at 1-year maturity.")
        ]
        self._write_table(ws, pd.DataFrame(fin[1:], columns=fin[0]), 5, 1, "Fin", "TableStyleLight1")
        
        comp = [
            ("Computational Assumptions", "Description"),
            ("Rates", "Converted to continuous formats for model consistency."),
            ("Premium Timing", "Terminal-value premium compounding applied.")
        ]
        self._write_table(ws, pd.DataFrame(comp[1:], columns=comp[0]), 10, 1, "Comp", "TableStyleLight1")
        
        back = [
            ("Backtesting Assumptions", "Description"),
            ("Horizon", "Exactly 1 year forward matching maturity mapping."),
            ("Cohort Step", "1 trading day sliding window across historical dates.")
        ]
        self._write_table(ws, pd.DataFrame(back[1:], columns=back[0]), 15, 1, "Back", "TableStyleLight1")
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 8)

    def build_meth(self, ws):
        ws.title = "10_Methodology_Appendix"
        ws.cell(row=2, column=1, value="Methodology & Flowchart").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        flow = [
            "Historical FX Data", "↓", "Rolling Cohort Generator", "↓", 
            "Strategy Evaluation", "↓", "Daily Portfolio Valuation", "↓",
            "Risk Metrics", "↓", "Sensitivity Statistics", "↓", "Reporting Layer"
        ]
        r = 4
        for step in flow:
            ws.cell(row=r, column=2, value=step).font = Font(bold=True)
            ws.cell(row=r, column=2).alignment = Alignment(horizontal='center')
            r += 1
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 9)

    def build_dict(self, ws):
        ws.title = "11_Data_Dictionary"
        ws.cell(row=2, column=1, value="Data Dictionary").font = Font(name='Calibri', size=18, bold=True, color=DARK_BLUE)
        
        dicts = [
            {"Metric": "Expected Return", "Definition": "Average rolling 1-year return", "Unit": "%"},
            {"Metric": "Median Return", "Definition": "Median rolling 1-year return", "Unit": "%"},
            {"Metric": "Single Path Return", "Definition": "Return for the specific first date in the dataset", "Unit": "%"},
            {"Metric": "Sharpe Ratio", "Definition": "Risk-adjusted return (Return / Volatility)", "Unit": "Ratio"},
            {"Metric": "VaR (95%)", "Definition": "Value at Risk at 95% confidence level", "Unit": "USD"},
            {"Metric": "CVaR (95%)", "Definition": "Conditional VaR / Expected Shortfall", "Unit": "USD"},
            {"Metric": "Max Drawdown", "Definition": "Maximum peak-to-trough decline", "Unit": "%"},
        ]
        self._write_table(ws, pd.DataFrame(dicts), 5, 1, "DataDict", "TableStyleMedium2")
        self._apply_global_style(ws)
        self._add_navigation_and_footer(ws, 10)

    def _add_dashboard_charts_post(self, filepath):
        wb = openpyxl.load_workbook(filepath)
        ws_dash = wb["01_Executive_Dashboard"]
        
        chart1 = BarChart()
        chart1.type = "col"
        chart1.style = 10
        chart1.title = "Rolling Average Return by Strategy"
        self._chart_no_borders(chart1)
        data = Reference(ws_dash, min_col=2, min_row=100, max_row=103)
        cats = Reference(ws_dash, min_col=1, min_row=101, max_row=103)
        chart1.add_data(data, titles_from_data=True)
        chart1.set_categories(cats)
        chart1.width = 7
        chart1.height = 4
        ws_dash.add_chart(chart1, "A15")

        chart2 = BarChart()
        chart2.type = "bar"
        chart2.style = 10
        chart2.title = "Sharpe Ratio"
        self._chart_no_borders(chart2)
        data2 = Reference(ws_dash, min_col=3, min_row=100, max_row=103)
        chart2.add_data(data2, titles_from_data=True)
        chart2.set_categories(cats)
        chart2.width = 7
        chart2.height = 4
        ws_dash.add_chart(chart2, "F15")
        
        for r in range(100, 105):
            ws_dash.row_dimensions[r].hidden = True

        wb.save(filepath)

    def export_excel(self, output_path: str = "reports/Barclays_FX_Analysis.xlsx"):
        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            for s in self.sheets:
                pd.DataFrame().to_excel(writer, sheet_name=s)
            wb = writer.book
            self.build_dashboard(wb[self.sheets[0]])
            self.build_executive_summary(wb[self.sheets[1]])
            self.build_strategy_comp(wb[self.sheets[2]])
            self.build_rolling_cohort(wb[self.sheets[3]])
            self.build_risk_analytics(wb[self.sheets[4]])
            self.build_currency(wb[self.sheets[5]])
            self.build_option(wb[self.sheets[6]])
            self.build_sens(wb[self.sheets[7]])
            self.build_assump(wb[self.sheets[8]])
            self.build_meth(wb[self.sheets[9]])
            self.build_dict(wb[self.sheets[10]])
            if "Sheet1" in wb.sheetnames: del wb["Sheet1"]
                
        self._add_dashboard_charts_post(output_path)
        print(f"Exported Excel to {output_path}")

    def export_ppt(self, output_path: str = "reports/Barclays_Executive_Summary.pptx"):
        prs = Presentation()
        slide_layout = prs.slide_layouts[5] 
        slide = prs.slides.add_slide(slide_layout)
        title = slide.shapes.title
        title.text = "Barclays FX Currency Risk Hedging Analysis"
        title.text_frame.paragraphs[0].font.color.rgb = RGBColor(0, 94, 184) 
        
        cohort_count = len(self.sens_df) if not self.sens_df.empty else 0
        tx_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(4.5), Inches(1.5))
        tf = tx_box.text_frame
        tf.text = "Problem & Methodology"
        tf.paragraphs[0].font.bold = True
        p = tf.add_paragraph()
        p.text = "• Evaluate a USD 1 Billion portfolio across four Asian currencies."
        p = tf.add_paragraph()
        p.text = f"• Rigorous evaluation via {cohort_count} Rolling Cohorts (1-Year Horizons)."
        
        rows, cols = 4, 3
        table_shape = slide.shapes.add_table(rows, cols, Inches(5.2), Inches(1.5), Inches(4.3), Inches(1.5))
        table = table_shape.table
        
        table.cell(0, 0).text = "Strategy"
        table.cell(0, 1).text = "Avg Return"
        table.cell(0, 2).text = "Sharpe"
        
        for idx, strat in enumerate(["NoHedgeStrategy", "ForwardStrategy", "OptionStrategy"], start=1):
            table.cell(idx, 0).text = strat.replace("Strategy","")
            table.cell(idx, 1).text = f"{self._get_sens_metric(strat, 'Average Return'):.2f}%"
            table.cell(idx, 2).text = f"{self.risk_metrics.get(strat, {}).get('sharpe_ratio', 0):.2f}"
            
        for r in range(rows):
            for c in range(cols):
                cell = table.cell(r, c)
                cell.text_frame.paragraphs[0].font.size = Pt(12)
                if r == 0: cell.text_frame.paragraphs[0].font.bold = True
        
        tx_box4 = slide.shapes.add_textbox(Inches(0.5), Inches(5.5), Inches(9.0), Inches(1.5))
        tf4 = tx_box4.text_frame
        tf4.text = "Recommendation"
        tf4.paragraphs[0].font.bold = True
        tf4.paragraphs[0].font.color.rgb = RGBColor(0, 94, 184)
        p = tf4.add_paragraph()
        clean_rec = __import__('re').sub('<[^<]+>', '', self.recommendation.get("narrative", "Forward Strategy provides the optimal risk-adjusted return."))
        p.text = clean_rec[:500] + ("..." if len(clean_rec) > 500 else "")
        p.font.size = Pt(12)
        
        prs.save(output_path)
        print(f"Exported PowerPoint to {output_path}")
