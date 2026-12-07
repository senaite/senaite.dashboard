import React from "react";

import ValueChart from "../charts/ValueChart";
import {groupColors} from "../colors";
import {ACCENT} from "../charts/theme";
import {format, t} from "../i18n";
import {formatNumber} from "../format";

// Room the legend and the line below the chart take
const LEGEND_HEIGHT = 30;
const FOOT_HEIGHT = 24;

// How many objects have a value, of how many found, and how many of
// those are out of their range
function Foot({data}) {
  return (
    <div className="sd-valuechart-foot">
      <span>{format("of_total", {shown: formatNumber(data.measured),
                                 total: formatNumber(data.total)})}</span>
      {data.out ? (
        <span className="is-out">
          {format("out_of_range_count", {count: formatNumber(data.out)})}
        </span>
      ) : null}
    </div>
  );
}

// A limit counts only as a number; a tile may hold anything, sent by
// hand or saved by an older editor
function isSet(value) {
  return typeof value === "number" && Number.isFinite(value);
}

// The limits a tile sets itself take the place of the specification's,
// and decide which points are out of range
function withTileLimits(series, options) {
  if (!isSet(options.min) && !isSet(options.max)) {
    return series;
  }
  const outside = (value) => (isSet(options.min) && value < options.min) ||
    (isSet(options.max) && value > options.max);
  return series.map((serie) => ({
    ...serie,
    min: isSet(options.min) ? options.min : null,
    max: isSet(options.max) ? options.max : null,
    points: serie.points.map((point) => ({
      ...point,
      min: isSet(options.min) ? options.min : null,
      max: isSet(options.max) ? options.max : null,
      out: outside(point.value)
    }))
  }));
}

function countOut(series) {
  return series.reduce((sum, serie) =>
    sum + serie.points.filter((point) => point.out).length, 0);
}

// The values of the objects of a tile over time, e.g. the results of
// one analysis, with its specification behind them
export default function ValuesTile({tile, data, size}) {
  const series = withTileLimits(data.series || [], tile.options || {});
  if (!series.length) {
    return <p className="sd-empty">{t("no_values")}</p>;
  }
  const colors = series.length > 1 ? groupColors(series, null)
    : {[series[0].key]: ACCENT};
  const legend = series.length > 1 ? LEGEND_HEIGHT : 0;
  return (
    <div className="sd-valuechart">
      <ValueChart series={series} colors={colors} width={size.width}
                  height={Math.max(60, size.height - legend - FOOT_HEIGHT)}/>
      <Foot data={{...data, out: countOut(series)}}/>
    </div>
  );
}
