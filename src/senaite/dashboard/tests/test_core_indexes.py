# -*- coding: utf-8 -*-
"""A site with and without the indexes senaite.core #3103 adds.

The dashboard works on both: without them it searches fields of the
sample through the samples and reads results from the analyses; with
them it searches and groups directly, reads results from the catalog and
offers tiles on results out of range and on who submitted them. Each
test sets the catalog up as it needs it, whatever senaite.core is in.
"""

from bika.lims import api
from senaite.core.catalog import ANALYSIS_CATALOG
from senaite.core.permissions import ViewResults
from senaite.dashboard.library.presets import get_presets
from senaite.dashboard.query import builtin
from senaite.dashboard.query import results
from senaite.dashboard.query import search
from senaite.dashboard.query import sources
from senaite.dashboard.query.registry import get_datasets
from senaite.dashboard.query.states import get_granted_states
from senaite.dashboard.tests.base import DashboardTestCase

INDEXES = (
    ("getSamplePointUID", "FieldIndex"),
    ("getBatchUID", "FieldIndex"),
    ("getDateSampled", "DateIndex"),
    ("is_out_of_range", "BooleanIndex"),
    ("getSubmittedBy", "FieldIndex"),
)

COLUMNS = results.RESULT_COLUMNS

INDEXED_PRESETS = ["analyses-by-sample-point", "analyses-out-of-range",
                   "analyses-to-verify-by-submitter"]


def get_catalog():
    return api.get_tool(ANALYSIS_CATALOG)


def drop_indexes():
    catalog = get_catalog()
    for name, index_type in INDEXES:
        if name in catalog.indexes():
            catalog.delIndex(name)
    for name in COLUMNS:
        if name in catalog.schema():
            catalog.delColumn(name)


def add_indexes():
    catalog = get_catalog()
    for name, index_type in INDEXES:
        if name not in catalog.indexes():
            catalog.addIndex(name, index_type)
    for name in COLUMNS:
        if name not in catalog.schema():
            catalog.addColumn(name)


class FakeBrain(object):
    """A brain of an analysis as the catalog of #3103 keeps it."""

    portal_type = "Analysis"
    getResult = "12.4"
    getUnit = "mg/L"
    getRequestID = "WW-0001"
    getKeyword = "NO3"
    Title = "Nitrate"
    detection_limit = ""
    is_out_of_range = True
    results_range = {"min": 0.0, "max": 10.0}
    UID = "uid"

    def __init__(self, review_state, numeric_result=12.4):
        self.review_state = review_state
        self.numeric_result = numeric_result


class WithoutIndexesTestCase(DashboardTestCase):

    def setUp(self):
        super(WithoutIndexesTestCase, self).setUp()
        drop_indexes()

    def test_fields_that_need_an_index_are_not_offered(self):
        manager = self.as_user("manager")
        names = [field.name for field in builtin.ANALYSES.get_fields(manager)]
        self.assertNotIn("is_out_of_range", names)
        self.assertNotIn("getSubmittedBy", names)
        self.assertIn("samples.getSamplePointUID", names)

    def test_the_sample_point_is_searched_through_the_samples(self):
        manager = self.as_user("manager")
        query = search.build_query(builtin.ANALYSES, {
            "samples.getSamplePointUID": ["x"]}, manager)
        self.assertNotIn("getSamplePointUID", query)
        self.assertIn("getAncestorsUIDs", query)

    def test_analyses_are_not_grouped_by_sample_point(self):
        field = builtin.ANALYSES.fields["samples.getSamplePointUID"]
        self.assertFalse(builtin.ANALYSES.is_groupable(field))

    def test_tiles_on_the_indexes_are_not_in_the_library(self):
        ids = [preset["id"] for preset in get_presets(
            self.as_user("manager"))]
        for preset_id in INDEXED_PRESETS:
            self.assertNotIn(preset_id, ids)

    def test_values_are_read_from_the_analyses(self):
        self.assertFalse(sources.reads_catalog(builtin.ANALYSES))
        self.assertEqual(sources.get_points_limit(
            {"limit": 5000}, builtin.ANALYSES, self.as_user("manager")),
            sources.MAX_POINTS)


class WithIndexesTestCase(DashboardTestCase):

    def setUp(self):
        super(WithIndexesTestCase, self).setUp()
        add_indexes()

    def test_fields_that_need_an_index_are_offered(self):
        manager = self.as_user("manager")
        names = [field.name for field in builtin.ANALYSES.get_fields(manager)]
        self.assertIn("is_out_of_range", names)
        self.assertIn("getSubmittedBy", names)

    def test_who_submitted_is_for_the_laboratory_only(self):
        contact = self.as_user("contact")
        names = [field.name for field in builtin.ANALYSES.get_fields(contact)]
        self.assertNotIn("getSubmittedBy", names)
        self.assertIn("is_out_of_range", names)

    def test_the_sample_point_is_searched_directly(self):
        manager = self.as_user("manager")
        query = search.build_query(builtin.ANALYSES, {
            "samples.getSamplePointUID": ["x"]}, manager)
        self.assertEqual(query["getSamplePointUID"], {"query": ["x"]})
        self.assertNotIn("getAncestorsUIDs", query)

    def test_analyses_are_grouped_by_sample_point(self):
        field = builtin.ANALYSES.fields["samples.getSamplePointUID"]
        self.assertTrue(builtin.ANALYSES.is_groupable(field))
        described = [item for item in builtin.ANALYSES.describe(
            self.as_user("manager"))["fields"]
            if item["name"] == "samples.getSamplePointUID"][0]
        self.assertTrue(described["groupable"])

    def test_tiles_on_the_indexes_are_in_the_library(self):
        ids = [preset["id"] for preset in get_presets(
            self.as_user("manager"))]
        for preset_id in INDEXED_PRESETS:
            self.assertIn(preset_id, ids)

    def test_values_are_read_from_the_catalog(self):
        self.assertTrue(sources.reads_catalog(builtin.ANALYSES))
        self.assertEqual(sources.get_points_limit(
            {"limit": 5000}, builtin.ANALYSES, self.as_user("manager")),
            sources.MAX_CATALOG_POINTS)

    def test_a_client_contact_still_gets_few_points(self):
        self.assertEqual(sources.get_points_limit(
            {"limit": 5000}, builtin.ANALYSES, self.as_user("contact")),
            sources.MAX_POINTS)

    def test_a_point_from_the_catalog(self):
        manager = self.as_user("manager")
        point = results.analysis_brain_point(FakeBrain("verified"), manager)
        self.assertEqual(point["value"], 12.4)
        self.assertEqual(point["text"], u"12.4 mg/L")
        self.assertEqual((point["min"], point["max"]), (0.0, 10.0))
        self.assertTrue(point["out"])

    def test_a_result_that_is_no_number_is_no_point(self):
        manager = self.as_user("manager")
        self.assertIsNone(results.analysis_brain_point(
            FakeBrain("verified", numeric_result=None), manager))


class ResultPermissionTestCase(DashboardTestCase):
    """Who may read a result without the analysis being woken up."""

    def granted(self, *roles):
        return get_granted_states("Analysis", ViewResults, set(roles))

    def test_an_analyst_reads_results_in_every_state_of_the_lab(self):
        states = self.granted("Analyst")
        for state in ("unassigned", "assigned", "to_be_verified",
                      "verified", "published"):
            self.assertIn(state, states)

    def test_a_state_that_acquires_the_permission_is_asked_of_the_object(
            self):
        self.assertNotIn("registered", self.granted("Analyst"))

    def test_lab_roles_without_the_permission_are_asked_of_the_object(self):
        self.assertEqual(self.granted("Preserver"), frozenset())
        self.assertEqual(self.granted("SamplingCoordinator"), frozenset())

    def test_a_client_contact_is_asked_of_the_object(self):
        # Owner is a local role of a client contact on their client
        self.assertEqual(self.granted("Client", "Authenticated"),
                         frozenset())


class ReferenceAnalysesTestCase(DashboardTestCase):
    """Controls and blanks on worksheets, for control charts."""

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
