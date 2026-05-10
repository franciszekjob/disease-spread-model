from __future__ import annotations

from mesa import Agent

from .campus import StudentProfile
from .disease import (
    EXPOSED,
    INFECTIOUS_ASYM,
    INFECTIOUS_STATES,
    INFECTIOUS_SYM,
    RECOVERED,
    SUSCEPTIBLE,
    infectiousness_multiplier,
    sample_incubation_hours,
    sample_infectious_hours,
)


class StudentAgent(Agent):
    def __init__(self, model: "DiseaseSpreadModel", profile: StudentProfile) -> None:
        super().__init__(profile.agent_id, model)
        self.profile = profile
        self.year = profile.year
        self.major = profile.major
        self.class_group_ids = list(profile.class_group_ids)
        self.household_id = profile.household_id
        self.residence_type = profile.residence_type
        self.sociability = profile.sociability
        self.compliance = profile.compliance

        self.internal_state = SUSCEPTIBLE
        self.state_hours_remaining = 0
        self.just_entered_state = False
        self.quarantine_until_hour: int | None = None
        self.quarantine_reason: str | None = None
        self.pending_symptom_isolation_hour: int | None = None
        self.current_context = "home"
        self.last_exposure_layer: str | None = None
        self.ever_infected = False
        self.total_quarantine_hours = 0

    @property
    def disease_state(self) -> str:
        if self.is_quarantined(self.model.current_hour):
            return "Q"
        return self.internal_state

    def is_quarantined(self, hour: int) -> bool:
        return self.quarantine_until_hour is not None and hour < self.quarantine_until_hour

    def is_infectious(self) -> bool:
        return self.internal_state in INFECTIOUS_STATES

    def infectiousness(self) -> float:
        return infectiousness_multiplier(self.internal_state, self.model.config.disease)

    def expose(self, layer: str) -> bool:
        if self.internal_state != SUSCEPTIBLE:
            return False
        self.internal_state = EXPOSED
        self.state_hours_remaining = sample_incubation_hours(self.model.config.disease, self.model.random)
        self.last_exposure_layer = layer
        self.ever_infected = True
        self.just_entered_state = True
        return True

    def seed_initial_infection(self, symptomatic: bool) -> None:
        self.ever_infected = True
        self.internal_state = INFECTIOUS_SYM if symptomatic else INFECTIOUS_ASYM
        self.state_hours_remaining = sample_infectious_hours(self.model.config.disease, self.model.random)
        self.just_entered_state = True
        if symptomatic:
            self.pending_symptom_isolation_hour = (
                self.model.current_hour + self.model.config.disease.symptomatic_quarantine_delay_hours
            )

    def quarantine(self, until_hour: int, reason: str) -> None:
        if self.quarantine_until_hour is None or until_hour > self.quarantine_until_hour:
            self.quarantine_until_hour = until_hour
            self.quarantine_reason = reason

    def progress_hour(self, intervention_state: "InterventionState") -> None:
        if self.is_quarantined(self.model.current_hour):
            self.total_quarantine_hours += 1

        if self.pending_symptom_isolation_hour is not None:
            if self.model.current_hour >= self.pending_symptom_isolation_hour:
                if intervention_state.isolate_symptomatic and self.model.random.random() < self.compliance:
                    self.quarantine(
                        self.model.current_hour + intervention_state.quarantine_duration_hours,
                        reason="symptomatic",
                    )
                    self.model.trace_contacts(self)
                self.pending_symptom_isolation_hour = None

        if self.just_entered_state:
            self.just_entered_state = False
        elif self.internal_state not in {SUSCEPTIBLE, RECOVERED}:
            self.state_hours_remaining -= 1

        if self.quarantine_until_hour is not None and self.model.current_hour + 1 >= self.quarantine_until_hour:
            if self.internal_state == RECOVERED:
                self.quarantine_until_hour = None
                self.quarantine_reason = None
            elif self.internal_state in {SUSCEPTIBLE, EXPOSED, INFECTIOUS_ASYM, INFECTIOUS_SYM}:
                self.quarantine_until_hour = None
                self.quarantine_reason = None

        if self.internal_state == EXPOSED and self.state_hours_remaining <= 0:
            becomes_asymptomatic = self.model.random.random() < self.model.config.disease.asymptomatic_share
            self.internal_state = INFECTIOUS_ASYM if becomes_asymptomatic else INFECTIOUS_SYM
            self.state_hours_remaining = sample_infectious_hours(self.model.config.disease, self.model.random)
            self.just_entered_state = True
            if self.internal_state == INFECTIOUS_SYM:
                self.pending_symptom_isolation_hour = (
                    self.model.current_hour + self.model.config.disease.symptomatic_quarantine_delay_hours
                )
        elif self.internal_state in {INFECTIOUS_ASYM, INFECTIOUS_SYM} and self.state_hours_remaining <= 0:
            self.internal_state = RECOVERED
            self.state_hours_remaining = 0
            self.pending_symptom_isolation_hour = None
            self.quarantine_until_hour = None
            self.quarantine_reason = None
