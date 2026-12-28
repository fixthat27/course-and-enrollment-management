import test from "node:test";
import assert from "node:assert/strict";
import { accountPayload } from "../../../frontend/shared/accounts-schema.js";

test("student creation sends a delivery address and typed profile without credentials", () => {
  assert.deepEqual(accountPayload({ role: "Student", personal_email: "a@example.org", admission_year: "2026",
    profile_status: "Undergraduate", department_id: "", email: "ignored", student_code: "ignored" }), {
    role: "Student", personal_email: "a@example.org", profile: { admission_year: 2026, status: "Undergraduate" },
  });
});

test("profile edits preserve omitted fields, skip issued codes and send explicit clears", () => {
  const account = { full_name: "Test", dob: "2000-01-01", profile: { department_id: 3 } };
  assert.deepEqual(accountPayload({ full_name: "Test", lecturer_code: "ignored", department_id: "3" }, account), {});
  assert.deepEqual(accountPayload({ dob: "", department_id: "" }, account), { dob: null, profile: { department_id: null } });
  assert.deepEqual(accountPayload({ manager_code: "M2" }, { profile: { manager_code: "M1" } }), { profile: { manager_code: "M2" } });
});
