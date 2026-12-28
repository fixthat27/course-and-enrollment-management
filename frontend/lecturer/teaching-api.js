import { api, choices } from "../shared/api.js";

export function teachingApi(signal) {
  return {
    classes: (current, filters) => choices("/lecturer/classes", signal, { is_current: current, ...filters }),
    students: id => choices("/lecturer/classes/" + id + "/students", signal),
    save: (id, body) => api("/lecturer/enrollments/" + id + "/grade", { signal, method: "PATCH", body }),
    complete: id => api("/lecturer/enrollments/" + id + "/complete", { signal, method: "POST" }),
  };
}
