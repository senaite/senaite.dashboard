import React, {useState} from "react";
import {scaleLinear} from "d3-scale";
import {line} from "d3-shape";

import Tooltip, {TooltipRow} from "./Tooltip";
import {AXIS, DANGER, GRID, MUTED, SURFACE, WARNING} from "./theme";
import {format, t} from "../i18n";
import {formatDate, formatPeriod, formatValue, toTime} from "../format";

const MARGIN = {top: 10, right: 12, bottom: 24};
// Room for the names of the lines of a Levey-Jennings chart
const LJ_LABEL_SPACE = 34;
// The lines of a Levey-Jennings chart, in standard deviations
const SD_LEVELS = [-3, -2, -1, 0, 1, 2, 3];
const LABEL_CHAR_WIDTH = 7;
const LABEL_GAP = 12;
const TICK_SPACE = 28;
// Room per date label on the time axis
const DATE_SPACE = 72;
const DAY = 86400000;
// A point is hovered when the pointer is this close, in pixels
const NEAR = 24;

function leftMargin(ticks) {
  const longest = Math.max(1, ...ticks.map(
    (tick) => formatValue(tick).length));
  return LABEL_GAP + longest * LABEL_CHAR_WIDTH;
}

// A Levey-Jennings chart draws the values of one control around the
// mean of its baseline; the controls of several levels lie far apart,
// so together they are drawn as z-scores, in standard deviations
function ljScale(series) {
  if (!series.length || !series.every((serie) => serie.baseline)) {
    return null;
  }
  if (series.length === 1) {
    const {mean, sd} = series[0].baseline;
    return {mode: "value", mean, sd};
  }
  return {mode: "z", mean: 0, sd: 1};
}

// Where a point is drawn: its value, or its z-score
function yOf(point, lj) {
  return lj && lj.mode === "z" ? point.z : point.value;
}

// The points of all series, with their time, series and height
function allPoints(series, lj) {
  return series.flatMap((serie) => serie.points.map((point) => ({
    ...point, time: toTime(point.at), y: yOf(point, lj), serie
  }))).filter((point) => point.time !== null);
}

function isRejected(point) {
  return (point.rules || []).some((rule) => rule !== "1_2s");
}

// The color of a point that breaks a rule or leaves its range
function alertColor(point) {
  if (isRejected(point)) {
    return DANGER;
  }
  if ((point.rules || []).length) {
    return WARNING;
  }
  return point.out ? DANGER : null;
}

// The limits drawn: those of the one series, when it has them and is
// no Levey-Jennings chart, whose lines take their place
function limitsOf(series, lj) {
  if (series.length !== 1 || lj) {
    return {min: null, max: null};
  }
  return {min: series[0].min, max: series[0].max};
}

// The heights of the lines of a Levey-Jennings chart
function sdLines(lj) {
  return lj ? SD_LEVELS.map((level) => ({
    level, y: lj.mean + level * lj.sd
  })) : [];
}

function valueDomain(points, limits, lines) {
  const values = points.map((point) => point.y)
    .concat([limits.min, limits.max].filter((v) => v !== null))
    .concat(lines.map((line) => line.y));
  const low = Math.min(...values);
  const high = Math.max(...values);
  if (low === high) {
    const pad = Math.abs(low) * 0.1 || 1;
    return [low - pad, high + pad];
  }
  return [low, high];
}

function timeDomain(points) {
  const times = points.map((point) => point.time);
  const first = Math.min(...times);
  const last = Math.max(...times);
  if (first === last) {
    return [first - DAY, last + DAY];
  }
  const pad = (last - first) * 0.02;
  return [first - pad, last + pad];
}

// Evenly spread dates along the axis, each shown once
function dateTicks(x, width) {
  const count = Math.max(2, Math.floor(width / DATE_SPACE));
  const [first, last] = x.domain();
  const seen = new Set();
  const ticks = [];
  for (let index = 0; index < count; index++) {
    const time = first + (last - first) * (index + 0.5) / count;
    const label = formatPeriod(time, "day");
    if (!seen.has(label)) {
      seen.add(label);
      ticks.push({time, label});
    }
  }
  return ticks;
}

function ValueAxis({ticks, y, width}) {
  return (
    <g className="sd-axis">
      {ticks.map((tick) => (
        <g key={tick} transform={`translate(0,${y(tick)})`}>
          <line x1={0} x2={width} style={{stroke: GRID}}/>
          <text x={-8} dy="0.32em" textAnchor="end" style={{fill: MUTED}}>
            {formatValue(tick)}
          </text>
        </g>
      ))}
    </g>
  );
}

function TimeAxis({ticks, x, height}) {
  return (
    <g className="sd-axis">
      <line x1={0} x2={x.range()[1]} y1={height} y2={height}
            style={{stroke: AXIS}}/>
      {ticks.map((tick) => (
        <text key={tick.time} x={x(tick.time)} y={height + 16}
              textAnchor="middle" style={{fill: MUTED}}>
          {tick.label}
        </text>
      ))}
    </g>
  );
}

// The range of the specification: a band between the limits, and a
// dashed line at each
function Limits({limits, y, width, height}) {
  const {min, max} = limits;
  if (min === null && max === null) {
    return null;
  }
  const top = max === null ? 0 : y(max);
  const bottom = min === null ? height : y(min);
  return (
    <g className="sd-limits">
      <rect x={0} width={width} y={top} height={Math.max(0, bottom - top)}
            className="sd-limits-band"/>
      {[min, max].filter((value) => value !== null).map((value) => (
        <line key={value} x1={0} x2={width} y1={y(value)} y2={y(value)}
              className="sd-limits-line"/>
      ))}
    </g>
  );
}

// The mean of the baseline and the lines at 1, 2 and 3 standard
// deviations from it, named at their right end
function SdLines({lines, y, width}) {
  return (
    <g className="sd-axis sd-lj">
      {lines.map(({level, y: value}) => (
        <g key={level} transform={`translate(0,${y(value)})`}>
          <line x1={0} x2={width}
                className={`sd-lj-line is-${Math.abs(level)}`}/>
          <text x={width + 6} dy="0.32em" style={{fill: MUTED}}>
            {level === 0 ? "x̄" : `${level > 0 ? "+" : "−"}${
              Math.abs(level)}s`}
          </text>
        </g>
      ))}
    </g>
  );
}

function SeriesLine({serie, x, y, lj, color}) {
  const points = serie.points.map((point) => [x(toTime(point.at)),
                                              y(yOf(point, lj))]);
  if (points.length < 2) {
    return null;
  }
  return (
    <path d={line()(points)} fill="none" style={{stroke: color}}
          strokeWidth={1.5} strokeLinejoin="round" opacity={0.55}/>
  );
}

// A point: filled, red when out of range or rejecting its run, amber
// for a warning, hollow at a detection limit
function Dot({point, x, y, color, active}) {
  const alert = alertColor(point);
  const stroke = alert || color;
  const fill = point.limit ? SURFACE : stroke;
  return (
    <circle cx={x(point.time)} cy={y(point.y)}
            r={active ? 6 : alert ? 4.5 : 3.5} strokeWidth={2}
            style={{fill, stroke}}/>
  );
}

function Legend({series, colors}) {
  if (series.length < 2) {
    return null;
  }
  return (
    <ul className="sd-legend is-row">
      {series.map((serie) => (
        <li key={serie.key}>
          <span className="sd-swatch"
                style={{background: colors[serie.key]}}/>
          <span className="sd-legend-label">{serie.label}</span>
        </li>
      ))}
    </ul>
  );
}

function rangeText(point) {
  if (point.min === null && point.max === null) {
    return null;
  }
  if (point.min === null) {
    return `≤ ${formatValue(point.max)}`;
  }
  if (point.max === null) {
    return `≥ ${formatValue(point.min)}`;
  }
  return `${formatValue(point.min)} – ${formatValue(point.max)}`;
}

// How far a point lies from the mean of its baseline, e.g. "+2.4 SD"
function zText(z) {
  const sign = z > 0 ? "+" : z < 0 ? "−" : "";
  return `${sign}${formatValue(Math.round(Math.abs(z) * 10) / 10)} SD`;
}

// The Westgard rules a point breaks, as they are written: 1-3s, 2-2s
function rulesText(rules) {
  return rules.map((rule) => rule.replace("_", "-")).join(", ");
}

function PointTip({point, x, y, left, width, color}) {
  const range = rangeText(point);
  const rules = point.rules || [];
  return (
    <Tooltip x={left + x(point.time)} y={MARGIN.top + y(point.y)}
             width={width}>
      <div className="sd-tooltip-title">
        {format("value_of", {label: point.label,
                             date: formatDate(point.at)})}
      </div>
      <TooltipRow color={alertColor(point) || color}
                  label={point.serie.label} value={point.text}/>
      {typeof point.z === "number"
        ? <TooltipRow label={t("from_mean")} value={zText(point.z)}/>
        : null}
      {range ? <TooltipRow label={t("specification")} value={range}/>
        : null}
      {rules.length ? (
        <TooltipRow strong label={t(isRejected(point) ? "rule_rejects"
          : "rule_warns")} value={rulesText(rules)}/>
      ) : null}
      {point.out ? <TooltipRow strong label={t("out_of_range")}/> : null}
    </Tooltip>
  );
}

// The point closest to the pointer, if one is near enough
function nearest(points, x, y, px, py) {
  let best = null;
  let distance = NEAR;
  points.forEach((point) => {
    const d = Math.hypot(x(point.time) - px, y(point.y) - py);
    if (d < distance) {
      best = point;
      distance = d;
    }
  });
  return best;
}

// Values over time: one dot per object, a thin line per series, and
// the range of the specification behind them; with a baseline, the
// lines of a Levey-Jennings chart instead. A dot opens its object.
export default function ValueChart({series, colors, width, height}) {
  const [active, setActive] = useState(null);
  const lj = ljScale(series);
  const points = allPoints(series, lj);
  const limits = limitsOf(series, lj);
  const lines = sdLines(lj);
  const innerHeight = Math.max(10, height - MARGIN.top - MARGIN.bottom);
  const tickCount = Math.max(2, Math.min(5,
    Math.floor(innerHeight / TICK_SPACE)));
  const y = scaleLinear().domain(valueDomain(points, limits, lines))
    .nice(tickCount).range([innerHeight, 0]);
  const ticks = y.ticks(tickCount);
  const left = leftMargin(ticks);
  const right = MARGIN.right + (lj ? LJ_LABEL_SPACE : 0);
  const innerWidth = Math.max(10, width - left - right);
  const x = scaleLinear().domain(timeDomain(points))
    .range([0, innerWidth]);

  const onMove = (event) => {
    const box = event.currentTarget.getBoundingClientRect();
    setActive(nearest(points, x, y, event.clientX - box.left - left,
                      event.clientY - box.top - MARGIN.top));
  };
  const onClick = () => {
    if (active && active.url) {
      window.location.href = active.url;
    }
  };
  return (
    <div className="sd-timechart">
      <div className="sd-timechart-plot">
        <svg width={width} height={height} onMouseMove={onMove}
             onMouseLeave={() => setActive(null)} onClick={onClick}
             className={active ? "is-pickable" : null} role="img"
             aria-label={series.map((serie) => serie.label).join(", ")}>
          <g transform={`translate(${left},${MARGIN.top})`}>
            <ValueAxis ticks={ticks} y={y} width={innerWidth}/>
            <Limits limits={limits} y={y} width={innerWidth}
                    height={innerHeight}/>
            <SdLines lines={lines} y={y} width={innerWidth}/>
            <TimeAxis ticks={dateTicks(x, innerWidth)} x={x}
                      height={innerHeight}/>
            {series.map((serie) => (
              <SeriesLine key={serie.key} serie={serie} x={x} y={y}
                          lj={lj} color={colors[serie.key]}/>
            ))}
            {points.map((point) => (
              <Dot key={point.uid} point={point} x={x} y={y}
                   color={colors[point.serie.key]}
                   active={active && active.uid === point.uid}/>
            ))}
          </g>
        </svg>
        {active ? (
          <PointTip point={active} x={x} y={y} left={left} width={width}
                    color={colors[active.serie.key]}/>
        ) : null}
      </div>
      <Legend series={series} colors={colors}/>
    </div>
  );
}
