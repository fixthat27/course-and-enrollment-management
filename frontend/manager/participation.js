import { accountBadge, button, courseLabel, element, field, listSort, notice, submitOnce, table } from "../shared/ui.js";
import { lecturerLabel } from "./management-schema.js";
import { selectOptions } from "./management-view.js";

// Lists who may teach a course and lets the Manager add or remove them.
export async function participation(root, course, remote, signal, back, sort = "department") {
  const participants = await remote.participants(course.id, { sort });
  const lecturers = await remote.activeLecturers(sort);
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

  async function reload(change, nextSort = sort) {
    root.inert = true;
    try {
      await change?.();
      if (!signal.aborted) await participation(root, course, remote, signal, back, nextSort);
    } catch (error) {
      select.value = sort;
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { root.inert = false; }
  }
  select.addEventListener("change", () => reload(null, select.value));
  form.append(list, save, order, button("Back", () => back()));
  submitOnce(form, () => reload(() => remote.addParticipant(course.id, Number(form.elements.lecturer_id.value))));
  root.replaceChildren(element("h2", "h5 mb-3", courseLabel(course)), form, feedback,
    table([["Code", "lecturer_code"], ["Lecturer", "full_name"], ["Status", r => accountBadge(r.account_status)],
      ["Eligible", r => r.eligible ? "Yes" : "No"], ["Action", r => button("Remove", () => {
        if (confirm("Remove " + r.full_name + " from this course?")) reload(() => remote.removeParticipant(course.id, r.lecturer_id));
      })]], participants));
}
