import { api, choices } from "./api.js";
import { badge, button, card, count, courseLabel, displayTime, element, field, listSort, meeting, notice, submitOnce, table, termLabel, weekdays } from "./ui.js";
import { screens } from "./views.js";

const courses = "/student/course-requests";
const classes = "/student/class-requests";

export async function registrationView(root, key, signal) {
  const info = element("div");
  const feedback = element("div", "feedback");
  let body = element("div");
  body.append(notice("Loading…"));
  root.append(info, feedback, body);
  let term, expiry, courseRefresh, busy = false;
  // Kept across reloads, so a selection does not reset the user's search.
  let requestSort = "department", offeringQuery = {}, requestSearch = "", requestStatus = "";
  let queue = Promise.resolve();
  const load = () => queue = queue.then(refresh);
  const phase = key === "classes" ? "class" : "course";
  const end = () => term[phase + "_reg_end"];
  const available = () => term?.[phase + "_reg_open"] && Date.now() < Date.parse(end());
  signal.addEventListener("abort", () => { clearTimeout(expiry); clearTimeout(courseRefresh); }, { once: true });

  function showWindow() {
    const open = available();
    const label = phase === "course" ? "Course" : "Class";
    const boundary = open ? "open until " + displayTime(end()) + " (UTC+7)" : "closed";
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
        window.dispatchEvent(new Event("registration-changed"));
        await load();
        const saved = notice(success);
        feedback.replaceChildren(saved);
        setTimeout(() => saved.remove(), 6000);
      } catch (error) {
        if (signal.aborted) return;
        feedback.replaceChildren(notice(error.message, true));
        if (error.status === 409) await load();
      } finally {
        busy = false;
        root.inert = false;
        // The pressed button was replaced. Keep keyboard users inside the page.
        if (!signal.aborted) root.parentElement.focus({ preventScroll: true });
      }
    });
    control.dataset.write = "";
    control.disabled = !enabled || !available();
    return control;
  }

  async function courseList(rows) {
    const catalog = await api("/courses/offerings", { query: offeringQuery, signal });
    const selected = new Set(rows.map(row => row.offering_id));
    const filters = element("form", "panel filters");
    const result = element("div");
    filters.append(...screens.offerings.filters.map(args => field(...args)), button("Search", null, true));
    for (const [name, value] of Object.entries(offeringQuery)) filters.elements[name].value = value;
    const display = items => result.replaceChildren(table([...screens.offerings.columns, ["Registration", row =>
      selected.has(row.id) ? "Requested" : action("Select", courses, "POST", { offering_id: row.id }, "Course selected."),
    ]], items));
    filters.elements.sort.addEventListener("change", () => filters.requestSubmit());
    submitOnce(filters, async () => {
      offeringQuery = Object.fromEntries(new FormData(filters));
      filters.inert = true;
      try { display(await api("/courses/offerings", { query: offeringQuery, signal })); }
      catch (error) { if (!signal.aborted) result.replaceChildren(notice(error.message, true)); }
      finally { filters.inert = false; }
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
    const summary = element("div", "credits");
    summary.append(element("strong", "", total + " / 25"), " credits requested");
    if (typeof total === "number") {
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
    }
    const toolbar = element("div", "toolbar");
    const chips = element("div", "chips");
    chips.setAttribute("role", "group");
    chips.setAttribute("aria-label", "Filter by status");
    const selections = element("div");
    const filter = () => {
      [...selections.querySelectorAll("tbody tr")].forEach((line, i) =>
        line.hidden = requestStatus !== "" && rows[i].status !== requestStatus);
      for (const chip of chips.children) chip.setAttribute("aria-pressed", String(chip.value === requestStatus));
    };
    for (const [value, label] of [["", "All courses"], ["Selected", "Selected"], ["Locked", "Locked"]]) {
      const total = value ? rows.filter(row => row.status === value).length : rows.length;
      const chip = button(label + " (" + total + ")", () => { requestStatus = value; filter(); });
      chip.value = value;
      chips.append(chip);
    }
    toolbar.append(chips, summary);
    selections.append(table([["Course", courseLabel], ["Credits", credit], ["Status", "status"],
      ["Class", "class_code"], ["Action", row => row.status === "Selected"
        ? action("Remove", courses + "/" + row.course_request_id, "DELETE", undefined, "Selection removed.")
        : null]], rows));
    filter();
    body.append(toolbar);
    if (available()) body.append(element("p", "hint", "Courses are confirmed automatically when registration ends."));
    body.append(rows.length ? selections : notice("Select courses in Course offerings."));
  }

  function filterRequests(container, label, selector) {
    const filter = field("request_search", label, { type: "search" });
    const input = filter.querySelector("input");
    filter.classList.add("mb-3");
    const apply = () => {
      requestSearch = input.value;
      const text = input.value.trim().toLocaleLowerCase("vi");
      for (const item of container.querySelectorAll(selector)) {
        item.hidden = !item.textContent.toLocaleLowerCase("vi").includes(text);
      }
    };
    input.value = requestSearch;
    input.addEventListener("input", apply);
    apply();
    container.prepend(filter);
  }

  function timetable(items) {
    if (!items.length) {
      body.append(notice("No confirmed classes yet. Classes appear here once their seats are assigned."));
      return;
    }
    const hours = time => Number(time.slice(0, 2)) + Number(time.slice(3, 5)) / 60;
    const first = Math.floor(Math.min(...items.map(item => hours(item.start_time))));
    const last = Math.max(first + 5, Math.ceil(Math.max(...items.map(item => hours(item.end_time)))));
    const codes = [...new Set(items.map(item => item.course_code))];
    const week = element("div", "week");
    week.style.setProperty("--hours", last - first);
    const axis = element("div", "week-axis");
    axis.setAttribute("aria-hidden", "true");
    for (let hour = first; hour < last; hour++) axis.append(element("span", "", String(hour).padStart(2, "0") + ":00"));
    week.append(axis);
    for (let number = 1; number <= 7; number++) {
      const meetings = items.filter(item => item.day_of_week === number);
      if (number > 5 && !meetings.length) continue;
      const column = element("section", "week-day" + (meetings.length ? "" : " free"));
      const slots = element("div", "week-slots");
      column.append(element("h2", "", weekdays[number - 1]), slots);
      for (const item of meetings) {
        const entry = element("article", "meeting");
        entry.style.setProperty("--from", hours(item.start_time) - first);
        entry.style.setProperty("--length", hours(item.end_time) - hours(item.start_time));
        const top = element("div", "meeting-top");
        top.append(element("strong", "", item.class_code),
          element("span", "", item.start_time.slice(0, 5) + "–" + item.end_time.slice(0, 5)));
        entry.append(top, element("div", "", item.title), element("small", "", item.room + " · " + item.lecturer_name));
        entry.dataset.tone = codes.indexOf(item.course_code) % 5;
        slots.append(entry);
      }
      week.append(column);
    }
    body.append(week);
  }

  function classBox(row, items, occupied) {
    const locked = row.class_request_status === "Locked";
    const chosen = row.class_request_id != null;
    const box = card(courseLabel(row), chosen ? "" : "Choose one class");
    box.classList.add("choice", locked ? "done" : chosen ? "waiting" : "needed");
    if (chosen) box.firstChild.append(" ", badge(row.class_request_status));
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
      label.className = "class-facts";
      const seats = element("div", item.remaining_seats > 0 ? "seats" : "seats full");
      seats.append(element("strong", "", item.remaining_seats > 0 ? count(item.remaining_seats, "seat") + " left" : "Full"),
        element("small", "", item.enrolled_count + " / " + item.capacity + " enrolled"));
      label.append(element("strong", "code", item.class_code + (current ? " · " + row.class_request_status : "")),
        element("div", "", meeting(item)), element("div", "", [item.lecturer_name, item.room].filter(Boolean).join(" · ")), seats);
      const tools = element("div", "row-actions");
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

  async function refresh() {
    clearTimeout(expiry);
    clearTimeout(courseRefresh);
    // Build the new content off screen. The current list stays in place until it is ready.
    const shown = body;
    body = element("div");
    try {
      [term] = await choices("/terms", signal, { is_current: true });
      if (!term) { info.replaceChildren(); body.replaceChildren(notice("No current term. Registration is closed.")); return; }
      if (key === "schedule") {
        const items = await choices("/student/schedule", signal, { term_id: term.id });
        info.replaceChildren(element("p", "hint", termLabel(term) + " · " + count(items.length, "class")));
        timetable(items);
        return;
      }
      showWindow();
      const query = { term_id: term.id, limit: 100, sort: requestSort };
      const first = await api(courses, { signal, query });
      const rows = [...first.items];
      while (rows.length < first.total) {
        const next = await api(courses, { signal, query: { ...query, offset: rows.length } });
        if (!next.items.length) break;
        rows.push(...next.items);
      }
      if (key !== "offerings" && rows.length) {
        const order = field(...listSort);
        const select = order.querySelector("select");
        select.value = requestSort;
        select.addEventListener("change", () => { requestSort = select.value; load(); });
        const tools = element("div", "filters panel");
        tools.append(order);
        body.append(tools);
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
        if (locked.length && available()) body.append(element("p", "hint", "Seats are assigned at the class deadline in selection order. Switching resets your priority."));
        if (locked.length && term.class_reg_end && Date.now() >= Date.parse(term.class_reg_end)) {
          body.append(notice("Only Locked classes are confirmed. Selected classes have no confirmed seat."));
        }
        const groups = await Promise.all(locked.map(row =>
          choices("/offerings/" + row.offering_id + "/classes", signal)));
        // Each group belongs to one course. Keep timetable order for department ties.
        if (requestSort !== "department") {
          const field = requestSort === "name" ? "lecturer_name" : "class_code";
          const collator = new Intl.Collator("vi");
          for (const items of groups) items.sort((a, b) => collator.compare(a[field], b[field]));
        }
        const occupied = locked.map((row, i) => row.enrollment_status !== "Dropped" &&
          groups[i].find(item => item.id === row.class_id)).filter(Boolean);
        locked.forEach((row, i) => classBox(row, groups[i], occupied));
        if (locked.length > 1) filterRequests(body, "Find a course, class or lecturer", ".record");
      }
    } catch (error) { if (!signal.aborted) body.replaceChildren(notice(error.message, true)); }
    finally { shown.replaceWith(body); }
  }
  await load();
}
