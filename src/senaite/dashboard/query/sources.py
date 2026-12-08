# -*- coding: utf-8 -*-
"""Data sources that search a dataset in the catalog.

Each source takes `dataset` and `filters` (see fields.py) plus its own
parameters, declared in `params`, and answers with plain JSON. The
`output` of a source names the shape of its answer; a tile type shows
the outputs it accepts (see webpack/app/tiles/index.js):

    scalar  count, span     one number, maybe with its course
    items   group           numbers per value of a field
    series  timeseries      numbers per period, maybe per value
    rows    list            the first objects with some columns
    points  values          values of objects placed at a date

How objects are counted per value and per period is in counting.py.
Every search runs as the current user (see search.py).
"""

from collections import OrderedDict

from bika.lims import api
from DateTime import DateTime
from senaite.core.i18n import translate
from senaite.dashboard import messagefactory as _
from senaite.dashboard.exceptions import ValidationError
from senaite.dashboard.interfaces import IDashboardDataSource
from senaite.dashboard.query import timeline
from senaite.dashboard.query.counting import DEFAULT_LIMIT
from senaite.dashboard.query.counting import DEFAULT_PERIODS
from senaite.dashboard.query.counting import TOTAL
from senaite.dashboard.query.counting import clamp
from senaite.dashboard.query.counting import count_per_period
from senaite.dashboard.query.counting import get_chart_periods
from senaite.dashboard.query.counting import get_dataset_query
from senaite.dashboard.query.counting import get_date_field
from senaite.dashboard.query.counting import get_group_field
from senaite.dashboard.query.counting import get_group_limit
from senaite.dashboard.query.counting import get_periods
from senaite.dashboard.query.counting import group_counts
from senaite.dashboard.query.counting import to_groups
from senaite.dashboard.query.counting import to_iso
from senaite.dashboard.query.counting import to_series
from senaite.dashboard.query.datasets import COL_DATE
from senaite.dashboard.query.datasets import COL_DUE
from senaite.dashboard.query.datasets import COL_STATE
from senaite.dashboard.query.fields import to_date_query
from senaite.dashboard.query.labels import get_state_title
from senaite.dashboard.query.params import DATASET_PARAMS
from senaite.dashboard.query.params import MAPPING
from senaite.dashboard.query.params import NAME
from senaite.dashboard.query.params import NAMES
from senaite.dashboard.query.params import NUMBER
from senaite.dashboard.query.params import clean_trend
from senaite.dashboard.query.params import invalid
from senaite.dashboard.query.params import is_number
from senaite.dashboard.query.registry import find_dataset
from senaite.dashboard.query.search import search
from senaite.dashboard.query.variables import UNSET
from senaite.dashboard.query.variables import resolve
from senaite.dashboard.query.westgard import is_rejected
from senaite.dashboard.query.westgard import mean_sd
from senaite.dashboard.query.westgard import with_rules
from zope.interface import implementer

MAX_ROWS = 50
# A chart of values shows the most recent objects only, and wakes each up
MAX_POINTS = 500
DEFAULT_POINTS = 100
# ... unless the catalog keeps the values: then a user of the laboratory,
# whose roles the state settles, reads them without waking anything
MAX_CATALOG_POINTS = 2000
# A span is measured over the most recent objects only
MAX_SPAN_OBJECTS = 5000

# What a tile that reads every object it finds costs, in catalog
# searches: a group reads the index value of each, a span the dates of
# thousands
SCAN_COST = 10

# A list without columns of its own shows the first ones of its dataset
DEFAULT_COLUMNS = 4


def get_sort_order(value):
    """Newest first, unless asked for the oldest first."""
    return "ascending" if value == "ascending" else "descending"


def with_dataset(spec):
    """The parameters of a source on a dataset."""
    return dict(DATASET_PARAMS, **spec)


def periods_of(params, default):
    """The number of periods asked for, for the cost of a tile.

    The parameters are not checked yet; anything that is not a number
    costs the default.
    """
    periods = params.get("periods")
    if not is_number(periods):
        return default
    return clamp(periods, default, 1, timeline.MAX_PERIODS[timeline.WEEK])


@implementer(IDashboardDataSource)
class DataSource(object):
    """Base of a data source; add-ons subclass it for sources of their own.

    A subclass sets `title`, `output` and `params`, the parameters it
    takes by kind (see params.py; `with_dataset` adds those of a source
    on a dataset), and implements `__call__`. It may override `clean`,
    to check its parameters further, and `cost`, when it causes more
    than one catalog search.
    """
    title = None
    output = None
    params = {}

    def clean(self, params):
        """The parameters, checked further than by their kinds.

        :raises ValidationError: when they are not valid
        """
        return params

    def cost(self, params):
        """How many catalog searches the tile causes, roughly.

        :param params: the parameters as the tile sent them, unchecked
        """
        return 1

    def __call__(self, params, env):
        raise NotImplementedError


# Rows

def cell_date(value, dataset):
    return to_iso(value)


def cell_state(value, dataset):
    return {
        "value": value,
        "title": get_state_title(value, dataset.portal_type),
    }


def cell_value(value, dataset):
    """Text and numbers as they are; anything else is not shown."""
    if isinstance(value, basestring):
        return api.safe_unicode(value)
    if isinstance(value, (bool, int, long, float)):
        return value
    return None


CELLS = {
    COL_DATE: cell_date,
    COL_DUE: cell_date,
    COL_STATE: cell_state,
}


def to_cell(brain, column, dataset, env):
    """The value of a column of a row, as the page shows it."""
    if not column.is_readable(brain, env):
        return None
    to_json = CELLS.get(column.kind, cell_value)
    return to_json(column.get_value(brain), dataset)


def to_row(brain, columns, dataset, env):
    return {
        "url": dataset.get_url(brain),
        "uid": brain.UID,
        "cells": {column.name: to_cell(brain, column, dataset, env)
                  for column in columns},
    }


# Spans

def span_hours(brain, span):
    """Hours between the two dates of the span, or None."""
    start = getattr(brain, span.start, None)
    end = getattr(brain, span.end, None)
    if not isinstance(start, DateTime) or not isinstance(end, DateTime):
        return None
    if end < start:
        return None
    return (end - start) * 24.0


def percentile(values, fraction):
    return values[int(round(fraction * (len(values) - 1)))]


def summarize_hours(hours, span):
    result = {"count": len(hours), "unit": "hours", "span": span.name,
              "value": None}
    if not hours:
        return result
    result.update({
        "value": sum(hours) / len(hours),
        "median": percentile(hours, 0.5),
        "p90": percentile(hours, 0.9),
        "min": hours[0],
        "max": hours[-1],
    })
    return result


# Sources

class CountSource(DataSource):
    """Number of objects, optionally with its course over time.

    Answer: {"value": 12, "trend": {"interval": "week",
    "buckets": [iso date, ...], "values": [3, 5, ...]}}
    """
    title = _("Count")
    output = "scalar"
    params = with_dataset({"trend": MAPPING})

    def clean(self, params):
        return clean_trend(params)

    def cost(self, params):
        trend = params.get("trend")
        if not isinstance(trend, dict):
            return 1
        return 1 + periods_of(trend, timeline.DEFAULT_TREND["periods"])

    def __call__(self, params, env):
        dataset, query = get_dataset_query(params, env)
        result = {"value": len(search(dataset, query))}
        if params.get("trend"):
            trend = dict(timeline.DEFAULT_TREND, **params["trend"])
            result["trend"] = self.get_trend(dataset, query, trend, env)
        return result

    def get_trend(self, dataset, query, trend, env):
        field = get_date_field(dataset, trend["date_field"], env)
        interval, periods = get_periods(trend, trend["periods"], env)
        counts = count_per_period(dataset, query, field, periods)
        return {
            "interval": interval,
            "buckets": [to_iso(start) for start, end in periods],
            "values": [count[TOTAL] for count in counts],
        }


class GroupSource(DataSource):
    """Number of objects per value of a field.

    Answer: {"total": 40, "kind": field kind, "items": [{"key": value,
    "label": title, "value": 12}, ...]}; the smaller groups and the ones
    the user may not see add up to an item with the key "__other__".
    """
    title = _("Group")
    output = "items"
    params = with_dataset({"group_by": NAME, "limit": NUMBER})

    def cost(self, params):
        return SCAN_COST

    def __call__(self, params, env):
        dataset, query = get_dataset_query(params, env)
        field = get_group_field(dataset, params.get("group_by"), env)
        rids, counts = group_counts(dataset, query, field)
        return {
            # Objects, not values: an object may have several values
            "total": len(rids),
            "kind": field.kind,
            "items": to_groups(counts, field, dataset, env,
                               get_group_limit(params)),
        }


class TimeseriesSource(DataSource):
    """Number of objects per period, optionally stacked by a field.

    Answer: {"interval": "week", "kind": kind of the stack field or
    None, "buckets": [iso date, ...], "series": [{"key", "label",
    "values": [one per bucket]}, ...]}
    """
    title = _("Over time")
    output = "series"
    params = with_dataset({
        "date_field": NAME, "interval": NAME, "periods": NUMBER,
        "stack_by": NAME,
    })

    def cost(self, params):
        return periods_of(params, DEFAULT_PERIODS)

    def __call__(self, params, env):
        dataset, query = get_dataset_query(params, env)
        field, interval, periods = get_chart_periods(params, dataset, env)
        stack_field = None
        if params.get("stack_by"):
            stack_field = get_group_field(dataset, params["stack_by"], env)
        counts = count_per_period(dataset, query, field, periods,
                                  stack_field)
        return {
            "interval": interval,
            "kind": stack_field.kind if stack_field else None,
            "buckets": [to_iso(start) for start, end in periods],
            "series": to_series(counts, stack_field, dataset, env),
        }


class ListSource(DataSource):
    """The first objects of a search, with some of their columns.

    Answer: {"total": 40, "columns": [{"name", "title", "kind"}, ...],
    "rows": [{"url", "uid", "cells": {column name: value}}, ...]}
    """
    title = _("List")
    output = "rows"
    params = with_dataset({
        "columns": NAMES, "sort_on": NAME, "sort_order": NAME,
        "limit": NUMBER,
    })

    def get_columns(self, dataset, names, env):
        """The columns asked for, or the first ones of the dataset."""
        if not names:
            return dataset.get_columns(env)[:DEFAULT_COLUMNS]
        return [dataset.get_column(name, env) for name in names]

    def __call__(self, params, env):
        dataset, query = get_dataset_query(params, env)
        columns = self.get_columns(dataset, params.get("columns"), env)
        limit = clamp(params.get("limit"), DEFAULT_LIMIT, 1, MAX_ROWS)
        sort_field = get_date_field(dataset, params.get("sort_on"), env)
        query["sort_on"] = sort_field.index
        query["sort_order"] = get_sort_order(params.get("sort_order"))
        query["sort_limit"] = limit
        results = search(dataset, query)
        return {
            "total": results.actual_result_count,
            "columns": [column.describe() for column in columns],
            "rows": [to_row(brain, columns, dataset, env)
                     for brain in results[:limit]],
        }


class SpanSource(DataSource):
    """How long it takes between two dates, e.g. the turnaround time.

    Measured over the objects that have both dates, the most recent
    first.

    Answer: {"value": mean hours, "median", "p90", "min", "max",
    "count": objects measured, "unit": "hours", "span": span name}
    """
    title = _("Duration")
    output = "scalar"
    params = with_dataset({"span": NAME})

    def cost(self, params):
        return SCAN_COST

    def __call__(self, params, env):
        dataset, query = get_dataset_query(params, env)
        span = dataset.get_span(params.get("span"))
        query["sort_on"] = span.end
        query["sort_order"] = "descending"
        query["sort_limit"] = MAX_SPAN_OBJECTS
        brains = search(dataset, query)[:MAX_SPAN_OBJECTS]
        hours = [span_hours(brain, span) for brain in brains]
        return summarize_hours(sorted(h for h in hours if h is not None),
                               span)


# Values

def get_values(dataset):
    """How the objects of the dataset are measured."""
    if dataset.values is None:
        raise ValidationError(_("${dataset} have no values to chart",
                                mapping={"dataset": translate(
                                    dataset.title, to_utf8=False)}))
    return dataset.values


def reads_catalog(dataset):
    values = dataset.values
    return values is not None and values.reads_catalog(dataset.catalog)


def get_points_limit(params, dataset, env):
    """How many points a tile shows: more where the catalog keeps them
    and the user is of the laboratory, as their results need no object
    to be woken up for the permission."""
    most = MAX_POINTS
    if env.is_lab and reads_catalog(dataset):
        most = MAX_CATALOG_POINTS
    return clamp(params.get("limit"), DEFAULT_POINTS, 1, most)


def to_point(brain, get_point, dataset, field, env):
    """The point of an object, with where it is and where it leads.

    :param get_point: the point function of the dataset's values
    """
    point = get_point(brain, env)
    date = to_iso(getattr(brain, field.index, None))
    if point is None or date is None:
        return None
    return dict(point, at=date, url=dataset.get_url(brain), uid=brain.UID)


def common(points, key):
    """The value all points share, or None when they differ."""
    values = {point.get(key) for point in points}
    return values.pop() if len(values) == 1 else None


def group_by_series(points):
    """The points per series key, in the order they come."""
    series = OrderedDict()
    for point in points:
        series.setdefault(point["series"], []).append(point)
    return series


def to_values_series(points):
    """The points per series, each in the order of time.

    A series is one kind of measurement, e.g. one analysis; its limits
    are those all its points share, so that a chart can draw them as a
    band.
    """
    return [{
        "key": key,
        "label": items[0].get("series_title") or key,
        "unit": common(items, "unit"),
        "min": common(items, "min"),
        "max": common(items, "max"),
        "points": sorted(items, key=lambda point: point["at"]),
    } for key, items in group_by_series(points).items()]


# Levey-Jennings

def get_baseline_query(query, field, baseline, env):
    """The query of the tile, for the period of its baseline instead.

    :param baseline: {"min": date, "max": date}, as a date filter,
        placeholders included
    """
    period = to_date_query(resolve(baseline, env))
    if period is UNSET:
        raise invalid("baseline")
    baseline_query = dict(query, sort_on=field.index,
                          sort_order="ascending", sort_limit=MAX_POINTS)
    baseline_query[field.index] = period
    return baseline_query


def to_statistics(points):
    """The mean, standard deviation and number of the points of a
    baseline, or None when they tell none."""
    values = [point["value"] for point in points]
    statistics = mean_sd(values)
    if statistics is None:
        return None
    mean, sd = statistics
    return {"mean": mean, "sd": sd, "count": len(values)}


def get_baselines(points):
    """The statistics of the baseline of each series, by its key."""
    return {key: to_statistics(items)
            for key, items in group_by_series(points).items()}


def with_baseline(serie, statistics):
    """A series with its baseline, its points with the Westgard rules
    they break; a series without a baseline stays as it is."""
    if statistics is None:
        return dict(serie, baseline=None)
    return dict(serie, baseline=statistics, points=with_rules(
        serie["points"], statistics["mean"], statistics["sd"]))


def count_rejected(series):
    return sum(1 for serie in series for point in serie["points"]
               if is_rejected(point.get("rules", [])))


def count_warnings(series):
    return sum(1 for serie in series for point in serie["points"]
               if point.get("rules") and not is_rejected(point["rules"]))


class ValuesSource(DataSource):
    """The values of the most recent objects, e.g. the results of the
    analyses of one parameter, placed at a date.

    The objects are woken up, the newest first: to read their value, and
    whether the user may read it at all. An object without a number, or
    with one the user may not read, is left out.

    With a `baseline`, a period as {"min": date, "max": date}, it is a
    Levey-Jennings chart: the points of that period give each series
    its mean and standard deviation, and every point shown is told in
    standard deviations from that mean, with the Westgard rules it
    breaks (see westgard.py).

    Answer: {"total": objects found, "measured": points shown,
    "out": points out of their range, "series": [{"key", "label",
    "unit", "min", "max", "points": [{"at", "value", "text", "label",
    "limit", "out", "min", "max", "url", "uid"}, ...]}, ...]}; with a
    baseline, every series has "baseline": {"mean", "sd", "count"} or
    None, its points "z" and "rules", and the answer "rejected" and
    "warnings", the points that reject their run and those that warn.
    """
    title = _("Values")
    output = "points"
    params = with_dataset({"date_field": NAME, "limit": NUMBER,
                           "baseline": MAPPING})

    def cost(self, params):
        """Every point wakes an object up, which costs far more than a
        catalog search: a request may chart a few hundred, not the
        thousands its budget of searches would allow. Points read from
        the catalog cost a fifth of that; a client contact, whose points
        are checked one by one, gets no more than MAX_POINTS of them.
        A baseline reads up to MAX_POINTS more."""
        cost = self.points_cost(params)
        if isinstance(params.get("baseline"), dict):
            cost += SCAN_COST + MAX_POINTS // 2
        return cost

    def points_cost(self, params):
        limit = params.get("limit")
        if not is_number(limit):
            limit = DEFAULT_POINTS
        dataset = find_dataset(params.get("dataset"))
        if dataset is not None and reads_catalog(dataset):
            limit = clamp(limit, DEFAULT_POINTS, 1, MAX_CATALOG_POINTS)
            return SCAN_COST + limit // 10
        return SCAN_COST + clamp(limit, DEFAULT_POINTS, 1, MAX_POINTS) // 2

    def get_points(self, dataset, results, field, limit, env):
        """The points of the first `limit` objects of the results."""
        get_point = get_values(dataset).get_point_function(dataset.catalog)
        points = [to_point(brain, get_point, dataset, field, env)
                  for brain in results[:limit]]
        return [point for point in points if point is not None]

    def __call__(self, params, env):
        dataset, query = get_dataset_query(params, env)
        values = get_values(dataset)
        field = get_date_field(
            dataset, params.get("date_field") or values.date_field, env)
        limit = get_points_limit(params, dataset, env)
        query["sort_on"] = field.index
        query["sort_order"] = "descending"
        query["sort_limit"] = limit
        results = search(dataset, query)
        points = self.get_points(dataset, results, field, limit, env)
        answer = {
            "total": results.actual_result_count,
            "measured": len(points),
            "out": sum(1 for point in points if point["out"]),
            "series": to_values_series(points),
        }
        if params.get("baseline"):
            answer = self.add_baseline(answer, dataset, query, field,
                                       params["baseline"], env)
        return answer

    def add_baseline(self, answer, dataset, query, field, baseline, env):
        """The answer as a Levey-Jennings chart, on the baseline."""
        baseline_query = get_baseline_query(query, field, baseline, env)
        results = search(dataset, baseline_query)
        baselines = get_baselines(self.get_points(
            dataset, results, field, MAX_POINTS, env))
        series = [with_baseline(serie, baselines.get(serie["key"]))
                  for serie in answer["series"]]
        return dict(answer, series=series,
                    rejected=count_rejected(series),
                    warnings=count_warnings(series))
