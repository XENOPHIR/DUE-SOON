"use strict";

const ZONES = {
  overdue: ["Overdue", "The due date has passed"],
  today_or_tomorrow: ["Today or tomorrow", "Due very soon"],
  time_to_start: ["Time to start", "The preparation days have begun"],
  soon: ["Soon", "Preparation starts within a week"],
  later: ["Later", "Nothing to do yet"],
};

async function markDone(id) {
  try {
    await api("PATCH", `/v1/deadlines/${id}`, { status: "done" });
    await loadAgenda();
  } catch (error) {
    showMessage(document.getElementById("message"), describeError(error));
  }
}

function zoneSection(zone, today) {
  const [title, hint] = ZONES[zone.zone];
  const doneButton = (deadline) =>
    el("button", { type: "button", onclick: () => markDone(deadline.id) }, "Done");
  const content = zone.items.length
    ? el("div", { class: "cards" }, ...zone.items.map((d) => deadlineCard(d, today, [doneButton(d)])))
    : el("p", { class: "empty" }, "Nothing here");
  return el(
    "section",
    { class: `zone zone-${zone.zone}` },
    el("h2", {}, title, " ", el("span", { class: "count" }, String(zone.items.length))),
    el("p", { class: "muted" }, hint),
    content,
  );
}

async function loadAgenda() {
  try {
    const agenda = await api("GET", "/v1/agenda");
    document.getElementById("today").textContent = `Today is ${formatDate(agenda.today)}`;
    const sections = agenda.zones.map((zone) => zoneSection(zone, agenda.today));
    document.getElementById("zones").replaceChildren(...sections);
  } catch (error) {
    showMessage(document.getElementById("message"), describeError(error));
  }
}

document.addEventListener("DOMContentLoaded", loadAgenda);
