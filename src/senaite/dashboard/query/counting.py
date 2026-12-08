# -*- coding: utf-8 -*-
"""Counting the objects of a tile: per value of a field, per period.

The sources count with these (see sources.py), and so does opening a
tile (see drill.py): the objects a part of a tile lists are found the
way the tile counted them, so the two cannot drift apart.

A group is a value of a field with the number of objects that have
it; the largest groups are shown, the rest and the values the user may
not see add up to "Other". A period is a span of the calendar a chart
counts the objects of, by one of their dates.
"""

from collections import Counter

from DateTime import DateTime
from senaite.core.i18n import translate
from senaite.dashboard import messagefactory as _
from senaite.dashboard.exceptions import ValidationError
from senaite.dashboard.query import timeline
from senaite.dashboard.query.fields import CHOICE
from senaite.dashboard.query.fields import DATE
from senaite.dashboard.query.fields import STATE
from senaite.dashboard.query.fields import USER
from senaite.dashboard.query.labels import get_labels
from senaite.dashboard.query.registry import get_dataset
from senaite.dashboard.query.search import NONE
from senaite.dashboard.query.search import build_query
from senaite.dashboard.query.search import count_values
from senaite.dashboard.query.search import get_rids
from senaite.dashboard.query.search import search

# Key of the bucket for values the user may not see or that do not fit
OTHER = "__other__"
# Key of the one series of a chart that is not split
TOTAL = "total"

MAX_GROUPS = 50
MAX_STACKS = 12
DEFAULT_LIMIT = 10
DEFAULT_PERIODS = 12


def clamp(value, default, low, high):
    """The number within the bounds, or the default when there is none."""
    if value is None:
        return default
    return max(low, min(high, value))


def to_iso(value):
    """A date of the catalog as ISO 8601, or None for anything else."""
    if isinstance(value, DateTime):
        return value.ISO8601()
    return None


# Fields

def get_dataset_query(params, env):
    """Return the dataset of the tile and its catalog query."""
    dataset = get_dataset(params.get("dataset"), env)
    return dataset, build_query(dataset, params.get("filters"), env)


def get_date_field(dataset, name, env):
    """The date field of the name; `created` when there is none."""
    name = name or "created"
    field = dataset.get_field(name, env)
    if field.kind != DATE:
        raise ValidationError(_("${name} is not a date",
                                mapping={"name": name}))
    return field


def get_group_field(dataset, name, env):
    """The field of the name, which the dataset must group by."""
    field = dataset.get_field(name, env)
    if not dataset.is_groupable(field):
        raise ValidationError(_("Cannot group by ${name}",
                                mapping={"name": name}))
    return field


# Groups

def get_key_order(field, dataset):
    """The order a field's values have by nature, if any."""
    if field.kind == STATE:
        return dataset.get_states()
    if field.kind == CHOICE:
        return field.get_choice_values()
    return None


def order_keys(counts, field, dataset):
    """States and choices in their order, everything else by count."""
    order = get_key_order(field, dataset)
    if order is None:
        return sorted(counts, key=lambda k: (-counts[k], k))
    return sorted(counts, key=lambda k: (
        order.index(k) if k in order else len(order), k))


def get_group_labels(keys, field, dataset, env):
    """Labels for the keys; None for keys the user may not see."""
    labels = get_labels(
        [key for key in keys if key != NONE], field, dataset, env)
    none = _("Not assigned") if field.kind == USER else _("Not set")
    labels[NONE] = translate(none, to_utf8=False)
    return labels


def to_group(key, label, value):
    return {"key": key, "label": label, "value": value}


def to_groups(counts, field, dataset, env, limit):
    """Return [{key, label, value}] for the largest groups.

    Smaller groups and groups the user may not see add up to "Other".
    """
    keys = order_keys(counts, field, dataset)
    shown = keys[:limit]
    labels = get_group_labels(shown, field, dataset, env)
    groups = [to_group(key, labels[key], counts[key])
              for key in shown if labels.get(key)]
    other = sum(counts.values()) - sum(group["value"] for group in groups)
    if other:
        label = translate(_("Other"), to_utf8=False)
        groups.append(to_group(OTHER, label, other))
    return groups


def get_group_limit(params):
    """How many groups a tile shows on their own."""
    return clamp(params.get("limit"), DEFAULT_LIMIT, 1, MAX_GROUPS)


def group_counts(dataset, query, field):
    """The objects found and their number per value of the field.

    :returns: (record ids, Counter of value to number)
    """
    rids = get_rids(search(dataset, query))
    return rids, count_values(dataset, rids, field)


# Periods

def count_period(dataset, query, field, period, stack_field):
    """Count the objects of one period, per value of the stack field."""
    start, end = period
    period_query = dict(query)
    period_query[field.index] = timeline.to_range(start, end)
    rids = get_rids(search(dataset, period_query))
    if stack_field is None:
        return Counter({TOTAL: len(rids)})
    return count_values(dataset, rids, stack_field)


def count_per_period(dataset, query, field, periods, stack_field=None):
    """Counters of the objects per period."""
    return [count_period(dataset, query, field, period, stack_field)
            for period in periods]


def get_periods(params, default_periods, env):
    """The interval asked for and the periods up to now, oldest first.

    :returns: (interval, [(start, end), ...])
    """
    interval = params.get("interval", timeline.WEEK)
    periods = params.get("periods", default_periods)
    return interval, timeline.get_periods(interval, periods, env.now)


def get_chart_periods(params, dataset, env):
    """The date a chart counts by and its periods.

    :returns: (date field, interval, [(start, end), ...])
    """
    field = get_date_field(dataset, params.get("date_field"), env)
    interval, periods = get_periods(params, DEFAULT_PERIODS, env)
    return field, interval, periods


def stack_values(counts, key, shown):
    """The values of one series of a stack; "Other" takes the rest."""
    if key != OTHER:
        return [count.get(key, 0) for count in counts]
    return [sum(v for k, v in count.items() if k not in shown)
            for count in counts]


def to_series(counts, stack_field, dataset, env):
    """One series per value of the stack field, or one in all."""
    if stack_field is None:
        return [{
            "key": TOTAL,
            "label": translate(_("Total"), to_utf8=False),
            "values": [count[TOTAL] for count in counts],
        }]
    totals = sum(counts, Counter())
    groups = to_groups(totals, stack_field, dataset, env, MAX_STACKS)
    shown = {group["key"] for group in groups} - {OTHER}
    return [{
        "key": group["key"],
        "label": group["label"],
        "values": stack_values(counts, group["key"], shown),
    } for group in groups]
