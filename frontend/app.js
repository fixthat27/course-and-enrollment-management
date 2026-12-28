import { currentTerm as loadCurrentTerm, currentUser, login as signIn } from "./shared/session-api.js";
import { session } from "./shared/api.js";
import { profileButton } from "./shared/accounts-view.js";
import { accountForm } from "./shared/accounts.js";
import { managementTools, managementForm, managedResources } from "./manager/management.js";
import { button, element, notice, submitOnce, termLabel } from "./shared/ui.js";
import { screens } from "./shared/views.js";
import { listView, archiveView } from "./shared/lists.js";
import { registrationView } from "./student/registration.js";
import { historyView } from "./student/learning.js";
import { lecturerView } from "./lecturer/teaching.js";
import { reportsView } from "./manager/reports.js";
import { sidebarRecords } from "./student/records-api.js";
import { registeredCourses } from "./student/sidebar.js";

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
const currentTerm = document.querySelector("#term");
const sidebar = document.querySelector("#registered");
const feedback = document.querySelector("#login-message");
const showPassword = document.querySelector("#show-password");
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
  document.querySelector(".profile-dialog")?.close();
  account.replaceChildren();
  currentTerm.replaceChildren();
  sidebar.replaceChildren();
  sidebar.hidden = true;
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

// The header term and the sidebar are extras. A failure here must not block the page.
async function refreshShell() {
  const { signal } = view;
  try {
    const term = await loadCurrentTerm(signal);
    if (signal.aborted) return;
    currentTerm.textContent = term ? termLabel(term) + " (Current)" : "No current term";
    // Class requests fills the sidebar with its own course list.
    if (workspace.dataset.page === "classes") return;
    if (role === "student" && term) {
      const records = await sidebarRecords(term.id, signal);
      if (!signal.aborted) registeredCourses(sidebar, records, () => page("courses"));
    }
    else sidebar.replaceChildren();
  } catch (error) {
    if (!signal.aborted && workspace.dataset.page !== "classes") sidebar.replaceChildren(element("p", "sidebar-note", "Registered courses are unavailable right now."));
  }
}
window.addEventListener("registration-changed", refreshShell);

function page(key, { edit = false, id, success, action } = {}) {
  if (!menus[role]?.includes(key)) return;
  // One history entry per screen, so Back, Forward and Refresh keep the user's place.
  const entry = { key, edit, id, action };
  if (JSON.stringify(history.state) !== JSON.stringify(entry)) {
    history[history.state ? "pushState" : "replaceState"](entry, "", "#" + key);
  }
  view?.abort();
  view = new AbortController();
  if (role === "student" && (key === "classes") !== (workspace.dataset.page === "classes")) {
    sidebar.replaceChildren(element("p", "sidebar-note", "Loading courses…"));
    sidebar.setAttribute("aria-label", key === "classes" ? "Choose a course to compare classes" : "Registered courses");
  }
  workspace.dataset.page = key;
  refreshShell();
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
    registrationView(root, key, signal, { head, sidebar });
  } else if (key === "history") historyView(root, signal);
  else if (key === "teaching" || key === "old") lecturerView(root, signal, key === "teaching");
  else if (key === "archive") archiveView(root, signal, editUser);
  else if (key === "reports") reportsView(root, signal);
  else listView(root, screen, signal, editUser);
}

async function establishSession() {
  const token = session.token;
  const user = await currentUser();
  if (!token || token !== session.token) return;
  role = user.role.toLowerCase();
  if (!Object.hasOwn(menus, role)) throw new Error("This account role is not supported.");
  const names = user.full_name.trim().split(/\s+/);
  const avatar = element("span", "avatar", names[0][0] + (names.length > 1 ? names.at(-1)[0] : ""));
  avatar.setAttribute("aria-hidden", "true");
  const identity = element("span", "identity");
  identity.append(element("strong", "", user.full_name), element("small", "", user.role));
  account.replaceChildren(profileButton(user, avatar, identity), button("Sign out", () => signedOut()));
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
  // Reserve the sidebar space now, so the page does not shift when its data arrives.
  sidebar.hidden = role !== "student";
  if (!sidebar.hidden) sidebar.append(element("p", "sidebar-note", "Loading registered courses…"));
  workspace.hidden = false;
  const requested = location.hash.slice(1);
  if (menus[role].includes(requested)) page(requested, history.state ?? {});
  else page(menus[role][0]);
}

function revealPassword(show) {
  form.elements.password.type = show ? "text" : "password";
  showPassword.setAttribute("aria-pressed", show);
}
showPassword.addEventListener("click", () => revealPassword(form.elements.password.type === "password"));
// Signing in or out resets the form, so the next person always starts with a hidden password.
form.addEventListener("reset", () => revealPassword(false));

submitOnce(form, async () => {
  feedback.className = "";
  feedback.textContent = "Signing in…";
  try {
    const data = await signIn(Object.fromEntries(new FormData(form)));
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
