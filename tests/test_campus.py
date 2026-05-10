from __future__ import annotations

import random
import unittest

from disease_spread_model.campus import generate_campus
from disease_spread_model.config import CampusConfig, PopulationConfig, ScheduleTemplate


class CampusGeneratorTests(unittest.TestCase):
    def test_assignments_are_consistent(self) -> None:
        population = PopulationConfig(size=120, dorm_resident_share=0.5)
        campus = CampusConfig(class_group_count=10, class_group_size=18, dorm_group_size=5)
        dataset = generate_campus(population, campus, ScheduleTemplate(), random.Random(2))

        self.assertEqual(len(dataset.students), 120)
        self.assertTrue(dataset.households)
        self.assertTrue(dataset.class_groups)
        self.assertTrue(all(student.class_group_ids for student in dataset.students))
        self.assertTrue(all(student.household_id in dataset.households for student in dataset.students))
        self.assertTrue(all(group.member_ids for group in dataset.class_groups.values()))
        for student in dataset.students:
            for class_group_id in student.class_group_ids:
                self.assertIn(class_group_id, dataset.class_groups)
