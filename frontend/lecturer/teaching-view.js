import { canComplete, gradeChanges, scoreFields, scoreOptions } from "../shared/grade-schema.js";
import { badge, button, courseLabel, element, field, listSort, meeting, notice, termLabel } from "../shared/ui.js";

export function teachingLayout(root) {
  const filters = element("form", "filters panel teaching-filters");
  filters.append(field("q", "Class, course or term", { type: "search" }), field(...listSort), button("Search", null, true));
  const layout = element("div", "teaching-layout");
  const list = element("div", "assignment-list panel");
  list.setAttribute("role", "group");
  list.setAttribute("aria-label", "Assigned classes");
  const detail = element("section", "grade-panel panel");
  detail.setAttribute("aria-label", "Class roster and grades");
  layout.append(list, detail);
  root.append(filters, layout);
  return { filters, list, detail };
}

export function assignmentButton(row) {
  const item = element("button", "course-item");
  item.type = "button";
  item.append(element("strong", "", row.class_code), element("span", "", courseLabel(row)),
    element("small", "", termLabel(row)), element("small", "", meeting(row) + " · " + row.room));
  return item;
}

export function rosterPanel(detail, row) {
  const roster = element("div", "grade-list");
  detail.replaceChildren(element("h2", "", row.class_code + " · " + courseLabel(row)),
    element("p", "class-state", [termLabel(row), meeting(row), row.room,
      row.enrolled_count + " / " + row.capacity + " enrolled"].join(" · ")), roster);
  roster.append(notice("Loading roster…"));
  return roster;
}

export function gradeRow(student, grades) {
  const form = element("form", "grade-form");
  form.setAttribute("aria-label", "Grades for " + student.full_name + " " + student.student_code);
  const identity = element("div", "grade-student");
  identity.append(element("strong", "", student.full_name), element("small", "", student.student_code + " · " + student.email),
    badge(student.status));
  form.append(identity);
  const completed = student.status === "Completed";
  for (const [key, caption] of scoreFields) {
    const item = field(key, caption, { ...scoreOptions, value: student[key], readOnly: completed, placeholder: "—" });
    const input = item.querySelector("input");
    input.id = key + "-" + student.enrollment_id;
    item.querySelector("label").htmlFor = input.id;
    form.append(item);
  }
  const letter = element("div", "grade-letter");
  letter.append(element("span", "", "Letter"), element("strong", "", student.letter_grade ?? "—"));
  form.append(letter);
  if (completed) return form;

  const actions = element("div", "grade-actions");
  const submit = button("Save", null, true);
  const complete = button("Complete", () => {
    if (confirm("Complete grades for " + student.full_name + "? This cannot be undone.")) {
      send("Completing…", () => grades.complete(student.enrollment_id));
    }
  });
  const feedback = element("div", "grade-feedback");
  actions.append(submit, complete);
  form.append(actions, feedback);

  const changes = () => gradeChanges(student, Object.fromEntries(new FormData(form)));
  function refresh() {
    const dirty = Object.keys(changes()).length > 0 || form.matches(":invalid");
    form.toggleAttribute("data-dirty", dirty);
    submit.disabled = !dirty;
    complete.disabled = dirty || !canComplete(student);
  }
  async function send(message, request) {
    if (form.inert) return;
    form.inert = true;
    feedback.replaceChildren(notice(message));
    try {
      const result = await request();
      // Update only this row so other students' drafts and focus survive.
      form.replaceWith(gradeRow({ ...student, ...result }, grades));
    } catch (error) {
      feedback.replaceChildren(notice(error.message, true));
    } finally { form.inert = false; }
  }
  form.addEventListener("input", refresh);
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!submit.disabled) send("Saving…", () => grades.save(student.enrollment_id, changes()));
  });
  refresh();
  return form;
}
