import { badge, button, count, displayTime, element, notice, termLabel } from "../shared/ui.js";
import { classScreen } from "./class-view.js";
import { offeringList, requestList, sortTools } from "./course-view.js";
import { registrationApi } from "./registration-api.js";
import { creditTotal, isOpen, sortClasses, windowText, withCredits } from "./registration-schema.js";
import { timetable } from "./schedule-view.js";

// Loads each registration screen, runs its write actions and reloads it at the deadline.
export async function registrationView(root, key, signal, { head, sidebar }) {
  const remote = registrationApi(signal);
  const phase = key === "classes" ? "class" : "course";
  const info = element("div", key === "classes" ? "window-line" : "");
  const feedback = element("div", "feedback");
  let body = element("div");
  body.append(notice("Loading…"));
  root.append(info, feedback, body);
  if (key === "classes") {
    info.setAttribute("role", "status");
    head.append(info);
  }
  // Kept across reloads, so a selection does not reset the user's search.
  const state = { sort: "department", offerings: {}, search: "", status: "", viewed: undefined };
  let term, expiry, courseRefresh, busy = false;
  let queue = Promise.resolve();
  const load = () => queue = queue.then(refresh);
  const available = () => isOpen(term, phase);
  signal.addEventListener("abort", () => { clearTimeout(expiry); clearTimeout(courseRefresh); }, { once: true });

  function showWindow() {
    const open = available();
    const end = term[phase + "_reg_end"];
    if (phase === "class") {
      info.replaceChildren(element("span", "", termLabel(term)),
        badge(open ? "Open" : "Closed", open ? "good" : "neutral"), element("strong", "", windowText(term, phase)));
    } else info.replaceChildren(notice(termLabel(term) + " · Course registration " + windowText(term, phase)));
    if (!open) {
      for (const control of body.querySelectorAll("[data-write]")) control.disabled = true;
      if (end && term[phase + "_reg_open"]) {
        term[phase + "_reg_open"] = false;
        expiry = setTimeout(load, 12000);
      }
    } else {
      clearTimeout(expiry);
      expiry = setTimeout(showWindow, Math.min(2147483647, Date.parse(end) - Date.now() + 10));
    }
  }

  function action(label, send, success) {
    const control = button(label, async () => {
      if (busy || !available()) { showWindow(); return; }
      busy = true;
      root.inert = true;
      feedback.replaceChildren(notice("Saving…"));
      try {
        await send();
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
    control.disabled = !available();
    return control;
  }

  async function showSchedule() {
    const items = await remote.schedule(term.id);
    info.replaceChildren(element("p", "hint", termLabel(term) + " · " + count(items.length, "class")));
    body.append(timetable(items));
  }

  async function showOfferings(rows) {
    const requested = new Set(rows.map(row => row.offering_id));
    body.append(...offeringList({
      offerings: await remote.offerings(state.offerings), query: state.offerings, signal,
      search: query => remote.offerings(state.offerings = query),
      choice: row => requested.has(row.id) ? "Requested"
        : action("Select", () => remote.selectCourse(row.id), "Course selected."),
    }));
  }

  async function showCourses(rows, credits) {
    if (rows.length) body.append(sortTools(state.sort, sort => { state.sort = sort; load(); }));
    if (rows.some(row => row.credits == null)) rows = withCredits(rows, await remote.courseCredits());
    body.append(...requestList({
      rows, total: creditTotal(rows, credits), open: available(),
      status: state.status, setStatus: status => { state.status = status; },
      remove: row => action("Remove", () => remote.removeCourse(row.course_request_id), "Selection removed."),
    }));
  }

  async function showClasses(rows, credits) {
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
    const groups = (await Promise.all(locked.map(row => remote.classes(row.offering_id))))
      .map(items => sortClasses(items, state.sort));
    if (signal.aborted) return;
    body.append(...classScreen({
      rows: locked, groups, credits, state, sidebar,
      actions: {
        open: available,
        select: (row, item, label) => action(label, () => remote.selectClass(row, item.id),
          item.class_code + " selected. Seats are assigned at the deadline in selection order."),
        remove: row => action("Remove", () => remote.removeClass(row), "Class selection removed."),
      },
      async resort(sort) {
        state.sort = sort;
        await load();
        body.querySelector('[name="sort"]')?.focus();
      },
    }));
    if (pending) body.append(element("p", "hint", count(pending, "more course") +
      (pending === 1 ? " appears" : " appear") + " here after confirmation at the course deadline."));
  }

  async function refresh() {
    clearTimeout(expiry);
    clearTimeout(courseRefresh);
    // Build the new content off screen. The current list stays in place until it is ready.
    const shown = body;
    body = element("div");
    try {
      term = await remote.currentTerm();
      if (!term) {
        info.replaceChildren();
        body.replaceChildren(notice("No current term. Registration is closed."));
        if (key === "classes") sidebar.replaceChildren(element("p", "sidebar-note", "No current term"));
        return;
      }
      if (key === "schedule") {
        await showSchedule();
        return;
      }
      showWindow();
      const { rows, credits } = await remote.courseRequests(term.id, state.sort);
      if (key === "offerings") await showOfferings(rows);
      else if (key === "courses") await showCourses(rows, credits);
      else await showClasses(rows, credits);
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
