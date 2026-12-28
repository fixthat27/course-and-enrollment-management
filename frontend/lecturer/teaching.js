import { api, choices } from "../shared/api.js";
import { teachingLayout, assignmentButton, rosterPanel, gradeRow } from "./teaching-view.js";
import { button, notice, submitOnce } from "../shared/ui.js";

export function lecturerView(root, signal, current) {
  const { filters, list, detail } = teachingLayout(root);
  let revision = 0;
  let selected;
  let sort = filters.elements.sort.value;

  function canLeave() {
    if (detail.querySelector("form[inert]")) return false;
    return !detail.querySelector("[data-dirty]") || confirm("Discard unsaved grades for this class?");
  }

  const grades = {
    save: (id, body) => api("/lecturer/enrollments/" + id + "/grade", { signal, method: "PATCH", body }),
    complete: id => api("/lecturer/enrollments/" + id + "/complete", { signal, method: "POST" }),
  };

  async function showRoster(row, item) {
    if (item !== selected && !canLeave()) return;
    selected?.removeAttribute("aria-current");
    selected = item;
    item.setAttribute("aria-current", "true");
    const version = ++revision;
    const roster = rosterPanel(detail, row);
    try {
      const students = await choices("/lecturer/classes/" + row.id + "/students", signal);
      if (signal.aborted || version !== revision) return;
      roster.replaceChildren(...students.map(student => gradeRow(student, grades)));
      if (!students.length) roster.append(notice("No students in this class."));
    } catch (error) {
      if (signal.aborted || version !== revision) return;
      roster.replaceChildren(notice(error.message, true), button("Retry", () => showRoster(row, item)));
    }
  }

  async function load() {
    if (!canLeave()) {
      filters.elements.sort.value = sort;
      return;
    }
    sort = filters.elements.sort.value;
    const version = ++revision;
    selected = null;
    list.replaceChildren(notice("Loading assigned classes…"));
    detail.replaceChildren();
    try {
      const rows = await choices("/lecturer/classes", signal, { is_current: current, ...Object.fromEntries(new FormData(filters)) });
      if (signal.aborted || version !== revision) return;
      list.replaceChildren();
      if (!rows.length) {
        list.append(notice("No matching assignments."));
        return;
      }
      detail.append(notice("Select a class to view students and enter grades."));
      for (const row of rows) {
        const item = assignmentButton(row);
        item.addEventListener("click", () => {
          if (selected !== item) showRoster(row, item);
        });
        list.append(item);
      }
    } catch (error) {
      if (signal.aborted || version !== revision) return;
      list.replaceChildren(notice(error.message, true), button("Retry", load));
    }
  }

  filters.elements.sort.addEventListener("change", load);
  submitOnce(filters, load);
  load();
}
