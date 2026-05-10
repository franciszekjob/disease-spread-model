#!/usr/bin/env python3
"""Sweep rho_online (or another knob) with replicates; plot mean daily incidence + band."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from disease_spread_model.config import flu_like, with_overrides
from disease_spread_model.metrics import daily_aggregate_hourly
from disease_spread_model.model import AGHModel


def one_run(*, rho: float, seed: int, hours: int) -> list[float]:
    cfg = with_overrides(flu_like(), rho_online=rho, rng_seed=seed, horizon_hours=hours)
    m = AGHModel(config=cfg)
    for _ in range(hours):
        m.step()
    ni = m.datacollector.model_vars["new_infections"][1:]
    return daily_aggregate_hourly(ni, 24)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("figures/sweep_rho_online.png"))
    p.add_argument("--hours", type=int, default=45 * 24)
    p.add_argument("--replicates", type=int, default=5)
    p.add_argument("--seed0", type=int, default=100)
    args = p.parse_args()

    rhos = [0.0, 0.25, 0.5, 0.75, 1.0]
    days = args.hours // 24
    fig, ax = plt.subplots(figsize=(10, 5))

    for rho in rhos:
        curves = []
        for r in range(args.replicates):
            curves.append(one_run(rho=rho, seed=args.seed0 + r * 9973, hours=args.hours))
        arr = np.array(curves)
        mean = arr.mean(axis=0)
        lo = np.percentile(arr, 10, axis=0)
        hi = np.percentile(arr, 90, axis=0)
        x = np.arange(len(mean))
        ax.fill_between(x, lo, hi, alpha=0.15)
        ax.plot(x, mean, label=f"ρ_online={rho}")

    ax.set_xlabel("Day")
    ax.set_ylabel("Daily new infections")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Online lecture fraction sweep (10–90% band across replicates)")
    fig.tight_layout()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    plt.close(fig)
    print("Wrote", args.out)


if __name__ == "__main__":
    main()
