# -*- coding: utf-8 -*-
"""Controls and blanks on worksheets, charted against their reference
sample: the dataset behind a control chart."""

from senaite.dashboard.query import builtin
from senaite.dashboard.query.registry import get_datasets
from senaite.dashboard.query.results import to_reference_point
from senaite.dashboard.tests.base import DashboardTestCase
from senaite.dashboard.tests.test_core_indexes import add_indexes
from senaite.dashboard.tests.test_core_indexes import drop_indexes


class FakeBrain(object):
    """A brain of a reference analysis."""

    getKeyword = "NO3"
    getReferenceAnalysesGroupID = "QC-0001-001"


POINT = {"value": 9.8, "text": u"9.8 mg/L", "label": "WS-0001",
         "series": "NO3", "series_title": u"Nitrate", "unit": u"mg/L",
         "limit": None, "out": False, "min": 9.0, "max": 11.0}


class ReferencePointTestCase(DashboardTestCase):
    """One series per analysis and reference sample."""

    def point(self, brain=None, uid="ref-1", title=u"Control 10 mg/L"):
        return to_reference_point(POINT, brain or FakeBrain(), uid,
                                  "R-0001", title)

    def test_a_series_per_analysis_and_reference_sample(self):
        self.assertEqual(self.point()["series"], u"NO3-ref-1")
        self.assertNotEqual(self.point()["series"],
                            self.point(uid="ref-2")["series"])

    def test_the_title_names_the_reference_sample(self):
        self.assertEqual(self.point()["series_title"],
                         u"Nitrate, Control 10 mg/L")

    def test_the_label_is_the_group_on_the_worksheet(self):
        self.assertEqual(self.point()["label"], u"QC-0001-001")

    def test_without_a_group_the_label_is_the_reference_sample(self):
        brain = FakeBrain()
        brain.getReferenceAnalysesGroupID = None
        self.assertEqual(self.point(brain)["label"], u"R-0001")

    def test_value_and_range_stay(self):
        point = self.point()
        self.assertEqual((point["value"], point["min"], point["max"]),
                         (9.8, 9.0, 11.0))

    def test_the_point_of_the_analysis_is_left_as_it_was(self):
        self.point()
        self.assertEqual(POINT["series"], "NO3")


class ReferenceAnalysesTestCase(DashboardTestCase):
    """The dataset, for the laboratory only."""

    def test_for_the_laboratory_only(self):
        names = [dataset.name for dataset
                 in get_datasets(self.as_user("contact"))]
        self.assertNotIn("reference-analyses", names)

    def test_charted_as_values(self):
        description = builtin.REFERENCE_ANALYSES.describe(
            self.as_user("manager"))
        self.assertEqual(description["values"]["date_field"],
                         "getResultCaptureDate")

    def test_out_of_range_only_where_indexed(self):
        drop_indexes()
        manager = self.as_user("manager")
        names = [field.name for field in
                 builtin.REFERENCE_ANALYSES.get_fields(manager)]
        self.assertNotIn("is_out_of_range", names)
        add_indexes()
        names = [field.name for field in
                 builtin.REFERENCE_ANALYSES.get_fields(manager)]
        self.assertIn("is_out_of_range", names)
