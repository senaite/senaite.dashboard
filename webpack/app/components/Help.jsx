import React, {useEffect, useLayoutEffect, useRef, useState} from "react";
import {createPortal} from "react-dom";

import {t} from "../i18n";

// The "?" next to a field and the card it opens: the field's name as
// title, then the help text `help_<topic>` a line each. A line that
// starts with "Example:", "Empty:" or "Note:" (German "Beispiel:",
// "Leer:", "Achtung:"), or with a choice in quotes ("Columns": ...),
// is drawn with an icon of its own and that word in bold.
//
// The card opens on hover, on focus and on a tap, and stays open after
// a click until the next click elsewhere or Escape. It is placed on
// the page, not in the field, so a table that scrolls does not cut it
// off; in an open dialog it goes into the dialog, which the browser
// draws above everything else.

const LINE = new RegExp(
  "^(?:(Example|Beispiel)|(Empty|Leer)|(Note|Achtung)" +
  "|[\"„]([^\"“]+)[\"“])\\s*:\\s*(.*)$");

// The gap between the "?" and the card, and to the edge of the window
const GAP = 6;
const MARGIN = 8;
// How long the card stays when the pointer leaves, to reach the card
const LEAVE_MS = 150;

// (kind, label, text) of a line of a help text
export function helpLine(line) {
  const text = line.trim();
  const found = LINE.exec(text);
  if (!found) {
    return {kind: "lead", label: "", text};
  }
  const [, example, empty, , choice, rest] = found;
  if (choice) {
    return {kind: "choice", label: choice, text: rest};
  }
  const kind = example ? "example" : empty ? "empty" : "note";
  return {kind, label: example || empty || found[3], text: rest};
}

function LineIcon({kind}) {
  const props = {className: "sd-tip-icon", viewBox: "0 0 22 16",
                 "aria-hidden": true};
  switch (kind) {
  case "choice":
    return (
      <svg {...props}>
        <rect x="1" y="2.5" width="20" height="11" rx="3" fill="none"
              stroke="currentColor" strokeWidth="1.4"/>
        <path d="M6 8h10" stroke="currentColor" strokeWidth="1.4"
              strokeLinecap="round"/>
      </svg>
    );
  case "empty":
    return (
      <svg {...props}>
        <rect x="1" y="2.5" width="20" height="11" rx="2" fill="none"
              stroke="currentColor" strokeWidth="1.3"
              strokeDasharray="2.5 2"/>
      </svg>
    );
  case "example":
    return (
      <svg {...props}>
        <path d="M5 12c0-3 1-5 3.5-6.5M12 12c0-3 1-5 3.5-6.5" fill="none"
              stroke="currentColor" strokeWidth="1.6"
              strokeLinecap="round"/>
      </svg>
    );
  default:
    return (
      <svg {...props}>
        <path d="M11 1.8 20 14.2H2z" fill="none" stroke="currentColor"
              strokeWidth="1.4" strokeLinejoin="round"/>
        <path d="M11 6.3v3.9" stroke="currentColor" strokeWidth="1.5"
              strokeLinecap="round"/>
        <circle cx="11" cy="12.2" r=".9" fill="currentColor"/>
      </svg>
    );
  }
}

function HelpLine({line}) {
  const {kind, label, text} = helpLine(line);
  if (kind === "lead") {
    return <p className="sd-tip-lead">{text}</p>;
  }
  return (
    <p className={`sd-tip-row is-${kind}`}>
      <LineIcon kind={kind}/>
      <span>{label ? <b>{label}:</b> : null}{label ? " " : null}{text}</span>
    </p>
  );
}

export function helpLines(text) {
  return text.split("\n").filter((line) => line.trim());
}

// Where the card goes: below the "?", above it when there is no room
// below, and always inside the window
function placeCard(anchor, card) {
  const width = card.offsetWidth;
  const height = card.offsetHeight;
  const left = Math.min(Math.max(anchor.left - 12, MARGIN),
                        window.innerWidth - width - MARGIN);
  const below = anchor.bottom + GAP;
  const top = below + height + MARGIN > window.innerHeight
    ? Math.max(anchor.top - GAP - height, MARGIN) : below;
  return {left, top};
}

// Calls `onOutside` on a press outside the elements of `refs`, while
// `active`
function useOutside(active, refs, onOutside) {
  const latest = useRef({refs, onOutside});
  latest.current = {refs, onOutside};
  useEffect(() => {
    if (!active) {
      return undefined;
    }
    const handle = (event) => {
      const inside = latest.current.refs.some((ref) => ref.current &&
        ref.current.contains(event.target));
      if (!inside) {
        latest.current.onOutside();
      }
    };
    document.addEventListener("pointerdown", handle);
    return () => document.removeEventListener("pointerdown", handle);
  }, [active]);
}

// Hovered or focused, closing a moment after the pointer left
function useHover() {
  const [hovered, setHovered] = useState(false);
  const timer = useRef(null);
  const stop = () => clearTimeout(timer.current);
  useEffect(() => stop, []);
  const enter = () => {
    stop();
    setHovered(true);
  };
  const leave = () => {
    stop();
    timer.current = setTimeout(() => setHovered(false), LEAVE_MS);
  };
  const close = () => {
    stop();
    setHovered(false);
  };
  return {hovered, enter, leave, close};
}

export default function HelpTip({topic, title}) {
  const {hovered, enter, leave, close} = useHover();
  const [pinned, setPinned] = useState(false);
  const [place, setPlace] = useState(null);
  const anchor = useRef(null);
  const card = useRef(null);
  const open = hovered || pinned;
  const text = t(`help_${topic}`);

  useLayoutEffect(() => {
    if (!open) {
      setPlace(null);
      return;
    }
    setPlace(placeCard(anchor.current.getBoundingClientRect(),
                       card.current));
  }, [open]);

  useOutside(pinned, [anchor, card], () => setPinned(false));

  const toggle = (event) => {
    // The "?" sits in the label of its field: keep the click from
    // reaching the field
    event.preventDefault();
    event.stopPropagation();
    setPinned(!pinned);
  };
  const onKeyDown = (event) => {
    if (event.key === "Enter" || event.key === " ") {
      toggle(event);
    } else if (event.key === "Escape" && open) {
      event.preventDefault();
      event.stopPropagation();
      setPinned(false);
      close();
    }
  };
  const lines = helpLines(text);
  const target = anchor.current &&
    (anchor.current.closest("dialog") || document.body);

  return (
    <>
      <span ref={anchor} className="sd-help" role="button" tabIndex={0}
            aria-label={`${t("help")}: ${lines.join(" ")}`}
            aria-expanded={open}
            onClick={toggle} onKeyDown={onKeyDown}
            onMouseEnter={enter} onMouseLeave={leave}
            onFocus={enter} onBlur={close}>?</span>
      {open && target ? createPortal(
        <div ref={card} className="sd-tip" role="tooltip"
             style={place ? {left: place.left, top: place.top}
               : {visibility: "hidden"}}
             onMouseEnter={enter} onMouseLeave={leave}>
          <div className="sd-tip-head">
            <span className="sd-tip-ring" aria-hidden="true">?</span>
            <strong>{title}</strong>
          </div>
          {lines.map((line, index) => <HelpLine key={index} line={line}/>)}
        </div>, target) : null}
    </>
  );
}
