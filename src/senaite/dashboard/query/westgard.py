# -*- coding: utf-8 -*-
"""Levey-Jennings statistics and the Westgard rules.

A control is measured again and again. Its mean and standard deviation
come from a baseline: the laboratory's own measurements of a period it
names, not the range the manufacturer gives. Every later measurement is
then told in standard deviations from that mean (its z-score), and the
Westgard rules look at the z-scores in the order of time:

    1_2s   one value beyond 2 SD                    a warning
    1_3s   one value beyond 3 SD                    random error
    2_2s   two in a row beyond 2 SD, same side      systematic error
    R_4s   two in a row, one beyond +2 SD and one   random error
           beyond -2 SD
    4_1s   four in a row beyond 1 SD, same side     systematic error
    10_x   ten in a row on the same side of the mean  systematic error

All but 1_2s reject the run. The rules run along one series, i.e. one
control; across the levels of a run they would need the run, which
the points do not know.

Pure functions only: values in, numbers and rule names out.
"""

from collections import OrderedDict
from math import sqrt

WARNING = "1_2s"

# The fewest measurements a baseline is made of
MIN_BASELINE = 2


def mean_sd(values):
    """The mean and the sample standard deviation of the values.

    :returns: (mean, sd), or None for fewer than two values or values
        that do not vary
    """
    count = len(values)
    if count < MIN_BASELINE:
        return None
    mean = sum(values) / float(count)
    variance = sum((value - mean) ** 2 for value in values) / (count - 1)
    if variance <= 0:
        return None
    return mean, sqrt(variance)


def z_score(value, mean, sd):
    """How many standard deviations the value lies from the mean."""
    return (value - mean) / sd


def last(zs, index, count):
    """The `count` z-scores up to and including the index, or None
    when there are not that many yet."""
    if index + 1 < count:
        return None
    return zs[index + 1 - count:index + 1]


def same_side_beyond(values, limit):
    """Whether all values lie beyond the limit on the same side."""
    return (all(value > limit for value in values)
            or all(value < -limit for value in values))


def rule_1_2s(zs, index):
    return abs(zs[index]) > 2


def rule_1_3s(zs, index):
    return abs(zs[index]) > 3


def rule_2_2s(zs, index):
    pair = last(zs, index, 2)
    return pair is not None and same_side_beyond(pair, 2)


def rule_r_4s(zs, index):
    pair = last(zs, index, 2)
    return pair is not None and min(pair) < -2 and max(pair) > 2


def rule_4_1s(zs, index):
    run = last(zs, index, 4)
    return run is not None and same_side_beyond(run, 1)


def rule_10_x(zs, index):
    run = last(zs, index, 10)
    return run is not None and same_side_beyond(run, 0)


RULES = OrderedDict([
    ("1_3s", rule_1_3s),
    ("2_2s", rule_2_2s),
    ("R_4s", rule_r_4s),
    ("4_1s", rule_4_1s),
    ("10_x", rule_10_x),
    (WARNING, rule_1_2s),
])


def violated_rules(zs, index):
    """The rules the z-score at the index breaks, given those before.

    A value that rejects the run is no warning as well: 1_2s is only
    named when no other rule is.
    """
    names = [name for name, rule in RULES.items()
             if name != WARNING and rule(zs, index)]
    if not names and rule_1_2s(zs, index):
        names.append(WARNING)
    return names


def is_rejected(rules):
    """Whether the rules a point breaks reject its run."""
    return any(name != WARNING for name in rules)


def with_rules(points, mean, sd):
    """The points, in the order of time, each with its z-score and the
    rules it breaks.

    :param points: mappings with a "value"
    """
    zs = [z_score(point["value"], mean, sd) for point in points]
    return [dict(point, z=zs[index], rules=violated_rules(zs, index))
            for index, point in enumerate(points)]
