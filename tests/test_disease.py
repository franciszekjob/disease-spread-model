from __future__ import annotations

import unittest

from disease_spread_model.agents import StudentAgent
from disease_spread_model.disease import EXPOSED, INFECTIOUS_ASYM, INFECTIOUS_SYM, RECOVERED, SUSCEPTIBLE
from disease_spread_model.model import DiseaseSpreadModel


def make_model(**overrides) -> DiseaseSpreadModel:
    defaults = {
        "population_size": 40,
        "class_group_count": 8,
        "class_group_size": 8,
        "simulation_days": 10,
        "random_seed": 13,
    }
    defaults.update(overrides)
    return DiseaseSpreadModel(**defaults)


class DiseaseProgressionTests(unittest.TestCase):
    def test_no_illegal_state_jumps_and_recovery_occurs(self) -> None:
        model = make_model(initial_exposed=0, initial_infectious=0)
        agent: StudentAgent = model.agents_by_id[0]
        agent.expose("class")

        seen_states = [agent.internal_state]
        for _ in range(400):
            agent.progress_hour(model.intervention_state)
            model.current_hour += 1
            seen_states.append(agent.internal_state)
            if agent.internal_state == RECOVERED:
                break

        self.assertEqual(seen_states[0], EXPOSED)
        self.assertIn(seen_states[1], {EXPOSED, INFECTIOUS_ASYM, INFECTIOUS_SYM})
        self.assertEqual(seen_states[-1], RECOVERED)
        self.assertNotIn(SUSCEPTIBLE, seen_states[1:])

    def test_quarantine_exit_releases_agent(self) -> None:
        model = make_model(initial_exposed=0, initial_infectious=0)
        agent = model.agents_by_id[0]
        agent.quarantine(until_hour=2, reason="test")

        self.assertTrue(agent.is_quarantined(0))
        agent.progress_hour(model.intervention_state)
        model.current_hour += 1
        self.assertTrue(agent.is_quarantined(1))
        agent.progress_hour(model.intervention_state)
        model.current_hour += 1
        self.assertFalse(agent.is_quarantined(2))
