# -*- coding: utf-8 -*-
"""Filtering objects by a field of the objects they are linked to."""

import unittest

from bika.lims import api as lims_api
from plone.app.testing import TEST_USER_ID
from plone.app.testing import login
from plone.app.testing import setRoles
from senaite.core.catalog import CONTACT_CATALOG
from senaite.dashboard import api
from senaite.dashboard.interfaces import IDashboardDataset
from senaite.dashboard.query import builtin
from senaite.dashboard.query import compute
from senaite.dashboard.query import search
from senaite.dashboard.query import sources
from senaite.dashboard.query import vocabularies
from senaite.dashboard.tests.layers import DASHBOARD_TESTING
from zope.component import getGlobalSiteManager

# Lab contacts, and the same lab contacts once more, linked by their
# own UID: the smallest pair of datasets where one links to the other
PEOPLE = api.Dataset(
    name="join-people",
    title=u"People",
    catalog=CONTACT_CATALOG,
    portal_type="LabContact",
    fields=[api.Field("getFullname", u"Name", api.TEXT)],
)

CONTACTS = api.Dataset(
    name="join-contacts",
    title=u"Contacts",
    catalog=CONTACT_CATALOG,
    portal_type="LabContact",
    fields=[
        api.Field("created", u"Created", api.DATE),
        api.JoinedField(PEOPLE, "getFullname", "UID", u"Person"),
    ],
)

DATASETS = {"join-people": PEOPLE, "join-contacts": CONTACTS}


class JoinTestCase(unittest.TestCase):
    layer = DASHBOARD_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["LabManager"])
        login(self.portal, "test-user")
        self.env = api.Environment()
        for name, dataset in DATASETS.items():
            getGlobalSiteManager().registerUtility(
                dataset, IDashboardDataset, name=name)
        container = self.portal.bika_setup.bika_labcontacts
        for first, last in ((u"Tomas", u"Weber"), (u"Marta", u"Ruiz")):
            lims_api.create(container, "LabContact", Firstname=first,
                            Lastname=last)

    def tearDown(self):
        for name, dataset in DATASETS.items():
            getGlobalSiteManager().unregisterUtility(
                dataset, IDashboardDataset, name=name)

    def count(self, filters):
        query = search.build_query(CONTACTS, filters, self.env)
        return len(search.search(CONTACTS, query))

    def test_a_filter_on_the_linked_objects(self):
        self.assertEqual(
            self.count({"join-people.getFullname": ["Tomas"]}), 1)

    def test_nothing_linked_matches_nothing(self):
        self.assertEqual(
            self.count({"join-people.getFullname": ["Nobody"]}), 0)

    def test_a_linked_filter_that_does_not_apply_is_left_out(self):
        # `$client` is unset for a user of the laboratory
        self.assertEqual(
            self.count({"join-people.getFullname": "$client"}), 2)

    def test_own_and_linked_filters_together(self):
        self.assertEqual(self.count({
            "join-people.getFullname": ["Tomas", "Marta"],
            "created": {"min": "$today"},
        }), 2)

    def test_too_many_linked_objects(self):
        limit = search.MAX_LINKED
        search.MAX_LINKED = 1
        try:
            self.assertRaises(
                api.ValidationError, self.count,
                {"join-people.getFullname": ["Tomas", "Marta"]})
        finally:
            search.MAX_LINKED = limit

    def test_a_linked_field_is_not_for_grouping(self):
        field = CONTACTS.get_field("join-people.getFullname", self.env)
        self.assertFalse(field.groupable)
        self.assertEqual(field.describe()["group"], u"Person")

    def test_its_choices_are_those_of_the_linked_field(self):
        field = CONTACTS.get_field("join-people.getFullname", self.env)
        values = [choice["value"] for choice
                  in vocabularies.get_choices(field, CONTACTS, self.env)]
        self.assertEqual(sorted(values), ["Marta", "Tomas"])

    def test_a_count_tile_with_a_linked_filter(self):
        answer = compute.compute("count", {
            "dataset": "join-contacts",
            "filters": {"join-people.getFullname": ["Marta"]},
        }, self.env)
        self.assertEqual(answer["value"], 1)


class AnalysesOfSamplesTestCase(unittest.TestCase):
    """The analyses offer fields of their sample."""

    def test_sample_point_batch_and_date_sampled(self):
        names = [name for name in builtin.ANALYSES.fields
                 if name.startswith("samples.")]
        self.assertEqual(names, ["samples.getSamplePointUID",
                                 "samples.getBatchUID",
                                 "samples.getDateSampled"])

    def test_answers_change_with_the_samples(self):
        self.assertEqual(builtin.ANALYSES.get_catalogs(),
                         [builtin.ANALYSIS_CATALOG, builtin.SAMPLE_CATALOG])


class LinkedCostTestCase(unittest.TestCase):
    """Each linked dataset searched first counts against the budget."""
    layer = DASHBOARD_TESTING

    def test_a_linked_filter_costs_a_scan(self):
        plain = compute.get_cost("count", {"filters": {"created": {}}})
        linked = compute.get_cost("count", {"filters": {
            "samples.getSamplePointUID": ["x"],
            "samples.getBatchUID": ["y"]}})
        self.assertEqual(linked - plain, sources.SCAN_COST)

    def test_filters_that_are_no_mapping_cost_nothing_more(self):
        self.assertEqual(compute.get_cost("count", {"filters": "x"}), 1)
