"""Create agents: residents (squad assignments) + commuters with per-cohort quotas.

Per-cohort headcounts follow ``cohort_quota_lists``; resident cohort labels are shuffled onto
squads/beds so cohort is not coupled to dorm order (deterministic via ``cfg.rng_seed``).
"""

from __future__ import annotations

import random

from disease_spread_model.agent import StudentAgent
from disease_spread_model.config import SimConfig, cohort_quota_lists, resolved_n_cohorts
from disease_spread_model.places import CampusMap


def build_population(model, cfg: SimConfig, campus: CampusMap) -> list[StudentAgent]:  # noqa: ANN001
    n_c = resolved_n_cohorts(cfg)
    r_quota, c_quota = cohort_quota_lists(cfg, n_c)

    resident_plan: list[int] = []
    for c in range(n_c):
        resident_plan.extend([c] * r_quota[c])
    commuter_plan: list[int] = []
    for c in range(n_c):
        commuter_plan.extend([c] * c_quota[c])

    if len(resident_plan) != cfg.n_residents or len(commuter_plan) != cfg.n_commuters:
        raise RuntimeError("cohort quota length mismatch vs population totals")

    shuffle_rng = random.Random(cfg.rng_seed + 10_009)
    shuffle_rng.shuffle(resident_plan)

    agents: list[StudentAgent] = []
    uid = 0
    pos = 0

    for sq in campus.squads:
        for _ in range(4):
            if pos >= cfg.n_residents:
                break
            cohort_id = resident_plan[pos]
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
            pos += 1
        if pos >= cfg.n_residents:
            break

    if pos != cfg.n_residents:
        raise RuntimeError(f"resident count mismatch: {pos} != {cfg.n_residents}")

    for cohort_id in commuter_plan:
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
