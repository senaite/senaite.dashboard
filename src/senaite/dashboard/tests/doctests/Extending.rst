Extending senaite.dashboard
===========================

The examples of "Extending" in the README, run. An add-on builds on
`senaite.dashboard.api` only; when a name or an argument there changes,
this test fails, and the README has to change with it.

    >>> from bika.lims import api as lims_api
    >>> from plone.app.testing import TEST_USER_ID
    >>> from plone.app.testing import login
    >>> from plone.app.testing import setRoles
    >>> from senaite.core.catalog import SETUP_CATALOG
    >>> from senaite.dashboard import api
    >>> from senaite.dashboard import messagefactory as _
    >>> from senaite.dashboard.interfaces import IDashboardDataSource
    >>> from senaite.dashboard.interfaces import IDashboardDataset
    >>> from senaite.dashboard.interfaces import IDashboardDatasetExtension
    >>> from senaite.dashboard.interfaces import IDashboardPresetProvider
    >>> from senaite.dashboard.library.presets import get_presets
    >>> from senaite.dashboard.query.compute import compute
    >>> from senaite.dashboard.query.compute import describe_sources
    >>> from zope.component import getGlobalSiteManager
    >>> from zope.component import getUtility

    >>> portal = layer["portal"]
    >>> setRoles(portal, TEST_USER_ID, ["LabManager"])
    >>> login(portal, "test-user")
    >>> env = api.Environment()
    >>> registry = getGlobalSiteManager()


A dataset
---------

A dataset names a catalog and a type, the fields a tile may filter and
group by and the columns a table may show:

    >>> INSTRUMENTS = api.Dataset(
    ...     name="instruments",
    ...     title=_("Instruments"),
    ...     catalog=SETUP_CATALOG,
    ...     portal_type="Instrument",
    ...     lab_only=True,
    ...     fields=[api.Field("review_state", _("Status"), api.STATE),
    ...             api.Field("created", _("Created"), api.DATE)],
    ...     columns=[api.Column("Title", _("Instrument"))],
    ... )

An add-on registers it as a named utility, which the README does in
ZCML:

    >>> registry.registerUtility(
    ...     INSTRUMENTS, IDashboardDataset, name="instruments")

Tiles count on it like on any other dataset:

    >>> instruments = portal.bika_setup.bika_instruments
    >>> pH_meter = lims_api.create(instruments, "Instrument",
    ...                            title="pH meter")
    >>> compute("count", {"dataset": "instruments"}, env)["value"]
    1


Extending a dataset
-------------------

A field of kind `choice` has a fixed list of values with titles. An
extension adds fields and columns to a dataset of somebody else:

    >>> PRINTED = api.Field("getPrinted", _("Printed"), api.CHOICE,
    ...                     choices=[("0", _("Not printed")),
    ...                              ("1", _("Printed")),
    ...                              ("2", _("Printed, then republished"))])

    >>> SAMPLES = api.DatasetExtension(
    ...     "samples",
    ...     fields=[PRINTED],
    ...     columns=[api.Column("getClientOrderNumber", _("Order number")),
    ...              api.Column("getPrinted", _("Printed"),
    ...                         getter=api.choice_getter(PRINTED))],
    ... )
    >>> registry.registerUtility(
    ...     SAMPLES, IDashboardDatasetExtension, name="my.addon.samples")

    >>> samples = getUtility(IDashboardDataset, name="samples")
    >>> samples.get_field("getPrinted", env).kind
    'choice'
    >>> samples.get_column("getClientOrderNumber", env).name
    'getClientOrderNumber'

    >>> registry.unregisterUtility(
    ...     SAMPLES, IDashboardDatasetExtension, name="my.addon.samples")
    True


Fields of linked objects
------------------------

A `JoinedField` offers a field of another dataset, whose objects are
linked by an index holding their UIDs:

    >>> point = api.JoinedField(samples, "getSamplePointUID",
    ...                         "getAncestorsUIDs", _("Sample"))
    >>> point.name
    'samples.getSamplePointUID'
    >>> point.groupable
    False

With `direct=True` the catalog of the dataset may index the field
itself; the analyses use it where it does, and search the samples
first where it does not:

    >>> api.JoinedField(samples, "getSamplePointUID", "getAncestorsUIDs",
    ...                 _("Sample"), direct=True).direct
    True

A field that needs an index is only offered where the catalog has it:

    >>> SERIALS = api.Dataset(
    ...     name="instrument-serials",
    ...     title=_("Instruments"),
    ...     catalog=SETUP_CATALOG,
    ...     portal_type="Instrument",
    ...     fields=[
    ...         api.Field("created", _("Created"), api.DATE),
    ...         api.Field("getSerialNo", _("Serial number"), api.TEXT,
    ...                   needs_index=True),
    ...     ],
    ... )
    >>> [field.name for field in SERIALS.get_fields(env)]
    ['created']


Values
------

A dataset whose objects carry a number gives it `values`: a function
returning the point of an object, and the date field the points are
placed at. The age of an instrument in days is such a number:

    >>> def age_point(brain, env):
    ...     return {"value": 3.0, "text": u"3 days", "label": brain.Title,
    ...             "series": "age", "series_title": u"Age", "unit": None,
    ...             "limit": None, "out": False, "min": None, "max": None}

    >>> AGES = api.Dataset(
    ...     name="instrument-ages",
    ...     title=_("Instruments"),
    ...     catalog=SETUP_CATALOG,
    ...     portal_type="Instrument",
    ...     fields=[api.Field("created", _("Created"), api.DATE)],
    ...     values=api.Values(age_point, "created"),
    ... )
    >>> registry.registerUtility(
    ...     AGES, IDashboardDataset, name="instrument-ages")
    >>> answer = compute("values", {"dataset": "instrument-ages"}, env)
    >>> answer["measured"], answer["series"][0]["label"]
    (1, u'Age')
    >>> registry.unregisterUtility(
    ...     AGES, IDashboardDataset, name="instrument-ages")
    True

The library builds a tile of values with `api.values`, with limits of
its own where the objects have no specification:

    >>> tile = api.values(_("Age"), api.tile_params("instrument-ages", {}),
    ...                   high=365)
    >>> tile["type"], tile["source"], tile["options"]
    ('values', 'values', {'max': 365})


Cards and links
---------------

How an object shows when a tile is opened is up to the dataset. The
samples of senaite.dashboard are set up so:

    >>> card = api.Card("getId",
    ...                 subtitle=["getClientTitle", "getSampleTypeTitle"],
    ...                 detail=["getDueDate"], note="getProgress")
    >>> children = api.Link("analyses", "getAncestorsUIDs",
    ...                     lambda brain, dataset: brain.UID,
    ...                     title=_("Analyses"))
    >>> card.names()
    ['getId', 'getClientTitle', 'getSampleTypeTitle', 'getDueDate',
     'getProgress']
    >>> samples.children.index == children.index
    True


A data source
-------------

A data source subclasses `DataSource`, declares its parameters by kind
and checks them further in `clean`:

    >>> class CalibrationSource(api.DataSource):
    ...     """Instruments whose calibration expires within some days."""
    ...     title = _("Calibration due")
    ...     output = "scalar"
    ...     params = api.with_dataset({"days": api.NUMBER})
    ...
    ...     def clean(self, params):
    ...         if params.get("days", 30) > 365:
    ...             raise api.ValidationError(_("At most a year ahead"))
    ...         return params
    ...
    ...     def __call__(self, params, env):
    ...         dataset = getUtility(IDashboardDataset, params["dataset"])
    ...         query = api.build_query(dataset, params.get("filters"), env)
    ...         count = len(api.search(dataset, query))
    ...         return {"value": count}

    >>> source = CalibrationSource()
    >>> registry.registerUtility(
    ...     source, IDashboardDataSource, name="calibration")

    >>> compute("calibration", {"dataset": "instruments", "days": 30},
    ...         env)["value"]
    1
    >>> compute("calibration", {"dataset": "instruments", "days": 400}, env)
    Traceback (most recent call last):
    ...
    ValidationError: At most a year ahead

    >>> registry.unregisterUtility(
    ...     source, IDashboardDataSource, name="calibration")
    True


The tile library
----------------

A preset provider adds tiles to the library, made with the builders
the library itself is made of, in categories of its own:

    >>> class MyPresets(object):
    ...     categories = [("instruments", _("Instruments"))]
    ...
    ...     def __call__(self, env):
    ...         return api.to_presets("instruments", [
    ...             ("instruments-all", _("All instruments"),
    ...              api.kpi(_("Instruments"),
    ...                      api.tile_params("instruments", {}))),
    ...         ])

    >>> provider = MyPresets()
    >>> registry.registerUtility(
    ...     provider, IDashboardPresetProvider, name="my.addon")
    >>> [preset["id"] for preset in get_presets(env)
    ...  if preset["category"] == "instruments"]
    ['instruments-all']
    >>> registry.unregisterUtility(
    ...     provider, IDashboardPresetProvider, name="my.addon")
    True

    >>> registry.unregisterUtility(
    ...     INSTRUMENTS, IDashboardDataset, name="instruments")
    True


What the README names
---------------------

Every `api.<name>` the README uses in its code is in
`senaite.dashboard.api` (`api.py`, the module, is no name of it):

    >>> import os
    >>> import re
    >>> import senaite.dashboard
    >>> root = os.path.dirname(senaite.dashboard.__file__)
    >>> readme_path = os.path.join(root, "..", "..", "..", "README.rst")
    >>> readme = open(readme_path).read()
    >>> names = sorted(set(re.findall(
    ...     r"\bapi\.([A-Za-z_]+)(?![\w`.])", readme)))
    >>> [name for name in names if not hasattr(api, name)]
    []

and every interface its ZCML names is one of senaite.dashboard:

    >>> from senaite.dashboard import interfaces
    >>> provided = re.findall(
    ...     r'provides="senaite\.dashboard\.interfaces\.(\w+)"', readme)
    >>> [name for name in provided if not hasattr(interfaces, name)]
    []

The table of outputs names the output of every data source there is:

    >>> outputs = set(re.findall(r"^`(\w+)`\s{2,}", readme, re.M))
    >>> sorted(source["output"] for source in describe_sources()
    ...        if source["output"] not in outputs)
    []
