import { api, choices } from "./api.js";
import { accountBadge, badge, button, courseLabel, disclosure, displayTime, localTime, listSort, element, field, meeting, notice, roles, statuses, submitOnce, table, termLabel } from "./ui.js";

const code = ["Course code", "course_code"];
const department = ["Department", "department_name"];
const status = ["Status", "status"];
const term = ["Term", termLabel];
const courseFilters = [["course_code", "Course code"], ["course_title", "Course title"], ["department_name", "Department"]];
const search = [["q", "Course, department or term"]];
const windowLabel = (row, phase) => {
  const start = row[phase + "_reg_start"];
  if (!start) return badge("Closed");
  const cell = element("div");
  const end = row[phase + "_reg_end"];
  const datesOnly = phase === "course" && [start, end].every(t => localTime(t).endsWith("T00:00:00"));
  const range = datesOnly
    ? localTime(start).slice(0, 10) + " – " + localTime(new Date(Date.parse(end) - 1000).toISOString()).slice(0, 10)
    : displayTime(start) + " – " + displayTime(end);
  cell.append(badge(row[phase + "_reg_open"] ? "Open" : "Closed"), element("small", "d-block mt-1", range));
  return cell;
};

export const screens = {
  catalog: { title: "Course catalog", path: "/courses", array: true, filters: [...courseFilters, listSort],
    columns: [code, ["Course title", "title"], department, ["Credits", "credits"], status] },
  lecturers: { title: "Lecturer catalog", path: "/lecturers", filters: [["q", "Name, email, code or course"], listSort], cards: contacts },
  offerings: { title: "Course offerings", path: "/courses/offerings", array: true,
    filters: [...courseFilters, ["term", "Term code", { placeholder: "e.g. 20261" }], listSort],
    columns: [code, ["Course title", "course_name"], term, department, ["Credits", "credits"], ["Classes", "class_count"], status] },
  courses: { title: "Course requests" }, classes: { title: "Class requests" },
  history: { title: "History and grades" }, teaching: { title: "Classes" },
  old: { title: "Old records" }, schedule: { title: "Schedule" }, reports: { title: "Reports" },
  archive: { title: "Old records" },
  users: { title: "Accounts", path: "/manager/users", query: { archive: false },
    filters: [["q", "Name, email or profile code"], ["role", "Role", { options: ["", ...roles] }], listSort],
    columns: [["Name", "full_name"], ["Code", "profile_code"], ["Role", "role"], ["Email", "email"],
      ["Status", r => accountBadge(r.status)]] },
  departments: { title: "Departments", path: "/manager/departments",
    columns: [["Department", "name"], ["Contact email", "email"]] },
  terms: { title: "Terms", path: "/manager/terms", query: { archive: false },
    filters: [["term", "Term code"], ["sort", "Sort first by", { options: ["academic_year", "semester"] }]],
    columns: [term, ["Current", r => r.is_current ? badge("Current", "good") : "—"],
      ["Course registration (UTC+7)", r => windowLabel(r, "course")], ["Class registration (UTC+7)", r => windowLabel(r, "class")]] },
  sections: { title: "Course classes", path: "/manager/classes", query: { archive: false }, filters: [["q", "Class, course, lecturer, room, department or term"], listSort],
    columns: [["Class", "class_code"], ["Course", r => {
      const cell = element("div", "", courseLabel(r));
      cell.append(element("small", "d-block", r.department_name));
      return cell;
    }], term, ["Lecturer", "lecturer_name"],
      ["Schedule", meeting], ["Room", "room"], ["Seats", r => r.enrolled_count + " / " + r.capacity], status] },
};

const managerCourses = { path: "/manager/courses", query: { inactive_only: false }, filters: [["q", "Course or department"], listSort],
  columns: [code, ["Title", "title"], department, ["Credits", "credit"],
    ["Progress / final", r => `${Math.round(r.progress_weight * 100)}% / ${Math.round(r.final_weight * 100)}%`], status] };
const managerOfferings = { ...screens.offerings, path: "/manager/offerings", query: { archive: false }, array: false, filters: [...search, listSort] };

function contacts(rows) {
  return rows.map(row => {
    const item = disclosure(row.full_name, row.lecturer_code);
    item.append(element("p", "mt-3 mb-1", row.email), element("p", "", row.department_name ?? "No department"));
    for (const course of row.courses ?? []) item.append(element("div", "", course.course_code + " · " + course.title));
    return item;
  });
}

function lecturerButton(row, signal, panel) {
  return button("Lecturers", async () => {
    const box = element("div");
    panel.replaceChildren(box);
    const order = field(...listSort);
    const select = order.querySelector("select");
    const results = element("div");
    box.append(element("h2", "h5", row.title), order, results, button("Close", () => panel.replaceChildren()));
    box.scrollIntoView({ block: "nearest" });
    async function loadLecturers() {
      select.disabled = true;
      results.replaceChildren(notice("Loading lecturers…"));
      try {
        const rows = await choices("/courses/" + row.id + "/lecturers", signal, { sort: select.value });
        results.replaceChildren(...contacts(rows));
        if (!rows.length) results.append(notice("No eligible lecturers."));
      } catch (error) { if (!signal.aborted) results.replaceChildren(notice(error.message, true)); }
      finally { select.disabled = false; }
    }
    select.addEventListener("change", loadLecturers);
    await loadLecturers();
  });
}

export function listView(root, screen, signal, editUser, management) {
  let spec = screen;
  if (management && screen === screens.catalog) spec = managerCourses;
  if (management && screen === screens.offerings) spec = managerOfferings;
  const form = element("form", "filters panel");
  const results = element("div");
  const detail = element("div", "mb-3");
  const filters = spec.filters ?? [];
  const limit = 20;
  let query = {};
  let loading = false;
  if (filters.length) {
    form.append(...filters.map(args => field(...args)), button("Search", null, true));
    form.elements.sort?.addEventListener("change", () => form.requestSubmit());
    root.append(form);
  }
  root.append(results, detail);
  const columns = [...(spec.columns ?? [])];
  if (management) columns.push(["Actions", management]);
  else if (editUser && spec.path === screens.users.path) columns.push(["Actions", r => button("Edit", () => editUser(r.id))]);
  else if (screen === screens.catalog) columns.push(["Teaching", r => lecturerButton(r, signal, detail)]);

  async function load(offset = 0) {
    if (loading) return;
    loading = true;
    form.inert = true;
    detail.replaceChildren();
    results.replaceChildren(notice("Loading records…"));
    try {
      const params = { ...query, ...spec.query };
      if (!spec.array) Object.assign(params, { offset, limit });
      const data = await api(spec.path, { query: params, signal });
      const rows = spec.array ? data : data.items;
      if (!rows.length) results.replaceChildren(notice("No matching records."));
      else if (spec.cards) results.replaceChildren(...spec.cards(rows));
      else results.replaceChildren(table(columns, rows));
      if (!spec.array && (data.total > limit || offset)) {
        const bar = element("div", "pagination-bar");
        const previous = button("Previous", () => load(Math.max(0, offset - limit)));
        const next = button("Next", () => load(offset + limit));
        previous.disabled = !offset;
        next.disabled = offset + limit >= data.total;
        bar.append(element("span", "", (offset + 1) + "–" + (offset + rows.length) + " of " + data.total), previous, next);
        results.append(bar);
      }
    } catch (error) { if (!signal.aborted) results.replaceChildren(notice(error.message, true)); }
    finally { loading = false; form.inert = false; }
  }
  if (filters.length) submitOnce(form, async () => {
    if (loading) return;
    query = Object.fromEntries(new FormData(form));
    await load();
  });
  load();
}

export function archiveView(root, signal, editUser) {
  for (const [title, spec, query] of [
    ["Inactive, locked and suspended accounts", { ...screens.users,
      filters: [...screens.users.filters, ["status", "Status", { options: ["", ...statuses.slice(1)] }]] }, { archive: true }], ["Inactive courses", managerCourses, { inactive_only: true }],
    ["Past or unavailable offerings", managerOfferings, { archive: true }], ["Past or unavailable classes", screens.sections, { archive: true }],
    ["Previous terms", screens.terms, { archive: true }],
  ]) {
    const box = disclosure(title);
    const body = element("div", "mt-3");
    box.append(body);
    box.addEventListener("toggle", () => {
      if (box.open && !body.childElementCount) listView(body, { ...spec, query }, signal, editUser);
    });
    root.append(box);
  }
}
