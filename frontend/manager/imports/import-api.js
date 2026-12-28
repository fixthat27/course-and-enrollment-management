import { api, choices } from "../../shared/api.js";

// Reference data is reused only while validating one file.
export function importApi(signal) {
  const cache = new Map();
  async function read(path, filters) {
    if (!cache.has(path)) cache.set(path, await choices(path, signal, filters));
    return cache.get(path);
  }
  return {
    departments: () => read("/departments"),
    courses: () => read("/manager/courses", { inactive_only: false }),
    terms: () => read("/terms", { archive: false }),
    offerings: () => read("/manager/offerings", { archive: false }),
    lecturers: courseId => read("/manager/courses/" + courseId + "/lecturers"),
    create: (resource, body) => api("/manager/" + resource, { method: "POST", body, signal }),
  };
}
