# -*- coding: utf-8 -*-
"""Levey-Jennings statistics and the Westgard rules."""

import unittest

from senaite.dashboard.query import sources
from senaite.dashboard.query import westgard


def rules_at_end(zs):
    """The rules the last of the z-scores breaks."""
    return westgard.violated_rules(zs, len(zs) - 1)


class StatisticsTestCase(unittest.TestCase):

    def test_mean_and_sample_standard_deviation(self):
        mean, sd = westgard.mean_sd([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0,
                                     9.0])
        self.assertEqual(mean, 5.0)
        self.assertAlmostEqual(sd, 2.138, places=3)

    def test_one_value_tells_no_spread(self):
        self.assertIsNone(westgard.mean_sd([5.0]))

    def test_values_that_do_not_vary_tell_none(self):
        self.assertIsNone(westgard.mean_sd([5.0, 5.0, 5.0]))

    def test_the_z_score(self):
        self.assertEqual(westgard.z_score(27.0, 25.0, 0.5), 4.0)


class RulesTestCase(unittest.TestCase):

    def test_a_value_within_2_sd_breaks_none(self):
        self.assertEqual(rules_at_end([0.4, -1.5, 1.9]), [])

    def test_beyond_2_sd_is_a_warning(self):
        self.assertEqual(rules_at_end([0.0, 2.4]), ["1_2s"])

    def test_beyond_3_sd_rejects(self):
        self.assertEqual(rules_at_end([0.0, -3.2]), ["1_3s"])

    def test_two_in_a_row_beyond_2_sd_on_one_side(self):
        self.assertEqual(rules_at_end([2.2, 2.5]), ["2_2s"])

    def test_two_runs_beyond_2_sd_on_either_side_only_warn(self):
        # R-4s is a rule within one run, not along one control
        self.assertEqual(rules_at_end([-2.1, 2.3]), ["1_2s"])

    def test_four_in_a_row_beyond_1_sd(self):
        self.assertEqual(rules_at_end([1.2, 1.5, 1.1, 1.8]), ["4_1s"])
        self.assertEqual(rules_at_end([1.2, -1.5, 1.1, 1.8]), [])

    def test_ten_in_a_row_on_one_side(self):
        self.assertEqual(rules_at_end([0.3] * 10), ["10_x"])
        self.assertEqual(rules_at_end([0.3] * 9 + [-0.1]), [])

    def test_a_rejection_is_no_warning_as_well(self):
        rules = rules_at_end([2.2, 3.4])
        self.assertIn("1_3s", rules)
        self.assertNotIn("1_2s", rules)

    def test_only_the_warning_does_not_reject(self):
        self.assertFalse(westgard.is_rejected(["1_2s"]))
        self.assertTrue(westgard.is_rejected(["4_1s"]))
        self.assertFalse(westgard.is_rejected([]))

    def test_points_get_their_z_score_and_rules(self):
        points = westgard.with_rules(
            [{"value": 25.0}, {"value": 26.2}], 25.0, 0.5)
        self.assertEqual(points[0]["z"], 0.0)
        self.assertAlmostEqual(points[1]["z"], 2.4)
        self.assertEqual(points[1]["rules"], ["1_2s"])


def point(series, value):
    return {"series": series, "value": value, "at": "2026-01-01"}


class BaselineTestCase(unittest.TestCase):
    """The baseline of each series, and the series charted on it."""

    def test_a_baseline_per_series(self):
        baselines = sources.get_baselines([
            point("low", 9.0), point("high", 24.0), point("low", 11.0),
            point("high", 26.0)])
        self.assertEqual(baselines["low"]["mean"], 10.0)
        self.assertEqual(baselines["high"]["mean"], 25.0)
        self.assertEqual(baselines["low"]["count"], 2)

    def test_a_series_without_a_baseline_stays_as_it_is(self):
        serie = {"key": "new-lot", "points": [point("new-lot", 3.0)]}
        charted = sources.with_baseline(serie, None)
        self.assertIsNone(charted["baseline"])
        self.assertNotIn("rules", charted["points"][0])

    def test_rejected_and_warned_points_are_counted(self):
        serie = sources.with_baseline(
            {"key": "low", "points": [point("low", 10.0),
                                      point("low", 12.5),
                                      point("low", 14.0)]},
            {"mean": 10.0, "sd": 1.0, "count": 20})
        self.assertEqual(sources.count_warnings([serie]), 1)
        self.assertEqual(sources.count_rejected([serie]), 1)
