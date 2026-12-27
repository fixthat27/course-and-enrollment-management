const tokenKey = "cem.access";
export const session = {
  get token() { return sessionStorage.getItem(tokenKey); },
  save(token) { sessionStorage.setItem(tokenKey, token); },
  clear() { sessionStorage.removeItem(tokenKey); },
};

const messages = {
  401: "Please sign in again.",
  403: "You do not have permission to perform this action.",
  404: "Record not found.",
  409: "The request conflicts with the current record.",
  422: "Please check the form fields.",
};

export async function api(path, { method = "GET", query = {}, body, signal } = {}) {
  const url = new URL("/api/v1" + path, location.origin);
  for (const [key, value] of Object.entries(query)) {
    if (value != null && value !== "") url.searchParams.set(key, value);
  }
  const token = path === "/auth/login" ? null : session.token;
  const headers = { Accept: "application/json" };
  if (token) headers.Authorization = "Bearer " + token;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(url, { method, headers, body: JSON.stringify(body), signal, cache: "no-store" });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Unable to reach the server. Please try again.");
  }
  if (response.status === 204) return null;
  if (response.ok) return response.json();
  const data = await response.json().catch(() => ({}));
  const { code, message } = data.error ?? {};
  const detail = Array.isArray(data.detail)
    ? data.detail.map(item => [item.loc?.join("."), item.msg].filter(Boolean).join(" — ")).join(" · ")
    : data.detail;
  let reason = message || (typeof detail === "string" && detail) || messages[response.status] || "Server error.";
  if (response.status === 404 && data.detail === "Not Found" &&
      /^\/(lecturers|lecturer\/|student\/(history|schedule))/.test(path)) {
    reason = "This feature is awaiting its backend endpoint.";
  }
  if (code === "REGISTRATION_CLOSED") reason = "Registration is closed.";
  if (code === "SCHEDULE_CONFLICT" && path.startsWith("/student/")) reason = "This class overlaps another class in your schedule.";
  if (code === "CREDIT_LIMIT_EXCEEDED") reason = "This selection would exceed the 25-credit limit.";
  if (code === "INVALID_CREDENTIALS") reason = "Incorrect email or password.";
  if (code === "CLASS_FULL") reason = "This class is full. Please choose another class.";
  if (token && token === session.token && (response.status === 401 || code === "ACCOUNT_SUSPENDED")) {
    window.dispatchEvent(new CustomEvent("session-ended", { detail: response.status === 401
      ? "Your session has expired. Please sign in again." : reason }));
  }
  const error = new Error([response.status, code, reason].filter(Boolean).join(" · "));
  error.code = code;
  error.status = response.status;
  throw error;
}

// For complete dropdowns and grouped request cards only. Reports stay paginated in SQL.
export async function choices(path, signal, filters = {}) {
  const rows = [];
  let page;
  do {
    page = await api(path, { signal, query: { ...filters, limit: 100, offset: rows.length } });
    rows.push(...page.items);
  } while (page.items.length && rows.length < page.total);
  return rows;
}
