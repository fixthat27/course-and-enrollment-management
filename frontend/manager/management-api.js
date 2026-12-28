import { api, choices } from "../shared/api.js";

// Every request made by the management forms. Views never call the API directly.
export function managementApi(signal) {
  const lecturers = courseId => "/manager/courses/" + courseId + "/lecturers";
  return {
    record: (resource, id) => api("/manager/" + resource + "/" + id, { signal }),
    create: (resource, body) => api("/manager/" + resource, { method: "POST", body, signal }),
    update: (resource, id, body) => api("/manager/" + resource + "/" + id, { method: "PATCH", body, signal }),
    remove: (resource, id) => api("/manager/" + resource + "/" + id, { method: "DELETE", signal }),
    assign: (classId, body) => api("/manager/classes/" + classId + "/lecturer", { method: "PUT", body, signal }),

    participants: (courseId, filters) => choices(lecturers(courseId), signal, filters),
    addParticipant: (courseId, lecturerId) => api(lecturers(courseId), { method: "POST", body: { lecturer_id: lecturerId }, signal }),
    removeParticipant: (courseId, lecturerId) => api(lecturers(courseId) + "/" + lecturerId, { method: "DELETE", signal }),
    activeLecturers: sort => choices("/manager/users", signal, { role: "Lecturer", status: "Active", sort }),
    termClasses: term => choices("/manager/classes", signal, { q: String(term) }),

    // Records that a form needs before it can offer choices.
    async formOptions(key, id) {
      if (key === "terms") return { current: id ? undefined : (await choices("/terms", signal, { is_current: true }))[0] };
      if (key === "catalog") return { departments: await choices("/departments", signal) };
      if (key === "offerings") return {
        courses: await choices("/manager/courses", signal, { inactive_only: false }),
        terms: await choices("/terms", signal, { archive: false }),
      };
      if (key === "sections") return { offerings: await choices("/manager/offerings", signal, { archive: false }) };
      return {};
    },
  };
}
