"""Hourly location resolution: squad / floor / lecture / Miasteczko / off-campus."""

from __future__ import annotations

import random
from dataclasses import dataclass

from disease_spread_model.agent import StudentAgent
from disease_spread_model.config import SimConfig, resolved_n_cohorts
from disease_spread_model.places import CampusMap


# Bucket kind tags for transmission β multipliers
BK_SQUAD = "squad"
BK_FLOOR = "floor"
BK_LECTURE = "lecture"
BK_MIAZ_NORM = "miasteczko_normal"
BK_MIAZ_THU = "miasteczko_thursday"
BK_OFF = "off"


@dataclass(frozen=True, slots=True)
class LocationBucket:
    key: str
    kind: str  # one of BK_*


def _is_thursday_surge(weekday: int, hour: int) -> bool:
    """Thu 20–23 and Fri 0–1 (carry-over after czwartek)."""
    return (weekday == 3 and hour >= 20) or (weekday == 4 and hour < 2)


def _is_lecture_hour(hour: int) -> bool:
    return hour in (8, 9, 10, 11, 14, 15)


def _night_hour(hour: int) -> bool:
    return hour >= 22 or hour < 8


def build_cohort_lecture_map(
    cfg: SimConfig,
    campus: CampusMap,
    base_seed: int,
) -> dict[int, dict[tuple[int, int], str]]:
    """For each cohort id, map (weekday 0–4, hour) -> academic building id (~20 slots)."""
    academic = campus.academic_building_ids
    if not academic:
        raise ValueError("no academic buildings")

    out: dict[int, dict[tuple[int, int], str]] = {}
    for c in range(resolved_n_cohorts(cfg)):
        rng = random.Random(base_seed + 10_003 * c + 17)
        # Unique (weekday, hour) keys only; shuffle + slice cannot pick duplicates.
        slots: list[tuple[int, int]] = [(d, h) for d in range(5) for h in (8, 9, 10, 11, 14, 15)]
        rng.shuffle(slots)
        picked = slots[: cfg.lecture_hours_per_week]
        m: dict[tuple[int, int], str] = {}
        for d, h in picked:
            m[(d, h)] = rng.choice(academic)
        out[c] = m
    return out


def resolve_location(
    agent: StudentAgent,
    *,
    weekday: int,
    hour: int,
    cfg: SimConfig,
    campus: CampusMap,
    cohort_lectures: dict[int, dict[tuple[int, int], str]],
    lecture_online: dict[int, bool],
    rng: random.Random,
) -> LocationBucket:
    """Pick the mixing bucket for this agent this hour."""

    if agent.quarantine_remaining > 0:
        if agent.kind == "commuter":
            return LocationBucket(key="OFF", kind=BK_OFF)
        assert agent.squad_dorm_id is not None
        k = f"SQ|{agent.squad_dorm_id}|{agent.squad_floor}|{agent.squad_index_on_floor}"
        return LocationBucket(key=k, kind=BK_SQUAD)

    # --- Mon–Fri lectures (before social / night) ---
    if weekday < 5 and _is_lecture_hour(hour):
        cmap = cohort_lectures.get(agent.cohort_id, {})
        b = cmap.get((weekday, hour))
        if b is not None:
            if lecture_online.get(agent.cohort_id, False):
                if agent.kind == "commuter":
                    return LocationBucket(key="OFF", kind=BK_OFF)
                return _dorm_floor(agent)
            cid = agent.cohort_id
            key = f"LE|{cid}|{b}"
            return LocationBucket(key=key, kind=BK_LECTURE)

    # --- Thursday-night surge (overrides dorm sleep) ---
    if _is_thursday_surge(weekday, hour):
        if agent.kind == "resident":
            p = cfg.miasteczko_thursday_frac_resident * cfg.miasteczko_curfew_factor
            if rng.random() < p:
                return LocationBucket(
                    key=f"MZ|thu|{campus.miasteczko_id}",
                    kind=BK_MIAZ_THU,
                )
            return _dorm_floor(agent)
        p = cfg.miasteczko_thursday_frac_commuter * cfg.miasteczko_curfew_factor
        if rng.random() < p:
            return LocationBucket(
                key=f"MZ|thu|{campus.miasteczko_id}",
                kind=BK_MIAZ_THU,
            )
        return LocationBucket(key="OFF", kind=BK_OFF)

    # --- Night (dorm sleep / commuters home) ---
    if _night_hour(hour):
        if agent.kind == "resident":
            assert agent.squad_dorm_id is not None
            k = f"SQ|{agent.squad_dorm_id}|{agent.squad_floor}|{agent.squad_index_on_floor}"
            return LocationBucket(key=k, kind=BK_SQUAD)
        return LocationBucket(key="OFF", kind=BK_OFF)

    # --- Weekend daytime: commuters away ---
    if agent.kind == "commuter" and weekday >= 5:
        return LocationBucket(key="OFF", kind=BK_OFF)

    # --- Resident / commuter weekday social evening ---
    if agent.kind == "resident" and weekday < 5 and 18 <= hour < 22:
        p = cfg.miasteczko_evening_frac_resident
        if rng.random() < p:
            return LocationBucket(
                key=f"MZ|norm|{campus.miasteczko_id}",
                kind=BK_MIAZ_NORM,
            )
        return _dorm_floor(agent)

    if agent.kind == "commuter" and weekday < 5 and 18 <= hour < 22:
        p = cfg.miasteczko_evening_frac_commuter
        if rng.random() < p:
            return LocationBucket(
                key=f"MZ|norm|{campus.miasteczko_id}",
                kind=BK_MIAZ_NORM,
            )
        return LocationBucket(key="OFF", kind=BK_OFF)

    # --- Default daytime on campus (dorm floor) or off-campus ---
    if agent.kind == "resident":
        return _dorm_floor(agent)
    return LocationBucket(key="OFF", kind=BK_OFF)


def _dorm_floor(agent: StudentAgent) -> LocationBucket:
    assert agent.squad_dorm_id is not None and agent.squad_floor is not None
    k = f"FL|{agent.squad_dorm_id}|{agent.squad_floor}"
    return LocationBucket(key=k, kind=BK_FLOOR)
