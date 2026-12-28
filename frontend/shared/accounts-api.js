import { api, choices } from "./api.js";

export function accountsApi(signal) {
  const users = "/manager/users";
  return {
    account: id => api(users + "/" + id, { signal }),
    departments: () => choices("/departments", signal),
    save: (id, body) => api(id ? users + "/" + id : users, { method: id ? "PATCH" : "POST", body, signal }),
  };
}
