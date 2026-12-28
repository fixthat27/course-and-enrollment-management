import { api, choices } from "../shared/api.js";

export const history = (sort, signal) => choices("/student/history", signal, { sort });

export async function sidebarRecords(termId, signal) {
  const query = { term_id: termId };
  const first = await api("/student/course-requests", { signal, query: { ...query, limit: 100 } });
  const meetings = await choices("/student/schedule", signal, query);
  return { first, meetings };
}
