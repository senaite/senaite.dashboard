# -*- coding: utf-8 -*-
"""The CSRF protection of plone.protect on the routes that change something."""

import json
import re
from urllib2 import HTTPError

import transaction
from plone.testing.zope import Browser
from senaite.dashboard.tests.base import DashboardTestCase

RX_TOKEN = re.compile(r"id=\"protect-script\"[^>]*data-token=\"([^\"]+)\"")


class CSRFTestCase(DashboardTestCase):
    """Requests of a logged-in user, through the publisher."""

    def setUp(self):
        super(CSRFTestCase, self).setUp()
        transaction.commit()
        self.url = self.portal.absolute_url()

    def get_browser(self, **headers):
        browser = Browser(self.layer["app"])
        browser.addHeader("Authorization", "Basic manager:secret-manager")
        for name, value in headers.items():
            browser.addHeader(name.replace("_", "-"), value)
        return browser

    def get_token(self):
        """The token the script reads from the dashboard page"""
        browser = self.get_browser()
        browser.open(self.url + "/senaite-dashboard")
        return RX_TOKEN.search(browser.contents).group(1)

    def create_dashboard(self, browser):
        url = self.url + "/@@API/senaite/v1/dashboard/new"
        browser.post(url, json.dumps({"title": "Mine"}), "application/json")

    def get_titles(self):
        browser = self.get_browser()
        browser.open(self.url + "/@@API/senaite/v1/dashboard/list")
        return browser.contents

    def test_a_change_without_the_token_is_refused(self):
        browser = self.get_browser()
        self.assertRaises(HTTPError, self.create_dashboard, browser)
        self.assertNotIn("Mine", self.get_titles())

    def test_a_change_with_the_token_is_stored(self):
        browser = self.get_browser(X_CSRF_TOKEN=self.get_token())
        self.create_dashboard(browser)
        self.assertIn("Mine", self.get_titles())

    def test_a_change_with_a_wrong_token_is_refused(self):
        browser = self.get_browser(X_CSRF_TOKEN="0" * 40)
        self.assertRaises(HTTPError, self.create_dashboard, browser)
        self.assertNotIn("Mine", self.get_titles())
