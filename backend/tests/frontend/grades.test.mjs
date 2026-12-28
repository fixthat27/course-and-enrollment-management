import test from "node:test";
import assert from "node:assert/strict";
import { gradeChanges, canComplete } from "../../../frontend/shared/grade-schema.js";

const row = { status: "Verified", progress_score: 0, final_score: null, letter_grade: null };

test("grade PATCH distinguishes absent, cleared, zero and unchanged scores", () => {
  assert.deepEqual(gradeChanges(row, { progress_score: "0", final_score: "" }), {});
  assert.deepEqual(gradeChanges(row, { final_score: "0", letter_grade: "A" }), { final_score: 0 });
  assert.deepEqual(gradeChanges(row, { progress_score: "", final_score: "8.75" }),
    { progress_score: null, final_score: 8.75 });
});

test("completion requires saved component scores and the server letter grade", () => {
  assert.equal(canComplete(row), false);
  const scored = { ...row, final_score: 0 };
  assert.equal(canComplete(scored), false);
  assert.equal(canComplete({ ...scored, letter_grade: "F" }), true);
  assert.equal(canComplete({ ...scored, letter_grade: "F", status: "Completed" }), false);
});
