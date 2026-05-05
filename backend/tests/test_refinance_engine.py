"""
Refinance Engine Tests — Broad & Ridge exact Excel validation.

Source: 2026.03.05 Master Refinance Proforma.xlsx
  - 20 residential units (varying rents, SFs)
  - 1 commercial tenant (Deli, 1200 SF)
  - Excel targets: NOI=$398,975.40, Value=$7,254,098.18, Final Loan=$4,680,000
"""

import pytest
from app.models.proforma import ProformaModel, RefinanceInputs
from app.services.refinance_engine import build_refinance_proforma


def get_broad_ridge_inputs() -> dict:
    """Exact Broad & Ridge refinance data from the reference Excel model."""
    return {
        "deal_type": "refinance",
        "refinance": {
            "property_info": {
                "property_name": "Broad & Ridge",
                "address": "1234 N Broad St",
                "city": "Philadelphia",
                "state": "PA",
                "zip_code": "19121",
            },
            "residential_units": [
                {"unit_id": "201", "beds": 1, "baths": 1, "sf": 590, "monthly_rent": 1675.00, "monthly_utility_fee": 50.00, "monthly_parking": 0.00, "monthly_bike_parking": 8.00},
                {"unit_id": "202", "beds": 1, "baths": 1, "sf": 585, "monthly_rent": 1550.00, "monthly_utility_fee": 60.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "203", "beds": 1, "baths": 1, "sf": 610, "monthly_rent": 1650.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "204", "beds": 1, "baths": 1, "sf": 630, "monthly_rent": 1750.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "205", "beds": 1, "baths": 1, "sf": 595, "monthly_rent": 1675.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "301", "beds": 1, "baths": 1, "sf": 590, "monthly_rent": 1700.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "302", "beds": 1, "baths": 1, "sf": 585, "monthly_rent": 1600.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "303", "beds": 1, "baths": 1, "sf": 610, "monthly_rent": 1650.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "304", "beds": 1, "baths": 1, "sf": 630, "monthly_rent": 1775.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "305", "beds": 1, "baths": 1, "sf": 595, "monthly_rent": 1775.00, "monthly_utility_fee": 40.00, "monthly_parking": 300.00, "monthly_bike_parking": 0.00},
                {"unit_id": "401", "beds": 1, "baths": 1, "sf": 590, "monthly_rent": 1700.00, "monthly_utility_fee": 40.00, "monthly_parking": 300.00, "monthly_bike_parking": 0.00},
                {"unit_id": "402", "beds": 1, "baths": 1, "sf": 585, "monthly_rent": 1512.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "403", "beds": 1, "baths": 1, "sf": 610, "monthly_rent": 1675.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "404", "beds": 1, "baths": 1, "sf": 630, "monthly_rent": 1775.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "405", "beds": 1, "baths": 1, "sf": 595, "monthly_rent": 1775.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "501", "beds": 1, "baths": 1, "sf": 590, "monthly_rent": 1700.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "502", "beds": 1, "baths": 1, "sf": 585, "monthly_rent": 1650.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "503", "beds": 1, "baths": 1, "sf": 610, "monthly_rent": 1725.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "504", "beds": 1, "baths": 1, "sf": 630, "monthly_rent": 1900.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "505", "beds": 1, "baths": 1, "sf": 595, "monthly_rent": 1800.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
            ],
            "commercial_tenants": [
                {"unit_id": "C1", "tenant_name": "Deli", "sf": 1200, "monthly_rent": 3383.00, "monthly_cam": 200.00, "monthly_nnn": 225.00},
            ],
            "residential_vacancy_rate": 0.05,
            "commercial_vacancy_rate": 0.05,
            "other_income_vacancy_rate": 0.05,
            "other_income": {
                "internet": 0.0,
                "late_fees": 1200.0,
                "pet_fees": 1800.0,
                "rubs": 0.0,
                "cleaning_deposits": 0.0,
                "storage": 0.0,
                "other": 1450.0,
            },
            "expenses": {
                "real_estate_taxes": 8850.00,
                "insurance": 8750.00,
                "utilities": 3500.00,
                "repairs_maintenance": 8500.00,
                "management_fee_percent": 0.045,
                "reserves": 3000.00,
            },
            "loan_assumptions": {
                "interest_rate": 0.055,
                "amortization_years": 30,
                "term_years": 5,
                "cap_rate": 0.055,
                "ltv": 0.75,
                "dscr": 1.25,
                "debt_yield": 0.08,
                "current_loan_balance": 0.0,
            },
            "growth_rates": {
                "residential_rent_growth": [0.03, 0.03, 0.03, 0.03, 0.03],
                "commercial_rent_growth": [0.03, 0.03, 0.03, 0.03, 0.03],
                "expense_inflation": [0.03, 0.03, 0.03, 0.03, 0.03],
                "other_income_growth": [0.03, 0.03, 0.03, 0.03, 0.03],
            },
        },
    }


class TestRefinancePnL:
    """Test P&L calculations against exact Excel values."""

    def setup_method(self):
        data = get_broad_ridge_inputs()
        model = ProformaModel(**data)
        self.result = build_refinance_proforma(model.refinance)
        self.pnl = self.result["pnl"]

    def test_residential_gpr(self):
        # Excel: $408,144 (rent only, 20 units with varying rents)
        assert abs(self.pnl["residential_gpr"] - 408144) < 0.01

    def test_commercial_gpr(self):
        # Excel: $40,596 (rent only)
        assert abs(self.pnl["commercial_gpr"] - 40596) < 0.01

    def test_residential_egi(self):
        # $408,144 - 5% vacancy = $387,736.80
        assert abs(self.pnl["residential_egi"] - 387736.80) < 0.01

    def test_commercial_egi(self):
        # $40,596 - 5% vacancy = $38,566.20
        assert abs(self.pnl["commercial_egi"] - 38566.20) < 0.01

    def test_other_income_gross(self):
        # Utilities: $9,960 + Parking: $7,200 + Bike: $96
        # + CAM: $2,400 + NNN: $2,700
        # + Late Fees: $1,200 + Pet Fees: $1,800 + Other: $1,450
        # = $26,806
        assert abs(self.pnl["other_income_gross"] - 26806) < 0.01

    def test_other_income_net(self):
        # $26,806 - 5% = $25,465.70
        assert abs(self.pnl["other_income_net"] - 25465.70) < 0.01

    def test_management_fee(self):
        # 4.5% of (408,144 + 40,596) = 4.5% of 448,740 = $20,193.30
        assert abs(self.pnl["management_fee"] - 20193.30) < 0.01

    def test_total_opex(self):
        # $8,850 + $8,750 + $3,500 + $8,500 + $20,193.30 + $3,000 = $52,793.30
        assert abs(self.pnl["total_opex"] - 52793.30) < 0.01

    def test_noi(self):
        # Excel: $398,975.40
        assert abs(self.pnl["noi"] - 398975.40) < 0.01, f"NOI: {self.pnl['noi']}"


class TestRefinanceLoanSizing:
    """Test loan sizing against exact Excel values."""

    def setup_method(self):
        data = get_broad_ridge_inputs()
        model = ProformaModel(**data)
        self.result = build_refinance_proforma(model.refinance)
        self.loan = self.result["loan_sizing"]

    def test_property_value(self):
        # NOI / 0.055 = $7,254,098.18
        assert abs(self.loan["property_value"] - 7254098.18) < 0.01, f"Value: {self.loan['property_value']}"

    def test_ltv_loan(self):
        # $7,254,098.18 * 0.75 = $5,440,573.64
        assert abs(self.loan["ltv_loan"] - 5440573.64) < 0.01

    def test_final_loan(self):
        # Excel: $4,680,000 (DSCR constrained, floor to $10k)
        assert self.loan["final_loan"] == 4680000, f"Final loan: {self.loan['final_loan']}"

    def test_constraining_factor(self):
        assert self.loan["constraining_factor"] == "DSCR"

    def test_annual_debt_service(self):
        # Excel: $318,870.30
        assert abs(self.loan["annual_debt_service"] - 318870.30) < 0.10, \
            f"ADS: {self.loan['annual_debt_service']}"


class TestRefinanceProjection:
    """Test 5-year projection against Excel values."""

    def setup_method(self):
        data = get_broad_ridge_inputs()
        model = ProformaModel(**data)
        self.result = build_refinance_proforma(model.refinance)
        self.projection = self.result["projection"]
        self.years = self.projection["years"]

    def test_5_years(self):
        assert len(self.years) == 5

    def test_year1_noi_matches_pnl(self):
        assert abs(self.years[0]["noi"] - self.result["pnl"]["noi"]) < 0.01

    def test_year1_dscr(self):
        # Excel: 1.2512
        assert abs(self.years[0]["dscr"] - 1.2512) < 0.01, f"DSCR Y1: {self.years[0]['dscr']}"

    def test_year1_cfads(self):
        # Excel: $80,105.10
        assert abs(self.years[0]["cfads"] - 80105.10) < 1.0, f"CFADS Y1: {self.years[0]['cfads']}"

    def test_year5_noi(self):
        # Excel: $449,050.33
        assert abs(self.years[4]["noi"] - 449050.33) < 0.10, f"NOI Y5: {self.years[4]['noi']}"

    def test_year5_ending_balance(self):
        # Excel: $4,327,156.24
        assert abs(self.years[4]["ending_balance"] - 4327156.24) < 1.0, \
            f"Balance Y5: {self.years[4]['ending_balance']}"

    def test_noi_grows_each_year(self):
        for i in range(1, 5):
            assert self.years[i]["noi"] > self.years[i - 1]["noi"]

    def test_balance_decreases(self):
        for i in range(1, 5):
            assert self.years[i]["ending_balance"] < self.years[i - 1]["ending_balance"]

    def test_balloon_payment(self):
        # Balloon = Y5 ending balance = $4,327,156.24
        balloon = self.projection["balloon_payment"]
        assert abs(balloon - 4327156.24) < 1.0, f"Balloon: {balloon}"

    def test_mode_is_acquisition(self):
        # Default mode is acquisition
        assert self.result["mode"] == "acquisition"


def get_university_city_inputs() -> dict:
    """University City refinance data from the reference Excel model — I/O enabled."""
    return {
        "deal_type": "refinance",
        "refinance": {
            "property_info": {
                "property_name": "University City",
                "address": "19 S. 44th St",
                "city": "Philadelphia",
                "state": "PA",
                "zip_code": "19104",
            },
            "residential_units": [
                {"unit_id": "1", "beds": 1, "baths": 1, "sf": 752, "monthly_rent": 1495.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "2", "beds": 1, "baths": 1, "sf": 752, "monthly_rent": 1495.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "3", "beds": 1, "baths": 1, "sf": 752, "monthly_rent": 1495.00, "monthly_utility_fee": 40.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "4", "beds": 1, "baths": 1, "sf": 752, "monthly_rent": 1453.00, "monthly_utility_fee": 50.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "5", "beds": 1, "baths": 1, "sf": 752, "monthly_rent": 1453.00, "monthly_utility_fee": 50.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
                {"unit_id": "6", "beds": 1, "baths": 1, "sf": 752, "monthly_rent": 1452.00, "monthly_utility_fee": 10.00, "monthly_parking": 0.00, "monthly_bike_parking": 0.00},
            ],
            "commercial_tenants": [],
            "residential_vacancy_rate": 0.05,
            "commercial_vacancy_rate": 0.05,
            "other_income_vacancy_rate": 0.05,
            "other_income": {
                "internet": 0.0,
                "late_fees": 200.0,
                "pet_fees": 1000.0,
                "rubs": 0.0,
                "cleaning_deposits": 0.0,
                "storage": 0.0,
                "other": 0.0,
            },
            "expenses": {
                "real_estate_taxes": 2064.56,
                "insurance": 3815.94,
                "utilities": 3360.00,
                "repairs_maintenance": 7500.00,
                "management_fee_percent": 0.045,
                "reserves": 2250.00,
            },
            "loan_assumptions": {
                "interest_rate": 0.0575,
                "amortization_years": 30,
                "term_years": 5,
                "cap_rate": 0.061,
                "ltv": 0.80,
                "dscr": 1.25,
                "debt_yield": 0.075,
                "current_loan_balance": 0.0,
                "interest_only": True,
                "io_period_months": 12,
            },
            "growth_rates": {
                "residential_rent_growth": [0.03, 0.03, 0.03, 0.03, 0.03],
                "commercial_rent_growth": [0.03, 0.03, 0.03, 0.03, 0.03],
                "expense_inflation": [0.03, 0.03, 0.03, 0.03, 0.03],
                "other_income_growth": [0.03, 0.03, 0.03, 0.03, 0.03],
            },
        },
    }


class TestRefinanceIO:
    """Test I/O-aware 5-year projection against March 9 Excel values."""

    def setup_method(self):
        data = get_university_city_inputs()
        model = ProformaModel(**data)
        self.result = build_refinance_proforma(model.refinance)
        self.pnl = self.result["pnl"]
        self.loan = self.result["loan_sizing"]
        self.years = self.result["projection"]["years"]

    def test_noi(self):
        # Excel: $80,806
        assert abs(self.pnl["noi"] - 80806) < 1.0, f"NOI: {self.pnl['noi']}"

    def test_final_loan(self):
        # Excel: $920,000 (DSCR constrained, floor to $10k)
        assert self.loan["final_loan"] == 920000, f"Final loan: {self.loan['final_loan']}"

    def test_year1_ds_io(self):
        # Excel: 12 months I/O at $920K * 5.75%/12 = $52,900
        assert abs(self.years[0]["debt_service"] - 52900) < 1.0, \
            f"Y1 DS: {self.years[0]['debt_service']}"

    def test_year1_cfads_io(self):
        # Excel: $80,806 - $52,900 = $27,906
        assert abs(self.years[0]["cfads"] - 27906) < 2.0, \
            f"Y1 CFADS: {self.years[0]['cfads']}"

    def test_year1_dscr_io(self):
        # Excel: $80,806 / $52,900 = 1.527
        assert abs(self.years[0]["dscr"] - 1.527) < 0.02, \
            f"Y1 DSCR: {self.years[0]['dscr']}"

    def test_year1_ending_balance_io(self):
        # No principal paydown during I/O — balance stays at $920,000
        assert abs(self.years[0]["ending_balance"] - 920000) < 0.01, \
            f"Y1 Balance: {self.years[0]['ending_balance']}"

    def test_year1_principal_zero(self):
        # No principal paid during 12-month I/O
        assert abs(self.years[0]["principal"]) < 0.01, \
            f"Y1 Principal: {self.years[0]['principal']}"

    def test_year2_ds_amortizing(self):
        # Excel: Full amortization year = $64,426
        assert abs(self.years[1]["debt_service"] - 64426) < 2.0, \
            f"Y2 DS: {self.years[1]['debt_service']}"

    def test_year5_ending_balance_io(self):
        # Excel: $868,300
        assert abs(self.years[4]["ending_balance"] - 868300) < 100, \
            f"Y5 Balance: {self.years[4]['ending_balance']}"

    def test_balloon_payment_io(self):
        # Balloon = Y5 ending balance ≈ $868,300
        balloon = self.result["projection"]["balloon_payment"]
        assert abs(balloon - 868300) < 100, f"Balloon: {balloon}"

    def test_gap5_ds_uses_io_aware_payments(self):
        # Gap #5: projection DS must use I/O-aware math, not fully amortizing ADS
        # Y1 DS ($52,900) should differ from loan sizing ADS ($64,426)
        y1_ds = self.years[0]["debt_service"]
        fully_amortizing_ads = self.loan["annual_debt_service"]
        assert y1_ds < fully_amortizing_ads, \
            f"Y1 DS {y1_ds} should be less than amortizing ADS {fully_amortizing_ads}"


def get_university_city_disposition_inputs() -> dict:
    """University City with disposition mode — from March 9 Excel rows 66-75."""
    data = get_university_city_inputs()
    data["refinance"]["mode"] = "disposition"
    data["refinance"]["disposition"] = {
        "unreturned_capital": 360000.00,
        "current_loan_balance": 949546.16,
        "broker_fee_percent": 0.0,
        "lender_fee_percent": 0.0,
        "loan_closing_fees": 0.0,
        "title_fees": 10000.00,
    }
    return data


class TestRefinanceDisposition:
    """Test disposition/sale proceeds against March 9 Excel values."""

    def setup_method(self):
        data = get_university_city_disposition_inputs()
        model = ProformaModel(**data)
        self.result = build_refinance_proforma(model.refinance)
        self.disp = self.result["disposition"]
        self.loan = self.result["loan_sizing"]

    def test_gross_sale_price(self):
        # Underwritten value = NOI / cap_rate = $80,806 / 0.061
        assert abs(self.disp["gross_sale_price"] - self.loan["property_value"]) < 0.01

    def test_net_sale_price(self):
        # Value * 0.93 (7% selling costs)
        expected = self.loan["property_value"] * 0.93
        assert abs(self.disp["net_sale_price"] - expected) < 1.0, \
            f"Net sale: {self.disp['net_sale_price']}"

    def test_prepay_penalty(self):
        # 1% of current loan balance = $949,546.16 * 0.01 = $9,495.46
        assert abs(self.disp["prepay_penalty"] - 9495.46) < 0.01, \
            f"Prepay: {self.disp['prepay_penalty']}"

    def test_net_proceeds(self):
        # Excel: -$97,074 (negative — this deal loses money on disposition)
        assert abs(self.disp["net_proceeds"] - (-97074)) < 5.0, \
            f"Net proceeds: {self.disp['net_proceeds']}"

    def test_no_disposition_returns_none(self):
        # Broad & Ridge has no disposition inputs — should return None
        data = get_broad_ridge_inputs()
        model = ProformaModel(**data)
        result = build_refinance_proforma(model.refinance)
        assert result["disposition"] is None

    def test_mode_is_disposition(self):
        assert self.result["mode"] == "disposition"

    def test_acquisition_mode_skips_disposition(self):
        # Even with disposition inputs, acquisition mode should not run disposition
        data = get_university_city_disposition_inputs()
        data["refinance"]["mode"] = "acquisition"
        model = ProformaModel(**data)
        result = build_refinance_proforma(model.refinance)
        assert result["disposition"] is None
        assert result["mode"] == "acquisition"


class TestProformaModelValidation:
    """Test ProformaModel deal_type validation."""

    def test_ground_up_requires_dashboard(self):
        with pytest.raises(Exception):
            ProformaModel(deal_type="ground_up", refinance={"property_info": {}})

    def test_refinance_requires_refinance_field(self):
        with pytest.raises(Exception):
            ProformaModel(deal_type="refinance", dashboard={
                "project_title": "X", "address": "X", "city_state_zip": "X",
                "site_area_sf": 0, "gross_building_area_sf": 0,
                "acquisition_date": "2025-01-01", "hold_period_years": 10,
                "exit_cap_rate": 0.05, "vacancy_rate": 0.05, "closing_costs": 0.025,
                "am_fee": 0.01, "opex_growth_rate": 0.03, "rent_growth_rate": 0.03,
                "construction_debt": {}, "permanent_debt": {}, "mezzanine_debt": {},
                "budget": {}, "phases": [], "sponsor_name": "X", "sponsor_initials": "X",
                "gp_refi_percent": 0, "lp_refi_percent": 0,
                "gp_equity_percent": 0.05, "lp_equity_percent": 0.95,
                "promote_structure": {"hurdles": [], "catch_up_active": False},
            }, rent_roll={"units": []})

    def test_refinance_model_parses(self):
        data = get_broad_ridge_inputs()
        model = ProformaModel(**data)
        assert model.deal_type.value == "refinance"
        assert model.refinance is not None


class TestRefinanceOriginationFee:
    """Origination fee (one-time close cost, Year 1 CFADS deduction)."""

    def test_default_zero_preserves_baseline(self):
        """Default 0.0 must leave Broad & Ridge CFADS unchanged — backward
        compat for persisted deals created before the field existed."""
        data = get_broad_ridge_inputs()
        model = ProformaModel(**data)
        result = build_refinance_proforma(model.refinance)
        assert result["loan_sizing"]["origination_fee_percent"] == 0.0
        assert result["loan_sizing"]["origination_fee"] == 0.0
        assert abs(result["projection"]["years"][0]["cfads"] - 80105.10) < 1.0

    def test_1pct_deducts_from_year_1_cfads_only(self):
        """1% origination fee should reduce Year 1 CFADS by exactly
        final_loan * 0.01 and leave Years 2–5 untouched."""
        data = get_broad_ridge_inputs()
        data["refinance"]["loan_assumptions"]["origination_fee_percent"] = 0.01
        model = ProformaModel(**data)
        result = build_refinance_proforma(model.refinance)

        final_loan = result["loan_sizing"]["final_loan"]
        expected_fee = final_loan * 0.01

        assert result["loan_sizing"]["origination_fee"] == pytest.approx(expected_fee, abs=0.01)

        # Baseline without fee was $80,105.10; with 1% fee it drops by $46,800
        baseline_y1 = 80105.10
        y1_cfads = result["projection"]["years"][0]["cfads"]
        assert y1_cfads == pytest.approx(baseline_y1 - expected_fee, abs=1.0), \
            f"Y1 CFADS: got {y1_cfads}, expected {baseline_y1 - expected_fee}"

        # Year 1 projection row records the fee; Year 2+ should be 0.
        assert result["projection"]["years"][0]["origination_fee"] == pytest.approx(
            expected_fee, abs=0.01
        )
        for yr in result["projection"]["years"][1:]:
            assert yr["origination_fee"] == 0.0

    def test_dscr_unchanged_by_fee(self):
        """Origination fee must NOT affect DSCR — it's a capital-structure
        cost, not an operating obligation."""
        data = get_broad_ridge_inputs()
        data["refinance"]["loan_assumptions"]["origination_fee_percent"] = 0.015
        model = ProformaModel(**data)
        result = build_refinance_proforma(model.refinance)
        # Baseline Y1 DSCR = 1.2512
        assert abs(result["projection"]["years"][0]["dscr"] - 1.2512) < 0.01
        assert model.dashboard is None
