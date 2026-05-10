"""DataCollector reporters and run summary helpers."""

from __future__ import annotations

from mesa.datacollection import DataCollector


def build_datacollector() -> DataCollector:
    return DataCollector(
        model_reporters={
            "S": lambda m: m._metrics_S,
            "E": lambda m: m._metrics_E,
            "Ia": lambda m: m._metrics_Ia,
            "Is": lambda m: m._metrics_Is,
            "I_total": lambda m: m._metrics_I_total,
            "R": lambda m: m._metrics_R,
            "quarantined": lambda m: m._metrics_q,
            "new_infections": lambda m: m._metrics_new_inf,
        }
    )


def daily_aggregate_hourly(series: list, hours_per_day: int = 24) -> list[float]:
    out: list[float] = []
    for i in range(0, len(series), hours_per_day):
        chunk = series[i : i + hours_per_day]
        out.append(float(sum(chunk)))
    return out


def summarize_incidence(new_inf_hourly: list[int], hours_per_day: int = 24) -> dict:
    daily = daily_aggregate_hourly(new_inf_hourly, hours_per_day)
    peak = max(daily) if daily else 0.0
    peak_day = int(daily.index(peak)) if daily else 0
    total_inf = int(sum(new_inf_hourly))
    return {
        "peak_daily_incidence": peak,
        "peak_day": peak_day,
        "total_infections_recorded": total_inf,
    }


def attack_rate(final_R: int, pop: int) -> float:
    return final_R / pop if pop else 0.0
