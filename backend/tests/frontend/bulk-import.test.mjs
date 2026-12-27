import test from "node:test";
import assert from "node:assert/strict";
import { readFile, csvRows } from "../../../frontend/spreadsheet.js";
import { records, payload } from "../../../frontend/bulk-import.js";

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
  const departments = async () => [{ id: 4, name: "CS" }];
  assert.deepEqual(await payload("catalog", row, departments), {
    course_code: "IT1", title: row.title, department_id: 4, credit: 3, description: null,
  });
  await assert.rejects(payload("catalog", { ...row, progress_weight: "0.4" }, departments), /weights/);
  await assert.rejects(payload("catalog", row, async () => []), /match/);
  await assert.rejects(payload("catalog", { ...row, credit: "0" }, departments), /Credits/);
});

test("match offering using both academic year and semester", async () => {
  const row = { course_code: "IT1", academic_year: "2026", semester: "2" };
  const lookup = async path => path === "/terms"
    ? [1, 2].map(semester => ({ academic_year: 2026, semester, id: semester }))
    : [{ course_code: "IT1", id: 8, status: "Active" }];
  assert.deepEqual(await payload("offerings", row, lookup), { course_id: 8, term_id: 2, status: "Open" });
});

test("class needs eligible participant and periods in one shift", async () => {
  const data = { class_code: "001", course_code: "IT1", academic_year: "2026", semester: "1",
    lecturer_code: "GV1", room: "D1", capacity: "80", day_of_week: "2", first_period: "1", last_period: "1" };
  const periods = [{ shift: 0, start: "06:45", end: "07:30" }, { shift: 1, start: "12:30" }];
  let eligible = true;
  const lookup = async path => path === "/manager/offerings"
    ? [{ ...data, id: 4, course_id: 8 }] : [{ lecturer_code: "GV1", lecturer_id: 3, eligible }];
  assert.deepEqual(await payload("sections", data, lookup, periods), {
    class_code: "001", offering_id: 4, lecturer_id: 3, room: "D1", capacity: 80, day_of_week: 2,
    start_time: "06:45", end_time: "07:30", status: "Open",
  });
  eligible = false;
  await assert.rejects(payload("sections", data, lookup, periods), /eligible/);
  await assert.rejects(payload("sections", { ...data, last_period: "2" }, lookup, periods), /period/);
});
