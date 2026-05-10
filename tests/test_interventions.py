from __future__ import annotations

import random
import unittest

from disease_spread_model.model import DiseaseSpreadModel
from disease_spread_model.schedule import CLASS, EVENT, ISOLATION


def make_model(**overrides) -> DiseaseSpreadModel:
    defaults = {
        "population_size": 60,
        "class_group_count": 8,
        "class_group_size": 10,
        "simulation_days": 6,
        "random_seed": 4,
    }
    defaults.update(overrides)
    return DiseaseSpreadModel(**defaults)


class InterventionTests(unittest.TestCase):
    def test_cancelled_event_removes_event_contacts(self) -> None:
        model = make_model(cancel_events=True)
        model.intervention_state = model.intervention_engine.evaluate(model)
        assignments = model.scheduler.build_assignments(
            model.schedule.agents,
            91,
            model.intervention_state,
            random.Random(1),
        )
        self.assertNotIn(EVENT, {assignment.layer for assignment in assignments.values()})

    def test_quarantine_blocks_class_and_campus_entry(self) -> None:
        model = make_model(initial_exposed=0, initial_infectious=0)
        agent = next(
            candidate
            for candidate in model.schedule.agents
            if model.campus.student_class_slots[candidate.unique_id]
        )
        weekly_hour, _ = next(iter(model.campus.student_class_slots[agent.unique_id].items()))
        agent.quarantine(weekly_hour + 2, reason="test")
        assignment = model.scheduler.context_for_agent(
            agent.profile,
            agent.is_quarantined(weekly_hour),
            weekly_hour,
            model.intervention_state,
            random.Random(1),
        )
        self.assertEqual(assignment.layer, ISOLATION)

    def test_remote_learning_removes_class_layer(self) -> None:
        model = make_model(remote_learning_share=1.0)
        model.intervention_state = model.intervention_engine.evaluate(model)
        assignments = model.scheduler.build_assignments(
            model.schedule.agents,
            34,
            model.intervention_state,
            random.Random(1),
        )
        self.assertNotIn(CLASS, {assignment.layer for assignment in assignments.values()})
