"""Student agent — disease progression only in `step()`; transmission is model-side."""

from __future__ import annotations

from mesa.agent import Agent

from disease_spread_model.disease import DiseaseDraws, HealthState, progress_after_infection_tick


class StudentAgent(Agent):
    def __init__(
        self,
        model,  # noqa: ANN001
        unique_id: int,
        *,
        kind: str,
        cohort_id: int,
        squad_dorm_id: str | None,
        squad_floor: int | None,
        squad_index_on_floor: int | None,
        squad_global_index: int | None,
    ) -> None:
        super().__init__(unique_id, model)
        self.kind = kind  # "resident" | "commuter"
        self.health = HealthState.S
        self.state_tick = 0
        self.latent_hours_total = 0
        self.infectious_hours_total = 0
        self.will_be_asymptomatic = False
        self.quarantine_remaining = 0
        self.cohort_id = cohort_id
        self.squad_dorm_id = squad_dorm_id
        self.squad_floor = squad_floor
        self.squad_index_on_floor = squad_index_on_floor
        self.squad_global_index = squad_global_index

    @property
    def is_infectious(self) -> bool:
        return self.health in (HealthState.Ia, HealthState.Is)

    @property
    def is_symptomatic(self) -> bool:
        return self.health == HealthState.Is

    def expose(self, draws: DiseaseDraws) -> None:
        if self.health != HealthState.S:
            return
        self.health = HealthState.E
        self.state_tick = 0
        self.latent_hours_total = draws.latent_hours
        self.infectious_hours_total = draws.infectious_hours
        self.will_be_asymptomatic = draws.will_be_asymptomatic

    def step(self) -> None:
        progress_after_infection_tick(self, self.model.random)
