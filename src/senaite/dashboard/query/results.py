# -*- coding: utf-8 -*-
"""The results of analyses: as the sample shows them, and as points.

The columns of the analyses dataset show a result as text, the way the
sample shows it; a chart of values places it as a point. Both read it
only where the user may: seeing an analysis is not seeing its result.

A point comes from the analysis, which is woken up for it, or, where
senaite.core keeps the result in the catalog (#3103), from the brain.
"""

from bika.lims import api
from bika.lims.api.analysis import is_out_of_range
from senaite.core.permissions import ViewResults
from senaite.dashboard.query.states import has_permission

try:
    # senaite.core 2.7 and later
    from senaite.core.utils import format_supsub_unicode
except ImportError:
    def format_supsub_unicode(text):
        return text

# HTML of a result as SENAITE formats it, and the text that stands for
# it in a line of text
RESULT_MARKUP = (
    ("<br/>", u", "),
    ("\n", u" "),
)

# The metadata of a result senaite.core keeps with #3103; where the
# analysis catalog has them, a chart reads its points from the catalog
RESULT_COLUMNS = ("numeric_result", "detection_limit", "results_range",
                  "is_out_of_range")


def can_view_result(brain, env, analysis=None):
    """Whether the user may read the result of an analysis.

    The workflow shows a client contact the result only once it is
    verified. A role of the site that the state of the analysis grants
    it to settles it without waking the analysis (see states.py).

    :param analysis: the analysis, when the caller woke it up already
    """
    return has_permission(brain, ViewResults, env, obj=analysis)


# Text

def get_result_format():
    """The decimal mark and the scientific notation of the laboratory."""
    setup = api.get_bika_setup()
    return {
        "decimalmark": setup.getResultsDecimalMark(),
        "sciformat": api.to_int(setup.getScientificNotationResults(), 1),
    }


def to_supsub(text):
    """Superscripts and subscripts as characters, e.g. of "kg^-1" or
    "x10<sup>5</sup>", for a line of text that shows no markup."""
    return api.safe_unicode(format_supsub_unicode(text) or u"")


def unit_text(brain):
    """The unit of an analysis as SENAITE shows it, e.g. "Bq/kg⁻¹"."""
    unit = brain.getUnit
    return to_supsub(unit) if unit else None


def to_line(text):
    """The formatted result on one line of text."""
    for markup, plain in RESULT_MARKUP:
        text = text.replace(markup, plain)
    return text.strip()


def has_result(brain):
    return brain.getResult not in (None, "")


def is_numeric(analysis):
    return analysis.getResultType() == "numeric"


def get_formatted_result(analysis):
    """The result as the sample shows it, for every type of result: the
    text of the options chosen, a date in the format of the language, a
    number with its precision, a detection limit or "Not detected".

    The scientific notation of a number keeps its superscript; a text
    is left as it is, so that an underscore in it stays one.
    """
    text = analysis.getFormattedResult(html=False, **get_result_format())
    text = api.safe_unicode(text or u"")
    if is_numeric(analysis):
        text = to_supsub(text)
    return to_line(text)


def has_digit(text):
    return any(char.isdigit() for char in text)


def add_unit(text, analysis, unit):
    """The result text with its unit, where it is a number.

    The text of an option, a date or a text stands for itself, and so
    does "Not detected".
    """
    if not unit or not is_numeric(analysis) or not has_digit(text):
        return text
    return u"{} {}".format(text, unit)


def format_with_unit(brain, analysis):
    """The result of the analysis with its unit, or None."""
    text = get_formatted_result(analysis)
    if not text:
        return None
    return add_unit(text, analysis, unit_text(brain))


# Getters of the columns, which get the brain

def result_text(brain):
    """The result of an analysis as the sample shows it, or None."""
    if not has_result(brain):
        return None
    return get_formatted_result(api.get_object(brain)) or None


def result_with_unit(brain):
    """The result of an analysis with its unit, or None."""
    if not has_result(brain):
        return None
    return format_with_unit(brain, api.get_object(brain))


# Points

def to_number(value):
    """A value as a float, or None when it is no number."""
    if not api.is_floatable(value):
        return None
    return api.to_float(value)


def detection_limit(analysis):
    """"<" for a result below the detection limit, ">" above it."""
    if analysis.isBelowLowerDetectionLimit():
        return "<"
    if analysis.isAboveUpperDetectionLimit():
        return ">"
    return None


def get_range(analysis):
    """The lower and upper limit of the specification of an analysis."""
    results_range = analysis.getResultsRange() or {}
    return (to_number(results_range.get("min")),
            to_number(results_range.get("max")))


def get_mapping(value):
    """A mapping of the catalog, or {} for one it never got."""
    return value if isinstance(value, dict) else {}


def to_point(brain, value, text, unit, limit, out, low, high):
    """A point of a chart of results: the result of one analysis.

    The series is the analysis service, by its keyword.
    """
    return {
        "value": value,
        "text": text,
        "label": brain.getRequestID,
        "series": brain.getKeyword,
        "series_title": api.safe_unicode(brain.Title),
        "unit": unit,
        "limit": limit,
        "out": out,
        "min": low,
        "max": high,
    }


def analysis_point(brain, env):
    """An analysis as a point of a chart of its results, or None.

    Only a numeric result is a point, and only one the user may read:
    the analysis is woken up once, for its result, its specification,
    whether the result is out of it and, where the state does not tell,
    the permission.
    """
    if not has_result(brain):
        return None
    analysis = api.get_object(brain)
    if not is_numeric(analysis):
        return None
    value = to_number(analysis.getResult())
    if value is None or not can_view_result(brain, env, analysis):
        return None
    low, high = get_range(analysis)
    return to_point(brain, value, format_with_unit(brain, analysis),
                    unit_text(brain), detection_limit(analysis),
                    is_out_of_range(analysis)[0], low, high)


def analysis_brain_point(brain, env):
    """An analysis as a point, read from the catalog, or None.

    The same as `analysis_point`, without waking the analysis where the
    state of the analysis tells the user may read its result. The text
    is the result as entered, with its unit, not formatted as the
    sample shows it, which only the analysis knows.
    """
    value = brain.numeric_result
    if not isinstance(value, (int, long, float)):
        return None
    if not can_view_result(brain, env):
        return None
    limits = get_mapping(brain.results_range)
    limit = brain.detection_limit or None
    unit = unit_text(brain)
    text = u"{}{}".format(limit or u"", api.safe_unicode(brain.getResult))
    if unit:
        text = u"{} {}".format(text, unit)
    return to_point(brain, float(value), text, unit, limit,
                    bool(brain.is_out_of_range), limits.get("min"),
                    limits.get("max"))


def get_reference(analysis):
    """The reference sample a reference analysis measures."""
    return analysis.getSample()


def to_reference_point(point, brain, reference_uid, reference_id,
                       reference_title):
    """The point of a reference analysis in the series of its reference
    sample, labelled with the reference analyses group of its worksheet.
    """
    return dict(point, **{
        "label": api.safe_unicode(brain.getReferenceAnalysesGroupID
                                  or reference_id),
        "series": u"{}-{}".format(brain.getKeyword, reference_uid),
        "series_title": u"{}, {}".format(
            point["series_title"], api.safe_unicode(reference_title)),
    })


def reference_point(brain, env):
    """A reference analysis as a point of a control chart, or None.

    A series is one analysis of one reference sample: a control and a
    blank of the same analysis lie far apart and are no series together.
    The range is the one the reference sample expects.

    There is no point from the catalog: the reference sample, which
    names the series, is only known to the object.
    """
    point = analysis_point(brain, env)
    if point is None:
        return None
    reference = get_reference(api.get_object(brain))
    return to_reference_point(point, brain, api.get_uid(reference),
                              reference.getId(), reference.Title())
