from __future__ import annotations

import random
from collections import Counter, defaultdict
from dataclasses import asdict
from typing import Any

from mesa import Model
from mesa.datacollection import DataCollector
from mesa.time import BaseScheduler

from .agents import StudentAgent
from .campus import CampusDataset, generate_campus
from .config import SimulationConfig, build_config_with_overrides
from .disease import EXPOSED, INFECTIOUS_STATES, SUSCEPTIBLE
from .interventions import InterventionEngine, InterventionState
from .metrics import compartment_counts
from .schedule import CAMPUS, CLASS, EVENT, HOME, CampusScheduler


class DiseaseSpreadModel(Model):
    def __init__(self, config: SimulationConfig | None = None, **overrides: Any) -> None:
        super().__init__()
        self.config = build_config_with_overrides(config, **overrides)
        self.random = random.Random(self.config.runtime.random_seed)
        self.schedule = BaseScheduler(self)
        self.current_hour = 0
        self.running = True

        self.campus: CampusDataset = generate_campus(
            self.config.population,
            self.config.campus,
            self.config.schedule,
            self.random,
        )
        self.population_size = len(self.campus.students)
        self.scheduler = CampusScheduler(self.config.schedule, self.campus)
        self.intervention_engine = InterventionEngine(
            self.config.interventions,
            list(self.campus.class_groups.keys()),
            self.random,
        )
        self.intervention_state = self.intervention_engine.evaluate(self)

        self.last_assignments: dict[int, Any] = {}
        self.last_context_counts: Counter[str] = Counter()
        self.cumulative_layer_infections: Counter[str] = Counter()
        self.hourly_new_infections: list[int] = []
        self.active_infections_history: list[int] = []
        self.agents_by_id: dict[int, StudentAgent] = {}

        self._build_agents()
        self._seed_initial_cases()

        self.datacollector = self._build_datacollector()
        self.datacollector.collect(self)

    @property
    def current_day(self) -> int:
        return self.current_hour // 24

    @property
    def active_infections(self) -> int:
        total = 0
        for agent in self.schedule.agents:
            if agent.internal_state in {EXPOSED, *INFECTIOUS_STATES}:
                total += 1
        return total

    def _build_agents(self) -> None:
        for profile in self.campus.students:
            agent = StudentAgent(self, profile)
            self.schedule.add(agent)
            self.agents_by_id[agent.unique_id] = agent

    def _seed_initial_cases(self) -> None:
        initial_total = min(
            self.population_size,
            self.config.population.initial_exposed + self.config.population.initial_infectious,
        )
        chosen = self.random.sample(list(self.schedule.agents), initial_total)
        infectious_cutoff = self.config.population.initial_infectious
        for index, agent in enumerate(chosen):
            if index < infectious_cutoff:
                agent.seed_initial_infection(symptomatic=index % 2 == 0)
            else:
                agent.expose(layer="seed")

    def _build_datacollector(self) -> DataCollector:
        return DataCollector(
            model_reporters={
                "S": lambda model: compartment_counts(model)["S"],
                "E": lambda model: compartment_counts(model)["E"],
                "I": lambda model: compartment_counts(model)["I"],
                "Q": lambda model: compartment_counts(model)["Q"],
                "R": lambda model: compartment_counts(model)["R"],
                "Daily New Infections": lambda model: model.daily_new_infections,
                "Active Quarantines": lambda model: model.active_quarantines,
                "Home Layer Infections": lambda model: model.cumulative_layer_infections.get(HOME, 0),
                "Class Layer Infections": lambda model: model.cumulative_layer_infections.get(CLASS, 0),
                "Campus Layer Infections": lambda model: model.cumulative_layer_infections.get(CAMPUS, 0),
                "Event Layer Infections": lambda model: model.cumulative_layer_infections.get(EVENT, 0),
                "Home Context": lambda model: model.last_context_counts.get(HOME, 0),
                "Class Context": lambda model: model.last_context_counts.get(CLASS, 0),
                "Campus Context": lambda model: model.last_context_counts.get(CAMPUS, 0),
                "Event Context": lambda model: model.last_context_counts.get(EVENT, 0),
                "Isolation Context": lambda model: model.last_context_counts.get("isolation", 0),
            }
        )

    @property
    def daily_new_infections(self) -> int:
        return sum(self.hourly_new_infections[-24:])

    @property
    def active_quarantines(self) -> int:
        return sum(1 for agent in self.schedule.agents if agent.is_quarantined(self.current_hour))

    def step(self) -> None:
        self.intervention_state = self.intervention_engine.evaluate(self)
        assignments = self.scheduler.build_assignments(
            self.schedule.agents,
            self.current_hour,
            self.intervention_state,
            self.random,
        )
        self.last_assignments = assignments
        self.last_context_counts = Counter(assignment.layer for assignment in assignments.values())
        for agent in self.schedule.agents:
            agent.current_context = assignments[agent.unique_id].layer

        newly_infected = self._resolve_transmissions(assignments)
        self.hourly_new_infections.append(newly_infected)

        for agent in self.schedule.agents:
            agent.progress_hour(self.intervention_state)

        self.active_infections_history.append(self.active_infections)
        self.current_hour += 1
        self.datacollector.collect(self)

        if self.current_hour >= self.config.runtime.simulation_days * 24:
            self.running = False

    def run_model(self, hours: int | None = None) -> None:
        limit = hours if hours is not None else self.config.runtime.simulation_days * 24
        while self.running and self.current_hour < limit:
            self.step()

    def trace_contacts(self, index_agent: StudentAgent) -> None:
        state = self.intervention_state
        if not state.quarantine_contacts:
            return

        quarantine_until = self.current_hour + state.quarantine_duration_hours
        household = self.campus.households[index_agent.household_id]
        for contact_id in household.member_ids:
            if contact_id == index_agent.unique_id:
                continue
            contact = self.agents_by_id[contact_id]
            if self.random.random() < contact.compliance:
                contact.quarantine(quarantine_until, reason="household_trace")

        for group_id in index_agent.class_group_ids:
            group = self.campus.class_groups[group_id]
            for contact_id in group.member_ids:
                if contact_id == index_agent.unique_id:
                    continue
                contact = self.agents_by_id[contact_id]
                if self.random.random() < contact.compliance:
                    contact.quarantine(quarantine_until, reason="class_trace")

    def _resolve_transmissions(self, assignments: dict[int, Any]) -> int:
        context_members: dict[tuple[str, str], list[StudentAgent]] = defaultdict(list)
        for agent in self.schedule.agents:
            assignment = assignments[agent.unique_id]
            context_members[(assignment.layer, assignment.group_id)].append(agent)

        new_infections = 0
        pending_exposures: list[tuple[StudentAgent, str]] = []
        for (layer, _group_id), agents in context_members.items():
            if len(agents) < 2:
                continue
            for agent in agents:
                if agent.internal_state != SUSCEPTIBLE:
                    continue
                if self._should_infect(agent, agents, layer):
                    pending_exposures.append((agent, layer))

        for agent, layer in pending_exposures:
            if agent.expose(layer):
                new_infections += 1
                self.cumulative_layer_infections[layer] += 1
        return new_infections

    def _should_infect(
        self,
        susceptible_agent: StudentAgent,
        agents_in_context: list[StudentAgent],
        layer: str,
    ) -> bool:
        contacts = [agent for agent in agents_in_context if agent.unique_id != susceptible_agent.unique_id]
        if not contacts:
            return False

        contact_limit = {
            HOME: self.config.campus.home_contact_limit,
            CLASS: self.config.campus.class_contact_limit,
            CAMPUS: self.config.campus.campus_contact_limit,
            EVENT: self.config.campus.event_contact_limit,
        }.get(layer, self.config.campus.campus_contact_limit)
        beta = {
            HOME: self.config.disease.beta_home,
            CLASS: self.config.disease.beta_class,
            CAMPUS: self.config.disease.beta_campus,
            EVENT: self.config.disease.beta_event,
        }.get(layer, self.config.disease.beta_campus)

        if layer in {CAMPUS, EVENT}:
            effective_limit = max(
                0,
                round(contact_limit * (1.0 - self.intervention_state.social_contact_reduction)),
            )
        else:
            effective_limit = contact_limit

        if effective_limit == 0:
            return False

        sampled_contacts = (
            self.random.sample(contacts, effective_limit)
            if len(contacts) > effective_limit
            else contacts
        )
        probability_not_infected = 1.0
        for contact in sampled_contacts:
            if not contact.is_infectious():
                continue
            adjusted_beta = beta * self.intervention_state.distancing_multiplier * contact.infectiousness()
            adjusted_beta = max(0.0, min(0.95, adjusted_beta))
            probability_not_infected *= 1.0 - adjusted_beta

        return self.random.random() < 1.0 - probability_not_infected
