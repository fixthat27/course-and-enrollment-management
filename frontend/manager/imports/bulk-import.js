import { importApi } from "./import-api.js";
import { importPanel, previewTable } from "./import-view.js";
import { button, element, notice } from "../../shared/ui.js";
import { readFile } from "./spreadsheet.js";
import { templates, records, rowValues, departmentId, offeringIds, findOffering, lecturerId, RowError } from "./import-schema.js";

// Validate the row before loading its reference data. Class lecturers depend on the matched offering.
export async function payload(key, data, remote) {
  const body = rowValues(key, data);
  if (key === "catalog") {
    body.department_id = departmentId(await remote.departments(), data.department);
  } else if (key === "offerings") {
    Object.assign(body, offeringIds(await remote.courses(), await remote.terms(), data));
  } else {
    const offering = findOffering(await remote.offerings(), data);
    body.offering_id = offering.id;
    body.lecturer_id = lecturerId(await remote.lecturers(offering.course_id), data.lecturer_code);
  }
  return body;
}

export function importForm(root, key, resource, signal, back) {
  const { input, feedback, preview, columns } = importPanel(root, resource, templates[key], back);
  input.addEventListener("change", async () => {
    feedback.replaceChildren();
    preview.replaceChildren();
    const file = input.files[0];
    if (!file) return;
    input.disabled = true;
    feedback.append(notice("Checking rows…"));
    try {
      const rows = records(key, await readFile(file));
      const remote = importApi(signal);
      for (const row of rows) {
        if (signal.aborted) return;
        if (!row.error) {
          try { row.body = await payload(key, row.data, remote); }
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
          try { await saveRows(remote, resource, ready, rows.length - ready.length, signal, summary); }
          finally { input.disabled = false; }
        }, true);
        feedback.append(submit);
      }
      preview.append(previewTable(rows, columns));
    } catch (error) {
      if (!signal.aborted) feedback.replaceChildren(notice(error.message, true));
    } finally { input.disabled = false; }
  });
}

async function saveRows(remote, resource, ready, skipped, signal, summary) {
  let created = 0, failed = 0;
  for (const [index, row] of ready.entries()) {
    if (signal.aborted) return;
    row.result.textContent = "Saving…";
    try {
      await remote.create(resource, row.body);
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
