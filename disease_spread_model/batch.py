from __future__ import annotations

import csv
from pathlib import Path

from .config import BatchExperimentSpec, SimulationConfig, load_batch_spec
from .metrics import flatten_config, summarize_run
from .model import DiseaseSpreadModel


def run_batch_experiment(
    scenario_path: str | Path,
    repetitions: int | None = None,
    output_csv: str | Path | None = None,
) -> tuple[list[dict[str, object]], dict[str, float]]:
    config = SimulationConfig.from_yaml(scenario_path)
    batch_spec = load_batch_spec(scenario_path)
    if repetitions is not None:
        batch_spec.repetitions = repetitions
    if output_csv is not None:
        batch_spec.output_csv = str(output_csv)

    rows: list[dict[str, object]] = []
    base_seed = config.runtime.random_seed

    for run_index in range(batch_spec.repetitions):
        run_config = config.clone()
        run_config.runtime.random_seed = base_seed + run_index * batch_spec.seed_stride
        model = DiseaseSpreadModel(run_config)
        model.run_model()

        row = {
            "scenario_name": run_config.scenario_name,
            "run_index": run_index,
            "random_seed": run_config.runtime.random_seed,
            **flatten_config(run_config),
            **summarize_run(model),
        }
        rows.append(row)

    output_path = Path(batch_spec.output_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = _aggregate_summary(rows)
    return rows, summary


def _aggregate_summary(rows: list[dict[str, object]]) -> dict[str, float]:
    summary: dict[str, float] = {}
    for key in [
        "peak_active_infections",
        "total_infected",
        "day_of_peak",
        "days_in_quarantine",
    ]:
        values = [float(row[key]) for row in rows]
        summary[f"mean_{key}"] = sum(values) / len(values)
    return summary
