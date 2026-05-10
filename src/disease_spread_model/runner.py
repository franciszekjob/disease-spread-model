"""Run a single simulation, save CSV plots, optional geo frames."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from disease_spread_model.config import flu_like, with_overrides
from disease_spread_model.geo_viz import save_geo_animation
from disease_spread_model.metrics import daily_aggregate_hourly, summarize_incidence
from disease_spread_model.model import AGHModel

_INFECTION_KIND_PRETTY: dict[str, str] = {
    "squad": "Dorm squad (overnight)",
    "floor": "Dorm floor (daytime)",
    "lecture": "Lecture (in-person)",
    "miasteczko_normal": "Miasteczko (evening)",
    "miasteczko_thursday": "Miasteczko (Thu night surge)",
}


def run_model(cfg) -> AGHModel:  # noqa: ANN001
    m = AGHModel(config=cfg)
    for _ in range(cfg.horizon_hours):
        m.step()
    return m


def export_series_csv(model: AGHModel, path: Path) -> None:
    dc = model.datacollector
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = ["S", "E", "Ia", "Is", "R", "quarantined", "new_infections"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["step", "hour"] + keys)
        n = len(dc.model_vars["S"])
        for i in range(n):
            row = [i, i] + [dc.model_vars[k][i] for k in keys]
            w.writerow(row)


def plot_seir(path: Path, model: AGHModel) -> None:
    import matplotlib.pyplot as plt

    dc = model.datacollector
    steps = list(range(len(dc.model_vars["S"])))
    fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(10, 7), sharex=True, gridspec_kw={"height_ratios": [1, 1]})
    ax_top.plot(steps, dc.model_vars["S"], label="S", color="#4e79a7")
    ax_top.plot(steps, dc.model_vars["R"], label="R", color="#59a14f")
    ax_top.set_ylabel("S / R")
    ax_top.legend(loc="center right", fontsize=8)
    ax_top.set_title("SEIR + asymptomatic (hourly)")

    ax_bot.plot(steps, dc.model_vars["E"], label="E", color="#f28e2b")
    ax_bot.plot(steps, dc.model_vars["Ia"], label="Ia", color="#e15759")
    ax_bot.plot(steps, dc.model_vars["Is"], label="Is", color="#b07aa1")
    ax_bot.plot(steps, dc.model_vars["I_total"], label="I total", color="#ff6b6b", linestyle=":")
    ax_bot.plot(steps, dc.model_vars["quarantined"], label="Quarantined", color="#888888", linestyle="--")
    ax_bot.set_xlabel("Hour")
    ax_bot.set_ylabel("E / I / Q")
    ax_bot.legend(loc="center right", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_daily_incidence(path: Path, model: AGHModel) -> None:
    import matplotlib.pyplot as plt

    ni = model.datacollector.model_vars["new_infections"][1:]  # skip t=0 init row
    daily = daily_aggregate_hourly(ni, 24)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(range(len(daily)), daily, color="#4e79a7", edgecolor="k", linewidth=0.2)
    ax.set_xlabel("Day")
    ax.set_ylabel("New infections")
    ax.set_title("Daily incidence")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_infections_by_setting(path: Path, model: AGHModel) -> None:
    import matplotlib.pyplot as plt

    items = sorted(model.infections_by_kind.items(), key=lambda x: -x[1])
    labels = [_INFECTION_KIND_PRETTY.get(k, k) for k, _ in items]
    vals = [v for _, v in items]
    fig, ax = plt.subplots(figsize=(9, 4))
    bars = ax.barh(labels[::-1], vals[::-1], color="#76b7b2", edgecolor="k", linewidth=0.2)
    ax.set_xlabel("Transmission events (new E per hourly mixing bucket)")
    ax.set_title("Infections by setting")
    for bar, v in zip(bars, vals[::-1], strict=True):
        if v > 0:
            ax.text(bar.get_width() + max(vals, default=1) * 0.01, bar.get_y() + bar.get_height() / 2, str(v), va="center", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser(description="Run AGH disease spread simulation.")
    p.add_argument("--hours", type=int, default=None, help="horizon hours (default: from config)")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--beta", type=float, default=None, help="override beta_base_hourly")
    p.add_argument("--out-dir", type=Path, default=Path("figures"))
    p.add_argument("--geo", action="store_true", help="write geo PNG frames + GIF")
    args = p.parse_args()

    cfg = flu_like()
    if args.hours is not None:
        cfg = with_overrides(cfg, horizon_hours=args.hours)
    if args.seed is not None:
        cfg = with_overrides(cfg, rng_seed=args.seed)
    if args.beta is not None:
        cfg = with_overrides(cfg, beta_base_hourly=args.beta)
    if args.geo:
        cfg = with_overrides(cfg, record_geo_snapshots=True)

    m = run_model(cfg)
    out = args.out_dir
    export_series_csv(m, out / "timeseries.csv")
    plot_seir(out / "seir_hourly.png", m)
    plot_daily_incidence(out / "daily_incidence.png", m)
    plot_infections_by_setting(out / "infections_by_setting.png", m)
    stats = summarize_incidence(m.datacollector.model_vars["new_infections"][1:])
    print("Summary:", stats)
    print("Infections by setting:", dict(m.infections_by_kind))
    if args.geo:
        save_geo_animation(
            m.campus,
            m.geo_snapshots,
            out / "geo_frames",
            gif_path=out / "campus_spread.gif",
            frame_labels=m.geo_snapshot_labels,
        )


if __name__ == "__main__":
    main()
