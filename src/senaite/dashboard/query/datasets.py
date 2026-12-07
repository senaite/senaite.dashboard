# -*- coding: utf-8 -*-
"""What a dataset is made of: fields, columns, spans.

A dataset is the whitelist of the query language: which catalog, which
objects in it, which indexes a filter may touch, what a tile may group
by, which columns a list shows and which spans of time it can measure.
Nothing outside of it can be asked for.

The datasets themselves come from three places: builtin.py has those
senaite.dashboard ships with, add-ons register their own as named
utilities providing IDashboardDataset, and managers define more in the
browser (custom.py). registry.py finds them all.
"""

from bika.lims import api
from collections import OrderedDict
from senaite.dashboard import messagefactory as _
from senaite.dashboard.env import LabOnly
from senaite.dashboard.exceptions import ValidationError
from senaite.dashboard.interfaces import IDashboardDataset
from senaite.dashboard.interfaces import IDashboardDatasetExtension
from senaite.dashboard.query.fields import STATE
from senaite.dashboard.query.fields import is_searched_directly
from senaite.dashboard.query.search import get_index_value
from senaite.dashboard.query.search import get_metadata
from senaite.dashboard.titles import display_title
from zope.component import getUtilitiesFor
from zope.interface import implementer

# Kinds of columns
COL_TEXT = "text"
COL_DATE = "date"
COL_DUE = "due"
COL_STATE = "state"
COL_NUMBER = "number"
COL_PERCENT = "percent"


def index_getter(catalog_id, index):
    """A column getter reading the value an object has in an index.

    For values the catalog indexes but keeps no metadata column for. It
    reads the index, so the object is not woken up.
    """
    def getter(brain):
        return get_index_value(catalog_id, index, brain.getRID())
    return getter


def choice_getter(field, getter=None):
    """A column getter showing the title of the value of a choice field.

    :param getter: reads the raw value; by default the metadata column
        named like the index of the field
    """
    def read(brain):
        if getter is not None:
            return getter(brain)
        return getattr(brain, field.index, None)

    def title(brain):
        value = read(brain)
        return field.get_choice_title(value) if value else None
    return title


class Column(LabOnly):
    """A metadata column a list tile may show.

    :param guard: function(brain, env) deciding per row whether the
        user may read the cell; the cell is empty otherwise
    :param getter: function(brain) returning the value, for a value
        the catalog has no metadata column for. It runs for the shown
        rows only, but may wake up their objects.
    :param lab_only: hide the column from users outside the laboratory
    """

    def __init__(self, name, title, kind=COL_TEXT, guard=None,
                 getter=None, lab_only=False):
        self.name = name
        self.title = title
        self.kind = kind
        self.guard = guard
        self.getter = getter
        self.lab_only = lab_only

    def is_readable(self, brain, env):
        return self.guard is None or self.guard(brain, env)

    def get_value(self, brain):
        if self.getter is not None:
            return self.getter(brain)
        return get_metadata(brain, self.name)

    def describe(self):
        return {
            "name": self.name,
            "title": display_title(self.title),
            "kind": self.kind,
        }


class Span(object):
    """The time between two dates of an object, e.g. turnaround."""

    def __init__(self, name, title, start, end):
        self.name = name
        self.title = title
        self.start = start
        self.end = end

    def describe(self):
        return {
            "name": self.name,
            "title": display_title(self.title),
            "start": self.start,
            "end": self.end,
        }


class Values(object):
    """How the objects of a dataset are measured: one number each, for a
    chart of the values themselves rather than of counts.

    :param point: function(brain, env) returning the point of an object,
        {"value", "text", "series", "series_title", "unit", "limit",
        "out", "min", "max"}, or None for an object without a number or
        whose number the user may not read. It may wake the object up;
        it runs for the objects charted only.
    :param date_field: the date field the points are placed at, unless
        the tile names another
    :param brain_point: function(brain, env) returning the same point
        from the metadata of the catalog, where it has the `columns`;
        then the objects need not be woken up, and a chart may show more
    :param columns: the metadata columns `brain_point` reads
    """

    def __init__(self, point, date_field, brain_point=None, columns=()):
        self.point = point
        self.date_field = date_field
        self.brain_point = brain_point
        self.columns = tuple(columns)

    def reads_catalog(self, catalog_id):
        """Whether the points come from the catalog, which keeps them."""
        if self.brain_point is None:
            return False
        schema = set(api.get_tool(catalog_id).schema())
        return all(column in schema for column in self.columns)

    def get_point_function(self, catalog_id):
        if self.reads_catalog(catalog_id):
            return self.brain_point
        return self.point


class Card(object):
    """How an object shows as a row when a tile is opened.

    :param title: the column of the first line
    :param subtitle: the columns of the second line, joined
    :param detail: columns of which the first with a value is shown on
        the right
    :param note: the column below the detail
    """

    def __init__(self, title, subtitle=(), detail=(), note=None):
        self.title = title
        self.subtitle = list(subtitle)
        self.detail = list(detail)
        self.note = note

    def names(self):
        """The names of all columns of the card."""
        names = [self.title] + self.subtitle + self.detail
        return names + ([self.note] if self.note else [])


class Link(object):
    """The objects of another dataset an object leads to.

    :param dataset: the name of the other dataset
    :param index: the index of the other dataset that holds the value
    :param value: function(brain, dataset) returning the value of the
        object, e.g. its UID
    :param title: what the objects are called below the object
    """

    def __init__(self, dataset, index, value, title=None):
        self.dataset = dataset
        self.index = index
        self.value = value
        self.title = title


def default_card(columns):
    """A card from the columns: the first as title, the next two below
    it and the first date on the right."""
    names = [column.name for column in columns]
    dates = [column.name for column in columns
             if column.kind in (COL_DATE, COL_DUE)]
    texts = [name for name in names[1:] if name not in dates]
    return Card(names[0] if names else "Title", subtitle=texts[:2],
                detail=dates[:1])


@implementer(IDashboardDataset)
class Dataset(LabOnly):
    """Objects of one portal type in one catalog.

    :param name: what a tile refers to the dataset by
    :param fields: the `Field`s a tile may filter and group by
    :param columns: the `Column`s a table may show
    :param spans: the `Span`s a tile may measure
    :param states: workflow states in the order a tile shows them;
        states the workflow has besides follow by name
    :param base_query: what every search starts from, besides the
        portal type
    :param listing: the page of the site that lists the objects, where
        the title of a tile leads
    :param url_column: metadata column with the URL a row leads to,
        for objects that are best seen elsewhere (an analysis in its
        sample)
    :param lab_only: hide the dataset from users outside the
        laboratory
    :param card: the `Card` of an object when a tile is opened; by
        default one made of the first columns
    :param facts: the columns shown of an object opened in a tile; by
        default those of the card
    :param facets: the names of the fields a list in a tile can be
        narrowed by; by default the first two that can be grouped by
    :param sort: (index, "ascending" or "descending") of a list in a
        tile; by default the newest first
    :param children: the `Link` to the objects shown below an object
        opened in a tile, e.g. the analyses of a sample
    :param parent: the `Link` to the object a row opens instead of its
        own, e.g. the sample of an analysis
    :param drill_view: the page, below the site, that lists exactly the
        objects of a part of a tile; by default a plain listing of the
        columns of the dataset
    :param values: the `Values` a chart of numbers reads, for a dataset
        whose objects carry one, such as the result of an analysis
    """

    def __init__(self, name, title, catalog, portal_type, fields,
                 columns=(), spans=(), states=(), base_query=None,
                 listing=None, url_column=None, icon=None,
                 lab_only=False, card=None, facts=(), facets=(),
                 sort=None, children=None, parent=None,
                 drill_view="dashboard-objects", values=None):
        self.name = name
        self.title = title
        self.catalog = catalog
        self.portal_type = portal_type
        self.own_fields = list(fields)
        self.own_columns = list(columns)
        self.own_spans = list(spans)
        self.states = list(states)
        self.base_query = dict(base_query or {})
        self.listing = listing
        self.url_column = url_column
        self.icon = icon
        self.lab_only = lab_only
        self.card = card
        self.facts = list(facts)
        self.facets = list(facets)
        self.sort = sort or ("created", "descending")
        self.children = children
        self.parent = parent
        self.drill_view = drill_view
        self.values = values

    def get_extensions(self):
        return [extension for name, extension
                in getUtilitiesFor(IDashboardDatasetExtension)
                if extension.dataset == self.name]

    def collect(self, attribute):
        """Own items and those of extensions, by name."""
        items = list(getattr(self, "own_" + attribute))
        for extension in self.get_extensions():
            items.extend(getattr(extension, attribute))
        return OrderedDict((item.name, item) for item in items)

    @property
    def fields(self):
        return self.collect("fields")

    @property
    def columns(self):
        return self.collect("columns")

    @property
    def spans(self):
        return self.collect("spans")

    def get_indexes(self):
        """The names of the indexes of the catalog of the dataset."""
        return set(api.get_tool(self.catalog).indexes())

    def offers(self, field, indexes=None):
        """Whether the catalog has what the field needs."""
        if not getattr(field, "needs_index", False):
            return True
        indexes = self.get_indexes() if indexes is None else indexes
        return field.index in indexes

    def is_groupable(self, field, indexes=None):
        """Whether a tile may group by the field: a field of linked
        objects only where this catalog indexes it itself."""
        if field.groupable:
            return True
        indexes = self.get_indexes() if indexes is None else indexes
        return is_searched_directly(field, indexes)

    def get_fields(self, env):
        indexes = self.get_indexes()
        return [field for field in self.fields.values()
                if field.is_available(env) and self.offers(field, indexes)]

    def get_field(self, name, env):
        field = self.fields.get(name)
        if field is None or not field.is_available(env) \
                or not self.offers(field):
            raise ValidationError(_("Unknown field ${name}",
                                    mapping={"name": name}))
        return field

    def get_columns(self, env):
        return [column for column in self.columns.values()
                if column.is_available(env)]

    def get_column(self, name, env):
        column = self.columns.get(name)
        if column is None or not column.is_available(env):
            raise ValidationError(_("Unknown column ${name}",
                                    mapping={"name": name}))
        return column

    def find_columns(self, names, env):
        """The columns of the names the user may see, in their order."""
        columns = self.columns
        return [columns[name] for name in names
                if name in columns and columns[name].is_available(env)]

    def get_card(self, env):
        """The card, without the columns the user may not see."""
        card = self.card or default_card(self.get_columns(env))
        available = {column.name for column
                     in self.find_columns(card.names(), env)}
        return Card(
            card.title if card.title in available else None,
            subtitle=[name for name in card.subtitle if name in available],
            detail=[name for name in card.detail if name in available],
            note=card.note if card.note in available else None)

    def get_facts(self, env):
        """The columns shown of an object opened in a tile."""
        if self.facts:
            return self.find_columns(self.facts, env)
        card = self.get_card(env)
        return self.find_columns(card.names()[1:], env)

    def get_facets(self, env):
        """The fields a list in a tile can be narrowed by."""
        indexes = self.get_indexes()
        fields = [field for field in self.get_fields(env)
                  if self.is_groupable(field, indexes)]
        if self.facets:
            return [field for field in fields if field.name in self.facets]
        return [field for field in fields if field.kind != STATE][:2]

    def get_catalogs(self):
        """The catalogs the answers on the dataset come from: its own,
        and those of the objects its fields link to."""
        catalogs = [self.catalog]
        for field in self.fields.values():
            other = getattr(getattr(field, "dataset", None), "catalog", None)
            if other and other not in catalogs:
                catalogs.append(other)
        return catalogs

    def get_span(self, name):
        span = self.spans.get(name)
        if span is None:
            raise ValidationError(_("Unknown span ${name}",
                                    mapping={"name": name}))
        return span

    def get_states(self):
        """Workflow states in the order of the workflow.

        The curated order comes first, states it does not know follow.
        """
        wf_tool = api.get_tool("portal_workflow")
        known = []
        for workflow in wf_tool.getWorkflowsFor(self.portal_type):
            known.extend(workflow.states.objectIds())
        ordered = [state for state in self.states if state in known]
        return ordered + sorted(set(known) - set(ordered))

    def get_url(self, brain):
        """Where a row leads: the URL column if there is one."""
        if self.url_column:
            return getattr(brain, self.url_column, None) or brain.getURL()
        return brain.getURL()

    def describe_field(self, field, indexes):
        description = field.describe()
        description["groupable"] = self.is_groupable(field, indexes)
        return description

    def describe(self, env):
        portal_url = api.get_url(env.portal)
        indexes = self.get_indexes()
        return {
            "name": self.name,
            "title": display_title(self.title),
            "icon": self.icon,
            "listing": self.listing and "/".join(
                [portal_url, self.listing]),
            "fields": [self.describe_field(f, indexes)
                       for f in self.get_fields(env)],
            "columns": [c.describe() for c in self.get_columns(env)],
            "spans": [s.describe() for s in self.spans.values()],
            "values": self.values and {
                "date_field": self.values.date_field,
                "reads_catalog": self.values.reads_catalog(self.catalog)},
        }


@implementer(IDashboardDatasetExtension)
class DatasetExtension(object):
    """Fields, columns and spans an add-on adds to a dataset."""

    def __init__(self, dataset, fields=(), columns=(), spans=()):
        self.dataset = dataset
        self.fields = list(fields)
        self.columns = list(columns)
        self.spans = list(spans)
