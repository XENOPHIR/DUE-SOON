"use strict";

const state = { view: "active", type: "", priority: "", offset: 0, limit: 50 };

async function loadList() {
  const params = new URLSearchParams({ view: state.view, limit: state.limit, offset: state.offset });
  if (state.type) params.set("type", state.type);
  if (state.priority) params.set("priority", state.priority);
  try {
    const page = await api("GET", `/v1/deadlines?${params}`);
    const today = localToday();
    const emptyText = state.view === "active" ? "No active deadlines yet." : "The archive is empty.";
    const cards = page.items.length
      ? page.items.map((deadline) => deadlineCard(deadline, today))
      : [el("p", { class: "empty" }, emptyText)];
    document.getElementById("list").replaceChildren(...cards);
    document.getElementById("total").textContent = `${page.total} in total`;
    document.getElementById("previous").hidden = state.offset === 0;
    document.getElementById("next").hidden = state.offset + state.limit >= page.total;
  } catch (error) {
    showMessage(document.getElementById("message"), describeError(error));
  }
}

document.addEventListener("DOMContentLoaded", () => {
  for (const tab of document.querySelectorAll("[data-view]")) {
    tab.addEventListener("click", () => {
      state.view = tab.dataset.view;
      state.offset = 0;
      for (const other of document.querySelectorAll("[data-view]")) {
        other.setAttribute("aria-pressed", String(other === tab));
      }
      loadList();
    });
  }
  for (const [id, key] of [["filter-type", "type"], ["filter-priority", "priority"]]) {
    document.getElementById(id).addEventListener("change", (event) => {
      state[key] = event.target.value;
      state.offset = 0;
      loadList();
    });
  }
  document.getElementById("previous").addEventListener("click", () => {
    state.offset = Math.max(0, state.offset - state.limit);
    loadList();
  });
  document.getElementById("next").addEventListener("click", () => {
    state.offset += state.limit;
    loadList();
  });
  loadList();
});
