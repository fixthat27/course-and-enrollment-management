import { classActions } from "./registration.js";
import { api } from "./api.js";
import { button, element, field, notice, numericId, roles, statuses, submitOnce, table, termFilter } from "./ui.js";

const code = ["Course code", "course_code"];
const department = ["Department", "department_name"];
const credits = ["Credits", "credits"];
const status = ["Status", "status"];
const term = ["Term", r => r.academic_year + " · Semester " + r.semester];
const enrollmentStatus = value => value === "Verified" ? "Enrolled" : value;
const enrollmentColumns = [
  ["ID", "id"], code, ["Course", "course_title"], ["Class", "class_code"], ["Class ID", "class_id"], term,
  ["Status", r => enrollmentStatus(r.status)],
  ...[["Progress score", "progress_score"], ["Final score", "final_score"], ["Letter grade", "letter_grade"]]
    .map(([label, key]) => [label, r => r[key] ?? "Not graded yet"]),
];
const courseFilters = [["course_code", "Course code"], ["course_title", "Course title"], ["department_name", "Department"]];

export const screens = {
  catalog: { title: "Course catalog", path: "/courses",
    filters: [...courseFilters, ["lecturer_name", "Lecturer full name"]],
    columns: [["ID", "id"], code, ["Course title", "title"], department, credits, status] },
  offerings: { title: "Course offerings", path: "/courses/offerings",
    filters: [...courseFilters, ["term", "Term code", { placeholder: "e.g. 20261" }]],
    columns: [["Offering ID", "id"], code, ["Course title", "course_name"], ["Term code", "term"], department, credits,
      ["Classes", "class_count"], status] },
  courses: { title: "Course requests", path: "/student/course-requests",
    paging: "page", filters: [termFilter],
    columns: [["Request ID", "course_request_id"], ["Offering ID", "offering_id"], code, ["Course", "title"], status,
      ["Class", "class_code"], ["Class request status", "class_request_status"], ["Enrollment", r => enrollmentStatus(r.enrollment_status)]] },
  classes: { title: "Class requests", path: "/student/class-requests", paging: "page", filters: [termFilter],
    columns: [["Request ID", "id"], ["Course request ID", "course_request_id"], ["Class ID", "class_id"],
      ["Class code", "class_code"], ["Term ID", "term_id"], status, ["Locked at", "locked_at"]] },
  history: { title: "History and grades", path: "/student-enrollments/me",
    paging: "array", filters: [termFilter], columns: enrollmentColumns },
  roster: { title: "Class roster", path: "/student-enrollments", paging: "array",
    filters: [["class_id", "Class ID", numericId], termFilter],
    columns: [["Student code", "student_code"], ["Student name", "student_name"], ...enrollmentColumns] },
  users: { title: "Accounts", path: "/manager/users", paging: "page",
    filters: [["q", "Name, email or profile code"], ["role", "Role", { options: ["", ...roles] }],
      ["status", "Status", { options: ["", ...statuses] }]],
    columns: [["ID", "id"], ["Full name", "full_name"], ["Email", "email"], ["Role", "role"], ["Profile code", "profile_code"], status] },
  departments: { title: "Departments", path: "/manager/departments", paging: "page", filters: [],
    columns: [["ID", "id"], ["Department", "name"], ["Contact email", "email"]] },
  terms: { title: "Terms", path: "/manager/terms", paging: "page", filters: [],
    columns: [["ID", "id"], ["Academic year", "academic_year"], ["Semester", "semester"]] },
  sections: { title: "Course classes", path: "/manager/classes", paging: "page", filters: [],
    columns: [["Class", "class_code"], ["Offering ID", "offering_id"], ["Lecturer", "lecturer_name"],
      ["Day", r => ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][r.day_of_week - 1]],
      ["Time", r => r.start_time.slice(0, 5) + " – " + r.end_time.slice(0, 5)], ["Room", "room"],
      ["Seats used", r => r.enrolled_count + " / " + r.capacity], status] },
  lookup: { title: "Record lookup" },
};

export function listView(root, screen, signal, editUser, management) {
  const form = element("form", "filters panel");
  const results = element("div");
  const limit = 20;
  let query = {};
  let loading = false;
  form.append(...screen.filters.map(args => field(...args)), button("Search", null, true));
  root.append(form, results);
  if (!screen.filters.length) form.hidden = true;
  let offsetShown = 0;
  const actions = screen === screens.courses || screen === screens.classes
    ? classActions(root, signal, () => load(offsetShown)) : null;
  const columns = [...screen.columns];
  if (management) columns.push(["Actions", management]);
  if (actions) columns.push(["Registration", actions.render]);
  if (screen === screens.users) columns.push(["Actions", r => button("View / Edit", () => editUser(r.id))]);

  async function load(offset = 0) {
    if (loading) return;
    loading = true;
    actions?.clear();
    offsetShown = offset;
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    results.replaceChildren(notice("Loading records…"));
    try {
      // Array endpoints lack a total. One extra row tells us whether another page exists.
      const params = screen.paging ? { ...query, offset, limit: screen.paging === "array" ? limit + 1 : limit } : query;
      const data = await api(screen.path, { query: params, signal });
      const rows = screen.paging === "page" ? data.items : data;
      const visible = screen.paging ? rows.slice(0, limit) : rows;
      results.replaceChildren(table(columns, visible));
      if (screen.paging && (rows.length || offset)) {
        const total = screen.paging === "page" ? " / " + data.total : "";
        const range = visible.length ? (offset + 1) + "–" + (offset + visible.length) : "0";
        const bar = element("div", "pagination-bar");
        const previous = button("← Previous", () => load(Math.max(0, offset - limit)));
        const next = button("Next →", () => load(offset + limit));
        previous.disabled = offset === 0;
        next.disabled = screen.paging === "page" ? offset + limit >= data.total : rows.length <= limit;
        bar.append(element("span", "", range + total), previous, next);
        results.append(bar);
      }
    } catch (error) {
      if (!signal.aborted) results.replaceChildren(notice(error.message, true));
    } finally { loading = false; submit.disabled = false; }
  }
  submitOnce(form, async () => {
    if (loading) return;
    query = Object.fromEntries(new FormData(form));
    await load();
  });
  load();
}

const lookups = {
  "Class": { path: "/courses/classes/", columns: [["ID", "id"], ["Class code", "class_code"], ["Offering ID", "course_offering_id"],
    ["Lecturer", "lecturer"], ["Day", "day_of_week"], ["Start time", "start_time"], ["End time", "end_time"],
    ["Room", "room"], ["Capacity", "capacity"], status] },
  "Term": { path: "/courses/terms/", columns: [["Academic year", "academic_year"], ["Semester", "semester"]] },
  "Lecturer course participation": { path: "/courses/lecturer-participations/", columns: [["ID", "id"], ["Lecturer", "lecturer"],
    ["Course IDs", r => r.course_id.join(", ")], ["Course title", r => r.course_name.join(", ")]] },
};

export function lookupView(root, signal, manager) {
  const form = element("form", "panel filters");
  const results = element("div");
  const options = Object.keys(lookups).slice(0, manager ? 3 : 2);
  const compare = field("offering", "Expected offering ID", { ...numericId, placeholder: "Optional" });
  form.append(field("resource", "Record type", { options }), field("id", "Record ID", { ...numericId, required: true }),
    compare, button("Search", null, true));
  root.append(form, results);
  let revision = 0;
  form.addEventListener("input", () => {
    revision++;
    compare.hidden = form.elements.resource.value !== "Class";
    compare.querySelector("input").disabled = compare.hidden;
    results.replaceChildren();
  });
  submitOnce(form, async () => {
    const current = revision;
    const { resource, id, offering } = Object.fromEntries(new FormData(form));
    const spec = lookups[resource];
    results.replaceChildren(notice("Searching…"));
    try {
      const data = await api(spec.path + encodeURIComponent(id), { signal });
      if (current !== revision) return;
      results.replaceChildren(table(spec.columns, [data]));
      if (offering) {
        const matches = Number(offering) === data.course_offering_id;
        results.prepend(notice(matches ? "The class belongs to the expected offering." : "The class belongs to a different offering.", !matches));
      }
    } catch (error) { if (!signal.aborted && current === revision) results.replaceChildren(notice(error.message, true)); }
  });
}
