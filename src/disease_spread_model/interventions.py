"""Intervention helpers: distancing, quarantine triggers."""

from __future__ import annotations

from disease_spread_model.agent import StudentAgent
from disease_spread_model.config import SimConfig
from disease_spread_model.disease import HealthState


def effective_beta(
    base_beta: float,
    *,
    kind: str,
    cfg: SimConfig,
) -> float:
    """Apply social distancing to lecture + Miasteczko buckets only."""
    if kind in ("lecture", "miasteczko_normal", "miasteczko_thursday"):
        return base_beta * cfg.social_distancing_factor
    return base_beta


def roll_lecture_online(rng, rho_online: float) -> bool:
    return rng.random() < rho_online


def start_self_quarantine(agent: StudentAgent, cfg: SimConfig, rng) -> None:
    if agent.health != HealthState.Is:
        return
    if rng.random() >= cfg.self_quarantine_compliance:
        return
    hours = cfg.self_quarantine_days * 24
    agent.quarantine_remaining = max(agent.quarantine_remaining, hours)


def start_squad_quarantine(
    squad_mates: list[StudentAgent],
    cfg: SimConfig,
    rng,
) -> None:
    if not cfg.squad_quarantine_enabled:
        return
    hours = cfg.self_quarantine_days * 24
    for a in squad_mates:
        if rng.random() < cfg.squad_quarantine_compliance:
            a.quarantine_remaining = max(a.quarantine_remaining, hours)
