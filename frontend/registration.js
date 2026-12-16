import { api } from "./api.js";
import { button, element, notice, table } from "./ui.js";

const requests = "/student/class-requests";

// Each list owns one panel. Invalidate pending lookups on navigation or a new search.
export function classActions(root, signal, reload) {
  const panel = element("section", "mt-3");
  root.append(panel);
  let revision = 0;
  let writing = false;

  function clear() {
    revision++;
    panel.replaceChildren();
  }

  async function write(path, method, body, message) {
    if (writing) return;
    writing = true;
    root.inert = true;
    clear();
    panel.append(notice("Saving class registration…"));
    try {
      await api(path, { method, body, signal });
      if (signal.aborted) return;
      await reload();
      panel.replaceChildren(notice(message));
    } catch (error) {
      if (!signal.aborted) panel.replaceChildren(notice(error.message, true));
    } finally {
      writing = false;
      root.inert = false;
    }
  }

  async function browse(row, offset = 0) {
    clear();
    const version = revision;
    panel.append(notice("Loading available classes…"));
    panel.scrollIntoView({ block: "nearest" });
    try {
      const offering = row.offering_id ?? (await api("/courses/classes/" + row.class_id, { signal })).course_offering_id;
      const page = await api("/offerings/" + offering + "/classes", { signal, query: { offset, limit: 20 } });
      if (version !== revision || signal.aborted) return;
      const existing = row.class_request_id ?? row.id;
      const choose = item => {
        if (item.id === row.class_id) return "Current class";
        if (item.status !== "Open") return "Closed";
        if (item.remaining_seats <= 0) return "Full";
        return button(existing ? "Switch" : "Select", () => {
          if (existing) {
            write(requests + "/" + existing, "PATCH", { class_id: item.id }, "Class changed. Lock it to confirm your seat.");
          } else {
            write(requests, "POST", { course_request_id: row.course_request_id, class_id: item.id },
              "Class selected. Lock it to confirm your seat.");
          }
        }, true);
      };
      const heading = element("h2", "h5", "Classes for " + (row.course_code ?? row.class_code));
      panel.replaceChildren(heading, notice("Selecting a class does not reserve a seat."), table([
        ["Class", "class_code"], ["Lecturer", r => r.lecturer_name ?? "Unassigned"],
        ["Day", "day_of_week"], ["Start", "start_time"], ["End", "end_time"], ["Room", "room"],
        ["Enrolled", r => r.enrolled_count + " / " + r.capacity], ["Seats left", "remaining_seats"], ["Action", choose],
      ], page.items));
      const controls = element("div", "actions");
      if (offset) controls.append(button("Previous classes", () => browse(row, offset - page.limit)));
      if (offset + page.limit < page.total) controls.append(button("More classes", () => browse(row, offset + page.limit)));
      controls.append(button("Close", clear));
      panel.append(controls);
      heading.scrollIntoView({ block: "nearest" });
    } catch (error) {
      if (version === revision && !signal.aborted) panel.replaceChildren(notice(error.message, true));
    }
  }

  function render(row) {
    if (row.course_request_status && row.course_request_status !== "Locked") return "Lock the course first";
    const status = row.course_request_status ? row.class_request_status : row.status;
    if (!status) return button("Choose class", () => browse(row));
    if (status !== "Selected") return status;
    const path = requests + "/" + (row.class_request_id ?? row.id);
    const actions = element("div", "actions");
    actions.append(button("Change", () => browse(row)), button("Remove", () => {
      if (confirm("Remove " + row.class_code + " from your selection?")) {
        write(path, "DELETE", undefined, "Selection removed. Choose another class in Course requests.");
      }
    }), button("Lock class", () => {
      if (confirm("Confirm enrollment in " + row.class_code + "? You cannot change or remove it after locking.")) {
        write(path + "/lock", "POST", undefined, "Enrollment confirmed. See History and grades for details.");
      }
    }, true));
    return actions;
  }

  return { render, clear };
}
