# -*- coding: utf-8 -*-
"""Turn the filters of a tile into a catalog search, and count it.

Every search goes through `searchResults`, so the catalog filters the
results by the permissions of the current user. A tile on a global
dashboard therefore shows each user the numbers of what they may see.

Two things a user may see in the catalog are still kept from them,
the way the listings of SENAITE do: objects for internal use, which
keep the token of their client, and retracted analyses, which tell
that a test was repeated.
"""

from collections import Counter

from bika.lims import api
from bika.lims.interfaces import IInternalUse
from senaite.core.permissions import ViewRetractedAnalyses
from senaite.core.i18n import translate
from senaite.dashboard import messagefactory as _
from senaite.dashboard.exceptions import ValidationError
from senaite.dashboard.query.fields import is_joined
from senaite.dashboard.query.fields import is_searched_directly
from senaite.dashboard.query.fields import to_list
from senaite.dashboard.query.fields import to_query
from senaite.dashboard.query.variables import UNSET
from senaite.dashboard.query.variables import resolve

# Key of the count of objects without a value
NONE = "__none__"

# Marker of samples and analyses for internal use
INTERNAL_USE = IInternalUse.__identifier__

# State of an analysis that was retracted and tested again
RETRACTED = "retracted"

# A filter on linked objects may match at most this many of them; their
# UIDs become one query of the objects linked to them
MAX_LINKED = 10000


def exclude_value(query, index, value):
    """Narrow the query of an index so that it leaves the value out.

    A query of the index set already is narrowed rather than replaced:
    a list of values loses the value, and the value is excluded in any
    case. An object of a keyword index has many values, so one that
    matches the list may still have the value.

    :returns: a new query; the one passed in is left as it is
    """
    query = dict(query)
    current = query.get(index)
    if current is None:
        query[index] = {"not": [value]}
        return query
    if not isinstance(current, dict):
        current = {"query": current}
    current = dict(current)
    if "query" in current:
        # A list emptied this way must still match nothing
        values = [item for item in to_list(current["query"])
                  if item != value]
        current["query"] = values or [NONE]
    current["not"] = to_list(current.get("not")) + [value]
    query[index] = current
    return query


def get_indexes(catalog_id):
    return api.get_tool(catalog_id).indexes()


def restrict(query, dataset, env):
    """The query with what the user must not see left out."""
    indexes = get_indexes(dataset.catalog)
    if not env.is_lab and "object_provides" in indexes:
        query = exclude_value(query, "object_provides", INTERNAL_USE)
    if not env.can(ViewRetractedAnalyses) and "review_state" in indexes:
        query = exclude_value(query, "review_state", RETRACTED)
    return query


def split_filters(dataset, filters, env):
    """The filters on own fields, and those on linked objects.

    :returns: ({field: value}, {(linked dataset, via): {name: value}})
    """
    own = {}
    linked = {}
    indexes = dataset.get_indexes()
    for name, value in filters.items():
        field = dataset.get_field(name, env)
        if not is_joined(field) or is_searched_directly(field, indexes):
            own[field] = value
            continue
        key = (field.dataset, field.via)
        linked.setdefault(key, {})[field.index] = value
    return own, linked


def any_applies(dataset, filters, env):
    """Whether one of the filters narrows the search at all.

    A filter on `$client` does not for a user of the laboratory, and
    linked objects searched without a filter would be all of them.
    """
    for name, value in filters.items():
        field = dataset.get_field(name, env)
        if to_query(field, resolve(value, env)) is not UNSET:
            return True
    return False


def linked_uids(dataset, filters, env):
    """The UIDs of the objects of a dataset matching the filters.

    :raises ValidationError: when more match than one query can take
    """
    results = search(dataset, build_query(dataset, filters, env))
    if len(results) > MAX_LINKED:
        raise ValidationError(_(
            "More than ${count} ${dataset} match the filters; narrow "
            "them down",
            mapping={"count": MAX_LINKED,
                     "dataset": translate(dataset.title)}))
    return [brain.UID for brain in results]


def build_query(dataset, filters, env):
    """Return the catalog query for the filters of a tile.

    A filter on a field of linked objects (see `JoinedField`) becomes a
    search of those objects first; the query then asks for the objects
    linked to the ones found.

    :param filters: {name: value}, values may hold placeholders
    """
    if filters and not isinstance(filters, dict):
        raise ValidationError(_("Filters must be a mapping"))
    query = dict(dataset.base_query)
    query["portal_type"] = dataset.portal_type
    own, linked = split_filters(dataset, filters or {}, env)
    for field, value in own.items():
        index_query = to_query(field, resolve(value, env))
        if index_query is not UNSET:
            query[field.index] = index_query
    for (other, via), other_filters in linked.items():
        if not any_applies(other, other_filters, env):
            continue
        uids = linked_uids(other, other_filters, env)
        # Nothing linked matches: the query must match nothing either
        query[via] = {"query": uids or [NONE]}
    return restrict(query, dataset, env)


def search(dataset, query):
    """Search the catalog of the dataset as the current user."""
    return api.search(query, dataset.catalog)


def get_rids(results):
    """Return the record ids of a result set without loading brains.

    An unsorted search returns a LazyMap whose `_seq` holds the record
    ids (checked against Products.ZCatalog 5.4). Any other result
    (sorted, scored, merged) keeps something else there; then the
    brains tell the ids.
    """
    rids = list(getattr(results, "_seq", None) or [])
    if len(rids) == len(results) and all(
            isinstance(rid, (int, long)) for rid in rids):
        return rids
    return [brain.getRID() for brain in results]


def get_metadata(brain, name):
    """The value of a metadata column of a brain; a method is called."""
    value = getattr(brain, name, None)
    return value() if callable(value) else value


def get_index(catalog_id, name):
    catalog = api.get_tool(catalog_id)
    return catalog._catalog.getIndex(name)


def get_index_value(catalog_id, name, rid):
    """The value an object has in an index, read from the index."""
    return get_index(catalog_id, name).getEntryForObject(rid, None)


def index_values(index, rid):
    """The values an object has in an index, as a list."""
    value = index.getEntryForObject(rid, None)
    values = value if isinstance(value, (list, tuple)) else [value]
    values = [NONE if item in (None, "") else item for item in values]
    return values or [NONE]


def count_values(dataset, rids, field):
    """Count the objects per value of the field.

    The values come from the index, not from the objects or brains.
    """
    index = get_index(dataset.catalog, field.index)
    counts = Counter()
    for rid in rids:
        counts.update(index_values(index, rid))
    return counts
