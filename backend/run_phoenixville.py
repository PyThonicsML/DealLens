from app.services.cash_flow import calculate_cash_flow_statement
import ast

def run():
    annual_egi = [0, 1192859.59, 5671093.25, 5841226.05, 6016462.83, 6196956.72, 6382865.42, 6574351.38, 6771581.92, 6974729.38]
    annual_opex = [0, -531289.88, -1633716.38, -1674559.29, -1716423.27, -1759333.86, -1803317.2, -1848400.13, -1894610.14, -1941975.39]
    dev_costs_schedule = [41881078.68, 20706093.31, 91373.77, 92666.67, 94000.4, 95376.23, 96795.49, 98259.51, 99770.81, 101327.54]
    annual_const_debt_draws = [21869059.3, 12604901.33, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_const_debt_interest = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_const_debt_payoff = [0, 0, -40174000.0, 0, 0, 0, 0, 0, 0, 0]
    annual_perm_debt_fund = [0, 0, 43443125.0, 0, 0, 0, 0, 0, 0, 0]
    annual_perm_debt_service = [0, 0, 0, -2593623.32, -3031993.27, -3031993.27, -3031993.27, -3031993.27, -3031993.27, -43184224.88]
    annual_perm_debt_payoff = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_mezz_debt_fund = [3466518.43, 1710585.83, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_mezz_debt_interest = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_mezz_debt_payoff = [0, 0, -6795750.0, 0, 0, 0, 0, 0, 0, 0]
    gp_distributions = [-1884167.11, 3103.32, 41437.81, 148037.68, 117404.59, 131025.34, 145075.95, 159569.85, 174520.88, 10417460.44]
    lp_distributions = [-14661333.84, 27929.92, 372940.29, 1332339.1, 1056641.31, 1179228.03, 1305683.52, 1436128.62, 1570687.92, 39632197.51]

    res = calculate_cash_flow_statement(
        total_months=120, build_months=24, annual_egi=annual_egi, annual_opex=annual_opex,
        total_dev_costs=62587170.98, dev_costs_schedule=dev_costs_schedule,
        annual_const_debt_draws=annual_const_debt_draws, annual_const_debt_interest=annual_const_debt_interest, annual_const_debt_payoff=annual_const_debt_payoff,
        annual_perm_debt_fund=annual_perm_debt_fund, annual_perm_debt_service=annual_perm_debt_service, annual_perm_debt_payoff=annual_perm_debt_payoff,
        annual_mezz_debt_fund=annual_mezz_debt_fund, annual_mezz_debt_interest=annual_mezz_debt_interest, annual_mezz_debt_payoff=annual_mezz_debt_payoff,
        sale_proceeds_net=88301956.37, sale_year=9, gp_distributions=gp_distributions, lp_distributions=lp_distributions
    )
    
    print(f"Riverside Crossing Model Orchestrator Verification")
    print("-" * 45)
    print(f"Project IRR: {res['project_irr'] * 100:.2f}%")
    print(f"GP IRR:      {res['gp_irr'] * 100:.2f}%")
    print(f"GP EM:       {res['gp_em']:.2f}x")
    print(f"Total Budget:${62587170.98:,.0f}")
    print("-" * 45)

if __name__ == "__main__":
    run()
