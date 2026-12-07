import React, {useState} from "react";
import {scaleLinear} from "d3-scale";
import {line} from "d3-shape";

import Tooltip, {TooltipRow} from "./Tooltip";
import {AXIS, DANGER, GRID, MUTED, SURFACE} from "./theme";
import {format, t} from "../i18n";
import {formatDate, formatValue, toTime} from "../format";

const MARGIN = {top: 10, right: 12, bottom: 24};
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

// The points of all series, with their time and series
function allPoints(series) {
  return series.flatMap((serie) => serie.points.map((point) => ({
    ...point, time: toTime(point.at), serie
  }))).filter((point) => point.time !== null);
}

// The limits drawn: those of the one series, when it has them
function limitsOf(series) {
  if (series.length !== 1) {
    return {min: null, max: null};
  }
  return {min: series[0].min, max: series[0].max};
}

function valueDomain(points, limits) {
  const values = points.map((point) => point.value)
    .concat([limits.min, limits.max].filter((v) => v !== null));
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
    const label = formatDate(time).replace(/,? \d{4}$/, "");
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

function SeriesLine({serie, x, y, color}) {
  const points = serie.points.map((point) => [x(toTime(point.at)),
                                              y(point.value)]);
  if (points.length < 2) {
    return null;
  }
  return (
    <path d={line()(points)} fill="none" style={{stroke: color}}
          strokeWidth={1.5} strokeLinejoin="round" opacity={0.55}/>
  );
}

// A point: filled, red when out of range, hollow at a detection limit
function Dot({point, x, y, color, active}) {
  const stroke = point.out ? DANGER : color;
  const fill = point.limit ? SURFACE : stroke;
  return (
    <circle cx={x(point.time)} cy={y(point.value)}
            r={active ? 6 : point.out ? 4.5 : 3.5} strokeWidth={2}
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

function PointTip({point, x, y, left, width, color}) {
  const range = rangeText(point);
  return (
    <Tooltip x={left + x(point.time)} y={MARGIN.top + y(point.value)}
             width={width}>
      <div className="sd-tooltip-title">
        {format("value_of", {label: point.label,
                             date: formatDate(point.at)})}
      </div>
      <TooltipRow color={point.out ? DANGER : color}
                  label={point.serie.label} value={point.text}/>
      {range ? <TooltipRow label={t("specification")} value={range}/>
        : null}
      {point.out ? <TooltipRow strong label={t("out_of_range")}/> : null}
    </Tooltip>
  );
}

// The point closest to the pointer, if one is near enough
function nearest(points, x, y, px, py) {
  let best = null;
  let distance = NEAR;
  points.forEach((point) => {
    const d = Math.hypot(x(point.time) - px, y(point.value) - py);
    if (d < distance) {
      best = point;
      distance = d;
    }
  });
  return best;
}

// Values over time: one dot per object, a thin line per series, and
// the range of the specification behind them. A dot opens its object.
export default function ValueChart({series, colors, width, height}) {
  const [active, setActive] = useState(null);
  const points = allPoints(series);
  const limits = limitsOf(series);
  const innerHeight = Math.max(10, height - MARGIN.top - MARGIN.bottom);
  const tickCount = Math.max(2, Math.min(5,
    Math.floor(innerHeight / TICK_SPACE)));
  const y = scaleLinear().domain(valueDomain(points, limits))
    .nice(tickCount).range([innerHeight, 0]);
  const ticks = y.ticks(tickCount);
  const left = leftMargin(ticks);
  const innerWidth = Math.max(10, width - left - MARGIN.right);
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
            <TimeAxis ticks={dateTicks(x, innerWidth)} x={x}
                      height={innerHeight}/>
            {series.map((serie) => (
              <SeriesLine key={serie.key} serie={serie} x={x} y={y}
                          color={colors[serie.key]}/>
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
