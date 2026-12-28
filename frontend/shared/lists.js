import { listApi } from "./list-api.js";
import { contacts, managerCourses, managerOfferings, renderList, screens } from "./views.js";
import { button, disclosure, element, field, listSort, notice, statuses, submitOnce } from "./ui.js";

function lecturerButton(row, signal, panel) {
  return button("Lecturers", async () => {
    const box = element("div");
    panel.replaceChildren(box);
    const order = field(...listSort);
    const select = order.querySelector("select");
    const results = element("div");
    box.append(element("h2", "h5", row.title), order, results, button("Close", () => panel.replaceChildren()));
    box.scrollIntoView({ block: "nearest" });
    async function loadLecturers() {
      select.disabled = true;
      results.replaceChildren(notice("Loading lecturers…"));
      try {
        const rows = await listApi(signal).lecturers(row.id, select.value);
        results.replaceChildren(...contacts(rows));
        if (!rows.length) results.append(notice("No eligible lecturers."));
      } catch (error) { if (!signal.aborted) results.replaceChildren(notice(error.message, true)); }
      finally { select.disabled = false; }
    }
    select.addEventListener("change", loadLecturers);
    await loadLecturers();
  });
}

export function listView(root, screen, signal, editUser, management) {
  let spec = screen;
  if (management && screen === screens.catalog) spec = managerCourses;
  if (management && screen === screens.offerings) spec = managerOfferings;
  const form = element("form", "filters panel");
  const results = element("div");
  const detail = element("div", "mb-3");
  const filters = spec.filters ?? [];
  const limit = 20;
  let query = {};
  let loading = false;
  if (filters.length) {
    form.append(...filters.map(args => field(...args)), button("Search", null, true));
    form.elements.sort?.addEventListener("change", () => form.requestSubmit());
    root.append(form);
  }
  root.append(results, detail);
  const columns = [...(spec.columns ?? [])];
  if (management) columns.push(["Actions", management]);
  else if (editUser && spec.source === screens.users.source) columns.push(["Actions", r => button("Edit", () => editUser(r.id))]);
  else if (screen === screens.catalog) columns.push(["Teaching", r => lecturerButton(r, signal, detail)]);

  async function load(offset = 0) {
    if (loading) return;
    loading = true;
    form.inert = true;
    detail.replaceChildren();
    results.replaceChildren(notice("Loading records…"));
    try {
      const params = { ...query, ...spec.query };
      if (!spec.array) Object.assign(params, { offset, limit });
      const data = spec.load ? await spec.load(params) : await listApi(signal).rows(spec.source, params);
      const rows = spec.array ? data : data.items;
      renderList(results, spec, columns, rows, data.total, offset, limit, load);
    } catch (error) { if (!signal.aborted) results.replaceChildren(notice(error.message, true)); }
    finally { loading = false; form.inert = false; }
  }
  if (filters.length) submitOnce(form, async () => {
    if (loading) return;
    query = Object.fromEntries(new FormData(form));
    await load();
  });
  load();
}

export function archiveView(root, signal, editUser) {
  for (const [title, spec, query] of [
    ["Inactive, locked and suspended accounts", { ...screens.users,
      filters: [...screens.users.filters, ["status", "Status", { options: ["", ...statuses.slice(1)] }]] }, { archive: true }], ["Inactive courses", managerCourses, { inactive_only: true }],
    ["Past or unavailable offerings", managerOfferings, { archive: true }], ["Past or unavailable classes", screens.sections, { archive: true }],
    ["Previous terms", screens.terms, { archive: true }],
  ]) {
    const box = disclosure(title);
    const body = element("div", "mt-3");
    box.append(body);
    box.addEventListener("toggle", () => {
      if (box.open && !body.childElementCount) listView(body, { ...spec, query }, signal, editUser);
    });
    root.append(box);
  }
}
