import { api, choices } from "../../shared/api.js";
import { button, element, field, notice, table } from "../../shared/ui.js";
import { readFile } from "./spreadsheet.js";
import { templates, records, payload, RowError } from "./import-schema.js";

export function importForm(root, key, resource, signal, back) {
  const { required, optional, help } = templates[key];
  const columns = [...required, ...optional];
  const panel = element("div", "panel p-3 mb-3");
  const link = element("a", "btn btn-outline-secondary", "Download CSV template");
  link.download = resource + ".csv";
  link.href = "data:text/csv;charset=utf-8," + encodeURIComponent("\uFEFF" + columns.join(",") + "\r\n");
  const picker = field("spreadsheet", "Excel (.xlsx) or CSV (.csv)", { type: "file", accept: ".xlsx,.csv" });
  const input = picker.querySelector("input");
  const feedback = element("div");
  const preview = element("div");
  const actions = element("div", "d-flex flex-wrap gap-2 mt-3");
  actions.append(button("Back to list", () => back()), link);
  panel.append(element("p", "", help), element("p", "small", "Required columns: " + required.join(", ")),
    element("p", "small", "First sheet only · Plain values · UTF-8 CSV · 2 MB · Up to 500 rows. Format codes as text to preserve leading zeros."),
    picker, actions);
  root.append(panel, feedback, preview);
  input.addEventListener("change", async () => {
    feedback.replaceChildren();
    preview.replaceChildren();
    const file = input.files[0];
    if (!file) return;
    input.disabled = true;
    feedback.append(notice("Checking rows…"));
    try {
      const rows = records(key, await readFile(file));
      const cache = new Map();
      async function lookup(path, filters) {
        if (!cache.has(path)) cache.set(path, await choices(path, signal, filters));
        return cache.get(path);
      }
      for (const row of rows) {
        if (signal.aborted) return;
        if (!row.error) {
          try { row.body = await payload(key, row.data, lookup); }
          catch (error) {
            if (!(error instanceof RowError)) throw error;
            row.error = error.message;
          }
        }
        row.result = element("span", row.error ? "text-danger" : "", row.error || "Ready");
      }
      const ready = rows.filter(r => r.body);
      const summary = notice(ready.length + " ready · " + (rows.length - ready.length) +
        " skipped. Each row is saved separately. Leaving stops remaining requests. Check the list before retrying.");
      feedback.replaceChildren(summary);
      if (ready.length) {
        const submit = button("Create " + ready.length + (ready.length === 1 ? " record" : " records"), async () => {
          submit.remove();
          input.disabled = true;
          try { await saveRows(resource, ready, rows.length - ready.length, signal, summary); }
          finally { input.disabled = false; }
        }, true);
        feedback.append(submit);
      }
      preview.append(table([["Row", "number"], ["Result", "result"],
        ...columns.map(name => [name.replaceAll("_", " "), row => row.data[name]])], rows));
    } catch (error) {
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { input.disabled = false; }
  });
}

async function saveRows(resource, ready, skipped, signal, summary) {
  let created = 0, failed = 0;
  for (const [index, row] of ready.entries()) {
    if (signal.aborted) return;
    row.result.textContent = "Saving…";
    try {
      await api("/manager/" + resource, { method: "POST", body: row.body, signal });
      row.result.textContent = "Created";
      row.result.className = "text-success";
      created++;
    } catch (error) {
      if (signal.aborted) return;
      row.result.textContent = error.message;
      row.result.className = "text-danger";
      if (!error.status || error.status >= 500 || [401, 403, 429].includes(error.status)) {
        summary.textContent = "Stopped at row " + row.number + ". " + created + " confirmed. Check the list before retrying.";
        for (const other of ready.slice(index + 1)) other.result.textContent = "Not sent";
        return;
      }
      failed++;
    }
    summary.textContent = created + " created · " + failed + " failed · " + skipped
      + " skipped · " + (ready.length - created - failed) + " remaining";
  }
}
