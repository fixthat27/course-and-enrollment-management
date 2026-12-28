import { choices } from "../shared/api.js";
import { element, field, notice, termLabel } from "../shared/ui.js";
import { listView } from "../shared/views.js";

const reports = {
  "course-demand": ["Course demand", "course_code", "title", "total_course_requests", "locked_requests",
    "enrolled_count", "conversion_percent", "demand_rank", "previous_enrolled"],
  "class-capacity": ["Class capacity", "course_code", "class_code", "capacity", "enrolled_count", "remaining_seats"],
  "lecturer-workload": ["Lecturer workload", "lecturer_code", "full_name", "class_count"],
  enrollments: ["Enrollments", "student_code", "full_name", "course_code", "class_code", "status", "progress_score", "final_score", "letter_grade"],
  "grade-statistics": ["Final scores by class", "course_code", "class_code", "graded", "ungraded", "average", "median", "modes", "variance", "stddev"],
  "grade-rankings": ["Student rankings", "row_number", "student_code", "full_name", "weighted_score", "score_rank", "dense_rank"],
};

export async function reportsView(root, signal) {
  try {
    const terms = await choices("/terms", signal);
    if (!terms.length) { root.append(notice("No terms available.")); return; }
    const filters = element("div", "panel filters");
    const result = element("div");
    const period = field("term_id", "Term", { options: [] });
    const type = field("report", "Report", { options: [] });
    const term = period.querySelector("select");
    const report = type.querySelector("select");
    for (const t of terms) term.add(new Option(termLabel(t), t.id, false, t.is_current));
    for (const [key, [title]] of Object.entries(reports)) report.add(new Option(title, key));
    filters.append(period, type);
    root.append(filters, result);
    function show() {
      const key = report.value;
      const body = element("div");
      result.replaceChildren(body);
      if (key === "grade-rankings") body.append(notice("Completed courses only. Final exam scores are weighted by credits."));
      if (key === "grade-statistics") body.append(notice("Recorded final scores only. Variance and standard deviation use the sample formula."));
      const columns = reports[key].slice(1).map(name => [
        name.replaceAll("_", " ").replace(/^./, s => s.toUpperCase()),
        r => Array.isArray(r[name]) ? r[name].join(", ") || "—" :
          typeof r[name] === "number" ? Number(r[name].toFixed(4)) : r[name],
      ]);
      listView(body, { path: "/manager/reports/" + key, query: { term_id: term.value }, columns,
        filters: key === "enrollments" ? [["status", "Status", { options: ["", "Verified", "Studying", "Completed", "Dropped"] }]] : [],
      }, signal);
    }
    filters.addEventListener("change", show);
    show();
  } catch (error) { if (!signal.aborted) root.append(notice(error.message, true)); }
}
