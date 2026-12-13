import React from "react";

import {DateInput, Field, NumberInput, Segmented, Select} from "./controls";
import {t} from "../i18n";

// The parameters each data source has, as fields of the panel. Each
// gets the parameters of the tile and `setParam` to change some of
// them.

const INTERVALS = ["day", "week", "month"];
// What a source takes when a tile does not say
const DEFAULT_PERIODS = 12;
const DEFAULT_LIMIT = 10;
const DEFAULT_POINTS = 100;

export function options(items) {
  return items.map((item) => ({value: item.name, title: item.title}));
}

// How many entries a list or a grouping shows
function LimitField({params, setParam, max, help,
                    fallback = DEFAULT_LIMIT}) {
  return (
    <Field label={t("limit")} help={help}>
      <NumberInput label={t("limit")} value={params.limit || fallback}
                   min={1} max={max}
                   onChange={(value) => setParam({limit: value})}/>
    </Field>
  );
}

function TimeFields({params, setParam, dateFields, limits}) {
  const interval = params.interval || "week";
  const periods = params.periods || DEFAULT_PERIODS;
  return (
    <>
      <Field label={t("interval")} help="interval" group>
        <Segmented label={t("interval")} value={interval}
                   options={INTERVALS.map((value) => ({
                     value, title: t(`interval_${value}`)}))}
                   onChange={(value) => setParam({
                     interval: value,
                     periods: Math.min(periods, limits.periods[value])})}/>
      </Field>
      <Field label={t("periods")} help="periods">
        <NumberInput label={t("periods")} value={periods}
                     min={2} max={limits.periods[interval]}
                     onChange={(value) => setParam({periods: value})}/>
      </Field>
      <Field label={t("date_field")} help="date_field">
        <Select label={t("date_field")} options={options(dateFields)}
                value={params.date_field || "created"}
                onChange={(value) => setParam({date_field: value})}/>
      </Field>
    </>
  );
}

function CountFields({params, setParam, dateFields, limits,
                      defaultTrend}) {
  const trend = params.trend;
  return (
    <>
      <Field label={t("trend")} help="trend" group>
        <Segmented label={t("trend")} value={trend ? "on" : "off"}
                   options={[{value: "off", title: t("no")},
                             {value: "on", title: t("yes")}]}
                   onChange={(value) => setParam({
                     trend: value === "on" ? defaultTrend : null})}/>
      </Field>
      {trend ? (
        <TimeFields params={trend} dateFields={dateFields} limits={limits}
                    setParam={(change) => setParam({
                      trend: {...trend, ...change}})}/>
      ) : null}
    </>
  );
}

function GroupFields({params, setParam, groupFields, limits}) {
  return (
    <>
      <Field label={t("group_by")} help="group_by">
        <Select label={t("group_by")} options={options(groupFields)}
                value={params.group_by}
                onChange={(value) => setParam({group_by: value})}/>
      </Field>
      <LimitField params={params} setParam={setParam} max={limits.groups}
                  help="limit_groups"/>
    </>
  );
}

function SeriesFields({params, setParam, dateFields, groupFields,
                       limits}) {
  return (
    <>
      <TimeFields params={params} setParam={setParam}
                  dateFields={dateFields} limits={limits}/>
      <Field label={t("stack_by")} help="stack_by">
        <Select label={t("stack_by")} options={options(groupFields)}
                value={params.stack_by} allowEmpty={t("none")}
                onChange={(value) => setParam({stack_by: value})}/>
      </Field>
    </>
  );
}

function ListFields({params, setParam, dataset, dateFields, limits}) {
  const columns = params.columns || [];
  const toggle = (name) => setParam({
    columns: columns.includes(name)
      ? columns.filter((column) => column !== name)
      : dataset.columns.map((column) => column.name).filter(
        (column) => columns.includes(column) || column === name)
  });
  return (
    <>
      <Field label={t("columns")} help="columns" group>
        <div className="sd-checks" role="group" aria-label={t("columns")}>
          {dataset.columns.map((column) => (
            <label key={column.name} className="sd-check">
              <input type="checkbox" checked={columns.includes(column.name)}
                     onChange={() => toggle(column.name)}/>
              {column.title}
            </label>
          ))}
        </div>
      </Field>
      <Field label={t("sort_on")} help="sort_on">
        <Select label={t("sort_on")} options={options(dateFields)}
                value={params.sort_on || "created"}
                onChange={(value) => setParam({sort_on: value})}/>
      </Field>
      <Segmented label={t("sort_on")}
                 value={params.sort_order || "descending"}
                 options={[{value: "descending", title: t("descending")},
                           {value: "ascending", title: t("ascending")}]}
                 onChange={(value) => setParam({sort_order: value})}/>
      <LimitField params={params} setParam={setParam} max={limits.rows}
                  help="limit_rows"/>
    </>
  );
}

function SpanFields({params, setParam, dataset}) {
  return (
    <Field label={t("span")} help="span">
      <Select label={t("span")} options={options(dataset.spans)}
              value={params.span}
              onChange={(value) => setParam({span: value})}/>
    </Field>
  );
}

// The period whose values give a Levey-Jennings chart its mean and
// standard deviation; without one the chart shows the specification
function BaselineFields({params, setParam}) {
  const baseline = params.baseline || {};
  const change = (key, value) => {
    const next = {...baseline, [key]: value};
    setParam({baseline: next.min || next.max ? next : null});
  };
  return (
    <Field label={t("baseline")} help="baseline" group>
      <div className="sd-range">
        <DateInput label={t("baseline_from")} value={baseline.min}
                   onChange={(value) => change("min", value)}/>
        <span>{t("range_to")}</span>
        <DateInput label={t("baseline_to")} value={baseline.max}
                   onChange={(value) => change("max", value)}/>
      </div>
    </Field>
  );
}

// The objects charted: the most recent ones by a date
function ValuesFields({params, setParam, dataset, dateFields, limits}) {
  return (
    <>
      <Field label={t("date_field")} help="date_field_values">
        <Select label={t("date_field")} options={options(dateFields)}
                value={params.date_field || dataset.values.date_field}
                onChange={(value) => setParam({date_field: value})}/>
      </Field>
      <LimitField params={params} setParam={setParam}
                  max={dataset.values.reads_catalog
                    ? limits.catalog_points : limits.points}
                  fallback={DEFAULT_POINTS} help="limit_points"/>
      <BaselineFields params={params} setParam={setParam}/>
    </>
  );
}

// The fields of each source, by its name
export default {
  count: CountFields,
  group: GroupFields,
  timeseries: SeriesFields,
  list: ListFields,
  span: SpanFields,
  values: ValuesFields
};
