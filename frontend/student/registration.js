import { api, choices } from "../shared/api.js";
import { badge, button, count, courseLabel, displayTime, element, field, listSort, meeting, notice, searchText, submitOnce, table, termLabel, weekdays } from "../shared/ui.js";
import { coursePicker } from "./sidebar.js";
import { screens } from "../shared/views.js";

const courses = "/student/course-requests";
const classes = "/student/class-requests";

export async function registrationView(root, key, signal, { head, sidebar }) {
  const info = element("div", key === "classes" ? "window-line" : "");
  const feedback = element("div", "feedback");
  let body = element("div");
  body.append(notice("Loading…"));
  root.append(info, feedback, body);
  if (key === "classes") {
    info.setAttribute("role", "status");
    head.append(info);
  }
  let viewed, term, expiry, courseRefresh, busy = false;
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
    if (phase === "class") {
      const start = term.class_reg_start;
      const boundary = !end() ? "No registration period is set"
        : (open ? "Closes " : Date.now() < Date.parse(start) ? "Opens " : "Closed on ")
          + displayTime(!open && Date.now() < Date.parse(start) ? start : end()) + " (Vietnam time)";
      info.replaceChildren(element("span", "", termLabel(term)),
        badge(open ? "Open" : "Closed", open ? "good" : "neutral"), element("strong", "", boundary));
    } else {
      const boundary = open ? "open until " + displayTime(end()) + " (UTC+7)" : "closed";
      info.replaceChildren(notice(termLabel(term) + " · Course registration " + boundary));
    }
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

  function classTable(row, items, occupied) {
    const locked = row.class_request_status === "Locked";
    const chosen = row.class_request_id != null;
    const path = classes + "/" + row.class_request_id;
    const stack = (main, detail) => {
      const cell = element("div");
      cell.append(main, element("small", "", detail));
      return cell;
    };
    const choice = item => {
      if (row.class_id === item.id) {
        const remove = action("Remove", path, "DELETE", undefined, "Class selection removed.");
        remove.setAttribute("aria-label", "Remove " + item.class_code);
        return remove;
      }
      const conflict = occupied.find(other => other.offering_id !== row.offering_id &&
        other.day_of_week === item.day_of_week && item.start_time < other.end_time && other.start_time < item.end_time);
      const reasons = [conflict && "Overlaps " + conflict.class_code + ", " + meeting(conflict),
        item.status !== "Open" && "Class is closed", item.remaining_seats <= 0 && "Class is full"].filter(Boolean);
      if (reasons.length) return stack(element("span", "unavailable", "Not available"), reasons.join(". "));
      const select = action(chosen ? "Switch" : "Select", chosen ? path : classes, chosen ? "PATCH" : "POST",
        chosen ? { class_id: item.id } : { course_request_id: row.course_request_id, class_id: item.id },
        item.class_code + " selected. Seats are assigned at the deadline in selection order.");
      select.setAttribute("aria-label", (chosen ? "Switch to " : "Select ") + item.class_code);
      return chosen ? stack(select, "Resets your priority") : select;
    };
    const columns = [
      ["Class code", item => {
        const cell = element("div", "class-code", item.class_code);
        if (row.class_id === item.id) cell.append(badge(row.class_request_status));
        return cell;
      }],
      ["Schedule", item => element("strong", "", meeting(item))],
      ["Room and lecturer", item => stack(item.room ?? "No room yet", item.lecturer_name ?? "No lecturer yet")],
      ["Seats left", item => stack(element("strong", item.remaining_seats > 0 ? "seats-open" : "",
        item.remaining_seats > 0 ? item.remaining_seats + " left" : "Full"),
      item.enrolled_count + " of " + item.capacity + " taken")],
    ];
    if (!locked) columns.push(["Action", choice]);
    const list = table(columns, items);
    list.classList.add("class-table");
    list.setAttribute("aria-label", "Classes for " + courseLabel(row));
    items.forEach((item, i) => {
      if (row.class_id === item.id) list.querySelector("tbody").rows[i].className = locked ? "confirmed" : "chosen";
    });
    return list;
  }

  function classPanel(row, items, hits, occupied, showAll) {
    const locked = row.class_request_status === "Locked";
    const chosen = row.class_request_id != null;
    const panel = element("section", "class-panel");
    const title = element("h2", "", courseLabel(row));
    if (chosen) title.append(" ", badge(row.class_request_status));
    const rule = " Seats are assigned automatically at the deadline, in selection order.";
    const state = locked ? "Your seat in " + row.class_code + " is confirmed. It can no longer be changed."
      : chosen ? row.class_code + (available() ? " is waiting for the deadline and has no seat yet." + rule : " is selected but has no confirmed seat.")
      : available() ? "No class chosen yet. Choosing a class does not hold a seat." + rule : "No class chosen.";
    panel.append(title, element("p", "class-state", state));
    if (chosen && !items.some(item => item.id === row.class_id)) {
      const missing = notice(row.class_code + " is not in this list because it is no longer open. ");
      if (!locked) missing.append(action("Remove", classes + "/" + row.class_request_id, "DELETE", undefined, "Class selection removed."));
      panel.append(missing);
    }
    if (hits.length < items.length) {
      const partial = element("p", "matches", "Showing " + hits.length + " of " + count(items.length, "class") + ". ");
      partial.setAttribute("role", "status");
      partial.append(button("Show all classes", showAll));
      panel.append(partial);
    }
    if (hits.length) panel.append(classTable(row, hits, occupied));
    else if (!items.length) panel.append(notice("This course has no open classes right now."));
    return panel;
  }

  // One course at a time. The sidebar switches courses, and small screens use the Course list instead.
  function classScreen(rows, groups, credits) {
    const occupied = rows.map((row, i) => row.enrollment_status !== "Dropped" &&
      groups[i].find(item => item.id === row.class_id)).filter(Boolean);
    const stages = [["No class chosen", row => row.class_request_id == null],
      ["Selected, no seat yet", row => row.class_request_status === "Selected"],
      ["Locked, seat confirmed", row => row.class_request_status === "Locked"]];
    const tools = element("div", "class-tools");
    const course = field("course", "Course", { options: [""] });
    const search = field("request_search", "Find a course, class or lecturer", { type: "search", value: requestSearch });
    const order = field(...listSort);
    const list = element("div");
    const [picker, input, sort] = [course, search, order].map(item => item.querySelector("select, input"));
    course.className = "course-choice";
    // The sort applies to the courses and to the classes inside each course.
    sort.value = requestSort;
    sort.addEventListener("change", async () => {
      requestSort = sort.value;
      await load();
      body.querySelector('[name="sort"]')?.focus();
    });
    const clear = () => { input.value = requestSearch = ""; draw(); input.focus(); };
    const choose = id => {
      viewed = id;
      draw();
      if (list.getBoundingClientRect().top < 0) list.scrollIntoView();
    };
    function draw() {
      const text = searchText(requestSearch);
      const has = value => searchText(value).includes(text);
      const found = stages.map(([heading, belongs]) => [heading, rows.flatMap((row, i) => {
        if (!belongs(row)) return [];
        const whole = has(courseLabel(row));
        const hits = whole ? groups[i] : groups[i].filter(item => [item.class_code, item.lecturer_name, item.room].some(has));
        return whole || hits.length || (row.class_code && has(row.class_code)) ? [{ row, items: groups[i], hits }] : [];
      })]);
      const matches = found.flatMap(([, entries]) => entries);
      const current = matches.find(entry => entry.row.course_request_id === viewed) ?? matches[0];
      viewed = current?.row.course_request_id ?? viewed;
      const options = found.map(([heading, entries]) => [heading, entries.map(({ row, items }) => {
        const own = items.find(item => item.id === row.class_id);
        return { id: row.course_request_id, code: row.course_code, title: row.title,
          detail: row.class_code && row.class_code + (own ? ", " + meeting(own) : "") };
      })]);
      coursePicker(sidebar, options, credits, current?.row.course_request_id, choose);
      picker.replaceChildren(...options.filter(([, items]) => items.length).map(([heading, items]) => {
        const group = element("optgroup");
        group.label = heading;
        group.append(...items.map(item => new Option(item.code + " · " + item.title, item.id)));
        return group;
      }));
      picker.disabled = !current;
      if (current) {
        picker.value = current.row.course_request_id;
        list.replaceChildren(classPanel(current.row, current.items, current.hits, occupied, clear));
      } else list.replaceChildren(notice("No course, class or lecturer matches “" + requestSearch.trim() + "”."), button("Clear search", clear));
    }
    picker.addEventListener("change", () => choose(Number(picker.value)));
    input.addEventListener("input", () => { requestSearch = input.value; draw(); });
    tools.append(course, search, order);
    body.append(tools, list);
    draw();
  }

  async function refresh() {
    clearTimeout(expiry);
    clearTimeout(courseRefresh);
    // Build the new content off screen. The current list stays in place until it is ready.
    const shown = body;
    body = element("div");
    try {
      [term] = await choices("/terms", signal, { is_current: true });
      if (!term) {
        info.replaceChildren();
        body.replaceChildren(notice("No current term. Registration is closed."));
        if (key === "classes") sidebar.replaceChildren(element("p", "sidebar-note", "No current term"));
        return;
      }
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
      if (key === "courses" && rows.length) {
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
        const pending = rows.length - locked.length;
        if (pending) {
          const delay = Date.parse(term.course_reg_end) - Date.now() + 12000;
          if (delay > 0 && delay < 2147483647) courseRefresh = setTimeout(load, delay);
        }
        if (!locked.length) {
          sidebar.replaceChildren(element("p", "sidebar-note", "No courses ready for class selection"));
          const next = element("a", "", pending ? "View your course requests" : "Browse course offerings");
          next.href = pending ? "#courses" : "#offerings";
          body.append(notice(pending ? "Your courses appear here once they are confirmed at the course deadline"
            + (term.course_reg_end ? ", " + displayTime(term.course_reg_end) + " (Vietnam time)." : ".")
            : "You have no courses this term. Select a course first."), next);
          return;
        }
        const groups = await Promise.all(locked.map(row =>
          choices("/offerings/" + row.offering_id + "/classes", signal)));
        // Each group belongs to one course. Keep timetable order for department ties.
        if (requestSort !== "department") {
          const field = requestSort === "name" ? "lecturer_name" : "class_code";
          const collator = new Intl.Collator("vi");
          for (const items of groups) items.sort((a, b) => collator.compare(a[field], b[field]));
        }
        if (signal.aborted) return;
        classScreen(locked, groups, first.term_credits);
        if (pending) body.append(element("p", "hint", count(pending, "more course") +
          (pending === 1 ? " appears" : " appear") + " here after confirmation at the course deadline."));
      }
    } catch (error) {
      if (signal.aborted) return;
      body.replaceChildren(notice(error.message, true));
      if (key === "classes") {
        body.append(button("Try again", load));
        sidebar.replaceChildren(element("p", "sidebar-note", "Courses are unavailable right now."));
      }
    } finally { shown.replaceWith(body); }
  }
  await load();
}
