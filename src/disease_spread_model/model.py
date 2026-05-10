"""Mesa model: hourly location, bucket transmission, SEIR progression."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from mesa.model import Model
from mesa.time import BaseScheduler

from disease_spread_model.agent import StudentAgent
from disease_spread_model.config import SimConfig, resolved_n_cohorts
from disease_spread_model.disease import HealthState, sample_draws_on_exposure
from disease_spread_model.interventions import (
    effective_beta,
    roll_lecture_online,
    start_self_quarantine,
    start_squad_quarantine,
)
from disease_spread_model.metrics import build_datacollector
from disease_spread_model.places import CampusMap, build_campus
from disease_spread_model.geo_viz import infectious_by_place_from_locs
from disease_spread_model.population import build_population
from disease_spread_model.schedule import (
    BK_OFF,
    build_cohort_lecture_map,
    resolve_location,
)


class AGHModel(Model):
    """Agent-based campus spread; `step` = one hour."""

    def __init__(self, config: SimConfig | None = None, campus: CampusMap | None = None, **kwargs: Any) -> None:
        from dataclasses import replace

        base = SimConfig() if config is None else config
        seed = int(kwargs.pop("seed", base.rng_seed))
        beta = float(kwargs.pop("beta_base_hourly", base.beta_base_hourly))
        rho = float(kwargs.pop("rho_online", base.rho_online))
        cfg = replace(base, rng_seed=seed, beta_base_hourly=beta, rho_online=rho)
        super().__init__()
        self.reset_randomizer(seed)

        self.cfg = cfg
        self.campus = campus or build_campus(cfg)
        self.cohort_lectures = build_cohort_lecture_map(cfg, self.campus, cfg.rng_seed)

        self.schedule = BaseScheduler(self)
        self.agents_list: list[StudentAgent] = build_population(self, cfg, self.campus)
        for ag in self.agents_list:
            self.schedule.add(ag)

        self.squads: dict[tuple[str, int, int], list[StudentAgent]] = defaultdict(list)
        for ag in self.agents_list:
            if ag.kind == "resident":
                key = (ag.squad_dorm_id, ag.squad_floor, ag.squad_index_on_floor)
                self.squads[key].append(ag)

        self.hour_idx = 0
        self.infections_by_kind: dict[str, int] = defaultdict(int)
        self.geo_snapshots: list[dict[str, int]] = []
        self.geo_snapshot_labels: list[str] = []
        self.last_infectious_by_place: dict[str, int] = {}
        self._seed_initial()

        self.datacollector = build_datacollector()
        self.running = True
        s, e, ia, iss, r, q = self._counts()
        self._metrics_S = s
        self._metrics_E = e
        self._metrics_Ia = ia
        self._metrics_Is = iss
        self._metrics_I_total = ia + iss
        self._metrics_R = r
        self._metrics_q = q
        self._metrics_new_inf = 0
        self.datacollector.collect(self)

    def _seed_initial(self) -> None:
        idx = list(range(len(self.agents_list)))
        self.random.shuffle(idx)
        for i in idx[: self.cfg.n_seed_exposed]:
            ag = self.agents_list[i]
            d = sample_draws_on_exposure(
                self.random,
                self.cfg.latent_hours_min,
                self.cfg.latent_hours_max,
                self.cfg.infectious_hours_min,
                self.cfg.infectious_hours_max,
                self.cfg.asymptomatic_fraction,
            )
            ag.expose(d)

    def _weekday_hour(self) -> tuple[int, int]:
        day = self.hour_idx // 24
        hour = self.hour_idx % 24
        weekday = day % 7
        return weekday, hour

    def _beta_for_kind(self, kind: str) -> float:
        m = {
            "squad": self.cfg.beta_mult_squad,
            "floor": self.cfg.beta_mult_floor,
            "lecture": self.cfg.beta_mult_lecture,
            "miasteczko_normal": self.cfg.beta_mult_miasteczko_normal,
            "miasteczko_thursday": self.cfg.beta_mult_miasteczko_thursday,
            "off": 0.0,
        }
        base = self.cfg.beta_base_hourly * m.get(kind, 0.0)
        return effective_beta(base, kind=kind, cfg=self.cfg)

    def _lecture_online_map(self, weekday: int, hour: int) -> dict[int, bool]:
        out: dict[int, bool] = {}
        if weekday >= 5:
            return out
        for c in range(resolved_n_cohorts(self.cfg)):
            cmap = self.cohort_lectures.get(c, {})
            if (weekday, hour) in cmap:
                out[c] = roll_lecture_online(self.random, self.cfg.rho_online)
        return out

    def _transmit_buckets(self, locs: dict[StudentAgent, tuple[str, str]]) -> int:
        """Hourly frequency-dependent Reed–Frost transmission in each mixing bucket.

        For bucket size ``n``, effective infectious count ``I_eff`` (weighted: Ia uses
        ``beta_asymptomatic_factor``, Is uses 1.0), per-susceptible escape probability
        is ``exp(-β_eff · I_eff / (n-1))`` if ``n >= 2``, so one newly infected draw is
        ``Bernoulli(1 - exp(-β_eff · I_eff / (n-1)))``. Buckets are disjoint keys from
        ``resolve_location`` (squad, floor, lecture by cohort, Miasteczko, off).

        Returns number of agents newly exposed (E) this hour.
        """
        f_as = float(self.cfg.beta_asymptomatic_factor)
        buckets: dict[str, list[StudentAgent]] = defaultdict(list)
        kinds: dict[str, str] = {}
        for ag, (key, kind) in locs.items():
            buckets[key].append(ag)
            kinds[key] = kind

        newly = 0
        for key, members in buckets.items():
            kind = kinds[key]
            if kind == BK_OFF:
                continue
            inf = [a for a in members if a.is_infectious]
            sus = [a for a in members if a.health == HealthState.S]
            n = len(members)
            if not inf or not sus or n < 2:
                continue
            i_ct = sum(f_as if a.health == HealthState.Ia else 1.0 for a in inf)
            beta_eff = self._beta_for_kind(kind)
            denom = max(n - 1, 1)
            for a in sus:
                p = 1.0 - math.exp(-beta_eff * i_ct / denom)
                if self.random.random() < p:
                    d = sample_draws_on_exposure(
                        self.random,
                        self.cfg.latent_hours_min,
                        self.cfg.latent_hours_max,
                        self.cfg.infectious_hours_min,
                        self.cfg.infectious_hours_max,
                        self.cfg.asymptomatic_fraction,
                    )
                    a.expose(d)
                    newly += 1
                    self.infections_by_kind[kind] += 1
        return newly

    def _apply_post_step_interventions(self, prev_health: dict[int, str]) -> None:
        for ag in self.agents_list:
            pid = ag.unique_id
            before = prev_health.get(pid)
            after = ag.health
            if after == HealthState.Is and before != HealthState.Is:
                start_self_quarantine(ag, self.cfg, self.random)
                if ag.kind == "resident":
                    key = (ag.squad_dorm_id, ag.squad_floor, ag.squad_index_on_floor)
                    mates = self.squads.get(key, [])
                    start_squad_quarantine(mates, self.cfg, self.random)

    def _counts(self) -> tuple[int, int, int, int, int, int]:
        s = e = ia = iss = r = q = 0
        for ag in self.agents_list:
            match ag.health:
                case HealthState.S:
                    s += 1
                case HealthState.E:
                    e += 1
                case HealthState.Ia:
                    ia += 1
                case HealthState.Is:
                    iss += 1
                case HealthState.R:
                    r += 1
            if ag.quarantine_remaining > 0:
                q += 1
        return s, e, ia, iss, r, q

    def step(self) -> None:
        weekday, hour = self._weekday_hour()
        lecture_online = self._lecture_online_map(weekday, hour)

        locs: dict[StudentAgent, tuple[str, str]] = {}
        for ag in self.agents_list:
            lb = resolve_location(
                ag,
                weekday=weekday,
                hour=hour,
                cfg=self.cfg,
                campus=self.campus,
                cohort_lectures=self.cohort_lectures,
                lecture_online=lecture_online,
                rng=self.random,
            )
            locs[ag] = (lb.key, lb.kind)

        if (
            self.cfg.record_geo_snapshots
            and self.hour_idx > 0
            and hour in self.cfg.geo_snapshot_hours
        ):
            self.geo_snapshots.append(infectious_by_place_from_locs(locs, self.campus))
            self.geo_snapshot_labels.append(
                f"day {self.hour_idx // 24} · {hour:02d}:00 (sim hour {self.hour_idx})"
            )

        new_inf = self._transmit_buckets(locs)

        prev = {ag.unique_id: ag.health for ag in self.agents_list}
        self.schedule.step()
        for ag in self.agents_list:
            if ag.quarantine_remaining > 0:
                ag.quarantine_remaining -= 1
        self._apply_post_step_interventions(prev)

        self.last_infectious_by_place = infectious_by_place_from_locs(locs, self.campus)

        s, e, ia, iss, r, q = self._counts()
        self._metrics_S = s
        self._metrics_E = e
        self._metrics_Ia = ia
        self._metrics_Is = iss
        self._metrics_I_total = ia + iss
        self._metrics_R = r
        self._metrics_q = q
        self._metrics_new_inf = new_inf
        self.datacollector.collect(self)
        self.hour_idx += 1
        self._advance_time(1)
