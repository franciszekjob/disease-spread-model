"""Unit tests: SEIR+asymptomatic progression."""

from __future__ import annotations

import random
import unittest

from disease_spread_model.agent import StudentAgent
from disease_spread_model.disease import DiseaseDraws, HealthState, sample_draws_on_exposure


class DummyModel:
    def __init__(self) -> None:
        self.random = random.Random(0)

    def register_agent(self, _a) -> None:  # noqa: ANN001
        pass

    def deregister_agent(self, _a) -> None:  # noqa: ANN001
        pass


class TestDisease(unittest.TestCase):
    def test_expose_then_recover(self) -> None:
        m = DummyModel()
        a = StudentAgent(m, 1, kind="resident", cohort_id=0, squad_dorm_id="D", squad_floor=0, squad_index_on_floor=0, squad_global_index=0)
        a.expose(DiseaseDraws(latent_hours=2, infectious_hours=1, will_be_asymptomatic=False))
        self.assertEqual(a.health, HealthState.E)
        a.step()
        self.assertEqual(a.health, HealthState.E)
        a.step()
        self.assertEqual(a.health, HealthState.Is)
        a.step()
        self.assertEqual(a.health, HealthState.R)

    def test_asymptomatic_path(self) -> None:
        m = DummyModel()
        a = StudentAgent(m, 2, kind="resident", cohort_id=0, squad_dorm_id="D", squad_floor=0, squad_index_on_floor=0, squad_global_index=0)
        a.expose(DiseaseDraws(latent_hours=0, infectious_hours=1, will_be_asymptomatic=True))
        # latent_hours 0: first step increments tick 0->1, need >=0 to transition
        a.step()
        self.assertEqual(a.health, HealthState.Ia)

    def test_sample_draws_bounded(self) -> None:
        rng = random.Random(1)
        for _ in range(50):
            d = sample_draws_on_exposure(rng, 24, 48, 96, 144, 0.3)
            self.assertGreaterEqual(d.latent_hours, 24)
            self.assertLessEqual(d.latent_hours, 48)


if __name__ == "__main__":
    unittest.main()
