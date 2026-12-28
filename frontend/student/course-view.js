import { button, courseLabel, element, field, listSort, notice, submitOnce, table } from "../shared/ui.js";
import { screens } from "../shared/views.js";

// search(query) returns the matching offerings. choice(row) returns the cell for one offering.
export function offeringList({ offerings, query, search, choice, signal }) {
  const filters = element("form", "panel filters");
  const result = element("div");
  filters.append(...screens.offerings.filters.map(args => field(...args)), button("Search", null, true));
  for (const [name, value] of Object.entries(query)) filters.elements[name].value = value;
  const display = items => result.replaceChildren(table([...screens.offerings.columns, ["Registration", choice]], items));
  filters.elements.sort.addEventListener("change", () => filters.requestSubmit());
  submitOnce(filters, async () => {
    const values = Object.fromEntries(new FormData(filters));
    filters.inert = true;
    try { display(await search(values)); }
    catch (error) { if (!signal.aborted) result.replaceChildren(notice(error.message, true)); }
    finally { filters.inert = false; }
  });
  display(offerings);
  return [filters, result];
}

export function sortTools(value, changed) {
  const order = field(...listSort);
  const select = order.querySelector("select");
  select.value = value;
  select.addEventListener("change", () => changed(select.value));
  const tools = element("div", "filters panel");
  tools.append(order);
  return tools;
}

function creditSummary(total) {
  const summary = element("div", "credits");
  summary.append(element("strong", "", total + " / 25"), " credits requested");
  if (typeof total !== "number") return summary;
  const meter = element("div", "credit-meter");
  meter.setAttribute("role", "progressbar");
  meter.setAttribute("aria-label", "Credits selected this term");
  meter.setAttribute("aria-valuemin", 0);
  meter.setAttribute("aria-valuemax", 25);
  meter.setAttribute("aria-valuenow", total);
  const fill = element("span");
  fill.style.width = Math.min(100, total * 4) + "%";
  meter.append(fill);
  summary.append(meter);
  return summary;
}

export function requestList({ rows, total, status, setStatus, open, remove }) {
  const toolbar = element("div", "toolbar");
  const chips = element("div", "chips");
  chips.setAttribute("role", "group");
  chips.setAttribute("aria-label", "Filter by status");
  const selections = element("div");
  function filter(value) {
    [...selections.querySelectorAll("tbody tr")].forEach((line, i) =>
      line.hidden = value !== "" && rows[i].status !== value);
    for (const chip of chips.children) chip.setAttribute("aria-pressed", String(chip.value === value));
  }
  for (const [value, label] of [["", "All courses"], ["Selected", "Selected"], ["Locked", "Locked"]]) {
    const matching = value ? rows.filter(row => row.status === value).length : rows.length;
    const chip = button(label + " (" + matching + ")", () => { setStatus(value); filter(value); });
    chip.value = value;
    chips.append(chip);
  }
  toolbar.append(chips, creditSummary(total));
  selections.append(table([["Course", courseLabel], ["Credits", "credits"], ["Status", "status"],
    ["Class", "class_code"], ["Action", row => row.status === "Selected" ? remove(row) : null]], rows));
  filter(status);
  return [toolbar,
    ...(open ? [element("p", "hint", "Courses are confirmed automatically when registration ends.")] : []),
    rows.length ? selections : notice("Select courses in Course offerings.")];
}
