# -*- coding: utf-8 -*-
"""Requests an attacker would send, and what the dashboard does with them.

Taken from a review against a laboratory with data of two clients: a
client contact asking for the other client's samples, results that are
not theirs to read, the catalog behind the datasets, more work than a
request may cause, a change from another site, and stored text meant
to run as code in the page.
"""

import json
import unittest

from senaite.dashboard import api
from senaite.dashboard.browser.view import DashboardView
from senaite.dashboard.dashboards import model
from senaite.dashboard.query import search
from senaite.dashboard.query.builtin import ANALYSES
from senaite.dashboard.query.builtin import SAMPLES
from senaite.dashboard.query.compute import compute
from senaite.dashboard.query.sources import MAX_POINTS
from senaite.dashboard.routes import data
from senaite.dashboard.routes.base import check_post
from senaite.dashboard.routes.base import parse_body
from senaite.dashboard.tests.base import DashboardTestCase
from senaite.dashboard.tests.test_core_indexes import add_indexes
from senaite.dashboard.tests.test_core_indexes import drop_indexes
from senaite.jsonapi.exceptions import BadRequestError
from senaite.jsonapi.exceptions import ForbiddenError


class FilterAttackTestCase(DashboardTestCase):
    """Parameters of a tile that would reach past the dataset."""

    def count(self, params, user="contact"):
        return compute("count", params, self.as_user(user))

    def assertRefused(self, params, user="contact", source="count"):
        self.assertRaises(api.ValidationError, compute, source, params,
                          self.as_user(user))

    def test_indexes_outside_the_dataset_are_refused(self):
        for index in ("allowedRolesAndUsers", "path", "UID",
                      "object_provides", "portal_type"):
            self.assertRefused({"dataset": "samples",
                                "filters": {index: ["x"]}})

    def test_filter_values_must_be_text(self):
        self.assertRefused({"dataset": "samples", "filters": {
            "getClientUID": [{"query": "x"}]}})

    def test_a_raw_catalog_query_does_not_reach_the_catalog(self):
        query = search.build_query(SAMPLES, {"getClientUID": {
            "query": ["x"], "operator": "or", "range": "min"}},
            self.as_user("contact"))
        self.assertNotIn("getClientUID", query)

    def test_a_date_filter_keeps_its_bounds_only(self):
        query = search.build_query(SAMPLES, {"created": {
            "min": "$today", "operator": "or", "not": ["x"]}},
            self.as_user("contact"))
        self.assertEqual(sorted(query["created"]), ["query", "range"])

    def test_code_in_a_placeholder_is_refused(self):
        self.assertRefused({"dataset": "samples", "filters": {
            "created": {"min": "$__import__('os')"}}})

    def test_lab_only_fields_are_refused_to_client_contacts(self):
        for index in ("getAnalyst", "getInstrumentUID"):
            self.assertRefused({"dataset": "analyses",
                                "filters": {index: ["x"]}})
        self.assertEqual(self.count({"dataset": "analyses", "filters": {
            "getAnalyst": ["x"]}}, user="manager")["value"], 0)

    def test_lab_only_datasets_are_refused_to_client_contacts(self):
        self.assertRefused({"dataset": "worksheets"})

    def test_a_dataset_is_named_not_found_by_path(self):
        for name in ("../../acl_users", "portal_catalog", "custom-",
                     "custom-../x", ""):
            self.assertRefused({"dataset": name})

    def test_a_list_sorts_by_dates_and_shows_its_columns_only(self):
        self.assertRefused({"dataset": "samples", "sort_on": "getClientUID"},
                           source="list")
        self.assertRefused({"dataset": "analyses",
                            "columns": ["allowedRolesAndUsers"]},
                           source="list")

    def test_linked_objects_are_searched_as_the_user(self):
        # Through the samples, as a site without the indexes of
        # senaite.core #3103 does
        drop_indexes()
        searched = []

        def record(dataset, query):
            searched.append((dataset.name, query))
            return []

        original = search.search
        search.search = record
        try:
            query = search.build_query(ANALYSES, {
                "samples.getSamplePointUID": ["x"]}, self.as_user("contact"))
        finally:
            search.search = original
        name, linked = searched[0]
        self.assertEqual(name, "samples")
        # What the user must not see is left out of the samples too
        self.assertEqual(linked["object_provides"],
                         {"not": [search.INTERNAL_USE]})
        # No sample matched: the analyses must not match either
        self.assertEqual(query["getAncestorsUIDs"], {"query": [search.NONE]})

    def test_a_field_of_the_sample_searched_directly_keeps_out_internal_use(
            self):
        # Directly, as a site with the indexes of senaite.core #3103 does
        add_indexes()
        query = search.build_query(ANALYSES, {
            "samples.getSamplePointUID": ["x"]}, self.as_user("contact"))
        self.assertEqual(query["getSamplePointUID"], {"query": ["x"]})
        self.assertEqual(query["object_provides"],
                         {"not": [search.INTERNAL_USE]})


class BudgetAttackTestCase(DashboardTestCase):
    """More work in one request than an instance should do for anybody."""

    def tiles(self, count, source="values", **params):
        params.setdefault("dataset", "analyses")
        return {"tiles": [{"id": "t%d" % index, "source": source,
                           "params": dict(params)}
                          for index in range(count)]}

    def test_sixty_charts_of_many_values_are_refused(self):
        self.assertRaises(api.ValidationError, data.data_tiles,
                          self.tiles(60, limit=MAX_POINTS))

    def test_a_few_charts_of_values_pass(self):
        self.assertEqual(
            len(data.data_tiles(self.tiles(3, limit=MAX_POINTS))), 3)

    def test_more_tiles_than_a_dashboard_holds_are_refused(self):
        self.assertRaises(api.ValidationError, data.data_tiles,
                          self.tiles(model.MAX_TILES + 1, source="count"))

    def test_filters_on_linked_objects_count_against_the_budget(self):
        tiles = self.tiles(model.MAX_TILES, source="count", filters={
            "samples.getSamplePointUID": ["x"],
            "samples.getBatchUID": ["y"]})
        plain = self.tiles(model.MAX_TILES, source="count")
        cost = sum(data.get_cost(tile["source"], tile["params"])
                   for tile in tiles["tiles"])
        plain_cost = sum(data.get_cost(tile["source"], tile["params"])
                         for tile in plain["tiles"])
        self.assertGreater(cost, plain_cost)


class FakeRequest(object):

    def __init__(self, **headers):
        self.headers = headers

    def getHeader(self, name):
        return self.headers.get(name)


class RequestAttackTestCase(DashboardTestCase):
    """A change sent from another site, or as something else than JSON."""

    def test_a_form_post_is_refused(self):
        for content_type in ("text/plain", "application/x-www-form-urlencoded",
                             "multipart/form-data", None):
            self.assertRaises(BadRequestError, check_post,
                              FakeRequest(**{"Content-Type": content_type}))

    def test_a_change_from_another_site_is_refused(self):
        request = FakeRequest(**{"Content-Type": "application/json",
                                 "Origin": "https://evil.example"})
        self.assertRaises(ForbiddenError, check_post, request)

    def test_a_change_from_the_site_itself_passes(self):
        check_post(FakeRequest(**{
            "Content-Type": "application/json; charset=utf-8",
            "Origin": self.portal.absolute_url()}))

    def test_a_body_must_be_a_json_object(self):
        for text in ("[1, 2]", "\"text\"", "{", "null"):
            self.assertRaises(BadRequestError, parse_body, text)


class StoredContentTestCase(unittest.TestCase):
    """Text a user stores, meant to run as code in the page."""

    EVIL = u'</script><script>alert(1)</script><img src=x onerror=alert(2)>'

    def test_a_tile_keeps_its_known_fields_only(self):
        tile = model.clean_tile({
            "type": "note", "title": self.EVIL, "onload": "alert(1)",
            "options": {"text": self.EVIL}, "layout": {"w": 4, "h": 3}})
        self.assertEqual(sorted(tile), ["id", "layout", "options", "params",
                                        "source", "title", "type"])

    def test_a_tile_too_large_is_refused(self):
        self.assertRaises(api.ValidationError, model.clean_tile, {
            "type": "note", "options": {"text": u"x" * model.MAX_TILE_SIZE}})

    def test_the_start_data_cannot_end_its_script_element(self):
        view = DashboardView.__new__(DashboardView)
        view.get_bootstrap = lambda: {"title": self.EVIL}
        text = view.get_bootstrap_json()
        self.assertNotIn("<", text)
        self.assertEqual(json.loads(text)["title"], self.EVIL)
