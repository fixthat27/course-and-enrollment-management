import { api, choices } from "./api.js";
import { button, card, courseLabel, element, field, localTime, meeting, notice, submitOnce, table, termLabel } from "./ui.js";
import { listView, screens } from "./views.js";

const courses = "/student/course-requests";
const classes = "/student/class-requests";

export async function registrationView(root, key, signal) {
  const info = element("div");
  const body = element("div");
  const feedback = element("div");
  root.append(info, feedback, body);
  let term, expiry, courseRefresh, busy = false;
  const phase = key === "classes" ? "class" : "course";
  const end = () => term[phase + "_reg_end"];
  const available = () => term?.[phase + "_reg_open"] && Date.now() < Date.parse(end());
  signal.addEventListener("abort", () => { clearTimeout(expiry); clearTimeout(courseRefresh); }, { once: true });

  function showWindow() {
    const open = available();
    const label = phase === "course" ? "Course" : "Class";
    const boundary = open ? "open until " + localTime(end()).replace("T", " ") + " (UTC+7)" : "closed";
    info.replaceChildren(notice(termLabel(term) + " · " + label + " registration " + boundary));
    if (!open) {
      for (const control of body.querySelectorAll("[data-write]")) control.disabled = true;
      if (end() && term[phase + "_reg_open"]) {
        term[phase + "_reg_open"] = false;
        expiry = setTimeout(load, 12000);
      }
    } else {
      clearTimeout(expiry);
      expiry = setTimeout(showWindow, Math.min(2147483647, Date.parse(end()) - Date.now() + 10));
    }
  }

  function action(label, path, method, payload, success, enabled = true) {
    const control = button(label, async () => {
      if (busy || !available()) { showWindow(); return; }
      busy = true;
      root.inert = true;
      feedback.replaceChildren(notice("Saving…"));
      try {
        await api(path, { method, body: payload, signal });
        feedback.replaceChildren(notice(success));
        await load();
      } catch (error) {
        if (signal.aborted) return;
        feedback.replaceChildren(notice(error.message, true));
        if (error.status === 409) await load();
      } finally { busy = false; root.inert = false; }
    }, label === "Select");
    control.dataset.write = "";
    control.disabled = !enabled || !available();
    return control;
  }

  async function courseList(rows) {
    const catalog = await api("/courses/offerings", { signal });
    const selected = new Set(rows.map(row => row.offering_id));
    const filters = element("form", "panel filters");
    const result = element("div");
    filters.append(...screens.offerings.filters.map(args => field(...args)), button("Search", null, true));
    const display = items => result.replaceChildren(table([...screens.offerings.columns, ["Registration", row =>
      selected.has(row.id) ? "Requested" : action("Select", courses, "POST", { offering_id: row.id }, "Course selected."),
    ]], items));
    submitOnce(filters, async () => {
      try { display(await api("/courses/offerings", { query: Object.fromEntries(new FormData(filters)), signal })); }
      catch (error) { if (!signal.aborted) result.replaceChildren(notice(error.message, true)); }
    });
    body.append(filters, result);
    display(catalog);
  }

  async function courseRequests(rows, totalCredits) {
    // Original Q07 responses lack credits. Resolve visible catalog entries by unique code.
    const missing = rows.some(r => r.credits == null);
    const catalog = missing ? await api("/courses", { signal }) : [];
    const credits = new Map(catalog.map(c => [c.course_code, c.credits]));
    const credit = row => row.credits ?? credits.get(row.course_code);
    const total = totalCredits ?? (rows.every(r => credit(r) != null) ? rows.reduce((n, r) => n + credit(r), 0) : "—");
    const summary = card(total + " / 25 credits", "Selected and locked courses · " + termLabel(term));
    if (available()) summary.append(notice("Courses are confirmed automatically when registration ends."));
    const selections = element("div");
    selections.append(table([["Course", courseLabel], ["Credits", credit], ["Status", "status"],
      ["Class", "class_code"], ["Action", row => row.status === "Selected"
        ? action("Remove", courses + "/" + row.course_request_id, "DELETE", undefined, "Selection removed.")
        : "Locked"]], rows));
    if (rows.length) filterRequests(selections, "Find a requested course", "tbody tr");
    body.append(summary, selections);
    if (!rows.length) body.append(notice("Select courses in Course offerings."));
  }

  function filterRequests(container, label, selector) {
    const filter = field("request_search", label, { type: "search" });
    const input = filter.querySelector("input");
    filter.classList.add("mb-3");
    input.addEventListener("input", () => {
      const text = input.value.trim().toLocaleLowerCase("vi");
      for (const item of container.querySelectorAll(selector)) {
        item.hidden = !item.textContent.toLocaleLowerCase("vi").includes(text);
      }
    });
    container.prepend(filter);
  }

  function classBox(row, items, occupied) {
    const locked = row.class_request_status === "Locked";
    const chosen = row.class_request_id != null;
    const box = card(courseLabel(row), chosen ? row.class_request_status + " · " + row.class_code : "Choose one class");
    body.append(box);
    const path = classes + "/" + row.class_request_id;
    if (!items.length) box.append(notice("No open classes."));
    const visible = items.some(item => item.id === row.class_id);
    if (chosen && !visible) {
      box.append(notice("Your class is no longer listed. " + row.class_code + " · " + row.class_request_status));
      if (!locked) box.append(action("Remove", path, "DELETE", undefined, "Class selection removed."));
    }
    for (const item of items) {
      const current = row.class_id === item.id;
      const style = current ? (locked ? "confirmed" : "chosen") : chosen ? "muted-choice" : "";
      const line = element("div", "class-line " + style);
      const label = element("div");
      label.append(element("strong", "", item.class_code + (current ? " · " + row.class_request_status : "")),
        element("div", "", [item.lecturer_name, meeting(item), item.room].filter(Boolean).join(" · ")),
        element("small", "", item.enrolled_count + " / " + item.capacity + " enrolled · " + item.remaining_seats + " seats left"));
      const tools = element("div", "d-flex flex-wrap gap-2");
      const conflict = occupied.find(other => other.offering_id !== row.offering_id &&
        other.day_of_week === item.day_of_week && item.start_time < other.end_time && other.start_time < item.end_time);
      const canChoose = !conflict && item.status === "Open" && item.remaining_seats > 0;
      if (locked) {
        if (!current) { line.inert = true; line.setAttribute("aria-disabled", "true"); }
      } else if (current) {
        tools.append(action("Remove", path, "DELETE", undefined, "Class selection removed."));
      } else if (conflict) {
        tools.append(notice("Overlaps " + conflict.class_code));
      } else {
        tools.append(action(!canChoose ? (item.status !== "Open" ? "Closed" : "Full") : chosen ? "Switch" : "Select",
          chosen ? path : classes, chosen ? "PATCH" : "POST",
          chosen ? { class_id: item.id } : { course_request_id: row.course_request_id, class_id: item.id },
          "Class selected. Seats are assigned at the deadline in selection order.", canChoose));
      }
      line.append(label, tools);
      box.append(line);
    }
  }

  async function load() {
    clearTimeout(expiry);
    clearTimeout(courseRefresh);
    info.replaceChildren();
    body.replaceChildren(notice("Loading…"));
    try {
      [term] = await choices("/terms", signal, { is_current: true });
      if (!term) { info.replaceChildren(); body.replaceChildren(notice("No current term. Registration is closed.")); return; }
      body.replaceChildren();
      if (key === "schedule") {
        info.replaceChildren(notice(termLabel(term)));
        listView(body, { path: "/student/schedule", query: { term_id: term.id },
          columns: [["Course", courseLabel], ["Class", "class_code"], ["Schedule", meeting], ["Room", "room"], ["Lecturer", "lecturer_name"]] }, signal);
        return;
      }
      showWindow();
      const query = { term_id: term.id, limit: 100 };
      const first = await api(courses, { signal, query });
      const rows = [...first.items];
      while (rows.length < first.total) {
        const next = await api(courses, { signal, query: { ...query, offset: rows.length } });
        if (!next.items.length) break;
        rows.push(...next.items);
      }
      if (key === "offerings") await courseList(rows);
      else if (key === "courses") await courseRequests(rows, first.term_credits);
      else {
        const locked = rows.filter(row => row.status === "Locked");
        if (rows.length > locked.length) {
          body.append(notice("Courses appear here after automatic confirmation at the course deadline."));
          const delay = Date.parse(term.course_reg_end) - Date.now() + 12000;
          if (delay > 0 && delay < 2147483647) courseRefresh = setTimeout(load, delay);
        } else if (!locked.length) body.append(notice("Select courses in Course offerings first."));
        if (locked.length && available()) body.append(notice("Seats are assigned at the class deadline in selection order. Switching resets your priority."));
        if (locked.length && term.class_reg_end && Date.now() >= Date.parse(term.class_reg_end)) {
          body.append(notice("Only Locked classes are confirmed. Selected classes have no confirmed seat."));
        }
        const groups = await Promise.all(locked.map(row =>
          choices("/offerings/" + row.offering_id + "/classes", signal)));
        const occupied = locked.map((row, i) => row.enrollment_status !== "Dropped" &&
          groups[i].find(item => item.id === row.class_id)).filter(Boolean);
        locked.forEach((row, i) => classBox(row, groups[i], occupied));
        if (locked.length) filterRequests(body, "Find a course, class or lecturer", ".record");
      }
    } catch (error) { if (!signal.aborted) body.replaceChildren(notice(error.message, true)); }
  }
  await load();
}
