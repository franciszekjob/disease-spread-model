"""Simulation configuration — single frozen `SimConfig` and preset builders."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SimConfig:
    # --- Population ---
    n_residents: int = 4_900
    n_commuters: int = 2_100
    # Target cohort/lecture-bucket occupancy; drives ``resolved_n_cohorts`` (+ quota split in population).
    students_per_class: int = 25

    # --- Dorms (derived capacity = n_dorms * floors_per_dorm * squads_per_floor * 4) ---
    n_dorms: int = 20
    floors_per_dorm: int = 10
    squads_per_floor: int = 7  # 10 * 7 * 4 = 280 per dorm max; partial fill for 4900 total

    # --- Disease (SEIR + asymptomatic) — durations in HOURS ---
    latent_hours_min: int = 24
    latent_hours_max: int = 48
    infectious_hours_min: int = 96
    infectious_hours_max: int = 144
    asymptomatic_fraction: float = 0.30
    # Calibration target for ``scripts/calibrate_beta.py`` (not applied automatically).
    target_r0: float = 1.8
    # Relative hourly infectiousness of Ia vs Is (1.0 = same as symptomatic).
    beta_asymptomatic_factor: float = 0.5

    # Per-setting multiplier on base transmission rate β₀ (well-mixed hourly).
    beta_mult_squad: float = 1.0
    beta_mult_floor: float = 0.25
    beta_mult_lecture: float = 0.15
    beta_mult_miasteczko_normal: float = 0.10
    beta_mult_miasteczko_thursday: float = 0.20

    # Absolute scale (calibrated for visible campus outbreaks; tune with `--beta`).
    beta_base_hourly: float = 0.42

    # --- Weekly lecture hours per cohort ---
    lecture_hours_per_week: int = 20

    # --- Schedule / social (fractions in [0, 1]) ---
    miasteczko_evening_frac_resident: float = 0.15
    miasteczko_evening_frac_commuter: float = 0.05
    miasteczko_thursday_frac_resident: float = 0.60
    miasteczko_thursday_frac_commuter: float = 0.25

    # --- Interventions ---
    rho_online: float = 0.0  # P(in-person lecture cancelled → online)
    social_distancing_factor: float = 1.0  # multiply β at lecture + Miasteczko only
    miasteczko_curfew_factor: float = 1.0  # scales attendance during Thursday surge

    self_quarantine_compliance: float = 0.75
    self_quarantine_days: int = 5
    squad_quarantine_enabled: bool = True
    squad_quarantine_compliance: float = 0.85

    # --- Run ---
    horizon_hours: int = 100 * 24
    n_seed_exposed: int = 5
    rng_seed: int = 42
    record_geo_snapshots: bool = False
    # Local clock hours (0–23) at which to record one map frame when ``record_geo_snapshots``.
    geo_snapshot_hours: tuple[int, ...] = (12,)

    # --- Outputs ---
    figures_dir: str = "figures"


def cohort_quota_lists(cfg: SimConfig, n_cohorts: int) -> tuple[list[int], list[int]]:
    """Residents and commuters per cohort index (extra residents: low IDs; extra commuters: high IDs)."""
    nr, nc = cfg.n_residents, cfg.n_commuters
    r_b, r_x = divmod(nr, n_cohorts)
    c_b, c_x = divmod(nc, n_cohorts)
    rs = [r_b + (1 if i < r_x else 0) for i in range(n_cohorts)]
    cs = [c_b + (1 if i >= n_cohorts - c_x else 0) for i in range(n_cohorts)]
    return rs, cs


def resolved_n_cohorts(cfg: SimConfig) -> int:
    """Cohort count: at least ceil(pop / students_per_class); bump if quotas would overlap or exceed cap."""
    total = cfg.n_residents + cfg.n_commuters
    n = max(1, math.ceil(total / cfg.students_per_class))
    cap = cfg.students_per_class
    # Increment `n` until remainder tails stay disjoint (`r_x + c_x <= n`) and cohort totals ≤ cap.
    while True:
        rs, cs = cohort_quota_lists(cfg, n)
        _, r_x = divmod(cfg.n_residents, n)
        _, c_x = divmod(cfg.n_commuters, n)
        if sum(rs) != cfg.n_residents or sum(cs) != cfg.n_commuters:
            n += 1
            continue
        if r_x + c_x > n:
            n += 1
            continue
        if max(r + c for r, c in zip(rs, cs)) > cap:
            n += 1
            continue
        return n


def flu_like() -> SimConfig:
    """Flu-like preset: ~1–2 d latent, ~4–6 d infectious, ~30% asymptomatic, R₀ ≈ 1.8."""
    return SimConfig()


def with_overrides(base: SimConfig, **kwargs) -> SimConfig:
    """Return a copy of `base` with fields replaced (dataclass replace)."""
    from dataclasses import replace

    return replace(base, **kwargs)
