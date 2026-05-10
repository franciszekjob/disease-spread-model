"""Create agents: residents (squad assignments) + commuters, cohorts of 70."""

from __future__ import annotations

from disease_spread_model.agent import StudentAgent
from disease_spread_model.config import SimConfig
from disease_spread_model.places import CampusMap


def build_population(model, cfg: SimConfig, campus: CampusMap) -> list[StudentAgent]:  # noqa: ANN001
    if cfg.n_residents % cfg.n_cohorts != 0:
        raise ValueError("n_residents must divide n_cohorts")
    if cfg.n_commuters % cfg.n_cohorts != 0:
        raise ValueError("n_commuters must divide n_cohorts")
    r_per = cfg.n_residents // cfg.n_cohorts
    c_per = cfg.n_commuters // cfg.n_cohorts

    agents: list[StudentAgent] = []
    uid = 0
    resident_idx = 0

    for sq in campus.squads:
        for _ in range(4):
            if resident_idx >= cfg.n_residents:
                break
            cohort_id = resident_idx // r_per
            a = StudentAgent(
                model,
                uid,
                kind="resident",
                cohort_id=cohort_id,
                squad_dorm_id=sq.dorm_id,
                squad_floor=sq.floor_index,
                squad_index_on_floor=sq.squad_on_floor,
                squad_global_index=sq.global_flat_index,
            )
            agents.append(a)
            uid += 1
            resident_idx += 1
        if resident_idx >= cfg.n_residents:
            break

    if resident_idx != cfg.n_residents:
        raise RuntimeError(f"resident count mismatch: {resident_idx} != {cfg.n_residents}")

    for cohort_id in range(cfg.n_cohorts):
        for _ in range(c_per):
            a = StudentAgent(
                model,
                uid,
                kind="commuter",
                cohort_id=cohort_id,
                squad_dorm_id=None,
                squad_floor=None,
                squad_index_on_floor=None,
                squad_global_index=None,
            )
            agents.append(a)
            uid += 1

    if len(agents) != cfg.n_residents + cfg.n_commuters:
        raise RuntimeError("total population mismatch")
    return agents
