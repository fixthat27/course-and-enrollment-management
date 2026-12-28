import test from "node:test";
import assert from "node:assert/strict";
import { creditTotal, findCourses, isOpen, occupiedClasses, sortClasses, unavailableReasons, weekLayout, windowText, withCredits }
  from "../../../frontend/student/registration-schema.js";

const start = "2027-01-01T00:00:00Z", end = "2027-01-02T00:00:00Z";
const term = { class_reg_open: true, class_reg_start: start, class_reg_end: end };
const lesson = { id: 1, offering_id: 1, class_code: "IT-01", lecturer_name: "Đặng Anh", room: "B1", status: "Open",
  remaining_seats: 1, day_of_week: 2, start_time: "07:00:00", end_time: "09:30:00", course_code: "IT" };

test("a window is closed at its exact end", () => {
  assert.equal(isOpen(term, "class", Date.parse(end) - 1), true);
  assert.equal(isOpen(term, "class", Date.parse(end)), false);
  assert.equal(isOpen(undefined, "class"), false);
  assert.match(windowText(term, "class", Date.parse(end)), /^Closed on /);
  assert.match(windowText({ ...term, class_reg_open: false }, "class", Date.parse(start) - 1), /^Opens /);
  assert.equal(windowText({}, "class"), "No registration period is set");
});

test("credit totals prefer the API and never guess", () => {
  const rows = withCredits([{ course_code: "A", credits: 3 }, { course_code: "B" }], new Map([["B", 4]]));
  assert.equal(creditTotal(rows), 7);
  assert.equal(creditTotal(rows, 0), 0);
  assert.equal(creditTotal([{ course_code: "C" }]), "—");
});

test("overlaps ignore the same course and back-to-back classes", () => {
  const other = { ...lesson, id: 2, offering_id: 2, class_code: "EE-01" };
  const row = { offering_id: 1 };
  assert.deepEqual(unavailableReasons(row, lesson, [other]), ["Overlaps EE-01, Tue 07:00–09:30"]);
  assert.deepEqual(unavailableReasons(row, lesson, [{ ...other, offering_id: 1 }]), []);
  assert.deepEqual(unavailableReasons(row, lesson, [{ ...other, start_time: "09:30:00", end_time: "11:00:00" }]), []);
  assert.deepEqual(unavailableReasons(row, { ...lesson, status: "Closed", remaining_seats: 0 }, []),
    ["Class is closed", "Class is full"]);
});

test("dropped enrollments do not occupy the timetable", () => {
  const rows = [{ class_id: 1, enrollment_status: "Dropped" }, { class_id: 1 }, { class_id: null }];
  assert.deepEqual(occupiedClasses(rows, [[lesson], [lesson], [lesson]]), [lesson]);
});

test("search ignores accents and narrows classes unless the course matches", () => {
  const second = { ...lesson, id: 2, class_code: "IT-02", lecturer_name: "Lê Hà" };
  const rows = [{ course_code: "IT", title: "Database", class_request_id: null }];
  const hits = query => findCourses(rows, [[lesson, second]], query)[0][1].map(entry => entry.hits.length);
  assert.deepEqual(hits("dang anh"), [1]);
  assert.deepEqual(hits("database"), [2]);
  assert.deepEqual(hits("nothing"), []);
});

test("sorting classes leaves the loaded list unchanged", () => {
  const items = [{ class_code: "B", lecturer_name: "An" }, { class_code: "A", lecturer_name: "Bình" }];
  assert.deepEqual(sortClasses(items, "code").map(item => item.class_code), ["A", "B"]);
  assert.deepEqual(sortClasses(items, "name").map(item => item.class_code), ["B", "A"]);
  assert.deepEqual(items.map(item => item.class_code), ["B", "A"]);
});

test("the week shows weekdays, plus weekend days that have classes", () => {
  const { first, last, days } = weekLayout([{ ...lesson, day_of_week: 6 }]);
  assert.deepEqual([first, last], [7, 12]);
  assert.deepEqual(days.map(day => day.number), [1, 2, 3, 4, 5, 6]);
  assert.deepEqual([days[5].meetings[0].from, days[5].meetings[0].length], [0, 2.5]);
});
