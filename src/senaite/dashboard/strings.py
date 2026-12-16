# -*- coding: utf-8 -*-
"""The texts of the pages, by the key the script asks for them by.

They are translated on the server and handed to the script with the
data it starts from, so the script needs no translation machinery of
its own. A key the script asks for but this table lacks shows as the
key itself.
"""

from collections import OrderedDict

from senaite.core.i18n import translate
from senaite.dashboard import messagefactory as _

UI_STRINGS = OrderedDict([
    ("add_filter", _("Add filter")),
    ("add_link", _("Add link")),
    ("add_span", _("Add span")),
    ("add_tile", _("Add tile")),
    ("add_to_dashboard", _("Add")),
    ("advanced", _("Advanced")),
    ("after_now", _("From now on")),
    ("all", _("All")),
    ("appearance", _("Appearance")),
    ("ascending", _("Oldest first")),
    ("back_to", _("Back to {title}")),
    ("back_to_dashboard", _("Back to the dashboard")),
    ("baseline", _("Baseline")),
    ("baseline_from", _("Baseline from")),
    ("baseline_to", _("Baseline to")),
    ("before_now", _("Before now")),
    ("cancel", _("Cancel")),
    ("close", _("Close")),
    ("color", _("Color")),
    ("color_aqua", _("Aqua")),
    ("color_blue", _("Blue")),
    ("color_green", _("Green")),
    ("color_magenta", _("Magenta")),
    ("color_orange", _("Orange")),
    ("color_red", _("Red")),
    ("color_slate", _("Slate")),
    ("color_violet", _("Violet")),
    ("color_yellow", _("Yellow")),
    ("column", _("Column")),
    ("columns", _("Columns")),
    ("create", _("Create")),
    ("create_dashboard", _("New dashboard")),
    ("current_day", _("Today")),
    ("current_month", _("This month")),
    ("current_week", _("This week")),
    ("custom", _("Custom")),
    ("customize", _("Customize")),
    ("customized", _("Customized for you")),
    ("dashboard_title", _("Title")),
    ("dashboards", _("Dashboards")),
    ("data", _("Data")),
    ("dataset", _("Show")),
    ("dataset_columns", _("Columns of tables")),
    ("dataset_columns_hint", _("What a table may show of each object. The "
                               "values come from the catalog, not from the "
                               "objects.")),
    ("dataset_fields", _("Fields")),
    ("dataset_fields_hint", _("What a tile may filter and group by. Fields "
                              "only for the laboratory are not offered to "
                              "client contacts.")),
    ("dataset_general", _("Dataset")),
    ("dataset_lab_only", _("Only for the laboratory")),
    ("dataset_missing", _("The dataset of this tile is gone, or not for you")),
    ("dataset_spans", _("Spans of time")),
    ("dataset_spans_hint", _("How long it takes from one date to another, "
                             "e.g. from reception to release.")),
    ("dataset_type", _("Made of")),
    ("dataset_type_fixed", _("The type of a saved dataset stays as it is.")),
    ("dataset_unused", _("No global dashboard and no tile of the library "
                         "uses it.")),
    ("dataset_usage", _("Used by {dashboards} global dashboards and "
                        "{library} tiles of the library.")),
    ("dataset_warning", _("Everybody who may see an object sees what you "
                          "offer of it here. Personal data and results are "
                          "never offered.")),
    ("datasets", _("Datasets")),
    ("datasets_hint", _("Make types of SENAITE and its add-ons available to "
                        "tiles.")),
    ("date_field", _("Date")),
    ("days", _("d")),
    ("delete", _("Delete")),
    ("delete_confirm", _("Delete this dashboard? This cannot be undone.")),
    ("delete_dashboard", _("Delete dashboard")),
    ("delete_dataset", _("Delete dataset")),
    ("delete_dataset_confirm", _("Their tiles will show that the dataset is "
                                 "gone.")),
    ("descending", _("Newest first")),
    ("description", _("Description")),
    ("discard_changes", _("Discard the unsaved changes?")),
    ("discard_draft", _("Discard changes")),
    ("done", _("Done")),
    ("draft", _("Draft")),
    ("draft_hint", _("You are editing the draft. Users see the published "
                     "version until you publish.")),
    ("draft_hint_published", _("Everything is published. What you "
                               "change here stays in the draft until "
                               "you publish again.")),
    ("edit_draft", _("Edit for everybody")),
    ("edit_draft_hint", _("Change the dashboard every user starts from")),
    ("edit_hint", _("Drag tiles by their title to move them, drag the "
                    "corner to resize. Changes are saved automatically.")),
    ("edit_mine", _("Customize for me")),
    ("edit_mine_hint", _("Arrange the tiles the way you like; nobody else is "
                         "affected")),
    ("empty_dashboard", _("This dashboard has no tiles yet.")),
    ("empty_tile", _("Nothing to show")),
    ("error", _("Not saved")),
    ("examples", _("Examples")),
    ("field_missing", _("The dataset no longer offers this field")),
    ("filters", _("Filters")),
    ("for_everybody", _("Nobody selected: visible for everybody")),
    ("for_roles", _("Visible for")),
    ("from_mean", _("From the mean")),
    ("global", _("For everybody")),
    ("good_afternoon", _("Good afternoon")),
    ("good_evening", _("Good evening")),
    ("good_morning", _("Good morning")),
    ("group_by", _("Group by")),
    ("hide", _("Remove")),
    ("hours", _("h")),
    ("help", _("Help")),
    ("index", _("Index")),
    ("interval", _("Interval")),
    ("interval_day", _("Daily")),
    ("interval_month", _("Monthly")),
    ("interval_week", _("Weekly")),
    ("invalid_json", _("This is not valid JSON; nothing was changed.")),
    ("keyboard_hint", _("Arrow keys move the tile, with Shift they "
                        "resize it")),
    ("kind", _("Kind")),
    ("kind_boolean", _("Yes or no")),
    ("kind_date", _("Date")),
    ("kind_number", _("Number")),
    ("kind_reference", _("Reference")),
    ("kind_state", _("Status")),
    ("kind_text", _("Text")),
    ("kind_user", _("User")),
    ("lab_only", _("Lab only")),
    ("last_30d", _("Last 30 days")),
    ("last_365d", _("Last 12 months")),
    ("last_7d", _("Last 7 days")),
    ("last_90d", _("Last 90 days")),
    ("last_updated", _("Updated {time}")),
    ("library", _("Add a tile")),
    ("library_hint", _("Pick a tile to add it to the dashboard. You can "
                       "change it afterwards.")),
    ("limit", _("Entries")),
    ("link", _("Link")),
    ("loading", _("Loading")),
    ("loading_progress", _("Loading data, {done} of {total} ready")),
    ("lower_limit", _("Lower limit")),
    ("manage_datasets", _("Manage datasets")),
    ("manage_datasets_hint", _("Make more types available to tiles")),
    ("me", _("Me")),
    ("measured", _("Measured")),
    ("median", _("Median")),
    ("more", _("More actions")),
    ("my_client", _("My client")),
    ("my_client_hint", _("Client contacts see their own client, the "
                         "laboratory sees all")),
    ("network_error", _("The server cannot be reached. Please check the "
                        "connection.")),
    ("new_dashboard_hint", _("Start with")),
    ("new_dataset", _("New dataset")),
    ("new_global", _("For everybody (draft)")),
    ("new_personal", _("Only for me")),
    ("no", _("No")),
    ("no_dashboards", _("There is no dashboard for you yet. Make one "
                        "of your own.")),
    ("no_data", _("No data")),
    ("no_datasets", _("There are no datasets of your own yet.")),
    ("no_values", _("No values to show")),
    ("none", _("None")),
    ("not_published", _("Not published")),
    ("note_info", _("Notice")),
    ("note_placeholder", _("Write a note")),
    ("note_plain", _("Plain")),
    ("note_warning", _("Important")),
    ("notice_dataset_removed", _("Dataset deleted")),
    ("notice_dataset_saved", _("Saved. Load the dashboard again to use it.")),
    ("notice_defaults_complete", _("All default dashboards are there "
                                   "already.")),
    ("notice_defaults_restored", _("Default dashboards added as drafts. "
                                   "Publish them to show them to users.")),
    ("notice_discarded", _("Changes discarded. The draft is the "
                           "published version again.")),
    ("notice_published", _("Published. Everybody now sees this "
                           "version.")),
    ("notice_removed_from_library", _("Removed from the library")),
    ("notice_saved_to_library", _("Saved to the library. Everybody can "
                                  "add it now.")),
    ("notice_tile_removed", _("Tile removed")),
    ("notice_was_reset", _("Your changes are undone. You see the "
                           "dashboard as everybody else.")),
    ("objects_visible", _("{count} objects you may see")),
    ("of_total", _("{shown} of {total}")),
    ("open_draft", _("Open the draft")),
    ("open_list", _("Open list")),
    ("open_object", _("Open")),
    ("opening", _("Opening {title}")),
    ("or", _("or ...")),
    ("out_of_range", _("Out of range")),
    ("out_of_range_count", _("{count} out of range")),
    ("p90", _("90% within")),
    ("pending_hint", _("The draft has changes that are not published "
                       "yet. Everybody else sees this version.")),
    ("periods", _("Periods")),
    ("personal", _("Only for you")),
    ("pick_dataset", _("Pick a dataset on the left, or make a new one.")),
    ("points_to", _("Points to")),
    ("publish", _("Publish")),
    ("range_to", _("to")),
    ("refresh", _("Refresh")),
    ("refreshing", _("Refreshing")),
    ("rejected_count", _("{count} rejected")),
    ("remove_from_library", _("Remove from the library")),
    ("request_failed", _("The request failed ({status})")),
    ("reset", _("Reset to default")),
    ("reset_confirm", _("Undo all your changes to this dashboard?")),
    ("restore", _("Restore")),
    ("restore_defaults", _("Restore default dashboards")),
    ("restore_defaults_confirm", _("Default dashboards that are missing "
                                   "are added as drafts. Dashboards that "
                                   "are there stay as they are. Users see "
                                   "the new ones once you publish them.")),
    ("restore_defaults_hint", _("Add the default dashboards that are "
                                "missing")),
    ("rule_rejects", _("Rejects the run")),
    ("rule_warns", _("Warning")),
    ("save", _("Save")),
    ("save_to_library", _("Save to library")),
    ("save_to_library_hint", _("Everybody can add the tile from the "
                               "library afterwards. Say in a few words "
                               "what it shows.")),
    ("saved", _("Saved")),
    ("saving", _("Saving")),
    ("scroll_back", _("Earlier dashboards")),
    ("scroll_on", _("More dashboards")),
    ("search_tiles", _("Search tiles")),
    ("session_expired", _("Your session has expired. Please reload the "
                          "page and sign in again.")),
    ("settings", _("Settings")),
    ("show_more", _("Show {count} more")),
    ("slow_tile", _("This takes longer than usual.")),
    ("sort_on", _("Sort by")),
    ("source", _("Kind of data")),
    ("span", _("Measure")),
    ("span_from", _("From")),
    ("span_to", _("To")),
    ("specification", _("Specification")),
    ("stack_by", _("Split by")),
    ("start_empty", _("An empty dashboard")),
    ("start_from_copy", _("A copy of this one")),
    ("style", _("Style")),
    ("style_area", _("Area")),
    ("style_bars", _("Columns")),
    ("style_line", _("Line")),
    ("this_month", _("This month")),
    ("this_week", _("This week")),
    ("this_year", _("This year")),
    ("tile_failed", _("This tile cannot be shown. Check its settings "
                      "or remove it.")),
    ("tile_settings", _("Tile settings")),
    ("tile_title", _("Title")),
    ("tile_type", _("Display")),
    ("total", _("Total")),
    ("trend", _("Show the course")),
    ("type_bar", _("Bars")),
    ("type_chart", _("Over time")),
    ("type_donut", _("Donut")),
    ("type_kpi", _("Number")),
    ("type_links", _("Links")),
    ("type_note", _("Note")),
    ("type_table", _("Table")),
    ("type_values", _("Values")),
    ("undo", _("Undo")),
    ("unpublished_changes", _("Unpublished changes")),
    ("upper_limit", _("Upper limit")),
    ("url", _("Address")),
    ("use", _("Use")),
    ("value_any", _("Any")),
    ("value_of", _("{label}, {date}")),
    ("view_as_user", _("Back to my view")),
    ("warning_count", _("{count} with a warning")),
    ("week_of", _("Week of {date}")),
    ("yes", _("Yes")),
])


# The help texts behind the "?" of a field (components/Help.jsx), by
# its topic, a line each. The page gets each as `help_<topic>`, its
# lines joined by newlines. A line that starts with "Example:",
# "Empty:" or "Note:", or with a choice in quotes, is drawn with an
# icon; a translation starts the same line with "Beispiel:",
# "Leer:", "Achtung:" or the translated choice.
HELP_TEXTS = OrderedDict([
    ("advanced", (
        _("The parameters of the tile as JSON, for what the fields above do "
          "not offer."),
        _("A change applies when you leave the field, and only if the text "
          "is a valid JSON object."),
        _("Note: a mistake here can leave the tile without data."),
    )),
    ("baseline", (
        _("The period whose values give the mean and the standard deviation "
          "of the chart. With a baseline the chart becomes a Levey-Jennings "
          "chart: each point is drawn in standard deviations from that "
          "mean, with the Westgard rules it breaks."),
        _("Empty: no Levey-Jennings chart; the chart shows the "
          "specification of the values, if they have one."),
    )),
    ("chart_style", (
        _("How the course over time is drawn."),
        _("\"Columns\": one column per period."),
        _("\"Area\": a filled line, good to show a share of the whole."),
        _("\"Line\": just the line, best to compare several series."),
    )),
    ("color", (
        _("The color of the number, to tell tiles apart at a glance or to "
          "mark what needs attention."),
    )),
    ("column_kind", (
        _("How a table shows the values of this column: as text, a date, a "
          "number or a status."),
    )),
    ("column_lab_only", (
        _("A column for the laboratory only. Tables of client contacts "
          "leave it out."),
    )),
    ("column_name", (
        _("The metadata column of the catalog the values come from. Tables "
          "read the values from there, without waking up the objects."),
    )),
    ("columns", (
        _("The columns of the table, in the order of the dataset. A manager "
          "decides on the datasets page which columns a dataset offers."),
    )),
    ("dashboard_title", (
        _("The name of the dashboard on its tab. It is kept per language: "
          "you change it in the language you are using now."),
    )),
    ("dataset", (
        _("What the tile counts or lists, e.g. samples, analyses or "
          "worksheets. Managers make datasets available on the datasets "
          "page."),
        _("Note: when you change it, the filters and fields that the new "
          "dataset does not have are dropped."),
    )),
    ("dataset_lab_only", (
        _("Only users of the laboratory can pick this dataset for a tile. "
          "Client contacts do not see it at all."),
    )),
    ("dataset_title", (
        _("The name of the dataset, as tiles offer it under \"Show\". It is "
          "kept per language."),
    )),
    ("dataset_type", (
        _("The type of objects the dataset is made of, e.g. samples or "
          "analyses."),
        _("Note: it is set once. A saved dataset keeps its type."),
    )),
    ("date_field", (
        _("The date that puts an object into a period, e.g. when it was "
          "created or received."),
    )),
    ("date_field_values", (
        _("The date each value is placed at on the chart. The most recent "
          "objects by this date are shown."),
    )),
    ("examples", (
        _("Values found in the catalog for this entry, to recognize what it "
          "holds."),
    )),
    ("field_index", (
        _("The index of the catalog the field searches in."),
    )),
    ("field_kind", (
        _("What the values of the field are. It decides how tiles filter by "
          "it and how they show it."),
        _("Example: a date gets periods like \"this week\", a status shows "
          "its title and color, a reference the title of the object it "
          "points to."),
    )),
    ("field_lab_only", (
        _("A field for the laboratory only. Client contacts cannot filter "
          "or group by it."),
    )),
    ("filters", (
        _("Which objects the tile takes into account. Each filter narrows "
          "the objects down; all filters apply together."),
        _("Example: status \"received\" and sample type \"Water\"."),
        _("Empty: no filter; the tile takes every object of the dataset the "
          "user may see."),
    )),
    ("for_roles", (
        _("The roles that see this dashboard."),
        _("Empty: nobody selected; everybody sees it."),
    )),
    ("group_by", (
        _("The field whose values make the groups, e.g. the sample type or "
          "the status. Each group shows how many objects have that value."),
    )),
    ("interval", (
        _("The length of one period of the course: a day, a week or a "
          "month."),
    )),
    ("library_description", (
        _("A line on what the tile shows. It helps others pick the right "
          "tile from the library."),
    )),
    ("limit_groups", (
        _("How many groups the tile shows, the largest first, at most 50. "
          "The smaller ones add up to \"Other\"."),
    )),
    ("limit_points", (
        _("How many values the chart shows, the most recent first. Up to "
          "500; up to 2000 for users of the laboratory where the catalog "
          "keeps the values."),
    )),
    ("limit_rows", (
        _("How many rows the table shows, at most 50. If there are more, "
          "the table says how many it shows of how many."),
    )),
    ("link", (
        _("The page the title of the tile leads to, as a path of the site "
          "or a full address."),
        _("Example: samples"),
        _("Empty: the title leads to the listing of the dataset."),
    )),
    ("links", (
        _("The links the tile shows, each with a title and an address. An "
          "address without http:// is a path of the site, e.g. samples."),
    )),
    ("lower_limit", (
        _("The lowest value that is still in order. It is drawn and checked "
          "instead of the specification, e.g. for a discharge target that "
          "is in no specification."),
        _("Empty: the specification of the values applies."),
    )),
    ("note_style", (
        _("How the note stands out."),
        _("\"Plain\": text only."),
        _("\"Notice\": highlighted, for information."),
        _("\"Important\": highlighted as a warning, for what must not be "
          "missed."),
    )),
    ("note_text", (
        _("The text of the note, in Markdown. It is kept per language."),
        _("Example: **bold**, *italic*, # heading, - list, [text](samples) "
          "for a link."),
    )),
    ("periods", (
        _("How many periods the course goes back, counted from today. At "
          "most 92 days, 104 weeks or 60 months."),
    )),
    ("points_to", (
        _("For a reference: the type of the objects it points to. Tiles "
          "then show the titles of those objects instead of their ids."),
    )),
    ("scope", (
        _("Who the dashboard is for."),
        _("\"Only for me\": a personal dashboard nobody else sees."),
        _("\"For everybody\": a global dashboard. It starts as a draft; "
          "users see it once you publish it."),
    )),
    ("sort_on", (
        _("The date the rows are sorted by, the newest or the oldest first."),
    )),
    ("source", (
        _("What the tile does with the objects."),
        _("\"Count\": how many there are, with their course if you like."),
        _("\"Group\": how many per value of a field."),
        _("\"Over time\": how many per day, week or month."),
        _("\"List\": a table of the first objects."),
        _("\"Duration\": how long it takes from one date to another."),
        _("\"Values\": the results themselves, e.g. as a control chart."),
    )),
    ("span", (
        _("Which time is measured, from one date to another, e.g. from "
          "reception to verification. The tile shows the average, with the "
          "median and the 90th percentile. Managers set the spans on the "
          "datasets page."),
    )),
    ("stack_by", (
        _("Splits each period by the values of a field, e.g. by sample "
          "type, at most 12 of them."),
        _("Empty: one total per period."),
    )),
    ("start", (
        _("What the new dashboard starts with: no tiles, or a copy of the "
          "tiles of the dashboard you are looking at."),
    )),
    ("tile_title", (
        _("The heading of the tile. It is kept per language: you change it "
          "in the language you are using now."),
    )),
    ("tile_type", (
        _("How the tile shows its data. Which displays are offered depends "
          "on the kind of data."),
    )),
    ("trend", (
        _("Draws a small line under the number with its course over the "
          "last periods."),
    )),
    ("upper_limit", (
        _("The highest value that is still in order. It is drawn and "
          "checked instead of the specification."),
        _("Empty: the specification of the values applies."),
    )),
])


def translate_help(lines):
    """A help text, its lines translated and joined by newlines"""
    return u"\n".join(translate(line, to_utf8=False) for line in lines)


def get_ui_strings():
    strings = OrderedDict((key, translate(msg, to_utf8=False))
                          for key, msg in UI_STRINGS.items())
    for topic, lines in HELP_TEXTS.items():
        strings["help_" + topic] = translate_help(lines)
    return strings
