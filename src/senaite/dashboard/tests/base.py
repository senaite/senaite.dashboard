# -*- coding: utf-8 -*-
"""What the integration tests share: a site, users with roles, and
components registered for one test only."""

import unittest

from bika.lims import api
from plone.app.testing import login
from senaite.dashboard.env import Environment
from senaite.dashboard.tests.layers import DASHBOARD_TESTING
from zope.component import getGlobalSiteManager

# The users every test may act as, with their roles on the site
USERS = {
    "manager": ["LabManager"],
    "analyst": ["Analyst"],
    "contact": ["Client"],
}


def add_user(user_id, roles):
    acl = api.get_tool("acl_users")
    acl.userFolderAddUser(user_id, "secret-" + user_id, roles, [])


class DashboardTestCase(unittest.TestCase):
    """A site with senaite.dashboard and the users of `USERS`."""
    layer = DASHBOARD_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        for user_id, roles in USERS.items():
            add_user(user_id, roles)

    def as_user(self, user_id):
        """Log the user in and return the environment of a request."""
        login(self.portal, user_id)
        return Environment()

    def as_lab_manager(self):
        """Log a lab manager in and keep the environment as `self.env`."""
        self.env = self.as_user("manager")
        return self.env

    def register(self, component, provided, name):
        """Register a utility, e.g. a dataset of an add-on, for the
        test only: it is unregistered again when the test ends."""
        gsm = getGlobalSiteManager()
        gsm.registerUtility(component, provided, name=name)
        self.addCleanup(gsm.unregisterUtility, component, provided,
                        name=name)

    def add_lab_contact(self, firstname, lastname=u"Example"):
        """A lab contact, the objects most test datasets search."""
        container = self.portal.bika_setup.bika_labcontacts
        return api.create(container, "LabContact", Firstname=firstname,
                          Lastname=lastname)
