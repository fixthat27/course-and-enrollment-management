import { api, choices } from "../shared/api.js";

const courses = "/student/course-requests";
const classes = "/student/class-requests";

// Every request made by the registration and schedule screens. Views never call the API directly.
export function registrationApi(signal) {
  return {
    async currentTerm() {
      const [term] = await choices("/terms", signal, { is_current: true });
      return term;
    },
    schedule: termId => choices("/student/schedule", signal, { term_id: termId }),
    offerings: query => api("/courses/offerings", { query, signal }),
    classes: offeringId => choices("/offerings/" + offeringId + "/classes", signal),
    async courseCredits() {
      const catalog = await api("/courses", { signal });
      return new Map(catalog.map(course => [course.course_code, course.credits]));
    },
    // Unlike choices(), this also keeps the term credit total from the first page.
    async courseRequests(termId, sort) {
      const query = { term_id: termId, limit: 100, sort };
      const first = await api(courses, { signal, query });
      const rows = [...first.items];
      while (rows.length < first.total) {
        const next = await api(courses, { signal, query: { ...query, offset: rows.length } });
        if (!next.items.length) break;
        rows.push(...next.items);
      }
      return { rows, credits: first.term_credits };
    },
    selectCourse: offeringId => api(courses, { method: "POST", body: { offering_id: offeringId }, signal }),
    removeCourse: requestId => api(courses + "/" + requestId, { method: "DELETE", signal }),
    // A course has at most one class request, so choosing another class updates the existing one.
    selectClass: (row, classId) => row.class_request_id == null
      ? api(classes, { method: "POST", body: { course_request_id: row.course_request_id, class_id: classId }, signal })
      : api(classes + "/" + row.class_request_id, { method: "PATCH", body: { class_id: classId }, signal }),
    removeClass: row => api(classes + "/" + row.class_request_id, { method: "DELETE", signal }),
  };
}
