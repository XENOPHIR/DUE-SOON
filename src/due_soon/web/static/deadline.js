"use strict";

const deadlineId = document.querySelector("main").dataset.deadlineId;

function formBody(form) {
  const data = new FormData(form);
  const body = {
    title: data.get("title"),
    type: data.get("type"),
    due_date: data.get("due_date"),
    due_time: data.get("due_time") || null,
    notes: data.get("notes") || null,
  };
  if (data.get("priority")) body.priority = data.get("priority");
  if (data.get("prep_days") !== "") body.prep_days = Number(data.get("prep_days"));
  return body;
}

function fill(form, deadline) {
  form.elements.title.value = deadline.title;
  form.elements.type.value = deadline.type;
  form.elements.due_date.value = deadline.due_date;
  form.elements.due_time.value = deadline.due_time ? deadline.due_time.slice(0, 5) : "";
  form.elements.priority.value = deadline.priority;
  form.elements.prep_days.value = deadline.prep_days;
  form.elements.notes.value = deadline.notes || "";
  const archived = deadline.status !== "active";
  document.getElementById("status").textContent = archived
    ? `Status: ${deadline.status}. Start preparing: ${formatDate(deadline.start_on)}`
    : `Start preparing: ${formatDate(deadline.start_on)}`;
  for (const button of form.querySelectorAll("[data-status]")) {
    button.hidden = archived ? button.dataset.status !== "active" : button.dataset.status === "active";
  }
  document.getElementById("delete").hidden = false;
}

document.addEventListener("DOMContentLoaded", async () => {
  const form = document.getElementById("deadline-form");
  const message = document.getElementById("message");

  if (deadlineId) {
    try {
      fill(form, await api("GET", `/v1/deadlines/${deadlineId}`));
    } catch (error) {
      showMessage(message, describeError(error));
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      if (deadlineId) {
        fill(form, await api("PATCH", `/v1/deadlines/${deadlineId}`, formBody(form)));
        showMessage(message, "Saved", "success");
      } else {
        await api("POST", "/v1/deadlines", formBody(form));
        location.assign("/now");
      }
    } catch (error) {
      showMessage(message, describeError(error));
    }
  });

  for (const button of form.querySelectorAll("[data-status]")) {
    button.addEventListener("click", async () => {
      try {
        await api("PATCH", `/v1/deadlines/${deadlineId}`, { status: button.dataset.status });
        location.assign(button.dataset.status === "active" ? `/deadlines/${deadlineId}` : "/now");
      } catch (error) {
        showMessage(message, describeError(error));
      }
    });
  }

  document.getElementById("delete").addEventListener("click", async () => {
    if (!confirm("Delete this deadline? It disappears from the app.")) return;
    try {
      await api("DELETE", `/v1/deadlines/${deadlineId}`);
      location.assign("/deadlines");
    } catch (error) {
      showMessage(message, describeError(error));
    }
  });
});
