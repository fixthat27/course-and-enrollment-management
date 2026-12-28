import { element, notice, weekdays } from "../shared/ui.js";
import { weekLayout } from "./registration-schema.js";

export function timetable(items) {
  if (!items.length) return notice("No confirmed classes yet. Classes appear here once their seats are assigned.");
  const { first, last, days } = weekLayout(items);
  const week = element("div", "week");
  week.style.setProperty("--hours", last - first);
  const axis = element("div", "week-axis");
  axis.setAttribute("aria-hidden", "true");
  for (let hour = first; hour < last; hour++) axis.append(element("span", "", String(hour).padStart(2, "0") + ":00"));
  week.append(axis);
  for (const { number, meetings } of days) {
    const column = element("section", "week-day" + (meetings.length ? "" : " free"));
    const slots = element("div", "week-slots");
    column.append(element("h2", "", weekdays[number - 1]), slots);
    for (const { item, from, length, tone } of meetings) {
      const entry = element("article", "meeting");
      entry.style.setProperty("--from", from);
      entry.style.setProperty("--length", length);
      entry.dataset.tone = tone;
      const top = element("div", "meeting-top");
      top.append(element("strong", "", item.class_code),
        element("span", "", item.start_time.slice(0, 5) + "–" + item.end_time.slice(0, 5)));
      entry.append(top, element("div", "", item.title), element("small", "", item.room + " · " + item.lecturer_name));
      slots.append(entry);
    }
    week.append(column);
  }
  return week;
}
