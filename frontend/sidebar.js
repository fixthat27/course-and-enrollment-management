import { api, choices } from "./api.js";
import { button, count, element, weekdays } from "./ui.js";

function group(title, rows) {
  const box = element("section");
  box.append(element("h3", "", title));
  for (const [code, detail] of rows) {
    const line = element("p");
    line.append(element("strong", "", code), " ", element("span", "", detail));
    box.append(line);
  }
  return box;
}

// Shows the student's own records for the current term. It never offers a write action.
export async function registeredCourses(root, term, signal, open) {
  const query = { term_id: term.id };
  const first = await api("/student/course-requests", { signal, query: { ...query, limit: 100 } });
  const meetings = await choices("/student/schedule", signal, query);
  const confirmed = new Set(meetings.map(row => row.class_code));
  const panel = element("details");
  panel.open = root.querySelector("details")?.open ?? matchMedia("(min-width: 961px)").matches;
  const heading = element("summary", "", "Registered courses");
  heading.append(element("span", "", first.term_credits + " / 25 credits requested"));
  const meter = element("progress", "sidebar-meter");
  meter.setAttribute("aria-label", "Credits requested");
  meter.max = 25;
  meter.value = first.term_credits;
  panel.append(heading, meter);
  weekdays.forEach((name, index) => {
    const rows = meetings.filter(row => row.day_of_week === index + 1);
    if (rows.length) panel.append(group(name, rows.map(row =>
      [row.class_code, row.start_time.slice(0, 5) + "–" + row.end_time.slice(0, 5)])));
  });
  const waiting = first.items.filter(row => row.status === "Locked" && !confirmed.has(row.class_code));
  if (waiting.length) panel.append(group("No confirmed class", waiting.map(row =>
    [row.course_code, row.class_code ? row.class_code + " selected" : "Choose a class"])));
  if (!meetings.length && !waiting.length) panel.append(element("p", "", "No confirmed courses this term"));
  const selected = first.items.filter(row => row.status === "Selected").length;
  const link = button("", open);
  link.className = "sidebar-link";
  link.append(element("strong", "", "Selected courses (" + selected + ")"),
    element("span", "", selected ? count(selected, "course") + " waiting for the deadline" : "Nothing waiting"));
  root.replaceChildren(panel, link);
}
