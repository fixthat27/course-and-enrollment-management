import { api, choices } from "./api.js";
import { button, card, count, courseLabel, disclosure, element, field, listSort, meeting, notice, searchText, submitOnce, table, termLabel } from "./ui.js";

const grades = [["Progress", "progress_score"], ["Final", "final_score"], ["Letter grade", "letter_grade"]];
const scoreOptions = { type: "number", min: 0, max: 10, step: 0.01 };

const advanced = [["progress_score", "Progress score (exact)", scoreOptions], ["final_score", "Final score (exact)", scoreOptions],
  ["letter_grade", "Letter grade", { options: ["", "A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"] }]];
const missing = text => element("span", "missing", text);
const score = key => row => row[key] == null ? missing("No score") : row[key].toFixed(2);
const transcript = [["Course code", "course_code"], ["Course", "title"], ["Credits", "credit"],
  ["Progress", score("progress_score")], ["Final", score("final_score")],
  ["Letter grade", row => row.letter_grade ? element("strong", "", row.letter_grade) : missing("Not graded")],
  ["Class", "class_code"], ["Status", "status"]];

// The API combines course_code and course_title with AND. Every page is loaded once and filtered here,
// so one box can search both fields. Sorting stays in SQL.
export function historyView(root, signal) {
  const form = element("form", "history-tools");
  const results = element("div");
  const more = button("More filters", () => { panel.hidden = !panel.hidden; describe(); });
  const panel = element("div", "history-advanced");
  const active = element("div", "active-filters");
  const summary = element("span");
  form.append(field("q", "Find a course", { type: "search", placeholder: "Course code or name" }),
    field("term_id", "Term", { options: [""] }), more, panel, active);
  panel.id = "history-advanced";
  panel.hidden = true;
  panel.append(...advanced.map(args => field(...args)), field(...listSort));
  more.setAttribute("aria-controls", panel.id);
  active.append(summary, button("Clear filters", () => {
    for (const name of ["q", "term_id", ...advanced.map(([key]) => key)]) form.elements[name].value = "";
    draw();
    form.elements.q.focus();
  }));
  root.append(form, results);
  let rows = [], revision = 0, state = "loading";
  const toggled = new Map(); // Terms the student opened or closed while browsing without filters.

  const applied = () => advanced.map(([key, label]) => [form.elements[key], label])
    .filter(([input]) => input.value !== "" || input.validity.badInput);
  function describe() {
    const filters = applied();
    more.textContent = (panel.hidden ? "More filters" : "Fewer filters") + (filters.length ? " (" + filters.length + ")" : "");
    more.setAttribute("aria-expanded", String(!panel.hidden));
    active.hidden = !filters.length && !form.elements.q.value.trim() && !form.elements.term_id.value;
    summary.textContent = filters.map(([input, label]) => label.replace(" (exact)", "") + " " + (input.value || "?")).join(" · ");
  }

  function draw() {
    describe();
    // Filters can change while loading or after a failure. Keep the status and retry action visible.
    if (state !== "ready") return;
    const filters = applied();
    if (filters.some(([input]) => !input.validity.valid)) {
      results.replaceChildren(notice("Scores go from 0 to 10, with up to two decimal places.", true));
      return;
    }
    const text = searchText(form.elements.q.value);
    const chosen = form.elements.term_id.value;
    const filtering = Boolean(text || filters.length);
    const terms = new Map();
    for (const row of rows) {
      if (chosen && row.term_id !== Number(chosen)) continue;
      if (!terms.has(row.term_id)) terms.set(row.term_id, { all: 0, items: [] });
      const term = terms.get(row.term_id);
      term.all++;
      if (text && !searchText(row.course_code).includes(text) && !searchText(row.title).includes(text)) continue;
      if (filters.every(([input]) => input.type === "number" ? row[input.name] === Number(input.value) : row[input.name] === input.value)) {
        term.items.push(row);
      }
    }
    results.replaceChildren();
    for (const [id, { all, items }] of terms) {
      if (!items.length) continue;
      const credits = count(items.reduce((sum, row) => sum + row.credit, 0), "credit");
      const group = disclosure(termLabel(items[0]), items.length === all
        ? count(all, "course") + " · " + credits + " registered"
        : items.length + " of " + count(all, "course") + " shown · " + credits + " in these results");
      group.className = "term-group";
      // Results of a search stay visible in every term.
      group.open = filtering || (toggled.get(id) ?? results.childElementCount === 0);
      if (!filtering) group.addEventListener("toggle", () => toggled.set(id, group.open));
      const list = table(transcript, items);
      list.setAttribute("aria-label", "Grades for " + termLabel(items[0]));
      group.append(list);
      results.append(group);
    }
    if (!results.childElementCount) results.append(notice(rows.length
      ? "No course matches these filters. Clear them to see all " + count(rows.length, "course") + "."
      : "No earlier terms yet. Courses and grades appear here once their term is no longer current."));
  }

  async function load() {
    const version = ++revision;
    state = "loading";
    results.replaceChildren(notice("Loading previous terms…"));
    try {
      const loaded = await choices("/student/history", signal, { sort: form.elements.sort.value });
      if (version !== revision) return;
      rows = loaded;
      const select = form.elements.term_id;
      const chosen = select.value;
      const names = new Map(rows.map(row => [row.term_id, termLabel(row)]));
      select.replaceChildren(new Option("All terms", ""), ...[...names].map(([id, name]) => new Option(name, id)));
      select.value = names.has(Number(chosen)) ? chosen : "";
      state = "ready";
      draw();
    } catch (error) {
      if (signal.aborted || version !== revision) return;
      state = "error";
      results.replaceChildren(notice(error.message, true), button("Try again", load));
    }
  }
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("input", event => { if (event.target.name !== "sort") draw(); });
  form.elements.sort.addEventListener("change", () => {
    if (state !== "error") load();
  });
  describe();
  load();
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
