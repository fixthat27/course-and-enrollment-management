import { api, choices } from "./api.js";
import { button, element, field, notice, submitOnce, table, localTime, utcTime } from "./ui.js";

export const managedResources = {
  catalog: ["courses", "course"],
  offerings: ["offerings", "offering"],
  sections: ["classes", "class"],
  departments: ["departments", "department"],
  terms: ["terms", "term"],
};

export function managementTools(root, key, open) {
  const [, label] = managedResources[key];
  const create = button("＋ Create " + label, () => open("Create " + label), true);
  create.classList.add("mb-3");
  root.append(create);
  return row => {
    const tools = element("div", "d-flex flex-wrap gap-2");
    tools.append(button("Edit", () => open("Edit " + label, row.id)));
    if (key === "catalog") tools.append(button("Lecturers", () => open("Course lecturers", row.id)));
    if (key === "sections") tools.append(button("Assign", () => open("Assign lecturer", row.id)));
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
const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

async function participation(root, course, signal, back) {
  const path = "/manager/courses/" + course.id + "/lecturers";
  const participants = await choices(path, signal);
  const lecturers = await choices("/manager/users", signal, { role: "Lecturer", status: "Active" });
  const form = element("form", "filters panel");
  const list = field("lecturer_id", "Active lecturer", { options: [], required: true });
  const eligible = lecturers.filter(l => !participants.some(p => p.lecturer_id === l.id));
  selectOptions(list.querySelector("select"), eligible.map(l => [l.id, lecturerLabel(l)]), null, "Choose a lecturer");
  const feedback = element("div");
  const save = button("Add lecturer", null, true);
  save.disabled = !eligible.length;
  form.append(list, save, button("Back", () => back()));
  async function change(method, id) {
    root.inert = true;
    try {
      const adding = method === "POST";
      await api(adding ? path : path + "/" + id, { method, signal, body: adding ? { lecturer_id: id } : undefined });
      if (!signal.aborted) await participation(root, course, signal, back);
    } catch (error) {
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { root.inert = false; }
  }
  submitOnce(form, () => change("POST", Number(form.elements.lecturer_id.value)));
  root.replaceChildren(element("h2", "h5 mb-3", courseLabel(course)), form, feedback,
    table([["Code", "lecturer_code"], ["Lecturer", "full_name"], ["Status", "account_status"],
      ["Eligible", r => r.eligible ? "Yes" : "No"], ["Action", r => button("Remove", () => {
        if (confirm("Remove " + r.full_name + " from this course?")) change("DELETE", r.lecturer_id);
      })]], participants));
}

export async function managementForm(root, key, id, action, signal, back) {
  const [resource, label] = managedResources[key];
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

    if (key === "departments") {
      add("name", "Department name", { maxLength: 150 });
      add("email", "Contact email (optional)", { type: "email", maxLength: 255, required: false });
    } else if (key === "terms") {
      add("academic_year", "Academic year", { type: "number", min: 1930, max: 2100 });
      add("semester", "Semester", { options: ["1", "2", "3"] });
      add("is_current", "Current term", { options: ["No", "Yes"], value: row.is_current ? "Yes" : "No" });
      form.prepend(notice("Vietnam time (UTC+7). Leave both dates blank to close a window. Setting this term as current replaces the previous one."));
      for (const phase of ["course", "class"]) {
        for (const edge of ["start", "end"]) {
          const name = phase + "_reg_" + edge;
          add(name, (phase === "course" ? "Course" : "Class") + " registration " + edge,
            { type: "datetime-local", step: 1, value: localTime(row[name]), required: false });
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
          { type: "number", step: 0.01, min: 0, max: 1, disabled: !!id });
      }
      form.prepend(notice(id ? "Weights are fixed at creation. Only unreferenced courses can be deleted and recreated."
        : "Weights must add up to 1.00 and cannot be changed after creation."));
      add("description", "Description (optional)", { maxLength: 500, required: false });
      status(["Active", "Inactive"]);
    } else if (key === "offerings") {
      const courses = await choices("/manager/courses", signal);
      const terms = await choices("/terms", signal);
      select("course_id", "Course", courses.filter(c => c.status === "Active" || c.id === row.course_id)
        .map(c => [c.id, courseLabel(c)]));
      select("term_id", "Term", terms.map(t => [t.id, termLabel(t)]));
      status(["Open", "Closed"]);
    } else if (key === "sections") {
      const offerings = await choices("/manager/offerings", signal);
      const offering = select("offering_id", "Offering", offerings.map(o => [o.id, courseLabel(o) + " · " + termLabel(o)]));
      offering.disabled = assigning || row.enrolled_count > 0;
      if (assigning || !id) {
        const lecturer = select("lecturer_id", "Lecturer", []);
        let version = 0;
        async function refresh() {
          const current = ++version;
          const parent = offerings.find(o => o.id === Number(offering.value));
          save.disabled = true;
          lecturer.replaceChildren(new Option("Select an offering first", ""));
          feedback.replaceChildren();
          if (!parent) return;
          try {
            const people = await choices("/manager/courses/" + parent.course_id + "/lecturers", signal);
            if (version !== current || signal.aborted) return;
            const options = people.filter(p => p.eligible).map(p => [p.lecturer_id, lecturerLabel(p)]);
            selectOptions(lecturer, options, row.lecturer_id, "Choose a lecturer");
            save.disabled = !options.length || row.enrolled_count > 0;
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
        form.prepend(element("h2", "h5", row.class_code + " · " + row.lecturer_name));
      } else {
        add("class_code", "Class code", { maxLength: 20 });
        add("room", "Room", { maxLength: 50 });
        select("day_of_week", "Day", weekdays.map((day, i) => [i + 1, day])).disabled = row.enrolled_count > 0;
        for (const [name, caption] of [["start_time", "Start"], ["end_time", "End"]]) {
          add(name, caption, { type: "time", step: 1, disabled: row.enrolled_count > 0 });
        }
        add("capacity", "Capacity", { type: "number", min: Math.max(1, row.enrolled_count ?? 0), max: 800 });
        status(["Open", "Closed"]);
      }
    }

    const initial = Object.fromEntries(new FormData(form));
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
      if (key === "terms") {
        for (const phase of ["course", "class"]) {
          const start = form.elements[phase + "_reg_start"].value;
          const end = form.elements[phase + "_reg_end"].value;
          if (!!start !== !!end || (start && Date.parse(utcTime(start)) >= Date.parse(utcTime(end)))) {
            feedback.replaceChildren(notice("Check both " + phase + " window dates. End must follow start.", true));
            return;
          }
        }
      }
      if (key === "catalog" && !id &&
          Math.round(form.elements.progress_weight.value * 100) + Math.round(form.elements.final_weight.value * 100) !== 100) {
        feedback.replaceChildren(notice("Weights must add up to 1.00.", true));
        return;
      }
      const body = {};
      for (const [name, raw] of new FormData(form)) {
        if (id && !assigning && initial[name] === raw) continue;
        if (name === "is_current") { body[name] = raw === "Yes"; continue; }
        if (name.includes("_reg_")) { body[name] = utcTime(raw); continue; }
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
