import { badge, button, count, courseLabel, element, field, listSort, meeting, notice, table } from "../shared/ui.js";
import { findCourses, occupiedClasses, unavailableReasons } from "./registration-schema.js";
import { coursePicker } from "./sidebar.js";

function stack(main, detail) {
  const cell = element("div");
  cell.append(main, element("small", "", detail));
  return cell;
}

function choice(row, item, occupied, actions) {
  if (row.class_id === item.id) {
    const remove = actions.remove(row);
    remove.setAttribute("aria-label", "Remove " + item.class_code);
    return remove;
  }
  const reasons = unavailableReasons(row, item, occupied);
  if (reasons.length) return stack(element("span", "unavailable", "Not available"), reasons.join(". "));
  const chosen = row.class_request_id != null;
  const select = actions.select(row, item, chosen ? "Switch" : "Select");
  select.setAttribute("aria-label", (chosen ? "Switch to " : "Select ") + item.class_code);
  return chosen ? stack(select, "Resets your priority") : select;
}

function classTable(row, items, occupied, actions) {
  const locked = row.class_request_status === "Locked";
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
  if (!locked) columns.push(["Action", item => choice(row, item, occupied, actions)]);
  const list = table(columns, items);
  list.classList.add("class-table");
  list.setAttribute("aria-label", "Classes for " + courseLabel(row));
  items.forEach((item, i) => {
    if (row.class_id === item.id) list.querySelector("tbody").rows[i].className = locked ? "confirmed" : "chosen";
  });
  return list;
}

function requestState(row, open) {
  const rule = " Seats are assigned automatically at the deadline, in selection order.";
  if (row.class_request_status === "Locked") return "Your seat in " + row.class_code + " is confirmed. It can no longer be changed.";
  if (row.class_request_id != null) {
    return row.class_code + (open ? " is waiting for the deadline and has no seat yet." + rule : " is selected but has no confirmed seat.");
  }
  return open ? "No class chosen yet. Choosing a class does not hold a seat." + rule : "No class chosen.";
}

function classPanel({ row, items, hits }, occupied, actions, showAll) {
  const chosen = row.class_request_id != null;
  const panel = element("section", "class-panel");
  const title = element("h2", "", courseLabel(row));
  if (chosen) title.append(" ", badge(row.class_request_status));
  panel.append(title, element("p", "class-state", requestState(row, actions.open())));
  if (chosen && !items.some(item => item.id === row.class_id)) {
    const missing = notice(row.class_code + " is not in this list because it is no longer open. ");
    if (row.class_request_status !== "Locked") missing.append(actions.remove(row));
    panel.append(missing);
  }
  if (hits.length < items.length) {
    const partial = element("p", "matches", "Showing " + hits.length + " of " + count(items.length, "class") + ". ");
    partial.setAttribute("role", "status");
    partial.append(button("Show all classes", showAll));
    panel.append(partial);
  }
  if (hits.length) panel.append(classTable(row, hits, occupied, actions));
  else if (!items.length) panel.append(notice("This course has no open classes right now."));
  return panel;
}

// One course at a time. The sidebar switches courses, and small screens use the Course list instead.
// state outlives this screen, so a reload after a selection keeps the search and the open course.
export function classScreen({ rows, groups, credits, state, sidebar, actions, resort }) {
  const occupied = occupiedClasses(rows, groups);
  const tools = element("div", "class-tools");
  const course = field("course", "Course", { options: [""] });
  const search = field("request_search", "Find a course, class or lecturer", { type: "search", value: state.search });
  const order = field(...listSort);
  const list = element("div");
  const [picker, input, sort] = [course, search, order].map(item => item.querySelector("select, input"));
  course.className = "course-choice";
  // The sort applies to the courses and to the classes inside each course.
  sort.value = state.sort;
  sort.addEventListener("change", () => resort(sort.value));
  const clear = () => { input.value = state.search = ""; draw(); input.focus(); };
  const choose = id => {
    state.viewed = id;
    draw();
    if (list.getBoundingClientRect().top < 0) list.scrollIntoView();
  };
  function draw() {
    const found = findCourses(rows, groups, state.search);
    const matches = found.flatMap(([, entries]) => entries);
    const current = matches.find(entry => entry.row.course_request_id === state.viewed) ?? matches[0];
    state.viewed = current?.row.course_request_id ?? state.viewed;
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
      list.replaceChildren(classPanel(current, occupied, actions, clear));
    } else list.replaceChildren(notice("No course, class or lecturer matches “" + state.search.trim() + "”."), button("Clear search", clear));
  }
  picker.addEventListener("change", () => choose(Number(picker.value)));
  input.addEventListener("input", () => { state.search = input.value; draw(); });
  tools.append(course, search, order);
  draw();
  return [tools, list];
}
