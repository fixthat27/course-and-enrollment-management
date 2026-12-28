import { choices } from "../shared/api.js";
import { button, count, disclosure, element, field, listSort, notice, searchText, table, termLabel } from "../shared/ui.js";
import { scoreOptions } from "../shared/grade-schema.js";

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
