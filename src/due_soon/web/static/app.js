"use strict";
// Helpers for every page: API calls with the session cookie and the CSRF header,
// messages, and building elements with textContent only (no HTML from data).

const CSRF_COOKIE = "due_soon_csrf";

const TYPE_LABELS = {
  exam: "Exam",
  independent_work: "Independent work",
  interview: "Interview",
  documents: "Documents",
  other: "Other",
};
const PRIORITY_LABELS = { high: "High", medium: "Medium", low: "Low" };

class ApiError extends Error {
  constructor(status, error) {
    super((error && error.message) || `Request failed (${status})`);
    this.status = status;
    this.details = (error && error.details) || [];
  }
}

function readCookie(name) {
  const prefix = `${name}=`;
  const found = document.cookie.split("; ").find((part) => part.startsWith(prefix));
  return found ? decodeURIComponent(found.slice(prefix.length)) : "";
}

async function api(method, path, body, { form = false } = {}) {
  const headers = { Accept: "application/json" };
  const options = { method, headers, credentials: "same-origin" };
  if (body !== undefined) {
    if (form) {
      options.body = new URLSearchParams(body);
    } else {
      headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
  }
  if (method !== "GET") {
    headers["X-CSRF-Token"] = readCookie(CSRF_COOKIE);
  }
  const response = await fetch(path, options);
  if (response.status === 401 && location.pathname !== "/login") {
    location.assign("/login");
    throw new ApiError(401, null);
  }
  if (response.status === 204) {
    return null;
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, data && data.error);
  }
  return data;
}

function describeError(error) {
  if (!(error instanceof ApiError)) {
    return "Could not reach the server. Check the connection and try again.";
  }
  const fields = error.details.map((detail) => `${detail.field}: ${detail.message}`);
  return [error.message, ...fields].join("\n");
}

function showMessage(element, text, kind = "error") {
  element.textContent = text;
  element.className = `message ${kind}`;
  element.hidden = !text;
}

function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === "class") {
      node.className = value;
    } else if (name.startsWith("on")) {
      node.addEventListener(name.slice(2), value);
    } else {
      node.setAttribute(name, value);
    }
  }
  for (const child of children) {
    if (child !== null && child !== undefined && child !== false) {
      node.append(child);
    }
  }
  return node;
}

function pad(number) {
  return String(number).padStart(2, "0");
}

function localToday() {
  const now = new Date();
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

function dateValue(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return Date.UTC(year, month - 1, day);
}

function formatDate(isoDate) {
  return new Date(dateValue(isoDate)).toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

function relativeDays(fromIsoDate, toIsoDate) {
  const days = Math.round((dateValue(toIsoDate) - dateValue(fromIsoDate)) / 86400000);
  if (days === 0) return "today";
  if (days === 1) return "tomorrow";
  if (days === -1) return "yesterday";
  return days > 0 ? `in ${days} days` : `${-days} days ago`;
}

function dueText(deadline, today) {
  const time = deadline.due_time ? `, ${deadline.due_time.slice(0, 5)}` : "";
  return `Due ${formatDate(deadline.due_date)}${time} (${relativeDays(today, deadline.due_date)})`;
}

function deadlineCard(deadline, today, actions = []) {
  const preparing =
    deadline.prep_days > 0 && deadline.status === "active"
      ? el("p", { class: "start" }, `Start preparing: ${formatDate(deadline.start_on)}`)
      : null;
  return el(
    "article",
    { class: `card priority-${deadline.priority}` },
    el("a", { class: "card-title", href: `/deadlines/${deadline.id}` }, deadline.title),
    el(
      "p",
      { class: "badges" },
      el("span", { class: "badge" }, TYPE_LABELS[deadline.type]),
      el("span", { class: `badge ${deadline.priority}` }, PRIORITY_LABELS[deadline.priority]),
      deadline.status !== "active" ? el("span", { class: "badge" }, deadline.status) : null,
    ),
    el("p", { class: "when" }, dueText(deadline, today)),
    preparing,
    actions.length ? el("div", { class: "actions" }, ...actions) : null,
  );
}
