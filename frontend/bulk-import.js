import { api, choices } from "./api.js";
import { button, element, field, notice, table } from "./ui.js";
import { readFile } from "./spreadsheet.js";

export const templates = {
  catalog: {
    required: ["course_code", "title", "department", "credit"],
    optional: ["progress_weight", "final_weight", "description"],
    help: "Use the department name and 1–5 credits. Leave both weights blank for 50/50 or enter decimals totaling 1.00. Weights cannot be changed later.",
  },
  offerings: {
    required: ["course_code", "academic_year", "semester"],
    optional: ["status"],
    help: "Use an active course and an existing term, e.g. academic year 2026 and semester 1. Status is Open (default) or Closed.",
  },
  sections: {
    required: ["class_code", "course_code", "academic_year", "semester", "lecturer_code",
      "room", "capacity", "day_of_week", "first_period", "last_period"],
    optional: ["status"],
    help: "Use an open offering and an eligible lecturer. Monday = 1, Sunday = 7. Choose periods within one shift (1–6, 7–12 or 13–14). Status is Open (default) or Closed.",
  },
};

export function records(key, rows) {
  const { required, optional } = templates[key];
  if (rows.length < 2) throw Error("Include a header and at least one data row.");
  const headers = Array.from(rows[0].cells, name => name?.toLowerCase());
  if (new Set(headers).size !== headers.length || headers.some(h => ![...required, ...optional].includes(h))
      || required.some(h => !headers.includes(h))) throw Error("Check column names against the template. Each column must appear only once.");
  return rows.slice(1).map(({ number, cells }) => {
    const data = Object.fromEntries(headers.map((h, i) => [h, cells[i] ?? ""]));
    const missing = required.filter(h => !data[h]);
    const error = cells.slice(headers.length).some(Boolean) ? "Extra data beyond header."
      : missing.length ? "Missing " + missing.join(", ") : "";
    return { number, data, error };
  });
}

class RowError extends Error {}

function integer(value, max, label) {
  if (!/^\d+$/.test(value) || +value < 1 || +value > max) throw new RowError(label + " must be 1–" + max + ".");
  return +value;
}

const same = (a, b) => a.toLowerCase() === b.toLowerCase();
function match(rows, predicate, label) {
  const found = rows.filter(predicate);
  if (found.length !== 1) throw new RowError("Expected one match for " + label + ", found " + found.length + ".");
  return found[0];
}

export async function payload(key, data, lookup, periods) {
  const { course_code, title, department, credit, progress_weight, final_weight, description,
    academic_year, semester, class_code, lecturer_code, room, capacity, day_of_week, first_period, last_period } = data;
  if (key === "catalog") {
    const body = { course_code, title, credit: integer(credit, 5, "Credits"), description: description || null };
    if (progress_weight || final_weight) {
      const weights = [progress_weight, final_weight];
      if (!weights.every(w => /^(?:0|1|0?\.\d{1,2}|1\.00?)$/.test(w)) ||
          Math.round(+progress_weight * 100) + Math.round(+final_weight * 100) !== 100)
        throw new RowError("Enter both weights totaling 1.00.");
      body.progress_weight = +progress_weight;
      body.final_weight = +final_weight;
    }
    body.department_id = match(await lookup("/departments"), d => same(d.name, department), department).id;
    return body;
  }
  const status = data.status || "Open";
  if (!["Open", "Closed"].includes(status)) throw new RowError("Status must be Open or Closed.");
  const term = t => String(t.academic_year) === academic_year && String(t.semester) === semester;
  const course = c => same(c.course_code, course_code);
  if (key === "offerings") {
    const courses = await lookup("/manager/courses", { inactive_only: false });
    const terms = await lookup("/terms", { archive: false });
    return { course_id: match(courses, c => course(c) && c.status === "Active", "active course").id,
      term_id: match(terms, term, "available term").id, status };
  }
  const first = periods[integer(first_period, 14, "First period") - 1];
  const last = periods[integer(last_period, 14, "Last period") - 1];
  if (first.shift !== last.shift || first.start > last.start) throw new RowError("Invalid period range.");
  const offerings = await lookup("/manager/offerings", { archive: false });
  const offering = match(offerings, o => course(o) && term(o), "open offering");
  const people = await lookup("/manager/courses/" + offering.course_id + "/lecturers");
  const lecturer = match(people, p => p.eligible && same(p.lecturer_code, lecturer_code), "eligible lecturer");
  return { offering_id: offering.id, lecturer_id: lecturer.lecturer_id, class_code, room, status,
    capacity: integer(capacity, 800, "Capacity"), day_of_week: integer(day_of_week, 7, "Weekday"),
    start_time: first.start, end_time: last.end };
}

export function importForm(root, key, resource, signal, back, periods) {
  const { required, optional, help } = templates[key];
  const columns = [...required, ...optional];
  const panel = element("div", "panel p-3 mb-3");
  const link = element("a", "btn btn-outline-secondary", "Download CSV template");
  link.download = resource + ".csv";
  link.href = "data:text/csv;charset=utf-8," + encodeURIComponent("\uFEFF" + columns.join(",") + "\r\n");
  const picker = field("spreadsheet", "Excel (.xlsx) or CSV (.csv)", { type: "file", accept: ".xlsx,.csv" });
  const input = picker.querySelector("input");
  const feedback = element("div");
  const preview = element("div");
  const actions = element("div", "d-flex flex-wrap gap-2 mt-3");
  actions.append(button("Back to list", () => back()), link);
  panel.append(element("p", "", help), element("p", "small", "Required columns: " + required.join(", ")),
    element("p", "small", "First sheet only · Plain values · UTF-8 CSV · 2 MB · Up to 500 rows. Format codes as text to preserve leading zeros."),
    picker, actions);
  root.append(panel, feedback, preview);
  input.addEventListener("change", async () => {
    feedback.replaceChildren();
    preview.replaceChildren();
    const file = input.files[0];
    if (!file) return;
    input.disabled = true;
    feedback.append(notice("Checking rows…"));
    try {
      const rows = records(key, await readFile(file));
      const cache = new Map();
      async function lookup(path, filters) {
        if (!cache.has(path)) cache.set(path, await choices(path, signal, filters));
        return cache.get(path);
      }
      for (const row of rows) {
        if (signal.aborted) return;
        if (!row.error) {
          try { row.body = await payload(key, row.data, lookup, periods); }
          catch (error) {
            if (!(error instanceof RowError)) throw error;
            row.error = error.message;
          }
        }
        row.result = element("span", row.error ? "text-danger" : "", row.error || "Ready");
      }
      const ready = rows.filter(r => r.body);
      const summary = notice(ready.length + " ready · " + (rows.length - ready.length) +
        " skipped. Each row is saved separately. Leaving stops remaining requests. Check the list before retrying.");
      feedback.replaceChildren(summary);
      if (ready.length) {
        const submit = button("Create " + ready.length + (ready.length === 1 ? " record" : " records"), async () => {
          submit.remove();
          input.disabled = true;
          try { await saveRows(resource, ready, rows.length - ready.length, signal, summary); }
          finally { input.disabled = false; }
        }, true);
        feedback.append(submit);
      }
      preview.append(table([["Row", "number"], ["Result", "result"],
        ...columns.map(name => [name.replaceAll("_", " "), row => row.data[name]])], rows));
    } catch (error) {
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { input.disabled = false; }
  });
}

async function saveRows(resource, ready, skipped, signal, summary) {
  let created = 0, failed = 0;
  for (const [index, row] of ready.entries()) {
    if (signal.aborted) return;
    row.result.textContent = "Saving…";
    try {
      await api("/manager/" + resource, { method: "POST", body: row.body, signal });
      row.result.textContent = "Created";
      row.result.className = "text-success";
      created++;
    } catch (error) {
      if (signal.aborted) return;
      row.result.textContent = error.message;
      row.result.className = "text-danger";
      if (!error.status || error.status >= 500 || [401, 403, 429].includes(error.status)) {
        summary.textContent = "Stopped at row " + row.number + ". " + created + " confirmed. Check the list before retrying.";
        for (const other of ready.slice(index + 1)) other.result.textContent = "Not sent";
        return;
      }
      failed++;
    }
    summary.textContent = created + " created · " + failed + " failed · " + skipped
      + " skipped · " + (ready.length - created - failed) + " remaining";
  }
}
