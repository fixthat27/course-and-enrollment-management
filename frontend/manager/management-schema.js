import { utcTime } from "../shared/ui.js";
import { periods, periodTimes } from "./class-periods.js";

// Resource names, form checks and request payloads. No DOM and no requests.
export const managedResources = {
  catalog: ["courses", "course"],
  offerings: ["offerings", "offering"],
  sections: ["classes", "class"],
  departments: ["departments", "department"],
  terms: ["terms", "term"],
};

export const phases = ["course", "class"];
const schedule = ["day_of_week", "start_time", "end_time"];
const numbers = ["academic_year", "semester", "credit", "capacity", "day_of_week"];
const isDeadline = name => /_reg_(start|end)$/.test(name);
const isNumber = name => name.endsWith("_id") || name.endsWith("_weight") || numbers.includes(name);

export const lecturerLabel = row => row.full_name + " · " + (row.lecturer_code ?? row.profile_code ?? row.email);

// Deadlines are typed in Vietnam time and sent in UTC. Everything else stays as typed until requestBody().
export function formValues(entries) {
  return Object.fromEntries([...entries].map(([name, value]) => [name, isDeadline(name) ? utcTime(value) : value]));
}

// A new term must come after the current one.
export const termYear = current => current ? current.academic_year + Number(current.semester === 3) : "";
export const termPassed = (current, year, semester) => year === current.academic_year && semester <= current.semester;

export function lecturerClash(timetable, lecturerId, meeting) {
  if (!meeting.start || !meeting.end) return undefined;
  return timetable.find(other => other.id !== meeting.classId && other.lecturer_id === lecturerId &&
    other.day_of_week === meeting.day && other.start_time.slice(0, 5) < meeting.end.slice(0, 5) &&
    meeting.start.slice(0, 5) < other.end_time.slice(0, 5));
}

// Returns the message to show, or nothing when the form can be sent.
export function formError(key, fields, initial, id) {
  if (key === "terms") {
    for (const phase of phases) {
      const start = fields[phase + "_reg_start"];
      const end = fields[phase + "_reg_end"];
      if (!!start !== !!end || (start && Date.parse(start) >= Date.parse(end))) {
        return "Check both " + phase + " window dates and times. End must follow start.";
      }
    }
  }
  // An existing class can keep an off-grid time as long as its schedule is not edited.
  if (fields.start_time && (!id || schedule.some(name => fields[name] !== initial[name]))) {
    const first = periods.find(period => period.start === fields.start_time);
    const last = periods.find(period => period.end === fields.end_time);
    if (!periodTimes(first, last)) return "Choose first and last periods within one shift.";
  }
  const { progress_weight: progress, final_weight: final } = fields;
  if (key === "catalog" && !id && (progress || final) &&
      (!progress || !final || Math.round(progress * 100) + Math.round(final * 100) !== 100)) {
    return "Enter both weights totaling 1.00 or leave both blank.";
  }
}

// PATCH carries only edited fields. Create and assign send every field.
export function requestBody(fields, initial, changesOnly) {
  const body = {};
  for (const [name, raw] of Object.entries(fields)) {
    if (changesOnly && initial[name] === raw) continue;
    if (name.endsWith("_weight") && !raw) continue;
    if (name === "is_current") body[name] = raw === "Yes";
    else if (isDeadline(name)) body[name] = raw;
    else body[name] = isNumber(name) ? Number(raw) : raw.trim() || null;
  }
  return body;
}
