import { button, courseLabel, element, field, localTime, meeting, notice, termLabel, weekdays } from "../shared/ui.js";
import { periods, periodTimes } from "./class-periods.js";
import { managedResources, phases, termPassed, termYear } from "./management-schema.js";

// Selector values are database IDs. Display labels may legitimately repeat.
export function selectOptions(select, options, selected, prompt) {
  select.replaceChildren(new Option(options.length ? prompt : "No available options", ""));
  for (const [id, label] of options) select.add(new Option(label, id));
  select.value = selected ?? "";
}

export function rowActions(key, row, open) {
  const [, label] = managedResources[key];
  const tools = element("div", "row-actions");
  tools.append(button("Edit", () => open("Edit " + label, row.id)));
  if (key === "catalog") tools.append(button("Lecturers", () => open("Course lecturers", row.id)));
  if (key === "sections") {
    const assign = button("Assign", () => open("Assign lecturer", row.id));
    if (row.enrolled_count > 0) {
      assign.disabled = true;
      assign.title = "The lecturer is locked once a student is enrolled.";
    }
    tools.append(assign);
  }
  return tools;
}

function teachingPeriods(start, end, row) {
  function fill(input, options, edge, value) {
    input.replaceChildren(new Option("Choose a period", ""));
    for (const period of options) {
      input.add(new Option("Period " + period.number + " · " + period[edge], period[edge]));
    }
    // Keep an off-grid meeting intact on unrelated edits. It cannot be mixed with a new period.
    if (value && !options.some(period => period[edge] === value)) {
      input.add(new Option(value + " · Existing", value));
    }
    input.value = value || "";
    input.disabled = row.enrolled_count > 0;
  }
  function fillEnd(value) {
    const first = periods.find(period => period.start === start.value);
    fill(end, periods.filter(last => periodTimes(first, last)), "end", value);
    end.disabled ||= !first && !value;
  }
  const originalStart = row.start_time?.slice(0, 5);
  const originalEnd = row.end_time?.slice(0, 5);
  fill(start, periods, "start", originalStart);
  fillEnd(originalEnd);
  start.addEventListener("change", () => {
    fillEnd(start.value === originalStart ? originalEnd : "");
  });
}

// Each function lays out the fields of one resource. ui holds the helpers built in recordForm().
const layouts = {
  departments({ add }) {
    add("name", "Department name", { maxLength: 150 });
    add("email", "Contact email (optional)", { type: "email", maxLength: 255, required: false });
  },

  terms({ add, section, intro, grid }, row, { current }) {
    grid.classList.add("term-grid");
    section("Academic term");
    const year = add("academic_year", "Academic year", { type: "number", min: current?.academic_year ?? 1930, max: 2100,
      value: row.academic_year ?? termYear(current) });
    const semester = add("semester", "Semester", { options: ["1", "2", "3"] });
    if (current) {
      const restrict = () => {
        for (const option of semester.options) option.disabled = termPassed(current, Number(year.value), Number(option.value));
        if (semester.selectedOptions[0]?.disabled) semester.value = [...semester.options].find(o => !o.disabled)?.value ?? "";
      };
      year.addEventListener("input", restrict);
      restrict();
    }
    add("is_current", "Current term", { options: ["No", "Yes"], value: row.is_current ? "Yes" : "No" });
    intro(notice("Vietnam time (UTC+7). Registration closes at the exact end time. " +
      "Leave both fields blank to close a window." + (row.id ? " Changing the current term replaces the previous one." : "")));
    for (const phase of phases) {
      section(phase === "course" ? "Course registration" : "Class registration");
      for (const edge of ["start", "end"]) {
        const name = phase + "_reg_" + edge;
        add(name, edge === "start" ? "Start date and time" : "End date and time", {
          type: "datetime-local", step: 60, value: localTime(row[name]).slice(0, 16), required: false,
        });
      }
    }
  },

  catalog({ add, select, status, intro }, row, { departments }) {
    add("course_code", "Course code", { maxLength: 10 });
    add("title", "Course title", { maxLength: 255 });
    select("department_id", "Department", departments.map(d => [d.id, d.name]));
    add("credit", "Credits", { type: "number", min: row.credit === 0 ? 0 : 1, max: 5 });
    for (const [name, caption] of [["progress_weight", "Progress weight"], ["final_weight", "Final weight"]]) {
      add(name, caption, { type: "number", step: 0.01, min: 0, max: 1, disabled: !!row.id, required: false, placeholder: "0.50" });
    }
    intro(notice(row.id ? "Weights are fixed at creation. Only unreferenced courses can be deleted and recreated."
      : "Leave both weights blank for 50% / 50%, or enter two weights totaling 1.00. Weights are fixed after creation."));
    add("description", "Description (optional)", { maxLength: 500, required: false });
    if (row.id) status(["Active", "Inactive"]);
  },

  offerings({ select, status }, row, { courses, terms }) {
    select("course_id", "Course", courses.filter(c => c.status === "Active" || c.id === row.course_id)
      .map(c => [c.id, courseLabel(c)]));
    select("term_id", "Term", terms.map(t => [t.id, termLabel(t)]));
    status(["Open", "Closed"]);
  },

  sections({ add, select, status, section, intro }, row, { offerings }, assigning) {
    const locked = row.enrolled_count > 0;
    select("offering_id", "Offering", offerings.map(o => [o.id, courseLabel(o) + " · " + termLabel(o)]))
      .disabled = assigning || locked;
    if (assigning || !row.id) select("lecturer_id", "Lecturer", []);
    if (locked) intro(notice("This class has enrollments. Its offering, lecturer and weekly schedule are locked."));
    if (assigning) {
      intro(element("h2", "h5", row.class_code + " · " + meeting(row) + " · " + row.lecturer_name));
      return;
    }
    add("class_code", "Class code", { maxLength: 20 });
    add("room", "Room", { maxLength: 50 });
    add("capacity", "Capacity", { type: "number", min: Math.max(1, row.enrolled_count ?? 0), max: 800 });
    status(["Open", "Closed"]);
    section("Weekly meeting (UTC+7)");
    select("day_of_week", "Day", weekdays.map((day, i) => [i + 1, day])).disabled = locked;
    teachingPeriods(add("start_time", "First period", { options: [] }),
      add("end_time", "Last period", { options: [] }), row);
  },
};

// Builds the form only. management.js loads the options and handles saving.
export function recordForm({ key, row, options, assigning, cancel }) {
  const [, label] = managedResources[key];
  const form = element("form", "panel");
  const grid = element("div", "form-grid");
  const controls = element("div", "actions");
  const feedback = element("div", "mt-3");
  const save = button(assigning ? "Assign lecturer" : "Save " + label, null, true);
  controls.append(save, cancel);
  form.append(grid, controls, feedback);

  function add(name, caption, config = {}) {
    const item = field(name, caption, { required: true, value: row[name], ...config });
    grid.append(item);
    return item.querySelector("input, select");
  }
  function select(name, caption, values) {
    const input = add(name, caption, { options: [] });
    selectOptions(input, values, row[name], "Choose " + caption.toLowerCase());
    return input;
  }
  function status(values) {
    add("status", "Status", { options: row.status && !values.includes(row.status) ? [row.status, ...values] : values });
  }
  const section = title => grid.append(element("h2", "form-section", title));
  const intro = node => form.prepend(node);
  layouts[key]({ add, select, status, section, intro, grid }, row, options, assigning);
  return { form, controls, feedback, save };
}
