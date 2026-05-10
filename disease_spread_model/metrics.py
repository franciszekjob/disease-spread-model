from __future__ import annotations

from dataclasses import asdict

from .disease import EXPOSED, INFECTIOUS_STATES, RECOVERED, SUSCEPTIBLE


def compartment_counts(model: "DiseaseSpreadModel") -> dict[str, int]:
    counts = {"S": 0, "E": 0, "I": 0, "Q": 0, "R": 0}
    for agent in model.schedule.agents:
        state = agent.disease_state
        if state == "Q":
            counts["Q"] += 1
        elif state == SUSCEPTIBLE:
            counts["S"] += 1
        elif state == EXPOSED:
            counts["E"] += 1
        elif state in INFECTIOUS_STATES:
            counts["I"] += 1
        elif state == RECOVERED:
            counts["R"] += 1
    return counts


def flatten_config(config: "SimulationConfig") -> dict[str, object]:
    flattened: dict[str, object] = {}
    for section_name, section in config.to_dict().items():
        if isinstance(section, dict):
            for key, value in section.items():
                flattened[f"{section_name}_{key}"] = value
        else:
            flattened[section_name] = section
    return flattened


def summarize_run(model: "DiseaseSpreadModel") -> dict[str, object]:
    peak_active = max(model.active_infections_history) if model.active_infections_history else 0
    peak_hour = (
        model.active_infections_history.index(peak_active)
        if model.active_infections_history
        else 0
    )
    total_quarantine_hours = sum(agent.total_quarantine_hours for agent in model.schedule.agents)
    return {
        "peak_active_infections": peak_active,
        "total_infected": sum(1 for agent in model.schedule.agents if agent.ever_infected),
        "day_of_peak": peak_hour / 24,
        "days_in_quarantine": total_quarantine_hours / 24,
    }
