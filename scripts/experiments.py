#!/usr/bin/env python3
"""Run the full experiment suite for the report and emit PDF figures + a summary CSV.

Experiments (all stochastic ABM runs of the AGH campus model):
  E1  baseline           single representative run (SEIR, daily incidence, by setting)
  E2  rho_online sweep    fraction of lectures moved online
  E3  distancing sweep    social_distancing_factor (β multiplier, lectures + Miasteczko)
  E4  curfew sweep        miasteczko_curfew_factor (Thursday surge attendance)
  E5  heatmap             attack rate over rho_online x distancing grid

Outputs land in report/images/ (PDF, vector — ready for LaTeX / Overleaf) plus
report/images/experiments_summary.csv with per-scenario metrics.

Usage:
  uv run python scripts/experiments.py            # full suite (~30 min)
  uv run python scripts/experiments.py --quick     # smoke test (~1 min)
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from disease_spread_model.config import flu_like, with_overrides
from disease_spread_model.metrics import daily_aggregate_hourly, summarize_incidence
from disease_spread_model.model import AGHModel

OUT_DIR = Path("report/images")
SEED0 = 100
SEED_STRIDE = 9973  # large prime, same convention as scripts/sweep.py
# Initial exposed seeds. The flu_like default (5) leaves outbreaks prone to early
# stochastic extinction, which buries the intervention signal in replicate noise.
# Seeding 50 lets the epidemic reliably establish without touching the calibrated
# disease parameters (beta_base_hourly, R0 in Table~\ref{tab:params} stay valid).
N_SEED = 50


def run_once(*, days: int, seed: int, **overrides) -> AGHModel:
    """Run a single replicate and return the finished model for metric extraction."""
    hours = days * 24
    overrides.setdefault("n_seed_exposed", N_SEED)
    cfg = with_overrides(flu_like(), horizon_hours=hours, rng_seed=seed, **overrides)
    m = AGHModel(config=cfg)
    for _ in range(hours):
        m.step()
    return m


def _population(m: AGHModel) -> int:
    return m.cfg.n_residents + m.cfg.n_commuters


def attack_rate_of(m: AGHModel) -> float:
    """Cumulative attack rate = fraction of the population ever infected.

    Uses 1 - S_final/N so that agents still in E/I at the horizon count as infected
    (final R alone undercounts on short horizons)."""
    s_final = m.datacollector.model_vars["S"][-1]
    return 1.0 - s_final / _population(m)


def daily_incidence(m: AGHModel) -> list[float]:
    ni = m.datacollector.model_vars["new_infections"][1:]
    return daily_aggregate_hourly(ni, 24)


# --------------------------------------------------------------------------- #
# Sweep core
# --------------------------------------------------------------------------- #
def sweep_param(param_name: str, values, *, reps: int, days: int):
    """Run a 1-D parameter sweep with replicates.

    Returns dict: value -> {"curves": (reps, days) array of daily incidence,
                            "attack": list[float] attack rate per replicate}.
    """
    results = {}
    for v in values:
        curves, attack = [], []
        for r in range(reps):
            m = run_once(days=days, seed=SEED0 + r * SEED_STRIDE, **{param_name: v})
            curves.append(daily_incidence(m))
            attack.append(attack_rate_of(m))
        results[v] = {"curves": np.array(curves), "attack": attack}
    return results


# --------------------------------------------------------------------------- #
# E1 baseline
# --------------------------------------------------------------------------- #
def fig_baseline(days: int, summary_rows: list) -> None:
    m = run_once(days=days, seed=42)
    mv = m.datacollector.model_vars

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))

    # (a) SEIR compartments
    ax = axes[0]
    hours = np.arange(len(mv["S"]))
    for key, color in [("S", "tab:blue"), ("E", "tab:orange"), ("Ia", "tab:red"),
                       ("Is", "tab:purple"), ("R", "tab:green")]:
        ax.plot(hours / 24, mv[key], label=key, color=color)
    ax.set_xlabel("Day")
    ax.set_ylabel("Agents")
    ax.set_title("(a) Compartments")
    ax.legend(fontsize=8, loc="center right")

    # (b) daily new infections
    ax = axes[1]
    di = daily_incidence(m)
    ax.bar(np.arange(len(di)), di, color="#e15759")
    ax.set_xlabel("Day")
    ax.set_ylabel("New infections")
    ax.set_title("(b) Daily incidence")

    # (c) infections by setting
    ax = axes[2]
    kinds = m.infections_by_kind
    labels = list(kinds.keys())
    vals = [kinds[k] for k in labels]
    order = np.argsort(vals)
    ax.barh([labels[i] for i in order], [vals[i] for i in order], color="#4e79a7")
    ax.set_xlabel("Transmissions")
    ax.set_title("(c) Infections by setting")

    fig.suptitle("Baseline scenario (no interventions)", fontweight="bold")
    fig.tight_layout()
    _save(fig, "exp_baseline.pdf")

    s = summarize_incidence(m.datacollector.model_vars["new_infections"][1:])
    summary_rows.append({
        "scenario": "baseline",
        "param": "-", "value": "-",
        "peak_daily_incidence": round(s["peak_daily_incidence"], 1),
        "peak_day": s["peak_day"],
        "attack_rate": round(attack_rate_of(m), 4),
    })


# --------------------------------------------------------------------------- #
# E2/E3/E4 sweep figures
# --------------------------------------------------------------------------- #
def fig_sweep(param: str, values, *, label: str, fname: str, scenario: str,
              reps: int, days: int, summary_rows: list, invert_x: bool = False) -> None:
    res = sweep_param(param, values, reps=reps, days=days)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.5))

    # left: mean daily incidence curves with 10-90% band
    for v in values:
        arr = res[v]["curves"]
        mean = arr.mean(axis=0)
        lo = np.percentile(arr, 10, axis=0)
        hi = np.percentile(arr, 90, axis=0)
        x = np.arange(len(mean))
        line, = ax1.plot(x, mean, label=f"{label}={v}")
        ax1.fill_between(x, lo, hi, alpha=0.15, color=line.get_color())
    ax1.set_xlabel("Day")
    ax1.set_ylabel("Daily new infections")
    ax1.set_title("Epidemic curves (mean, 10–90% band)")
    ax1.legend(fontsize=8, loc="upper right")

    # right: attack rate vs parameter value (mean + min/max whiskers)
    xs = list(values)
    means = [float(np.mean(res[v]["attack"])) for v in values]
    los = [float(np.min(res[v]["attack"])) for v in values]
    his = [float(np.max(res[v]["attack"])) for v in values]
    yerr = [np.array(means) - np.array(los), np.array(his) - np.array(means)]
    ax2.errorbar(xs, means, yerr=yerr, marker="o", capsize=4, color="#e15759")
    ax2.set_xlabel(label)
    ax2.set_ylabel("Attack rate (ever infected)")
    ax2.set_title("Final attack rate vs " + label)
    ax2.grid(True, alpha=0.3)
    # For levers where stronger intervention = smaller value (δ, τ), flip the axis
    # so every sweep reads left→right as "no intervention → strongest" and the
    # attack-rate line descends, consistent with the ρ_online panel.
    if invert_x:
        ax2.invert_xaxis()

    fig.suptitle(scenario, fontweight="bold")
    fig.tight_layout()
    _save(fig, fname)

    for v in values:
        mean_curve = res[v]["curves"].mean(axis=0)
        peak = float(np.max(mean_curve)) if mean_curve.size else 0.0
        peak_day = int(np.argmax(mean_curve)) if mean_curve.size else 0
        summary_rows.append({
            "scenario": scenario,
            "param": param, "value": v,
            "peak_daily_incidence": round(peak, 1),
            "peak_day": peak_day,
            "attack_rate": round(float(np.mean(res[v]["attack"])), 4),
        })


# --------------------------------------------------------------------------- #
# E5 heatmap
# --------------------------------------------------------------------------- #
def fig_heatmap(rhos, deltas, *, reps: int, days: int, summary_rows: list) -> None:
    grid = np.zeros((len(deltas), len(rhos)))
    for i, d in enumerate(deltas):
        for j, rho in enumerate(rhos):
            ar = []
            for r in range(reps):
                m = run_once(days=days, seed=SEED0 + r * SEED_STRIDE,
                             rho_online=rho, social_distancing_factor=d)
                ar.append(attack_rate_of(m))
            grid[i, j] = float(np.mean(ar))
            summary_rows.append({
                "scenario": "heatmap rho x delta",
                "param": f"rho={rho},delta={d}", "value": "-",
                "peak_daily_incidence": "-", "peak_day": "-",
                "attack_rate": round(grid[i, j], 4),
            })

    fig, ax = plt.subplots(figsize=(7, 5.5))
    im = ax.imshow(grid, origin="lower", aspect="auto", cmap="Reds",
                   vmin=0.0, vmax=max(0.01, grid.max()))
    ax.set_xticks(range(len(rhos)), [str(r) for r in rhos])
    ax.set_yticks(range(len(deltas)), [str(d) for d in deltas])
    ax.set_xlabel("ρ_online (fraction of lectures online)")
    ax.set_ylabel("δ social-distancing factor")
    ax.set_title("Attack rate over interventions", fontweight="bold")
    for i in range(len(deltas)):
        for j in range(len(rhos)):
            val = grid[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                    color="white" if val > grid.max() * 0.6 else "black", fontsize=9)
    fig.colorbar(im, ax=ax, label="Attack rate")
    fig.tight_layout()
    _save(fig, "exp_heatmap_rho_delta.pdf")


# --------------------------------------------------------------------------- #
def _save(fig, fname: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / fname
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print("Wrote", path)


def write_summary(rows: list) -> None:
    path = OUT_DIR / "experiments_summary.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["scenario", "param", "value",
                                          "peak_daily_incidence", "peak_day", "attack_rate"])
        w.writeheader()
        w.writerows(rows)
    print("Wrote", path)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--reps", type=int, default=6, help="replicates per sweep point")
    p.add_argument("--days", type=int, default=60, help="horizon for sweeps (days)")
    p.add_argument("--baseline-days", type=int, default=100)
    p.add_argument("--heatmap-reps", type=int, default=4)
    p.add_argument("--quick", action="store_true",
                   help="fast smoke test: few days/reps, coarse grids")
    args = p.parse_args()

    if args.quick:
        args.reps, args.days, args.baseline_days, args.heatmap_reps = 2, 15, 20, 2
        rhos = [0.0, 0.5, 1.0]
        deltas = [1.0, 0.5]
    else:
        rhos = [0.0, 0.25, 0.5, 0.75, 1.0]
        deltas = [1.0, 0.8, 0.6, 0.4, 0.2]

    taus = [1.0, 0.75, 0.5, 0.25, 0.0] if not args.quick else [1.0, 0.5, 0.0]

    t0 = time.time()
    summary_rows: list = []

    # CSV is rewritten after every experiment so an interrupted run keeps its progress.
    fig_baseline(args.baseline_days, summary_rows)
    write_summary(summary_rows)
    fig_sweep("rho_online", rhos, label="ρ_online", fname="exp_rho_online.pdf",
              scenario="Online lectures (ρ_online)", reps=args.reps, days=args.days,
              summary_rows=summary_rows)
    write_summary(summary_rows)
    fig_sweep("social_distancing_factor", deltas, label="δ",
              fname="exp_distancing.pdf", scenario="Social distancing (δ)",
              reps=args.reps, days=args.days, summary_rows=summary_rows, invert_x=True)
    write_summary(summary_rows)
    fig_sweep("miasteczko_curfew_factor", taus, label="τ", fname="exp_curfew.pdf",
              scenario="Thursday curfew (τ)", reps=args.reps, days=args.days,
              summary_rows=summary_rows, invert_x=True)
    write_summary(summary_rows)
    fig_heatmap(rhos, deltas, reps=args.heatmap_reps, days=args.days,
                summary_rows=summary_rows)
    write_summary(summary_rows)
    print(f"\nDone in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
