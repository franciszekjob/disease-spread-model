from __future__ import annotations

import random

from .config import DiseaseParams

SUSCEPTIBLE = "S"
EXPOSED = "E"
INFECTIOUS_ASYM = "I_asym"
INFECTIOUS_SYM = "I_sym"
QUARANTINED = "Q"
RECOVERED = "R"

INFECTIOUS_STATES = {INFECTIOUS_ASYM, INFECTIOUS_SYM}
ACTIVE_DISEASE_STATES = {EXPOSED, INFECTIOUS_ASYM, INFECTIOUS_SYM}


def sample_incubation_hours(params: DiseaseParams, rng: random.Random) -> int:
    return rng.randint(params.incubation_hours_min, params.incubation_hours_max)


def sample_infectious_hours(params: DiseaseParams, rng: random.Random) -> int:
    return rng.randint(params.infectious_hours_min, params.infectious_hours_max)


def infectiousness_multiplier(state: str, params: DiseaseParams) -> float:
    if state == INFECTIOUS_ASYM:
        return params.asymptomatic_infectiousness
    if state == INFECTIOUS_SYM:
        return 1.0
    return 0.0
