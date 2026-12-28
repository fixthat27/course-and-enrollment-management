import { button, element, field, table } from "../../shared/ui.js";

export function importPanel(root, resource, template, back) {
  const { required, optional, help } = template;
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
  return { input, feedback, preview, columns };
}

export function previewTable(rows, columns) {
  return table([["Row", "number"], ["Result", "result"],
    ...columns.map(name => [name.replaceAll("_", " "), row => row.data[name]])], rows);
}
