// DOM text nodes also keep names, titles and API error messages safe to display.
export function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

export function button(text, action, primary = false) {
  const node = element("button", "btn " + (primary ? "btn-primary" : "btn-outline-secondary"), text);
  node.type = action ? "button" : "submit";
  if (action) node.addEventListener("click", action);
  return node;
}

export function field(name, label, { type = "text", options, value, ...attributes } = {}) {
  const wrap = element("div");
  const caption = element("label", "", label);
  const input = element(options ? "select" : "input", options ? "form-select" : "form-control");
  if (options) {
    for (const option of options) input.add(new Option(option || "—", option));
  } else input.type = type;
  input.name = name;
  input.id = "field-" + name;
  input.value = value ?? options?.[0] ?? "";
  for (const [key, val] of Object.entries(attributes)) input[key] = val;
  caption.htmlFor = input.id;
  wrap.append(caption, input);
  return wrap;
}

export const numericId = { type: "number", min: 1, max: 2147483647, step: 1 };
export const termFilter = ["term_id", "Term ID", numericId];
export const roles = ["Student", "Lecturer", "Manager"];
export const statuses = ["Active", "Inactive", "Locked", "Suspended"];

export function notice(text, error = false) {
  const node = element("p", error ? "notice error" : "notice", text);
  node.setAttribute("role", error ? "alert" : "status");
  return node;
}

export function table(columns, rows) {
  if (!rows.length) return notice("No matching records.");
  const wrap = element("div", "table-responsive");
  wrap.tabIndex = 0;
  wrap.setAttribute("role", "region");
  wrap.setAttribute("aria-label", "Search results");
  const grid = element("table", "table");
  const header = grid.createTHead().insertRow();
  for (const [label] of columns) {
    const th = element("th", "", label);
    th.scope = "col";
    header.append(th);
  }
  const body = grid.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const [, key] of columns) {
      const value = typeof key === "function" ? key(row) : row[key];
      tr.insertCell().append(value ?? "—");
    }
  }
  wrap.append(grid);
  return wrap;
}

export function submitOnce(form, handler) {
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (form.hasAttribute("aria-busy")) return;
    const submit = form.querySelector('[type="submit"]');
    form.setAttribute("aria-busy", "true");
    submit.disabled = true;
    try { await handler(); }
    finally {
      form.removeAttribute("aria-busy");
      submit.disabled = false;
    }
  });
}
