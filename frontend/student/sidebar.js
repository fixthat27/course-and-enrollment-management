import { api, choices } from "../shared/api.js";
import { button, count, element, weekdays } from "../shared/ui.js";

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

// Course switcher for Class requests. Each group is [heading, [{ id, code, title, detail }]].
export function coursePicker(root, groups, credits, current, choose) {
  const refocus = root.contains(document.activeElement);
  const panel = element("div", "course-picker");
  panel.append(element("h2", "", "Your courses"),
    element("p", "", credits + " of 25 course credits selected this term"));
  for (const [heading, courses] of groups) {
    if (!courses.length) continue;
    const box = element("section");
    box.append(element("h3", "", heading));
    for (const course of courses) {
      const item = button("", () => choose(course.id));
      item.className = "course-item";
      if (course.id === current) item.setAttribute("aria-current", "true");
      item.append(element("strong", "", course.code), element("span", "", course.title));
      if (course.detail) item.append(element("small", "", course.detail));
      box.append(item);
    }
    panel.append(box);
  }
  root.replaceChildren(panel);
  if (refocus) root.querySelector("[aria-current]")?.focus();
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
