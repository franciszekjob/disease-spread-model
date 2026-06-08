"""AGH campus disease-spread agent-based model."""

from disease_spread_model.config import SimConfig, flu_like, resolved_n_cohorts, with_overrides
from disease_spread_model.model import AGHModel

__all__ = ["AGHModel", "SimConfig", "flu_like", "resolved_n_cohorts", "with_overrides"]
