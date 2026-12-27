import { api, choices } from "./api.js";
import { accountBadge, badge, button, courseLabel, disclosure, displayTime, element, field, meeting, notice, roles, statuses, submitOnce, table, termLabel } from "./ui.js";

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
  cell.append(badge(row[phase + "_reg_open"] ? "Open" : "Closed"),
    element("small", "d-block mt-1", displayTime(start) + " – " + displayTime(row[phase + "_reg_end"])));
  return cell;
};

export const screens = {
  catalog: { title: "Course catalog", path: "/courses", array: true, filters: courseFilters,
    columns: [code, ["Course title", "title"], department, ["Credits", "credits"], status] },
  lecturers: { title: "Lecturer catalog", path: "/lecturers", filters: [["q", "Name, email, code or course"]], cards: contacts },
  offerings: { title: "Course offerings", path: "/courses/offerings", array: true,
    filters: [...courseFilters, ["term", "Term code", { placeholder: "e.g. 20261" }]],
    columns: [code, ["Course title", "course_name"], term, department, ["Credits", "credits"], ["Classes", "class_count"], status] },
  courses: { title: "Course requests" }, classes: { title: "Class requests" },
  history: { title: "History and grades" }, teaching: { title: "Classes" },
  old: { title: "Old records" }, schedule: { title: "Schedule" }, reports: { title: "Reports" },
  archive: { title: "Old records" },
  users: { title: "Accounts", path: "/manager/users",
    filters: [["q", "Name, email or profile code"], ["role", "Role", { options: ["", ...roles] }],
      ["status", "Status", { options: ["", ...statuses] }]],
    columns: [["Name", "full_name"], ["Code", "profile_code"], ["Role", "role"], ["Email", "email"],
      ["Status", r => accountBadge(r.status)]] },
  departments: { title: "Departments", path: "/manager/departments",
    columns: [["Department", "name"], ["Contact email", "email"]] },
  terms: { title: "Terms", path: "/manager/terms",
    filters: [["term", "Term code"], ["sort", "Sort first by", { options: ["academic_year", "semester"] }]],
    columns: [term, ["Current", r => r.is_current ? badge("Current", "final") : "—"],
      ["Course registration (UTC+7)", r => windowLabel(r, "course")], ["Class registration (UTC+7)", r => windowLabel(r, "class")]] },
  sections: { title: "Course classes", path: "/manager/classes", filters: [["q", "Class, course, lecturer, room, department or term"]],
    columns: [["Class", "class_code"], ["Course", r => {
      const cell = element("div", "", courseLabel(r));
      cell.append(element("small", "d-block", r.department_name));
      return cell;
    }], term, ["Lecturer", "lecturer_name"],
      ["Schedule", meeting], ["Room", "room"], ["Seats", r => r.enrolled_count + " / " + r.capacity], status] },
};

const managerCourses = { path: "/manager/courses", filters: [["q", "Course or department"]],
  columns: [code, ["Title", "title"], department, ["Credits", "credit"],
    ["Progress / final", r => `${Math.round(r.progress_weight * 100)}% / ${Math.round(r.final_weight * 100)}%`], status] };
const managerOfferings = { ...screens.offerings, path: "/manager/offerings", array: false, filters: search };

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
    box.append(notice("Loading lecturers…"));
    box.scrollIntoView({ block: "nearest" });
    try {
      const rows = await choices("/courses/" + row.id + "/lecturers", signal);
      box.replaceChildren(element("h2", "h5", row.title), ...contacts(rows));
      if (!rows.length) box.append(notice("No eligible lecturers."));
      box.append(button("Close", () => panel.replaceChildren()));
    } catch (error) { if (!signal.aborted) box.replaceChildren(notice(error.message, true)); }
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
    ["Accounts · all statuses", screens.users, {}], ["Inactive courses", managerCourses, { inactive_only: true }],
    ["Non-open offerings", managerOfferings, { archive: true }], ["Non-open classes", screens.sections, { archive: true }],
    ["Previous terms", screens.terms, { is_current: false }],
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
