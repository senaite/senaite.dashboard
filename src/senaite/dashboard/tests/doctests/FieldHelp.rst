The help of the fields
======================

A field of the settings, the dialogs and the datasets page may carry a
"?" with a help text: `help="<topic>"` on a `Field`, `Section` or
`Label`, or `topic="<topic>"` on a `HelpTip` (webpack/app). Its text
comes from `HELP_TEXTS` (strings.py), a message per line, and reaches the
page as `help_<topic>`. This test keeps both sides in step, and every
line translated to German.

    >>> import io
    >>> import os
    >>> import re
    >>> import senaite.dashboard
    >>> from senaite.dashboard.strings import HELP_TEXTS

The topics the script asks for:

    >>> package = os.path.dirname(senaite.dashboard.__file__)
    >>> app = os.path.join(package, "..", "..", "..", "webpack", "app")
    >>> TOPIC = re.compile(r'\b(?:help|topic)="([a-z_0-9]+)"')
    >>> def used_topics():
    ...     found = set()
    ...     for folder, dirs, files in os.walk(app):
    ...         for name in files:
    ...             if name.endswith((".js", ".jsx")):
    ...                 path = os.path.join(folder, name)
    ...                 found |= set(TOPIC.findall(
    ...                     io.open(path, encoding="utf-8").read()))
    ...     return found

    >>> used = used_topics()
    >>> len(used) > 30
    True

The help texts of strings.py:

    >>> texts = set(HELP_TEXTS)

Every "?" has its text:

    >>> sorted(used - texts)
    []

And every text a "?" that shows it:

    >>> sorted(texts - used)
    []

Every line of a help text is translated to German:

    >>> po_path = os.path.join(package, "locales", "de", "LC_MESSAGES",
    ...                        "senaite.dashboard.po")
    >>> def unquote(line):
    ...     text = line[line.index('"') + 1:line.rindex('"')]
    ...     return text.replace('\\"', '"').replace("\\n", "\n")

    >>> def read_po(path):
    ...     """{msgid: msgstr} of a po file"""
    ...     entries, field, current = {}, None, {"msgid": "", "msgstr": ""}
    ...     for line in io.open(path, encoding="utf-8").read().splitlines():
    ...         if line.startswith(("msgid ", "msgstr ")):
    ...             field = line.split(" ", 1)[0]
    ...             if field == "msgid":
    ...                 current = {"msgid": "", "msgstr": ""}
    ...             current[field] = unquote(line)
    ...             entries[current["msgid"]] = current
    ...         elif line.startswith('"') and field:
    ...             current[field] += unquote(line)
    ...             entries[current["msgid"]] = current
    ...     return dict((key, value["msgstr"])
    ...                 for key, value in entries.items())

    >>> german = read_po(po_path)
    >>> sorted(topic for topic, lines in HELP_TEXTS.items()
    ...        if not all(german.get(line) for line in lines))
    []
