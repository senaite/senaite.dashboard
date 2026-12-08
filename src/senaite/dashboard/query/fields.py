# -*- coding: utf-8 -*-
"""The fields of a dataset: what a tile may filter and group by.

A field names a catalog index and says what kind of values it holds.
The kind decides how a filter value becomes a catalog query, where the
choices for the tile editor come from, and how a raw index value is
shown to the user.
"""

from bika.lims import api
from senaite.core.api import dtime
from senaite.core.i18n import translate
from senaite.dashboard import messagefactory as _
from senaite.dashboard.env import LabOnly
from senaite.dashboard.exceptions import ValidationError
from senaite.dashboard.query.variables import UNSET
from senaite.dashboard.titles import display_title

# Kinds of fields
STATE = "state"
REFERENCE = "reference"
USER = "user"
KEYWORD = "keyword"
DATE = "date"
BOOLEAN = "boolean"
TEXT = "text"
CHOICE = "choice"

# A filter on a list of values is one OR query; this caps its length
MAX_FILTER_VALUES = 100


class Field(LabOnly):
    """A catalog index a tile may filter or group by.

    :param index: the catalog index
    :param title: message id shown in the tile editor
    :param kind: one of the kinds above
    :param portal_type: for references, the type the UIDs point to
    :param groupable: whether a tile may group by this field
    :param lab_only: hide the field from users outside the laboratory
    :param choices: for choices, the values and their titles (message
        ids) in the order they are offered and grouped in
    :param needs_index: offer the field only where the catalog has the
        index, for an index a version of senaite.core may not have yet
    """

    def __init__(self, index, title, kind, portal_type=None,
                 groupable=True, lab_only=False, choices=(),
                 needs_index=False):
        self.index = index
        self.title = title
        self.kind = kind
        self.portal_type = portal_type
        self.groupable = groupable and kind != DATE
        self.lab_only = lab_only
        self.choices = list(choices)
        self.needs_index = needs_index

    @property
    def name(self):
        return self.index

    def get_choice_values(self):
        return [value for value, title in self.choices]

    def get_choice_title(self, value):
        """The translated title of a value of a choice field."""
        titles = dict(self.choices)
        if value not in titles:
            return api.safe_unicode(value)
        return translate(titles[value], to_utf8=False)

    def describe(self):
        return {
            "name": self.name,
            "title": display_title(self.title),
            "kind": self.kind,
            "groupable": self.groupable,
        }


class JoinedField(Field):
    """A field of the objects another dataset holds, that the objects of
    this one are linked to: the sample point of the sample of an
    analysis.

    A tile filters by it in two searches: the linked objects that match
    the filter first, as the current user, then the objects of this
    dataset linked to one of them. It cannot group by it, which would
    need the linked object of every object counted.

    :param dataset: the linked `Dataset`
    :param index: the index of the field in the linked dataset
    :param via: the index of this dataset holding the UIDs of the
        linked objects, e.g. `getAncestorsUIDs` of an analysis
    :param group: what the linked objects are called, shown next to the
        title of the field
    :param direct: whether this dataset's catalog may index the field
        itself, under the same name (the analyses of senaite.core with
        #3103); where it does, the field is searched there in one search
        and can be grouped by

    The title, kind and choices are those of the linked field when this
    one is declared. An extension that replaces the linked field later
    changes what `linked_field` returns, and so the values offered, but
    not these.
    """

    def __init__(self, dataset, index, via, group, direct=False):
        field = dataset.fields[index]
        super(JoinedField, self).__init__(
            index, field.title, field.kind, portal_type=field.portal_type,
            groupable=False, lab_only=field.lab_only,
            choices=field.choices)
        self.dataset = dataset
        self.via = via
        self.group = group
        self.direct = direct

    @property
    def linked_field(self):
        """The field of the linked dataset, add-ons' extensions included."""
        return self.dataset.fields[self.index]

    @property
    def name(self):
        return "{}.{}".format(self.dataset.name, self.index)

    def is_available(self, env):
        return (super(JoinedField, self).is_available(env)
                and self.dataset.is_available(env))

    def describe(self):
        description = super(JoinedField, self).describe()
        description["group"] = display_title(self.group)
        return description


def is_joined(field):
    return isinstance(field, JoinedField)


def is_searched_directly(field, indexes):
    """Whether a field of linked objects is in the given indexes of the
    dataset itself, so that it needs no search of the linked objects."""
    return is_joined(field) and field.direct and field.index in indexes


def to_list(value):
    """Return the value as a list of its non-empty items."""
    if not isinstance(value, (list, tuple)):
        value = [value]
    return [item for item in value if item not in (None, "", UNSET)]


def to_date_query(value):
    """Return a DateIndex range query for {"min": ..., "max": ...}."""
    if not isinstance(value, dict):
        raise ValidationError(_("A date filter needs a min or a max"))
    bounds = []
    ranges = []
    for key in ("min", "max"):
        if value.get(key) in (None, "", UNSET):
            continue
        date = dtime.to_DT(value[key])
        if date is None:
            raise ValidationError(_("Not a date: ${value}",
                                    mapping={"value": value[key]}))
        bounds.append(date)
        ranges.append(key)
    if not bounds:
        return UNSET
    return {"query": bounds, "range": ":".join(ranges)}


def to_values_query(value):
    """Return a FieldIndex/KeywordIndex query for one or many values.

    `{"not": [...]}` excludes values instead.
    """
    negate = isinstance(value, dict)
    values = to_list(value.get("not") if negate else value)
    if len(values) > MAX_FILTER_VALUES:
        raise ValidationError(_("A filter takes at most ${count} values",
                                mapping={"count": MAX_FILTER_VALUES}))
    if not all(isinstance(item, basestring) for item in values):
        raise ValidationError(_("Filter values must be text"))
    if not values:
        return UNSET
    return {"not": values} if negate else {"query": values}


def to_boolean_query(value):
    """Return a BooleanIndex query for true or false."""
    if not isinstance(value, bool):
        raise ValidationError(_("A yes or no filter needs true or false"))
    return value


def to_query(field, value):
    """Return the catalog query of a filter on the field.

    UNSET means the filter does not apply and is left out.
    """
    if value is UNSET:
        return UNSET
    if field.kind == DATE:
        return to_date_query(value)
    if field.kind == BOOLEAN:
        return to_boolean_query(value)
    return to_values_query(value)


def get_by_kind(registry, field):
    """What the registry holds for the kind of the field.

    An unknown kind is an error rather than a fallback that shows raw
    index values: a raw value may be something the user must not see.

    :param registry: {kind: function}
    :raises ValidationError: when the registry does not know the kind
    """
    function = registry.get(field.kind)
    if function is None:
        raise ValidationError(_("Fields of kind ${kind} cannot be shown",
                                mapping={"kind": field.kind}))
    return function
