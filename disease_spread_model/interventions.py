from __future__ import annotations

import random
from dataclasses import dataclass

from .config import InterventionPolicy


@dataclass(slots=True)
class InterventionState:
    active: bool
    isolate_symptomatic: bool
    quarantine_contacts: bool
    quarantine_duration_hours: int
    cancel_events: bool
    event_capacity_multiplier: float
    distancing_multiplier: float
    social_contact_reduction: float
    remote_groups: frozenset[str]
    tracing_lookback_days: int

    def is_group_remote(self, group_id: str | None) -> bool:
        return bool(group_id and group_id in self.remote_groups)


class InterventionEngine:
    def __init__(self, policy: InterventionPolicy, class_group_ids: list[str], rng: random.Random) -> None:
        self.policy = policy
        remote_count = int(round(len(class_group_ids) * policy.remote_learning_share))
        self.remote_groups = frozenset(rng.sample(class_group_ids, remote_count)) if remote_count else frozenset()

    def evaluate(self, model: "DiseaseSpreadModel") -> InterventionState:
        active = self._is_active(model)
        return InterventionState(
            active=active,
            isolate_symptomatic=active and self.policy.isolate_symptomatic,
            quarantine_contacts=active and self.policy.quarantine_contacts,
            quarantine_duration_hours=self.policy.quarantine_duration_hours,
            cancel_events=active and self.policy.cancel_events,
            event_capacity_multiplier=self.policy.event_capacity_multiplier if active else 1.0,
            distancing_multiplier=self.policy.distancing_multiplier if active else 1.0,
            social_contact_reduction=self.policy.social_contact_reduction if active else 0.0,
            remote_groups=self.remote_groups if active else frozenset(),
            tracing_lookback_days=self.policy.tracing_lookback_days,
        )

    def _is_active(self, model: "DiseaseSpreadModel") -> bool:
        triggers: list[bool] = []
        if self.policy.start_day is not None:
            triggers.append(model.current_day >= self.policy.start_day)
        if self.policy.active_infection_threshold is not None:
            triggers.append(model.active_infections >= self.policy.active_infection_threshold)
        if self.policy.prevalence_threshold is not None:
            prevalence = model.active_infections / max(1, model.population_size)
            triggers.append(prevalence >= self.policy.prevalence_threshold)

        if not triggers:
            return self._has_non_baseline_measures()
        return any(triggers)

    def _has_non_baseline_measures(self) -> bool:
        return any(
            [
                self.policy.isolate_symptomatic,
                self.policy.quarantine_contacts,
                self.policy.cancel_events,
                self.policy.remote_learning_share > 0,
                self.policy.distancing_multiplier < 1.0,
                self.policy.social_contact_reduction > 0.0,
                self.policy.event_capacity_multiplier < 1.0,
            ]
        )
