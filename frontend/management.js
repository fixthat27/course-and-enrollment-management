import { api } from "./api.js";
import { button, element, field, notice, numericId } from "./ui.js";

export const managementActions = {
  catalog: ["Create course"],
  offerings: ["Create offering"],
  lookup: ["Create term", "Assign lecturer to courses"],
};

// These forms describe the current catalog schemas. Saving requires a Manager-protected route.
export async function managementForm(root, action, signal, back) {
  const form = element("form", "panel");
  const grid = element("div", "form-grid");
  const controls = element("div", "actions");
  const save = button("Save", null, true);
  save.disabled = true;
  controls.append(save, button("Back", back));
  const term = action === "Create term";
  form.append(notice(term ? "Saving is unavailable because the API does not support creating terms."
    : "Saving is disabled until the API enforces Manager permissions."), grid, controls);
  form.addEventListener("submit", event => event.preventDefault());
  root.append(form);
  const requiredId = { ...numericId, required: true };
  if (term) {
    grid.append(field("academic_year", "Academic year", { type: "number", min: 1930, max: 2100, required: true }),
      field("semester", "Semester", { options: ["1", "2", "3"] }));
  } else if (action === "Create course") {
    grid.append(field("course_code", "Course code", { maxLength: 10, required: true }),
      field("title", "Course title", { maxLength: 255, required: true }),
      field("department_id", "Department ID", requiredId),
      field("credits", "Credits", { type: "number", min: 0, max: 5, required: true }),
      field("description", "Description", { maxLength: 500 }),
      field("status", "Status", { options: ["Active", "Inactive"] }));
  } else {
    const offering = action === "Create offering";
    const courseField = field("course_id", offering ? "Course" : "Courses", { options: [] });
    const select = courseField.querySelector("select");
    select.multiple = !offering;
    select.disabled = true;
    grid.append(courseField);
    if (offering) grid.append(field("term_id", "Term ID", requiredId), field("status", "Status", { options: ["Open", "Closed"] }));
    else grid.prepend(field("lecturer", "Lecturer full name", { maxLength: 255, required: true }));
    const loading = notice("Loading courses…");
    grid.after(loading);
    try {
      const courses = await api("/courses", { signal });
      for (const course of courses) select.add(new Option(course.course_code + " · " + course.title, course.id));
      if (courses.length) {
        select.disabled = false;
        loading.remove();
      } else loading.textContent = "The catalog is empty.";
    } catch (error) { if (!signal.aborted) loading.replaceWith(notice(error.message, true)); }
  }
}
