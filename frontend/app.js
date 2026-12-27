import { api, session } from "./api.js";
import { accountForm } from "./accounts.js";
import { managementTools, managementForm, managedResources } from "./management.js";
import { button, element, notice, submitOnce } from "./ui.js";
import { listView, screens, archiveView } from "./views.js";
import { registrationView } from "./registration.js";
import { lecturerView, historyView } from "./learning.js";
import { reportsView } from "./reports.js";

const menus = {
  student: ["catalog", "lecturers", "offerings", "courses", "classes", "schedule", "history"],
  lecturer: ["teaching", "old", "catalog", "offerings"],
  manager: ["users", "departments", "terms", "catalog", "offerings", "sections", "archive", "reports"],
};
const login = document.querySelector("#login");
const form = document.querySelector("#login-form");
const workspace = document.querySelector("#workspace");
const content = document.querySelector("#content");
const menu = document.querySelector("#menu");
const account = document.querySelector("#session");
const identity = document.querySelector("#identity");
const feedback = document.querySelector("#login-message");
let role;
let view;
let expiry;

function signedOut(message = "") {
  view?.abort();
  clearTimeout(expiry);
  session.clear();
  role = null;
  workspace.hidden = true;
  content.replaceChildren();
  account.replaceChildren();
  identity.replaceChildren();
  menu.replaceChildren();
  history.replaceState(null, "", location.pathname);
  login.hidden = false;
  form.reset();
  feedback.textContent = message;
  feedback.className = message ? "error" : "";
  document.title = "Sign in · Course & Enrollment";
  form.elements.email.focus();
}
window.addEventListener("session-ended", event => signedOut(event.detail));
window.addEventListener("popstate", () => page(location.hash.slice(1), history.state ?? {}));
document.querySelector("#skip").addEventListener("click", event => {
  event.preventDefault();
  content.focus();
});

function page(key, { edit = false, id, success, action } = {}) {
  if (!menus[role]?.includes(key)) return;
  // One history entry per screen, so Back, Forward and Refresh keep the user's place.
  const entry = { key, edit, id, action };
  if (JSON.stringify(history.state) !== JSON.stringify(entry)) {
    history[history.state ? "pushState" : "replaceState"](entry, "", "#" + key);
  }
  view?.abort();
  view = new AbortController();
  const signal = view.signal;
  const screen = screens[key];
  const title = action ?? (edit ? (id ? "Edit account" : "Create account") : screen.title);
  document.title = title + " · Course & Enrollment";
  for (const item of menu.children) {
    if (item.dataset.key === key) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  const root = element("div");
  const head = element("div", "page-head");
  head.append(element("h1", "", title));
  content.replaceChildren(head);
  if (success) content.append(notice(success));
  content.append(root);
  menu.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "center" });
  content.focus({ preventScroll: true });
  if (key === "users" && edit) {
    accountForm(root, id, signal, message => page("users", { success: message }));
    return;
  }
  if (key === "users") {
    const create = button("Create account", () => page("users", { edit: true }), true);
    head.append(create);
  }
  if (role === "manager" && managedResources[key]) {
    if (action) {
      managementForm(root, key, id, action, signal, message => page(key, { success: message }));
      return;
    }
    const tools = managementTools(head, key, (action, id) => page(key, { action, id }));
    listView(root, screen, signal, null, tools);
    return;
  }
  const editUser = userId => page("users", { edit: true, id: userId });
  if (role === "student" && ["courses", "classes", "offerings", "schedule"].includes(key)) {
    registrationView(root, key, signal);
  } else if (key === "history") historyView(root, signal);
  else if (key === "teaching" || key === "old") lecturerView(root, signal, key === "teaching");
  else if (key === "archive") archiveView(root, signal, editUser);
  else if (key === "reports") reportsView(root, signal);
  else listView(root, screen, signal, editUser);
}

async function establishSession() {
  const token = session.token;
  const user = await api("/auth/me");
  if (!token || token !== session.token) return;
  role = user.role.toLowerCase();
  if (!Object.hasOwn(menus, role)) throw new Error("This account role is not supported.");
  identity.replaceChildren(element("strong", "", user.full_name), element("span", "", user.role));
  account.replaceChildren(button("Sign out", () => signedOut()));
  menu.replaceChildren();
  for (const key of menus[role]) {
    const item = element("button", "", screens[key].title);
    item.type = "button";
    item.dataset.key = key;
    item.addEventListener("click", () => page(key));
    menu.append(item);
  }
  // The backend already verified this JWT. Its expiry also ends a session on a catalog screen.
  const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
  clearTimeout(expiry);
  expiry = setTimeout(() => signedOut("Your session has expired. Please sign in again."),
    Math.max(0, payload.exp * 1000 - Date.now()));
  form.reset();
  login.hidden = true;
  workspace.hidden = false;
  const requested = location.hash.slice(1);
  if (menus[role].includes(requested)) page(requested, history.state ?? {});
  else page(menus[role][0]);
}

submitOnce(form, async () => {
  feedback.className = "";
  feedback.textContent = "Signing in…";
  try {
    const data = await api("/auth/login", { method: "POST", body: Object.fromEntries(new FormData(form)) });
    session.save(data.access_token);
    await establishSession();
  } catch (error) {
    session.clear();
    feedback.className = "error";
    feedback.textContent = error.message;
  }
});

if (session.token) {
  login.hidden = true;
  const restoring = notice("Checking your session…");
  login.after(restoring);
  try { await establishSession(); }
  catch (error) { if (login.hidden) signedOut(error.message); }
  finally { restoring.remove(); }
}
