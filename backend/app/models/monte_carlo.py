"""Monte Carlo simulation models — request/response schemas."""

from typing import Dict, List
from pydantic import BaseModel, Field, model_validator


ALLOWED_RANGE_KEYS = {
    "exit_cap_rate", "vacancy_rate", "interest_rate",
    "rent_growth", "cost_overrun", "opex_growth",
}

# Which ranges apply to each deal type
RANGES_BY_DEAL_TYPE = {
    "ground_up": {"exit_cap_rate", "vacancy_rate", "interest_rate", "rent_growth", "cost_overrun", "opex_growth"},
    "value_add": {"exit_cap_rate", "vacancy_rate", "interest_rate", "rent_growth", "cost_overrun", "opex_growth"},
    "refinance": {"exit_cap_rate", "vacancy_rate", "interest_rate", "rent_growth", "opex_growth"},
    "fix_and_flip": {"interest_rate", "cost_overrun", "rent_growth"},
    "fix_flip": {"interest_rate", "cost_overrun", "rent_growth"},
}


class MonteCarloRange(BaseModel):
    min: float
    max: float

    @model_validator(mode="after")
    def min_lte_max(self) -> "MonteCarloRange":
        if self.min > self.max:
            raise ValueError(f"min ({self.min}) must be <= max ({self.max})")
        return self


class MonteCarloRequest(BaseModel):
    simulations: int = Field(default=1000, ge=100, le=1000)
    ranges: Dict[str, MonteCarloRange]
    target_irr: float = Field(default=0.08, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_range_keys(self) -> "MonteCarloRequest":
        for key in self.ranges:
            if key not in ALLOWED_RANGE_KEYS:
                raise ValueError(f"Unknown range key: {key}. Allowed: {ALLOWED_RANGE_KEYS}")
        return self


class PercentileStats(BaseModel):
    p5: float
    p25: float
    median: float
    p75: float
    p95: float


class HistogramBin(BaseModel):
    bin_start: float
    bin_end: float
    count: int


class MonteCarloResponse(BaseModel):
    simulations_run: int
    irr: PercentileStats
    equity_multiple: PercentileStats
    probability_above_target: float
    target_irr: float
    most_sensitive_variable: str
    sensitivity_delta: float
    histogram: List[HistogramBin]
