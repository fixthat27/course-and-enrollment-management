import { api, choices } from "../shared/api.js";

export function reportsApi(signal) {
  return {
    terms: () => choices("/terms", signal),
    report: (key, query) => api("/manager/reports/" + key, { query, signal }),
  };
}
