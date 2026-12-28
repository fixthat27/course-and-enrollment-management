export const scoreOptions = { type: "number", min: 0, max: 10, step: 0.01 };
export const scoreFields = [["progress_score", "Progress"], ["final_score", "Final"]];

// Only edited scores belong in PATCH. An empty field explicitly clears a saved score.
export function gradeChanges(row, values) {
  const body = {};
  for (const [key] of scoreFields) {
    const value = values[key];
    if (value === undefined) continue;
    const score = value === "" ? null : Number(value);
    if (score !== row[key]) body[key] = score;
  }
  return body;
}

export function canComplete(row) {
  return row.status !== "Completed" && row.letter_grade != null && scoreFields.every(([key]) => row[key] != null);
}
