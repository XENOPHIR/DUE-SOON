"use strict";

async function signIn(email, password) {
  await api("POST", "/v1/auth/token", { username: email, password }, { form: true });
  location.assign("/now");
}

document.addEventListener("DOMContentLoaded", () => {
  // Already signed in: go straight to the app
  api("GET", "/v1/me")
    .then(() => location.assign("/now"))
    .catch(() => {});

  const signInForm = document.getElementById("sign-in");
  signInForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(signInForm);
    try {
      await signIn(data.get("email"), data.get("password"));
    } catch (error) {
      showMessage(document.getElementById("sign-in-message"), describeError(error));
    }
  });

  const registerForm = document.getElementById("register");
  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(registerForm);
    const body = { email: data.get("email"), password: data.get("password") };
    if (data.get("invite_code")) {
      body.invite_code = data.get("invite_code");
    }
    try {
      await api("POST", "/v1/auth/register", body);
      await signIn(body.email, body.password);
    } catch (error) {
      showMessage(document.getElementById("register-message"), describeError(error));
    }
  });
});
