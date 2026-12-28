import test from "node:test";
import assert from "node:assert/strict";
import { formError, formValues, lecturerClash, requestBody, termPassed, termYear }
  from "../../../frontend/manager/management-schema.js";

test("deadlines are read as Vietnam time and blank deadlines close the window", () => {
  assert.deepEqual(formValues([["course_reg_start", "2027-01-02T06:59"], ["class_reg_end", ""], ["semester", "1"]]),
    { course_reg_start: "2027-01-01T23:59:00.000Z", class_reg_end: null, semester: "1" });
});

test("PATCH keeps only edited fields and clears emptied ones", () => {
  const initial = { title: "Lab", description: "Old", credit: "3" };
  assert.deepEqual(requestBody({ title: "Lab", description: " ", credit: "4" }, initial, true), { description: null, credit: 4 });
  assert.deepEqual(requestBody(initial, initial, true), {});
});

test("create converts types and leaves blank weights to the server default", () => {
  assert.deepEqual(requestBody({ course_code: " IT1 ", department_id: "2", progress_weight: "", final_weight: "" }, {}, false),
    { course_code: "IT1", department_id: 2 });
  assert.deepEqual(requestBody({ is_current: "No", academic_year: "2027" }, {}, false), { is_current: false, academic_year: 2027 });
});

test("a registration window needs both ends in order", () => {
  const start = "2027-01-01T00:00:00Z";
  assert.match(formError("terms", { class_reg_start: start, class_reg_end: null }, {}), /class window/);
  assert.match(formError("terms", { course_reg_start: start, course_reg_end: start }, {}), /course window/);
  assert.equal(formError("terms", { course_reg_start: null, course_reg_end: null }, {}), undefined);
});

test("weights are both blank or total exactly 1.00", () => {
  const error = (progress_weight, final_weight, id) => formError("catalog", { progress_weight, final_weight }, {}, id);
  assert.equal(error("", ""), undefined);
  assert.equal(error("0.29", "0.71"), undefined);
  assert.match(error("0.5", ""), /1\.00/);
  assert.match(error("0.5", "0.4"), /1\.00/);
});

test("an off-grid class time is accepted only while the schedule is unchanged", () => {
  const old = { day_of_week: "2", start_time: "11:47", end_time: "13:03" };
  assert.equal(formError("sections", old, old, 1), undefined);
  assert.match(formError("sections", { ...old, day_of_week: "3" }, old, 1), /one shift/);
  assert.match(formError("sections", old, old), /one shift/);
});

test("a lecturer clashes only with other classes at overlapping times", () => {
  const timetable = [{ id: 1, lecturer_id: 5, day_of_week: 2, start_time: "07:00:00", end_time: "09:00:00" }];
  const slot = { classId: 2, day: 2, start: "08:15", end: "10:05" };
  assert.equal(lecturerClash(timetable, 5, slot), timetable[0]);
  for (const change of [{ classId: 1 }, { day: 3 }, { start: "09:00" }, { start: "" }]) {
    assert.equal(lecturerClash(timetable, 5, { ...slot, ...change }), undefined);
  }
  assert.equal(lecturerClash(timetable, 6, slot), undefined);
});

test("a new term starts after the current one", () => {
  assert.equal(termYear({ academic_year: 2026, semester: 3 }), 2027);
  assert.equal(termYear(undefined), "");
  assert.equal(termPassed({ academic_year: 2026, semester: 2 }, 2026, 2), true);
  assert.equal(termPassed({ academic_year: 2026, semester: 2 }, 2026, 3), false);
});
