"use strict";

document.addEventListener("DOMContentLoaded", async () => {
  const form = document.getElementById("settings-form");
  const message = document.getElementById("message");

  try {
    const me = await api("GET", "/v1/me");
    document.getElementById("email").textContent = `Signed in as ${me.email}`;
    form.elements.timezone.value = me.timezone;
    form.elements.report_time.value = me.report_time.slice(0, 5);
    form.elements.remind_hours_before.value = me.remind_hours_before;
  } catch (error) {
    showMessage(message, describeError(error));
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    try {
      await api("PATCH", "/v1/me", {
        timezone: data.get("timezone"),
        report_time: data.get("report_time"),
        remind_hours_before: Number(data.get("remind_hours_before")),
      });
      showMessage(message, "Saved", "success");
    } catch (error) {
      showMessage(message, describeError(error));
    }
  });

  document.getElementById("sign-out").addEventListener("click", async () => {
    try {
      await api("DELETE", "/v1/auth/token");
      location.assign("/login");
    } catch (error) {
      showMessage(message, describeError(error));
    }
  });
});
