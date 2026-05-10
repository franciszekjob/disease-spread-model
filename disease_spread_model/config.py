from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class PopulationConfig:
    size: int = 2_000
    dorm_resident_share: float = 0.45
    initial_exposed: int = 8
    initial_infectious: int = 4
    off_campus_household_size: int = 2
    mean_sociability: float = 0.55
    mean_compliance: float = 0.7
    compliance_stddev: float = 0.15


@dataclass(slots=True)
class DiseaseParams:
    beta_home: float = 0.08
    beta_class: float = 0.05
    beta_campus: float = 0.03
    beta_event: float = 0.07
    incubation_hours_min: int = 36
    incubation_hours_max: int = 96
    infectious_hours_min: int = 96
    infectious_hours_max: int = 168
    asymptomatic_share: float = 0.35
    asymptomatic_infectiousness: float = 0.65
    symptomatic_quarantine_delay_hours: int = 6


@dataclass(slots=True)
class CampusConfig:
    class_group_count: int = 80
    class_group_size: int = 30
    dorm_group_size: int = 6
    home_contact_limit: int = 5
    class_contact_limit: int = 8
    campus_contact_limit: int = 10
    event_contact_limit: int = 18
    thursday_event_capacity: int = 300
    students_csv: str | None = None
    class_groups_csv: str | None = None
    dorms_csv: str | None = None
    events_csv: str | None = None


@dataclass(slots=True)
class ScheduleTemplate:
    class_sessions_per_group: int = 2
    class_session_duration_hours: int = 2
    weekday_campus_start_hour: int = 8
    weekday_campus_end_hour: int = 18
    weekday_social_start_hour: int = 18
    weekday_social_end_hour: int = 22
    weekend_social_start_hour: int = 12
    weekend_social_end_hour: int = 23
    home_start_hour: int = 22
    home_end_hour: int = 7
    thursday_event_weekday: int = 3
    thursday_event_start_hour: int = 19
    thursday_event_duration_hours: int = 4


@dataclass(slots=True)
class InterventionPolicy:
    start_day: int | None = None
    active_infection_threshold: int | None = None
    prevalence_threshold: float | None = None
    isolate_symptomatic: bool = False
    quarantine_contacts: bool = False
    quarantine_duration_hours: int = 120
    cancel_events: bool = False
    event_capacity_multiplier: float = 1.0
    remote_learning_share: float = 0.0
    distancing_multiplier: float = 1.0
    social_contact_reduction: float = 0.0
    tracing_lookback_days: int = 3


@dataclass(slots=True)
class RuntimeConfig:
    simulation_days: int = 90
    random_seed: int = 42


@dataclass(slots=True)
class OutputConfig:
    batch_output_csv: str = "outputs/batch_results.csv"


@dataclass(slots=True)
class BatchExperimentSpec:
    repetitions: int = 16
    seed_stride: int = 1
    output_csv: str = "outputs/batch_results.csv"


@dataclass(slots=True)
class SimulationConfig:
    scenario_name: str = "baseline"
    population: PopulationConfig = field(default_factory=PopulationConfig)
    campus: CampusConfig = field(default_factory=CampusConfig)
    disease: DiseaseParams = field(default_factory=DiseaseParams)
    schedule: ScheduleTemplate = field(default_factory=ScheduleTemplate)
    interventions: InterventionPolicy = field(default_factory=InterventionPolicy)
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    output: OutputConfig = field(default_factory=OutputConfig)

    def clone(self) -> "SimulationConfig":
        return SimulationConfig.from_dict(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "SimulationConfig":
        data = deepcopy(raw)
        return cls(
            scenario_name=data.get("scenario_name", "baseline"),
            population=PopulationConfig(**data.get("population", {})),
            campus=CampusConfig(**data.get("campus", {})),
            disease=DiseaseParams(**data.get("disease", {})),
            schedule=ScheduleTemplate(**data.get("schedule", {})),
            interventions=InterventionPolicy(**data.get("interventions", {})),
            runtime=RuntimeConfig(**data.get("runtime", {})),
            output=OutputConfig(**data.get("output", {})),
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> "SimulationConfig":
        loaded = yaml.safe_load(Path(path).read_text()) or {}
        if "simulation" in loaded:
            loaded = loaded["simulation"]
        return cls.from_dict(loaded)


def load_batch_spec(path: str | Path) -> BatchExperimentSpec:
    loaded = yaml.safe_load(Path(path).read_text()) or {}
    return BatchExperimentSpec(**loaded.get("batch", {}))


def build_config_with_overrides(
    base_config: SimulationConfig | None = None,
    **overrides: Any,
) -> SimulationConfig:
    config = (base_config or SimulationConfig()).clone()

    if "random_seed" in overrides and overrides["random_seed"] is not None:
        config.runtime.random_seed = int(overrides["random_seed"])
    if "simulation_days" in overrides and overrides["simulation_days"] is not None:
        config.runtime.simulation_days = int(overrides["simulation_days"])

    mapping: dict[str, tuple[str, str]] = {
        "population_size": ("population", "size"),
        "dorm_resident_share": ("population", "dorm_resident_share"),
        "mean_sociability": ("population", "mean_sociability"),
        "mean_compliance": ("population", "mean_compliance"),
        "initial_exposed": ("population", "initial_exposed"),
        "initial_infectious": ("population", "initial_infectious"),
        "class_group_count": ("campus", "class_group_count"),
        "class_group_size": ("campus", "class_group_size"),
        "beta_home": ("disease", "beta_home"),
        "beta_class": ("disease", "beta_class"),
        "beta_campus": ("disease", "beta_campus"),
        "beta_event": ("disease", "beta_event"),
        "incubation_hours_min": ("disease", "incubation_hours_min"),
        "incubation_hours_max": ("disease", "incubation_hours_max"),
        "infectious_hours_min": ("disease", "infectious_hours_min"),
        "infectious_hours_max": ("disease", "infectious_hours_max"),
        "asymptomatic_share": ("disease", "asymptomatic_share"),
        "isolate_symptomatic": ("interventions", "isolate_symptomatic"),
        "quarantine_contacts": ("interventions", "quarantine_contacts"),
        "cancel_events": ("interventions", "cancel_events"),
        "remote_learning_share": ("interventions", "remote_learning_share"),
        "distancing_multiplier": ("interventions", "distancing_multiplier"),
        "social_contact_reduction": ("interventions", "social_contact_reduction"),
        "event_capacity_multiplier": ("interventions", "event_capacity_multiplier"),
        "start_day": ("interventions", "start_day"),
        "active_infection_threshold": ("interventions", "active_infection_threshold"),
        "prevalence_threshold": ("interventions", "prevalence_threshold"),
    }

    for key, value in overrides.items():
        if key not in mapping or value is None:
            continue
        section_name, field_name = mapping[key]
        section = getattr(config, section_name)
        setattr(section, field_name, value)

    return config
