"""Load AGH places from JSON and derive dorm / academic / hub structures."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from disease_spread_model.config import SimConfig


@dataclass(frozen=True, slots=True)
class RawPlace:
    id: str
    type: str
    lat: float
    lon: float
    building_code: str | None


@dataclass(slots=True)
class SquadRef:
    dorm_id: str
    floor_index: int
    squad_on_floor: int
    global_flat_index: int  # for stable ordering


@dataclass(slots=True)
class CampusMap:
    dorms: list[str]
    academic_building_ids: list[str]
    miasteczko_id: str
    raw_by_id: dict[str, RawPlace]
    squads: list[SquadRef]
    squads_by_dorm: dict[str, list[SquadRef]]


def _package_json() -> Path:
    return Path(__file__).resolve().parent / "places.json"


def load_raw_places(path: Path | None = None) -> list[RawPlace]:
    p = path or _package_json()
    rows: list[dict] = json.loads(p.read_text(encoding="utf-8"))
    out: list[RawPlace] = []
    for row in rows:
        out.append(
            RawPlace(
                id=row["id"],
                type=row.get("type", ""),
                lat=float(row["lat"]),
                lon=float(row["lon"]),
                building_code=row.get("building_code"),
            )
        )
    return out


def build_campus(cfg: SimConfig, path: Path | None = None) -> CampusMap:
    raw_list = load_raw_places(path)
    raw_by_id = {r.id: r for r in raw_list}

    dorms = sorted(r.id for r in raw_list if r.type == "dormitory")
    if len(dorms) < cfg.n_dorms:
        raise ValueError(f"need at least {cfg.n_dorms} dorms in places.json, got {len(dorms)}")
    dorms = dorms[: cfg.n_dorms]

    academic = [r.id for r in raw_list if r.type == "academic"]
    if not academic:
        raise ValueError("no academic places in JSON")
    academic.sort()

    miasteczko = next((r.id for r in raw_list if r.id == "MIASTECZKO_CORE"), None)
    if miasteczko is None:
        miasteczko = next((r.id for r in raw_list if r.type == "recreational"), None)
    if miasteczko is None:
        raise ValueError("need MIASTECZKO_CORE or a recreational place")

    cap = cfg.floors_per_dorm * cfg.squads_per_floor * 4
    if cap * cfg.n_dorms < cfg.n_residents:
        raise ValueError("dorm layout cannot seat all residents; increase squads_per_floor")

    squads: list[SquadRef] = []
    by_dorm: dict[str, list[SquadRef]] = {d: [] for d in dorms}

    # Distribute squad slots across dorms as evenly as possible until we have enough slots.
    total_squads_needed = cfg.n_residents // 4
    if cfg.n_residents % 4 != 0:
        raise ValueError("n_residents must be divisible by 4")

    base = total_squads_needed // cfg.n_dorms
    extra = total_squads_needed % cfg.n_dorms
    targets = [base + (1 if i < extra else 0) for i in range(cfg.n_dorms)]

    g = 0
    for dorm_id, n_squads in zip(dorms, targets, strict=True):
        nf = cfg.floors_per_dorm
        idx = 0
        for _ in range(n_squads):
            floor_index = idx % nf
            squad_ord = idx // nf
            idx += 1
            sr = SquadRef(
                dorm_id=dorm_id,
                floor_index=floor_index,
                squad_on_floor=squad_ord,
                global_flat_index=g,
            )
            squads.append(sr)
            by_dorm[dorm_id].append(sr)
            g += 1

    if len(squads) != total_squads_needed:
        raise RuntimeError("squad count mismatch")

    return CampusMap(
        dorms=dorms,
        academic_building_ids=academic,
        miasteczko_id=miasteczko,
        raw_by_id=raw_by_id,
        squads=squads,
        squads_by_dorm=by_dorm,
    )
