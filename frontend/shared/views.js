import { accountBadge, badge, button, courseLabel, disclosure, displayTime, localTime, listSort, element, field, meeting, notice, roles, statuses, table, termLabel } from "./ui.js";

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
  catalog: { title: "Course catalog", source: "catalog", array: true, filters: [...courseFilters, listSort],
    columns: [code, ["Course title", "title"], department, ["Credits", "credits"], status] },
  lecturers: { title: "Lecturer catalog", source: "lecturers", filters: [["q", "Name, email, code or course"], listSort], cards: contacts },
  offerings: { title: "Course offerings", source: "offerings", array: true,
    filters: [...courseFilters, ["term", "Term code", { placeholder: "e.g. 20261" }], listSort],
    columns: [code, ["Course title", "course_name"], term, department, ["Credits", "credits"], ["Classes", "class_count"], status] },
  courses: { title: "Course requests" }, classes: { title: "Class requests" },
  history: { title: "History and grades" }, teaching: { title: "Classes" },
  old: { title: "Old records" }, schedule: { title: "Schedule" }, reports: { title: "Reports" },
  archive: { title: "Old records" },
  users: { title: "Accounts", source: "users", query: { archive: false },
    filters: [["q", "Name, email or profile code"], ["role", "Role", { options: ["", ...roles] }], listSort],
    columns: [["Name", "full_name"], ["Code", "profile_code"], ["Role", "role"], ["Email", "email"],
      ["Status", r => accountBadge(r.status)]] },
  departments: { title: "Departments", source: "departments",
    columns: [["Department", "name"], ["Contact email", "email"]] },
  terms: { title: "Terms", source: "terms", query: { archive: false },
    filters: [["term", "Term code"], ["sort", "Sort first by", { options: ["academic_year", "semester"] }]],
    columns: [term, ["Current", r => r.is_current ? badge("Current", "good") : "—"],
      ["Course registration (UTC+7)", r => windowLabel(r, "course")], ["Class registration (UTC+7)", r => windowLabel(r, "class")]] },
  sections: { title: "Course classes", source: "sections", query: { archive: false }, filters: [["q", "Class, course, lecturer, room, department or term"], listSort],
    columns: [["Class", "class_code"], ["Course", r => {
      const cell = element("div", "", courseLabel(r));
      cell.append(element("small", "d-block", r.department_name));
      return cell;
    }], term, ["Lecturer", "lecturer_name"],
      ["Schedule", meeting], ["Room", "room"], ["Seats", r => r.enrolled_count + " / " + r.capacity], status] },
};

export const managerCourses = { source: "managerCourses", query: { inactive_only: false }, filters: [["q", "Course or department"], listSort],
  columns: [code, ["Title", "title"], department, ["Credits", "credit"],
    ["Progress / final", r => `${Math.round(r.progress_weight * 100)}% / ${Math.round(r.final_weight * 100)}%`], status] };
export const managerOfferings = { ...screens.offerings, source: "managerOfferings", query: { archive: false }, array: false, filters: [...search, listSort] };

export function contacts(rows) {
  return rows.map(row => {
    const item = disclosure(row.full_name, row.lecturer_code);
    item.append(element("p", "mt-3 mb-1", row.email), element("p", "", row.department_name ?? "No department"));
    for (const course of row.courses ?? []) item.append(element("div", "", course.course_code + " · " + course.title));
    return item;
  });
}

export function renderList(results, spec, columns, rows, total, offset, limit, load) {
  if (!rows.length) results.replaceChildren(notice("No matching records."));
  else if (spec.cards) results.replaceChildren(...spec.cards(rows));
  else results.replaceChildren(table(columns, rows));
  if (!spec.array && (total > limit || offset)) {
    const bar = element("div", "pagination-bar");
    const previous = button("Previous", () => load(Math.max(0, offset - limit)));
    const next = button("Next", () => load(offset + limit));
    previous.disabled = !offset;
    next.disabled = offset + limit >= total;
    bar.append(element("span", "", (offset + 1) + "–" + (offset + rows.length) + " of " + total), previous, next);
    results.append(bar);
  }
}
