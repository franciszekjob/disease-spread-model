"""SEIR + asymptomatic disease progression (per-agent, no transmission here).

Health advances on the same hourly clock as ``AGHModel.step``. Transmission uses a separate
bucket-wise Reed–Frost law in the model, with Ia/Is weighted by ``SimConfig.beta_asymptomatic_factor``.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from disease_spread_model.agent import StudentAgent


class HealthState(StrEnum):
    S = "S"
    E = "E"
    Ia = "Ia"
    Is = "Is"
    R = "R"


@dataclass(slots=True)
class DiseaseDraws:
    latent_hours: int
    infectious_hours: int
    will_be_asymptomatic: bool


def sample_draws_on_exposure(
    rng: random.Random,
    latent_min: int,
    latent_max: int,
    inf_min: int,
    inf_max: int,
    asymp_frac: float,
) -> DiseaseDraws:
    latent = rng.randint(latent_min, latent_max)
    infectious = rng.randint(inf_min, inf_max)
    asymp = rng.random() < asymp_frac
    return DiseaseDraws(latent, infectious, asymp)


def progress_after_infection_tick(agent: StudentAgent, rng: random.Random) -> None:
    """Advance clocks for E / Ia / Is; may transition states. Caller handles S."""
    h = agent.health
    if h == HealthState.S or h == HealthState.R:
        return

    agent.state_tick += 1

    if h == HealthState.E:
        if agent.state_tick >= agent.latent_hours_total:
            agent.state_tick = 0
            if agent.will_be_asymptomatic:
                agent.health = HealthState.Ia
            else:
                agent.health = HealthState.Is
        return

    if h in (HealthState.Ia, HealthState.Is):
        if agent.state_tick >= agent.infectious_hours_total:
            agent.state_tick = 0
            agent.health = HealthState.R
