from __future__ import annotations

import unittest

from disease_spread_model.metrics import compartment_counts, summarize_run
from disease_spread_model.model import DiseaseSpreadModel


def make_model(**overrides) -> DiseaseSpreadModel:
    defaults = {
        "population_size": 120,
        "class_group_count": 12,
        "class_group_size": 15,
        "simulation_days": 20,
        "random_seed": 21,
    }
    defaults.update(overrides)
    return DiseaseSpreadModel(**defaults)


class ModelIntegrationTests(unittest.TestCase):
    def test_beta_zero_prevents_secondary_spread(self) -> None:
        model = make_model(
            initial_exposed=0,
            initial_infectious=3,
            beta_home=0.0,
            beta_class=0.0,
            beta_campus=0.0,
            beta_event=0.0,
        )
        model.run_model()
        self.assertEqual(sum(agent.ever_infected for agent in model.schedule.agents), 3)

    def test_high_beta_creates_epidemic_peak(self) -> None:
        model = make_model(
            initial_exposed=4,
            initial_infectious=4,
            beta_home=0.2,
            beta_class=0.2,
            beta_campus=0.2,
            beta_event=0.25,
        )
        model.run_model()
        summary = summarize_run(model)
        self.assertGreater(summary["peak_active_infections"], 8)
        self.assertGreater(summary["total_infected"], 24)

    def test_intervention_reduces_peak_for_same_seed(self) -> None:
        baseline = make_model(
            initial_exposed=4,
            initial_infectious=4,
            beta_home=0.12,
            beta_class=0.12,
            beta_campus=0.08,
            beta_event=0.15,
        )
        baseline.run_model()

        intervention = make_model(
            initial_exposed=4,
            initial_infectious=4,
            beta_home=0.12,
            beta_class=0.12,
            beta_campus=0.08,
            beta_event=0.15,
            isolate_symptomatic=True,
            quarantine_contacts=True,
            cancel_events=True,
            remote_learning_share=0.5,
            distancing_multiplier=0.7,
            social_contact_reduction=0.5,
            event_capacity_multiplier=0.2,
        )
        intervention.run_model()

        self.assertLess(
            summarize_run(intervention)["peak_active_infections"],
            summarize_run(baseline)["peak_active_infections"],
        )

    def test_same_seed_reproduces_hourly_results(self) -> None:
        model_a = make_model()
        model_b = make_model()

        for _ in range(72):
            model_a.step()
            model_b.step()
            self.assertEqual(compartment_counts(model_a), compartment_counts(model_b))
            self.assertEqual(model_a.hourly_new_infections, model_b.hourly_new_infections)
