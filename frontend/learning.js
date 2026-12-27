import { api, choices } from "./api.js";
import { button, card, count, courseLabel, disclosure, element, field, listSort, meeting, notice, submitOnce, table, termLabel } from "./ui.js";

const grades = [["Progress", "progress_score"], ["Final", "final_score"], ["Letter grade", "letter_grade"]];
const scoreOptions = { type: "number", min: 0, max: 10, step: 0.01 };

export function historyView(root, signal) {
  const form = element("form", "panel filters");
  const results = element("div");
  form.append(field("course_code", "Course code"), field("course_title", "Course name"), field("term", "Term code"),
    field("progress_score", "Progress score", scoreOptions), field("final_score", "Final score", scoreOptions),
    field("letter_grade", "Letter grade", { options: ["", "A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"] }),
    field(...listSort), button("Search", null, true));
  root.append(form, results);
  let revision = 0;
  async function search() {
    const version = ++revision;
    results.replaceChildren(notice("Loading previous terms…"));
    try {
      const rows = await choices("/student/history", signal, Object.fromEntries(new FormData(form)));
      if (version !== revision) return;
      const terms = new Map();
      for (const row of rows) {
        if (!terms.has(row.term_id)) terms.set(row.term_id, []);
        terms.get(row.term_id).push(row);
      }
      results.replaceChildren();
      if (!terms.size) results.append(notice("No matching history."));
      for (const items of terms.values()) {
        const credits = items.reduce((sum, row) => sum + row.credit, 0);
        const group = disclosure(termLabel(items[0]), count(items.length, "course") + " · " + count(credits, "credit"));
        group.open = results.childElementCount === 0;
        group.append(table([["Course", courseLabel], ["Class", "class_code"], ["Credits", "credit"], ["Status", "status"],
          ...grades], items));
        results.append(group);
      }
    } catch (error) { if (!signal.aborted && version === revision) results.replaceChildren(notice(error.message, true)); }
  }
  form.elements.sort.addEventListener("change", search);
  submitOnce(form, search);
  search();
}

function gradeForm(row, signal, saved) {
  const form = element("form", "grade-form");
  const feedback = element("div");
  const endpoint = "/lecturer/enrollments/" + row.enrollment_id;
  const inputs = [];
  for (const [caption, key] of grades.slice(0, 2)) {
    const item = field(key, caption, { ...scoreOptions, value: row[key] });
    const input = item.querySelector("input");
    input.id += "-" + row.enrollment_id;
    item.querySelector("label").htmlFor = input.id;
    inputs.push(input);
    form.append(item);
  }
  function changes() {
    const body = {};
    for (const input of inputs) {
      const score = input.value === "" ? null : Number(input.value);
      if (score !== row[input.name]) body[input.name] = score;
    }
    return body;
  }
  const save = button("Save grades", null, true);
  const complete = button("Complete", () => {
    if (confirm("Complete grades for " + row.full_name + "? This cannot be undone.")) send(true);
  });
  function refresh() {
    const dirty = Object.keys(changes()).length > 0;
    complete.disabled = dirty || grades.some(([, key]) => row[key] == null);
    save.disabled = !dirty;
  }
  async function send(finishing) {
    if (form.inert) return;
    form.inert = true;
    try {
      const result = await api(endpoint + (finishing ? "/complete" : "/grade"), { signal,
        method: finishing ? "POST" : "PATCH", body: finishing ? undefined : changes() });
      saved(result);
    } catch (error) {
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { form.inert = false; }
  }
  form.append(save, complete, feedback);
  form.addEventListener("input", refresh);
  submitOnce(form, () => send(false));
  refresh();
  return form;
}

export function lecturerView(root, signal, current) {
  const form = element("form", "filters panel");
  const results = element("div");
  form.append(field("q", "Class, course or term"), field(...listSort), button("Search", null, true));
  root.append(form, results);
  let revision = 0;
  async function load() {
    const version = ++revision;
    results.replaceChildren(notice("Loading assigned classes…"));
    try {
      const rows = await choices("/lecturer/classes", signal, { is_current: current, ...Object.fromEntries(new FormData(form)) });
      if (version !== revision) return;
      results.replaceChildren();
      if (!rows.length) results.append(notice("No matching assignments."));
      for (const row of rows) {
        const group = disclosure(row.class_code + " · " + courseLabel(row),
          [termLabel(row), meeting(row), row.room, row.enrolled_count + " / " + row.capacity + " enrolled"].join(" · "));
        const roster = element("div", "mt-3");
        group.append(roster);
        results.append(group);
        async function showRoster() {
          roster.replaceChildren(notice("Loading roster…"));
          try {
            const students = await choices("/lecturer/classes/" + row.id + "/students", signal);
            roster.replaceChildren();
            if (!students.length) roster.append(notice("No students in this class."));
            for (const student of students) {
              // Only replace the saved row. Other students may have unsaved edits.
              const holder = element("div");
              function renderStudent(saved) {
                if (saved) Object.assign(student, saved);
                const item = card(student.student_code + " · " + student.full_name,
                  row.class_code + " · " + student.status + " · " + student.email);
                item.append(table(grades, [student]));
                if (student.status !== "Completed") item.append(gradeForm(student, signal, renderStudent));
                holder.replaceChildren(item);
              }
              renderStudent();
              roster.append(holder);
            }
          } catch (error) {
            if (!signal.aborted) roster.replaceChildren(notice(error.message, true), button("Retry", showRoster));
          }
        }
        group.addEventListener("toggle", () => { if (group.open && !roster.childElementCount) showRoster(); });
      }
    } catch (error) { if (!signal.aborted && version === revision) results.replaceChildren(notice(error.message, true)); }
  }
  form.elements.sort.addEventListener("change", load);
  submitOnce(form, load);
  load();
}
