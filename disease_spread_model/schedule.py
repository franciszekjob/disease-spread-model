from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass

from .campus import CampusDataset, SocialEventTemplate, StudentProfile
from .config import ScheduleTemplate
from .interventions import InterventionState

HOME = "home"
CLASS = "class"
CAMPUS = "campus"
EVENT = "event"
ISOLATION = "isolation"


@dataclass(slots=True)
class ContextAssignment:
    layer: str
    group_id: str
    label: str


class CampusScheduler:
    def __init__(self, template: ScheduleTemplate, campus: CampusDataset) -> None:
        self.template = template
        self.campus = campus

    @staticmethod
    def hour_to_day_hour(absolute_hour: int) -> tuple[int, int]:
        week_hour = absolute_hour % (7 * 24)
        return week_hour // 24, week_hour % 24

    @staticmethod
    def day_hour_to_weekly_hour(day: int, hour: int) -> int:
        return day * 24 + hour

    def build_assignments(
        self,
        agents: Iterable["StudentAgent"],
        absolute_hour: int,
        intervention_state: InterventionState,
        rng: random.Random,
    ) -> dict[int, ContextAssignment]:
        attendees = self._select_event_attendees(agents, absolute_hour, intervention_state, rng)
        assignments: dict[int, ContextAssignment] = {}
        for agent in agents:
            assignments[agent.unique_id] = self.context_for_agent(
                agent.profile,
                agent.is_quarantined(absolute_hour),
                absolute_hour,
                intervention_state,
                rng,
                agent.unique_id in attendees,
            )
        return assignments

    def context_for_agent(
        self,
        profile: StudentProfile,
        is_quarantined: bool,
        absolute_hour: int,
        intervention_state: InterventionState,
        rng: random.Random,
        attending_event: bool = False,
    ) -> ContextAssignment:
        if is_quarantined:
            return ContextAssignment(ISOLATION, f"isolation_{profile.household_id}", "Isolation")

        day, hour = self.hour_to_day_hour(absolute_hour)
        weekly_hour = self.day_hour_to_weekly_hour(day, hour)
        class_group_id = self.campus.student_class_slots.get(profile.agent_id, {}).get(weekly_hour)

        if attending_event:
            return ContextAssignment(EVENT, "thursday_student_night", "Czwartek studencki")
        if class_group_id:
            if intervention_state.is_group_remote(class_group_id):
                return ContextAssignment(HOME, profile.household_id, "Nauka zdalna")
            return ContextAssignment(CLASS, class_group_id, "Zajecia")
        if self._is_home_hour(hour):
            return ContextAssignment(HOME, profile.household_id, "Dom lub akademik")
        if day < 5 and self.template.weekday_campus_start_hour <= hour < self.template.weekday_campus_end_hour:
            return ContextAssignment(CAMPUS, "campus_general", "Kampus")

        social_probability = profile.sociability * (1.0 - intervention_state.social_contact_reduction)
        if day >= 5 and self.template.weekend_social_start_hour <= hour < self.template.weekend_social_end_hour:
            if rng.random() < social_probability:
                return ContextAssignment(CAMPUS, "campus_general", "Weekendowy kampus")
        if day < 5 and self.template.weekday_social_start_hour <= hour < self.template.weekday_social_end_hour:
            if rng.random() < social_probability * 0.7:
                return ContextAssignment(CAMPUS, "campus_general", "Kampus wieczorny")
        return ContextAssignment(HOME, profile.household_id, "Dom lub akademik")

    def is_event_hour(self, absolute_hour: int) -> bool:
        day, hour = self.hour_to_day_hour(absolute_hour)
        event = self.campus.events[0]
        return (
            day == event.weekday
            and event.start_hour <= hour < event.start_hour + event.duration_hours
        )

    def _select_event_attendees(
        self,
        agents: Iterable["StudentAgent"],
        absolute_hour: int,
        intervention_state: InterventionState,
        rng: random.Random,
    ) -> set[int]:
        if not self.is_event_hour(absolute_hour):
            return set()
        if intervention_state.cancel_events:
            return set()

        event = self.campus.events[0]
        capacity = max(0, int(event.capacity * intervention_state.event_capacity_multiplier))
        eligible = [
            agent.unique_id
            for agent in agents
            if not agent.is_quarantined(absolute_hour)
            and rng.random()
            < agent.sociability * (1.0 - 0.5 * intervention_state.social_contact_reduction)
        ]
        if len(eligible) <= capacity:
            return set(eligible)
        return set(rng.sample(eligible, capacity))

    def _is_home_hour(self, hour: int) -> bool:
        if self.template.home_start_hour <= hour <= 23:
            return True
        return 0 <= hour < self.template.home_end_hour
