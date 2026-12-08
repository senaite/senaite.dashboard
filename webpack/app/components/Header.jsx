import React, {useEffect, useRef, useState} from "react";

import Icon from "./Icon";
import Loader from "./Loader";
import {formatDateTime, formatToday, hourOf} from "../format";
import {format, t, titleText} from "../i18n";

// The answers are often cached and back at once: the button turns at
// least this long, so that a click is seen to do something
const REFRESH_MIN_MS = 600;

function greeting(now) {
  const hour = hourOf(now);
  if (hour < 12) {
    return t("good_morning");
  }
  return hour < 18 ? t("good_afternoon") : t("good_evening");
}

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function RefreshButton({updated, onRefresh}) {
  const [busy, setBusy] = useState(false);
  const refresh = async () => {
    setBusy(true);
    try {
      await Promise.all([onRefresh(), wait(REFRESH_MIN_MS)]);
    } finally {
      setBusy(false);
    }
  };
  return (
    <button type="button" className={"sd-refresh" + (busy ? " is-busy" : "")}
            onClick={refresh} disabled={busy} aria-busy={busy}
            title={t("refresh")}>
      <Icon name="refresh" size={16}/>
      <span role="status">
        {busy ? t("refreshing")
          : updated ? format("last_updated",
                             {time: formatDateTime(updated)})
            : t("refresh")}
      </span>
    </button>
  );
}

export function Greeting({user, now, updated, onRefresh}) {
  return (
    <div className="sd-greeting">
      <div>
        <h1 className="sd-hello">
          {greeting(now)}, {user.fullname.split(" ")[0]}
        </h1>
        <p className="sd-today">{formatToday(now)}</p>
      </div>
      <RefreshButton updated={updated} onRefresh={onRefresh}/>
    </div>
  );
}

function TabBadge({dashboard, manage}) {
  if (!manage || dashboard.kind !== "global") {
    return null;
  }
  if (!dashboard.published) {
    return <span className="sd-badge is-draft">{t("not_published")}</span>;
  }
  if (dashboard.has_changes) {
    return (
      <span className="sd-badge is-draft"
            title={t("unpublished_changes")}>{t("draft")}</span>
    );
  }
  return null;
}

// The dashboards a user can switch between. Each is a page of its own,
// so this is navigation, not a tab widget.
// The list of dashboards, when there are more than room: it scrolls
// sideways, by the buttons at its ends and by the wheel, and keeps the
// dashboard open in view
function useTabList(activeId, count) {
  const ref = useRef(null);
  const [ends, setEnds] = useState({left: false, right: false});
  useEffect(() => {
    const list = ref.current;
    if (!list) {
      return undefined;
    }
    const measure = () => setEnds({
      left: list.scrollLeft > 1,
      right: list.scrollLeft + list.clientWidth < list.scrollWidth - 1
    });
    // A wheel turned over the list scrolls it sideways, where it can
    const wheel = (event) => {
      if (list.scrollWidth <= list.clientWidth || !event.deltaY) {
        return;
      }
      event.preventDefault();
      list.scrollLeft += event.deltaY;
    };
    measure();
    list.addEventListener("scroll", measure);
    list.addEventListener("wheel", wheel, {passive: false});
    const observer = typeof ResizeObserver === "undefined"
      ? null : new ResizeObserver(measure);
    if (observer) {
      observer.observe(list);
    }
    return () => {
      list.removeEventListener("scroll", measure);
      list.removeEventListener("wheel", wheel);
      if (observer) {
        observer.disconnect();
      }
    };
  }, [count]);
  useEffect(() => {
    const list = ref.current;
    const active = list && list.querySelector("[aria-current='page']");
    if (active && active.scrollIntoView) {
      active.scrollIntoView({block: "nearest", inline: "nearest"});
    }
  }, [activeId]);
  const scroll = (direction) => {
    const list = ref.current;
    if (list) {
      list.scrollBy({left: direction * list.clientWidth * 0.8,
                     behavior: "smooth"});
    }
  };
  return {ref, ends, scroll};
}

function ScrollButton({direction, onScroll}) {
  return (
    <button type="button" className="sd-tabs-scroll" tabIndex={-1}
            aria-label={t(direction < 0 ? "scroll_back" : "scroll_on")}
            onClick={() => onScroll(direction)}>
      <Icon name={direction < 0 ? "chevron-left" : "chevron-right"}
            size={16}/>
    </button>
  );
}

export function Tabs({dashboards, activeId, manage, progress, onOpen,
                     children}) {
  const list = useTabList(activeId, dashboards.length);
  return (
    <nav className="sd-tabs" aria-label={t("dashboards")}>
      {progress ? (
        <div className="sd-tabs-status">
          <Loader label={format("loading_progress", progress)}/>
        </div>
      ) : null}
      {list.ends.left ? (
        <ScrollButton direction={-1} onScroll={list.scroll}/>
      ) : null}
      <ul ref={list.ref}>
        {dashboards.map((dashboard) => (
          <li key={dashboard.id}>
            <button type="button" className="sd-tab"
                    aria-current={dashboard.id === activeId
                      ? "page" : undefined}
                    onClick={() => onOpen(dashboard.id)}
                    title={dashboard.kind === "personal"
                      ? t("personal") : t("global")}>
              {dashboard.kind === "personal"
                ? <Icon name="user" size={14}/> : null}
              <span>{titleText(dashboard.title)}</span>
              <TabBadge dashboard={dashboard} manage={manage}/>
            </button>
          </li>
        ))}
      </ul>
      {list.ends.right ? (
        <ScrollButton direction={1} onScroll={list.scroll}/>
      ) : null}
      {children}
    </nav>
  );
}
