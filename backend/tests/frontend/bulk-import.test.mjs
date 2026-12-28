import test from "node:test";
import assert from "node:assert/strict";
import { readFile, csvRows } from "../../../frontend/manager/imports/spreadsheet.js";
import { payload } from "../../../frontend/manager/imports/bulk-import.js";
import { records, templates } from "../../../frontend/manager/imports/import-schema.js";

test("UTF-8 BOM, escaped quotes, multiline text and source row numbers", async () => {
  const file = new File(['\uFEFFcourse_code;title;department;credit\r\nIT1;"A ""B""\nC";Khoa ĐT;3\r\n\r\nIT2;;D;2'], "courses.csv");
  const rows = records("catalog", await readFile(file));
  assert.equal(rows[0].data.title, 'A "B"\nC');
  assert.equal(rows[0].data.department, "Khoa ĐT");
  assert.equal(rows[1].number, 5);
  assert.match(rows[1].error, /title/);
});

test("reject malformed files before submission", async () => {
  assert.throws(() => csvRows('a,b\n"oops'), /quote/);
  assert.throws(() => csvRows("a\n" + "1\n".repeat(501)), /500/);
  assert.throws(() => records("catalog", csvRows("title,title\nA,B")), /column/);
  await assert.rejects(readFile(new File(["broken"], "test.xlsx")), /Invalid XLSX/);
  await assert.rejects(readFile(new File([""], "test.xls")), /Choose/);
});

test("course references, defaults and paired weights", async () => {
  const row = { course_code: "IT1", department: "CS", title: "Intro, part 1", credit: "3" };
  const departments = { departments: async () => [{ id: 4, name: "CS" }] };
  assert.deepEqual(await payload("catalog", row, departments), {
    course_code: "IT1", title: row.title, department_id: 4, credit: 3, description: null,
  });
  await assert.rejects(payload("catalog", { ...row, progress_weight: "0.4" }, departments), /weights/);
  await assert.rejects(payload("catalog", row, { departments: async () => [] }), /match/);
  await assert.rejects(payload("catalog", { ...row, credit: "0" }, departments), /Credits/);
});

test("match offering using both academic year and semester", async () => {
  const row = { course_code: "IT1", academic_year: "2026", semester: "2" };
  const lookup = {
    terms: async () => [1, 2].map(semester => ({ academic_year: 2026, semester, id: semester })),
    courses: async () => [{ course_code: "IT1", id: 8, status: "Active" }],
  };
  assert.deepEqual(await payload("offerings", row, lookup), { course_id: 8, term_id: 2, status: "Open" });
});

test("class template resolves periods to clock times and requires an eligible lecturer", async () => {
  const header = "class_code,course_code,academic_year,semester,lecturer_code,room,capacity,day_of_week,first_period,last_period";
  assert.equal(templates.sections.required.join(","), header);
  const [{ data }] = records("sections", csvRows(header + "\n001,IT1,2026,1,GV1,D1,80,2,1,3"));
  let eligible = true;
  const lookup = {
    offerings: async () => [{ ...data, id: 4, course_id: 8 }],
    lecturers: async courseId => {
      assert.equal(courseId, 8);
      return [{ lecturer_code: "GV1", lecturer_id: 3, eligible }];
    },
  };
  assert.deepEqual(await payload("sections", data, lookup), {
    class_code: "001", offering_id: 4, lecturer_id: 3, room: "D1", capacity: 80, day_of_week: 2,
    start_time: "06:45", end_time: "09:10", status: "Open",
  });
  for (const [first_period, last_period, start, end] of [
    ["6", "6", "11:00", "11:45"], ["7", "12", "12:30", "17:30"], ["13", "14", "17:45", "19:15"],
  ]) {
    const body = await payload("sections", { ...data, first_period, last_period }, lookup);
    assert.deepEqual([body.start_time, body.end_time], [start, end]);
  }
  eligible = false;
  await assert.rejects(payload("sections", data, lookup), /eligible/);
});

test("class import rejects arbitrary times, reversed ranges and cross-shift meetings", async () => {
  for (const [first_period, last_period] of [
    ["0", "1"], ["14", "15"], ["2", "1"], ["6", "7"], ["12", "13"], ["2.5", "3"], ["11:47", "13:03"],
  ]) {
    await assert.rejects(payload("sections", { first_period, last_period }, assert.fail), /period/);
  }
  const header = templates.sections.required.slice(0, -2).join(",") + ",start_time,end_time";
  assert.throws(() => records("sections", csvRows(header + "\nC1,IT1,2026,1,GV1,D1,80,2,06:45,09:10")), /column/);
});
