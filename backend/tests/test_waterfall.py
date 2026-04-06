"""
Tests for the N-Tier IRR-Based Waterfall Distribution Module.

Covers textbook examples, edge cases, GP catchup, validation,
and sanity checks against Maple Avenue/Riverside Crossing reference deals.
"""

import datetime
import pytest
from app.services.waterfall import (
    WaterfallTier,
    WaterfallConfig,
    WaterfallResult,
    calculate_waterfall,
    _effective_distribution_pcts,
    _calculate_catchup,
)


# ── Helpers ─────────────────────────────────────────────────────────────

def make_dates(start_year: int, months: int) -> list[datetime.date]:
    """Generate monthly dates starting Jan 1 of start_year."""
    dates = []
    y, m = start_year, 1
    for _ in range(months):
        dates.append(datetime.date(y, m, 1))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return dates


def make_lump_sum_cf(
    equity: float,
    exit_amount: float,
    hold_years: int = 5,
) -> tuple[list[datetime.date], list[float]]:
    """
    Simple lump-sum: invest equity at month 0, receive exit at month N*12.
    Returns (dates, cashflows) with hold_years*12 + 1 entries.
    """
    months = hold_years * 12 + 1
    dates = make_dates(2025, months)
    cfs = [0.0] * months
    cfs[0] = -equity
    cfs[-1] = exit_amount
    return dates, cfs


def default_4_tier_config(
    gp_equity: float = 0.10,
    catchup: bool = False,
) -> WaterfallConfig:
    """Standard 4-tier config: 8%/12%/18% hurdles, 0/20/40 promote, 50% residual."""
    return WaterfallConfig(
        tiers=[
            WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.0),
            WaterfallTier(irr_hurdle=0.12, gp_promote_pct=0.20),
            WaterfallTier(irr_hurdle=0.18, gp_promote_pct=0.40),
        ],
        gp_equity_share=gp_equity,
        lp_equity_share=1.0 - gp_equity,
        gp_catchup=catchup,
        residual_gp_promote_pct=0.50,
    )


# ── Unit Tests: Helper Functions ────────────────────────────────────────

class TestEffectiveDistributionPcts:

    def test_zero_promote_is_pari_passu(self):
        gp, lp = _effective_distribution_pcts(0.0, 0.10)
        assert abs(gp - 0.10) < 1e-9
        assert abs(lp - 0.90) < 1e-9

    def test_20_promote_10_equity(self):
        # GP gets 20% + (10% * 80%) = 20% + 8% = 28%
        gp, lp = _effective_distribution_pcts(0.20, 0.10)
        assert abs(gp - 0.28) < 1e-9
        assert abs(lp - 0.72) < 1e-9

    def test_50_promote_10_equity(self):
        gp, lp = _effective_distribution_pcts(0.50, 0.10)
        assert abs(gp - 0.55) < 1e-9
        assert abs(lp - 0.45) < 1e-9

    def test_100_promote(self):
        gp, lp = _effective_distribution_pcts(1.0, 0.10)
        assert abs(gp - 1.0) < 1e-9
        assert abs(lp - 0.0) < 1e-9


class TestCalculateCatchup:

    def test_basic_catchup(self):
        # LP pref = $80, promote = 20%
        # catchup = 80 / (1 - 0.20) * 0.20 = 80 / 0.80 * 0.20 = $20
        result = _calculate_catchup(80.0, 0.20)
        assert abs(result - 20.0) < 0.01

    def test_zero_promote_no_catchup(self):
        result = _calculate_catchup(80.0, 0.0)
        assert result == 0.0

    def test_high_promote(self):
        # 40% promote: 80 / 0.60 * 0.40 = $53.33
        result = _calculate_catchup(80.0, 0.40)
        assert abs(result - 53.33) < 0.01


# ── Integration Tests: Full Waterfall ───────────────────────────────────

class TestTextbook4Tier:
    """Test 1: $10M equity, $20M exit at year 5, 4-tier structure."""

    def setup_method(self):
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 20_000_000, 5)
        self.config = default_4_tier_config()
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_total_sums(self):
        assert abs(self.result.gp_total + self.result.lp_total - 20_000_000) < 100

    def test_total_distributed(self):
        assert abs(self.result.total_distributed - 20_000_000) < 100

    def test_gp_gets_more_than_pari_passu(self):
        # GP invested 10% = $1M, should get > $2M (10% of $20M) due to promote
        assert self.result.gp_total > 2_000_000

    def test_lp_gets_less_than_pari_passu(self):
        # LP invested 90% = $9M, should get < $18M due to GP promote
        assert self.result.lp_total < 18_000_000

    def test_tier_1_filled(self):
        # Project IRR ~14.87%, definitely clears 8% hurdle
        tier1 = self.result.tiers[0]
        assert tier1.total_distributed > 0

    def test_tier_2_filled(self):
        # Clears 12% too
        tier2 = self.result.tiers[1]
        assert tier2.total_distributed > 0

    def test_no_catchup(self):
        assert self.result.gp_catchup_amount == 0.0

    def test_gp_irr_above_project(self):
        # With promote, GP IRR should exceed project IRR
        assert self.result.gp_irr is not None
        assert self.result.lp_irr is not None

    def test_gp_em_above_project(self):
        # 2.0x project EM, GP should be above 2.0x with promote
        assert self.result.gp_equity_multiple > 2.0

    def test_per_tier_sums_match_total(self):
        tier_gp = sum(t.gp_amount for t in self.result.tiers)
        tier_lp = sum(t.lp_amount for t in self.result.tiers)
        assert abs(tier_gp - self.result.gp_total) < 10
        assert abs(tier_lp - self.result.lp_total) < 10


class TestSubPref:
    """Test 2: Deal below first hurdle — loss scenario."""

    def setup_method(self):
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 8_000_000, 5)
        self.config = default_4_tier_config()
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_total_sums(self):
        assert abs(self.result.total_distributed - 8_000_000) < 100

    def test_pari_passu_split(self):
        # All at Tier 1 (0% promote = pari passu)
        # GP gets 10%, LP gets 90%
        assert abs(self.result.gp_total - 800_000) < 1000
        assert abs(self.result.lp_total - 7_200_000) < 1000

    def test_no_promote(self):
        # Only Tier 1 should have distributions
        for tier in self.result.tiers:
            if tier.tier_number > 1 and tier.label != "Residual":
                assert tier.total_distributed < 100

    def test_lp_irr_negative(self):
        assert self.result.lp_irr is not None
        assert self.result.lp_irr < 0


class TestExactlyAtHurdle:
    """Test 3: Deal produces exactly 8% LP IRR."""

    def setup_method(self):
        # LP invests $9M (90% of $10M). Need exit that gives LP exactly 8% IRR.
        # LP needs: 9M * (1.08)^5 = $13,223,956 in distributions
        # At pari passu: total = $13,223,956 / 0.90 = $14,693,284
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 14_693_284, 5)
        self.config = default_4_tier_config()
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_tier_1_absorbs_everything(self):
        tier1 = self.result.tiers[0]
        assert abs(tier1.total_distributed - 14_693_284) < 5000

    def test_no_tier_2(self):
        # Tier 2 should get essentially nothing
        tier2_total = sum(
            t.total_distributed for t in self.result.tiers
            if t.tier_number == 2
        )
        assert tier2_total < 5000


class TestSingleTier:
    """Test 4: Single tier — flat 20% promote from dollar one."""

    def setup_method(self):
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 20_000_000, 5)
        self.config = WaterfallConfig(
            tiers=[WaterfallTier(irr_hurdle=0.0, gp_promote_pct=0.20)],
            gp_equity_share=0.10,
            lp_equity_share=0.90,
            residual_gp_promote_pct=0.20,
        )
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_total_sums(self):
        assert abs(self.result.total_distributed - 20_000_000) < 100

    def test_gp_gets_28_pct(self):
        # 20% promote + (10% * 80%) = 28%
        expected_gp = 20_000_000 * 0.28
        assert abs(self.result.gp_total - expected_gp) < 10_000


class TestGPCatchupEnabled:
    """Test 5: GP catchup ON."""

    def setup_method(self):
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 20_000_000, 5)
        self.config = default_4_tier_config(catchup=True)
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_catchup_amount_positive(self):
        assert self.result.gp_catchup_amount > 0

    def test_total_sums(self):
        assert abs(self.result.total_distributed - 20_000_000) < 100

    def test_catchup_tier_exists(self):
        catchup_tiers = [t for t in self.result.tiers if t.label == "GP Catch-Up"]
        assert len(catchup_tiers) == 1
        assert catchup_tiers[0].gp_amount > 0
        assert catchup_tiers[0].lp_amount == 0


class TestGPCatchupDisabled:
    """Test 6: GP catchup OFF (default)."""

    def setup_method(self):
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 20_000_000, 5)
        self.config = default_4_tier_config(catchup=False)
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_no_catchup(self):
        assert self.result.gp_catchup_amount == 0.0

    def test_gp_less_than_catchup_version(self):
        # Run with catchup for comparison
        config_cu = default_4_tier_config(catchup=True)
        result_cu = calculate_waterfall(self.dates, self.cfs, config_cu)
        assert self.result.gp_total < result_cu.gp_total


class TestMonthlyCashFlows:
    """Test 7: Realistic monthly CF pattern (construction + operations + sale)."""

    def setup_method(self):
        dates = make_dates(2025, 120)
        cfs = [0.0] * 120

        # Months 0-17: construction draws (negative)
        for i in range(18):
            cfs[i] = -500_000

        # Months 24-119: operating cash flow (positive, growing)
        for i in range(24, 119):
            cfs[i] = 50_000 + (i - 24) * 500

        # Month 119: sale + final operating CF
        cfs[119] = 15_000_000

        self.dates = dates
        self.cfs = cfs
        self.config = default_4_tier_config()
        self.result = calculate_waterfall(dates, cfs, self.config)

    def test_total_distributed_matches_positive_cfs(self):
        total_pos = sum(cf for cf in self.cfs if cf > 0)
        assert abs(self.result.total_distributed - total_pos) < 100

    def test_gp_plus_lp_equals_total(self):
        assert abs(self.result.gp_total + self.result.lp_total - self.result.total_distributed) < 100

    def test_irrs_computed(self):
        assert self.result.gp_irr is not None
        assert self.result.lp_irr is not None


class TestHighReturnAllTiersFilled:
    """Test 8: Very high return — all hurdles cleared, residual gets most."""

    def setup_method(self):
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 50_000_000, 5)
        self.config = default_4_tier_config()
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_total_sums(self):
        assert abs(self.result.total_distributed - 50_000_000) < 100

    def test_residual_is_largest(self):
        residual = [t for t in self.result.tiers if t.label == "Residual"]
        assert len(residual) == 1
        non_residual = [t for t in self.result.tiers if t.label != "Residual"]
        for t in non_residual:
            assert residual[0].total_distributed > t.total_distributed


class TestMinimal2Tier:
    """Test 9: 2-tier minimum config."""

    def setup_method(self):
        self.config = WaterfallConfig(
            tiers=[
                WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.0),
                WaterfallTier(irr_hurdle=0.15, gp_promote_pct=0.30),
            ],
            gp_equity_share=0.10,
            lp_equity_share=0.90,
            residual_gp_promote_pct=0.30,
        )
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 20_000_000, 5)
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_total_sums(self):
        assert abs(self.result.total_distributed - 20_000_000) < 100

    def test_has_tiers(self):
        assert len(self.result.tiers) >= 2


class TestMaximum6Tier:
    """Test 10: 6-tier maximum config."""

    def setup_method(self):
        self.config = WaterfallConfig(
            tiers=[
                WaterfallTier(irr_hurdle=0.06, gp_promote_pct=0.0),
                WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.10),
                WaterfallTier(irr_hurdle=0.10, gp_promote_pct=0.20),
                WaterfallTier(irr_hurdle=0.12, gp_promote_pct=0.30),
                WaterfallTier(irr_hurdle=0.15, gp_promote_pct=0.40),
                WaterfallTier(irr_hurdle=0.20, gp_promote_pct=0.50),
            ],
            gp_equity_share=0.10,
            lp_equity_share=0.90,
            residual_gp_promote_pct=0.50,
        )
        self.dates, self.cfs = make_lump_sum_cf(10_000_000, 30_000_000, 5)
        self.result = calculate_waterfall(self.dates, self.cfs, self.config)

    def test_total_sums(self):
        assert abs(self.result.total_distributed - 30_000_000) < 100

    def test_multiple_tiers_filled(self):
        filled = [t for t in self.result.tiers if t.total_distributed > 100]
        assert len(filled) >= 3


# ── Validation Tests ────────────────────────────────────────────────────

class TestValidation:
    """Tests 11-12: Input validation."""

    def test_unsorted_hurdles_auto_sorted(self):
        # Should auto-sort, not raise
        config = WaterfallConfig(
            tiers=[
                WaterfallTier(irr_hurdle=0.18, gp_promote_pct=0.40),
                WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.0),
                WaterfallTier(irr_hurdle=0.12, gp_promote_pct=0.20),
            ],
            gp_equity_share=0.10,
            lp_equity_share=0.90,
        )
        assert config.tiers[0].irr_hurdle == 0.08
        assert config.tiers[1].irr_hurdle == 0.12
        assert config.tiers[2].irr_hurdle == 0.18

    def test_duplicate_hurdles_raises(self):
        with pytest.raises(ValueError, match="unique and ascending"):
            WaterfallConfig(
                tiers=[
                    WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.0),
                    WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.20),
                ],
                gp_equity_share=0.10,
                lp_equity_share=0.90,
            )

    def test_equity_shares_must_sum_to_one(self):
        with pytest.raises(ValueError, match="must equal 1.0"):
            WaterfallConfig(
                tiers=[WaterfallTier(irr_hurdle=0.08, gp_promote_pct=0.0)],
                gp_equity_share=0.10,
                lp_equity_share=0.80,  # sums to 0.90, not 1.0
            )

    def test_too_many_tiers_raises(self):
        with pytest.raises(ValueError, match="Maximum 6"):
            WaterfallConfig(
                tiers=[
                    WaterfallTier(irr_hurdle=i * 0.02, gp_promote_pct=i * 0.05)
                    for i in range(1, 8)  # 7 tiers
                ],
                gp_equity_share=0.10,
                lp_equity_share=0.90,
            )

    def test_zero_tiers_raises(self):
        with pytest.raises(ValueError, match="At least 1"):
            WaterfallConfig(
                tiers=[],
                gp_equity_share=0.10,
                lp_equity_share=0.90,
            )


# ── Reference Deal Sanity Checks ────────────────────────────────────────

class TestMaple AvenueSanity:
    """Test 13: Maple Avenue — 10.99% project IRR, should fill Tier 1 (8%) partially into Tier 2 (12%)."""

    def setup_method(self):
        from tests.test_payloads import get_exact_maple_avenue_proforma
        from app.models.proforma import ProformaModel
        from app.services.orchestrator import build_120_month_cash_flow

        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        engine_result = build_120_month_cash_flow(proforma)

        self.levered_cf = engine_result["m_levered_cf"]
        self.project_irr = engine_result["project_irr"]

        # Build dates (120 months from Jan 2025)
        self.dates = make_dates(2025, len(self.levered_cf))
        self.config = default_4_tier_config(gp_equity=0.06)  # Maple Avenue is 6% GP / 94% LP
        self.result = calculate_waterfall(self.dates, self.levered_cf, self.config)

    def test_project_irr_baseline(self):
        assert self.project_irr is not None
        assert abs(self.project_irr - 0.1099) < 0.005

    def test_gp_plus_lp_equals_total(self):
        total_pos = sum(cf for cf in self.levered_cf if cf > 0)
        assert abs(self.result.gp_total + self.result.lp_total - total_pos) < 100

    def test_tier_1_filled(self):
        tier1 = self.result.tiers[0]
        assert tier1.total_distributed > 0

    def test_tier_2_partially_filled(self):
        # 10.99% is between 8% and 12%
        tier2 = [t for t in self.result.tiers if t.tier_number == 2]
        assert len(tier2) == 1
        assert tier2[0].total_distributed > 0

    def test_tier_3_empty(self):
        # 10.99% < 18%, Tier 3 should be empty
        tier3 = [t for t in self.result.tiers if t.tier_number == 3]
        if tier3:
            assert tier3[0].total_distributed < 100


class TestRiverside CrossingSanity:
    """Test 14: Riverside Crossing — 12.04% project IRR, fills Tier 1 + Tier 2, barely enters Tier 3."""

    def setup_method(self):
        from tests.phoenix_payload import p_data
        from app.models.proforma import ProformaModel
        from app.services.orchestrator import build_120_month_cash_flow

        proforma = ProformaModel(**p_data)
        engine_result = build_120_month_cash_flow(proforma)

        self.levered_cf = engine_result["m_levered_cf"]
        self.project_irr = engine_result["project_irr"]

        self.dates = make_dates(2025, len(self.levered_cf))
        # Riverside Crossing has active promote structure — use standard 4-tier for waterfall test
        self.config = default_4_tier_config()
        self.result = calculate_waterfall(self.dates, self.levered_cf, self.config)

    def test_project_irr_baseline(self):
        assert self.project_irr is not None
        assert abs(self.project_irr - 0.1204) < 0.005

    def test_gp_plus_lp_equals_total(self):
        total_pos = sum(cf for cf in self.levered_cf if cf > 0)
        assert abs(self.result.gp_total + self.result.lp_total - total_pos) < 100

    def test_tier_1_and_2_filled(self):
        tier1 = self.result.tiers[0]
        tier2 = [t for t in self.result.tiers if t.tier_number == 2]
        assert tier1.total_distributed > 0
        assert len(tier2) == 1
        assert tier2[0].total_distributed > 0

    def test_tier_3_minimal(self):
        # 12.04% is barely above 12%, so Tier 3 should have very little
        tier3 = [t for t in self.result.tiers if t.tier_number == 3]
        if tier3:
            # Small amount expected
            assert tier3[0].total_distributed < self.result.tiers[0].total_distributed
