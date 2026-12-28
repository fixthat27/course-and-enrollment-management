import { periods, periodTimes } from "../class-periods.js";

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
    help: "Use an open offering and an eligible lecturer. Monday = 1, Sunday = 7. Enter first and last periods within one shift (1–6, 7–12 or 13–14). Status is Open (default) or Closed.",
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

export class RowError extends Error {}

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

export async function payload(key, data, lookup) {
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
  const first = periods[integer(first_period, periods.length, "First period") - 1];
  const last = periods[integer(last_period, periods.length, "Last period") - 1];
  const times = periodTimes(first, last);
  if (!times) throw new RowError("Choose consecutive periods within one shift, in order.");
  const offerings = await lookup("/manager/offerings", { archive: false });
  const offering = match(offerings, o => course(o) && term(o), "open offering");
  const people = await lookup("/manager/courses/" + offering.course_id + "/lecturers");
  const lecturer = match(people, p => p.eligible && same(p.lecturer_code, lecturer_code), "eligible lecturer");
  return { offering_id: offering.id, lecturer_id: lecturer.lecturer_id, class_code, room, status,
    capacity: integer(capacity, 800, "Capacity"), day_of_week: integer(day_of_week, 7, "Weekday"),
    ...times };
}
