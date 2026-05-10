from __future__ import annotations

import random
import unittest

from disease_spread_model.config import InterventionPolicy
from disease_spread_model.interventions import InterventionEngine
from disease_spread_model.model import DiseaseSpreadModel
from disease_spread_model.schedule import EVENT, HOME, CampusScheduler


def make_model(**overrides) -> DiseaseSpreadModel:
    defaults = {
        "population_size": 50,
        "class_group_count": 6,
        "class_group_size": 10,
        "simulation_days": 5,
        "random_seed": 9,
    }
    defaults.update(overrides)
    return DiseaseSpreadModel(**defaults)


class ScheduleTests(unittest.TestCase):
    def test_weekly_hour_mapping(self) -> None:
        self.assertEqual(CampusScheduler.hour_to_day_hour(0), (0, 0))
        self.assertEqual(CampusScheduler.hour_to_day_hour(24), (1, 0))
        self.assertEqual(CampusScheduler.day_hour_to_weekly_hour(3, 19), 91)

    def test_thursday_event_window_is_active(self) -> None:
        model = make_model()
        self.assertTrue(model.scheduler.is_event_hour(91))
        self.assertFalse(model.scheduler.is_event_hour(90))

    def test_remote_class_maps_to_home(self) -> None:
        model = make_model(initial_exposed=0, initial_infectious=0, remote_learning_share=1.0)
        model.intervention_state = model.intervention_engine.evaluate(model)
        agent = next(
            candidate
            for candidate in model.schedule.agents
            if model.campus.student_class_slots[candidate.unique_id]
        )
        weekly_hour, _ = next(iter(model.campus.student_class_slots[agent.unique_id].items()))
        assignment = model.scheduler.context_for_agent(
            agent.profile,
            False,
            weekly_hour,
            model.intervention_state,
            random.Random(1),
        )
        self.assertEqual(assignment.layer, HOME)
