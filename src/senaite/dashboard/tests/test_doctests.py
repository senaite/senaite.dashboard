# -*- coding: utf-8 -*-
"""The doctests in doctests/, on a site with senaite.dashboard."""

import doctest
import os
import unittest

from plone.testing import layered
from senaite.dashboard.tests.layers import DASHBOARD_TESTING

FLAGS = (doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE |
         doctest.IGNORE_EXCEPTION_DETAIL)

HERE = os.path.dirname(__file__)


def doctest_files():
    folder = os.path.join(HERE, "doctests")
    return sorted(name for name in os.listdir(folder)
                  if name.endswith(".rst"))


def test_suite():
    suite = unittest.TestSuite()
    for name in doctest_files():
        suite.addTest(layered(
            doctest.DocFileSuite(os.path.join("doctests", name),
                                 optionflags=FLAGS),
            layer=DASHBOARD_TESTING))
    return suite
