"""Cohort quotas: exactly students_per_class buckets for baseline population."""

from __future__ import annotations

import unittest

from disease_spread_model.config import flu_like, resolved_n_cohorts, cohort_quota_lists
from disease_spread_model.model import AGHModel


class TestCohortQuotas(unittest.TestCase):
    def test_flu_like_280_buckets_of_25(self) -> None:
        cfg = flu_like()
        n = resolved_n_cohorts(cfg)
        self.assertEqual(n, 280)
        rs, cs = cohort_quota_lists(cfg, n)
        self.assertEqual(sum(rs), cfg.n_residents)
        self.assertEqual(sum(cs), cfg.n_commuters)
        totals = [r + c for r, c in zip(rs, cs, strict=True)]
        self.assertTrue(all(t == 25 for t in totals))

    def test_agh_model_population_counts(self) -> None:
        m = AGHModel()
        self.assertEqual(len(m.agents_list), 7000)
        by_id: dict[int, int] = {}
        for a in m.agents_list:
            by_id[a.cohort_id] = by_id.get(a.cohort_id, 0) + 1
        self.assertEqual(len(by_id), 280)
        self.assertTrue(all(c == 25 for c in by_id.values()))


if __name__ == "__main__":
    unittest.main()
