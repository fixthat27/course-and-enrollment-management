import { api, choices } from "./api.js";
import { importForm, templates } from "./bulk-import.js";
import { accountBadge, button, element, field, listSort, notice, submitOnce, table, localTime, utcTime, weekdays, meeting } from "./ui.js";

// HUST decision 80/QĐ-ĐHBK-ĐT. Only consecutive periods in one shift.
const shifts = [
  ["06:45", "07:30", "08:25", "09:20", "10:15", "11:00"],
  ["12:30", "13:15", "14:10", "15:05", "16:00", "16:45"],
  ["17:45", "18:30"],
];
const clock = minutes => String(Math.floor(minutes / 60)).padStart(2, "0") + ":" + String(minutes % 60).padStart(2, "0");
const quarters = Array.from({ length: 96 }, (_, i) => clock(i * 15));
const periods = shifts.flatMap((times, shift) => times.map(start => {
  const [h, m] = start.split(":").map(Number);
  return { shift, start, end: clock(h * 60 + m + 45) };
}));

function teachingPeriods(start, end, row) {
  function fill(input, edge, value, first) {
    input.replaceChildren(new Option("Choose a period", ""));
    periods.forEach((period, i) => {
      if (!first || (period.shift === first.shift && period.start >= first.start)) {
        input.add(new Option("Period " + (i + 1) + " · " + period[edge], period[edge]));
      }
    });
    if (value && ![...input.options].some(o => o.value === value)) input.add(new Option(value + " · Existing", value));
    input.value = value || "";
    input.disabled = row.enrolled_count > 0;
  }
  fill(start, "start", row.start_time?.slice(0, 5));
  fill(end, "end", row.end_time?.slice(0, 5), periods.find(p => p.start === start.value));
  end.disabled ||= !start.value;
  start.addEventListener("change", () => {
    const first = periods.find(p => p.start === start.value);
    fill(end, "end", null, first);
    end.disabled = !first;
  });
}

export const managedResources = {
  catalog: ["courses", "course"],
  offerings: ["offerings", "offering"],
  sections: ["classes", "class"],
  departments: ["departments", "department"],
  terms: ["terms", "term"],
};

export function managementTools(head, key, open) {
  const [, label] = managedResources[key];
  const create = button("Create " + label, () => open("Create " + label), true);
  if (templates[key]) {
    const actions = element("div", "d-flex flex-wrap gap-2");
    actions.append(button("Import file", () => open("Import " + managedResources[key][0])), create);
    head.append(actions);
  } else head.append(create);
  return row => {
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
  };
}

// Selector values are database IDs. Display labels may legitimately repeat.
function selectOptions(select, options, selected, prompt) {
  select.replaceChildren(new Option(options.length ? prompt : "No available options", ""));
  for (const [id, label] of options) select.add(new Option(label, id));
  select.value = selected ?? "";
}

const lecturerLabel = row => row.full_name + " · " + (row.lecturer_code ?? row.profile_code ?? row.email);
const courseLabel = row => row.course_code + " · " + (row.title ?? row.course_name);
const termLabel = row => row.academic_year + " · Semester " + row.semester;

async function participation(root, course, signal, back, sort = "department") {
  const path = "/manager/courses/" + course.id + "/lecturers";
  const participants = await choices(path, signal, { sort });
  const lecturers = await choices("/manager/users", signal, { role: "Lecturer", status: "Active", sort });
  const form = element("form", "filters panel");
  const list = field("lecturer_id", "Active lecturer", { options: [], required: true });
  const eligible = lecturers.filter(l => !participants.some(p => p.lecturer_id === l.id));
  selectOptions(list.querySelector("select"), eligible.map(l => [l.id, lecturerLabel(l)]), null, "Choose a lecturer");
  const feedback = element("div");
  const save = button("Add lecturer", null, true);
  save.disabled = !eligible.length;
  const order = field(...listSort);
  const select = order.querySelector("select");
  select.value = sort;
  select.addEventListener("change", async () => {
    root.inert = true;
    try { await participation(root, course, signal, back, select.value); }
    catch (error) {
      select.value = sort;
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { root.inert = false; }
  });
  form.append(list, save, order, button("Back", () => back()));
  async function change(method, id) {
    root.inert = true;
    try {
      const adding = method === "POST";
      await api(adding ? path : path + "/" + id, { method, signal, body: adding ? { lecturer_id: id } : undefined });
      if (!signal.aborted) await participation(root, course, signal, back, sort);
    } catch (error) {
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { root.inert = false; }
  }
  submitOnce(form, () => change("POST", Number(form.elements.lecturer_id.value)));
  root.replaceChildren(element("h2", "h5 mb-3", courseLabel(course)), form, feedback,
    table([["Code", "lecturer_code"], ["Lecturer", "full_name"], ["Status", r => accountBadge(r.account_status)],
      ["Eligible", r => r.eligible ? "Yes" : "No"], ["Action", r => button("Remove", () => {
        if (confirm("Remove " + r.full_name + " from this course?")) change("DELETE", r.lecturer_id);
      })]], participants));
}

export async function managementForm(root, key, id, action, signal, back) {
  const [resource, label] = managedResources[key];
  if (templates[key] && action === "Import " + resource) {
    return importForm(root, key, resource, signal, back, periods);
  }
  const path = "/manager/" + resource + (id ? "/" + id : "");
  const assigning = action === "Assign lecturer";
  const cancel = button("Back", () => back());
  const feedback = element("div", "mt-3");
  root.append(notice("Loading " + label + "…"));
  try {
    const row = id ? await api(path, { signal }) : {};
    if (action === "Course lecturers") {
      await participation(root, row, signal, back);
      return;
    }
    const form = element("form", "panel");
    const grid = element("div", "form-grid");
    const controls = element("div", "actions");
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
    function status(options) {
      if (row.status && !options.includes(row.status)) options.unshift(row.status);
      add("status", "Status", { options });
    }

    function section(title) {
      grid.append(element("h2", "form-section", title));
    }

    const boundaries = new Map();
    if (key === "departments") {
      add("name", "Department name", { maxLength: 150 });
      add("email", "Contact email (optional)", { type: "email", maxLength: 255, required: false });
    } else if (key === "terms") {
      grid.classList.add("term-grid");
      section("Academic term");
      const [current] = id ? [] : await choices("/terms", signal, { is_current: true });
      const year = add("academic_year", "Academic year", { type: "number", min: current?.academic_year ?? 1930, max: 2100,
        value: row.academic_year ?? (current ? current.academic_year + Number(current.semester === 3) : "") });
      const semester = add("semester", "Semester", { options: ["1", "2", "3"] });
      if (current) {
        const restrict = () => {
          for (const option of semester.options) {
            option.disabled = Number(year.value) === current.academic_year && Number(option.value) <= current.semester;
          }
          if (semester.selectedOptions[0]?.disabled) semester.value = [...semester.options].find(o => !o.disabled)?.value ?? "";
        };
        year.addEventListener("input", restrict);
        restrict();
      }
      add("is_current", "Current term", { options: ["No", "Yes"], value: row.is_current ? "Yes" : "No" });
      form.prepend(notice("Vietnam time (UTC+7). Leave both dates blank to close a window. " +
        (id ? "Changing the current term replaces the previous one." : "Course registration includes the entire end date.")));
      for (const phase of ["course", "class"]) {
        section(phase === "course" ? "Course registration" : "Class registration");
        for (const edge of ["start", "end"]) {
          const name = phase + "_reg_" + edge;
          const caption = edge === "start" ? "Start date" : "End date";
          const timeLabel = "Class registration " + edge + " time";
          const local = localTime(row[name]);
          if (phase === "course" && id) {
            const input = add(name, caption + " and time", { type: "datetime-local", value: local.slice(0, 16), required: false });
            boundaries.set(name, () => utcTime(input.value));
            continue;
          }
          const date = add(name, caption, { type: "date", value: local.slice(0, 10), required: false });
          if (phase === "course") {
            boundaries.set(name, () => {
              if (!date.value) return null;
              const midnight = utcTime(date.value + "T00:00");
              return edge === "start" ? midnight : new Date(Date.parse(midnight) + 86400000).toISOString();
            });
          } else {
            const time = element("select", "form-select");
            time.setAttribute("aria-label", timeLabel);
            for (const value of quarters) time.add(new Option(value, value));
            const original = local.slice(11, 16);
            if (original && !quarters.includes(original)) time.add(new Option(original + " · Existing", original));
            time.value = original || "00:00";
            const pair = element("div", "date-pair");
            date.after(pair);
            pair.append(date, time);
            boundaries.set(name, () => date.value ? utcTime(date.value + "T" + time.value) : null);
          }
        }
      }
    } else if (key === "catalog") {
      const departments = await choices("/departments", signal);
      add("course_code", "Course code", { maxLength: 10 });
      add("title", "Course title", { maxLength: 255 });
      select("department_id", "Department", departments.map(d => [d.id, d.name]));
      add("credit", "Credits", { type: "number", min: row.credit === 0 ? 0 : 1, max: 5 });
      for (const name of ["progress_weight", "final_weight"]) {
        add(name, name === "progress_weight" ? "Progress weight" : "Final weight",
          { type: "number", step: 0.01, min: 0, max: 1, disabled: !!id, required: false, placeholder: "0.50" });
      }
      form.prepend(notice(id ? "Weights are fixed at creation. Only unreferenced courses can be deleted and recreated."
        : "Leave both weights blank for 50% / 50%, or enter two weights totaling 1.00. Weights are fixed after creation."));
      add("description", "Description (optional)", { maxLength: 500, required: false });
      if (id) status(["Active", "Inactive"]);
    } else if (key === "offerings") {
      const courses = await choices("/manager/courses", signal, { inactive_only: false });
      const terms = await choices("/terms", signal, { archive: false });
      select("course_id", "Course", courses.filter(c => c.status === "Active" || c.id === row.course_id)
        .map(c => [c.id, courseLabel(c)]));
      select("term_id", "Term", terms.map(t => [t.id, termLabel(t)]));
      status(["Open", "Closed"]);
    } else if (key === "sections") {
      const offerings = await choices("/manager/offerings", signal, { archive: false });
      const offering = select("offering_id", "Offering", offerings.map(o => [o.id, courseLabel(o) + " · " + termLabel(o)]));
      offering.disabled = assigning || row.enrolled_count > 0;
      if (assigning || !id) {
        const lecturer = select("lecturer_id", "Lecturer", []);
        let version = 0;
        let timetable = [];
        function availability() {
          const day = assigning ? row.day_of_week : Number(form.elements.day_of_week?.value);
          const start = assigning ? row.start_time : form.elements.start_time?.value;
          const end = assigning ? row.end_time : form.elements.end_time?.value;
          for (const option of lecturer.options) {
            if (!option.value) continue;
            const clash = start && end && timetable.find(other =>
              other.id !== row.id && other.lecturer_id === Number(option.value) && other.day_of_week === day &&
              other.start_time.slice(0, 5) < end.slice(0, 5) && start.slice(0, 5) < other.end_time.slice(0, 5));
            option.dataset.name ??= option.text;
            option.disabled = !!clash;
            option.text = option.dataset.name + (clash ? " · Busy (" + clash.class_code + ")" : "");
            if (clash && option.selected) lecturer.value = "";
          }
          const eligible = [...lecturer.options].filter(o => o.value);
          const busy = eligible.length && eligible.every(o => o.disabled);
          save.disabled = !eligible.length || !!busy || row.enrolled_count > 0;
          if (eligible.length) feedback.replaceChildren(...(busy ? [notice("All eligible lecturers are teaching at this time.", true)] : []));
        }
        form.addEventListener("change", event => {
          if (["day_of_week", "start_time", "end_time"].includes(event.target.name)) availability();
        });
        async function refresh() {
          const current = ++version;
          const parent = offerings.find(o => o.id === Number(offering.value));
          save.disabled = true;
          lecturer.replaceChildren(new Option("Select an offering first", ""));
          feedback.replaceChildren();
          if (!parent) return;
          try {
            const [people, classes] = await Promise.all([
              choices("/manager/courses/" + parent.course_id + "/lecturers", signal),
              choices("/manager/classes", signal, { q: String(parent.term) }),
            ]);
            if (version !== current || signal.aborted) return;
            const options = people.filter(p => p.eligible).map(p => [p.lecturer_id, lecturerLabel(p)]);
            selectOptions(lecturer, options, row.lecturer_id, "Choose a lecturer");
            timetable = classes.filter(item => item.term === parent.term);
            availability();
            if (!options.length) feedback.append(notice("Open Course catalog → Lecturers to add an active participant."));
          } catch (error) {
            if (version === current && !signal.aborted) feedback.append(notice(error.message, true));
          }
        }
        offering.addEventListener("change", refresh);
        await refresh();
      }
      if (row.enrolled_count > 0) {
        form.prepend(notice("This class has enrollments. Its offering, lecturer and weekly schedule are locked."));
      }
      if (assigning) {
        form.prepend(element("h2", "h5", row.class_code + " · " + meeting(row) + " · " + row.lecturer_name));
      } else {
        add("class_code", "Class code", { maxLength: 20 });
        add("room", "Room", { maxLength: 50 });
        add("capacity", "Capacity", { type: "number", min: Math.max(1, row.enrolled_count ?? 0), max: 800 });
        status(["Open", "Closed"]);
        section("Weekly meeting · HUST periods");
        select("day_of_week", "Day", weekdays.map((day, i) => [i + 1, day])).disabled = row.enrolled_count > 0;
        teachingPeriods(add("start_time", "First period", { options: [] }),
          add("end_time", "Last period", { options: [] }), row);
      }
    }

    function values() {
      const fields = Object.fromEntries(new FormData(form));
      for (const [key, read] of boundaries) fields[key] = read();
      return fields;
    }
    const initial = values();
    async function send(method, body) {
      form.inert = true;
      try {
        await api(path + (assigning ? "/lecturer" : ""), { method, body, signal });
        if (!signal.aborted) back(method === "DELETE" ? "Record deleted." : "Changes saved.");
      } catch (error) {
        if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
      } finally { form.inert = false; }
    }
    submitOnce(form, async () => {
      const fields = values();
      if (key === "terms") {
        for (const phase of ["course", "class"]) {
          const start = fields[phase + "_reg_start"];
          const end = fields[phase + "_reg_end"];
          if (!!start !== !!end || (start && Date.parse(start) >= Date.parse(end))) {
            feedback.replaceChildren(notice("Check both " + phase + " window dates. End must follow start.", true));
            return;
          }
        }
      }
      if (key === "catalog" && !id && (fields.progress_weight || fields.final_weight) &&
          (!fields.progress_weight || !fields.final_weight ||
           Math.round(fields.progress_weight * 100) + Math.round(fields.final_weight * 100) !== 100)) {
        feedback.replaceChildren(notice("Enter both weights totaling 1.00 or leave both blank.", true));
        return;
      }
      const body = {};
      for (const [name, raw] of Object.entries(fields)) {
        if (id && !assigning && initial[name] === raw) continue;
        if (name === "is_current") { body[name] = raw === "Yes"; continue; }
        if (boundaries.has(name)) { body[name] = raw; continue; }
        if (name.endsWith("_weight") && !raw) continue;
        const numeric = name.endsWith("_id") || name.endsWith("_weight") || ["academic_year", "semester", "credit", "capacity", "day_of_week"].includes(name);
        body[name] = numeric ? Number(raw) : raw.trim() || null;
      }
      if (!Object.keys(body).length) {
        feedback.replaceChildren(notice("No fields have changed."));
        return;
      }
      await send(assigning ? "PUT" : id ? "PATCH" : "POST", body);
    });
    if (id && !assigning) {
      const remove = button("Delete " + label, () => {
        if (confirm("Delete this " + label + "? This cannot be undone.")) send("DELETE");
      });
      remove.classList.add("ms-auto", "text-danger");
      controls.append(remove);
    }
    if (!signal.aborted) root.replaceChildren(form);
  } catch (error) {
    if (!signal.aborted) root.replaceChildren(notice(error.message, true), cancel);
  }
}
