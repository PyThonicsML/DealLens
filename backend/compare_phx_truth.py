import json
import os
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow

def main():
    p_data = {
        "dashboard": {
            "project_title": "Riverside Crossing Validation",
            "address": "123 Main St",
            "city_state_zip": "Riverside Crossing, PA 19460",
            "site_area_sf": 100000,
            "gross_building_area_sf": 200000,
            "acquisition_date": "2026-01-01T00:00:00",
            "hold_period_years": 10,
            "sale_month": 120,
            "exit_cap_rate": 0.055, 
            "vacancy_rate": 0.05,
            "closing_costs": 0.025,
            "am_fee": 0.01,
            "opex_growth_rate": 0.03,
            "rent_growth_rate": 0.03,
            "sales_commission_base": 0.01,
            "management_fee_percent": 0.0,
            "capex_reserve_per_unit_per_month": 20.83,
            "other_income_annual": 374400,
            "residential_opex_annual": 1285644.77,
            "commercial_opex_annual": 269350.0,
            "mezz_toggle": True,
            "construction_debt": {
                "max_ltv": 0.65, "max_ltc": 0.80, "min_dscr": 1.25, "min_debt_yield": 0.085,
                "interest_rate": 0.08, "amortization_years": 0, "io_period_months": 24, "loan_fees": 0.01
            },
            "permanent_debt": {
                "max_ltv": 0.75, "max_ltc": 0.0, "min_dscr": 1.25, "min_debt_yield": 0.085,
                "interest_rate": 0.05501, "amortization_years": 30.0, "io_period_months": 12, "loan_fees": 0.01
            },
            "mezzanine_debt": {
                "max_ltv": 0.80, "max_ltc": 0.90, "min_dscr": 1.0, "min_debt_yield": 0.07, "interest_rate": 0.14
            },
            "budget": {
                "land_purchase": 5275000.0,
                "carry_costs": 0.0, "broker_commission": 0.0, "acquisition_fee": 0.0, "land_closing_costs": 0.0, "loan_broker_fee": 0.0,
                "architecture": 3106138.3659,
                "engineering": 0.0, "permits": 0.0, "dd_fees": 0.0, "impact_fees": 0.0, "legal": 0.0, "accounting": 0.0,
                "construction_insurance": 0.0, "re_taxes_during_construction": 0.0,
                "developer_fee_percent": 0.05,
                "developer_overhead": 0.0, "utilities": 0.0, "marketing": 0.0, "lease_up_costs": 0.0,
                "soft_cost_contingency_percent": 0.10,
                "demolition": 0.0, "environmental": 0.0, "site_clearing": 0.0, "off_site_improvements": 0.0,
                "construction_base": 40153090.0,
                "tenant_improvements": 0.0,
                "hard_cost_contingency_percent": 0.05,
                "loan_origination_fees": 0.0,
                "lender_legal": 0.0,
                "interest_reserve": 9415833.333333334,
                "guarantor_fee": 0.0,
                "mezz_interest_reserve": 0.0,
                "financing_cost_upfront_ratio": 0.5,
                "hard_cost_draws": [860423.36, 1290635.04, 1720846.71, 2151058.39, 2581270.07, 3011481.75, 3441693.43, 3441693.43, 3441693.43, 3441693.43, 3441693.43, 3011481.75, 2581270.07, 2151058.39, 1720846.71, 1720846.71, 1290635.04, 860423.36]
            },
            "phases": [
                {"phase_name": "Acquisition", "start_month": 1, "end_month": 1, "duration_months": 1},
                {"phase_name": "Design", "start_month": 2, "end_month": 2, "duration_months": 1},
                {"phase_name": "Construction", "start_month": 3, "end_month": 26, "duration_months": 24},
                {"phase_name": "Lease-Up", "start_month": 27, "end_month": 32, "duration_months": 6},
                {"phase_name": "Stabilization", "start_month": 33, "end_month": 120, "duration_months": 88}
            ],
            "sponsor_name": "MK",
            "sponsor_initials": "MK",
            "gp_refi_percent": 0.20, "lp_refi_percent": 0.80, "gp_equity_percent": 0.10, "lp_equity_percent": 0.90,
            "promote_structure": {
                "hurdles": [
                    {"name": "Pref", "is_active": True, "irr_threshold": 0.08, "promote_percent": 0.0, "gp_percent": 0.10, "lp_percent": 0.90},
                    {"name": "Tier 2", "is_active": True, "irr_threshold": 0.15, "promote_percent": 0.15, "gp_percent": 0.235, "lp_percent": 0.765},
                    {"name": "Tier 3", "is_active": True, "irr_threshold": 0.20, "promote_percent": 0.25, "gp_percent": 0.325, "lp_percent": 0.675},
                    {"name": "Residual", "is_active": True, "irr_threshold": 999.0, "promote_percent": 0.40, "gp_percent": 0.46, "lp_percent": 0.54}
                ],
                "catch_up_active": False
            }
        },
        "rent_roll": {
            "units": [
                {"type_name": "1 Bedroom", "units": 116, "sf_per_unit": 800, "rent_growth_rate": 0.03, "rent_per_month": 1882},
                {"type_name": "Studio", "units": 20, "sf_per_unit": 600, "rent_growth_rate": 0.03, "rent_per_month": 1650},
                {"type_name": "2 Bedroom", "units": 64, "sf_per_unit": 1000, "rent_growth_rate": 0.03, "rent_per_month": 2500},
                {"type_name": "Commercial", "units": 4, "sf_per_unit": 3167.5, "rent_growth_rate": 0.03, "rent_per_sf_per_year": 25}
            ]
        }
    }
    
    p_model = ProformaModel(**p_data)
    engine_res = build_120_month_cash_flow(p_model)
    
    with open("riverside_120_truth.json", "r") as f:
        truth = json.load(f)
        
    engine = {
        "Effective Gross Income": engine_res["m_egi"],
        "Total Operating Expenses": engine_res["m_opex"],
        "Net Operating Income": engine_res["m_noi"],
        "Total Disbursement": engine_res["m_dev_costs"],
        "Net Unlevered Cash Flow": engine_res["m_unlevered_cf"],
        "Construction Draw": engine_res["m_const_draws"],
        "Const Loan Balance": engine_res["m_const_balance"],
        "Const Interest Payment": engine_res["m_const_interest"],
        "Perm Loan Funding": engine_res["m_perm_fund"],
        "Perm Monthly Payment": engine_res["m_perm_service"],
        "Mezz Draw": engine_res["m_mezz_fund"],
        "Net Levered Cash Flow": engine_res["m_levered_cf"],
        "GP Net Cash Flow": engine_res["m_gp_dist"],
        "LP Net Cash Flow": engine_res["m_lp_dist"]
    }
    
    report_lines = ["# Riverside Crossing 120-Month Delta Matrix Calibration\n"]
    report_lines.append("## Project Returns Summary")
    report_lines.append(f"**Engine Project IRR:** {engine_res['project_irr']*100:.2f}% | **Target Project IRR:** 12.00%\n")
    report_lines.append("## Row Comparison (Months 1-36 + Total)\n")
    
    rows_to_check = [
        "Effective Gross Income", "Total Operating Expenses", "Net Operating Income",
        "Total Disbursement", "Net Unlevered Cash Flow", "Construction Draw",
        "Const Loan Balance", "Const Interest Payment", "Perm Loan Funding",
        "Perm Monthly Payment", "Mezz Draw", "Net Levered Cash Flow",
        "GP Net Cash Flow", "LP Net Cash Flow"
    ]
    
    for row in rows_to_check:
        t_arr = truth.get(row, [0]*120)
        e_arr = engine.get(row, [0]*120)
        
        report_lines.append(f"### {row}")
        
        # Calculate sum
        t_sum = sum(t_arr)
        e_sum = sum(e_arr)
        
        # Format strings for first 36 months to see visual drift
        report_lines.append("| Source | M1 | M2 | M3 ... M36 | Total 120M |")
        report_lines.append("|---|---|---|---|---|")
        
        t_str = " | ".join([f"{int(t_arr[i])}" for i in range(2)]) + " ... " + f"{int(t_arr[35])}"
        e_str = " | ".join([f"{int(e_arr[i])}" for i in range(2)]) + " ... " + f"{int(e_arr[35])}"
        
        report_lines.append(f"| Excel | {t_str} | {int(t_sum)} |")
        report_lines.append(f"| Engine | {e_str} | {int(e_sum)} |")
        
        # Find first month difference > $10
        divergence_month = -1
        diff = 0
        for i in range(120):
            if abs(t_arr[i] - e_arr[i]) > 10.0:
                divergence_month = i + 1
                diff = t_arr[i] - e_arr[i]
                break
                
        if divergence_month > 0:
            report_lines.append(f"**🔴 DIVERGENCE:** Month {divergence_month} diff by {diff:,.2f} (Excel: {t_arr[divergence_month-1]:,.2f}, Engine: {e_arr[divergence_month-1]:,.2f})\n")
        else:
            report_lines.append("**🟢 MATCH:** Row tracks identically across 120 months.\n")
            
    out_path = "/Users/jasondavitt/.gemini/antigravity/brain/7dfa96a2-a684-43a9-bda3-25a144abab44/riverside_audit.md"
    with open(out_path, "w") as f:
        f.write("\n".join(report_lines))
        
    print(f"Audit written to {out_path}")

if __name__ == "__main__":
    main()
