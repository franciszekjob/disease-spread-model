"""Schedule resolution edge cases."""

from __future__ import annotations

import random
import unittest

from disease_spread_model.agent import StudentAgent
from disease_spread_model.config import SimConfig
from disease_spread_model.places import CampusMap, build_campus
from disease_spread_model.schedule import (
    BK_OFF,
    build_cohort_lecture_map,
    resolve_location,
)


class Dummy:
    random = random.Random(0)

    def register_agent(self, _a) -> None:  # noqa: ANN001
        pass

    def deregister_agent(self, _a) -> None:  # noqa: ANN001
        pass


class TestSchedule(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = SimConfig()
        self.campus = build_campus(self.cfg)
        self.lectures = build_cohort_lecture_map(self.cfg, self.campus, 42)
        self.rng = random.Random(0)
        self.dummy = Dummy()

    def test_commuter_night_off_campus(self) -> None:
        c = StudentAgent(
            self.dummy,
            9,
            kind="commuter",
            cohort_id=0,
            squad_dorm_id=None,
            squad_floor=None,
            squad_index_on_floor=None,
            squad_global_index=None,
        )
        lb = resolve_location(
            c,
            weekday=0,
            hour=3,
            cfg=self.cfg,
            campus=self.campus,
            cohort_lectures=self.lectures,
            lecture_online={},
            rng=self.rng,
        )
        self.assertEqual(lb.kind, BK_OFF)

    def test_thursday_surge_key(self) -> None:
        r = StudentAgent(
            self.dummy,
            1,
            kind="resident",
            cohort_id=0,
            squad_dorm_id=self.campus.dorms[0],
            squad_floor=0,
            squad_index_on_floor=0,
            squad_global_index=0,
        )
        lb = resolve_location(
            r,
            weekday=3,
            hour=21,
            cfg=self.cfg,
            campus=self.campus,
            cohort_lectures=self.lectures,
            lecture_online={},
            rng=random.Random(1),
        )
        self.assertIn("MZ|thu", lb.key)


if __name__ == "__main__":
    unittest.main()
