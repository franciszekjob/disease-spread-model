from __future__ import annotations

import csv
import tempfile
import textwrap
import unittest
from pathlib import Path

from disease_spread_model.batch import run_batch_experiment


class BatchRunnerTests(unittest.TestCase):
    def test_batch_runner_writes_complete_csv(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            scenario_path = temp_path / "scenario.yaml"
            output_path = temp_path / "results.csv"
            scenario_path.write_text(
                textwrap.dedent(
                    """
                    simulation:
                      scenario_name: batch_test
                      population:
                        size: 80
                        initial_exposed: 2
                        initial_infectious: 2
                      campus:
                        class_group_count: 8
                        class_group_size: 10
                      runtime:
                        simulation_days: 8
                        random_seed: 11
                    batch:
                      repetitions: 3
                      seed_stride: 2
                      output_csv: results.csv
                    """
                ).strip()
            )

            rows, _summary = run_batch_experiment(scenario_path, output_csv=output_path)

            self.assertEqual(len(rows), 3)
            self.assertTrue(output_path.exists())
            csv_rows = list(csv.DictReader(output_path.read_text().splitlines()))
            self.assertEqual(len(csv_rows), 3)
            self.assertIn("scenario_name", csv_rows[0])
            self.assertIn("random_seed", csv_rows[0])
            self.assertIn("peak_active_infections", csv_rows[0])
