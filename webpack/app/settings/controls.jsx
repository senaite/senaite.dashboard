import React, {useState} from "react";

import HelpTip from "../components/Help";
import Icon from "../components/Icon";

// Form controls of the settings panel, labelled the same way

// A label with the "?" of its help text `help_<help>`, if it has one
export function Label({text, help, className = "sd-field-label"}) {
  return (
    <span className="sd-labelrow">
      <span className={className}>{text}</span>
      {help ? <HelpTip topic={help} title={text}/> : null}
    </span>
  );
}

// A control with its label. A group of buttons or checkboxes labels
// itself and must not sit in a label: a click on the label would press
// its first button. `hint` says something about the state of the
// field; what the field is for goes into its `help`.
export function Field({label, help, hint, group, children}) {
  const Tag = group ? "div" : "label";
  return (
    <Tag className="sd-field">
      <Label text={label} help={help}/>
      {children}
      {hint ? <span className="sd-field-hint">{hint}</span> : null}
    </Tag>
  );
}

function Options({options}) {
  return options.map((option) => (
    <option key={option.value} value={option.value}>
      {option.title}
    </option>
  ));
}

// Options with a `group` are shown under it, after those without one
function groupOptions(options) {
  const groups = new Map();
  options.filter((option) => option.group).forEach((option) => {
    groups.set(option.group, (groups.get(option.group) || []).concat(option));
  });
  return groups;
}

export function Select({value, options, onChange, label, allowEmpty}) {
  const groups = groupOptions(options);
  return (
    <select className="sd-input" value={value === null ||
                                       value === undefined ? "" : value}
            aria-label={label}
            onChange={(event) => onChange(event.target.value || null)}>
      {allowEmpty !== undefined ? <option value="">{allowEmpty}</option>
        : null}
      <Options options={options.filter((option) => !option.group)}/>
      {[...groups].map(([group, grouped]) => (
        <optgroup key={group} label={group}>
          <Options options={grouped}/>
        </optgroup>
      ))}
    </select>
  );
}

// A choice among a few, as one row of buttons
export function Segmented({value, options, onChange, label}) {
  return (
    <div className="sd-segmented" role="radiogroup" aria-label={label}>
      {options.map((option) => (
        <button key={option.value} type="button" role="radio"
                aria-checked={value === option.value}
                onClick={() => onChange(option.value)}>
          {option.icon ? <Icon name={option.icon} size={16}/> : null}
          <span>{option.title}</span>
        </button>
      ))}
    </div>
  );
}

// A number in a range. What is typed stays as it is while the field
// has the focus, so that "12" can be typed where the least is 2; only
// a number in the range is taken over.
export function NumberInput({value, onChange, min, max, label}) {
  const [text, setText] = useState(null);
  const change = (event) => {
    const number = parseInt(event.target.value, 10);
    setText(event.target.value);
    if (number >= min && number <= max) {
      onChange(number);
    }
  };
  return (
    <input className="sd-input is-number" type="number" min={min} max={max}
           value={text === null ? value : text} aria-label={label}
           onChange={change} onBlur={() => setText(null)}/>
  );
}

// A number with decimals, or nothing: "0,5" and "0.5" alike. While the
// text is no number the value stays as it was; empty means none.
export function DecimalInput({value, onChange, label}) {
  const [text, setText] = useState(null);
  const change = (event) => {
    const typed = event.target.value;
    setText(typed);
    if (!typed.trim()) {
      onChange(null);
      return;
    }
    const number = Number(typed.trim().replace(",", "."));
    if (Number.isFinite(number)) {
      onChange(number);
    }
  };
  const shown = value === null || value === undefined ? "" : String(value);
  return (
    <input className="sd-input is-number" type="text" inputMode="decimal"
           value={text === null ? shown : text} aria-label={label}
           onChange={change} onBlur={() => setText(null)}/>
  );
}

// A day, as the ISO date "2026-09-01", or nothing
export function DateInput({value, onChange, label}) {
  return (
    <input className="sd-input is-date" type="date" value={value || ""}
           aria-label={label}
           onChange={(event) => onChange(event.target.value || null)}/>
  );
}

export function TextInput({value, onChange, label, placeholder, required}) {
  return (
    <input className="sd-input" type="text" value={value || ""}
           aria-label={label} placeholder={placeholder} required={required}
           onChange={(event) => onChange(event.target.value)}/>
  );
}

export function Section({title, help, children}) {
  return (
    <section className="sd-section">
      <h3 className="sd-section-title">
        <Label text={title} help={help} className="sd-section-text"/>
      </h3>
      {children}
    </section>
  );
}
