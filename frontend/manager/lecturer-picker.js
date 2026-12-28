import { notice } from "../shared/ui.js";
import { lecturerClash, lecturerLabel } from "./management-schema.js";
import { selectOptions } from "./management-view.js";

// Offers the eligible lecturers of the chosen offering and disables those who teach at the same time.
export async function lecturerPicker({ form, feedback, save }, row, offerings, assigning, remote, signal) {
  const { offering_id: offering, lecturer_id: lecturer } = form.elements;
  let version = 0;
  let timetable = [];

  function availability() {
    const { day_of_week: day, start_time: start, end_time: end } = form.elements;
    const slot = assigning ? { day: row.day_of_week, start: row.start_time, end: row.end_time }
      : { day: Number(day.value), start: start.value, end: end.value };
    for (const option of lecturer.options) {
      if (!option.value) continue;
      const clash = lecturerClash(timetable, Number(option.value), { classId: row.id, ...slot });
      option.dataset.name ??= option.text;
      option.disabled = !!clash;
      option.text = option.dataset.name + (clash ? " · Busy (" + clash.class_code + ")" : "");
      if (clash && option.selected) lecturer.value = "";
    }
    const eligible = [...lecturer.options].filter(o => o.value);
    const busy = eligible.length > 0 && eligible.every(o => o.disabled);
    save.disabled = !eligible.length || busy || row.enrolled_count > 0;
    if (eligible.length) feedback.replaceChildren(...(busy ? [notice("All eligible lecturers are teaching at this time.", true)] : []));
  }

  async function refresh() {
    const current = ++version;
    const parent = offerings.find(o => o.id === Number(offering.value));
    save.disabled = true;
    lecturer.replaceChildren(new Option("Select an offering first", ""));
    feedback.replaceChildren();
    if (!parent) return;
    try {
      const [people, classes] = await Promise.all([remote.participants(parent.course_id), remote.termClasses(parent.term)]);
      if (version !== current || signal.aborted) return;
      const options = people.filter(p => p.eligible).map(p => [p.lecturer_id, lecturerLabel(p)]);
      selectOptions(lecturer, options, row.lecturer_id, "Choose a lecturer");
      timetable = classes.filter(item => item.term === parent.term);
      availability();
      if (!options.length) feedback.append(notice("Open Course catalog → Lecturers to add an active participant."));
    } catch (error) {
      if (version === current && !signal.aborted) feedback.append(notice(error.message, true));
    }
  }

  form.addEventListener("change", event => {
    if (["day_of_week", "start_time", "end_time"].includes(event.target.name)) availability();
  });
  offering.addEventListener("change", refresh);
  await refresh();
}
