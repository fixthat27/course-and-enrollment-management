import { courseLabel, displayTime, meeting, searchText } from "../shared/ui.js";

// Display rules for registration data. No DOM and no requests. The API still enforces every rule.
export function isOpen(term, phase, now = Date.now()) {
  return Boolean(term?.[phase + "_reg_open"]) && now < Date.parse(term[phase + "_reg_end"]);
}

export function windowText(term, phase, now = Date.now()) {
  const open = isOpen(term, phase, now);
  const start = term[phase + "_reg_start"];
  const end = term[phase + "_reg_end"];
  if (phase === "course") return open ? "open until " + displayTime(end) + " (UTC+7)" : "closed";
  if (!end) return "No registration period is set";
  const upcoming = !open && now < Date.parse(start);
  return (open ? "Closes " : upcoming ? "Opens " : "Closed on ") + displayTime(upcoming ? start : end) + " (Vietnam time)";
}

// Older responses lack credits. Course codes are unique, so the catalog can fill them in.
export function withCredits(rows, catalog) {
  return rows.map(row => ({ ...row, credits: row.credits ?? catalog.get(row.course_code) }));
}

export function creditTotal(rows, total) {
  if (total != null) return total;
  return rows.every(row => row.credits != null) ? rows.reduce((sum, row) => sum + row.credits, 0) : "—";
}

// The API sorts the courses. Classes inside a course keep timetable order for department ties.
export function sortClasses(items, sort) {
  if (sort === "department") return items;
  const key = sort === "name" ? "lecturer_name" : "class_code";
  const collator = new Intl.Collator("vi");
  return [...items].sort((a, b) => collator.compare(a[key], b[key]));
}

export function occupiedClasses(rows, groups) {
  return rows.map((row, i) => row.enrollment_status !== "Dropped" &&
    groups[i].find(item => item.id === row.class_id)).filter(Boolean);
}

export function unavailableReasons(row, item, occupied) {
  const conflict = occupied.find(other => other.offering_id !== row.offering_id &&
    other.day_of_week === item.day_of_week && item.start_time < other.end_time && other.start_time < item.end_time);
  return [conflict && "Overlaps " + conflict.class_code + ", " + meeting(conflict),
    item.status !== "Open" && "Class is closed", item.remaining_seats <= 0 && "Class is full"].filter(Boolean);
}

const stages = [["No class chosen", row => row.class_request_id == null],
  ["Selected, no seat yet", row => row.class_request_status === "Selected"],
  ["Locked, seat confirmed", row => row.class_request_status === "Locked"]];

// Groups courses by stage. A match on the course keeps all its classes, otherwise only matching classes remain.
export function findCourses(rows, groups, query) {
  const text = searchText(query);
  const has = value => searchText(value).includes(text);
  return stages.map(([heading, belongs]) => [heading, rows.flatMap((row, i) => {
    if (!belongs(row)) return [];
    const whole = has(courseLabel(row));
    const hits = whole ? groups[i] : groups[i].filter(item => [item.class_code, item.lecturer_name, item.room].some(has));
    return whole || hits.length || (row.class_code && has(row.class_code)) ? [{ row, items: groups[i], hits }] : [];
  })]);
}

// Positions are in hours from the first visible hour. Empty weekends are left out.
export function weekLayout(items) {
  const hours = time => Number(time.slice(0, 2)) + Number(time.slice(3, 5)) / 60;
  const first = Math.floor(Math.min(...items.map(item => hours(item.start_time))));
  const last = Math.max(first + 5, Math.ceil(Math.max(...items.map(item => hours(item.end_time)))));
  const codes = [...new Set(items.map(item => item.course_code))];
  const days = [];
  for (let number = 1; number <= 7; number++) {
    const meetings = items.filter(item => item.day_of_week === number).map(item => ({
      item, from: hours(item.start_time) - first, length: hours(item.end_time) - hours(item.start_time),
      tone: codes.indexOf(item.course_code) % 5,
    }));
    if (number <= 5 || meetings.length) days.push({ number, meetings });
  }
  return { first, last, days };
}
