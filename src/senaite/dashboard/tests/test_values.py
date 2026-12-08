# -*- coding: utf-8 -*-
"""Charting the values of objects, e.g. the results of analyses."""

import unittest

from bika.lims import api as lims_api
from senaite.core.catalog import CONTACT_CATALOG
from senaite.dashboard import api
from senaite.dashboard.interfaces import IDashboardDataset
from senaite.dashboard.query import builtin
from senaite.dashboard.query import compute
from senaite.dashboard.query import results
from senaite.dashboard.query import sources
from senaite.dashboard.routes import data
from senaite.dashboard.tests.base import DashboardTestCase
from senaite.dashboard.tests.layers import DASHBOARD_TESTING

# The value of a lab contact is the length of its first name; one
# without an "a" in it has no value, as a result the user may not read
VALUES = {u"Tomas": 5.0, u"Marta": 5.0, u"Li": None}


def name_point(brain, env):
    value = VALUES.get(lims_api.safe_unicode(brain.getFullname))
    if value is None:
        return None
    return {"value": value, "text": u"{} letters".format(int(value)),
            "label": brain.getFullname, "series": "letters",
            "series_title": u"Letters", "unit": None, "limit": None,
            "out": value > 4, "min": None, "max": 4.0}


CONTACTS = api.Dataset(
    name="values-contacts",
    title=u"Lab contacts",
    catalog=CONTACT_CATALOG,
    portal_type="LabContact",
    fields=[api.Field("created", u"Created", api.DATE)],
    values=api.Values(name_point, "created"),
)

PLAIN = api.Dataset(
    name="values-plain",
    title=u"Plain contacts",
    catalog=CONTACT_CATALOG,
    portal_type="LabContact",
    fields=[api.Field("created", u"Created", api.DATE)],
)

DATASETS = {"values-contacts": CONTACTS, "values-plain": PLAIN}


class ValuesTestCase(DashboardTestCase):

    def setUp(self):
        super(ValuesTestCase, self).setUp()
        self.as_lab_manager()
        for name, dataset in DATASETS.items():
            self.register(dataset, IDashboardDataset, name)
        for first in VALUES:
            self.add_lab_contact(first)

    def values(self, dataset="values-contacts", **params):
        params["dataset"] = dataset
        return compute.compute("values", params, self.env)

    def test_objects_without_a_value_are_left_out(self):
        answer = self.values()
        self.assertEqual((answer["total"], answer["measured"]), (3, 2))

    def test_points_of_a_series_in_the_order_of_time(self):
        series = self.values()["series"]
        self.assertEqual([serie["key"] for serie in series], ["letters"])
        times = [point["at"] for point in series[0]["points"]]
        self.assertEqual(times, sorted(times))

    def test_a_point_knows_where_it_leads(self):
        point = self.values()["series"][0]["points"][0]
        self.assertTrue(point["url"].startswith(self.portal.absolute_url()))
        self.assertTrue(point["uid"])

    def test_limits_all_points_share_are_those_of_the_series(self):
        serie = self.values()["series"][0]
        self.assertEqual((serie["min"], serie["max"]), (None, 4.0))
        self.assertEqual(serie["label"], u"Letters")

    def test_points_out_of_range_are_counted(self):
        self.assertEqual(self.values()["out"], 2)

    def test_the_most_recent_objects_only(self):
        answer = self.values(limit=1)
        self.assertLessEqual(answer["measured"], 1)

    def test_a_baseline_of_values_that_do_not_vary_tells_none(self):
        answer = self.values(baseline={"min": "2000-01-01"})
        self.assertIsNone(answer["series"][0]["baseline"])
        self.assertEqual((answer["rejected"], answer["warnings"]), (0, 0))

    def test_a_baseline_needs_a_period(self):
        self.assertRaises(api.ValidationError, self.values,
                          baseline={"min": None})

    def test_without_a_baseline_no_rules(self):
        answer = self.values()
        self.assertNotIn("rejected", answer)
        self.assertNotIn("baseline", answer["series"][0])

    def test_a_baseline_costs_its_points(self):
        cost = compute.get_source("values").cost
        params = {"dataset": "values-contacts"}
        self.assertGreater(cost(dict(params, baseline={"min": "$today"})),
                           cost(params))

    def test_a_dataset_without_values(self):
        self.assertRaises(api.ValidationError, self.values, "values-plain")

    def test_the_date_must_be_a_date_field(self):
        self.assertRaises(api.ValidationError, self.values,
                          date_field="getFullname")


class SeriesTestCase(unittest.TestCase):

    def point(self, series, at, low=None, high=None):
        return {"series": series, "series_title": series.upper(), "at": at,
                "unit": u"mg/L", "min": low, "max": high}

    def test_series_keep_the_order_they_come_in(self):
        series = sources.to_values_series([
            self.point("b", "2026-12-02"), self.point("a", "2026-12-01")])
        self.assertEqual([serie["key"] for serie in series], ["b", "a"])

    def test_limits_that_differ_are_none(self):
        series = sources.to_values_series([
            self.point("a", "2026-12-01", high=10.0),
            self.point("a", "2026-12-02", high=12.0)])
        self.assertIsNone(series[0]["max"])
        self.assertEqual(series[0]["unit"], u"mg/L")


class AnalysesTestCase(unittest.TestCase):

    def test_analyses_are_charted_at_the_result_capture_date(self):
        self.assertEqual(builtin.ANALYSES.values.date_field,
                         "getResultCaptureDate")

    def test_samples_carry_no_values(self):
        self.assertIsNone(builtin.SAMPLES.values)

    def test_a_number_from_a_result(self):
        self.assertEqual(results.to_number("12.40"), 12.4)
        self.assertIsNone(results.to_number("< 0.5"))
        self.assertIsNone(results.to_number(""))


class BudgetTestCase(unittest.TestCase):
    """A chart of values wakes its objects; a request charts a few
    hundred of them, not the thousands its budget of searches allows."""
    layer = DASHBOARD_TESTING

    def cost(self, limit):
        return compute.get_cost("values", {"limit": limit})

    def test_the_cost_grows_with_the_points(self):
        self.assertLess(self.cost(10), self.cost(100))
        self.assertLess(self.cost(100), self.cost(500))

    def test_a_limit_that_is_no_number_costs_the_default(self):
        self.assertEqual(self.cost("all"), self.cost(None))
        self.assertEqual(self.cost(10 ** 9), self.cost(sources.MAX_POINTS))

    def test_a_request_charts_a_few_hundred_points(self):
        budget = data.MAX_COST_PER_REQUEST
        self.assertLessEqual(3 * self.cost(sources.MAX_POINTS), budget)
        self.assertGreater(4 * self.cost(sources.MAX_POINTS), budget)
