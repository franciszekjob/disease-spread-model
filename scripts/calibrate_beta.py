#!/usr/bin/env python3
"""Search for ``beta_base_hourly`` so a single-index outbreak proxy matches ``SimConfig.target_r0``.

The model is heterogeneous (schedules, buckets), so this is a *proxy*, not a closed-form R0:
for each candidate β we run small stochastic replicates with ``n_seed_exposed=0``, force one
symptomatic index case, simulate a fixed horizon, and measure the mean number of additional
agents ever infected (N - S_final - 1). We binary-search β so this mean is close to
``--target`` (default: ``target_r0`` from the preset config).

Example::

    uv run python scripts/calibrate_beta.py --target 1.8 --replicates 12
"""

from __future__ import annotations

import argparse

from disease_spread_model.config import flu_like, with_overrides
from disease_spread_model.disease import HealthState
from disease_spread_model.model import AGHModel


def _final_extra_infected(m: AGHModel) -> int:
    s, *_rest = m._counts()
    n = m.cfg.n_residents + m.cfg.n_commuters
    return n - s - 1  # exclude the single seeded infectious index


def run_proxy(*, beta: float, seed0: int, replicates: int, horizon_hours: int) -> float:
    """Mean (over replicates) additional agents infected vs one index case."""
    totals: list[float] = []
    for r in range(replicates):
        cfg = with_overrides(
            flu_like(),
            beta_base_hourly=beta,
            rng_seed=seed0 + r * 9973,
            horizon_hours=horizon_hours,
            n_seed_exposed=0,
            # Smaller pop for fast calibration; students_per_class=100 ⇒ 40 cohorts for 4000 agents.
            n_residents=2_800,
            n_commuters=1_200,
            students_per_class=100,
        )
        m = AGHModel(config=cfg)
        index = m.agents_list[0]
        index.health = HealthState.Is
        index.state_tick = 0
        index.infectious_hours_total = cfg.infectious_hours_max
        index.will_be_asymptomatic = False
        for _ in range(cfg.horizon_hours):
            m.step()
        totals.append(float(_final_extra_infected(m)))
    return sum(totals) / len(totals)


def main() -> None:
    p = argparse.ArgumentParser(description="Calibrate beta_base_hourly vs target_r0 proxy.")
    p.add_argument(
        "--target",
        type=float,
        default=None,
        help="target mean extra infected (default: flu_like().target_r0)",
    )
    p.add_argument("--replicates", type=int, default=10)
    p.add_argument("--horizon-hours", type=int, default=30 * 24)
    p.add_argument("--seed0", type=int, default=100)
    p.add_argument("--lo", type=float, default=0.02, help="min beta search")
    p.add_argument("--hi", type=float, default=0.9, help="max beta search")
    p.add_argument("--iters", type=int, default=14)
    args = p.parse_args()

    target = float(args.target if args.target is not None else flu_like().target_r0)
    lo, hi = float(args.lo), float(args.hi)

    for _ in range(args.iters):
        mid = 0.5 * (lo + hi)
        m_mid = run_proxy(
            beta=mid,
            seed0=args.seed0,
            replicates=args.replicates,
            horizon_hours=args.horizon_hours,
        )
        if m_mid < target:
            lo = mid
        else:
            hi = mid

    beta_star = 0.5 * (lo + hi)
    m_star = run_proxy(
        beta=beta_star,
        seed0=args.seed0 + 1,
        replicates=max(6, args.replicates),
        horizon_hours=args.horizon_hours,
    )

    print(
        f"Target proxy (mean extra infected): {target:.3f}\n"
        f"Suggested beta_base_hourly: {beta_star:.4f}\n"
        f"Verified mean proxy at suggested beta: {m_star:.3f}\n"
        "(Use with full `SimConfig` via `--beta` on `agh-sim` or dashboard; "
        "re-check with your real population size and horizon.)"
    )


if __name__ == "__main__":
    main()
