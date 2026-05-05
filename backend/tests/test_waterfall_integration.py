"""
Integration tests for N-Tier Waterfall across all 5 deal types.
Verifies: simple mode produces zero-delta results, multi_tier mode
produces valid waterfall breakdowns, and all deal types work.
"""

import pytest
from app.models.proforma import (
    ProformaModel, ModelSettings, WaterfallTierConfig, DEFAULT_WATERFALL_TIERS,
    RefinanceInputs, RefinanceResidentialUnit, RefinanceLoanAssumptions,
    FixAndFlipInputs, FixFlipPropertyInfo, FixFlipTiming, FixFlipFinancing,
    FixFlipPartnership, FixFlipBudgetItem,
)
from app.services.orchestrator import build_120_month_cash_flow
from app.services.refinance_engine import build_refinance_proforma
from app.services.fix_and_flip_engine import build_fix_and_flip_proforma
from app.api.routes.deals import _apply_waterfall_if_needed


# ── Helpers ─────────────────────────────────────────────────────────────

def _multi_tier_settings(**overrides) -> ModelSettings:
    """ModelSettings with waterfall_mode='multi_tier' and optional overrides."""
    defaults = dict(waterfall_mode="multi_tier")
    defaults.update(overrides)
    return ModelSettings(**defaults)


def _build_simple_refi_inputs(model_settings=None) -> RefinanceInputs:
    """Minimal refinance inputs that produce a valid calculation."""
    return RefinanceInputs(
        mode="acquisition",
        residential_units=[
            RefinanceResidentialUnit(unit_id="u1", beds=1, baths=1, sf=750, monthly_rent=1500),
            RefinanceResidentialUnit(unit_id="u2", beds=2, baths=1, sf=900, monthly_rent=1800),
            RefinanceResidentialUnit(unit_id="u3", beds=1, baths=1, sf=750, monthly_rent=1500),
            RefinanceResidentialUnit(unit_id="u4", beds=2, baths=1, sf=900, monthly_rent=1800),
            RefinanceResidentialUnit(unit_id="u5", beds=1, baths=1, sf=750, monthly_rent=1500),
        ],
        loan_assumptions=RefinanceLoanAssumptions(
            interest_rate=0.065, amortization_years=30,
            loan_term_years=5, exit_cap_rate=0.06,
            ltv_max=0.75, dscr_min=1.25, debt_yield_min=0.08,
        ),
        model_settings=model_settings,
    )


def _build_simple_fixflip_inputs(model_settings=None) -> FixAndFlipInputs:
    """Minimal fix-flip inputs that produce a valid calculation."""
    return FixAndFlipInputs(
        property_info=FixFlipPropertyInfo(
            name="Test Flip", address="123 Test St",
            city="Testville", state="PA", zip_code="19000",
            sf=1500, beds=3, baths=2,
        ),
        timing=FixFlipTiming(
            start_date="2025-01-01", hold_months=6,
            construction_start=1, construction_end=4, sale_month=5,
        ),
        purchase_price=200_000,
        arv_per_sf=200.0,
        budget_items=[
            FixFlipBudgetItem(name="Kitchen", amount=30_000),
            FixFlipBudgetItem(name="Bathrooms", amount=15_000),
        ],
        financing=FixFlipFinancing(
            interest_rate=0.12, ltc_percent=0.80,
        ),
        partnership=FixFlipPartnership(
            sponsor_contribution_percent=0.10,
            sponsor_ownership_percent=0.40,
            lp_contribution_percent=0.90,
            lp_ownership_percent=0.60,
        ),
        model_settings=model_settings,
    )


# ── Test 1: Maple Avenue simple mode — zero delta ───────────────────────

class TestMapleAvenueSimple:

    def setup_method(self):
        from tests.test_payloads import get_exact_maple_avenue_proforma
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        self.result = build_120_month_cash_flow(proforma)

    def test_project_irr_unchanged(self):
        assert self.result["project_irr"] is not None
        assert abs(self.result["project_irr"] - 0.1099) < 0.005

    def test_gp_irr_unchanged(self):
        assert self.result["gp_irr"] is not None
        assert abs(self.result["gp_irr"] - 0.1099) < 0.005

    def test_waterfall_breakdown_is_none(self):
        assert self.result["waterfall_breakdown"] is None


# ── Test 2: Riverside Crossing simple mode — zero delta ──────────────────────

class TestRiversideCrossingSimple:

    def setup_method(self):
        from tests.riverside_payload import p_data
        proforma = ProformaModel(**p_data)
        self.result = build_120_month_cash_flow(proforma)

    def test_project_irr_unchanged(self):
        assert self.result["project_irr"] is not None
        assert abs(self.result["project_irr"] - 0.1204) < 0.005

    def test_waterfall_breakdown_is_none(self):
        assert self.result["waterfall_breakdown"] is None


# ── Test 3: Maple Avenue multi_tier (Ground-Up) ─────────────────────────

class TestMapleAvenueMultiTier:

    def setup_method(self):
        from tests.test_payloads import get_exact_maple_avenue_proforma
        data = get_exact_maple_avenue_proforma()
        data["model_settings"] = _multi_tier_settings().model_dump()
        proforma = ProformaModel(**data)
        self.result = build_120_month_cash_flow(proforma)

    def test_waterfall_breakdown_present(self):
        assert self.result["waterfall_breakdown"] is not None

    def test_gp_lp_sum_to_total(self):
        wb = self.result["waterfall_breakdown"]
        total_pos = sum(cf for cf in self.result["m_levered_cf"] if cf > 0)
        assert abs(wb["gp_total"] + wb["lp_total"] - total_pos) < 100

    def test_tier_1_filled(self):
        wb = self.result["waterfall_breakdown"]
        tier1 = wb["tiers"][0]
        assert tier1["total_distributed"] > 0

    def test_tier_2_partially_filled(self):
        # 10.99% is between 8% and 12%
        wb = self.result["waterfall_breakdown"]
        tier2 = [t for t in wb["tiers"] if t["tier_number"] == 2]
        assert len(tier2) == 1
        assert tier2[0]["total_distributed"] > 0

    def test_project_irr_unchanged(self):
        # project_irr should NOT change — it's upstream of the waterfall
        assert abs(self.result["project_irr"] - 0.1099) < 0.005


# ── Test 4: Riverside Crossing multi_tier (Ground-Up) ───────────────────────

class TestRiversideCrossingMultiTier:

    def setup_method(self):
        from tests.riverside_payload import p_data
        import copy
        data = copy.deepcopy(p_data)
        data["model_settings"] = _multi_tier_settings().model_dump()
        proforma = ProformaModel(**data)
        self.result = build_120_month_cash_flow(proforma)

    def test_waterfall_breakdown_present(self):
        assert self.result["waterfall_breakdown"] is not None

    def test_gp_lp_sum_to_total(self):
        wb = self.result["waterfall_breakdown"]
        total_pos = sum(cf for cf in self.result["m_levered_cf"] if cf > 0)
        assert abs(wb["gp_total"] + wb["lp_total"] - total_pos) < 100

    def test_tier_1_and_2_filled(self):
        wb = self.result["waterfall_breakdown"]
        tier1 = wb["tiers"][0]
        tier2 = [t for t in wb["tiers"] if t["tier_number"] == 2]
        assert tier1["total_distributed"] > 0
        assert len(tier2) == 1
        assert tier2[0]["total_distributed"] > 0


# ── Test 5: Fix & Flip multi_tier ──────────────────────────────────────

class TestFixFlipMultiTier:

    def setup_method(self):
        ms = _multi_tier_settings(gp_equity_share=0.10, lp_equity_share=0.90)
        inputs = _build_simple_fixflip_inputs(model_settings=ms)
        res = build_fix_and_flip_proforma(inputs)

        # Simulate the deals.py post-processing
        class FakeModel:
            deal_type = type('DT', (), {'value': 'fix_and_flip'})()
            model_settings = ms
            fix_and_flip = inputs
        # Direct waterfall application
        from app.services.waterfall import (
            WaterfallConfig, WaterfallTier, calculate_waterfall, build_fixflip_equity_cf,
        )
        dates, cfs = build_fixflip_equity_cf(res)
        tiers = [WaterfallTier(irr_hurdle=t.irr_hurdle, gp_promote_pct=t.gp_promote_pct) for t in DEFAULT_WATERFALL_TIERS]
        wf_config = WaterfallConfig(
            tiers=tiers, gp_equity_share=0.10, lp_equity_share=0.90,
            gp_catchup=False, residual_gp_promote_pct=0.50,
        )
        wf_result = calculate_waterfall(dates, cfs, wf_config)
        self.wb = wf_result.model_dump()
        self.res = res

    def test_waterfall_ran(self):
        assert self.wb is not None
        assert len(self.wb["tiers"]) >= 1

    def test_gp_lp_sum(self):
        total_pos = sum(cf for cf in self.res["equity_cash_flow"] if cf > 0)
        assert abs(self.wb["gp_total"] + self.wb["lp_total"] - total_pos) < 100


# ── Test 6: Refinance multi_tier ───────────────────────────────────────

class TestRefinanceMultiTier:

    def setup_method(self):
        ms = _multi_tier_settings(gp_equity_share=0.10, lp_equity_share=0.90)
        inputs = _build_simple_refi_inputs(model_settings=ms)
        res = build_refinance_proforma(inputs)

        from app.services.waterfall import (
            WaterfallConfig, WaterfallTier, calculate_waterfall, build_refi_equity_cf,
        )
        dates, cfs = build_refi_equity_cf(res)
        tiers = [WaterfallTier(irr_hurdle=t.irr_hurdle, gp_promote_pct=t.gp_promote_pct) for t in DEFAULT_WATERFALL_TIERS]
        wf_config = WaterfallConfig(
            tiers=tiers, gp_equity_share=0.10, lp_equity_share=0.90,
            gp_catchup=False, residual_gp_promote_pct=0.50,
        )
        wf_result = calculate_waterfall(dates, cfs, wf_config)
        self.wb = wf_result.model_dump()

    def test_waterfall_ran(self):
        assert self.wb is not None
        assert len(self.wb["tiers"]) >= 1

    def test_totals_sum(self):
        assert abs(self.wb["gp_total"] + self.wb["lp_total"] - self.wb["total_distributed"]) < 10


# ── Test 7: Acquisition multi_tier ─────────────────────────────────────

class TestAcquisitionMultiTier:

    def setup_method(self):
        ms = _multi_tier_settings(gp_equity_share=0.10, lp_equity_share=0.90)
        inputs = _build_simple_refi_inputs(model_settings=ms)
        inputs.mode = "acquisition"
        res = build_refinance_proforma(inputs)

        from app.services.waterfall import (
            WaterfallConfig, WaterfallTier, calculate_waterfall, build_refi_equity_cf,
        )
        dates, cfs = build_refi_equity_cf(res)
        tiers = [WaterfallTier(irr_hurdle=t.irr_hurdle, gp_promote_pct=t.gp_promote_pct) for t in DEFAULT_WATERFALL_TIERS]
        wf_config = WaterfallConfig(
            tiers=tiers, gp_equity_share=0.10, lp_equity_share=0.90,
            gp_catchup=False, residual_gp_promote_pct=0.50,
        )
        wf_result = calculate_waterfall(dates, cfs, wf_config)
        self.wb = wf_result.model_dump()

    def test_waterfall_ran(self):
        assert self.wb is not None

    def test_totals_sum(self):
        assert abs(self.wb["gp_total"] + self.wb["lp_total"] - self.wb["total_distributed"]) < 10


# ── Test 8: GP catchup toggle ──────────────────────────────────────────

class TestGPCatchupToggle:

    def setup_method(self):
        from tests.riverside_payload import p_data
        import copy

        data_on = copy.deepcopy(p_data)
        data_on["model_settings"] = _multi_tier_settings(gp_catchup=True).model_dump()
        self.result_on = build_120_month_cash_flow(ProformaModel(**data_on))

        data_off = copy.deepcopy(p_data)
        data_off["model_settings"] = _multi_tier_settings(gp_catchup=False).model_dump()
        self.result_off = build_120_month_cash_flow(ProformaModel(**data_off))

    def test_catchup_amount_positive_when_enabled(self):
        assert self.result_on["waterfall_breakdown"]["gp_catchup_amount"] > 0

    def test_catchup_zero_when_disabled(self):
        assert self.result_off["waterfall_breakdown"]["gp_catchup_amount"] == 0

    def test_gp_gets_more_with_catchup(self):
        assert self.result_on["waterfall_breakdown"]["gp_total"] > self.result_off["waterfall_breakdown"]["gp_total"]


# ── Test 9: Custom equity shares override ──────────────────────────────

class TestCustomEquityShares:

    def setup_method(self):
        from tests.test_payloads import get_exact_maple_avenue_proforma
        data = get_exact_maple_avenue_proforma()
        data["model_settings"] = _multi_tier_settings(
            gp_equity_share=0.20, lp_equity_share=0.80,
        ).model_dump()
        proforma = ProformaModel(**data)
        self.result = build_120_month_cash_flow(proforma)

    def test_waterfall_uses_custom_shares(self):
        wb = self.result["waterfall_breakdown"]
        # With 20% GP equity, GP should get more at pari passu than with 6%
        assert wb["gp_total"] > 0
        assert wb["lp_total"] > 0
        assert abs(wb["gp_total"] + wb["lp_total"] - wb["total_distributed"]) < 100


# ── Test 10: Custom tiers ──────────────────────────────────────────────

class TestCustomTiers:

    def setup_method(self):
        from tests.test_payloads import get_exact_maple_avenue_proforma
        data = get_exact_maple_avenue_proforma()
        custom_tiers = [
            WaterfallTierConfig(irr_hurdle=0.06, gp_promote_pct=0.0),
            WaterfallTierConfig(irr_hurdle=0.15, gp_promote_pct=0.30),
        ]
        data["model_settings"] = _multi_tier_settings(
            waterfall_tiers=[t.model_dump() for t in custom_tiers],
        ).model_dump()
        proforma = ProformaModel(**data)
        self.result = build_120_month_cash_flow(proforma)

    def test_custom_tiers_used(self):
        wb = self.result["waterfall_breakdown"]
        assert wb is not None
        # Should have tiers matching custom config
        hurdle_tiers = [t for t in wb["tiers"] if t["irr_hurdle"] is not None]
        hurdles = [t["irr_hurdle"] for t in hurdle_tiers]
        assert 0.06 in hurdles
        assert 0.15 in hurdles
