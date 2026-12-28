import { api, choices } from "./api.js";

const paths = {
  catalog: "/courses",
  lecturers: "/lecturers",
  offerings: "/courses/offerings",
  users: "/manager/users",
  departments: "/manager/departments",
  terms: "/manager/terms",
  sections: "/manager/classes",
  managerCourses: "/manager/courses",
  managerOfferings: "/manager/offerings",
};

export function listApi(signal) {
  return {
    rows: (source, query) => api(paths[source], { query, signal }),
    lecturers: (id, sort) => choices("/courses/" + id + "/lecturers", signal, { sort }),
  };
}
