"""
Scenario preset definitions — one-click methodology profiles.

Each preset maps to a ModelSettings override. Values not specified
inherit from the deal's existing model_settings or defaults.
"""

from app.models.proforma import (
    ModelSettings,
    DebtSizingMethod,
    WaterfallStructure,
    ExitValuation,
    ConstructionDraws,
    RentGrowthModel,
)

SCENARIO_PRESETS = {
    "conservative_lender": ModelSettings(
        debt_sizing_method=DebtSizingMethod.dscr,
        waterfall_structure=WaterfallStructure.two_tier,
        exit_valuation=ExitValuation.cap_rate,
        construction_draws=ConstructionDraws.straight_line,
        rent_growth_model=RentGrowthModel.blended,
        hold_period_months=120,
    ),
    "aggressive_sponsor": ModelSettings(
        debt_sizing_method=DebtSizingMethod.ltv,
        waterfall_structure=WaterfallStructure.two_tier,
        exit_valuation=ExitValuation.cap_rate,
        construction_draws=ConstructionDraws.s_curve,
        rent_growth_model=RentGrowthModel.blended,
        hold_period_months=120,
    ),
    "institutional_lp": ModelSettings(
        debt_sizing_method=DebtSizingMethod.dscr,
        waterfall_structure=WaterfallStructure.two_tier,
        exit_valuation=ExitValuation.cap_rate,
        construction_draws=ConstructionDraws.s_curve,
        rent_growth_model=RentGrowthModel.blended,
        hold_period_months=120,
    ),
}


def get_preset_settings(preset_name: str) -> ModelSettings:
    """Return ModelSettings for a named preset. Raises KeyError if unknown."""
    return SCENARIO_PRESETS[preset_name]


def get_preset_display_name(preset_name: str) -> str:
    """Human-readable label for a preset."""
    labels = {
        "conservative_lender": "Conservative Lender",
        "aggressive_sponsor": "Aggressive Sponsor",
        "institutional_lp": "Institutional LP",
        "custom": "Custom",
    }
    return labels.get(preset_name, preset_name)
